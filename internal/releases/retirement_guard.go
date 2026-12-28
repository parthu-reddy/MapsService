package releases

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"os"
	"sync"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// MaxRetirementDuration bounds operator drain independently of public requests.
// The tested native foreground service needs 28 seconds to stop; public request
// deadlines must not be increased to accommodate that lifecycle operation.
const MaxRetirementDuration = 40 * time.Second

var retirementLog = slog.New(slog.NewJSONHandler(os.Stderr, nil))

// WhileRetirableGuard holds the durable publication fence through a bounded,
// cooperating operator callback. The callback receives a live cancellation
// context and a synchronous connection checkpoint to use after drain and before
// further effects. A lost connection cancels the callback; successful return
// requires a final live checkpoint. Checkpoints are serialized with heartbeats.
//
// This cannot make filesystem effects atomic with database lock loss. It grants
// no deletion authority: a collector still needs persistent physical fences and
// complete reference/ownership/policy checks. Callbacks cannot publish, use this
// transaction, or ignore their context. Rollback releases the read-only fence.
func (s Store) WhileRetirableGuard(parent context.Context, hash string, window time.Duration, fn func(context.Context, func() error) error) (err error) {
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	stage := "validation"
	var fenceLost atomic.Bool
	ctx, cancel := context.WithTimeout(parent, MaxRetirementDuration)
	defer cancel()
	defer func() {
		if err != nil {
			cause := "publication_fence_unavailable"
			if err == ErrInput {
				cause = "invalid_input"
			} else if err == ErrGate {
				cause = "release_protected"
			} else if ctx.Err() != nil {
				cause = "context_unavailable"
			}
			if fenceLost.Load() {
				cause = "publication_fence_lost"
			}
			retirementLog.Error("release_retirement_failed", "operation", "release_retirement_guard", "stage", stage, "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
		}
	}()
	if !hashPattern.MatchString(hash) || window < time.Second || window > 24*time.Hour || fn == nil {
		return ErrInput
	}
	stage = "publication_eligibility"
	preflight, finishPreflight := context.WithTimeout(ctx, 6*time.Second)
	defer finishPreflight()
	tx, err := s.DB.Begin(preflight)
	if err != nil {
		return access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	if _, err = tx.Exec(preflight, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL idle_in_transaction_session_timeout='45s'`); err != nil {
		return access.ErrUnavailable
	}
	remaining, err := s.retention(preflight, tx, hash, window)
	if err != nil {
		return err
	}
	var active bool
	if err = tx.QueryRow(preflight, `SELECT coalesce(release_sha256=$1,false) FROM platform.release_active WHERE singleton`, hash).Scan(&active); err != nil {
		return access.ErrUnavailable
	}
	if active || remaining > 0 {
		return ErrGate
	}
	if preflight.Err() != nil {
		return access.ErrUnavailable
	}
	finishPreflight()
	var mu sync.Mutex
	check := func() error {
		mu.Lock()
		defer mu.Unlock()
		if ctx.Err() != nil {
			return access.ErrUnavailable
		}
		probe, stop := context.WithTimeout(ctx, time.Second)
		defer stop()
		// The connection and transaction are unchanged. A new connection would
		// not own this row lock and must never substitute for a lost fence.
		if _, e := tx.Exec(probe, `SELECT 1`); e != nil {
			fenceLost.Store(true)
			cancel()
			return access.ErrUnavailable
		}
		if ctx.Err() != nil {
			return access.ErrUnavailable
		}
		return nil
	}
	stopMonitor, monitorDone := make(chan struct{}), make(chan struct{})
	go func() {
		defer close(monitorDone)
		ticker := time.NewTicker(100 * time.Millisecond)
		defer ticker.Stop()
		for {
			select {
			case <-stopMonitor:
				return
			case <-ctx.Done():
				return
			case <-ticker.C:
				if check() != nil {
					return
				}
			}
		}
	}()
	defer func() { close(stopMonitor); <-monitorDone }()
	stage = "guarded_drain"
	if err = check(); err != nil {
		return err
	}
	if err = fn(ctx, check); err != nil {
		return err
	}
	stage = "final_checkpoint"
	return check()
}
