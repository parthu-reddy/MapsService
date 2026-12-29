package releasestartup

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/url"
	"sync"
	"time"

	"mapsservice.local/maps/internal/countrymap"
	"mapsservice.local/maps/internal/regionalmap"
)

// startRegional serves the local regional map, with the country preview beside it when that is configured.
func startRegional(parent context.Context, c Config) (*Host, error) {
	if c.validate() != nil {
		return nil, ErrConfiguration
	}
	h, err := regionalmap.Start(parent, *c.Regional, c.WebDirectory, c.PublicURL)
	if err != nil {
		return nil, err
	}
	if c.Country == nil {
		return &Host{Handler: h, close: h.Close}, nil
	}
	started := time.Now()
	ctx, cancel := context.WithTimeout(parent, 90*time.Second)
	defer cancel()
	country, err := countrymap.Open(ctx, *c.Country, log)
	if err != nil {
		h.Close()
		log.Error("country_workspace_startup_failed", "operation", "country_workspace_startup", "stage", "country_archive_and_index", "run_id", c.Country.QASHA256, "elapsed_seconds", time.Since(started).Seconds(), "error_kind", "COUNTRY_MAP_UNAVAILABLE")
		return nil, err
	}
	public, _ := url.Parse(c.PublicURL)
	options := countryOptions{public, c.Country.PublicURL}
	handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch {
		case r.URL.Path == public.Path+"api/v1/release/map-options.json":
			options.ServeHTTP(w, r)
		case country.Handles(r.URL.Path):
			country.ServeHTTP(w, r)
		default:
			h.ServeHTTP(w, r)
		}
	})
	var once sync.Once
	return &Host{Handler: handler, close: func() { once.Do(func() { country.Close(); h.Close() }) }}, nil
}

// countryOptions names the country preview to the page.
type countryOptions struct {
	public  *url.URL
	country string
}

func (o countryOptions) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	at := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	requestID := hex.EncodeToString(entropy[:])
	w.Header().Set("X-Request-ID", requestID)
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	if r.Host != o.public.Host || r.Method != "GET" || r.URL.RawQuery != "" || r.URL.ForceQuery || r.URL.RawPath != "" {
		log.Warn("country_workspace_request_failed", "operation", "country_map_options", "stage", "validation", "request_id", requestID, "elapsed_seconds", time.Since(at).Seconds(), "error_kind", "MALFORMED_REQUEST")
		http.Error(w, "Invalid public map request", 400)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "country_url": o.country + "preview.json"})
}
