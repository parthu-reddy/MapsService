package releasegraph

import (
	"context"
	"testing"
	"time"
)

// Distinct admission contract: one executing operation, one bounded waiter,
// prompt overload, cancellation/deadline recovery and idempotent release.
func TestOperationGateBoundsQueueAndRecovers(t *testing.T) {
	g := newOperationGate(50*time.Millisecond, 2)
	ctx := context.Background()
	first, ok := g.acquire(ctx)
	if !ok {
		t.Fatal("first refused")
	}
	cancelled, cancel := context.WithCancel(ctx)
	done := make(chan bool, 1)
	go func() {
		release, ok := g.acquire(cancelled)
		if ok {
			release()
		}
		done <- ok
	}()
	until := time.Now().Add(time.Second)
	for len(g.admitted) != 2 && time.Now().Before(until) {
		time.Sleep(time.Millisecond)
	}
	if len(g.admitted) != 2 {
		t.Fatal("waiter was not admitted")
	}
	if release, ok := g.acquire(ctx); ok {
		release()
		t.Fatal("unbounded waiter")
	}
	cancel()
	if <-done {
		t.Fatal("cancelled waiter executed")
	}
	start := time.Now()
	if release, ok := g.acquire(ctx); ok {
		release()
		t.Fatal("waiting operation overlapped active worker")
	}
	if elapsed := time.Since(start); elapsed < 40*time.Millisecond || elapsed > time.Second {
		t.Fatal("queue deadline", elapsed)
	}
	first()
	first()
	final, ok := g.acquire(ctx)
	if !ok {
		t.Fatal("capacity leaked")
	}
	final()
	if len(g.admitted) != 0 || len(g.active) != 0 {
		t.Fatal("gate remains occupied")
	}
}
