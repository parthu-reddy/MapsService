// Package admission is the Maps front proxy's bounded in-flight cap (P14-T006 front-door admission, 18 December 2026).
//
// The 2.5x step stress (run 20261218T045916Z) showed the stack completes about 270-300 requests a second. Beyond that,
// 530-600 tiles queued in front of the services, so even their own fast refusals (TILE_BUSY, ROUTING_BUSY, AREA_BUSY)
// reached clients after about 1.2 s. Admission at the first hop refuses before the gateway or any backend spends CPU:
// each class runs at most Active requests at once, Queued more wait at most Wait for a slot, and any other request is
// answered at once with 503, the class's finite code and Retry-After.
package admission

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"regexp"
	"strconv"
	"sync/atomic"
	"time"

	"github.com/caddyserver/caddy/v2"
	"github.com/caddyserver/caddy/v2/caddyconfig/caddyfile"
	"github.com/caddyserver/caddy/v2/caddyconfig/httpcaddyfile"
	"github.com/caddyserver/caddy/v2/modules/caddyhttp"
	"github.com/google/uuid"
	"go.uber.org/zap"
)

const (
	// RetryAfter is the Retry-After of a refusal, in seconds.
	RetryAfter = "1"
	// shedLogInterval spaces the load-shedding summaries: one record per interval with refusals, never one per request.
	shedLogInterval = 10 * time.Second
	minWait         = 10 * time.Millisecond
	maxWait         = time.Second
	// timedClass is the class whose answers are timed (timing.go).
	timedClass = "tiles"
)

// Refusal causes, a finite set (TELEMETRY.md, "Proxy load shedding").
const (
	causeQueueFull     = "queue_full"
	causeQueueDeadline = "queue_deadline"
	// causeCancelled is a client that left while queued: nothing is answered and nothing is counted as refused.
	causeCancelled = "cancelled"
)

var (
	classPattern = regexp.MustCompile(`^[a-z]+$`)
	codePattern  = regexp.MustCompile(`^[A-Z][A-Z_]*[A-Z]$`)
)

func init() {
	caddy.RegisterModule(Admission{})
	httpcaddyfile.RegisterHandlerDirective("maps_admission", parseCaddyfile)
}

// Admission bounds one class of requests. Each configured instance has its own slots, so classes never share them.
type Admission struct {
	// Class names the class in logs: tiles or api.
	Class string `json:"class"`
	// Active requests run at once; Queued more may wait for an active slot, each for at most Wait.
	Active int            `json:"active"`
	Queued int            `json:"queued"`
	Wait   caddy.Duration `json:"wait"`
	// Code is the finite error code of a refusal.
	Code string `json:"code"`

	gate *gate
	// times is set for the tiles class only.
	times  *timing
	logger *zap.Logger
	now    func() time.Time
}

// CaddyModule returns the module information.
func (Admission) CaddyModule() caddy.ModuleInfo {
	return caddy.ModuleInfo{ID: "http.handlers.maps_admission", New: func() caddy.Module { return new(Admission) }}
}

// Provision creates the class's slots.
func (a *Admission) Provision(ctx caddy.Context) error {
	a.logger = ctx.Logger()
	if a.now == nil {
		a.now = time.Now
	}
	a.gate = newGate(a.Active, a.Queued, time.Duration(a.Wait), a.now)
	if a.Class == timedClass {
		a.times = newTiming(a.now())
	}
	return nil
}

// Validate refuses a configuration that could not bound anything.
func (a *Admission) Validate() error {
	switch {
	case !classPattern.MatchString(a.Class):
		return fmt.Errorf("maps_admission: class %q must be lower-case letters", a.Class)
	case a.Active < 1:
		return fmt.Errorf("maps_admission %s: active %d must be at least 1", a.Class, a.Active)
	case a.Queued < 0:
		return fmt.Errorf("maps_admission %s: queued %d must not be negative", a.Class, a.Queued)
	case time.Duration(a.Wait) < minWait || time.Duration(a.Wait) > maxWait:
		return fmt.Errorf("maps_admission %s: wait %s must be within %s and %s", a.Class, time.Duration(a.Wait), minWait, maxWait)
	case !codePattern.MatchString(a.Code):
		return fmt.Errorf("maps_admission %s: code %q must be upper-case letters and underscores", a.Class, a.Code)
	}
	return nil
}

