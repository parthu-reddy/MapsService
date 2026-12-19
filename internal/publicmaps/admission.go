package publicmaps

import (
	"context"
	"log/slog"
	"net/http"
	"regexp"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
)

// Tile admission (P14-T006, 18 December 2026). Every national and live tile is a Martin read whose answer this process
// then writes back. Without a bound, overload queued here behind the Martin pool until answers took longer than any
// client waits (16,913 timeouts at 2.5x the rated mix, run 20261218T010130Z). Now at most ActiveTiles run at once and
// QueuedTiles more wait, each for at most TileQueueWait. Any other tile is refused at once with 503 TILE_BUSY and
// Retry-After, so an overloaded server answers fast and by name instead of slowly.
const (
	// ActiveTiles equals the Martin pool (MaxConnsPerHost), so an admitted read never waits for a connection.
	ActiveTiles = 32
	// QueuedTiles may wait for an active slot. At the rated mix (200 tiles/s, p99 under 160 ms) fewer than ten tiles
	// are in flight, so neither bound is reached below overload.
	QueuedTiles = 32
	// TileQueueWait bounds a queued tile's wait, far inside the gateway's 3 s processing budget.
	TileQueueWait = 200 * time.Millisecond
	// TileBusyRetryAfter is the Retry-After of a refused tile, in seconds.
	TileBusyRetryAfter = "1"
	// shedLogInterval spaces the load-shedding summaries: one record per interval with refusals, never one per tile.
	shedLogInterval = 10 * time.Second
)

// Refusal causes, a finite set (TELEMETRY.md).
const (
	causeQueueFull     = "queue_full"
	causeQueueDeadline = "queue_deadline"
	// causeCancelled is a client that left while queued: nothing is answered and nothing is counted as refused.
	causeCancelled = "cancelled"
)

var requestIDPattern = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

type tileGate struct {
	active, pending chan struct{}
	wait            time.Duration
	now             func() time.Time
	log             *slog.Logger
	// Window counters for the summary record. firstRefused is the gateway's request ID of the window's first refusal.
	windowStart                   atomic.Int64
	queueFull, queueDeadline      atomic.Int64
	pendingPeak, queuedWaitPeakMs atomic.Int64
	firstRefused                  atomic.Pointer[string]
}

func newTileGate(active, queued int, wait time.Duration, now func() time.Time, log *slog.Logger) *tileGate {
	g := &tileGate{active: make(chan struct{}, active), pending: make(chan struct{}, active+queued), wait: wait, now: now, log: log}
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

// enter admits one tile or names why it was refused. release must be called once the answer is written.
func (g *tileGate) enter(ctx context.Context, requestID string) (release func(), cause string) {
	g.flush()
	select {
	case g.pending <- struct{}{}:
	default:
		g.refused(&g.queueFull, requestID)
		return nil, causeQueueFull
	}
	raise(&g.pendingPeak, int64(len(g.pending)))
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
	g.refused(&g.queueDeadline, requestID)
	return nil, causeQueueDeadline
}

func (g *tileGate) refused(counter *atomic.Int64, requestID string) {
	counter.Add(1)
	if requestIDPattern.MatchString(requestID) {
		g.firstRefused.CompareAndSwap(nil, &requestID)
	}
}

// flush writes one summary for a finished window that refused anything. It runs on the next tile after the window,
// so a burst is reported within one interval of the traffic that follows it.
func (g *tileGate) flush() {
	start := g.windowStart.Load()
	now := g.now().UnixNano()
	if now-start < int64(shedLogInterval) || !g.windowStart.CompareAndSwap(start, now) {
		return
	}
	full, deadline := g.queueFull.Swap(0), g.queueDeadline.Swap(0)
	peak, waitPeak := g.pendingPeak.Swap(0), g.queuedWaitPeakMs.Swap(0)
	first := g.firstRefused.Swap(nil)
	if full+deadline == 0 {
		return
	}
	id := ""
	if first != nil {
		id = *first
	}
	g.log.Warn("public tile load shed", "operation", "public_tile", "stage", "admission", "error_kind", "tile_busy",
		"refused_queue_full", full, "refused_queue_deadline", deadline, "in_flight_peak", peak,
		"in_flight_limit", cap(g.pending), "active_limit", cap(g.active), "queued_wait_peak_ms", waitPeak,
		"window_ms", (now-start)/int64(time.Millisecond), "first_refused_request_id", id)
}

// tileBusy answers a refused tile: 503 with the finite code, Retry-After and no caching. The request ID is echoed only
// when it is the gateway's generated UUID.
func tileBusy(w http.ResponseWriter, requestID string) {
	if !requestIDPattern.MatchString(requestID) {
		requestID = ""
	}
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Retry-After", TileBusyRetryAfter)
	httpapi.JSON(w, http.StatusServiceUnavailable, httpapi.ErrorEnvelope{Error: httpapi.APIError{Code: "TILE_BUSY", Message: "The tile service is busy. Retry later.", RequestID: requestID}})
}
