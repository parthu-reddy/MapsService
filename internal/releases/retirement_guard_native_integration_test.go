//go:build integration

package releases

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"os"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Shares the existing tiny journal and exact clock restoration. One extra
// connection isolates termination from the ordinary fixture's pooled stores.
func retirementGuardFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, s Store, p principal, next func() string, old, active Receipt) {
	t.Helper()
	pc, err := pgxpool.ParseConfig(dsn(t, "spatial"))
	if err != nil {
		t.Fatal("guard pool configuration unavailable")
	}
	pc.MaxConns, pc.MinConns = 1, 0
	pc.ConnConfig.RuntimeParams["application_name"] = "maps-owned-retirement-guard"
	pool, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		t.Fatal("guard pool unavailable")
	}
	defer pool.Close()
	guard := Store{DB: pool, Engineering: true}
	var diagnostics bytes.Buffer
	previousLog := retirementLog
	retirementLog = slog.New(slog.NewJSONHandler(&diagnostics, nil))
	defer func() { retirementLog = previousLog }()
	if e := guard.WhileRetirableGuard(ctx, active.SHA256, 24*time.Hour, func(context.Context, func() error) error { t.Error("active reached drain"); return nil }); !errors.Is(e, ErrGate) {
		t.Fatal("active guarded retirement", e)
	}
	var pid uint32
	if err = pool.QueryRow(ctx, `SELECT pg_backend_pid()`).Scan(&pid); err != nil {
		t.Fatal("owned guard PID unavailable")
	}
	entered, done := make(chan struct{}), make(chan error, 1)
	started := time.Now()
	go func() {
		done <- guard.WhileRetirableGuard(ctx, old.SHA256, 24*time.Hour, func(drain context.Context, check func() error) error {
			close(entered)
			timer := time.NewTimer(28 * time.Second)
			defer timer.Stop()
			select {
			case <-timer.C:
				return check()
			case <-drain.Done():
				return access.ErrUnavailable
			}
		})
	}()
	select {
	case <-entered:
	case e := <-done:
		t.Fatal("long guard never entered", e)
	case <-ctx.Done():
		t.Fatal("fixture deadline")
	}
	// Beyond both former 6-second eligibility and 20-second request limits,
	// observe the real publisher blocked by this exact connection's row lock.
	select {
	case e := <-done:
		t.Fatal("long drain ended before native shutdown duration", e)
	case <-time.After(21 * time.Second):
	}
	publishCtx, cancelPublish := context.WithCancel(ctx)
	published := make(chan error, 1)
	go func() {
		_, e := s.Switch(publishCtx, p, next(), old.SHA256, active.ActiveRevision, true)
		published <- e
	}()
	blocked := false
	for deadline := time.Now().Add(time.Second); time.Now().Before(deadline); {
		if err = admin.QueryRow(ctx, `SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE query='SELECT revision FROM platform.release_active WHERE singleton FOR UPDATE' AND $1::integer=ANY(pg_blocking_pids(pid)))`, pid).Scan(&blocked); err != nil {
			cancelPublish()
			t.Fatal("publisher blocker observation unavailable")
		}
		if blocked {
			break
		}
		time.Sleep(5 * time.Millisecond)
	}
	cancelPublish()
	if e := <-published; !blocked || !errors.Is(e, access.ErrUnavailable) {
		t.Fatal("publisher escaped long guard", blocked, e)
	}
	if e := <-done; e != nil || time.Since(started) < 28*time.Second {
		t.Fatal("bounded long guard", e)
	}
	longElapsed := time.Since(started).Seconds()
	// Kill only the dedicated connection while its callback is draining. The
	// monitor must cancel that callback and its synchronous checkpoint must
	// refuse subsequent effects even though the parent remains usable.
	entered, done = make(chan struct{}), make(chan error, 1)
	effects := false
	go func() {
		done <- guard.WhileRetirableGuard(ctx, old.SHA256, 24*time.Hour, func(drain context.Context, check func() error) error {
			close(entered)
			select {
			case <-drain.Done():
			case <-time.After(3 * time.Second):
				return errors.New("guard cancellation absent")
			}
			if e := check(); e != nil {
				return e
			}
			effects = true
			return nil
		})
	}()
	select {
	case <-entered:
	case e := <-done:
		t.Fatal("disconnect guard never entered", e)
	case <-ctx.Done():
		t.Fatal("fixture deadline")
	}
	started = time.Now()
	var killed bool
	if err = admin.QueryRow(ctx, `SELECT pg_terminate_backend($1)`, pid).Scan(&killed); err != nil || !killed {
		t.Fatal("owned connection termination failed")
	}
	if e := <-done; e == nil || effects || ctx.Err() != nil || time.Since(started) > 2*time.Second {
		t.Fatal("lost publication fence allowed effects", e, effects)
	}
	lossElapsed := time.Since(started).Seconds()
	// Independently confirm the old lock really disappeared; the monitor must
	// not mistake a replacement connection for the former publication fence.
	tx, err := admin.Begin(ctx)
	if err != nil {
		t.Fatal("post-disconnect lock probe")
	}
	_, err = tx.Exec(ctx, `SELECT revision FROM platform.release_active WHERE singleton FOR UPDATE NOWAIT`)
	pgtx.Rollback(tx)
	if err != nil {
		t.Fatal("terminated connection lock remained")
	}
	// A new guarded operation may explicitly retry with a fresh transaction.
	if err = guard.WhileRetirableGuard(ctx, old.SHA256, 24*time.Hour, func(_ context.Context, check func() error) error { return check() }); err != nil {
		t.Fatal("explicit guard recovery", err)
	}
	cancelled, cancel := context.WithCancel(ctx)
	cancel()
	if e := guard.WhileRetirableGuard(cancelled, old.SHA256, 24*time.Hour, func(context.Context, func() error) error { t.Error("cancelled reached drain"); return nil }); e == nil {
		t.Fatal("cancelled guard succeeded")
	}
	lostLog := false
	keys := []string{"time", "level", "msg", "operation", "stage", "run_id", "duration_seconds", "error_kind"}
	for _, line := range bytes.Split(bytes.TrimSpace(diagnostics.Bytes()), []byte{'\n'}) {
		var event map[string]any
		if json.Unmarshal(line, &event) != nil || len(event) != len(keys) || event["operation"] != "release_retirement_guard" || event["stage"] == nil || event["duration_seconds"] == nil {
			t.Fatal("unsafe guard diagnostics")
		}
		for _, key := range keys {
			if event[key] == nil {
				t.Fatal("missing guard diagnostic field", key)
			}
		}
		id, ok := event["run_id"].(string)
		if !ok || len(id) != 32 || bytes.Contains(line, []byte(old.SHA256)) || bytes.Contains(line, []byte("SELECT")) || bytes.Contains(line, []byte("postgres://")) {
			t.Fatal("guard diagnostic privacy")
		}
		lostLog = lostLog || event["error_kind"] == "publication_fence_lost"
	}
	if !lostLog {
		t.Fatal("observed lost fence cause missing")
	}
	if err = os.WriteFile("/proof/retirement-guard.jsonl", diagnostics.Bytes(), 0600); err != nil {
		t.Fatal(err)
	}
	raw, _ := json.MarshalIndent(map[string]any{"long_guard_seconds": longElapsed, "publisher_blocked_by_exact_guard_pid": blocked, "disconnect_cancel_seconds": lossElapsed, "effects_after_disconnect": effects, "parent_usable": ctx.Err() == nil, "explicit_new_transaction_retry": true, "safe_lost_fence_diagnostics": lostLog, "deletion_authorized": false}, "", "  ")
	if err = os.WriteFile("/proof/retirement-guard.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
}
