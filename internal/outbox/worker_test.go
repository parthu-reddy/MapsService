package outbox

import (
	"context"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
)

func TestBackoffIsBoundedJitteredAndGrows(t *testing.T) {
	p := access.DispatchPolicy{MaxAttempts: 8, BaseDelay: time.Second, MaxDelay: time.Minute}
	for _, c := range []struct {
		failed   int
		low, top time.Duration
	}{
		{0, 0, 0},
		{1, 500 * time.Millisecond, time.Second},
		{2, time.Second, 2 * time.Second},
		{6, 16 * time.Second, 32 * time.Second},
		{7, 30 * time.Second, time.Minute},
		{40, 30 * time.Second, time.Minute},
		{1000, 30 * time.Second, time.Minute},
	} {
		for _, j := range []float64{0, 0.5, 0.999999, -3, 7} {
			p.Jitter = func() float64 { return j }
			if got := p.Backoff(c.failed); got < c.low || got > c.top {
				t.Fatalf("failed=%d jitter=%v: %v outside [%v,%v]", c.failed, j, got, c.low, c.top)
			}
		}
	}
	p.Jitter = func() float64 { return 0 }
	low := p.Backoff(3)
	p.Jitter = func() float64 { return 0.999 }
	if high := p.Backoff(3); high <= low {
		t.Fatal("jitter does not spread retries")
	}
	if (access.DispatchPolicy{MaxAttempts: 3}).Backoff(5) != 0 {
		t.Fatal("zero base delay must retry on the next tick")
	}
}

func TestDispatchRefusesInvalidPolicyBeforeDatabaseWork(t *testing.T) {
	s := access.Store{} // nil DB: any database use would panic
	noop := access.Sink(nil)
	for _, p := range []access.DispatchPolicy{
		{},
		{MaxAttempts: 101, MaxDelay: time.Second},
		{MaxAttempts: 3, BaseDelay: time.Minute, MaxDelay: time.Second},
		{MaxAttempts: 3, MaxDelay: 2 * time.Hour},
		{MaxAttempts: 3, BaseDelay: -1},
	} {
		if _, err := s.Dispatch(context.Background(), p, 1, s.InvalidationSink()); err != access.ErrDenied {
			t.Fatalf("%+v accepted: %v", p, err)
		}
	}
	ok := DefaultConfig().Policy
	for _, limit := range []int{0, 101} {
		if _, err := s.Dispatch(context.Background(), ok, limit, s.InvalidationSink()); err != access.ErrDenied {
			t.Fatalf("limit %d accepted", limit)
		}
	}
	if _, err := s.Dispatch(context.Background(), ok, 1, noop); err != access.ErrDenied {
		t.Fatal("nil sink accepted")
	}
}

func TestRunRefusesInvalidConfiguration(t *testing.T) {
	q := Queue{Name: "spatial"}
	good := DefaultConfig()
	if !good.valid() || good.Policy.MaxAttempts != 8 {
		t.Fatal("default config")
	}
	for _, c := range []Config{
		{Interval: time.Millisecond, Batch: 1, Policy: good.Policy},
		{Interval: 2 * time.Minute, Batch: 1, Policy: good.Policy},
		{Interval: time.Second, Batch: 0, Policy: good.Policy},
		{Interval: time.Second, Batch: 101, Policy: good.Policy},
	} {
		if Run(context.Background(), c, q) != ErrConfig {
			t.Fatalf("%+v accepted", c)
		}
	}
	if Run(context.Background(), good) != ErrConfig || Run(context.Background(), good, Queue{}) != ErrConfig {
		t.Fatal("missing or unnamed queue accepted")
	}
}
