// Package countryrouting binds an existing country graph to a source-guarded
// Valhalla provider on loopback or a private container network. It performs no
// import or source admission.
package countryrouting

import (
	"bufio"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"io/fs"
	"net/url"
	"os"
	"path/filepath"
	"reflect"
	"regexp"
	"strconv"
	"strings"
	"sync"
	"time"

	"mapsservice.local/maps/internal/routinggraph"
)

var ErrInvalid = errors.New("COUNTRY_ROUTING_INVALID")
var digest = regexp.MustCompile(`^[a-f0-9]{64}$`)

type Config struct {
	ServingFile string `json:"serving_file"`
	ServingSHA  string `json:"serving_sha256"`
	Directory   string `json:"directory"`
	BuildSHA    string `json:"build_sha256"`
	AccessFile  string `json:"access_file"`
	AccessSHA   string `json:"access_sha256"`
	CorpusFile  string `json:"corpus_file"`
	CorpusSHA   string `json:"corpus_sha256"`
	QAFile      string `json:"qa_file"`
	QASHA       string `json:"qa_sha256"`
	EngineURL   string `json:"engine_url"`
}
type filePin struct {
	name string
	info os.FileInfo
}
type Graph struct {
	*routinggraph.RegionalDevelopment
	GraphSHA, SourceSHA, AccessSHA, ProfileSHA string
	access                                     *os.File
	pins                                       []filePin
	rows                                       int64
	// A passed file sweep is reused for at most stableReuse (stable).
	now      func() time.Time
	sweep    sync.Mutex
	passedAt time.Time
}

// stableReuse bounds how stale a passed sweep of the pinned files may be. The graph
// is a read-only mount replaced only by a deploy; a per-call sweep of every tile
// cost ~40 ms on each engine call (routing-speed Phase 2).
const stableReuse = time.Second

// engineHost accepts loopback or a single-label container service name (the
// engine runs beside the release service on a private compose network).
func engineHost(h string) bool {
	return h == "127.0.0.1" || hostLabel.MatchString(h)
}

var hostLabel = regexp.MustCompile(`^[a-z][a-z0-9-]{0,62}$`)

func Valid(c Config) bool {
	u, e := url.Parse(c.EngineURL)
	return digest.MatchString(c.ServingSHA) && filepath.IsAbs(c.ServingFile) && filepath.Clean(c.ServingFile) == c.ServingFile && e == nil && u.Scheme == "http" && engineHost(u.Hostname()) && u.Port() != "" && u.User == nil && u.Path == "" && u.RawQuery == "" && !u.ForceQuery && u.Fragment == "" && u.RawPath == "" && digest.MatchString(c.BuildSHA) && digest.MatchString(c.AccessSHA) && digest.MatchString(c.QASHA) && digest.MatchString(c.CorpusSHA) && filepath.IsAbs(c.CorpusFile) && filepath.Clean(c.CorpusFile) == c.CorpusFile && filepath.IsAbs(c.Directory) && filepath.Clean(c.Directory) == c.Directory && filepath.IsAbs(c.AccessFile) && filepath.Clean(c.AccessFile) == c.AccessFile && filepath.IsAbs(c.QAFile) && filepath.Clean(c.QAFile) == c.QAFile
}
func readPin(ctx context.Context, name, want string, limit int64) (*os.File, os.FileInfo, error) {
	resolved, e := filepath.EvalSymlinks(name)
	if e != nil || resolved != name {
		return nil, nil, ErrInvalid
	}
	before, e := os.Lstat(name)
	if e != nil || !before.Mode().IsRegular() || before.Size() <= 0 || before.Size() > limit {
		return nil, nil, ErrInvalid
	}
	f, e := os.Open(name)
	if e != nil {
		return nil, nil, ErrInvalid
	}
	h := sha256.New()
	b := make([]byte, 65536)
	for {
		if ctx.Err() != nil {
			f.Close()
			return nil, nil, ctx.Err()
		}
		n, err := f.Read(b)
		h.Write(b[:n])
		if err == io.EOF {
			break
		}
		if err != nil {
			f.Close()
			return nil, nil, ErrInvalid
		}
	}
	after, e := f.Stat()
	if e != nil || !os.SameFile(before, after) || before.Size() != after.Size() || !before.ModTime().Equal(after.ModTime()) || hex.EncodeToString(h.Sum(nil)) != want {
		f.Close()
		return nil, nil, ErrInvalid
	}
	_, e = f.Seek(0, 0)
	if e != nil {
		f.Close()
		return nil, nil, e
	}
	return f, after, nil
}