// ServeHTTP admits the request or refuses it by name. An admitted request holds its slot until the next handler
// returns, which is after the response has been written.
func (a *Admission) ServeHTTP(w http.ResponseWriter, r *http.Request, next caddyhttp.Handler) error {
	arrived := a.now()
	a.flush(arrived)
	if a.times != nil {
		a.times.flush(arrived, a.logger)
	}
	release, cause := a.gate.enter(r.Context(), func() string { return requestID(r) })
	switch cause {
	case "":
		defer release()
		if a.times != nil {
			defer func() { a.times.admitted.add(a.now().Sub(arrived)) }()
		}
		return next.ServeHTTP(w, r)
	case causeCancelled:
		return nil
	}
	a.busy(w, requestID(r))
	return nil
}

// requestID is Caddy's own per-request UUID, the one its access log carries. A client's header is never echoed.
func requestID(r *http.Request) string {
	if repl, ok := r.Context().Value(caddy.ReplacerCtxKey).(*caddy.Replacer); ok && repl != nil {
		if id := repl.ReplaceAll("{http.request.uuid}", ""); id != "" {
			return id
		}
	}
	return uuid.NewString()
}

type envelope struct {
	Error struct {
		Code      string `json:"code"`
		Message   string `json:"message"`
		RequestID string `json:"request_id"`
	} `json:"error"`
}

func (a *Admission) busy(w http.ResponseWriter, id string) {
	var body envelope
	body.Error.Code, body.Error.Message, body.Error.RequestID = a.Code, "The Maps service is busy. Retry later.", id
	b, _ := json.Marshal(body)
	h := w.Header()
	h.Set("Content-Type", "application/json")
	h.Set("Cache-Control", "no-store")
	h.Set("Retry-After", RetryAfter)
	h.Set("Content-Length", strconv.Itoa(len(b)))
	w.WriteHeader(http.StatusServiceUnavailable)
	_, _ = w.Write(b)
}

// flush writes one summary for a finished window that refused anything. It runs on the next request after the window,
// so a burst is reported within one interval of the traffic that follows it.
func (a *Admission) flush(now time.Time) {
	s, ok := a.gate.window(now)
	if !ok {
		return
	}
	a.logger.Warn("proxy load shed", zap.String("operation", "proxy_admission"), zap.String("stage", "admission"),
		zap.String("class", a.Class), zap.String("error_kind", "busy"), zap.String("code", a.Code),
		zap.Int64("refused_queue_full", s.queueFull), zap.Int64("refused_queue_deadline", s.queueDeadline),
		zap.Int64("in_flight_peak", s.inFlightPeak), zap.Int("active_limit", a.Active), zap.Int("queued_limit", a.Queued),
		zap.Int64("queued_wait_peak_ms", s.queuedWaitPeakMs), zap.Int64("window_ms", s.windowMs),
		zap.String("first_refused_request_id", s.firstRefused))
}

// UnmarshalCaddyfile reads
//
//	maps_admission <class> {
//		active <n>
//		queued <n>
//		wait <duration>
//		code <CODE>
//	}
func (a *Admission) UnmarshalCaddyfile(d *caddyfile.Dispenser) error {
	d.Next()
	if !d.Args(&a.Class) {
		return d.ArgErr()
	}
	if d.NextArg() {
		return d.ArgErr()
	}
	seen := map[string]bool{}
	for d.NextBlock(0) {
		key := d.Val()
		if seen[key] {
			return d.Errf("maps_admission: %s given twice", key)
		}
		seen[key] = true
		var v string
		if !d.Args(&v) || d.NextArg() {
			return d.ArgErr()
		}
		switch key {
		case "active", "queued":
			n, err := strconv.Atoi(v)
			if err != nil {
				return d.Errf("maps_admission: %s %q is not a whole number", key, v)
			}
			if key == "active" {
				a.Active = n
			} else {
				a.Queued = n
			}
		case "wait":
			dur, err := caddy.ParseDuration(v)
			if err != nil {
				return d.Errf("maps_admission: wait %q: %v", v, err)
			}
			a.Wait = caddy.Duration(dur)
		case "code":
			a.Code = v
		default:
			return d.Errf("maps_admission: unknown setting %q", key)
		}
	}
	for _, key := range []string{"active", "queued", "wait", "code"} {
		if !seen[key] {
			return d.Errf("maps_admission %s: %s is required", a.Class, key)
		}
	}
	return nil
}

