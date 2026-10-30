package releasepool

import (
	"context"
	"errors"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/releases"
)

// Extends the existing whole-set fixtures with the distinct native-retirement
// boundary: registration must stay fenced after readers drain, through close
// and the action, including an action that fails and is retried.
func TestRetirementActionFencesWarmAndRetainsFailedAction(t *testing.T) {
	m, r, ss := setup(t)
	var closed atomic.Int32
	backends := adapters(ss[0], &closed)
	var drainReady atomic.Bool
	graph := backends["graph"]
	graph.Drain = func(context.Context) error {
		if closed.Load() != 0 {
			t.Error("adapter closed before native drain")
		}
		if !drainReady.Load() {
			return errors.New("private native stop failure")
		}
		return nil
	}
	backends["graph"] = graph
	if err := m.Warm(context.Background(), ss[0].SHA256, backends); err != nil {
		t.Fatal(err)
	}
	l, err := m.Acquire(context.Background(), "")
	if err != nil {
		t.Fatal(err)
	}
	l.Close()
	r.publish(ss[1].SHA256)
	m.registry = &durableRegistry{registry: r}
	if err = m.RetireWith(context.Background(), ss[0].SHA256, func(context.Context, releases.Snapshot) error { t.Error("action bypassed failed drain"); return nil }); err != ErrUnavailable || closed.Load() != 0 {
		t.Fatal("failed drain did not fence adapters/action", err)
	}
	if err = m.Warm(context.Background(), ss[0].SHA256, adapters(ss[0], nil)); err != ErrContext {
		t.Fatal("failed drain lost warm fence", err)
	}
	drainReady.Store(true)
	entered, release := make(chan struct{}), make(chan struct{})
	done := make(chan error, 1)
	refused := errors.New("owned action failure")
	go func() {
		done <- m.RetireWith(context.Background(), ss[0].SHA256, func(ctx context.Context, s releases.Snapshot) error {
			if closed.Load() != 3 || s.SHA256 != ss[0].SHA256 {
				return ErrContext
			}
			// Snapshot ownership is independent of the manager's stored manifest.
			s.Manifest.Components["graph"] = releases.Ref{}
			close(entered)
			select {
			case <-release:
				return refused
			case <-ctx.Done():
				return ctx.Err()
			}
		})
	}()
	<-entered
	if err = m.Warm(context.Background(), ss[0].SHA256, adapters(ss[0], nil)); err != ErrContext {
		t.Fatal("warm entered retirement action", err)
	}
	if _, err = m.Acquire(context.Background(), ss[0].SHA256); err != ErrReload {
		t.Fatal("acquire entered retirement action", err)
	}
	if err = m.RetireWith(context.Background(), ss[0].SHA256, func(context.Context, releases.Snapshot) error { t.Error("concurrent action ran"); return nil }); err != ErrBusy {
		t.Fatal(err)
	}
	close(release)
	if err = <-done; err != refused {
		t.Fatal(err)
	}
	if err = m.Retire(context.Background(), ss[0].SHA256); err != ErrBusy {
		t.Fatal("plain retirement bypassed failed action", err)
	}
	if err = m.Warm(context.Background(), ss[0].SHA256, adapters(ss[0], nil)); err != ErrContext {
		t.Fatal("failed action lost fence", err)
	}
	called := false
	if err = m.RetireWith(context.Background(), ss[0].SHA256, func(ctx context.Context, s releases.Snapshot) error {
		called = true
		if s.Manifest.Components["graph"] != ss[0].Manifest.Components["graph"] || closed.Load() != 3 {
			return ErrContext
		}
		return ctx.Err()
	}); err != nil || !called {
		t.Fatal("retry", err)
	}
	if err = m.Warm(context.Background(), ss[0].SHA256, adapters(ss[0], nil)); err != nil {
		t.Fatal("successful action did not release fence", err)
	}
}

