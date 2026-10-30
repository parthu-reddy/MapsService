// Package buildwatch reacts to local build completion without touching serving data.
package buildwatch

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"
	"time"
)

var completion = regexp.MustCompile(`^(?:\.tools/(?:mapexperience|directions-browser)/\d{8}T\d{6}\.\d{6}Z/maps-[a-z-]+|\.tools/P(?:03|04|05|06|07|08|09|10|11|12|13)/[a-z][a-z0-9-]*/\d{8}T\d{6}\.\d{6}Z/(?:maps-[a-z][a-z0-9-]*|[a-z][a-z0-9_]*\.test|native/image/maps-[a-z-]+)|evidence/P\d{2}/[A-Za-z0-9_-]+/\d{8}T\d{6}\.\d{6}Z/report\.json)$`)

// CompletionPath is an event filter, never deletion authority.
func CompletionPath(root, path string) bool {
	n, err := filepath.Rel(root, path)
	return err == nil && completion.MatchString(filepath.ToSlash(n))
}

type Result struct {
	Status   string `json:"status"`
	Evidence string `json:"evidence,omitempty"`
	Deleted  int    `json:"deleted_files,omitempty"`
}

func sweep(ctx context.Context, root, python string) Result {
	ctx, cancel := context.WithTimeout(ctx, 5*time.Minute)
	defer cancel()
	cmd := exec.CommandContext(ctx, python, filepath.Join(root, "scripts/maintenance/after_build.py"))
	cmd.Dir = root
	cmd.Cancel = func() error { return cmd.Process.Signal(syscall.SIGTERM) }
	cmd.WaitDelay = 15 * time.Second
	raw, err := cmd.Output()
	var result Result
	if err != nil || len(raw) > 65536 || json.Unmarshal(raw, &result) != nil {
		return Result{Status: "failed"}
	}
	if result.Status != "passed" && result.Status != "not_needed" && result.Status != "deferred" {
		return Result{Status: "failed"}
	}
	if !strings.HasPrefix(result.Evidence, "evidence/maintenance/build-completion/") || strings.Contains(result.Evidence, "..") {
		return Result{Status: "failed"}
	}
	return result
}

func writeState(root, status string, pending bool, result Result) error {
	dir := filepath.Join(root, ".tools/maintenance/build-watch")
	if err := os.MkdirAll(dir, 0700); err != nil {
		return err
	}
	raw, _ := json.MarshalIndent(struct {
		Operation string    `json:"operation"`
		PID       int       `json:"pid"`
		Heartbeat time.Time `json:"heartbeat_at_utc"`
		Status    string    `json:"status"`
		Pending   bool      `json:"pending"`
		Last      Result    `json:"last_cleanup"`
	}{"build_completion_watch", os.Getpid(), time.Now().UTC(), status, pending, result}, "", "  ")
	temp := filepath.Join(dir, "state.tmp")
	if err := os.WriteFile(temp, append(raw, '\n'), 0600); err != nil {
		return err
	}
	return os.Rename(temp, filepath.Join(dir, "state.json"))
}

// Serve observes native filesystem events and retries a deferred pass only when idle.
func Serve(ctx context.Context, root, python string) error {
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	root, err := filepath.Abs(root)
	if err != nil {
		return err
	}
	if _, err = os.Stat(filepath.Join(root, "scripts/maintenance/after_build.py")); err != nil {
		return err
	}
	pulses := make(chan struct{}, 1)
	nativeDone := make(chan error, 1)
	go func() {
		nativeDone <- observe(ctx, root, func(path string) {
			if CompletionPath(root, path) {
				select {
				case pulses <- struct{}{}:
				default:
				}
			}
		})
	}()
	ticker := time.NewTicker(time.Second)
	defer ticker.Stop()
	done := make(chan Result, 1)
	pending := true
	running := false
	due := time.Now()
	var last Result
	defer func() {
		cancel()
		if running {
			select {
			case <-done:
			case <-time.After(20 * time.Second):
			}
		}
		_ = writeState(root, "stopped", pending, last)
	}()
	for {
		select {
		case <-ctx.Done():
			return nil
		case err := <-nativeDone:
			if err != nil {
				return err
			}
			if ctx.Err() == nil {
				return errors.New("native watcher stopped")
			}
			return nil
		case <-pulses:
			pending = true
			due = time.Now().Add(2 * time.Second)
		case last = <-done:
			running = false
			if last.Status == "deferred" || last.Status == "failed" {
				pending = true
				delay := 15 * time.Second
				if last.Status == "failed" {
					delay = 5 * time.Minute
				}
				due = time.Now().Add(delay)
			}
		case <-ticker.C:
			if pending && !running && !time.Now().Before(due) {
				pending = false
				running = true
				go func() { done <- sweep(ctx, root, python) }()
			}
			status := "idle"
			if running {
				status = "checking"
			} else if pending {
				status = "pending"
			}
			if err := writeState(root, status, pending, last); err != nil {
				return err
			}
		}
	}
}
