package nativelease

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"testing"
	"time"
)

func fixture(t *testing.T) (*Store, string, string) {
	t.Helper()
	// Only the newly owned test root is canonicalized (macOS /var alias).
	base, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	dir := filepath.Join(base, "control")
	if err = os.Mkdir(dir, 0700); err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile(filepath.Join(dir, MarkerName), []byte(Marker), 0600); err != nil {
		t.Fatal(err)
	}
	file := filepath.Join(base, "G1.graph")
	if err = os.WriteFile(file, []byte("exact tiny immutable G1 bytes"), 0600); err != nil {
		t.Fatal(err)
	}
	s, err := Open(dir)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = s.Close() })
	return s, dir, file
}

func TestReadersFenceRetirementAcrossStoresAndDurableRetry(t *testing.T) {
	s, dir, file := fixture(t)
	ctx := context.Background()
	second, err := Open(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer second.Close()
	l1, err := s.Acquire(ctx, file)
	if err != nil {
		t.Fatal(err)
	}
	defer l1.Close()
	l2, err := second.Acquire(ctx, file)
	if err != nil {
		t.Fatal(err)
	}
	defer l2.Close()
	called := 0
	action := func(context.Context) error { called++; return nil }
	if err = s.Retire(ctx, file, action); err != ErrBusy || called != 0 {
		t.Fatal("live readers reached action", err, called)
	}
	_ = l1.Close()
	if err = s.Retire(ctx, file, action); err != ErrBusy || called != 0 {
		t.Fatal("second host reader lost", err, called)
	}
	_ = l2.Close()
	refused := errors.New("private native exception must not be logged")
	if err = s.Retire(ctx, file, func(context.Context) error { return refused }); err != ErrAction {
		t.Fatal(err)
	}
	if _, err = second.Acquire(ctx, file); err != ErrRetired {
		t.Fatal("failure lost durable fence", err)
	}
	if err = second.Retire(ctx, file, action); err != nil || called != 1 {
		t.Fatal("explicit retry", err, called)
	}
	if err = s.Retire(ctx, file, action); err != ErrRetired || called != 1 {
		t.Fatal("successful retirement ran twice", err, called)
	}
	if raw, err := os.ReadFile(file); err != nil || string(raw) != "exact tiny immutable G1 bytes" {
		t.Fatal("lease operation changed payload", err)
	}
}

func TestLeaseDuplicateOutlivesParentCloseAndCancellation(t *testing.T) {
	s, _, file := fixture(t)
	l, err := s.Acquire(context.Background(), file)
	if err != nil {
		t.Fatal(err)
	}
	dup, err := l.Dup()
	if err != nil {
		t.Fatal(err)
	}
	defer dup.Close()
	_ = l.Close()
	if _, err = l.Dup(); err != ErrRetired {
		t.Fatal("closed lease duplicated", err)
	}
	called := false
	action := func(context.Context) error { called = true; return nil }
	if err = s.Retire(context.Background(), file, action); err != ErrBusy || called {
		t.Fatal("dup did not retain lock", err)
	}
	_ = dup.Close()
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err = s.Acquire(ctx, file); err != ErrContext {
		t.Fatal(err)
	}
	if err = s.Retire(ctx, file, action); err != ErrContext || called {
		t.Fatal("cancelled action ran", err)
	}
	ctx, cancel = context.WithCancel(context.Background())
	if err = s.Retire(ctx, file, func(context.Context) error { cancel(); return nil }); err != ErrContext {
		t.Fatal("cancelled success lost fence", err)
	}
	if _, err = s.Acquire(context.Background(), file); err != ErrRetired {
		t.Fatal(err)
	}
}

func TestUnsafeInputsAndFiniteDiagnostics(t *testing.T) {
	s, dir, file := fixture(t)
	var logs bytes.Buffer
	previous := log
	log = slog.New(slog.NewJSONHandler(&logs, nil))
	defer func() { log = previous }()
	ctx := context.Background()
	alias := file + ".symlink"
	if err := os.Symlink(file, alias); err != nil {
		t.Fatal(err)
	}
	for _, path := range []string{alias, filepath.Dir(file), file + "/../G1.graph", filepath.Join(dir, MarkerName)} {
		if _, err := s.Acquire(ctx, path); err != ErrIntegrity {
			t.Fatal("unsafe object accepted", err)
		}
	}
	hard := file + ".hardlink"
	if err := os.Link(file, hard); err != nil {
		t.Fatal(err)
	}
	if _, err := s.Acquire(ctx, file); err != ErrIntegrity {
		t.Fatal("hardlink accepted", err)
	}
	_ = os.Remove(hard)
	l, err := s.Acquire(ctx, file)
	if err != nil {
		t.Fatal(err)
	}
	_ = l.Close()
	if err = s.Retire(ctx, file, func(context.Context) error { return errors.New("private native exception") }); err != ErrAction {
		t.Fatal(err)
	}
	key, _, _ := objectKey(file)
	lock := filepath.Join(dir, key)
	if err = os.WriteFile(lock, []byte("corrupt"), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err = s.Acquire(ctx, file); err != ErrIntegrity {
		t.Fatal("corrupt state accepted", err)
	}
	if strings.Contains(logs.String(), file) || strings.Contains(logs.String(), dir) || strings.Contains(logs.String(), key) || strings.Contains(logs.String(), "private native exception") {
		t.Fatal("private data in diagnostics")
	}
	for _, line := range strings.Split(strings.TrimSpace(logs.String()), "\n") {
		var event map[string]any
		if json.Unmarshal([]byte(line), &event) != nil || event["operation"] != "native_reader_lease" || event["stage"] == nil || event["duration_seconds"] == nil || event["error_kind"] == nil || len(event["run_id"].(string)) != 32 {
			t.Fatal("incomplete safe diagnostic", line)
		}
	}
}

func TestControlIdentityAndLockAliasesRefuse(t *testing.T) {
	for _, kind := range []string{"marker", "permissions", "root-replaced", "lock-symlink", "lock-hardlink", "empty-state"} {
		t.Run(kind, func(t *testing.T) {
			s, dir, file := fixture(t)
			l, err := s.Acquire(context.Background(), file)
			if err != nil {
				t.Fatal(err)
			}
			_ = l.Close()
			key, _, _ := objectKey(file)
			lock := filepath.Join(dir, key)
			switch kind {
			case "marker":
				err = os.WriteFile(filepath.Join(dir, MarkerName), []byte("wrong"), 0600)
			case "permissions":
				err = os.Chmod(dir, 0755)
			case "root-replaced":
				err = os.Rename(dir, dir+"-old")
				if err == nil {
					err = os.Mkdir(dir, 0700)
				}
			case "lock-symlink":
				err = os.Remove(lock)
				if err == nil {
					err = os.Symlink(file, lock)
				}
			case "lock-hardlink":
				err = os.Link(lock, lock+"-alias")
			case "empty-state":
				err = os.Truncate(lock, 0)
			}
			if err != nil {
				t.Fatal(err)
			}
			if _, err = s.Acquire(context.Background(), file); err != ErrIntegrity {
				t.Fatal("unsafe control accepted", err)
			}
		})
	}
}

func helperEnv(mode, dir, file string) []string {
	env := []string{}
	for _, entry := range os.Environ() {
		if !strings.HasPrefix(entry, "MAPS_NATIVE_LEASE_") {
			env = append(env, entry)
		}
	}
	return append(env, "MAPS_NATIVE_LEASE_HELPER="+mode, "MAPS_NATIVE_LEASE_CONTROL="+dir, "MAPS_NATIVE_LEASE_FILE="+file)
}

func helperCommand(mode, dir, file string) *exec.Cmd {
	// Canonicalize the owned Go test executable, not a serving input.
	executable, _ := filepath.EvalSymlinks(os.Args[0])
	cmd := exec.Command(executable, "-test.run=^TestNativeLeaseHelper$")
	cmd.Env = helperEnv(mode, dir, file)
	return cmd
}

func ready(t *testing.T, reader io.Reader) {
	t.Helper()
	done := make(chan string, 1)
	go func() { line, _ := bufio.NewReader(reader).ReadString('\n'); done <- line }()
	select {
	case line := <-done:
		if line != "ready\n" {
			t.Fatalf("child readiness: %q", line)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("child readiness deadline")
	}
}

func TestOwnedChildDrainAndFailedStartRelease(t *testing.T) {
	s, dir, file := fixture(t)
	for _, mode := range []string{"hold", "stubborn"} {
		t.Run(mode, func(t *testing.T) {
			cmd := helperCommand(mode, dir, file)
			output, err := cmd.StdoutPipe()
			if err != nil {
				t.Fatal(err)
			}
			input, err := cmd.StdinPipe()
			if err != nil {
				t.Fatal(err)
			}
			p, err := s.Start(context.Background(), cmd, []string{file})
			if err != nil {
				t.Fatal(err)
			}
			t.Cleanup(func() {
				_ = input.Close()
				ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
				defer cancel()
				if err := p.Stop(ctx); err != nil {
					t.Error("owned child cleanup", err)
				}
			})
			ready(t, output)
			if err = s.Retire(context.Background(), file, func(context.Context) error { t.Error("live child reached action"); return nil }); err != ErrBusy {
				t.Fatal(err)
			}
			ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
			defer cancel()
			if mode == "stubborn" {
				cancel()
				if err = p.Stop(ctx); err != ErrContext {
					t.Fatal("cancelled drain accepted", err)
				}
				ctx, cancel = context.WithTimeout(context.Background(), 3*time.Second)
				defer cancel()
			}
			if err = p.Stop(ctx); err != nil {
				t.Fatal(err)
			}
			l, err := s.Acquire(ctx, file)
			if err != nil {
				t.Fatal("reaped child retained parent lease", err)
			}
			_ = l.Close()
		})
	}
	cmd := helperCommand("hold", dir, file)
	cmd.Dir = filepath.Join(filepath.Dir(file), "absent-directory")
	if _, err := s.Start(context.Background(), cmd, []string{file}); err != ErrStart {
		t.Fatal("failed exec accepted", err)
	}
	if err := s.Retire(context.Background(), file, func(context.Context) error { return nil }); err != nil {
		t.Fatal("failed start leaked leases", err)
	}
}

func TestParentCrashRetainsChildLeaseAndFailedActionFence(t *testing.T) {
	for _, mode := range []string{"parent", "retire-crash"} {
		t.Run(mode, func(t *testing.T) {
			s, dir, file := fixture(t)
			cmd := helperCommand(mode, dir, file)
			out, outWriter, err := os.Pipe()
			if err != nil {
				t.Fatal(err)
			}
			defer out.Close()
			defer outWriter.Close()
			inputReader, input, err := os.Pipe()
			if err != nil {
				t.Fatal(err)
			}
			defer inputReader.Close()
			cmd.Stdout, cmd.Stdin = outWriter, inputReader
			if err = cmd.Start(); err != nil {
				t.Fatal(err)
			}
			_ = outWriter.Close()
			_ = inputReader.Close()
			defer input.Close()
			t.Cleanup(func() {
				_ = cmd.Process.Kill()
				_ = cmd.Wait() // reap even when readiness or an assertion fails
			})
			ready(t, out)
			if err = cmd.Process.Kill(); err != nil {
				t.Fatal(err)
			}
			_ = cmd.Wait()
			if mode == "parent" {
				if err = s.Retire(context.Background(), file, func(context.Context) error { t.Error("orphan reader reached action"); return nil }); err != ErrBusy {
					t.Fatal("parent crash released child lock", err)
				}
				_ = input.Close() // surviving owned child exits normally on EOF
				deadline := time.Now().Add(5 * time.Second)
				for {
					err = s.Retire(context.Background(), file, func(context.Context) error { return nil })
					if err == nil || err != ErrBusy || time.Now().After(deadline) {
						break
					}
					time.Sleep(20 * time.Millisecond)
				}
				if err != nil {
					t.Fatal("surviving child did not release lease", err)
				}
			} else {
				if _, err = s.Acquire(context.Background(), file); err != ErrRetired {
					t.Fatal("action crash lost durable fence", err)
				}
				if err = s.Retire(context.Background(), file, func(context.Context) error { return nil }); err != nil {
					t.Fatal("explicit post-crash retry", err)
				}
			}
		})
	}
}

func TestManagedChildSelectionIsBoundedAndAllOrNothing(t *testing.T) {
	s, dir, file := fixture(t)
	for _, files := range [][]string{nil, {file, file}, {file, file + ".missing"}, make([]string, MaxProcessFiles+1)} {
		if _, err := s.Start(context.Background(), helperCommand("hold", dir, file), files); err != ErrIntegrity {
			t.Fatal("unsafe selection accepted", err)
		}
	}
	if err := s.Retire(context.Background(), file, func(context.Context) error { return nil }); err != nil {
		t.Fatal("partial acquisition leaked a lock", err)
	}
}

// Actual subprocesses, not injected lifetime state. Each inherited lease is
// held until real exit; the parent fixture's crash leaves its child alive.
func TestNativeLeaseHelper(t *testing.T) {
	mode := os.Getenv("MAPS_NATIVE_LEASE_HELPER")
	if mode == "" {
		return
	}
	if mode == "hold" || mode == "stubborn" {
		f := os.NewFile(3, "inherited-lease")
		if _, err := f.Stat(); err != nil {
			t.Fatal("missing inherited lease", err)
		}
		if mode == "stubborn" {
			ch := make(chan os.Signal, 1)
			signal.Notify(ch, syscall.SIGTERM)
			defer signal.Stop(ch)
		}
		_, _ = os.Stdout.WriteString("ready\n")
		_, _ = io.Copy(io.Discard, os.Stdin)
		runtime.KeepAlive(f)
		return
	}
	s, err := Open(os.Getenv("MAPS_NATIVE_LEASE_CONTROL"))
	if err != nil {
		t.Fatal(err)
	}
	defer s.Close()
	file := os.Getenv("MAPS_NATIVE_LEASE_FILE")
	if mode == "parent" {
		cmd := helperCommand("hold", os.Getenv("MAPS_NATIVE_LEASE_CONTROL"), file)
		cmd.Stdout, cmd.Stderr, cmd.Stdin = os.Stdout, os.Stderr, os.Stdin
		if _, err = s.Start(context.Background(), cmd, []string{file}); err != nil {
			t.Fatal(err)
		}
		select {}
	}
	if mode == "retire-crash" {
		_ = s.Retire(context.Background(), file, func(context.Context) error {
			_, _ = os.Stdout.WriteString("ready\n")
			_, _ = io.Copy(io.Discard, os.Stdin)
			return nil
		})
		return
	}
	t.Fatal("unknown helper mode")
}
