// Package releasepostal binds the existing read-only postal API to a public set.
package releasepostal

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"log/slog"
	"net/http"
	"os"
	"strings"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
)

type Config struct {
	Manifest    releases.Manifest
	Descriptors map[string][]byte
	Store       *postal.Store
}

type Adapter struct {
	refs    map[string]releases.Ref
	store   *postal.Store
	binding []byte
	handler http.Handler
	closed  atomic.Bool
}

func digest(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

func New(ctx context.Context, c Config) (*Adapter, error) {
	if c.Store == nil || c.Manifest.Validate() != nil || len(c.Descriptors) != 3 {
		return nil, releasepool.ErrContext
	}
	b, err := c.Store.Binding(ctx)
	if err != nil || b.Release.Kind != "synthetic" {
		return nil, releasepool.ErrContext
	}
	raw, _ := json.Marshal(b)
	a := &Adapter{refs: map[string]releases.Ref{}, store: c.Store, binding: raw}
	for _, kind := range []string{"coverage", "postal", "adjacency"} {
		d, err := releases.DecodeArtifact(c.Descriptors[kind])
		canonical, _ := json.Marshal(d)
		ref := c.Manifest.Components[kind]
		if err != nil || d.Kind != kind || d.Release != ref.Release || digest(canonical) != ref.SHA256 || digest(c.Descriptors[kind]) != ref.SHA256 || d.PayloadSHA256 != digest(raw) {
			return nil, releasepool.ErrContext
		}
		for k, want := range d.Requires {
			if c.Manifest.Components[k] != want {
				return nil, releasepool.ErrContext
			}
		}
		a.refs[kind] = ref
	}
	public := postal.Handler(c.Store)
	a.handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		started := time.Now()
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" && r.Method != "HEAD" {
			w.WriteHeader(405)
			return
		}
		p := strings.Split(strings.TrimPrefix(r.URL.Path, "/"), "/")
		if r.URL.RawPath != "" || len(p) < 1 || len(p) > 2 || !(postal.ValidCode(p[0]) || p[0] == "at-point" && len(p) == 1) || len(p) == 2 && p[1] != "geometry" && p[1] != "neighbors" {
			http.NotFound(w, r)
			return
		}
		if a.probe(r.Context()) != nil {
			failure(r.Context(), "model", started)
			unavailable(w)
			return
		}
		req := r.Clone(r.Context())
		u := *r.URL
		u.Path = "/api/v1/countries/IN/postal-codes" + r.URL.Path
		req.URL = &u
		req.Method = "GET"
		out := &buffer{header: make(http.Header)}
		public.ServeHTTP(out, req)
		if out.overflow || a.probe(r.Context()) != nil {
			failure(r.Context(), "projection", started)
			unavailable(w)
			return
		}
		w.Header().Set("Content-Type", out.header.Get("Content-Type"))
		if etag := out.header.Get("ETag"); etag != "" {
			w.Header().Set("ETag", etag)
		}
		status := out.status
		if status == 0 {
			status = 200
		}
		w.WriteHeader(status)
		if r.Method != "HEAD" {
			_, _ = w.Write(out.body.Bytes())
		}
	})
	return a, nil
}

func unavailable(w http.ResponseWriter) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(503)
	_, _ = w.Write([]byte(`{"error":{"code":"POSTAL_UNAVAILABLE"}}`))
}
func (a *Adapter) probe(ctx context.Context) error {
	if a.closed.Load() || ctx.Err() != nil {
		return releasepool.ErrUnavailable
	}
	b, err := a.store.Binding(ctx)
	raw, _ := json.Marshal(b)
	if err != nil || !bytes.Equal(raw, a.binding) || a.closed.Load() || ctx.Err() != nil {
		return releasepool.ErrUnavailable
	}
	return nil
}
func (a *Adapter) Backend() releasepool.Backend {
	refs := map[string]releases.Ref{}
	for k, v := range a.refs {
		refs[k] = v
	}
	return releasepool.Backend{Components: refs, Handler: a.handler, Probe: a.probe, Close: func() { a.closed.Store(true) }}
}

type buffer struct {
	header   http.Header
	body     bytes.Buffer
	status   int
	overflow bool
}

func (b *buffer) Header() http.Header { return b.header }
func (b *buffer) WriteHeader(s int) {
	if b.status == 0 && s >= 200 {
		b.status = s
	}
}
func (b *buffer) Write(p []byte) (int, error) {
	if b.body.Len()+len(p) > postal.OutputLimit {
		b.overflow = true
		return 0, releasepool.ErrUnavailable
	}
	if b.status == 0 {
		b.status = 200
	}
	return b.body.Write(p)
}

var logger = slog.New(slog.NewJSONHandler(os.Stderr, nil))

func failure(ctx context.Context, stage string, started time.Time) {
	cause := "model_unavailable"
	if ctx.Err() != nil {
		cause = "context_unavailable"
	}
	logger.ErrorContext(ctx, "public_postal_failure", "operation", "release_postal", "stage", stage, "request_id", releasepool.RequestCorrelation(ctx), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
}
