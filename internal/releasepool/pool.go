// Package releasepool coordinates bounded public graph/tile/search adapters.
// The trusted host supplies already verified adapters. Default product services
// do not mount this engineering boundary; private projection is not an adapter.
package releasepool

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"sync"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/releases"
)

var (
	ErrUnavailable = errors.New("RELEASE_UNAVAILABLE")
	ErrReload      = errors.New("RELEASE_RELOAD_REQUIRED")
	ErrBusy        = errors.New("RELEASE_BUSY")
	ErrContext     = errors.New("RELEASE_CONTEXT_MISMATCH")
)

const MaxSets = 4
const MaxInflight = 32
const MaxQueued = 32
const MaxQueueWait = 250 * time.Millisecond

// Registry is an admission and publication authority, not a caller-supplied pin.
// Current uses the active CAS revision; Lookup uses the candidate review revision.
type Registry interface {
	Current(context.Context) (releases.Snapshot, error)
	Lookup(context.Context, string) (releases.Snapshot, error)
}

// AtomicAdmissionRegistry supplies one fresh transaction for initial publication,
// selected-set admission and durable retention. Final serving fences stay live.
type AtomicAdmissionRegistry interface {
	DurableRegistry
	AcquireSnapshot(context.Context, string, time.Duration) (releases.ReadContext, error)
}

// DurableRegistry reconstructs publication eligibility and the remaining session
// window across hosts/restarts. A duration of zero means never published,
// expired, rejected or readmitted without a fresh explicit publication.
type DurableRegistry interface {
	Registry
	Retention(context.Context, string, time.Duration) (time.Duration, error)
}

// Backend contains only public operations. Components must identify the exact
// decoded artifacts used by the process. Probe must honor its context and check
// real readiness; a matching descriptor alone cannot attest native semantics.
type Backend struct {
	Components map[string]releases.Ref
	// SourceTime is the verified effective time of the adapter's own source.
	// It is optional for older adapters without this published provenance.
	SourceTime string
	Probe      func(context.Context) error
	Handler    http.Handler
	// Drain must stop and reap owned external readers before returning success.
	// It must honor ctx and be idempotent on retry. Failure keeps retirement
	// fenced; Close and a trusted retirement action cannot run before drain.
	Drain func(context.Context) error
	Close func()
}

var serviceKinds = map[string][]string{
	"graph":  {"graph", "profiles", "bindings", "controls"},
	"tiles":  {"tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"},
	"search": {"search", "poi"},
}

// Postal is an optional public capability for retained three-service clients.
// Configured application startup always supplies it; unknown adapters refuse.
func kinds(service string) []string {
	if service == "postal" {
		return []string{"coverage", "postal", "adjacency"}
	}
	return serviceKinds[service]
}
func services(backends map[string]Backend) []string {
	out := []string{"graph", "tiles", "search"}
	if _, ok := backends["postal"]; ok {
		out = append(out, "postal")
	}
	return out
}

type entry struct {
	snapshot                 releases.Snapshot
	backends                 map[string]Backend
	seen                     bool
	until                    time.Time
	inflight                 int
	waiting                  int
	capacity                 chan struct{}
	retirementActionRequired bool
	adaptersClosed           bool
}

type Manager struct {
	mu                   sync.Mutex
	registry             Registry
	preflight            *preflightGate
	window, requestLimit time.Duration
	clock                func() time.Time
	sets                 map[string]*entry
	retiring             map[string]*entry
	retirementRunning    map[string]bool
	active               string
	revision             int64
}

// New freezes an engineering retention policy. No eviction or active fallback is
// automatic. All dependencies and callbacks must honor the request deadline.
func New(reg Registry, window, requestLimit time.Duration) (*Manager, error) {
	if reg == nil || window < time.Second || window > 24*time.Hour || requestLimit < time.Millisecond || requestLimit > 30*time.Second {
		return nil, ErrContext
	}
	return &Manager{registry: reg, preflight: newPreflightGate(), window: window, requestLimit: requestLimit, clock: time.Now, sets: map[string]*entry{}, retiring: map[string]*entry{}, retirementRunning: map[string]bool{}}, nil
}

