package terrain

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"log/slog"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"time"
)

// HTTPConfig is supplied by an owning release host, never by request input.
// Check must verify current source/release admission. This adapter is unmounted
// by default and cannot turn raster metadata into an admission decision.
type HTTPConfig struct {
	PublicURL string
	Bounds    [4]float64
	// SampleBounds may include the halo outside advertised complete-tile bounds.
	// It is a trusted source footprint, never supplied by a client request.
	SampleBounds *[4]float64
	MinZoom      int
	Check        func(context.Context) error
	Logger       *slog.Logger
}

type Capabilities struct {
	Version        int        `json:"version"`
	Release        string     `json:"release"`
	Bounds         [4]float64 `json:"bounds"`
	MinZoom        int        `json:"minzoom"`
	MaxZoom        int        `json:"maxzoom"`
	TileSize       int        `json:"tile_size"`
	Encoding       string     `json:"encoding"`
	EncodingStepM  float64    `json:"encoding_step_m"`
	SourceAccuracy string     `json:"source_accuracy"`
	DEM            string     `json:"dem"`
	Hillshade      string     `json:"hillshade"`
	Metadata       Metadata   `json:"metadata"`
}

// Rendering remains an internal dependency; callers cannot supply it through
// configuration or HTTP. Scheduling tests isolate CPU cost from admission bounds.
type tileRenderer func(context.Context, Source, string, string, int, int, int) (Tile, error)

type HTTPServer struct {
	cfg     HTTPConfig
	source  Source
	meta    Metadata
	prefix  string
	root    string
	gate    chan struct{}
	pending chan struct{}
	render  tileRenderer
}

// NewHTTP binds one immutable elevation source to an explicit release and
// geographic footprint. Admission is checked before and after every response,
// including conditional/HEAD reads. The host must own source Close/lifecycle.
func NewHTTP(source Source, c HTTPConfig) (*HTTPServer, error) {
	u, err := url.Parse(c.PublicURL)
	if err != nil || u.Host == "" || u.User != nil || u.RawQuery != "" || u.ForceQuery || u.Fragment != "" || u.RawPath != "" || !strings.HasSuffix(u.Path, "/") || strings.Contains(u.Path, "//") || u.Scheme != "https" && !(u.Scheme == "http" && net.ParseIP(u.Hostname()).IsLoopback()) || c.Check == nil || source == nil {
		return nil, ErrInput
	}
	for _, p := range strings.Split(strings.Trim(u.Path, "/"), "/") {
		if p == "." || p == ".." {
			return nil, ErrInput
		}
		for _, ch := range p {
			if !(ch >= 'a' && ch <= 'z' || ch >= 'A' && ch <= 'Z' || ch >= '0' && ch <= '9' || ch == '-' || ch == '_') {
				return nil, ErrInput
			}
		}
	}
	m := source.Metadata()
	b := c.Bounds
	if !valid(m) || c.MinZoom < 0 || c.MinZoom > m.MaxZoom || !finite(b[0]) || !finite(b[1]) || !finite(b[2]) || !finite(b[3]) || b[0] < -180 || b[2] > 180 || b[1] < -85.051129 || b[3] > 85.051129 || b[0] >= b[2] || b[1] >= b[3] {
		return nil, ErrInput
	}
	if c.SampleBounds != nil {
		s := *c.SampleBounds
		if !finite(s[0]) || !finite(s[1]) || !finite(s[2]) || !finite(s[3]) || s[0] < -180 || s[2] > 180 || s[1] < -85.051129 || s[3] > 85.051129 || s[0] > b[0] || s[1] > b[1] || s[2] < b[2] || s[3] < b[3] {
			return nil, ErrInput
		}
		copyBounds := s
		c.SampleBounds = &copyBounds
	}
	if c.Logger == nil {
		c.Logger = slog.Default()
	}
	return &HTTPServer{cfg: c, source: source, meta: m, prefix: u.Path, root: m.Release[7:] + "/", gate: make(chan struct{}, 2), pending: make(chan struct{}, 16), render: Render}, nil
}

type footprintSource struct {
	Source
	bounds [4]float64
}

func (s footprintSource) Sample(ctx context.Context, lon, lat float64) (float64, bool, error) {
	if lon < s.bounds[0] || lon > s.bounds[2] || lat < s.bounds[1] || lat > s.bounds[3] {
		return 0, false, ErrUnavailable
	}
	return s.Source.Sample(ctx, lon, lat)
}

