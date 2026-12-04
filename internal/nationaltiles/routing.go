package nationaltiles

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"io/fs"
	"os"
	"regexp"
	"strconv"
	"time"
)

const RoutingVersion = "local-country-routing-v1"
const ValhallaImage = "ghcr.io/valhalla/valhalla:3.9.3@sha256:d9b50084063960a51beafccaf1261842404547013e2307f13aa3ad8984dba2bf"

// RoutingPolicy deliberately has no basemap geometry/zoom or publication gate.
// Its independent source-use approval is required before any source is opened.
type RoutingPolicy struct {
	Version        string `json:"version"`
	SourceSHA      string `json:"source_sha256"`
	SourceBytes    int64  `json:"source_bytes"`
	RecipeSHA      string `json:"recipe_sha256"`
	Image          string `json:"engine_image"`
	MemoryBytes    int64  `json:"memory_bytes"`
	CPUs           int    `json:"cpus"`
	DiskBytes      int64  `json:"disk_bytes"`
	MaxFiles       int    `json:"max_files"`
	ReserveBytes   int64  `json:"minimum_host_free_bytes"`
	TimeoutSeconds int    `json:"timeout_seconds"`
	Development    bool   `json:"local_development_only"`
	IsolateStages  bool   `json:"isolate_native_stages,omitempty"`
}

func DecodeRoutingPolicy(raw []byte) (RoutingPolicy, error) {
	var p RoutingPolicy
	if decode(raw, &p) != nil || p.Version != RoutingVersion || !digest.MatchString(p.SourceSHA) || !digest.MatchString(p.RecipeSHA) || p.Image != ValhallaImage || p.SourceBytes < 1 || p.SourceBytes > 2<<30 || !p.Development || p.MemoryBytes < 512<<20 || p.MemoryBytes > 4<<30 || p.CPUs < 1 || p.CPUs > 2 || p.DiskBytes < 1<<20 || p.DiskBytes > 40<<30 || p.MaxFiles < 1 || p.MaxFiles > 100000 || p.ReserveBytes < 8<<30 || p.ReserveBytes > 32<<30 || p.TimeoutSeconds < 1 || p.TimeoutSeconds > 5400 {
		return p, ErrPolicy
	}
	if p.IsolateStages && p.CPUs != 1 {
		return p, ErrPolicy
	}
	return p, nil
}
func (p RoutingPolicy) limits() Policy {
	return Policy{Version: p.Version, SourceSHA: p.SourceSHA, SourceBytes: p.SourceBytes, ProfileSHA: p.RecipeSHA, Image: p.Image, MemoryBytes: p.MemoryBytes, CPUs: p.CPUs, DiskBytes: p.DiskBytes, MaxFiles: p.MaxFiles, ReserveBytes: p.ReserveBytes, TimeoutSeconds: p.TimeoutSeconds, Development: p.Development}
}

// ValidateRoutingRecipe checks safety-critical native settings independently of
// the pinned full config hash. Read-only/no-network execution remains mandatory.
func ValidateRoutingRecipe(raw []byte, p RoutingPolicy) error {
	var c struct {
		Mjolnir struct {
			TileDir     string `json:"tile_dir"`
			Extract     string `json:"tile_extract"`
			Traffic     string `json:"traffic_extract"`
			Concurrency int    `json:"concurrency"`
			IDTable     int    `json:"id_table_size"`
			Cache       int    `json:"max_cache_size"`
			Admin       string `json:"admin"`
			Timezone    string `json:"timezone"`
			KeepIDs     bool   `json:"keep_osm_node_ids"`
			KeepAllIDs  bool   `json:"keep_all_osm_node_ids"`
			Processing  struct {
				Admin   bool `json:"use_admin_db"`
				Country bool `json:"apply_country_overrides"`
			} `json:"data_processing"`
		} `json:"mjolnir"`
		Additional struct {
			Elevation string `json:"elevation"`
			URL       string `json:"elevation_url"`
		} `json:"additional_data"`
		Logging struct {
			Type  string `json:"type"`
			Color bool   `json:"color"`
			Name  string `json:"file_name"`
		} `json:"logging"`
	}
	// The full native document includes engine-owned sections. Duplicate keys,
	// size and identity are checked separately; unknown sections cannot authorize
	// network/write mounts or raise the cgroup/resource supervisor limits.
	var native map[string]any
	if len(raw) < 1 || len(raw) > Limit || sum(raw) != p.RecipeSHA || decode(raw, &native) != nil || json.Unmarshal(raw, &c) != nil {
		return ErrPolicy
	}
	m := c.Mjolnir
	if m.TileDir != "/output/tiles" || m.Extract != "" || m.Traffic != "" || m.Concurrency != p.CPUs || m.IDTable < 1000000 || m.IDTable > 64000000 || m.Cache < 1<<20 || m.Cache > 64<<20 || m.Admin != "/output/admin.sqlite" || m.Timezone != "/output/timezone.sqlite" || !m.KeepIDs || !m.KeepAllIDs || m.Processing.Admin || m.Processing.Country || c.Additional.Elevation != "/output/elevation" || c.Additional.URL != "" || c.Logging.Type != "std_out" || c.Logging.Color || c.Logging.Name != "/output/valhalla.log" {
		return ErrPolicy
	}
	return nil
}

func routingArgs(p Policy, c Config, name string) []string {
	return routingStageArgs(p, c, name, false)
}

