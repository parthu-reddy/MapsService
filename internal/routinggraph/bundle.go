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
	"mapsservice.local/maps/internal/platform/digest"
)

const Version = "routing-graph-v1"

// EngineImage names the Valhalla engine build a graph is for: upstream 3.9.3 (linux/arm64). It is an identity, never
// an image to run: graph releases, saved routes, profile candidates and road-inventory seals record it. Everything that
// runs Valhalla runs the published, scanned pin (deploy/pins/valhalla.env), which is this build with Ubuntu's security
// updates and the same Valhalla binaries, so the pin can move with every publish without invalidating any graph.
// config/toolchain/native-road-sdk.json engine_identity repeats it (tests/deploy/test_registry.py ties the two).
const EngineImage = "ghcr.io/valhalla/valhalla:3.9.3@sha256:d9b50084063960a51beafccaf1261842404547013e2307f13aa3ad8984dba2bf"

// EngineVersion is what EngineImage reports as /status "version". The readiness check compares against it, so a pin
// change moves both together (5 Dec 2026: the image moved to 3.9.3 while the check still required 3.9.1, and the
// national release service refused to start on staging).
const EngineVersion = "3.9.3"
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
		files[name] = digest.Hex(raw)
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
	return "sha256:" + digest.Hex(raw)
}

func inspect(ctx context.Context, root *os.Root) (Manifest, error) {
	m := Manifest{Version: Version, Engine: EngineImage, GraphFormat: "valhalla-3.9.3", ProductionAdmitted: false}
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
	m, err := inspect(ctx, root)
	if err != nil {
		return m, err
	}
	raw, _ := json.MarshalIndent(m, "", "  ")
	err = write(root, "manifest.json", append(raw, '\n'))
	return m, err
}

func Verify(ctx context.Context, root *os.Root) (Manifest, error) {
	var m Manifest
	raw, err := Read(root, "manifest.json", MetadataLimit)
	if err != nil || decode(raw, &m) != nil {
		return m, ErrInvalid
	}
	if m.Version != Version || m.Engine != EngineImage || m.GraphFormat != "valhalla-3.9.3" || m.ProductionAdmitted || m.Release != identity(m) {
		return m, ErrInvalid
	}
	actual, err := inspect(ctx, root)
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
