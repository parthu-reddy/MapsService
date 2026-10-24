package identity

import (
	"context"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
	"sync"
	"time"
)

type configuredHandler struct {
	mu      sync.Mutex
	config  Config
	bff     *BFF
	retryAt time.Time
	connect func(context.Context, Config) (*BFF, error)
}

// Configured preserves independent public serving during provider startup
// outages. Discovery retries are bounded and never become anonymous authority.
// It is deliberately process-local; restarting discards all login sessions.
func Configured(c Config) http.Handler {
	return httpapi.NewControls(httpapi.DefaultControlPolicy(c.PublicOrigin)).Wrap(&configuredHandler{config: c, connect: New})
}

func (h *configuredHandler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Referrer-Policy", "no-referrer")
	h.mu.Lock()
	if h.bff == nil && !time.Now().Before(h.retryAt) {
		ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
		h.bff, _ = h.connect(ctx, h.config)
		cancel()
		h.retryAt = time.Now().Add(5 * time.Second)
	}
	b := h.bff
	h.mu.Unlock()
	if b == nil {
		deny(w, 503)
		return
	}
	b.ServeHTTP(w, r)
}
