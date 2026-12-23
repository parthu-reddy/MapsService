// Package releasebootstrap builds the one startup document the browser reads before it constructs the map
// (contracts/openapi/maps-v1.json, ReleaseBootstrap). Every release server mounts this handler, so all of them answer
// with the same shape.
package releasebootstrap

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"regexp"
	"strings"
	"sync"
	"time"
)

// MaxBytes bounds the document. The browser refuses a longer one.
const MaxBytes = 16 << 10

var ErrInvalid = errors.New("RELEASE_BOOTSTRAP_CONFIGURATION_INVALID")
var errAssets = errors.New("RELEASE_BOOTSTRAP_ASSETS_UNAVAILABLE")
var revisionDigest = regexp.MustCompile(`^[a-f0-9]{64}$`)
var log = slog.New(slog.NewJSONHandler(os.Stderr, nil))

// The same words as internal/edge's capabilities; a test there holds them equal.
const (
	reasonActive      = "RELEASE_ACTIVE"
	reasonUnavailable = "DATA_RELEASE_UNAVAILABLE"
)

// Notice is one data notice and the source it covers.
type Notice struct {
	Services     []string `json:"services"`
	Text         string   `json:"text"`
	SourceSHA256 string   `json:"source_sha256"`
}

// SearchOptions states what search and PIN lookup cover in this set.
type SearchOptions struct {
	Version            int             `json:"version"`
	Scope              string          `json:"scope"`
	SearchKind         string          `json:"search_kind"`
	PostalDirectory    string          `json:"postal_directory"`
	ProductionAdmitted bool            `json:"production_admitted"`
	PostalBoundaries   string          `json:"postal_boundaries"`
	PostalPointLookup  string          `json:"postal_point_lookup"`
	PostalNeighbors    string          `json:"postal_neighbors"`
	SearchSource       json.RawMessage `json:"search_source,omitempty"`
}

type Config struct {
	// Base is the public path of the release API; Public answers v1/context and v1/sets/ below it.
	Base   string
	Public http.Handler
	// SearchOptions and Notices are null in the document when the server has none.
	SearchOptions *SearchOptions
	Notices       []Notice
	// Assets reads the asset release this set is served beside. Nil means the set serves its own tiles. A failed read
	// leaves assets null and the map feature unavailable; it never refuses the whole document.
	Assets func(context.Context) (json.RawMessage, error)
	// Suggest says the set's search service holds a type-ahead index; the browser asks for suggestions only then.
	Suggest bool
}

type feature struct {
	Available bool   `json:"available"`
	Reason    string `json:"reason"`
}

type attribution struct {
	Version int      `json:"version"`
	Notices []Notice `json:"notices"`
}

// startupDocument is ReleaseBootstrap in the schema's order.
type startupDocument struct {
	Version           int                `json:"version"`
	Base              string             `json:"base"`
	Context           json.RawMessage    `json:"context"`
	RouteCapabilities json.RawMessage    `json:"route_capabilities"`
	SearchOptions     *SearchOptions     `json:"search_options"`
	Attribution       *attribution       `json:"attribution"`
	Assets            json.RawMessage    `json:"assets"`
	Features          map[string]feature `json:"features"`
	Suggest           feature            `json:"suggest"`
}

// New returns the handler for Base+"bootstrap".
func New(c Config) (http.Handler, error) {
	if !strings.HasPrefix(c.Base, "/") || !strings.HasSuffix(c.Base, "/") || strings.ContainsAny(c.Base, ".%?#\\") || strings.Contains(c.Base, "//") || c.Public == nil {
		return nil, ErrInvalid
	}
	return http.HandlerFunc(c.serve), nil
}

