// Package releasesearch binds the existing bounded public discovery service to
// a releasepool backend. It neither publishes a release nor admits source data.
package releasesearch

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/http"
	"strings"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releasepostal"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/searchindex"
)

// Config contains host-owned resources. search pins canonical JSON of the
// verified searchindex.Manifest; poi pins canonical JSON of Store.Binding.
// Both descriptors retain the existing mandatory search_source/coverage edges.
// Each native process uses its own fixed loopback and Unix-socket namespace.
// The host retains those resources for the pool's lease/retention lifetime.
type Config struct {
	Manifest          releases.Manifest
	Descriptors       map[string][]byte
	Store             *discovery.Store
	Native            discovery.Native
	Postal            *postal.Store
	PostalDescriptors map[string][]byte
}

type Adapter struct {
	refs    map[string]releases.Ref
	store   *discovery.Store
	native  discovery.Native
	index   searchindex.Manifest
	binding []byte
	hash    string
	handler http.Handler
	closed  atomic.Bool
	postal  *releasepostal.Adapter
}

func digest(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }

// New verifies descriptor roots and actual decoded/native/database state. It
// changes neither the registry nor manager. Caller maps are never retained.
func New(parent context.Context, c Config) (*Adapter, error) {
	ctx, cancel := context.WithTimeout(parent, 15*time.Second)
	defer cancel()
	if c.Manifest.Validate() != nil || len(c.Descriptors) != 2 || c.Store == nil || c.Native.Root == nil || ctx.Err() != nil {
		return nil, releasepool.ErrContext
	}
	raw, err := json.Marshal(c.Manifest)
	if err != nil {
		return nil, releasepool.ErrContext
	}
	m, err := releases.Decode(raw)
	if err != nil {
		return nil, releasepool.ErrContext
	}
	index, err := searchindex.Verify(ctx, c.Native.Root)
	if err != nil || c.Native.Expected != index.Release {
		return nil, releasepool.ErrContext
	}
	binding, err := c.Store.Binding(ctx)
	if err != nil || binding.Release.Index != index.Release || binding.Release.SourceSHA != index.Files["source.osm"] || binding.Release.SourceID != index.SourceID || binding.Release.ProductionAdmitted {
		return nil, releasepool.ErrContext
	}
	indexRaw, _ := json.Marshal(index)
	bindingRaw, _ := json.Marshal(binding)
	a := &Adapter{refs: map[string]releases.Ref{}, store: c.Store, native: c.Native, index: index, binding: bindingRaw, hash: digest(raw)}
	for kind, payload := range map[string][]byte{"search": indexRaw, "poi": bindingRaw} {
		descriptor := c.Descriptors[kind]
		d, err := releases.DecodeArtifact(descriptor)
		canonical, _ := json.Marshal(d)
		ref := m.Components[kind]
		if err != nil || d.Kind != kind || d.Release != ref.Release || digest(descriptor) != ref.SHA256 || digest(canonical) != ref.SHA256 || d.PayloadSHA256 != digest(payload) {
			return nil, fmt.Errorf("%w: %s descriptor binding", releasepool.ErrContext, kind)
		}
		for dependency, want := range d.Requires {
			if m.Components[dependency] != want {
				return nil, fmt.Errorf("%w: %s dependency", releasepool.ErrContext, kind)
			}
		}
		a.refs[kind] = ref
	}
	if c.Postal != nil {
		a.postal, err = releasepostal.New(ctx, releasepostal.Config{Manifest: c.Manifest, Descriptors: c.PostalDescriptors, Store: c.Postal})
		if err != nil {
			return nil, err
		}
	} else if len(c.PostalDescriptors) != 0 {
		return nil, releasepool.ErrContext
	}
	if err := a.probe(ctx); err != nil {
		return nil, err
	}
	service := discovery.Service{Store: c.Store, Native: c.Native}
	if c.Postal != nil {
		service.Postal = c.Postal
	}
	public := discovery.Handler(service)
	a.handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" && r.Method != "HEAD" {
			w.WriteHeader(http.StatusMethodNotAllowed)
			return
		}
		// Never route arbitrary discovery/private/provider paths through this
		// public boundary. Existing handler owns exact query/language validation.
		p := r.URL.Path
		// This backend holds no type-ahead index, and says so rather than "not found".
		if r.URL.RawPath == "" && p == "/suggest" {
			unavailable(w, "SUGGEST_UNAVAILABLE")
			return
		}
		if r.URL.RawPath != "" || !(p == "/search" || p == "/reverse" || p == "/pois" || (strings.HasPrefix(p, "/features/") && !strings.Contains(p[len("/features/"):], "/"))) {
			http.NotFound(w, r)
			return
		}
		if err := a.model(r.Context()); err != nil {
			unavailable(w, "SEARCH_UNAVAILABLE")
			return
		}
		req := r.Clone(r.Context())
		u := *r.URL
		u.Path = "/api/v1" + p
		req.URL = &u
		req.Method = "GET"
		// The owning handler caps output, but this buffer independently refuses
		// over-budget writes and retains bytes until current binding is checked.
		out := &buffer{header: make(http.Header)}
		public.ServeHTTP(out, req)
		// A complete native probe gates every successful result. Invalid
		// grammar and other unsuccessful public responses carry no data, so
		// preserve the owning handler's status without probing Nominatim again.
		check := a.model
		if out.status == 0 || out.status == http.StatusOK {
			check = a.probe
		}
		if out.overflow || check(r.Context()) != nil {
			unavailable(w, "SEARCH_UNAVAILABLE")
			return
		}
		w.Header().Set("Content-Type", out.header.Get("Content-Type"))
		status := out.status
		if status == 0 {
			status = http.StatusOK
		}
		w.WriteHeader(status)
		if r.Method != "HEAD" {
			_, _ = w.Write(out.body.Bytes())
		}
	})
	return a, nil
}

