// Package hop is the per-hop failure policy for the edge's outbound HTTP
// dependencies (docs/development/HOP-POLICY.md). A Transport adds two things to
// a dependency's own deadlines and bulkhead:
//
//   - a bounded, jittered retry, only when the request provably never reached
//     the upstream (the connection was refused or never established) and its
//     body can be replayed; at most Policy.Attempts attempts in all;
//   - a consecutive-failure circuit breaker: after FailureThreshold transport
//     failures in a row it refuses new calls for a jittered open interval, then
//     admits exactly one probe; the probe's outcome closes or reopens it.
//
// Only transport failures count (no connection, a timeout, a reset). An HTTP
// answer of any status is the upstream speaking, never a breaker failure: a
// 503 ROUTING_BUSY is backpressure that the client sees as such.
//
// With a Reserve, every attempt ends that long before the caller's deadline.
// A silently partitioned upstream holding pooled connections answers nothing;
// without the reserve each call would end with the caller's own cancellation,
// which is neutral, so the breaker would never open while every request waited
// out its whole deadline. An attempt cut off by the reserve fails with
// ErrDeadline and counts.
package hop

import (
	"context"
	"errors"
	"fmt"
	"io"
	"math/rand/v2"
	"net"
	"net/http"
	"sync"
	"time"
)

// ErrOpen is returned without calling the upstream while the breaker is open.
var ErrOpen = errors.New("hop circuit open")

// ErrDeadline is returned when the upstream did not answer before the attempt
// deadline (Policy.Reserve before the caller's). It is a breaker failure.
var ErrDeadline = errors.New("hop attempt deadline exceeded")

// ErrPolicy is returned by New for an unbounded or inconsistent policy.
var ErrPolicy = errors.New("invalid hop policy")

type Policy struct {
	Name               string
	Attempts           int           // 1 (no retry) or 2
	RetryMin, RetryMax time.Duration // jittered pause before the retry
	FailureThreshold   int           // consecutive transport failures that open the breaker
	OpenMin, OpenMax   time.Duration // jittered open interval before one probe
	// Reserve ends each attempt this long before the caller's deadline; 0 leaves
	// the attempt on the caller's own deadline.
	Reserve time.Duration
}

func (p Policy) valid() bool {
	return p.Name != "" && (p.Attempts == 1 || p.Attempts == 2) && p.RetryMin >= 0 && p.RetryMax >= p.RetryMin && p.RetryMax <= time.Second &&
		p.FailureThreshold >= 1 && p.FailureThreshold <= 100 && p.OpenMin > 0 && p.OpenMax >= p.OpenMin && p.OpenMax <= time.Minute &&
		p.Reserve >= 0 && p.Reserve <= time.Second
}

// State is the breaker's observable state, for telemetry and tests.
type State string

const (
	Closed   State = "closed"
	Open     State = "open"
	HalfOpen State = "half_open"
)

type Breaker struct {
	mu        sync.Mutex
	policy    Policy
	failures  int
	openUntil time.Time
	probing   bool
	now       func() time.Time
	jitter    func(lo, hi time.Duration) time.Duration
	changed   func(State)
}

func jitter(lo, hi time.Duration) time.Duration {
	if hi <= lo {
		return lo
	}
	return lo + time.Duration(rand.Int64N(int64(hi-lo)+1))
}

// Outcome is what one admitted call reports back to the breaker.
type Outcome uint8

const (
	Succeeded Outcome = iota + 1
	Failed
	Abandoned // the caller cancelled: says nothing about the upstream
)

// Allow admits one call or returns ErrOpen. The caller reports the call's
// outcome exactly once through the returned function.
func (b *Breaker) Allow() (func(Outcome), error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	now := b.now()
	probe := false
	if !b.openUntil.IsZero() {
		if now.Before(b.openUntil) || b.probing {
			return nil, ErrOpen
		}
		b.probing, probe = true, true
		b.notify(HalfOpen)
	}
	return func(o Outcome) { b.done(probe, o) }, nil
}

func (b *Breaker) done(probe bool, o Outcome) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if probe {
		b.probing = false
	}
	if o == Abandoned {
		return
	}
	if o == Succeeded {
		if b.failures > 0 || !b.openUntil.IsZero() {
			b.failures, b.openUntil = 0, time.Time{}
			b.notify(Closed)
		}
		return
	}
	b.failures++
	if probe || b.failures >= b.policy.FailureThreshold {
		b.openUntil = b.now().Add(b.jitter(b.policy.OpenMin, b.policy.OpenMax))
		b.notify(Open)
	}
}

func (b *Breaker) notify(s State) {
	if b.changed != nil {
		b.changed(s)
	}
}

// State reports the breaker state now.
func (b *Breaker) State() State {
	b.mu.Lock()
	defer b.mu.Unlock()
	switch {
	case b.openUntil.IsZero():
		return Closed
	case b.probing || !b.now().Before(b.openUntil):
		return HalfOpen
	default:
		return Open
	}
}

