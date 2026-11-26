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
package hop

import (
	"context"
	"errors"
	"math/rand/v2"
	"net"
	"net/http"
	"sync"
	"time"
)

// ErrOpen is returned without calling the upstream while the breaker is open.
var ErrOpen = errors.New("hop circuit open")

// ErrPolicy is returned by New for an unbounded or inconsistent policy.
var ErrPolicy = errors.New("invalid hop policy")

type Policy struct {
	Name               string
	Attempts           int           // 1 (no retry) or 2
	RetryMin, RetryMax time.Duration // jittered pause before the retry
	FailureThreshold   int           // consecutive transport failures that open the breaker
	OpenMin, OpenMax   time.Duration // jittered open interval before one probe
}

func (p Policy) valid() bool {
	return p.Name != "" && (p.Attempts == 1 || p.Attempts == 2) && p.RetryMin >= 0 && p.RetryMax >= p.RetryMin && p.RetryMax <= time.Second &&
		p.FailureThreshold >= 1 && p.FailureThreshold <= 100 && p.OpenMin > 0 && p.OpenMax >= p.OpenMin && p.OpenMax <= time.Minute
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

func (t *Transport) RoundTrip(r *http.Request) (*http.Response, error) {
	done, err := t.breaker.Allow()
	if err != nil {
		return nil, err
	}
	res, err := t.Base.RoundTrip(r)
	if err != nil && t.policy.Attempts > 1 && NeverSent(err) && replayable(r) && r.Context().Err() == nil {
		if pause := t.sleep(r.Context(), t.breaker.jitter(t.policy.RetryMin, t.policy.RetryMax)); pause == nil {
			retry := r.Clone(r.Context())
			if r.GetBody != nil {
				if retry.Body, err = r.GetBody(); err != nil {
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
	switch {
	case err == nil:
		done(Succeeded)
	case r.Context().Err() != nil:
		done(Abandoned) // the caller's own cancellation is not the upstream failing
	default:
		done(Failed)
	}
	return res, err
}