func unavailable(w http.ResponseWriter, code string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(http.StatusServiceUnavailable)
	_, _ = w.Write([]byte(`{"error":{"code":"` + code + `"}}`))
}

func (a *Adapter) probe(ctx context.Context) error {
	if a.closed.Load() || ctx.Err() != nil {
		return releasepool.ErrUnavailable
	}
	proof, err := searchindex.Probe(ctx, a.native.Root, a.native.Expected)
	if err != nil || proof.Release != a.index.Release || proof.Source != a.index.Files["source.osm"] || proof.Snapshot != a.index.SnapshotSHA {
		return releasepool.ErrUnavailable
	}
	return a.model(ctx)
}

func (a *Adapter) model(ctx context.Context) error {
	if a.closed.Load() || ctx.Err() != nil {
		return releasepool.ErrUnavailable
	}
	binding, err := a.store.Binding(ctx)
	raw, _ := json.Marshal(binding)
	if err != nil || !bytes.Equal(raw, a.binding) || a.closed.Load() || ctx.Err() != nil {
		return releasepool.ErrUnavailable
	}
	if a.postal != nil {
		return a.postal.Backend().Probe(ctx)
	}
	return nil
}

// Backend owns no native process or shared root/pool. Close permanently fences
// this instance; the host releases resources only after pool draining completes.
func (a *Adapter) Backend() releasepool.Backend {
	refs := make(map[string]releases.Ref, len(a.refs))
	for k, v := range a.refs {
		refs[k] = v
	}
	return releasepool.Backend{Components: refs, Handler: a.handler, Probe: a.probe, Close: func() { a.closed.Store(true) }}
}

func (a *Adapter) Release() string { return a.hash }

type buffer struct {
	header   http.Header
	body     bytes.Buffer
	status   int
	overflow bool
}

func (b *buffer) Header() http.Header { return b.header }
func (b *buffer) WriteHeader(status int) {
	if b.status == 0 && status >= 200 {
		b.status = status
	}
}
func (b *buffer) Write(raw []byte) (int, error) {
	if b.body.Len()+len(raw) > discovery.ResponseBytes {
		b.overflow = true
		return 0, releasepool.ErrUnavailable
	}
	if b.status == 0 {
		b.status = http.StatusOK
	}
	return b.body.Write(raw)
}