func (c Config) serve(w http.ResponseWriter, r *http.Request) {
	started := time.Now()
	w.Header().Set("X-Content-Type-Options", "nosniff")
	if r.Method != "GET" || r.URL.RawQuery != "" || r.URL.ForceQuery {
		refuse(w, http.StatusBadRequest, map[string]any{"error": map[string]string{"code": "MALFORMED_REQUEST", "message": "The request could not be completed."}})
		return
	}
	id := w.Header().Get("X-Request-ID")
	current := c.get(r.Context(), c.Base+"v1/context", id)
	if id == "" {
		if id = current.Header().Get("X-Request-ID"); id != "" {
			w.Header().Set("X-Request-ID", id)
		}
	}
	failure := func(level slog.Level, event, stage, cause string) {
		log.Log(r.Context(), level, event, "operation", "release_bootstrap", "stage", stage, "request_id", id, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
	}
	unavailable := func(stage, cause string) {
		failure(slog.LevelError, "release_bootstrap_failed", stage, cause)
		refuse(w, http.StatusServiceUnavailable, map[string]string{"code": "RELEASE_UNAVAILABLE", "remedy": "Reload the map to select a current compatible release."})
	}
	if current.Code != http.StatusOK {
		failure(slog.LevelWarn, "release_bootstrap_failed", "context", "context_refused")
		w.Header().Set("Content-Type", current.Header().Get("Content-Type"))
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(current.Code)
		_, _ = w.Write(current.Body.Bytes())
		return
	}
	var issued struct {
		Services map[string]string `json:"services"`
	}
	if json.Unmarshal(current.Body.Bytes(), &issued) != nil {
		unavailable("context", "context_invalid")
		return
	}
	// The capabilities come from the set this context names, never from whichever is current by now.
	graph := issued.Services["graph"]
	if !strings.HasPrefix(graph, c.Base+"v1/sets/") || !strings.HasSuffix(graph, "/graph/") {
		unavailable("context", "context_invalid")
		return
	}
	routes := c.get(r.Context(), graph+"capabilities", id)
	if routes.Code != http.StatusOK || !object(routes.Body.Bytes()) {
		unavailable("route_capabilities", "capabilities_unavailable")
		return
	}
	out := startupDocument{Version: 1, Base: c.Base, Context: current.Body.Bytes(), RouteCapabilities: routes.Body.Bytes(), SearchOptions: c.SearchOptions}
	if len(c.Notices) != 0 {
		out.Attribution = &attribution{1, c.Notices}
	}
	if c.Assets != nil {
		raw, err := c.Assets(r.Context())
		switch {
		case err != nil:
			failure(slog.LevelWarn, "release_bootstrap_degraded", "assets", "assets_unavailable")
		case !object(raw):
			failure(slog.LevelWarn, "release_bootstrap_degraded", "assets", "assets_invalid")
		default:
			out.Assets = raw
		}
	}
	// A context is only issued when every backend's probe passed, so a listed service is a ready one.
	state := func(available bool) feature {
		if available {
			return feature{true, reasonActive}
		}
		return feature{false, reasonUnavailable}
	}
	out.Features = map[string]feature{
		"map":     state(c.Assets == nil || out.Assets != nil),
		"postal":  state(issued.Services["postal"] != ""),
		"routing": state(graph != ""),
		"editing": state(false),
		"search":  state(issued.Services["search"] != ""),
		"terrain": state(false),
	}
	out.Suggest = state(c.Suggest)
	body, err := json.Marshal(out)
	if err != nil {
		unavailable("context", "context_invalid")
		return
	}
	if len(body) > MaxBytes {
		unavailable("size", "document_too_large")
		return
	}
	sum := sha256.Sum256(body)
	etag := `"` + hex.EncodeToString(sum[:]) + `"`
	w.Header().Set("ETag", etag)
	w.Header().Set("Cache-Control", "no-cache")
	completed := func(status int) {
		log.InfoContext(r.Context(), "release_bootstrap_completed", "operation", "release_bootstrap", "stage", "complete", "request_id", id, "duration_seconds", time.Since(started).Seconds(), "status", status)
	}
	if matches(r.Header.Get("If-None-Match"), etag) {
		w.WriteHeader(http.StatusNotModified)
		completed(http.StatusNotModified)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	_, _ = w.Write(body)
	completed(http.StatusOK)
}

// get asks the public release handler in this process. No client header is carried over.
func (c Config) get(ctx context.Context, path, id string) *httptest.ResponseRecorder {
	w := httptest.NewRecorder()
	if id != "" {
		w.Header().Set("X-Request-ID", id)
	}
	r := &http.Request{Method: "GET", URL: &url.URL{Path: path}, Proto: "HTTP/1.1", ProtoMajor: 1, ProtoMinor: 1, Header: http.Header{}, Body: http.NoBody, Host: "localhost"}
	c.Public.ServeHTTP(w, r.WithContext(ctx))
	return w
}

func object(raw []byte) bool {
	var v map[string]json.RawMessage
	return json.Unmarshal(raw, &v) == nil && v != nil
}

func refuse(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(body)
}

func matches(raw, etag string) bool {
	for _, v := range strings.Split(raw, ",") {
		v = strings.TrimSpace(v)
		if v == "*" || strings.TrimPrefix(v, "W/") == etag {
			return true
		}
	}
	return false
}

// HTTPAssets reads one immutable release.json from the assets service at origin and keeps it once it has been read.
func HTTPAssets(origin, revision string) (func(context.Context) (json.RawMessage, error), error) {
	u, err := url.Parse(origin)
	if err != nil || (u.Scheme != "http" && u.Scheme != "https") || u.Hostname() == "" || u.User != nil || (u.Path != "" && u.Path != "/") || u.RawQuery != "" || u.ForceQuery || u.Fragment != "" || !revisionDigest.MatchString(revision) {
		return nil, ErrInvalid
	}
	target := u.Scheme + "://" + u.Host + "/assets/" + revision + "/release.json"
	client := &http.Client{Timeout: time.Second, Transport: &http.Transport{Proxy: nil}, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	var mu sync.Mutex
	var kept json.RawMessage
	return func(ctx context.Context) (json.RawMessage, error) {
		mu.Lock()
		cached := kept
		mu.Unlock()
		if cached != nil {
			return cached, nil
		}
		// Fetched outside the lock, so a slow assets service never queues readers behind one another.
		req, err := http.NewRequestWithContext(ctx, "GET", target, nil)
		if err != nil {
			return nil, errAssets
		}
		res, err := client.Do(req)
		if err != nil {
			return nil, errAssets
		}
		defer res.Body.Close()
		raw, err := io.ReadAll(io.LimitReader(res.Body, MaxBytes+1))
		var v struct {
			Version  int    `json:"version"`
			Revision string `json:"revision"`
		}
		if err != nil || res.StatusCode != http.StatusOK || len(raw) > MaxBytes || json.Unmarshal(raw, &v) != nil || v.Version != 1 || v.Revision != revision {
			return nil, errAssets
		}
		mu.Lock()
		defer mu.Unlock()
		kept = raw
		return raw, nil
	}, nil
}
