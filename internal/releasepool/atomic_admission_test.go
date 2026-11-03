package releasepool

import (
	"context"
	"mapsservice.local/maps/internal/releases"
	"net/http/httptest"
	"sync/atomic"
	"testing"
	"time"
)

type atomicRegistry struct {
	*registry
	acquisitions, lookups, currents, retentions atomic.Int64
}

func (r *atomicRegistry) Current(ctx context.Context) (releases.Snapshot, error) {
	r.currents.Add(1)
	return r.registry.Current(ctx)
}
func (r *atomicRegistry) Lookup(ctx context.Context, h string) (releases.Snapshot, error) {
	r.lookups.Add(1)
	return r.registry.Lookup(ctx, h)
}
func (r *atomicRegistry) Retention(context.Context, string, time.Duration) (time.Duration, error) {
	r.retentions.Add(1)
	return time.Minute, nil
}
func (r *atomicRegistry) AcquireSnapshot(ctx context.Context, h string, window time.Duration) (releases.ReadContext, error) {
	r.acquisitions.Add(1)
	current, e := r.registry.Current(ctx)
	if e != nil {
		return releases.ReadContext{}, e
	}
	if h == "" {
		h = current.SHA256
	}
	selected, e := r.registry.Lookup(ctx, h)
	if e != nil {
		return releases.ReadContext{}, e
	}
	return releases.ReadContext{Current: current, Selected: selected, Remaining: window}, nil
}
func TestAtomicAdmissionReusesOnlyInitialReadAndRetainsFinalFence(t *testing.T) {
	_, base, ss := setup(t)
	r := &atomicRegistry{registry: base}
	m, e := New(r, time.Minute, time.Second)
	if e != nil {
		t.Fatal(e)
	}
	warm(t, m, ss[0])
	r.lookups.Store(0)
	l, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	defer l.Close()
	if r.acquisitions.Load() != 1 || r.currents.Load() != 0 || r.lookups.Load() != 0 || r.retentions.Load() != 0 {
		t.Fatal("initial check repeated", r)
	}
	base.mu.Lock()
	base.denied[ss[0].SHA256] = true
	base.mu.Unlock()
	w := httptest.NewRecorder()
	l.Serve(w, httptest.NewRequest("GET", "/style.json", nil), "tiles")
	if w.Code != 503 || r.lookups.Load() != 1 {
		t.Fatal("final live fence skipped", w.Code, r.lookups.Load())
	}
}

func TestAtomicQueuedAdmissionStillChecksWithdrawalAfterWaiting(t *testing.T) {
	_, base, ss := setup(t)
	r := &atomicRegistry{registry: base}
	m, e := New(r, time.Minute, time.Second)
	if e != nil {
		t.Fatal(e)
	}
	warm(t, m, ss[0])
	r.lookups.Store(0)
	active := make([]*Lease, MaxInflight)
	for i := range active {
		l, e := m.Acquire(context.Background(), "")
		if e != nil {
			t.Fatal(e)
		}
		active[i] = l
	}
	defer func() {
		for _, l := range active {
			l.Close()
		}
	}()
	result := make(chan error, 1)
	go func() {
		l, e := m.Acquire(context.Background(), "")
		if l != nil {
			l.Close()
		}
		result <- e
	}()
	until := time.Now().Add(time.Second)
	for {
		m.mu.Lock()
		waiting := m.sets[ss[0].SHA256].waiting
		m.mu.Unlock()
		if waiting == 1 {
			break
		}
		if time.Now().After(until) {
			t.Fatal("atomic waiter missing")
		}
		time.Sleep(time.Millisecond)
	}
	base.mu.Lock()
	base.denied[ss[0].SHA256] = true
	base.mu.Unlock()
	active[0].Close()
	if e := <-result; e != ErrUnavailable || r.lookups.Load() != 1 {
		t.Fatal("postwait fresh withdrawal skipped", e, r.lookups.Load())
	}
	m.mu.Lock()
	waiting, inflight := m.sets[ss[0].SHA256].waiting, m.sets[ss[0].SHA256].inflight
	m.mu.Unlock()
	if waiting != 0 || inflight != MaxInflight-1 {
		t.Fatal("failed atomic admission leaked capacity", waiting, inflight)
	}
}
