// Package routinggraph owns bounded, inactive Valhalla graph candidates.
package routinggraph

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"io/fs"
	"math"
	"os"
	"path"
	"regexp"
	"strings"

	"mapsservice.local/maps/internal/ingestion"
)

const Version = "routing-graph-v1"
const EngineImage = "ghcr.io/valhalla/valhalla:3.9.1@sha256:abd5743085e7ba902cbce443e788ac76830252ae63f8cff2f6f7c63c31b912e4"
const AMD64EngineImage = "ghcr.io/valhalla/valhalla:3.9.1@sha256:18cb42988e03c70dc4bc4ca095a259ec4db5e5df928be65956fc1c64c280b47a"
const ByteLimit int64 = 32 << 20
const FileLimit = 64
const MetadataLimit = 64 << 10

var ErrInvalid = errors.New("INVALID_GRAPH_CANDIDATE")
var ErrUnavailable = errors.New("GRAPH_UNAVAILABLE")
var ErrStale = errors.New("STALE_GRAPH_CONTEXT")
var digestPattern = regexp.MustCompile(`^[a-f0-9]{64}$`)
var tilePattern = regexp.MustCompile(`^tiles/[0-2](?:/[0-9]{3}){2,3}\.gph$`)

type Point struct {
	Lon float64 `json:"lon"`
	Lat float64 `json:"lat"`
}

// Profile describes only the internal auto smoke probe, not product legality or
// supported capabilities. Bounds must come from an independently authored oracle.
type Profile struct {
	Version     string   `json:"version"`
	Locations   [2]Point `json:"locations"`
	UseHighways float64  `json:"use_highways"`
	MinMetres   float64  `json:"min_metres"`
	MaxMetres   float64  `json:"max_metres"`
}

type Manifest struct {
	Version            string            `json:"version"`
	Release            string            `json:"graph_release"`
	Engine             string            `json:"engine_image"`
	GraphFormat        string            `json:"graph_format"`
	SourceSHA          string            `json:"source_sha256"`
	ConfigSHA          string            `json:"config_sha256"`
	ProfileSHA         string            `json:"profile_sha256"`
	Files              map[string]string `json:"files_sha256"`
	Bytes              int64             `json:"bytes"`
	ProductionAdmitted bool              `json:"production_admitted"`
}

func decode(raw []byte, value any) error {
	return decodeLimit(raw, value, MetadataLimit)
}

