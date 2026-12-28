// Package searchindex manages bounded, inactive local Nominatim candidates.
// It has no product publication operation and no public geocoder fallback.
package searchindex

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"io/fs"
	"math"
	"os"
	"sort"
	"strings"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

const Version = "search-index-v1"
const EngineImage = "mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a"
const MetadataLimit = 64 << 10
const SnapshotLimit = 256 << 20

var ErrInvalid = errors.New("INVALID_SEARCH_CANDIDATE")
var ErrUnavailable = errors.New("SEARCH_UNAVAILABLE")
var ErrStale = errors.New("STALE_SEARCH_CONTEXT")

type Canary struct {
	Query string  `json:"query"`
	Type  string  `json:"osm_type"`
	ID    int64   `json:"osm_id"`
	Lon   float64 `json:"lon"`
	Lat   float64 `json:"lat"`
}
type Config struct {
	Version            string     `json:"version"`
	Engine             string     `json:"engine_image"`
	Platform           string     `json:"platform"`
	Style              string     `json:"import_style"`
	Tokenizer          string     `json:"tokenizer"`
	Replication        bool       `json:"replication"`
	AdvancedPrefix     bool       `json:"advanced_prefix"`
	ProductionAdmitted bool       `json:"production_admitted"`
	CoverageValidated  bool       `json:"coverage_validated"`
	Bounds             [4]float64 `json:"fixture_bounds"`
	Canaries           []Canary   `json:"canaries"`
}
type Plan struct {
	Version            string            `json:"version"`
	Release            string            `json:"index_release"`
	Engine             string            `json:"engine_image"`
	SourceID           string            `json:"source_id"`
	Files              map[string]string `json:"inputs_sha256"`
	ProductionAdmitted bool              `json:"production_admitted"`
	CoverageValidated  bool              `json:"coverage_validated"`
}
type Manifest struct {
	Plan
	SnapshotSHA   string `json:"snapshot_sha256"`
	SnapshotBytes int64  `json:"snapshot_bytes"`
	SystemID      string `json:"database_system_id"`
	EngineVersion string `json:"engine_version"`
}