func parseCaddyfile(h httpcaddyfile.Helper) (caddyhttp.MiddlewareHandler, error) {
	a := new(Admission)
	err := a.UnmarshalCaddyfile(h.Dispenser)
	return a, err
}

// gate holds one class's slots and its summary window.
type gate struct {
	active, pending chan struct{}
	wait            time.Duration
	now             func() time.Time

	windowStart                    atomic.Int64
	queueFull, queueDeadline       atomic.Int64
	inFlightPeak, queuedWaitPeakMs atomic.Int64
	firstRefused                   atomic.Pointer[string]
}

func newGate(active, queued int, wait time.Duration, now func() time.Time) *gate {
	g := &gate{active: make(chan struct{}, active), pending: make(chan struct{}, active+queued), wait: wait, now: now}
	g.windowStart.Store(now().UnixNano())
	return g
}

func raise(peak *atomic.Int64, v int64) {
	for {
		old := peak.Load()
		if v <= old || peak.CompareAndSwap(old, v) {
			return
		}
	}
}

// enter admits one request or names why it was refused. id is read only for a refusal.
func (g *gate) enter(ctx context.Context, id func() string) (release func(), cause string) {
	select {
	case g.pending <- struct{}{}:
	default:
		g.refused(&g.queueFull, id)
		return nil, causeQueueFull
	}
	raise(&g.inFlightPeak, int64(len(g.pending)))
	select {
	case g.active <- struct{}{}:
		return func() { <-g.active; <-g.pending }, ""
	default:
	}
	started := g.now()
	timer := time.NewTimer(g.wait)
	defer timer.Stop()
	select {
	case g.active <- struct{}{}:
		raise(&g.queuedWaitPeakMs, g.now().Sub(started).Milliseconds())
		return func() { <-g.active; <-g.pending }, ""
	case <-timer.C:
	case <-ctx.Done():
		<-g.pending
		return nil, causeCancelled
	}
	<-g.pending
	g.refused(&g.queueDeadline, id)
	return nil, causeQueueDeadline
}

func (g *gate) refused(counter *atomic.Int64, id func() string) {
	counter.Add(1)
	if g.firstRefused.Load() == nil {
		s := id()
		g.firstRefused.CompareAndSwap(nil, &s)
	}
}

type summary struct {
	queueFull, queueDeadline, inFlightPeak, queuedWaitPeakMs, windowMs int64
	firstRefused                                                       string
}

// window closes a window of at least shedLogInterval and reports it when it refused anything.
func (g *gate) window(now time.Time) (summary, bool) {
	start := g.windowStart.Load()
	n := now.UnixNano()
	if n-start < int64(shedLogInterval) || !g.windowStart.CompareAndSwap(start, n) {
		return summary{}, false
	}
	s := summary{queueFull: g.queueFull.Swap(0), queueDeadline: g.queueDeadline.Swap(0),
		inFlightPeak: g.inFlightPeak.Swap(0), queuedWaitPeakMs: g.queuedWaitPeakMs.Swap(0),
		windowMs: (n - start) / int64(time.Millisecond)}
	if first := g.firstRefused.Swap(nil); first != nil {
		s.firstRefused = *first
	}
	return s, s.queueFull+s.queueDeadline > 0
}

// Interface guards.
var (
	_ caddy.Provisioner           = (*Admission)(nil)
	_ caddy.Validator             = (*Admission)(nil)
	_ caddyhttp.MiddlewareHandler = (*Admission)(nil)
	_ caddyfile.Unmarshaler       = (*Admission)(nil)
)
