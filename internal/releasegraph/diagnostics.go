package releasegraph

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log/slog"
	"os"
	"time"
)

var graphLog = slog.New(slog.NewJSONHandler(os.Stderr, nil))

func correlation() string {
	var entropy [16]byte
	if _, err := rand.Read(entropy[:]); err != nil {
		return ""
	}
	return hex.EncodeToString(entropy[:])
}

// Stage/cause arguments are code-owned. Never include native errors, request
// headers/URLs, profile identities, coordinates or arbitrary handler content.
func graphFailure(ctx context.Context, id, stage string, started time.Time, cause string) {
	if errors.Is(ctx.Err(), context.DeadlineExceeded) {
		cause = "deadline_exceeded"
	} else if ctx.Err() != nil {
		cause = "context_canceled"
	}
	graphLog.ErrorContext(ctx, "public_graph_failure", "operation", "release_graph", "stage", stage,
		"request_id", id, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
}