func routingStageArgs(p Policy, c Config, name string, isolate bool) []string {
	command := `valhalla_build_tiles -c /output/valhalla.json -j ` + strconv.Itoa(p.CPUs)
	build := command + ` /input/source.osm.pbf`
	if isolate {
		// Native stop=build writes OSMData dictionaries before exiting. Only
		// this fresh attempt continues, with the same mounts/cgroup/deadline.
		build = command + ` -e build /input/source.osm.pbf && ` + command + ` -s enhance /input/source.osm.pbf`
	}
	worker := `mkdir /output/tiles && cp /profile/valhalla.json /output/valhalla.json && ` + build + `; result=$?; cat /sys/fs/cgroup/memory.peak > /output/memory-peak.txt; cat /sys/fs/cgroup/memory.events > /output/memory-events.txt; exit "$result"`
	return containerArgs(p, c, name, "/profile/valhalla.json", worker)
}

type GraphFile struct {
	Path  string `json:"path"`
	Bytes int64  `json:"bytes"`
	SHA   string `json:"sha256"`
}
type RoutingResult struct {
	Status          string      `json:"status"`
	RunID           string      `json:"run_id"`
	SourceSHA       string      `json:"source_sha256"`
	RecipeSHA       string      `json:"recipe_sha256"`
	PolicySHA       string      `json:"policy_sha256"`
	GraphSHA        string      `json:"graph_manifest_sha256"`
	GraphBytes      int64       `json:"graph_bytes"`
	Files           []GraphFile `json:"files"`
	MemoryPeakBytes int64       `json:"memory_peak_bytes"`
	ElapsedSeconds  int64       `json:"elapsed_seconds"`
	Production      bool        `json:"production_admitted"`
	Activated       bool        `json:"activated"`
}

var graphPath = regexp.MustCompile(`^tiles/[012]/(?:[0-9]{3}/)*[0-9]{3}\.gph$`)

func sealRouting(ctx context.Context, root *os.Root, p Policy, c Config, id string, started time.Time, peak int64) (any, error) {
	result := &RoutingResult{Status: "native_graph_built_pending_route_qa", RunID: id, SourceSHA: p.SourceSHA, RecipeSHA: p.ProfileSHA, PolicySHA: c.PolicySHA, Files: []GraphFile{}, MemoryPeakBytes: peak, ElapsedSeconds: int64(time.Since(started).Seconds())}
	e := fs.WalkDir(root.FS(), "tiles", func(name string, entry fs.DirEntry, e error) error {
		if e != nil {
			return fault("GRAPH_UNAVAILABLE")
		}
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if entry.Type()&os.ModeSymlink != 0 {
			return fault("UNSAFE_GRAPH")
		}
		if entry.IsDir() {
			return nil
		}
		info, e := entry.Info()
		if e != nil || !info.Mode().IsRegular() || !graphPath.MatchString(name) || info.Size() < 16 || info.Size() > 512<<20 || len(result.Files) >= p.MaxFiles {
			return fault("INVALID_GRAPH_FILE")
		}
		f, e := root.Open(name)
		if e != nil {
			return fault("GRAPH_UNAVAILABLE")
		}
		h := sha256.New()
		n, e := io.CopyBuffer(h, cancelReader{ctx, f}, make([]byte, 65536))
		after, se := f.Stat()
		f.Close()
		if e != nil {
			return e
		}
		if se != nil || !os.SameFile(info, after) || !info.ModTime().Equal(after.ModTime()) || info.Size() != after.Size() || n != info.Size() {
			return fault("GRAPH_IDENTITY_CHANGED")
		}
		result.Files = append(result.Files, GraphFile{Path: name, Bytes: n, SHA: hex.EncodeToString(h.Sum(nil))})
		result.GraphBytes += n
		return nil
	})
	if e != nil {
		return nil, e
	}
	if len(result.Files) == 0 {
		return nil, fault("EMPTY_GRAPH")
	}
	raw, _ := json.Marshal(result.Files)
	result.GraphSHA = sum(raw)
	f, e := root.Open("valhalla.json")
	if e != nil {
		return nil, fault("RECIPE_IDENTITY_CHANGED")
	}
	defer f.Close()
	info, e := f.Stat()
	if e != nil || !info.Mode().IsRegular() || info.Size() > Limit {
		return nil, fault("RECIPE_IDENTITY_CHANGED")
	}
	config, e := io.ReadAll(io.LimitReader(f, Limit+1))
	if e != nil || len(config) > Limit || sum(config) != p.ProfileSHA {
		return nil, fault("RECIPE_IDENTITY_CHANGED")
	}
	return result, nil
}

// RunRouting builds a fresh inactive attempt. It does not resume native stages,
// serve a graph, certify road legality/coverage, or mutate an active release.
func RunRouting(parent context.Context, c Config) (*RoutingResult, error) {
	p, e := DecodeRoutingPolicy(c.Policy)
	if e != nil || c.PolicySHA != sum(c.Policy) {
		return nil, ErrPolicy
	}
	if _, e = decodeReview(c.Approval, c.PolicySHA, p.limits(), time.Now().UTC(), "inactive_local_routing_development"); e != nil {
		return nil, e
	}
	f, e := openFile(c.Profile, false)
	if e != nil {
		return nil, e
	}
	raw, e := io.ReadAll(io.LimitReader(f, Limit+1))
	f.Close()
	if e != nil || ValidateRoutingRecipe(raw, p) != nil {
		return nil, ErrPolicy
	}
	value, e := runNative(parent, c, p.limits(), func(limits Policy, c Config, name string) []string {
		return routingStageArgs(limits, c, name, p.IsolateStages)
	}, sealRouting)
	if e != nil {
		return nil, e
	}
	result := value.(*RoutingResult)
	return result, nil
}
