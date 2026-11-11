// Package recoveryfence prevents protected Maps responses from escaping a
// restored process before its owning security reconciliation has completed.
// It is a trusted composition boundary, not an identity or recovery service.
package recoveryfence

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log/slog"
	"sync"
	"time"
)

type Scope uint8

const (
	Areas Scope = iota + 1
	Roads
	Controls
	Jobs
)

func (s Scope) String() string {
	switch s {
	case Areas:
		return "areas"
	case Roads:
		return "roads"
	case Controls:
		return "controls"
	case Jobs:
		return "jobs"
	default:
		return "unknown"
	}
}

var ErrFenced = errors.New("recovery security reconciliation required")
var ErrConfiguration = errors.New("invalid recovery fence configuration")

// Ticket is process-owned, non-serializable and invalid after Close or restart.
// Request headers/body and a restored database can never choose this ticket.
type Ticket struct {
	boot       [16]byte
	generation uint64
}

type Fence struct {
	mu         sync.RWMutex
	boot       [16]byte
	generation uint64
	open       map[Scope]bool
	reviewing  map[Scope]Ticket
	requests   map[*context.CancelFunc]struct{}
	lifetime   context.Context
	cancel     context.CancelFunc
	logger     *slog.Logger
	slots      chan struct{}
	maxBytes   int
}

// New starts every configured scope closed. Never restore an "open" flag from
// the data backup. Each process must perform current trusted checks explicitly.
// maxBytes bounds each buffered response; concurrentResponses bounds aggregate
// retained payload memory. These are deployment configuration, not query values.
func New(scopes []Scope, maxBytes, concurrentResponses int, logger *slog.Logger) (*Fence, error) {
	if len(scopes) == 0 || len(scopes) > 4 || maxBytes < 1 || maxBytes > 10000512 || concurrentResponses < 1 || concurrentResponses > 16 || maxBytes*concurrentResponses > 20001024 {
		return nil, ErrConfiguration
	}
	if logger == nil {
		logger = slog.Default()
	}
	f := &Fence{open: map[Scope]bool{}, reviewing: map[Scope]Ticket{}, requests: make(map[*context.CancelFunc]struct{}, concurrentResponses), generation: 1, logger: logger, slots: make(chan struct{}, concurrentResponses), maxBytes: maxBytes}
	if _, err := rand.Read(f.boot[:]); err != nil {
		return nil, ErrConfiguration
	}
	for _, scope := range scopes {
		if scope < Areas || scope > Jobs {
			return nil, ErrConfiguration
		}
		if _, duplicate := f.open[scope]; duplicate {
			return nil, ErrConfiguration
		}
		f.open[scope] = false
	}
	f.lifetime, f.cancel = context.WithCancel(context.Background())
	return f, nil
}

func (f *Fence) Ticket() Ticket {
	f.mu.RLock()
	defer f.mu.RUnlock()
	return Ticket{f.boot, f.generation}
}

// Close cancels in-flight protected work and closes every scope monotonically.
// It waits for an already-started final write to finish. After Close returns,
// an old generation cannot begin publishing bytes or re-open a scope.
func (f *Fence) Close() Ticket {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.cancel()
	for cancel := range f.requests {
		(*cancel)()
	}
	clear(f.requests)
	f.generation++
	for scope := range f.open {
		f.open[scope] = false
	}
	f.lifetime, f.cancel = context.WithCancel(context.Background())
	return Ticket{f.boot, f.generation}
}

func (f *Fence) Ready(scope Scope) bool {
	f.mu.RLock()
	defer f.mu.RUnlock()
	return f.open[scope]
}

// Review callbacks are trusted owning application code. They must independently
// acquire/check current authority and durable security history outside the
// restored data's lost-write window, invalidate affected credentials/projections,
// and verify effective resource/control state before returning nil. No request
// data, RPO compliance, login success or missing tombstone can substitute for a
// callback. Callbacks must be idempotent and honor cancellation; there is no retry.
type Review struct {
	ReconcileHistory func(context.Context) error
	Invalidate       func(context.Context) error
	VerifyCurrent    func(context.Context) error
}

// Reconcile releases one scope only after all three current checks succeed.
// An absent or unprovable history source leaves it closed. Repeating a completed
// release in the same generation is idempotent and never repeats domain effects.
func (f *Fence) Reconcile(ctx context.Context, ticket Ticket, scope Scope, review Review) error {
	return f.review(ctx, ticket, scope, "history", review.ReconcileHistory, review.Invalidate, review.VerifyCurrent)
}

// Reapprove is the explicit unknown-history alternative. The owning callback
// must require a currently authorized administrator's resource/scope decision;
// this package deliberately exposes no HTTP endpoint or credential parser.
// Reapproval is never selected automatically after a failed history check.
func (f *Fence) Reapprove(ctx context.Context, ticket Ticket, scope Scope, approve, invalidate, verify func(context.Context) error) error {
	return f.review(ctx, ticket, scope, "reapproval", approve, invalidate, verify)
}

func (f *Fence) review(parent context.Context, ticket Ticket, scope Scope, mode string, first, invalidate, verify func(context.Context) error) error {
	started, stage := time.Now(), mode
	run := correlation()
	if first == nil || invalidate == nil || verify == nil {
		f.log(scope, "configuration", run, started, "review_missing")
		return ErrFenced
	}
	f.mu.Lock()
	_, configured := f.open[scope]
	current, opened, lifetime := ticket == (Ticket{f.boot, f.generation}), f.open[scope], f.lifetime
	_, busy := f.reviewing[scope]
	canceled := parent.Err() != nil
	if configured && current && !opened && !busy && !canceled {
		f.reviewing[scope] = ticket
	}
	f.mu.Unlock()
	if !configured || !current || canceled {
		f.log(scope, "admission", run, started, "stale_or_closed")
		return ErrFenced
	}
	if opened {
		return nil
	}
	if busy {
		f.log(scope, "admission", run, started, "review_in_progress")
		return ErrFenced
	}
	defer func() {
		f.mu.Lock()
		if f.reviewing[scope] == ticket {
			delete(f.reviewing, scope)
		}
		f.mu.Unlock()
	}()
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	stop := context.AfterFunc(lifetime, cancel)
	defer stop()
	for _, check := range []struct {
		name string
		call func(context.Context) error
	}{{mode, first}, {"invalidate", invalidate}, {"verify_current", verify}} {
		stage = check.name
		if ctx.Err() != nil || check.call(ctx) != nil || ctx.Err() != nil {
			f.log(scope, stage, run, started, "reconciliation_unavailable")
			return ErrFenced
		}
	}
	f.mu.Lock()
	defer f.mu.Unlock()
	if ticket != (Ticket{f.boot, f.generation}) || ctx.Err() != nil {
		f.log(scope, stage, run, started, "superseded")
		return ErrFenced
	}
	f.open[scope] = true
	return nil
}

func correlation() string {
	var id [16]byte
	if _, err := rand.Read(id[:]); err != nil {
		return "unavailable"
	}
	return hex.EncodeToString(id[:])
}

func (f *Fence) log(scope Scope, stage, run string, started time.Time, cause string) {
	if f.logger != nil {
		f.logger.Warn("recovery_fence", "operation", "recovery_fence", "stage", stage, "scope", scope.String(), "run_id", run, "elapsed_ms", time.Since(started).Milliseconds(), "error_kind", cause)
	}
}
