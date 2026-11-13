// Package readiness checks infrastructure without asserting domain release admission.
package readiness

import (
	"context"
	"crypto/rand"
	"errors"
	"log/slog"
	"sync"
	"time"
)

var ErrUnavailable = errors.New("dependency unavailable")

type Check struct {
	Name string
	Run  func(context.Context) error
}

type State struct {
	Name      string `json:"name"`
	Available bool   `json:"available"`
}

// Monitor admits one bounded check round at a time, independent of request volume.
// Results expire even if a probe stops making progress. Errors contain no secrets.
type Monitor struct {
	mu       sync.RWMutex
	checks   []Check
	states   []State
	checked  time.Time
	interval time.Duration
	timeout  time.Duration
	maxAge   time.Duration
	started  bool
}

func New(checks []Check, interval, timeout, maxAge time.Duration) (*Monitor, error) {
	if len(checks) == 0 || len(checks) > 8 || interval <= 0 || timeout <= 0 || maxAge < interval+timeout {
		return nil, errors.New("invalid readiness schedule")
	}
	seen := map[string]bool{}
	m := &Monitor{checks: append([]Check(nil), checks...), interval: interval, timeout: timeout, maxAge: maxAge}
	for _, check := range m.checks {
		if check.Name == "" || seen[check.Name] || check.Run == nil {
			return nil, errors.New("invalid readiness check")
		}
		seen[check.Name] = true
		m.states = append(m.states, State{Name: check.Name})
	}
	return m, nil
}

// Run owns polling until cancellation. Probe functions must honour their context.
// No retries occur within a round; recovery uses the next scheduled round.
func (m *Monitor) Run(ctx context.Context) {
	m.mu.Lock()
	if m.started {
		m.mu.Unlock()
		return
	}
	m.started = true
	m.mu.Unlock()
	defer func() {
		m.mu.Lock()
		defer m.mu.Unlock()
		m.checked = time.Time{}
	}()
	previous := make([]string, len(m.checks))
	for ctx.Err() == nil {
		started := time.Now()
		round, cancel := context.WithTimeout(ctx, m.timeout)
		states := make([]State, len(m.checks))
		causes := make([]string, len(m.checks))
		for i, check := range m.checks {
			states[i] = State{Name: check.Name}
			if round.Err() != nil {
				causes[i] = "round_budget_exhausted"
				continue
			}
			err := check.Run(round)
			switch {
			case errors.Is(round.Err(), context.DeadlineExceeded), errors.Is(err, context.DeadlineExceeded):
				causes[i] = "deadline_exceeded"
			case errors.Is(err, context.Canceled):
				causes[i] = "cancelled"
			case err != nil:
				causes[i] = "dependency_unavailable"
			default:
				states[i].Available = round.Err() == nil
			}
		}
		complete := round.Err() == nil
		cancel()
		m.mu.Lock()
		m.states = states
		m.checked = time.Time{}
		if complete && ctx.Err() == nil {
			m.checked = time.Now()
		}
		m.mu.Unlock()
		if ctx.Err() != nil {
			return
		}
		logTransitions(states, previous, causes, time.Since(started))
		timer := time.NewTimer(m.interval)
		select {
		case <-ctx.Done():
			timer.Stop()
		case <-timer.C:
		}
	}
}

func logTransitions(states []State, previous, causes []string, duration time.Duration) {
	var runID string
	for i, cause := range causes {
		if cause == previous[i] {
			continue
		}
		previous[i] = cause
		if runID == "" {
			runID = rand.Text()
		}
		level, message := slog.LevelWarn, "dependency readiness check failed"
		if cause == "" {
			level, message, cause = slog.LevelInfo, "dependency readiness check recovered", "none"
		}
		slog.Log(context.Background(), level, message, "operation", "dependency_readiness",
			"stage", states[i].Name, "run_id", runID, "duration_seconds", duration.Seconds(), "error_kind", cause)
	}
}

func (m *Monitor) Snapshot() ([]State, bool) {
	m.mu.RLock()
	defer m.mu.RUnlock()
	states := append([]State(nil), m.states...)
	ready := !m.checked.IsZero() && time.Since(m.checked) <= m.maxAge
	for _, state := range states {
		ready = ready && state.Available
	}
	return states, ready
}

func (m *Monitor) Ready() bool {
	_, ready := m.Snapshot()
	return ready
}

func Unavailable(context.Context) error { return ErrUnavailable }
