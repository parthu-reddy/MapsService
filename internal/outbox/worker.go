// Package outbox runs the idempotent invalidation worker that the architecture
// contract requires: every committed mutation event is applied to its schema's
// delivered-invalidation watermark, with bounded jittered retries and a visible
// dead-letter state. Exactly-once delivery is not assumed.
//
// Overlays, publication projections and job results are read live under the
// current authority transaction, so the watermark records delivery; it is never
// the source of read-your-write or of an authorisation decision.
package outbox

import (
	"context"
	"crypto/rand"
	"errors"
	"log/slog"
	"time"

	"mapsservice.local/maps/internal/access"
)

// Queue is one schema's outbox: its authority store and a stable log name.
type Queue struct {
	Name  string
	Store access.Store
}

// Config bounds one worker. Batch is the events taken per queue per tick.
type Config struct {
	Interval time.Duration
	Batch    int
	Policy   access.DispatchPolicy
	Logger   *slog.Logger
}

// DefaultConfig is the product policy: a 1 s tick, batches of 50, eight
// attempts with 1 s → 60 s jittered backoff (about 2 minutes before a dead letter).
func DefaultConfig() Config {
	return Config{Interval: time.Second, Batch: 50, Policy: access.DispatchPolicy{MaxAttempts: 8, BaseDelay: time.Second, MaxDelay: time.Minute}}
}

var ErrConfig = errors.New("invalid outbox worker configuration")

func (c Config) valid() bool {
	return c.Interval >= 10*time.Millisecond && c.Interval <= time.Minute && c.Batch >= 1 && c.Batch <= 100
}

// Run dispatches every queue each tick until ctx ends. A failed tick is logged
// and retried on the next tick; the worker never stops serving on its own.
func Run(ctx context.Context, c Config, queues ...Queue) error {
	if !c.valid() || len(queues) == 0 {
		return ErrConfig
	}
	for _, q := range queues {
		if q.Name == "" {
			return ErrConfig
		}
	}
	logger := c.Logger
	if logger == nil {
		logger = slog.Default()
	}
	ticker := time.NewTicker(c.Interval)
	defer ticker.Stop()
	for {
		for _, q := range queues {
			Tick(ctx, c, logger, q)
		}
		select {
		case <-ctx.Done():
			return nil
		case <-ticker.C:
		}
	}
}

// Tick dispatches one batch from one queue and logs any non-empty outcome.
func Tick(ctx context.Context, c Config, logger *slog.Logger, q Queue) access.Dispatched {
	started := time.Now()
	runID := rand.Text()
	out, err := q.Store.Dispatch(ctx, c.Policy, c.Batch, q.Store.InvalidationSink())
	elapsed := time.Since(started).Seconds()
	attrs := []any{"operation", "outbox_dispatch", "queue", q.Name, "run_id", runID, "duration_seconds", elapsed,
		"delivered", out.Delivered, "failed", out.Failed, "dead_lettered", out.DeadLettered}
	switch {
	case err != nil && ctx.Err() != nil:
		// Shutdown: the in-flight transaction rolled back; the row stays pending.
	case err != nil:
		logger.Error("outbox_dispatch_unavailable", append(attrs, "stage", "dispatch", "error_kind", errorKind(err))...)
	case out.DeadLettered > 0:
		logger.Error("outbox_dead_lettered", append(attrs, "stage", "dead_letter", "error_kind", "sink_attempts_exhausted")...)
	case out.Failed > 0:
		logger.Warn("outbox_delivery_deferred", append(attrs, "stage", "retry_scheduled", "error_kind", "sink_failed")...)
	case out.Delivered > 0:
		logger.Info("outbox_delivered", append(attrs, "stage", "delivered")...)
	}
	return out
}

func errorKind(err error) string {
	switch {
	case errors.Is(err, access.ErrDenied):
		return "invalid_policy"
	case errors.Is(err, context.DeadlineExceeded):
		return "deadline_exceeded"
	default:
		return "database_unavailable"
	}
}