// pinned reports whether the QA proof names an input file of this base name with
// exactly this hash. The proof records where the file was when it was checked;
// the file's identity is its hash, wherever it is served from.
func pinned(inputs map[string]string, base, sha string) bool {
	for name, value := range inputs {
		if filepath.Base(name) == base && value == sha {
			return true
		}
	}
	return false
}

// ServingCacheBytes is the tile cache of each Valhalla graph reader. The pinned build
// recipe keeps its 64 MiB build-time cap; on the Oracle VM a 1.7 km route took ~100 ms
// with that cache and ~23 ms with 1 GiB (routing-speed Phase 1), so serving overrides it.
// The cache is never synchronized across threads: with global_synchronized_cache on,
// valhalla_service 3.9.3 aborted with "double free or corruption" 40 times under
// concurrent routes on Oracle (P13-T011 run 20261213T061511Z). Every worker thread holds
// two readers, one in its loki stage and one in its thor stage (ReadersPerEngineThread),
// so two threads hold four caches: 4 x 256 MiB = 1 GiB inside the engine's 2 GiB limit.
// At 512 MiB each, two long national routes took the engine to a 1.91 GiB peak.
const ServingCacheBytes = 1 << 28

// ReadersPerEngineThread is the graph readers (each with its own cache) one
// valhalla_service worker thread holds: loki and thor.
const ReadersPerEngineThread = 2

// ServingTimeoutSeconds bounds the engine's own record of requests. With the build recipe's -1 (no timeout) Valhalla
// 3.9.3 and every later release so far keep 48 bytes for each request ever answered and never free them
// (execution/maps-priority/p14-t007-oracle/VALHALLA-MEMORY.md). It is far above routinggraph.CountryBudget, after which
// the caller has already gone, so it never cuts off an answer someone is waiting for; if it fires the engine answers 504.
const ServingTimeoutSeconds = 60

// DeriveServing is the only accepted serving document: the pinned build recipe with
// exactly these overrides. scripts/national/valhalla_serving.py derives the same
// document; testdata/valhalla-{native,serving}.json pins both implementations.
func DeriveServing(nativeRaw []byte) (map[string]any, error) {
	var original map[string]any
	if json.Unmarshal(nativeRaw, &original) != nil {
		return nil, ErrInvalid
	}
	limits, ok := original["service_limits"].(map[string]any)
	if !ok {
		return nil, ErrInvalid
	}
	status, ok := limits["status"].(map[string]any)
	if !ok || status["allow_verbose"] != false {
		return nil, ErrInvalid
	}
	status["allow_verbose"] = true
	thor, ok := original["thor"].(map[string]any)
	if !ok || thor["clear_reserved_memory"] != false {
		return nil, ErrInvalid
	}
	thor["clear_reserved_memory"] = true
	for _, field := range []string{"max_reserved_labels_count_astar", "max_reserved_labels_count_bidir_astar", "max_reserved_labels_count_dijkstras", "max_reserved_labels_count_bidir_dijkstras"} {
		if _, ok := thor[field].(float64); !ok {
			return nil, ErrInvalid
		}
		thor[field] = float64(100000)
	}
	mjolnir, ok := original["mjolnir"].(map[string]any)
	if !ok || mjolnir["global_synchronized_cache"] != false {
		return nil, ErrInvalid
	}
	if _, ok := mjolnir["max_cache_size"].(float64); !ok {
		return nil, ErrInvalid
	}
	mjolnir["max_cache_size"] = float64(ServingCacheBytes)
	httpd, _ := original["httpd"].(map[string]any)
	service, ok := httpd["service"].(map[string]any)
	if !ok || service["timeout_seconds"] != float64(-1) {
		return nil, ErrInvalid
	}
	service["timeout_seconds"] = float64(ServingTimeoutSeconds)
	return original, nil
}