// Transport applies the policy around Base.
type Transport struct {
	Base    http.RoundTripper
	policy  Policy
	breaker *Breaker
	sleep   func(context.Context, time.Duration) error
	retried func()
}

// Options are test and telemetry hooks; zero values use the real clock.
type Options struct {
	Now     func() time.Time
	Jitter  func(lo, hi time.Duration) time.Duration
	Sleep   func(context.Context, time.Duration) error
	Changed func(State) // breaker transitions
	Retried func()      // each retry actually sent
}

func New(base http.RoundTripper, p Policy, o Options) (*Transport, error) {
	if base == nil || !p.valid() {
		return nil, ErrPolicy
	}
	b := &Breaker{policy: p, now: o.Now, jitter: o.Jitter, changed: o.Changed}
	if b.now == nil {
		b.now = time.Now
	}
	if b.jitter == nil {
		b.jitter = jitter
	}
	t := &Transport{Base: base, policy: p, breaker: b, sleep: o.Sleep, retried: o.Retried}
	if t.sleep == nil {
		t.sleep = func(ctx context.Context, d time.Duration) error {
			timer := time.NewTimer(d)
			defer timer.Stop()
			select {
			case <-timer.C:
				return nil
			case <-ctx.Done():
				return ctx.Err()
			}
		}
	}
	return t, nil
}

func (t *Transport) Breaker() *Breaker { return t.breaker }

// CloseIdleConnections lets http.Client.CloseIdleConnections reach Base.
func (t *Transport) CloseIdleConnections() {
	if c, ok := t.Base.(interface{ CloseIdleConnections() }); ok {
		c.CloseIdleConnections()
	}
}

// NeverSent reports a failure that happened before any request byte could
// reach the upstream: the dial was refused, timed out or found no route.
func NeverSent(err error) bool {
	var op *net.OpError
	if errors.As(err, &op) && op.Op == "dial" {
		return true
	}
	var dns *net.DNSError
	return errors.As(err, &dns)
}

func replayable(r *http.Request) bool {
	return r.Body == nil || r.Body == http.NoBody || r.GetBody != nil
}

// attempt derives the attempt's context: the caller's, ending Reserve before
// the caller's deadline. The deadline is re-read every check interval because a
// moving deadline (httpapi.MovingDeadline) is brought forward when an upload
// ends. release stops the watch; call it when the response body is closed.
func (t *Transport) attempt(r *http.Request) (*http.Request, context.Context, func()) {
	if t.policy.Reserve <= 0 {
		return r, r.Context(), func() {}
	}
	parent := r.Context()
	ctx, cancel := context.WithCancelCause(parent)
	var mu sync.Mutex
	var timer *time.Timer
	stopped := false
	var check func()
	check = func() {
		mu.Lock()
		defer mu.Unlock()
		if stopped {
			return
		}
		wait := checkInterval
		if d, ok := parent.Deadline(); ok {
			left := time.Until(d) - t.policy.Reserve
			if left <= 0 {
				cancel(ErrDeadline)
				return
			}
			wait = min(wait, left)
		}
		timer = time.AfterFunc(wait, check)
	}
	check()
	return r.WithContext(ctx), ctx, func() {
		mu.Lock()
		stopped = true
		if timer != nil {
			timer.Stop()
		}
		mu.Unlock()
		cancel(nil)
	}
}

const checkInterval = 250 * time.Millisecond

type releasing struct {
	io.ReadCloser
	once    sync.Once
	release func()
}

func (b *releasing) Close() error {
	err := b.ReadCloser.Close()
	b.once.Do(b.release)
	return err
}

func (t *Transport) RoundTrip(r *http.Request) (*http.Response, error) {
	done, err := t.breaker.Allow()
	if err != nil {
		return nil, err
	}
	out, ctx, release := t.attempt(r)
	res, err := t.Base.RoundTrip(out)
	if err != nil && t.policy.Attempts > 1 && NeverSent(err) && replayable(r) && ctx.Err() == nil {
		if pause := t.sleep(ctx, t.breaker.jitter(t.policy.RetryMin, t.policy.RetryMax)); pause == nil {
			retry := out.Clone(ctx)
			if r.GetBody != nil {
				if retry.Body, err = r.GetBody(); err != nil {
					release()
					done(Failed)
					return nil, err
				}
			}
			if t.retried != nil {
				t.retried()
			}
			res, err = t.Base.RoundTrip(retry)
		}
	}
	if err != nil && errors.Is(context.Cause(ctx), ErrDeadline) && r.Context().Err() == nil {
		err = fmt.Errorf("%w: %w", ErrDeadline, err)
	}
	switch {
	case err == nil:
		done(Succeeded)
	case r.Context().Err() != nil:
		done(Abandoned) // the caller's own cancellation is not the upstream failing
	default:
		done(Failed)
	}
	if err != nil {
		release()
		return nil, err
	}
	if res.Body == nil {
		res.Body = http.NoBody
	}
	res.Body = &releasing{ReadCloser: res.Body, release: release}
	return res, nil
}
