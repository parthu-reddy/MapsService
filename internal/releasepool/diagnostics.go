package releasepool

import (
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"net/http"
	"os"
	"time"
)

var transportLog = slog.New(slog.NewJSONHandler(os.Stderr, nil))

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
