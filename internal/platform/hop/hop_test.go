package hop

import (
	"context"
	"errors"
	"io"
	"net"
	"net/http"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

type clock struct {
	mu sync.Mutex
	t  time.Time
}

func (c *clock) now() time.Time { c.mu.Lock(); defer c.mu.Unlock(); return c.t }
func (c *clock) add(d time.Duration) {
	c.mu.Lock()
	c.t = c.t.Add(d)
	c.mu.Unlock()
}

type script struct {
	calls  atomic.Int32
	errors []error // per call; nil answers 200
	bodies []string
}

func (s *script) RoundTrip(r *http.Request) (*http.Response, error) {
	n := int(s.calls.Add(1)) - 1
	if r.Body != nil {
		b, _ := io.ReadAll(r.Body)
		s.bodies = append(s.bodies, string(b))
	}
	if n < len(s.errors) && s.errors[n] != nil {
		return nil, s.errors[n]
	}
	return &http.Response{StatusCode: 503, Body: http.NoBody, Request: r}, nil
}

var refused = &net.OpError{Op: "dial", Net: "tcp", Err: errors.New("connection refused")}
var reset = &net.OpError{Op: "read", Net: "tcp", Err: errors.New("connection reset")}

func policy() Policy {
	return Policy{Name: "test", Attempts: 2, RetryMin: 10 * time.Millisecond, RetryMax: 20 * time.Millisecond, FailureThreshold: 3, OpenMin: time.Second, OpenMax: 2 * time.Second}
}

func transport(t *testing.T, base http.RoundTripper, p Policy, c *clock, pauses *[]time.Duration, states *[]State) *Transport {
	t.Helper()
	tr, err := New(base, p, Options{Now: c.now,
		Jitter: func(lo, hi time.Duration) time.Duration { return hi }, // the bound itself
		Sleep:  func(_ context.Context, d time.Duration) error { *pauses = append(*pauses, d); return nil },
		Changed: func(s State) {
			if states != nil {
				*states = append(*states, s)
			}
		}})
	if err != nil {
		t.Fatal(err)
	}
	return tr
}

func get(t *testing.T, tr http.RoundTripper, method, body string) error {
	t.Helper()
	var reader io.Reader
	if body != "" {
		reader = strings.NewReader(body)
	}
	r, _ := http.NewRequest(method, "http://upstream/x", reader)
	if body != "" && method == "PIPE" {
		r.GetBody = nil
		r.Method = "POST"
	}
	res, err := tr.RoundTrip(r)
	if res != nil {
		res.Body.Close()
	}
	return err
}

func TestPolicyRefusesUnboundedValues(t *testing.T) {
	for _, p := range []Policy{
		{}, {Name: "x", Attempts: 3, FailureThreshold: 1, OpenMin: time.Second, OpenMax: time.Second},
		{Name: "x", Attempts: 2, RetryMax: 2 * time.Second, FailureThreshold: 1, OpenMin: time.Second, OpenMax: time.Second},
		{Name: "x", Attempts: 1, FailureThreshold: 0, OpenMin: time.Second, OpenMax: time.Second},
		{Name: "x", Attempts: 1, FailureThreshold: 1, OpenMin: 2 * time.Second, OpenMax: time.Second},
		{Name: "x", Attempts: 1, FailureThreshold: 1, OpenMin: time.Second, OpenMax: 2 * time.Minute},
		{Name: "x", Attempts: 1, FailureThreshold: 1, OpenMin: time.Second, OpenMax: time.Second, Reserve: -time.Millisecond},
		{Name: "x", Attempts: 1, FailureThreshold: 1, OpenMin: time.Second, OpenMax: time.Second, Reserve: 2 * time.Second},
	} {
		if _, err := New(http.DefaultTransport, p, Options{}); !errors.Is(err, ErrPolicy) {
			t.Fatalf("accepted %+v", p)
		}
	}
	if _, err := New(nil, policy(), Options{}); !errors.Is(err, ErrPolicy) {
		t.Fatal("nil base accepted")
	}
}

func TestRetryOnlyWhenNeverSentReplayableAndBounded(t *testing.T) {
	c := &clock{t: time.Unix(0, 0)}
	for _, tc := range []struct {
		name, method, body string
		errs               []error
		calls              int32
		pauses             int
	}{
		{"refused GET retried once", "GET", "", []error{refused, nil}, 2, 1},
		{"refused GET twice stops at the bound", "GET", "", []error{refused, refused, refused}, 2, 1},
		{"refused replayable POST retried with the same body", "POST", "body", []error{refused, nil}, 2, 1},
		{"refused non-replayable POST not retried", "PIPE", "body", []error{refused, nil}, 1, 0},
		{"reset after sending never retried", "GET", "", []error{reset, nil}, 1, 0},
		{"answered 503 never retried", "GET", "", nil, 1, 0},
	} {
		t.Run(tc.name, func(t *testing.T) {
			base := &script{errors: tc.errs}
			var pauses []time.Duration
			tr := transport(t, base, policy(), c, &pauses, nil)
			_ = get(t, tr, tc.method, tc.body)
			if base.calls.Load() != tc.calls || len(pauses) != tc.pauses {
				t.Fatalf("calls %d pauses %v", base.calls.Load(), pauses)
			}
			for _, p := range pauses {
				if p < policy().RetryMin || p > policy().RetryMax {
					t.Fatalf("pause %v outside the jitter bounds", p)
				}
			}
			for _, b := range base.bodies {
				if tc.body != "" && b != tc.body {
					t.Fatalf("retry body %q", b)
				}
			}
		})
	}
	single := policy()
	single.Attempts = 1
	base := &script{errors: []error{refused, nil}}
	var pauses []time.Duration
	_ = get(t, transport(t, base, single, c, &pauses, nil), "GET", "")
	if base.calls.Load() != 1 {
		t.Fatal("Attempts=1 retried")
	}
}

func TestBreakerOpensProbesOnceAndCloses(t *testing.T) {
	c := &clock{t: time.Unix(0, 0)}
	p := policy()
	p.Attempts = 1
	base := &script{errors: []error{reset, reset, reset, nil}}
	var pauses []time.Duration
	var states []State
	tr := transport(t, base, p, c, &pauses, &states)
	for i := 0; i < 3; i++ {
		if err := get(t, tr, "GET", ""); !errors.Is(err, reset) {
			t.Fatal(i, err)
		}
	}
	if tr.Breaker().State() != Open || base.calls.Load() != 3 {
		t.Fatal("threshold did not open", tr.Breaker().State())
	}
	if err := get(t, tr, "GET", ""); !errors.Is(err, ErrOpen) || base.calls.Load() != 3 {
		t.Fatal("open breaker called the upstream", err)
	}
	c.add(p.OpenMax) // the jitter hook returns the upper bound
	// Exactly one probe while half open: a concurrent caller is refused.
	gate := make(chan struct{})
	held := &blocking{script: base, gate: gate, entered: make(chan struct{})}
	tr.Base = held
	errs := make(chan error, 1)
	go func() { errs <- get(t, tr, "GET", "") }()
	<-held.entered
	if err := get(t, tr, "GET", ""); !errors.Is(err, ErrOpen) {
		t.Fatal("second caller admitted during the probe", err)
	}
	close(gate)
	if err := <-errs; !errors.Is(err, reset) {
		t.Fatal("probe", err)
	}
	if tr.Breaker().State() != Open {
		t.Fatal("failed probe did not reopen")
	}
	c.add(p.OpenMax)
	tr.Base = base
	if err := get(t, tr, "GET", ""); err != nil || tr.Breaker().State() != Closed {
		t.Fatal("successful probe did not close", err, tr.Breaker().State())
	}
	want := []State{Open, HalfOpen, Open, HalfOpen, Closed}
	if strings.Join(statesText(states), ",") != strings.Join(statesText(want), ",") {
		t.Fatalf("transitions %v want %v", states, want)
	}
}

func TestSuccessResetsCountAndCancellationIsNeutral(t *testing.T) {
	c := &clock{t: time.Unix(0, 0)}
	p := policy()
	p.Attempts = 1
	base := &script{errors: []error{reset, reset, nil, reset, reset}}
	var pauses []time.Duration
	tr := transport(t, base, p, c, &pauses, nil)
	for i := 0; i < 5; i++ {
		_ = get(t, tr, "GET", "")
	}
	if tr.Breaker().State() != Closed {
		t.Fatal("non-consecutive failures opened the breaker")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	cancelled := &script{errors: []error{context.Canceled, context.Canceled, context.Canceled, context.Canceled}}
	tr.Base = cancelled
	for i := 0; i < 4; i++ {
		r, _ := http.NewRequestWithContext(ctx, "GET", "http://upstream/x", nil)
		_, _ = tr.RoundTrip(r)
	}
	if tr.Breaker().State() != Closed {
		t.Fatal("caller cancellation opened the breaker")
	}
}

func TestOpenIntervalIsJitteredWithinBounds(t *testing.T) {
	for i := 0; i < 200; i++ {
		d := jitter(time.Second, 2*time.Second)
		if d < time.Second || d > 2*time.Second {
			t.Fatal(d)
		}
	}
	seen := map[time.Duration]bool{}
	for i := 0; i < 50; i++ {
		seen[jitter(time.Second, 2*time.Second)] = true
	}
	if len(seen) < 10 {
		t.Fatal("no jitter", len(seen))
	}
}

func TestNeverSent(t *testing.T) {
	if !NeverSent(refused) || !NeverSent(&net.DNSError{Err: "no such host", Name: "routing"}) || NeverSent(reset) || NeverSent(context.DeadlineExceeded) {
		t.Fatal("classification")
	}
}

type blocking struct {
	*script
	gate    chan struct{}
	entered chan struct{}
}

func (b *blocking) RoundTrip(r *http.Request) (*http.Response, error) {
	close(b.entered)
	<-b.gate
	return nil, reset
}

func statesText(s []State) []string {
	out := []string{}
	for _, v := range s {
		out = append(out, string(v))
	}
	return out
}

// hang answers only when its context ends, like a pooled connection to a
// silently partitioned peer.
type hang struct{}

func (hang) RoundTrip(r *http.Request) (*http.Response, error) {
	<-r.Context().Done()
	return nil, r.Context().Err()
}

// moving is a caller context whose deadline is brought forward, as
// httpapi.MovingDeadline does when an upload ends.
type moving struct {
	context.Context
	mu sync.Mutex
	at time.Time
}

func (m *moving) Deadline() (time.Time, bool) { m.mu.Lock(); defer m.mu.Unlock(); return m.at, true }

func TestReserveTurnsASilentUpstreamIntoACountedFailure(t *testing.T) {
	p := policy()
	p.FailureThreshold, p.Reserve = 1, 100*time.Millisecond
	c := &clock{t: time.Unix(0, 0)}
	var pauses []time.Duration
	tr := transport(t, hang{}, p, c, &pauses, nil)
	ctx, cancel := context.WithTimeout(context.Background(), 400*time.Millisecond)
	defer cancel()
	r, _ := http.NewRequestWithContext(ctx, "GET", "http://upstream/x", nil)
	started := time.Now()
	_, err := tr.RoundTrip(r)
	if !errors.Is(err, ErrDeadline) || ctx.Err() != nil || time.Since(started) > 350*time.Millisecond {
		t.Fatal("the attempt did not end before the caller's deadline", err, time.Since(started))
	}
	if tr.Breaker().State() != Open || len(pauses) != 0 {
		t.Fatal("an unanswered attempt was not a counted, unretried failure", tr.Breaker().State(), pauses)
	}

	// A deadline brought forward after the call started still bounds it.
	tr = transport(t, hang{}, p, c, &pauses, nil)
	m := &moving{Context: context.Background(), at: time.Now().Add(time.Hour)}
	r, _ = http.NewRequestWithContext(m, "GET", "http://upstream/x", nil)
	go func() {
		time.Sleep(100 * time.Millisecond)
		m.mu.Lock()
		m.at = time.Now().Add(200 * time.Millisecond)
		m.mu.Unlock()
	}()
	started = time.Now()
	if _, err = tr.RoundTrip(r); !errors.Is(err, ErrDeadline) || time.Since(started) > 700*time.Millisecond {
		t.Fatal("a moved deadline was not followed", err, time.Since(started))
	}

	// The caller's own cancellation stays neutral.
	tr = transport(t, hang{}, p, c, &pauses, nil)
	ctx, cancel = context.WithCancel(context.Background())
	r, _ = http.NewRequestWithContext(ctx, "GET", "http://upstream/x", nil)
	time.AfterFunc(50*time.Millisecond, cancel)
	if _, err = tr.RoundTrip(r); errors.Is(err, ErrDeadline) || tr.Breaker().State() != Closed {
		t.Fatal("a caller cancellation counted against the upstream", err, tr.Breaker().State())
	}
}

// The adopted routing policy must end a silent attempt before the caller does:
// the edge's operation deadline and the gateway's response timeout are equal,
// so without a reserve a paused engine never opens the breaker (CP-070).
func TestAdoptedRoutingPolicyEndsASilentAttemptBeforeTheCaller(t *testing.T) {
	p := RoutingEngine
	if !p.valid() || p.Reserve <= 0 || p.Reserve >= time.Second {
		t.Fatal("the routing hop has no usable reserve", p.Reserve)
	}
	c := &clock{t: time.Unix(0, 0)}
	var pauses []time.Duration
	tr := transport(t, hang{}, p, c, &pauses, nil)
	ctx, cancel := context.WithTimeout(context.Background(), p.Reserve+300*time.Millisecond)
	defer cancel()
	r, _ := http.NewRequestWithContext(ctx, "GET", "http://upstream/x", nil)
	if _, err := tr.RoundTrip(r); !errors.Is(err, ErrDeadline) || ctx.Err() != nil {
		t.Fatal("a silent engine ended as the caller's cancellation", err, ctx.Err())
	}
}