func (h *HTTPServer) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	id := hex.EncodeToString(entropy[:])
	logger, sharedID := httpapi.RequestDiagnostics(r.Context())
	if sharedID != "" {
		id = sharedID
	} else {
		logger = h.cfg.Logger
	}
	w.Header().Set("X-Request-ID", id)
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Access-Control-Allow-Origin", "*")
	fail := func(status int, stage, code string) {
		logger.Warn("terrain_request_refused", "operation", "terrain_http", "stage", stage, "request_id", id, "duration_seconds", time.Since(started).Seconds(), "error_kind", code)
		w.Header().Del("ETag")
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(status)
		if r.Method != http.MethodHead {
			_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": code}})
		}
	}
	if r.URL.RawQuery != "" || r.URL.ForceQuery || r.URL.RawPath != "" || r.URL.EscapedPath() != r.URL.Path || !strings.HasPrefix(r.URL.Path, h.prefix) {
		fail(404, "path", "TERRAIN_NOT_FOUND")
		return
	}
	n := strings.TrimPrefix(r.URL.Path, h.prefix)
	kind := ""
	var z, x, y int
	if n != "capabilities.json" {
		if !strings.HasPrefix(n, h.root) {
			fail(404, "release", "TERRAIN_NOT_FOUND")
			return
		}
		parts := strings.Split(strings.TrimPrefix(n, h.root), "/")
		if len(parts) != 4 || parts[0] != "dem" && parts[0] != "hillshade" || !strings.HasSuffix(parts[3], ".png") {
			fail(404, "path", "TERRAIN_NOT_FOUND")
			return
		}
		kind = parts[0]
		values := []*int{&z, &x, &y}
		for i, p := range []string{parts[1], parts[2], strings.TrimSuffix(parts[3], ".png")} {
			value, err := strconv.Atoi(p)
			if err != nil || value < 0 || strconv.Itoa(value) != p {
				fail(404, "path", "TERRAIN_NOT_FOUND")
				return
			}
			*values[i] = value
		}
		if z < h.cfg.MinZoom || z > h.meta.MaxZoom || x >= 1<<z || y >= 1<<z {
			fail(404, "zoom_coverage", "TERRAIN_NOT_FOUND")
			return
		}
	}
	if r.Method == http.MethodOptions {
		if headers := r.Header.Get("Access-Control-Request-Headers"); headers != "" || r.Header.Get("Access-Control-Request-Method") != "GET" && r.Header.Get("Access-Control-Request-Method") != "HEAD" {
			fail(403, "cors", "TERRAIN_CORS_DENIED")
			return
		}
		w.Header().Set("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
		w.WriteHeader(204)
		return
	}
	if r.Method != http.MethodGet && r.Method != http.MethodHead {
		w.Header().Set("Allow", "GET, HEAD, OPTIONS")
		fail(405, "method", "METHOD_NOT_ALLOWED")
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
	defer cancel()
	check := func() bool { return ctx.Err() == nil && h.cfg.Check(ctx) == nil && h.source.Metadata() == h.meta }
	if !check() {
		fail(503, "admission", "TERRAIN_UNAVAILABLE")
		return
	}
	var raw []byte
	mime := "application/json"
	if kind == "" {
		c := Capabilities{Version: 1, Release: h.meta.Release, Bounds: h.cfg.Bounds, MinZoom: h.cfg.MinZoom, MaxZoom: h.meta.MaxZoom, TileSize: Size, Encoding: "mapbox", EncodingStepM: .1, SourceAccuracy: "unverified", DEM: h.cfg.PublicURL + h.root + "dem/{z}/{x}/{y}.png", Hillshade: h.cfg.PublicURL + h.root + "hillshade/{z}/{x}/{y}.png", Metadata: h.meta}
		raw, _ = json.Marshal(c)
	} else {
		select {
		case h.pending <- struct{}{}:
			defer func() { <-h.pending }()
		default:
			w.Header().Set("Retry-After", "1")
			fail(429, "capacity", "TERRAIN_BUSY")
			return
		}
		select {
		case h.gate <- struct{}{}:
			defer func() { <-h.gate }()
		case <-ctx.Done():
			fail(503, "queue_deadline", "TERRAIN_UNAVAILABLE")
			return
		}
		if !check() {
			fail(503, "queued_admission", "TERRAIN_UNAVAILABLE")
			return
		}
		bounds := h.cfg.Bounds
		if h.cfg.SampleBounds != nil {
			bounds = *h.cfg.SampleBounds
		}
		tile, err := h.render(ctx, footprintSource{h.source, bounds}, h.meta.Release, kind, z, x, y)
		if err != nil {
			stage := "render"
			if errors.Is(err, ErrCancelled) {
				stage = "cancelled"
			}
			fail(503, stage, "TERRAIN_UNAVAILABLE")
			return
		}
		raw, mime = tile.PNG, "image/png"
	}
	if !check() {
		fail(503, "response_fence", "TERRAIN_UNAVAILABLE")
		return
	}
	digest := sha256.Sum256(raw)
	etag := `"` + hex.EncodeToString(digest[:]) + `"`
	w.Header().Set("ETag", etag)
	w.Header().Set("Content-Type", mime)
	w.Header().Set("Access-Control-Expose-Headers", "ETag, X-Request-ID")
	// No-store keeps current capability/admission withdrawal observable. Source
	// identity remains exact without treating a cached prior response as authority.
	if r.Header.Get("If-None-Match") == etag {
		w.WriteHeader(http.StatusNotModified)
		return
	}
	w.Header().Set("Content-Length", strconv.Itoa(len(raw)))
	if r.Method == http.MethodHead {
		return
	}
	_, _ = w.Write(raw)
}
