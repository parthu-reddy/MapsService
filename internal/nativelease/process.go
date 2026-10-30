package nativelease

import (
	"context"
	"os"
	"os/exec"
	"sync"
	"sync/atomic"
	"syscall"
	"time"
)

const MaxProcessFiles = 64

// Process owns only the exact foreground child it started. It never adopts a
// PID, signals an unrelated process group or assumes an external URL is owned.
// Descendants retaining an inherited lease still prevent Retire after this
// child exits. Daemonizing engines require a separate verified supervisor.
type Process struct {
	cmd      *exec.Cmd
	done     chan struct{}
	stop     sync.Once
	stopping atomic.Bool
}

// Start takes a trusted, fixed, already reviewed command and explicit immutable
// physical files. No command/arguments come from a request or lease metadata.
// Caller owns resource limits and must Stop the returned child on teardown;
// ctx bounds startup, not the successful child's serving lifetime. Each child
// receives leases at fd3..fd(2+len(files)) and must preserve them while reading.
func (s *Store) Start(ctx context.Context, cmd *exec.Cmd, files []string) (process *Process, err error) {
	started := time.Now()
	defer func() { failure(started, "child_start", err) }()
	if cmd == nil || !canonical(cmd.Path) || cmd.Process != nil || cmd.ProcessState != nil || cmd.Cancel != nil || cmd.SysProcAttr != nil || len(cmd.ExtraFiles) != 0 || len(files) == 0 || len(files) > MaxProcessFiles {
		return nil, ErrIntegrity
	}
	leases := []*Lease{}
	extra := []*os.File{}
	defer func() {
		for _, f := range extra {
			_ = f.Close()
		}
		if err != nil {
			for _, l := range leases {
				_ = l.Close()
			}
		}
	}()
	seen := map[string]bool{}
	for _, name := range files {
		if seen[name] {
			return nil, ErrIntegrity
		}
		seen[name] = true
		l, e := s.Acquire(ctx, name)
		if e != nil {
			return nil, e
		}
		leases = append(leases, l)
		f, e := l.Dup()
		if e != nil {
			return nil, e
		}
		extra = append(extra, f)
	}
	if ctx.Err() != nil {
		return nil, ErrContext
	}
	cmd.ExtraFiles = extra
	cmd.WaitDelay = time.Second
	if cmd.Start() != nil {
		cmd.ExtraFiles = nil
		return nil, ErrStart
	}
	cmd.ExtraFiles = nil
	p := &Process{cmd: cmd, done: make(chan struct{})}
	go func() {
		// Wait reaps the actual child before releasing this process's leases.
		// Child exit status is separate from proof that it no longer reads.
		if err := cmd.Wait(); err != nil && !p.stopping.Load() {
			failure(started, "child_exit", ErrExit)
		}
		for _, l := range leases {
			_ = l.Close()
		}
		close(p.done)
	}()
	return p, nil
}

// Stop is an idempotent releasepool.Backend.Drain callback. A timeout kills
// only this exact child and refuses retirement; leases remain until Wait reaps
// it. A later drain may succeed. No asynchronous "stop requested" counts as
// successful drain, and no arbitrary native error text enters diagnostics.
func (p *Process) Stop(parent context.Context) (err error) {
	started := time.Now()
	defer func() { failure(started, "child_drain", err) }()
	ctx, cancel := context.WithTimeout(parent, 30*time.Second)
	defer cancel()
	select {
	case <-p.done:
		return nil
	default:
	}
	p.stop.Do(func() {
		p.stopping.Store(true)
		_ = p.cmd.Process.Signal(syscall.SIGTERM)
	})
	select {
	case <-p.done:
		return nil
	case <-ctx.Done():
		_ = p.cmd.Process.Kill()
		return ErrContext
	}
}
