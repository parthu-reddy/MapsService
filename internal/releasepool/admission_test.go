package releasepool

import (
	"context"
	"sync"
	"testing"
	"time"
)

// Distinct admission contract: a short bounded wait must not expand executing
// leases, detach cancellation, skip a fresh revocation check or leak slots.
func TestReleaseAdmissionBoundsWaitersCancellationAndRecovery(t *testing.T) {
	m, _, ss := setup(t)
	warm(t, m, ss[0])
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
	var wg sync.WaitGroup
	results := make(chan *Lease, MaxQueued)
	cancels := make([]context.CancelFunc, MaxQueued)
	for i := range cancels {
		ctx, cancel := context.WithCancel(context.Background())
		cancels[i] = cancel
		wg.Add(1)
		go func() { defer wg.Done(); l, _ := m.Acquire(ctx, ""); results <- l }()
	}
	defer func() {
		for _, c := range cancels {
			c()
		}
		wg.Wait()
		close(results)
		for l := range results {
			if l != nil {
				l.Close()
			}
		}
	}()
	waitFor := func(want int) {
		t.Helper()
		until := time.Now().Add(time.Second)
		for time.Now().Before(until) {
			m.mu.Lock()
			n := m.sets[ss[0].SHA256].waiting
			m.mu.Unlock()
			if n == want {
				return
			}
			time.Sleep(time.Millisecond)
		}
		t.Fatal("waiter count missing", want)
	}
	waitFor(MaxQueued)
	started := time.Now()
	if _, e := m.Acquire(context.Background(), ""); e != ErrBusy {
		t.Fatal("overflow accepted", e)
	}
	if time.Since(started) > 100*time.Millisecond {
		t.Fatal("full queue did not refuse promptly")
	}
	cancels[0]()
	waitFor(MaxQueued - 1)
	active[0].Close()
	var admitted *Lease
	until := time.After(time.Second)
	for admitted == nil {
		select {
		case admitted = <-results:
		case <-until:
			t.Fatal("released capacity not reused")
		}
	}
	defer admitted.Close()
	m.mu.Lock()
	n := m.sets[ss[0].SHA256].inflight
	m.mu.Unlock()
	if n != MaxInflight {
		t.Fatal("executing lease cap changed", n)
	}
}
func TestReleaseQueuedAdmissionRechecksWithdrawalAndDeadline(t *testing.T) {
	m, r, ss := setup(t)
	warm(t, m, ss[0])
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
		n := m.sets[ss[0].SHA256].waiting
		m.mu.Unlock()
		if n == 1 {
			break
		}
		if time.Now().After(until) {
			t.Fatal("waiter absent")
		}
		time.Sleep(time.Millisecond)
	}
	r.mu.Lock()
	r.denied[ss[0].SHA256] = true
	r.mu.Unlock()
	active[0].Close()
	if e := <-result; e != ErrUnavailable {
		t.Fatal("queued withdrawal bypassed", e)
	}
	r.mu.Lock()
	r.denied[ss[0].SHA256] = false
	r.mu.Unlock()
	replacement, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	defer replacement.Close()
	started := time.Now()
	if l, e := m.Acquire(context.Background(), ""); e != ErrBusy {
		if l != nil {
			l.Close()
		}
		t.Fatal("wait deadline bypassed", e)
	}
	if elapsed := time.Since(started); elapsed < 200*time.Millisecond || elapsed > time.Second {
		t.Fatal("unbounded or premature wait", elapsed)
	}
	m.mu.Lock()
	waiters := m.sets[ss[0].SHA256].waiting
	m.mu.Unlock()
	if waiters != 0 {
		t.Fatal("timed-out waiter leaked", waiters)
	}
}
