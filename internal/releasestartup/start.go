package releasestartup

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"net/http"
	"os"
	"sync"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/nationalrelease"
)

var log = slog.New(slog.NewJSONHandler(os.Stderr, nil))

// Host owns all serving resources. Close is idempotent; callers first drain HTTP.
type Host struct {
	http.Handler
	close    func()
	drain    func(context.Context) error
	mu       sync.Mutex
	stopping atomic.Bool
	closed   sync.Once
}

func (h *Host) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if h.stopping.Load() {
		started := time.Now()
		var entropy [16]byte
		_, _ = rand.Read(entropy[:])
		id := hex.EncodeToString(entropy[:])
		w.Header().Set("X-Request-ID", id)
		log.Warn("public_request_refused", "operation", "public_shutdown", "stage", "request_fenced", "request_id", id, "duration_seconds", time.Since(started).Seconds(), "error_kind", "host_stopping")
		w.Header().Set("Cache-Control", "no-store")
		http.Error(w, "Public release unavailable", http.StatusServiceUnavailable)
		return
	}
	h.Handler.ServeHTTP(w, r)
}

// Shutdown requires the caller to drain HTTP first. A failed child stop keeps
// the host fenced and retains cleanup handles for an explicit retry.
func (h *Host) Shutdown(ctx context.Context) error {
	started := time.Now()
	h.stopping.Store(true)
	h.mu.Lock()
	defer h.mu.Unlock()
	if h.drain != nil {
		if err := h.drain(ctx); err != nil {
			var entropy [16]byte
			_, _ = rand.Read(entropy[:])
			log.Error("public_shutdown_failed", "operation", "public_shutdown", "stage", "native_drain", "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", "native_drain_unavailable")
			return err
		}
	}
	h.closed.Do(h.close)
	return nil
}

func (h *Host) Close() error {
	ctx, cancel := context.WithTimeout(context.Background(), 40*time.Second)
	defer cancel()
	return h.Shutdown(ctx)
}

// starters is one start function for each mode that the configuration knows.
var starters = map[string]func(context.Context, Config) (*Host, error){
	"production": startProduction, "regional_development": startRegional, "engineering": startEngineering,
}

// Start opens the serving host of the configured mode.
func Start(parent context.Context, c Config) (*Host, error) {
	start, known := starters[c.Mode]
	if !known {
		start = startEngineering // refuses the configuration, with the log line of a failed startup
	}
	return start(parent, c)
}

func startProduction(parent context.Context, c Config) (*Host, error) {
	if c.validate() != nil {
		return nil, ErrConfiguration
	}
	h, err := nationalrelease.Start(parent, *c.National)
	if err != nil {
		return nil, err
	}
	return &Host{Handler: h, close: h.Close}, nil
}