func decodeLimit(raw []byte, value any, limit int) error {
	if len(raw) > limit {
		return ErrInvalid
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(value) != nil || d.Decode(new(any)) != io.EOF {
		return ErrInvalid
	}
	// Reject duplicate keys too; ordinary encoding/json otherwise keeps the last.
	d = json.NewDecoder(bytes.NewReader(raw))
	var scan func(int) error
	scan = func(depth int) error {
		if depth > 32 {
			return ErrInvalid
		}
		t, e := d.Token()
		if e != nil {
			return e
		}
		if t == json.Delim('{') {
			keys := map[string]bool{}
			for d.More() {
				k, e := d.Token()
				if e != nil {
					return e
				}
				s, ok := k.(string)
				if !ok || keys[s] {
					return ErrInvalid
				}
				keys[s] = true
				if e = scan(depth + 1); e != nil {
					return e
				}
			}
			_, e = d.Token()
			return e
		}
		if t == json.Delim('[') {
			for d.More() {
				if e = scan(depth + 1); e != nil {
					return e
				}
			}
			_, e = d.Token()
			return e
		}
		return nil
	}
	return scan(0)
}

func profile(raw []byte) (Profile, error) {
	var p Profile
	if decode(raw, &p) != nil || p.Version != "auto-smoke-v1" || !finite(p.UseHighways) || p.UseHighways < 0 || p.UseHighways > 1 || !finite(p.MinMetres) || !finite(p.MaxMetres) || p.MinMetres <= 0 || p.MaxMetres < p.MinMetres || p.MaxMetres > 10000 {
		return p, ErrInvalid
	}
	for _, v := range p.Locations {
		if !finite(v.Lat) || !finite(v.Lon) || math.Abs(v.Lat) > 90 || math.Abs(v.Lon) > 180 {
			return p, ErrInvalid
		}
	}
	if p.Locations[0] == p.Locations[1] {
		return p, ErrInvalid
	}
	return p, nil
}
func finite(v float64) bool { return !math.IsNaN(v) && !math.IsInf(v, 0) }

// Read refuses symlinks even within the confined root. Candidates must be
// immutable read-only mounts when served; no writer is trusted concurrently.
func Read(root *os.Root, name string, limit int64) ([]byte, error) {
	if !fs.ValidPath(name) {
		return nil, ErrInvalid
	}
	parts := strings.Split(name, "/")
	for i := range parts {
		info, err := root.Lstat(strings.Join(parts[:i+1], "/"))
		if err != nil || info.Mode()&os.ModeSymlink != 0 {
			return nil, ErrInvalid
		}
	}
	f, err := root.Open(name)
	if err != nil {
		return nil, ErrInvalid
	}
	defer f.Close()
	i, err := f.Stat()
	if err != nil || !i.Mode().IsRegular() || i.Size() > limit {
		return nil, ErrInvalid
	}
	raw, err := io.ReadAll(io.LimitReader(f, limit+1))
	if err != nil || int64(len(raw)) > limit {
		return nil, ErrInvalid
	}
	return raw, nil
}

func write(root *os.Root, name string, raw []byte) error {
	f, err := root.OpenFile(name, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o400)
	if err != nil {
		return err
	}
	_, err = f.Write(raw)
	if err == nil {
		err = f.Sync()
	}
	closeErr := f.Close()
	if err != nil {
		return err
	}
	return closeErr
}

// Prepare uses the exact P04 acquired-object/reference-completeness validator.
// A partial failed output remains an inactive diagnostic, never a sealed graph.
func Prepare(ctx context.Context, acquired *os.Root, manifest, osmConfig, smoke []byte, output *os.Root) error {
	if _, err := profile(smoke); err != nil {
		return err
	}
	input, err := ingestion.ValidateOSM(ctx, acquired, manifest, osmConfig)
	if err != nil {
		return err
	}
	for _, name := range []string{"source.osm", "source-manifest.json", "osm-config.json", "profile.json", "manifest.json"} {
		if _, e := output.Lstat(name); !errors.Is(e, os.ErrNotExist) {
			return ErrInvalid
		}
	}
	for _, item := range []struct {
		name string
		raw  []byte
	}{{"source.osm", input.XML}, {"source-manifest.json", input.Manifest}, {"osm-config.json", input.Config}, {"profile.json", smoke}} {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if err = write(output, item.name, item.raw); err != nil {
			return err
		}
	}
	return nil
}

func nativeConfig(raw []byte) error {
	var c struct {
		Limits struct {
			Status struct {
				Allow bool `json:"allow_verbose"`
			} `json:"status"`
		} `json:"service_limits"`
		Mjolnir struct {
			TileDir     string `json:"tile_dir"`
			Extract     string `json:"tile_extract"`
			Traffic     string `json:"traffic_extract"`
			Concurrency int    `json:"concurrency"`
			IDs         int    `json:"id_table_size"`
		} `json:"mjolnir"`
	}
	var document map[string]any
	if decode(raw, &document) != nil || json.Unmarshal(raw, &c) != nil || c.Mjolnir.TileDir != "/data/tiles" || c.Mjolnir.Extract != "" || c.Mjolnir.Traffic != "" || c.Mjolnir.Concurrency != 1 || c.Mjolnir.IDs != 1000 || !c.Limits.Status.Allow {
		return ErrInvalid
	}
	return nil
}

func inventory(ctx context.Context, root *os.Root) (map[string]string, int64, error) {
	files := map[string]string{}
	var total int64
	tiles := 0
	allowed := map[string]bool{"source.osm": true, "source-manifest.json": true, "osm-config.json": true, "profile.json": true, "valhalla.json": true, "network.osm.pbf": true}
	err := fs.WalkDir(root.FS(), ".", func(name string, entry fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if entry.Type()&os.ModeSymlink != 0 {
			return ErrInvalid
		}
		if entry.IsDir() {
			if name != "." && name != "tiles" && !strings.HasPrefix(name, "tiles/") {
				return ErrInvalid
			}
			return nil
		}
		if name == "manifest.json" {
			return nil
		}
		if !allowed[name] && !tilePattern.MatchString(name) {
			return ErrInvalid
		}
		if len(files) >= FileLimit {
			return ErrInvalid
		}
		limit := ByteLimit - total
		if allowed[name] && name != "network.osm.pbf" && name != "source.osm" && limit > MetadataLimit {
			limit = MetadataLimit
		}
		raw, e := Read(root, name, limit)
		if e != nil {
			return e
		}
		total += int64(len(raw))
		files[name] = ingestion.Digest(raw)
		if tilePattern.MatchString(name) {
			if len(raw) == 0 {
				return ErrInvalid
			}
			tiles++
		}
		return nil
	})
	if err != nil || tiles == 0 {
		return nil, 0, ErrInvalid
	}
	for name := range allowed {
		if _, ok := files[name]; !ok {
			return nil, 0, ErrInvalid
		}
	}
	return files, total, nil
}

func identity(m Manifest) string {
	m.Release = ""
	raw, _ := json.Marshal(m)
	return "sha256:" + ingestion.Digest(raw)
}

func inspect(ctx context.Context, root *os.Root, engine string) (Manifest, error) {
m := Manifest{Version: Version, Engine: engine, GraphFormat: "valhalla-3.9.1", ProductionAdmitted: false}
	files, total, err := inventory(ctx, root)
	if err != nil {
		return m, err
	}
	m.Files = files
	m.Bytes = total
	raw, err := Read(root, "source-manifest.json", MetadataLimit)
	if err != nil {
		return m, err
	}
	var source ingestion.Manifest
	if decode(raw, &source) != nil || source.SHA256 != files["source.osm"] {
		return m, ErrInvalid
	}
	// Validate the retained input again, using a confined reconstructed acquired
	// namespace would require a duplicate source. Prepare owns that validation;
	// Seal verifies the exact snapshot and records the original manifest hash.
	if !digestPattern.MatchString(source.SHA256) || source.Bytes <= 0 {
		return m, ErrInvalid
	}
	raw, err = Read(root, "profile.json", MetadataLimit)
	if err != nil {
		return m, err
	}
	if _, err = profile(raw); err != nil {
		return m, err
	}
	raw, err = Read(root, "valhalla.json", MetadataLimit)
	if err != nil || nativeConfig(raw) != nil {
		return m, ErrInvalid
	}
	m.SourceSHA = source.SHA256
	m.ConfigSHA = files["valhalla.json"]
	m.ProfileSHA = files["profile.json"]
	m.Release = identity(m)
	return m, nil
}

// Seal never overwrites an existing manifest, successful candidate or failure.
func Seal(ctx context.Context, root *os.Root) (Manifest, error) {
return SealForEngine(ctx, root, EngineImage)
}

// SealForEngine binds the candidate identity to an explicitly selected immutable
// engine variant. Only the two existing platform pins are supported; this is
// not an arbitrary-image or mutable-tag admission mechanism.
func SealForEngine(ctx context.Context, root *os.Root, engine string) (Manifest, error) {
if !approvedEngine(engine) {
return Manifest{}, ErrInvalid
}
m, err := inspect(ctx, root, engine)
	if err != nil {
		return m, err
	}
	raw, _ := json.MarshalIndent(m, "", "  ")
	err = write(root, "manifest.json", append(raw, '\n'))
	return m, err
}

func approvedEngine(engine string) bool {
return engine == EngineImage || engine == AMD64EngineImage
}

func Verify(ctx context.Context, root *os.Root) (Manifest, error) {
	var m Manifest
	raw, err := Read(root, "manifest.json", MetadataLimit)
	if err != nil || decode(raw, &m) != nil {
		return m, ErrInvalid
	}
if m.Version != Version || !approvedEngine(m.Engine) || m.GraphFormat != "valhalla-3.9.1" || m.ProductionAdmitted || m.Release != identity(m) {
		return m, ErrInvalid
	}
actual, err := inspect(ctx, root, m.Engine)
	if err != nil {
		return m, err
	}
	if actual.Release != m.Release {
		return m, ErrInvalid
	}
	return m, nil
}

// TileName is used by bounded tooling and does not accept arbitrary paths.
func TileName(name string) bool { return path.Clean(name) == name && tilePattern.MatchString(name) }
