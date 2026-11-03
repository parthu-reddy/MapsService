package releasepool

import (
	"context"
	"mapsservice.local/maps/internal/releases"
	"net/http/httptest"
	"sync"
	"testing"
	"time"
)

type blockedInitialRegistry struct {
	*atomicRegistry
	block   chan struct{}
	entered chan struct{}
}

func (r *blockedInitialRegistry) AcquireSnapshot(ctx context.Context, h string, window time.Duration) (releases.ReadContext, error) {
	if r.block != nil {
		// A waiter can receive the released capacity just before cancellation.
		// Its test notification must honour that cancellation too; otherwise
		// a full notification channel strands wg.Wait during fixture cleanup.
		select {
		case r.entered <- struct{}{}:
		case <-ctx.Done():
			return releases.ReadContext{}, ctx.Err()
		}
		select {
		case <-r.block:
		case <-ctx.Done():
			return releases.ReadContext{}, ctx.Err()
		}
	}
	return r.atomicRegistry.AcquireSnapshot(ctx, h, window)
}
func TestPreflightGateKeepsFinalFenceAvailableAndBoundsPendingWork(t *testing.T) {
	_, base, ss := setup(t)
	r := &blockedInitialRegistry{atomicRegistry: &atomicRegistry{registry: base}, entered: make(chan struct{}, MaxPreflightActive)}
	m, e := New(r, time.Minute, 5*time.Second)
	if e != nil {
		t.Fatal(e)
	}
	warm(t, m, ss[0])
	serving, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	defer serving.Close()
	r.block = make(chan struct{})
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	var wg sync.WaitGroup
	for range MaxPreflightPending {
		wg.Add(1)
		go func() {
			defer wg.Done()
			l, _ := m.Acquire(ctx, "")
			if l != nil {
				l.Close()
			}
		}()
	}
	defer func() { cancel(); wg.Wait() }()
	until := time.Now().Add(time.Second)
	for (len(m.preflight.pending) != MaxPreflightPending || len(r.entered) != MaxPreflightActive) && time.Now().Before(until) {
		time.Sleep(time.Millisecond)
	}
	if len(m.preflight.pending) != MaxPreflightPending || len(r.entered) != MaxPreflightActive {
		t.Fatal("preflight bound not reached", len(m.preflight.pending), len(r.entered))
	}
	started := time.Now()
	if l, e := m.Acquire(context.Background(), ""); e != ErrBusy {
		if l != nil {
			l.Close()
		}
		t.Fatal("preflight overflow accepted", e)
	}
	if time.Since(started) > 100*time.Millisecond {
		t.Fatal("overflow did not refuse promptly")
	}
	finalBefore := r.lookups.Load()
	w := httptest.NewRecorder()
	serving.Serve(w, httptest.NewRequest("GET", "/style.json", nil), "tiles")
	if w.Code != 200 || r.lookups.Load() != finalBefore+1 {
		t.Fatal("blocked initial reads starved final fence", w.Code)
	}
	cancel()
	wg.Wait()
	if len(m.preflight.pending) != 0 || len(m.preflight.active) != 0 || len(r.entered) != MaxPreflightActive {
		t.Fatal("cancelled queue leaked or executed extra initial reads")
	}
}
func TestPreflightWaitDeadlineAndCancelledCapacityRecover(t *testing.T) {
	g := newPreflightGate()
	one, ok := g.acquire(context.Background())
	if !ok {
		t.Fatal("first refused")
	}
	defer one()
	two, ok := g.acquire(context.Background())
	if !ok {
		t.Fatal("second refused")
	}
	defer two()
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if release, ok := g.acquire(ctx); ok {
		release()
		t.Fatal("cancelled request entered")
	}
	started := time.Now()
	if release, ok := g.acquire(context.Background()); ok {
		release()
		t.Fatal("waiter overlapped occupied transaction capacity")
	}
	if elapsed := time.Since(started); elapsed < 900*time.Millisecond || elapsed > 2*time.Second {
		t.Fatal("unbounded or premature deadline", elapsed)
	}
	one()
	one()
	release, ok := g.acquire(context.Background())
	if !ok {
		t.Fatal("capacity did not recover")
	}
	release()
	if len(g.pending) != 1 || len(g.active) != 1 {
		t.Fatal("deadline leaked pending slot")
	}
}