func copySnapshot(s releases.Snapshot) releases.Snapshot {
	if s.Manifest != nil {
		m := *s.Manifest
		m.Components = make(map[string]releases.Ref, len(s.Manifest.Components))
		for k, v := range s.Manifest.Components {
			m.Components[k] = v
		}
		s.Manifest = &m
	}
	return s
}

func valid(s releases.Snapshot) bool {
	if s.Manifest == nil || s.Manifest.Validate() != nil || s.Revision < 1 {
		return false
	}
	raw, _ := json.Marshal(s.Manifest)
	hash := sha256.Sum256(raw)
	return s.SHA256 == hex.EncodeToString(hash[:])
}

// Warm resolves admission independently and probes all three adapters before
// registering the entire set. A partial or failed warm never changes serving.
// Warm is host-owned and serialized by the host; concurrent calls still cannot
// replace a registered set or exceed the cap. Reuse requires explicit retirement.
func (m *Manager) Warm(parent context.Context, hash string, backends map[string]Backend) error {
	ctx, cancel := context.WithTimeout(parent, m.requestLimit)
	defer cancel()
	s, err := m.registry.Lookup(ctx, hash)
	if err != nil {
		return err
	}
	if !valid(s) || s.SHA256 != hash || (len(backends) != 3 && len(backends) != 4) {
		return ErrContext
	}
	frozen := make(map[string]Backend, len(backends))
	if len(services(backends)) != len(backends) {
		return ErrContext
	}
	for _, service := range services(backends) {
		b, ok := backends[service]
		kinds := kinds(service)
		if !ok || b.Probe == nil || b.Handler == nil || len(b.Components) != len(kinds) {
			return ErrContext
		}
		refs := make(map[string]releases.Ref, len(kinds))
		for _, k := range kinds {
			if b.Components[k] != s.Manifest.Components[k] {
				return ErrContext
			}
			refs[k] = b.Components[k]
		}
		b.Components = refs
		if err = b.Probe(ctx); err != nil {
			// The caller learns which service refused, and whether time ran out, but not the backend's own text.
			if ctx.Err() != nil {
				return fmt.Errorf("%w: %s probe ran out of time", ErrUnavailable, service)
			}
			return fmt.Errorf("%w: %s probe refused", ErrUnavailable, service)
		}
		frozen[service] = b
	}
	if ctx.Err() != nil {
		return ErrUnavailable
	}
	check, err := m.registry.Lookup(ctx, hash)
	if err != nil || !same(s, check) {
		return ErrContext
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	if _, exists := m.sets[hash]; exists || m.retiring[hash] != nil {
		return ErrContext
	}
	if len(m.sets)+len(m.retiring) >= MaxSets {
		return ErrBusy
	}
	m.sets[hash] = &entry{snapshot: copySnapshot(s), backends: frozen}
	return nil
}

func same(a, b releases.Snapshot) bool {
	return valid(b) && a.SHA256 == b.SHA256 && a.Revision == b.Revision && a.Synthetic == b.Synthetic
}

// sync observes a complete durable CAS publication. Older observations cannot
// undo a newer switch. Missing warmed adapters produce unavailability, never a
// fallback to a different release. Retention starts when the old set is replaced.
func (m *Manager) sync(ctx context.Context) error {
	s, err := m.registry.Current(ctx)
	if err != nil {
		return ErrUnavailable
	}
	return m.observePublication(s)
}
func (m *Manager) observePublication(s releases.Snapshot) error {
	if s.SHA256 != "" && !valid(s) {
		return ErrContext
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	if s.Revision < m.revision {
		return ErrUnavailable
	}
	if s.Revision == m.revision && s.SHA256 != m.active {
		return ErrContext
	}
	if s.SHA256 != m.active {
		if old := m.sets[m.active]; old != nil {
			old.until = m.clock().Add(m.window)
		}
		m.active = s.SHA256
	}
	m.revision = s.Revision
	if e := m.sets[m.active]; e != nil {
		e.seen = true
		e.until = time.Time{}
	}
	return nil
}

// Lease holds one whole set for a multi-service request chain. Call Close.
// Returning a snapshot always copies its mutable maps.
type Lease struct {
	manager    *Manager
	entry      *entry
	ctx        context.Context
	cancel     context.CancelFunc
	once       sync.Once
	operations sync.RWMutex
	closed     atomic.Bool
}

func (l *Lease) Snapshot() releases.Snapshot { return copySnapshot(l.entry.snapshot) }
func (l *Lease) Context() context.Context    { return l.ctx }
func (l *Lease) Close() {
	l.once.Do(func() {
		l.closed.Store(true)
		l.cancel()
		l.operations.Lock()
		defer l.operations.Unlock()
		l.manager.mu.Lock()
		l.entry.inflight--
		if l.entry.capacity != nil {
			close(l.entry.capacity)
			l.entry.capacity = nil
		}
		l.manager.mu.Unlock()
	})
}

func (m *Manager) Acquire(parent context.Context, hash string) (lease *Lease, resultErr error) {
	observation := newFlowObservation("release_acquire")
	defer func() { observation.finish(parent, resultErr) }()
	explicit := hash != ""
	ctx, cancel := context.WithTimeout(parent, m.requestLimit)
	atomic, combined := m.registry.(AtomicAdmissionRegistry)
	var initial releases.ReadContext
	beganAdmission := m.clock()
	if combined {
		queuedAt := time.Now()
		release, ok := m.preflight.acquire(ctx)
		if !ok {
			admissionFailure(ctx, queuedAt, "preflight_queue", "bounded_capacity_unavailable")
			err := ErrBusy
			if ctx.Err() != nil {
				err = ErrUnavailable
			}
			cancel()
			return nil, err
		}
		var err error
		observation.next(1)
		// Retention's local countdown starts after waiting, immediately before
		// the actual fresh transaction; queue time never extends its result.
		beganAdmission = m.clock()
		initial, err = atomic.AcquireSnapshot(ctx, hash, m.window)
		release()
		observation.next(2)
		if err != nil || ctx.Err() != nil {
			cancel()
			return nil, ErrUnavailable
		}
		if err = m.observePublication(initial.Current); err != nil {
			cancel()
			return nil, err
		}
	} else {
		observation.next(1)
		if err := m.sync(ctx); err != nil {
			cancel()
			return nil, err
		}
		observation.next(2)
	}
	waited := false
	m.mu.Lock()
	if hash == "" {
		hash = m.active
	}
	if m.sets[hash] == nil {
		m.mu.Unlock()
		cancel()
		if explicit {
			return nil, ErrReload
		}
		return nil, ErrUnavailable
	}
	// Publication history belongs to the durable registry. Native I/O remains
	// outside the manager lock. Start the local countdown before the query so
	// its latency cannot extend a database-owned expiry.
	if durable, ok := m.registry.(DurableRegistry); ok && hash != "" {
		m.mu.Unlock()
		began := m.clock()
		started := time.Now()
		var remaining time.Duration
		var err error
		if combined {
			began = beganAdmission
			remaining = initial.Remaining
		} else {
			remaining, err = durable.Retention(ctx, hash, m.window)
		}
		if err != nil || ctx.Err() != nil {
			cause := "journal_unavailable"
			if ctx.Err() != nil {
				cause = "context_unavailable"
			}
			retentionFailure(ctx, started, "acquire", cause)
			cancel()
			return nil, ErrUnavailable
		}
		m.mu.Lock()
		if remaining <= 0 || remaining > m.window || !m.clock().Before(began.Add(remaining)) {
			retentionFailure(ctx, started, "acquire", "publication_ineligible")
			m.mu.Unlock()
			cancel()
			return nil, ErrReload
		}
		if e := m.sets[hash]; e != nil {
			e.seen = true
			if hash != m.active {
				e.until = began.Add(remaining)
			}
		}
	}
	e := m.sets[hash]
	if e == nil {
		m.mu.Unlock()
		cancel()
		if explicit {
			return nil, ErrReload
		}
		return nil, ErrUnavailable
	}
	if !e.seen || (hash != m.active && !m.clock().Before(e.until)) {
		m.mu.Unlock()
		cancel()
		return nil, ErrReload
	}
	if e.inflight >= MaxInflight {
		observation.next(3)
		if e.waiting >= MaxQueued {
			m.mu.Unlock()
			cancel()
			return nil, ErrBusy
		}
		waited = true
		e.waiting++
		deadline := time.Now().Add(MaxQueueWait)
		timer := time.NewTimer(MaxQueueWait)
		for e.inflight >= MaxInflight {
			if e.capacity == nil {
				e.capacity = make(chan struct{})
			}
			wake := e.capacity
			m.mu.Unlock()
			timedOut := false
			select {
			case <-wake:
			case <-ctx.Done():
			case <-timer.C:
				timedOut = true
			}
			m.mu.Lock()
			if timedOut || !time.Now().Before(deadline) || ctx.Err() != nil || m.sets[hash] != e {
				e.waiting--
				timer.Stop()
				cause := ErrBusy
				if ctx.Err() != nil || m.sets[hash] != e {
					cause = ErrUnavailable
				}
				m.mu.Unlock()
				cancel()
				return nil, cause
			}
		}
		e.waiting--
		timer.Stop()
		// Waiting owns no backend lease. Recheck current local eligibility and
		// then the original fresh authority lookup before executing anything.
		if !e.seen || (hash != m.active && !m.clock().Before(e.until)) {
			m.mu.Unlock()
			cancel()
			return nil, ErrReload
		}
	}
	e.inflight++
	m.mu.Unlock()
	observation.next(4)
	l := &Lease{manager: m, entry: e, ctx: ctx, cancel: cancel}
	s := initial.Selected
	var err error
	if !combined || waited {
		s, err = m.registry.Lookup(ctx, hash)
	}
	if err != nil || !same(e.snapshot, s) || ctx.Err() != nil {
		l.Close()
		return nil, ErrUnavailable
	}
	observation.next(5)
	return l, nil
}

// Retire closes adapters only after the supported session window and every
// bounded in-flight chain finish. Active sets and never-used warm candidates
// require separate handling. No data or user records are deleted.
func (m *Manager) Retire(parent context.Context, hash string) error {
	ctx, cancel := context.WithTimeout(parent, releases.MaxRetirementDuration)
	defer cancel()
	request, finishRequest := context.WithTimeout(ctx, m.requestLimit)
	err := m.sync(request)
	finishRequest()
	if err != nil {
		return err
	}
	if _, ok := m.registry.(DurableRegistry); ok {
		guard, ok := m.registry.(interface {
			WhileRetirableGuard(context.Context, string, time.Duration, func(context.Context, func() error) error) error
		})
		if !ok {
			return ErrUnavailable
		}
		started := time.Now()
		attempt := &retirementAttempt{}
		err := guard.WhileRetirableGuard(ctx, hash, m.window, func(drain context.Context, check func() error) error {
			return m.retireEntry(drain, hash, true, nil, check, attempt)
		})
		m.finishRetirement(hash, attempt, err == nil)
		if errors.Is(err, releases.ErrGate) {
			return ErrBusy
		}
		if err != nil && err != ErrBusy && err != ErrContext {
			retentionFailure(ctx, started, "retire", "journal_unavailable")
			return ErrUnavailable
		}
		return err
	}
	return m.retireEntry(ctx, hash, false, nil, nil, nil)
}

// RetireWith keeps local re-warming fenced through a trusted retirement action.
// It requires the durable publication guard. The action must independently check
// file ownership, shared/saved references and external engine readers; a local
// adapter drain alone never authorizes file deletion. The callback must honor ctx
// and cannot publish. Failure retains the fence, and a later call can retry the
// action without closing an adapter twice. No HTTP endpoint exposes this API.
func (m *Manager) RetireWith(parent context.Context, hash string, action func(context.Context, releases.Snapshot) error) (err error) {
	started := time.Now()
	defer func() {
		if err != nil {
			cause := "retirement_unavailable"
			if errors.Is(err, ErrBusy) {
				cause = "references_busy"
			}
			if parent.Err() != nil {
				cause = "context_unavailable"
			}
			retentionFailure(parent, started, "retirement_action", cause)
		}
	}()
	if action == nil {
		return ErrContext
	}
	guard, ok := m.registry.(interface {
		WhileRetirableGuard(context.Context, string, time.Duration, func(context.Context, func() error) error) error
	})
	if _, durable := m.registry.(DurableRegistry); !ok || !durable {
		return ErrUnavailable
	}
	ctx, cancel := context.WithTimeout(parent, releases.MaxRetirementDuration)
	defer cancel()
	request, finishRequest := context.WithTimeout(ctx, m.requestLimit)
	err = m.sync(request)
	finishRequest()
	if err != nil {
		return err
	}
	attempt := &retirementAttempt{}
	err = guard.WhileRetirableGuard(ctx, hash, m.window, func(drain context.Context, check func() error) error {
		return m.retireEntry(drain, hash, true, action, check, attempt)
	})
	m.finishRetirement(hash, attempt, err == nil)
	if errors.Is(err, releases.ErrGate) {
		return ErrBusy
	}
	return err
}

// A guarded attempt keeps its local fence until the durable guard has returned,
// including the guard's final connection check after the callback completes.
type retirementAttempt struct{ entry *entry }

func (m *Manager) finishRetirement(hash string, attempt *retirementAttempt, success bool) {
	if attempt.entry == nil {
		return
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	delete(m.retirementRunning, hash)
	if success {
		delete(m.retiring, hash)
	}
}

func (m *Manager) retireEntry(ctx context.Context, hash string, durableExpired bool, action func(context.Context, releases.Snapshot) error, check func() error, attempt *retirementAttempt) error {
	m.mu.Lock()
	if m.retirementRunning[hash] {
		m.mu.Unlock()
		return ErrBusy
	}
	e := m.sets[hash]
	if e == nil {
		e = m.retiring[hash]
	}
	if e == nil {
		m.mu.Unlock()
		return ErrContext
	}
	if ctx.Err() != nil {
		m.mu.Unlock()
		return ErrUnavailable
	}
	if e.retirementActionRequired && action == nil {
		m.mu.Unlock()
		return ErrBusy
	}
	if hash == m.active || e.inflight != 0 || (!durableExpired && e.seen && m.clock().Before(e.until)) {
		m.mu.Unlock()
		return ErrBusy
	}
	// Keep the tombstone visible before releasing the lock to close adapters.
	// Warm's final registration check sees it even if probing began earlier.
	if action != nil {
		e.retirementActionRequired = true
	}
	delete(m.sets, hash)
	m.retiring[hash] = e
	m.retirementRunning[hash] = true
	if attempt != nil {
		attempt.entry = e
	}
	m.mu.Unlock()
	success := false
	checkpoint := func() error {
		if ctx.Err() != nil {
			return ErrUnavailable
		}
		if check != nil && check() != nil {
			return ErrUnavailable
		}
		return nil
	}
	defer func() {
		if attempt != nil {
			return
		}
		m.mu.Lock()
		delete(m.retirementRunning, hash)
		if success {
			delete(m.retiring, hash)
		}
		m.mu.Unlock()
	}()
	if !e.adaptersClosed {
		for _, service := range services(e.backends) {
			if f := e.backends[service].Drain; f != nil {
				started := time.Now()
				if err := f(ctx); err != nil {
					retentionFailure(ctx, started, "native_drain", "reader_drain_unavailable")
					return ErrUnavailable
				}
			}
			if ctx.Err() != nil {
				return ErrUnavailable
			}
		}
		if err := checkpoint(); err != nil {
			return err
		}
		for _, service := range services(e.backends) {
			if f := e.backends[service].Close; f != nil {
				f()
			}
		}
		e.adaptersClosed = true
	}
	if err := checkpoint(); err != nil {
		return err
	}
	if action != nil {
		if err := action(ctx, copySnapshot(e.snapshot)); err != nil {
			return err
		}
	}
	if err := checkpoint(); err != nil {
		return err
	}
	success = true
	return nil
}
