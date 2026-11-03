package releasepool

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"net/http"
	"os"
	"time"

	"mapsservice.local/maps/internal/releases"
)

var transportLog = slog.New(slog.NewJSONHandler(os.Stderr, nil))

type transportCorrelationKey struct{}

// RequestCorrelation returns only the ID installed by the coordinator's trusted
// response boundary. It never reads a caller's request headers.
func RequestCorrelation(ctx context.Context) string {
	id, _ := ctx.Value(transportCorrelationKey{}).(string)
	return id
}

func transportContext(ctx context.Context, w http.ResponseWriter) context.Context {
	id := w.Header().Get("X-Request-ID")
	return releases.WithReadCorrelation(context.WithValue(ctx, transportCorrelationKey{}, id), id)
}

// Reuse an enclosing server's response correlation, never a caller header.
// Direct native/public hosts get a fresh correlation at this boundary.
func beginTransport(w http.ResponseWriter) time.Time {
	if w.Header().Get("X-Request-ID") == "" {
		var entropy [16]byte
		if _, err := rand.Read(entropy[:]); err == nil {
			w.Header().Set("X-Request-ID", hex.EncodeToString(entropy[:]))
		}
	}
	return time.Now()
}

func transportFailure(w http.ResponseWriter, stage string, started time.Time, cause string) {
	// Arguments are code-owned. Never log paths, origins, headers, release IDs,
	// private content or arbitrary adapter/registry error text.
	transportLog.Error("public_release_failure", "operation", "release_transport", "stage", stage, "request_id", w.Header().Get("X-Request-ID"), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
}

func retentionFailure(ctx context.Context, started time.Time, stage, cause string) {
	id := RequestCorrelation(ctx)
	if id == "" {
		var entropy [16]byte
		if _, err := rand.Read(entropy[:]); err == nil {
			id = hex.EncodeToString(entropy[:])
		}
	}
	transportLog.Error("public_release_failure", "operation", "release_retention", "stage", stage, "request_id", id, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
}

func admissionFailure(ctx context.Context, started time.Time, stage, cause string) {
	id := RequestCorrelation(ctx)
	if id == "" {
		var entropy [16]byte
		if _, err := rand.Read(entropy[:]); err == nil {
			id = hex.EncodeToString(entropy[:])
		}
	}
	transportLog.Error("public_release_failure", "operation", "release_admission", "stage", stage, "request_id", id, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
}