func decode(raw []byte, dst any) error {
	if len(raw) > MetadataLimit {
		return ErrInvalid
	}
	// encoding/json otherwise silently accepts duplicate keys.
	scan := json.NewDecoder(bytes.NewReader(raw))
	var value func(int) error
	value = func(depth int) error {
		if depth > 16 {
			return ErrInvalid
		}
		t, e := scan.Token()
		if e != nil {
			return ErrInvalid
		}
		switch t {
		case json.Delim('{'):
			keys := map[string]bool{}
			for scan.More() {
				k, e := scan.Token()
				s, ok := k.(string)
				if e != nil || !ok || keys[s] {
					return ErrInvalid
				}
				keys[s] = true
				if e = value(depth + 1); e != nil {
					return e
				}
			}
			_, e = scan.Token()
		case json.Delim('['):
			for scan.More() {
				if e = value(depth + 1); e != nil {
					return e
				}
			}
			_, e = scan.Token()
		}
		return e
	}
	if value(0) != nil {
		return ErrInvalid
	}
	if _, e := scan.Token(); e != io.EOF {
		return ErrInvalid
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(dst) != nil || d.Decode(new(any)) != io.EOF {
		return ErrInvalid
	}
	return nil
}
func read(root *os.Root, name string, limit int64) ([]byte, error) {
	if !fs.ValidPath(name) {
		return nil, ErrInvalid
	}
	for i := range strings.Split(name, "/") {
		part := strings.Join(strings.Split(name, "/")[:i+1], "/")
		s, e := root.Lstat(part)
		if e != nil || s.Mode()&os.ModeSymlink != 0 {
			return nil, ErrInvalid
		}
	}
	f, e := root.Open(name)
	if e != nil {
		return nil, ErrInvalid
	}
	defer f.Close()
	s, e := f.Stat()
	if e != nil || !s.Mode().IsRegular() || s.Size() > limit {
		return nil, ErrInvalid
	}
	b, e := io.ReadAll(io.LimitReader(f, limit+1))
	if e != nil || int64(len(b)) > limit {
		return nil, ErrInvalid
	}
	return b, nil
}
func write(root *os.Root, name string, b []byte) error {
	f, e := root.OpenFile(name, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0444)
	if e != nil {
		return ErrInvalid
	}
	_, e = f.Write(b)
	if e == nil {
		e = f.Sync()
	}
	ce := f.Close()
	if e != nil {
		return e
	}
	return ce
}
func config(raw []byte) (Config, error) {
	var c Config
	if decode(raw, &c) != nil || c.Version != Version || c.Engine != EngineImage || c.Platform != "linux/arm64" || c.Style != "full" || c.Tokenizer != "icu" || c.Replication || c.AdvancedPrefix || c.ProductionAdmitted || c.CoverageValidated || len(c.Canaries) < 1 || len(c.Canaries) > 4 {
		return c, ErrInvalid
	}
	for _, v := range c.Bounds {
		if math.IsNaN(v) || math.IsInf(v, 0) {
			return c, ErrInvalid
		}
	}
	if c.Bounds[0] < -180 || c.Bounds[2] > 180 || c.Bounds[1] < -90 || c.Bounds[3] > 90 || c.Bounds[0] >= c.Bounds[2] || c.Bounds[1] >= c.Bounds[3] || c.Bounds[2]-c.Bounds[0] > .1 || c.Bounds[3]-c.Bounds[1] > .1 {
		return c, ErrInvalid
	}
	seen := map[int64]bool{}
	for _, p := range c.Canaries {
		if p.ID < 1 || seen[p.ID] || p.Type != "node" || len(p.Query) < 3 || len(p.Query) > 128 || strings.TrimSpace(p.Query) != p.Query || strings.ContainsAny(p.Query, "\x00\r\n") || math.IsNaN(p.Lon) || math.IsNaN(p.Lat) || p.Lon < c.Bounds[0] || p.Lon > c.Bounds[2] || p.Lat < c.Bounds[1] || p.Lat > c.Bounds[3] {
			return c, ErrInvalid
		}
		seen[p.ID] = true
	}
	return c, nil
}
func identity(p Plan) string {
	p.Release = ""
	raw, _ := json.Marshal(p)
	return "sha256:" + digest.Hex(raw)
}

// Prepare accepts the existing P04 acquired-object/reference-completeness
// contract. The current bounded adapter deliberately requires synthetic input.
func Prepare(ctx context.Context, acquired *os.Root, manifest, osmConfig, cfg []byte, output *os.Root) (Plan, error) {
	c, e := config(cfg)
	if e != nil {
		return Plan{}, e
	}
	input, e := ingestion.ValidateOSM(ctx, acquired, manifest, osmConfig)
	if e != nil {
		return Plan{}, e
	}
	if !input.Source.Synthetic {
		return Plan{}, ErrInvalid
	}
	for _, p := range c.Canaries {
		found := false
		for _, f := range input.Public {
			var g struct {
				Type        string    `json:"type"`
				Coordinates []float64 `json:"coordinates"`
			}
			if f.Type == p.Type && f.ID == "osm:node:"+jsonInt(p.ID) && f.Name != nil && *f.Name == p.Query && json.Unmarshal(f.Geometry, &g) == nil && g.Type == "Point" && len(g.Coordinates) == 2 && g.Coordinates[0] == p.Lon && g.Coordinates[1] == p.Lat {
				found = true
			}
		}
		if !found {
			return Plan{}, ErrInvalid
		}
	}
	files := map[string][]byte{"source.osm": input.XML, "source-manifest.json": input.Manifest, "osm-config.json": input.Config, "config.json": cfg}
	for _, n := range []string{"plan.json", "manifest.json", "index.dump", "source.osm", "source-manifest.json", "osm-config.json", "config.json"} {
		if _, e := output.Lstat(n); !errors.Is(e, os.ErrNotExist) {
			return Plan{}, ErrInvalid
		}
	}
	p := Plan{Version: Version, Engine: EngineImage, SourceID: input.Source.SourceID, Files: map[string]string{}}
	names := []string{}
	for n, b := range files {
		names = append(names, n)
		p.Files[n] = digest.Hex(b)
	}
	p.Release = identity(p)
	sort.Strings(names)
	for _, n := range names {
		if e = ctx.Err(); e != nil {
			return Plan{}, e
		}
		if e = write(output, n, files[n]); e != nil {
			return Plan{}, e
		}
	}
	raw, _ := json.MarshalIndent(p, "", "  ")
	if e = write(output, "plan.json", append(raw, '\n')); e != nil {
		return Plan{}, e
	}
	return p, nil
}
func jsonInt(n int64) string { raw, _ := json.Marshal(n); return string(raw) }

func ReadPlan(ctx context.Context, root *os.Root) (Plan, Config, error) {
	var p Plan
	raw, e := read(root, "plan.json", MetadataLimit)
	if e != nil || decode(raw, &p) != nil || p.Version != Version || p.Engine != EngineImage || p.ProductionAdmitted || p.CoverageValidated || len(p.Files) != 4 || p.Release != identity(p) {
		return p, Config{}, ErrInvalid
	}
	limits := map[string]int64{"source.osm": 1 << 20, "source-manifest.json": MetadataLimit, "osm-config.json": MetadataLimit, "config.json": MetadataLimit}
	for n, limit := range limits {
		if e = ctx.Err(); e != nil {
			return p, Config{}, e
		}
		b, e := read(root, n, limit)
		if e != nil || p.Files[n] != digest.Hex(b) {
			return p, Config{}, ErrInvalid
		}
	}
	raw, _ = read(root, "source-manifest.json", MetadataLimit)
	m, e := ingestion.LoadManifest(raw)
	if e != nil || !m.Synthetic || m.SourceID != p.SourceID || m.SHA256 != p.Files["source.osm"] {
		return p, Config{}, ErrInvalid
	}
	raw, _ = read(root, "config.json", MetadataLimit)
	c, e := config(raw)
	return p, c, e
}

func Verify(ctx context.Context, root *os.Root) (Manifest, error) {
	var m Manifest
	p, _, e := ReadPlan(ctx, root)
	if e != nil {
		return m, e
	}
	raw, e := read(root, "manifest.json", MetadataLimit)
	if e != nil || decode(raw, &m) != nil {
		return m, ErrInvalid
	}
	a, _ := json.Marshal(p)
	b, _ := json.Marshal(m.Plan)
	if !bytes.Equal(a, b) || m.SnapshotBytes <= 0 || m.SnapshotBytes > SnapshotLimit || m.SystemID == "" || m.EngineVersion != "5.3.2" {
		return m, ErrInvalid
	}
	raw, e = read(root, "index.dump", SnapshotLimit)
	if e != nil || int64(len(raw)) != m.SnapshotBytes || digest.Hex(raw) != m.SnapshotSHA {
		return m, ErrInvalid
	}
	return m, nil
}
