// Package releasetiles binds the existing bounded synthetic public map and
// asset decoders to a releasepool backend. Admission remains with the registry;
// construction is not publication, source admission or production readiness.
package releasetiles

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"time"

	"mapsservice.local/maps/internal/mapassets"
	"mapsservice.local/maps/internal/publicmaps"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
)

var kinds = []string{"tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"}

// Config uses the existing bounded synthetic snapshot formats. The tiles
// descriptor pins the public map manifest; tile_schema pins schema.json. Each
// asset descriptor pins the complete asset manifest, whose exact file hashes
// are checked by mapassets. Grouped glyph/style/sprite revisions cannot diverge.
// Descriptors are canonical releases.Artifact JSON from the trusted host.
// PublicURL is a trusted origin/base, never derived from a request Host header.
type Config struct {
	Manifest        releases.Manifest
	Descriptors     map[string][]byte
	MapDirectory    string
	AssetsDirectory string
	MartinURL       string
	PublicURL       string
}

type Adapter struct {
	refs                         map[string]releases.Ref
	handler                      http.Handler
	base, tileJSON, assets, hash string
	closed                       atomic.Bool
}

func digest(raw []byte) string {
	h := sha256.Sum256(raw)
	return hex.EncodeToString(h[:])
}

// read follows the same no-symlink/regular-file discipline as the owning asset
// loader. Content is bounded before allocation; decoded servers retain copies.
func read(dir, name string, limit int64) ([]byte, error) {
	p := filepath.Join(dir, name)
	resolved, err := filepath.EvalSymlinks(p)
	if err != nil || !filepath.IsAbs(p) || resolved != p {
		return nil, releasepool.ErrContext
	}
	f, err := os.Open(p)
	if err != nil {
		return nil, releasepool.ErrUnavailable
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Size() > limit {
		return nil, releasepool.ErrContext
	}
	b, err := io.ReadAll(io.LimitReader(f, limit+1))
	if err != nil || int64(len(b)) > limit {
		return nil, releasepool.ErrContext
	}
	return b, nil
}

// New verifies exact descriptors, transitive file hashes and real Martin tile
// responses before returning an immutable backend. Failed construction does not
// touch a manager or registry. The constructor has a 30-second upper deadline.
func New(parent context.Context, c Config) (*Adapter, error) {
	ctx, cancel := context.WithTimeout(parent, 30*time.Second)
	defer cancel()
	if ctx.Err() != nil || c.Manifest.Validate() != nil || len(c.Descriptors) != len(kinds) {
		return nil, releasepool.ErrContext
	}
	// Freeze caller-owned maps before retaining any release identity.
	raw, err := json.Marshal(c.Manifest)
	if err != nil {
		return nil, releasepool.ErrContext
	}
	m, err := releases.Decode(raw)
	if err != nil {
		return nil, releasepool.ErrContext
	}
	hash := digest(raw)
	u, err := url.Parse(c.PublicURL)
	if err != nil || u.Host == "" || (u.Scheme != "https" && u.Scheme != "http") || u.User != nil || u.RawQuery != "" || u.Fragment != "" || u.RawPath != "" || !strings.HasSuffix(u.Path, "/") {
		return nil, releasepool.ErrContext
	}
	// Reuse the pool's base validator; this also rejects encoded/dot paths.
	if _, err = (&releasepool.Manager{}).Handler(u.Path); err != nil {
		return nil, releasepool.ErrContext
	}
	base := strings.TrimSuffix(c.PublicURL, "/") + "/v1/sets/" + hash + "/tiles/"
	parsed, _ := url.Parse(base)
	mapRaw, err := read(c.MapDirectory, "manifest.json", 256<<10)
	if err != nil {
		return nil, err
	}
	schema, err := read(c.MapDirectory, "schema.json", 64<<10)
	if err != nil {
		return nil, err
	}
	assetRaw, err := read(c.AssetsDirectory, "manifest.json", 64<<10)
	if err != nil {
		return nil, err
	}
	assetSchema, err := read(c.AssetsDirectory, "schema.json", 64<<10)
	if err != nil || digest(assetSchema) != digest(schema) {
		return nil, releasepool.ErrContext
	}
	// The pool buffers at most 2 MiB. Reject an archive it cannot project even
	// when the underlying publicmaps decoder supports a larger direct archive.
	if _, err = read(c.MapDirectory, "basemap.pmtiles", releasepool.MaxResponseBytes); err != nil {
		return nil, err
	}
	payloads := map[string][]byte{"tiles": mapRaw, "tile_schema": schema, "style": assetRaw, "glyphs": assetRaw, "sprite_json": assetRaw, "sprite_png": assetRaw}
	refs := make(map[string]releases.Ref, len(kinds))
	for _, kind := range kinds {
		descriptor := c.Descriptors[kind]
		a, err := releases.DecodeArtifact(descriptor)
		canonical, _ := json.Marshal(a)
		ref := m.Components[kind]
		if err != nil || a.Kind != kind || a.Release != ref.Release || digest(descriptor) != ref.SHA256 || digest(canonical) != ref.SHA256 || a.PayloadSHA256 != digest(payloads[kind]) {
			return nil, fmt.Errorf("%w: %s descriptor binding", releasepool.ErrContext, kind)
		}
		for dependency, want := range a.Requires {
			if m.Components[dependency] != want {
				return nil, fmt.Errorf("%w: %s dependency", releasepool.ErrContext, kind)
			}
		}
		refs[kind] = ref
	}
	public, err := publicmaps.New(ctx, publicmaps.Config{Directory: c.MapDirectory, PublicURL: base, MartinURL: c.MartinURL})
	if err != nil {
		return nil, fmt.Errorf("%w: public map snapshot", releasepool.ErrUnavailable)
	}
	tileJSON := base + "public/" + public.Revision() + "/basemap.json"
	assets, err := mapassets.New(mapassets.Config{Directory: c.AssetsDirectory, PublicURL: base, TileJSON: tileJSON})
	if err != nil {
		return nil, fmt.Errorf("%w: public asset snapshot", releasepool.ErrUnavailable)
	}
	// The loaders have copied verified leaf bytes. Recheck binding roots after
	// both loads so a source rewrite cannot silently replace a descriptor root.
	for _, item := range []struct {
		dir, name string
		want      []byte
	}{{c.MapDirectory, "manifest.json", mapRaw}, {c.MapDirectory, "schema.json", schema}, {c.AssetsDirectory, "manifest.json", assetRaw}, {c.AssetsDirectory, "schema.json", assetSchema}} {
		check, err := read(item.dir, item.name, 256<<10)
		if err != nil || digest(check) != digest(item.want) || ctx.Err() != nil {
			return nil, releasepool.ErrContext
		}
	}
	a := &Adapter{refs: refs, base: base, tileJSON: tileJSON, assets: base + "assets/" + assets.Revision() + "/", hash: hash}
	a.handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if a.closed.Load() || r.Context().Err() != nil {
			w.Header().Set("Cache-Control", "no-store")
			http.Error(w, "release tile backend unavailable", http.StatusServiceUnavailable)
			return
		}
		req := r.Clone(r.Context())
		path := *r.URL
		path.Path = strings.TrimSuffix(parsed.Path, "/") + r.URL.Path
		if r.URL.RawPath != "" {
			path.RawPath = strings.TrimSuffix(parsed.Path, "/") + r.URL.RawPath
		}
		req.URL = &path
		switch {
		case r.URL.Path == "/map.json" && r.URL.RawPath == "" && r.URL.RawQuery == "":
			if r.Method != http.MethodGet && r.Method != http.MethodHead {
				w.WriteHeader(http.StatusMethodNotAllowed)
				return
			}
			w.Header().Set("Content-Type", "application/json")
			if r.Method == http.MethodGet {
				_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "assets": a.assets + "release.json", "tilejson": a.tileJSON})
			}
		case strings.HasPrefix(r.URL.Path, "/public/"+public.Revision()+"/"):
			public.ServeHTTP(w, req)
		case strings.HasPrefix(r.URL.Path, "/filtered/"+public.Revision()+"/"):
			public.ServeHTTP(w, req)
		case strings.HasPrefix(r.URL.Path, "/assets/"+assets.Revision()+"/"):
			assets.ServeHTTP(w, req)
		default:
			w.Header().Set("Cache-Control", "no-store")
			http.NotFound(w, r)
		}
	})
	return a, nil
}

// Backend returns fresh component maps. Probe checks this already decoded,
// memory-owned snapshot; request serving never consults mutable source files.
// Close is idempotent, permanently fences this instance, and deletes no files.
func (a *Adapter) Backend() releasepool.Backend {
	refs := make(map[string]releases.Ref, len(a.refs))
	for k, v := range a.refs {
		refs[k] = v
	}
	return releasepool.Backend{Components: refs, Handler: a.handler, Probe: func(ctx context.Context) error {
		if a.closed.Load() {
			return releasepool.ErrUnavailable
		}
		return ctx.Err()
	}, Close: func() { a.closed.Store(true) }}
}

func (a *Adapter) Release() string     { return a.hash }
func (a *Adapter) TileJSONURL() string { return a.tileJSON }
func (a *Adapter) AssetsURL() string   { return a.assets }
