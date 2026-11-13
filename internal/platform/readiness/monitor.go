// Package readiness checks infrastructure without asserting domain release admission.
package readiness

import (
	"context"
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
	for ctx.Err() == nil {
		round, cancel := context.WithTimeout(ctx, m.timeout)
		states := make([]State, len(m.checks))
		for i, check := range m.checks {
			states[i] = State{Name: check.Name}
			if round.Err() == nil {
				err := check.Run(round)
				states[i].Available = err == nil && round.Err() == nil
				if err != nil {
					slog.Warn("readiness check failed", "check", check.Name, "error", err)
				}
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
		timer := time.NewTimer(m.interval)
		select {
		case <-ctx.Done():
			timer.Stop()
		case <-timer.C:
		}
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