// stable proves every pinned file is still the one hashed at Open. Concurrent
// callers share one sweep; a passed sweep is reused for stableReuse; a failure is
// never reused, and once failed every later call sweeps again.
func (g *Graph) stable(ctx context.Context) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	now := time.Now
	if g.now != nil {
		now = g.now
	}
	g.sweep.Lock()
	defer g.sweep.Unlock()
	if at := now(); !g.passedAt.IsZero() && !at.Before(g.passedAt) && at.Sub(g.passedAt) < stableReuse {
		return nil
	}
	g.passedAt = time.Time{}
	for _, p := range g.pins {
		info, e := os.Lstat(p.name)
		if e != nil || (info.Mode().IsRegular() != p.info.Mode().IsRegular() || info.IsDir() != p.info.IsDir()) || !os.SameFile(p.info, info) || p.info.Size() != info.Size() || !p.info.ModTime().Equal(info.ModTime()) {
			return ErrInvalid
		}
	}
	g.passedAt = now()
	return nil
}
func (g *Graph) lookup(ctx context.Context, way, profile string) (string, bool) {
	id, e := strconv.ParseUint(way, 10, 64)
	if e != nil || ctx.Err() != nil {
		return "", false
	}
	shift, ok := map[string]uint{"car": 0, "truck": 2, "bicycle": 4, "pedestrian": 6}[profile]
	if !ok {
		return "", false
	}
	low, high := int64(0), g.rows
	var raw [12]byte
	for low < high {
		mid := (low + high) / 2
		if _, e = g.access.ReadAt(raw[:], 72+mid*12); e != nil {
			return "", false
		}
		v := binary.BigEndian.Uint64(raw[:8])
		if v < id {
			low = mid + 1
		} else {
			high = mid
		}
	}
	if low == g.rows {
		return "", false
	}
	if _, e = g.access.ReadAt(raw[:], 72+low*12); e != nil || binary.BigEndian.Uint64(raw[:8]) != id {
		return "", false
	}
	code := (binary.BigEndian.Uint32(raw[8:]) >> shift) & 3
	return []string{"", "private", "destination", "unsupported_conditional"}[code], true
}
func (g *Graph) Close() {
	if g.RegionalDevelopment != nil {
		g.RegionalDevelopment.Close()
	}
	if g.access != nil {
		g.access.Close()
	}
}
func Open(ctx context.Context, c Config) (g *Graph, err error) {
	if !Valid(c) {
		return nil, ErrInvalid
	}
	g = &Graph{AccessSHA: c.AccessSHA}
	defer func() {
		if err != nil {
			g.Close()
		}
	}()
	f, info, e := readPin(ctx, filepath.Join(c.Directory, "build.json"), c.BuildSHA, 4<<20)
	if e != nil {
		return g, e
	}
	g.pins = append(g.pins, filePin{f.Name(), info})
	raw, _ := io.ReadAll(f)
	f.Close()
	var build struct {
		Status string `json:"status"`
		Source string `json:"source_sha256"`
		Recipe string `json:"recipe_sha256"`
		Graph  string `json:"graph_manifest_sha256"`
		Bytes  int64  `json:"graph_bytes"`
		Files  []struct {
			Path  string `json:"path"`
			Bytes int64  `json:"bytes"`
			SHA   string `json:"sha256"`
		} `json:"files"`
	}
	if json.Unmarshal(raw, &build) != nil || build.Status != "native_graph_built_pending_route_qa" || !digest.MatchString(build.Source) || !digest.MatchString(build.Recipe) || !digest.MatchString(build.Graph) || len(build.Files) < 1 || len(build.Files) > 100000 || build.Bytes > 32<<30 {
		return g, ErrInvalid
	}
	native, at, e := readPin(ctx, filepath.Join(c.Directory, "valhalla.json"), build.Recipe, 1<<20)
	if e != nil {
		return g, e
	}
	g.pins = append(g.pins, filePin{native.Name(), at})
	nativeRaw, _ := io.ReadAll(native)
	native.Close()
	serving, servingAt, e := readPin(ctx, c.ServingFile, c.ServingSHA, 1<<20)
	if e != nil {
		return g, e
	}
	g.pins = append(g.pins, filePin{c.ServingFile, servingAt})
	servingRaw, _ := io.ReadAll(serving)
	serving.Close()
	expected, e := DeriveServing(nativeRaw)
	var derived map[string]any
	if e != nil || json.Unmarshal(servingRaw, &derived) != nil || !reflect.DeepEqual(expected, derived) {
		return g, ErrInvalid
	}

	records, _ := json.Marshal(build.Files)
	sum := sha256.Sum256(records)
	if hex.EncodeToString(sum[:]) != build.Graph {
		return g, ErrInvalid
	}
	g.GraphSHA, g.SourceSHA = build.Graph, build.Source
	gate := sha256.Sum256([]byte("country-source-policy-long-route-v2:" + c.AccessSHA + ":32000:2097152:18"))
	g.ProfileSHA = hex.EncodeToString(gate[:])
	seen := map[string]bool{}
	var total int64
	for _, row := range build.Files {
		if !fs.ValidPath(row.Path) || !strings.HasPrefix(row.Path, "tiles/") || !strings.HasSuffix(row.Path, ".gph") || seen[row.Path] || row.Bytes <= 0 || !digest.MatchString(row.SHA) {
			return g, ErrInvalid
		}
		seen[row.Path] = true
		file, at, e := readPin(ctx, filepath.Join(c.Directory, row.Path), row.SHA, 256<<20)
		if e != nil {
			return g, e
		}
		file.Close()
		if at.Size() != row.Bytes {
			return g, ErrInvalid
		}
		total += at.Size()
		g.pins = append(g.pins, filePin{file.Name(), at})
	}
	// Pin directory identities too, so added or replaced graph files invalidate readiness.
	errWalk := filepath.WalkDir(filepath.Join(c.Directory, "tiles"), func(name string, d fs.DirEntry, walkErr error) error {
		if walkErr != nil || ctx.Err() != nil {
			return ErrInvalid
		}
		if d.IsDir() {
			at, e := os.Lstat(name)
			if e != nil {
				return e
			}
			g.pins = append(g.pins, filePin{name, at})
			return nil
		}
		rel, e := filepath.Rel(c.Directory, name)
		if e != nil || !seen[filepath.ToSlash(rel)] {
			return ErrInvalid
		}
		return nil
	})
	if errWalk != nil {
		return g, errWalk
	}
	if total != build.Bytes {
		return g, ErrInvalid
	}
	qa, at, e := readPin(ctx, c.QAFile, c.QASHA, 128<<10)
	if e != nil {
		return g, e
	}
	g.pins = append(g.pins, filePin{c.QAFile, at})
	raw, _ = io.ReadAll(qa)
	qa.Close()
	var proof struct {
		Status  string            `json:"status"`
		Inputs  map[string]string `json:"inputs_sha256"`
		Samples []struct {
			Profile string `json:"profile"`
		} `json:"native_samples"`
	}
	if json.Unmarshal(raw, &proof) != nil || proof.Status != "passed" || len(proof.Samples) != 16 || !pinned(proof.Inputs, "build.json", c.BuildSHA) {
		return g, ErrInvalid
	}
	g.access, info, e = readPin(ctx, c.AccessFile, c.AccessSHA, 512<<20)
	if e != nil {
		return g, e
	}
	g.pins = append(g.pins, filePin{c.AccessFile, info})
	var header [72]byte
	if _, e = io.ReadFull(g.access, header[:]); e != nil || string(header[:8]) != "MAPSA001" || string(header[8:]) != build.Source || (info.Size()-72)%12 != 0 {
		return g, ErrInvalid
	}
	g.rows = (info.Size() - 72) / 12
	if g.rows < 1 {
		return g, ErrInvalid
	}
	// Verify every record once; live requests binary-search this pinned disk index.
	reader := bufio.NewReaderSize(g.access, 1<<20)
	var last uint64
	var record [12]byte
	for i := int64(0); i < g.rows; i++ {
		if ctx.Err() != nil {
			return g, ctx.Err()
		}
		if _, e = io.ReadFull(reader, record[:]); e != nil {
			return g, e
		}
		id := binary.BigEndian.Uint64(record[:8])
		if id <= last || binary.BigEndian.Uint32(record[8:]) > 255 {
			return g, ErrInvalid
		}
		last = id
	}
	corpus, at, e := readPin(ctx, c.CorpusFile, c.CorpusSHA, 65536)
	if e != nil {
		return g, e
	}
	g.pins = append(g.pins, filePin{c.CorpusFile, at})
	raw, _ = io.ReadAll(corpus)
	corpus.Close()
	var samples struct {
		Source string `json:"source_sha256"`
		Cases  []struct {
			Profile   string               `json:"profile"`
			Locations []routinggraph.Point `json:"locations"`
			Min       float64              `json:"min_metres"`
			Max       float64              `json:"max_metres"`
		} `json:"cases"`
	}
	if json.Unmarshal(raw, &samples) != nil || samples.Source != build.Source || len(samples.Cases) != 16 || !pinned(proof.Inputs, "corpus.json", c.CorpusSHA) || samples.Cases[0].Profile != "auto" || len(samples.Cases[0].Locations) != 2 {
		return g, ErrInvalid
	}
	first := samples.Cases[0]
	smoke := routinggraph.Profile{Version: "auto-smoke-v1", Locations: [2]routinggraph.Point{first.Locations[0], first.Locations[1]}, UseHighways: .5, MinMetres: first.Min, MaxMetres: first.Max}
	g.RegionalDevelopment, e = routinggraph.NewSourceDevelopment(ctx, c.EngineURL, "sha256:"+build.Graph, smoke, g.lookup, g.stable)
	if e != nil {
		return g, e
	}
	return g, nil
}
