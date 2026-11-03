package releasepool

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log/slog"
	"os"
	"time"
)

var flowLog = slog.New(slog.NewJSONHandler(os.Stderr, nil))

// One fixed-size record per slow operation, or failed acquisition. This adds
// neither an asynchronous queue nor per-request metric labels. Existing error
// records retain their specific refusal cause and share this request ID.
type flowObservation struct {
	started, previous time.Time
	operation         string
	stage             int
	elapsed           [6]time.Duration
}

func newFlowObservation(operation string) flowObservation {
	now := time.Now()
	return flowObservation{started: now, previous: now, operation: operation}
}

func (o *flowObservation) next(stage int) {
	now := time.Now()
	o.elapsed[o.stage] += now.Sub(o.previous)
	o.previous, o.stage = now, stage
}

func (o *flowObservation) finish(ctx context.Context, err error) {
	o.next(o.stage)
	total := time.Since(o.started)
	if err == nil && total < 100*time.Millisecond {
		return
	}
	names := [6]string{"preflight_queue", "initial_snapshot", "eligibility", "lease_queue", "selected_check", "complete"}
	if o.operation == "release_response" {
		names = [6]string{"lease_lock", "validation", "backend", "final_admission", "projection", "response"}
	}
	cause, contextState := "slow_operation", "active"
	if err != nil {
		cause = "admission_unavailable"
		if errors.Is(err, ErrBusy) {
			cause = "bounded_capacity_unavailable"
		}
		if errors.Is(err, ErrReload) {
			cause = "release_reload_required"
		}
	}
	if errors.Is(ctx.Err(), context.DeadlineExceeded) {
		contextState, cause = "deadline_exceeded", "deadline_exceeded"
	} else if ctx.Err() != nil {
		contextState, cause = "canceled", "context_canceled"
	}
	id := RequestCorrelation(ctx)
	if id == "" {
		var entropy [16]byte
		_, _ = rand.Read(entropy[:])
		id = hex.EncodeToString(entropy[:])
	}
	attrs := []any{"operation", o.operation, "stage", names[o.stage], "request_id", id, "duration_seconds", total.Seconds(), "error_kind", cause, "context_state", contextState}
	for i, name := range names {
		attrs = append(attrs, name+"_seconds", o.elapsed[i].Seconds())
	}
	flowLog.Warn("public_release_observation", attrs...)
}