func TestRetirementDrainsOwnedPhysicalReadersBeforeAction(t *testing.T) {
	m, r, ss := setup(t)
	base, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	dir := filepath.Join(base, "control")
	if err = os.Mkdir(dir, 0700); err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile(filepath.Join(dir, nativelease.MarkerName), []byte(nativelease.Marker), 0600); err != nil {
		t.Fatal(err)
	}
	store, err := nativelease.Open(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer store.Close()
	files := []string{}
	for _, name := range []string{"G1.graph", "G2.graph", "shared.style"} {
		file := filepath.Join(base, name)
		if err = os.WriteFile(file, []byte(name), 0600); err != nil {
			t.Fatal(err)
		}
		files = append(files, file)
	}
	start := func(objects []string) *nativelease.Process {
		t.Helper()
		executable, e := filepath.EvalSymlinks(os.Args[0])
		if e != nil {
			t.Fatal(e)
		}
		cmd := exec.Command(executable, "-test.run=^TestRetirementOwnedChildHelper$")
		cmd.Env = append(os.Environ(), "MAPS_RETIREMENT_OWNED_HELPER=1")
		output, e := cmd.StdoutPipe()
		if e != nil {
			t.Fatal(e)
		}
		input, e := cmd.StdinPipe()
		if e != nil {
			t.Fatal(e)
		}
		p, e := store.Start(context.Background(), cmd, objects)
		if e != nil {
			t.Fatal(e)
		}
		t.Cleanup(func() {
			_ = input.Close()
			ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
			defer cancel()
			if e := p.Stop(ctx); e != nil {
				t.Error(e)
			}
		})
		ready := make(chan bool, 1)
		go func() { var b [1]byte; _, e := io.ReadFull(output, b[:]); ready <- e == nil && b[0] == 'R' }()
		select {
		case ok := <-ready:
			if !ok {
				t.Fatal("native child unavailable")
			}
		case <-time.After(5 * time.Second):
			t.Fatal("native child readiness deadline")
		}
		return p
	}
	p1 := start([]string{files[0], files[2]})
	_ = start([]string{files[1], files[2]})
	var closed atomic.Int32
	backends := adapters(ss[0], &closed)
	b := backends["graph"]
	b.Drain = p1.Stop
	backends["graph"] = b
	if err = m.Warm(context.Background(), ss[0].SHA256, backends); err != nil {
		t.Fatal(err)
	}
	r.publish(ss[1].SHA256)
	m.registry = &durableRegistry{registry: r}
	actions := 0
	if err = m.RetireWith(context.Background(), ss[0].SHA256, func(ctx context.Context, _ releases.Snapshot) error {
		actions++
		if closed.Load() != 3 {
			return ErrContext
		}
		if e := store.Retire(ctx, files[0], func(context.Context) error { return nil }); e != nil {
			return e
		}
		for _, file := range files[1:] {
			if e := store.Retire(ctx, file, func(context.Context) error { t.Error("other/shared live reader lost"); return nil }); e != nativelease.ErrBusy {
				return ErrContext
			}
		}
		return nil
	}); err != nil || actions != 1 {
		t.Fatal("owned native drain", err, actions)
	}
	for _, file := range files {
		if raw, e := os.ReadFile(file); e != nil || string(raw) != filepath.Base(file) {
			t.Fatal("payload changed by drain", e)
		}
	}
}

func TestRetirementOwnedChildHelper(t *testing.T) {
	if os.Getenv("MAPS_RETIREMENT_OWNED_HELPER") != "1" {
		return
	}
	f1, f2 := os.NewFile(3, "native-reader-1"), os.NewFile(4, "native-reader-2")
	defer f1.Close()
	defer f2.Close()
	if _, err := f1.Stat(); err != nil {
		t.Fatal(err)
	}
	if _, err := f2.Stat(); err != nil {
		t.Fatal(err)
	}
	_, _ = os.Stdout.Write([]byte{'R'})
	_, _ = io.Copy(io.Discard, os.Stdin)
}

func TestRetirementCloseFencesAlreadyProbingWarm(t *testing.T) {
	m, r, ss := setup(t)
	old := adapters(ss[0], nil)
	closing, finishClose := make(chan struct{}), make(chan struct{})
	b := old["graph"]
	b.Close = func() { close(closing); <-finishClose }
	old["graph"] = b
	if err := m.Warm(context.Background(), ss[0].SHA256, old); err != nil {
		t.Fatal(err)
	}
	r.publish(ss[1].SHA256)
	m.registry = &durableRegistry{registry: r}
	probeEntered, finishProbe := make(chan struct{}), make(chan struct{})
	fresh := adapters(ss[0], nil)
	b = fresh["graph"]
	b.Probe = func(context.Context) error { close(probeEntered); <-finishProbe; return nil }
	fresh["graph"] = b
	warmed := make(chan error, 1)
	go func() { warmed <- m.Warm(context.Background(), ss[0].SHA256, fresh) }()
	<-probeEntered
	retired := make(chan error, 1)
	go func() {
		retired <- m.RetireWith(context.Background(), ss[0].SHA256, func(context.Context, releases.Snapshot) error { return nil })
	}()
	<-closing
	close(finishProbe)
	if err := <-warmed; err != ErrContext {
		t.Fatal("registration overlapped close", err)
	}
	close(finishClose)
	if err := <-retired; err != nil {
		t.Fatal(err)
	}
	// Non-durable registries and cancellation cannot invoke a retirement action.
	m.registry = r
	called := false
	if err := m.RetireWith(context.Background(), ss[1].SHA256, func(context.Context, releases.Snapshot) error { called = true; return nil }); err != ErrUnavailable || called {
		t.Fatal(err)
	}
	m.registry = &durableRegistry{registry: r}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if err := m.RetireWith(ctx, ss[1].SHA256, func(context.Context, releases.Snapshot) error { called = true; return nil }); err == nil || called {
		t.Fatal("cancelled action", err)
	}
}

func TestCancelledNativeDrainRetainsFenceForExplicitRetry(t *testing.T) {
	m, r, ss := setup(t)
	var closed atomic.Int32
	backends := adapters(ss[0], &closed)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	attempts := 0
	b := backends["graph"]
	b.Drain = func(context.Context) error {
		attempts++
		if attempts == 1 {
			cancel()
		}
		return nil
	}
	backends["graph"] = b
	if err := m.Warm(context.Background(), ss[0].SHA256, backends); err != nil {
		t.Fatal(err)
	}
	r.publish(ss[1].SHA256)
	m.registry = &durableRegistry{registry: r}
	called := false
	action := func(context.Context, releases.Snapshot) error { called = true; return nil }
	if err := m.RetireWith(ctx, ss[0].SHA256, action); err != ErrUnavailable || called || closed.Load() != 0 {
		t.Fatal("canceled drain reached close/action", err)
	}
	if err := m.Warm(context.Background(), ss[0].SHA256, adapters(ss[0], nil)); err != ErrContext {
		t.Fatal("cancelled drain lost fence", err)
	}
	if err := m.RetireWith(context.Background(), ss[0].SHA256, action); err != nil || !called || closed.Load() != 3 || attempts != 2 {
		t.Fatal("explicit drain retry", err, closed.Load(), attempts)
	}
}

type guardedRetirementRegistry struct {
	*durableRegistry
	guard func(context.Context, func(context.Context, func() error) error) error
}

func (r *guardedRetirementRegistry) WhileRetirableGuard(ctx context.Context, _ string, _ time.Duration, fn func(context.Context, func() error) error) error {
	return r.guard(ctx, fn)
}

func TestOperatorDrainKeepsPublicDeadlineAndChecksLiveFence(t *testing.T) {
	for _, fault := range []string{"none", "after_drain", "after_close", "final_guard", "guard_cancel"} {
		t.Run(fault, func(t *testing.T) {
			m, r, ss := setup(t)
			const publicRequestLimit = 250 * time.Millisecond
			var closed atomic.Int32
			backends := adapters(ss[0], &closed)
			live := true
			drainFailed := false
			b := backends["graph"]
			b.Drain = func(ctx context.Context) error {
				remaining := time.Until(mustDeadline(t, ctx))
				if remaining < 30*time.Second || remaining > releases.MaxRetirementDuration {
					t.Error("operator deadline inherited public limit", remaining)
				}
				select {
				case <-time.After(publicRequestLimit + 50*time.Millisecond):
				case <-ctx.Done():
					return ctx.Err()
				}
				if fault == "after_drain" && !drainFailed {
					live = false
					drainFailed = true
				}
				return nil
			}
			b.Close = func() {
				closed.Add(1)
				if fault == "after_close" {
					live = false
				}
			}
			backends["graph"] = b
			if e := m.Warm(context.Background(), ss[0].SHA256, backends); e != nil {
				t.Fatal(e)
			}
			// Setup uses the normal fixture bound. This distinct shorter bound
			// is still exceeded by native drain, with enough scheduling margin
			// for a race-instrumented Acquire to reach the targeted assertion.
			m.requestLimit = publicRequestLimit
			acquireStarted := time.Now()
			lease, e := m.Acquire(context.Background(), "")
			acquireReturned := time.Now()
			if e != nil {
				t.Fatal(e)
			}
			// Context creation occurs within Acquire. Compare its absolute
			// deadline to that interval; scheduler delay before observation
			// must not turn a correctly expired context into a failure.
			deadline := mustDeadline(t, lease.Context())
			if deadline.Before(acquireStarted.Add(m.requestLimit)) || deadline.After(acquireReturned.Add(m.requestLimit)) {
				t.Error("public request bound changed", deadline.Sub(acquireStarted), acquireReturned.Sub(acquireStarted))
			}
			lease.Close()
			r.publish(ss[1].SHA256)
			guard := &guardedRetirementRegistry{durableRegistry: &durableRegistry{registry: r}}
			guard.guard = func(ctx context.Context, fn func(context.Context, func() error) error) error {
				child, cancel := context.WithCancel(ctx)
				defer cancel()
				if fault == "guard_cancel" {
					cancel() // Parent remains live; pool must use guard's context.
				}
				e := fn(child, func() error {
					if !live {
						return ErrUnavailable
					}
					return child.Err()
				})
				if e == nil && fault == "final_guard" {
					if e = m.RetireWith(ctx, ss[0].SHA256, func(context.Context, releases.Snapshot) error { t.Error("concurrent final action"); return nil }); e != ErrBusy {
						t.Error("guard completion lost running fence", e)
					}
					return ErrUnavailable
				}
				return e
			}
			m.registry = guard
			called := false
			e = m.RetireWith(context.Background(), ss[0].SHA256, func(context.Context, releases.Snapshot) error { called = true; return nil })
			if fault == "none" {
				if e != nil || !called || closed.Load() != 3 {
					t.Fatal("bounded independent drain", e, called, closed.Load())
				}
			} else {
				if e == nil || called != (fault == "final_guard") || fault == "after_drain" && closed.Load() != 0 {
					t.Fatal("lost fence reached effects", e, called, closed.Load())
				}
				if fault != "guard_cancel" {
					if e := m.Warm(context.Background(), ss[0].SHA256, adapters(ss[0], nil)); e != ErrContext {
						t.Fatal("failed guarded completion lost tombstone", e)
					}
				}
			}
			// Public operation context is still the original request bound.
			if m.requestLimit != publicRequestLimit {
				t.Fatal("public deadline changed")
			}
			guard.guard = func(ctx context.Context, fn func(context.Context, func() error) error) error { return fn(ctx, ctx.Err) }
			live = true
			if fault != "none" {
				if e := m.RetireWith(context.Background(), ss[0].SHA256, func(context.Context, releases.Snapshot) error { return nil }); e != nil || closed.Load() != 3 {
					t.Fatal("explicit guard retry", e, closed.Load())
				}
			}
		})
	}
}

func mustDeadline(t *testing.T, ctx context.Context) time.Time {
	t.Helper()
	d, ok := ctx.Deadline()
	if !ok {
		t.Fatal("unbounded operator context")
	}
	return d
}
