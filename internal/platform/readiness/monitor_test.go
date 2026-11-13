package readiness

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func await(t *testing.T, predicate func() bool) {
	t.Helper()
	deadline := time.NewTimer(2 * time.Second)
	defer deadline.Stop()
	tick := time.NewTicker(time.Millisecond)
	defer tick.Stop()
	for !predicate() {
		select {
		case <-deadline.C:
			t.Fatal("bounded observation timed out")
		case <-tick.C:
		}
	}
}

func start(t *testing.T, m *Monitor) context.CancelFunc {
	t.Helper()
	ctx, cancel := context.WithCancel(context.Background())
	done := make(chan struct{})
	go func() { defer close(done); m.Run(ctx) }()
	t.Cleanup(func() {
		cancel()
		select {
		case <-done:
		case <-time.After(time.Second):
			t.Error("polling did not terminate")
		}
	})
	return cancel
}

func TestMonitorRecoveryAndRequestIsolation(t *testing.T) {
	logs := &transitionLog{}
	prior := slog.Default()
	slog.SetDefault(slog.New(slog.NewJSONHandler(logs, nil)))
	t.Cleanup(func() { slog.SetDefault(prior) })
	var available atomic.Bool
	var calls atomic.Int32
	probe := func(context.Context) error {
		calls.Add(1)
		if available.Load() {
			return nil
		}
		return errors.New("private-diagnostic-canary")
	}
	m, err := New([]Check{{"database", probe}}, 10*time.Millisecond, 10*time.Millisecond, 30*time.Millisecond)
	if err != nil {
		t.Fatal(err)
	}
	if m.Ready() {
		t.Fatal("ready before first observation")
	}
	cancel := start(t, m)
	await(t, func() bool { return calls.Load() >= 3 })
	if m.Ready() {
		t.Fatal("unavailable dependency admitted")
	}
	available.Store(true)
	await(t, m.Ready)
	// A copied snapshot cannot change process-owned state.
	states, _ := m.Snapshot()
	states[0].Available = false
	if !m.Ready() {
		t.Fatal("snapshot aliases live state")
	}
	available.Store(false)
	await(t, func() bool { return !m.Ready() })
	available.Store(true)
	await(t, m.Ready)
	await(t, func() bool { return logs.count() == 4 })
	decoder := json.NewDecoder(strings.NewReader(logs.text()))
	correlations := map[string]bool{}
	for _, want := range []string{"dependency_unavailable", "none", "dependency_unavailable", "none"} {
		var record struct {
			Operation string   `json:"operation"`
			Stage     string   `json:"stage"`
			RunID     string   `json:"run_id"`
			Duration  *float64 `json:"duration_seconds"`
			ErrorKind string   `json:"error_kind"`
		}
		if err := decoder.Decode(&record); err != nil {
			t.Fatal("could not decode readiness transition", err)
		}
		if record.Operation != "dependency_readiness" || record.Stage != "database" ||
			record.RunID == "" || correlations[record.RunID] ||
			record.Duration == nil || *record.Duration < 0 || record.ErrorKind != want {
			t.Fatal("invalid readiness transition")
		}
		correlations[record.RunID] = true
	}
	if decoder.Decode(new(any)) != io.EOF || strings.Contains(logs.text(), "private-diagnostic-canary") {
		t.Fatal("duplicate transition or raw probe error in log")
	}
	cancel()
	await(t, func() bool { return !m.Ready() })
	before := calls.Load()
	for range 10000 {
		m.Ready()
	}
	if calls.Load() != before {
		t.Fatal("requests launch dependency work")
	}
}

type transitionLog struct {
	mu     sync.Mutex
	buffer strings.Builder
}

func (l *transitionLog) Write(p []byte) (int, error) {
	l.mu.Lock()
	defer l.mu.Unlock()
	return l.buffer.Write(p)
}

func (l *transitionLog) text() string {
	l.mu.Lock()
	defer l.mu.Unlock()
	return strings.Clone(l.buffer.String())
}

func (l *transitionLog) count() int { return strings.Count(l.text(), "\n") }

func TestDeadlineAndStalePositiveCannotStayReady(t *testing.T) {
	var calls atomic.Int32
	blocked := make(chan struct{})
	release := make(chan struct{})
	// Simulate an erroneous future adapter ignoring cancellation. The published
	// positive result must still expire while the single poller is blocked.
	probe := func(context.Context) error {
		n := calls.Add(1)
		if n == 1 {
			return nil
		}
		if n == 2 {
			close(blocked)
		}
		<-release
		return nil
	}
	m, err := New([]Check{{"stalled", probe}}, 15*time.Millisecond, 15*time.Millisecond, 40*time.Millisecond)
	if err != nil {
		t.Fatal(err)
	}
	start(t, m)
	t.Cleanup(func() { close(release) })
	await(t, m.Ready)
	select {
	case <-blocked:
	case <-time.After(time.Second):
		t.Fatal("probe never stalled")
	}
	await(t, func() bool { return !m.Ready() })
	if calls.Load() != 2 {
		t.Fatal("overlapping probe rounds")
	}
}

func TestDeadlineDiscardsLateSuccessAndSkipsRemainingChecks(t *testing.T) {
	var second atomic.Int32
	var expired atomic.Int32
	m, err := New([]Check{
		{"timeout", func(ctx context.Context) error { <-ctx.Done(); expired.Add(1); return nil }},
		{"must_not_run", func(context.Context) error { second.Add(1); return nil }},
	}, 5*time.Millisecond, 5*time.Millisecond, 15*time.Millisecond)
	if err != nil {
		t.Fatal(err)
	}
	start(t, m)
	await(t, func() bool { return expired.Load() > 0 })
	if m.Ready() || second.Load() != 0 {
		t.Fatal("expired round admitted or continued")
	}
}

func TestMonitorRejectsInvalidConfiguration(t *testing.T) {
	for _, checks := range [][]Check{nil, {{"", Unavailable}}, {{"x", nil}}, {{"x", Unavailable}, {"x", Unavailable}}} {
		if _, err := New(checks, time.Second, time.Second, 3*time.Second); err == nil {
			t.Fatal("invalid checks accepted")
		}
	}
	if _, err := New([]Check{{"x", Unavailable}}, time.Second, time.Second, time.Second); err == nil {
		t.Fatal("unsafe expiry accepted")
	}
}
