package enginejobs

import (
	"context"
	"encoding/json"
	"io"
	"math"
	"os"
	"path/filepath"
	"strings"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/searchindex"
)

// Search keeps its PostgreSQL lifecycle and scratch separate from job seals.
// The immutable native dump is the output; a partial database is rebuilt in a
// new attempt, never promoted or described as a resumed native import stage.
type SearchPolicy struct {
	Resources    map[string]string    `json:"resources_sha256"`
	Canaries     []searchindex.Canary `json:"canaries"`
	RuntimeFiles int                  `json:"runtime_files"`
}

func validSearchPolicy(p Policy) bool {
	if p.Tile != nil || p.IDTableSize != 0 || p.Search == nil || p.Search.RuntimeFiles < 1 || p.Search.RuntimeFiles > 32768 || p.Image != searchindex.EngineImage || len(p.Search.Resources) != 2 || len(p.Search.Canaries) < 1 || len(p.Search.Canaries) > 4 {
		return false
	}
	for _, n := range []string{"job-native.sh", "job-check.py"} {
		if !digestPattern.MatchString(p.Search.Resources[n]) {
			return false
		}
	}
	seen := map[int64]bool{}
	for _, c := range p.Search.Canaries {
		if c.Type != "node" || c.ID <= 0 || seen[c.ID] || len(c.Query) < 1 || len(c.Query) > 128 || strings.ContainsAny(c.Query, "\x00\r\n") || math.IsNaN(c.Lon) || math.IsNaN(c.Lat) || math.IsInf(c.Lon, 0) || math.IsInf(c.Lat, 0) || c.Lon < -180 || c.Lon > 180 || c.Lat < -85 || c.Lat > 85 {
			return false
		}
		seen[c.ID] = true
	}
	return true
}

func searchResources(ctx context.Context, path string, p Policy) error {
	r, e := os.OpenRoot(path)
	if e != nil {
		return fault("ENGINE_IDENTITY_MISMATCH")
	}
	defer r.Close()
	for _, n := range []string{"job-native.sh", "job-check.py"} {
		if e := ctx.Err(); e != nil {
			return e
		}
		raw, e := readRegular(r, n, ingestion.ManifestLimit)
		if e != nil || digest.Hex(raw) != p.Search.Resources[n] {
			return fault("ENGINE_IDENTITY_MISMATCH")
		}
	}
	return nil
}

// Account all retained DB attempts together with the job tree. This is a
// measured polling guard, not a filesystem reservation or physical ENOSPC.
func withinBudget(ctx context.Context, root *os.Root, p Policy) error {
	files, e := inventory(ctx, root, p, false)
	if e != nil {
		return e
	}
	if p.runtime == nil {
		return nil
	}
	runtimePolicy := p
	runtimePolicy.MaxFiles = p.Search.RuntimeFiles
	runtime, e := inventory(ctx, p.runtime, runtimePolicy, false)
	if e != nil {
		return e
	}
	used := int64(0)
	for _, set := range []map[string]File{files, runtime} {
		for _, f := range set {
			used += f.Bytes
		}
	}
	if used > p.DiskBytes-controlReserve {
		return fault("JOB_DISK_QUOTA")
	}
	if len(files)+len(runtime) > p.MaxFiles+p.Search.RuntimeFiles {
		return fault("JOB_FILE_QUOTA")
	}
	return nil
}

func buildSearch(ctx context.Context, root *os.Root, p Policy, dir, input, resources, bash string, guard *os.File, started func(), notify func(string), key, source string) error {
	name := filepath.Base(dir)
	if e := p.runtime.Mkdir(name, 0755); e != nil {
		return fault("JOB_OUTPUT_CONFLICT")
	}
	if e := syncDir(p.runtime); e != nil {
		return e
	}
	a, e := root.OpenRoot(name)
	if e != nil {
		return e
	}
	defer a.Close()
	raw, _ := json.Marshal(p.Search.Canaries)
	if e = writeNew(a, "canaries.json", raw); e != nil {
		return e
	}
	args := []string{filepath.Join(resources, "job-native.sh"), "import", dir, filepath.Join(p.runtime.Name(), name), input, resources, key, source}
	e = native(ctx, root, p, dir, bash, args, io.Discard, guard, started)
	stage, _ := readRegular(a, "native-stage", 64)
	switch string(stage) {
	case "postgres", "import", "index", "qa", "snapshot", "shutdown":
		notify("search_" + string(stage))
	}
	if e != nil {
		return e
	}
	f, e := a.Open("index.dump")
	if e != nil {
		return fault("ENGINE_OUTPUT_EMPTY")
	}
	defer f.Close()
	var header [5]byte
	if _, e = io.ReadFull(f, header[:]); e != nil || string(header[:]) != "PGDMP" {
		return fault("ENGINE_OUTPUT_CORRUPT")
	}
	return nil
}
