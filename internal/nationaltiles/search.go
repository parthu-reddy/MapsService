package nationaltiles

import (
	"context"
	"crypto/sha256"
	_ "embed"
	"encoding/hex"
	"io"
	"os"
	"regexp"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/searchindex"
)

const SearchVersion = "local-country-search-v1"

// Search needs its own approval and native PostgreSQL permissions. It shares
// the country supervisor without expanding regional search/candidate limits.
type SearchPolicy struct {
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
}

type SearchRecipe struct {
	Version        string `json:"version"`
	Threads        int    `json:"threads"`
	CacheMiB       int    `json:"osm2pgsql_cache_mib"`
	SharedMiB      int    `json:"shared_buffers_mib"`
	MaintenanceMiB int    `json:"maintenance_work_mem_mib"`
	WorkMiB        int    `json:"work_mem_mib"`
	OutputGroup    int    `json:"output_gid"`
}

func (p SearchPolicy) limits() Policy {
	return Policy{Version: p.Version, SourceSHA: p.SourceSHA, SourceBytes: p.SourceBytes, ProfileSHA: p.RecipeSHA, Image: p.Image, MemoryBytes: p.MemoryBytes, CPUs: p.CPUs, DiskBytes: p.DiskBytes, MaxFiles: p.MaxFiles, ReserveBytes: p.ReserveBytes, TimeoutSeconds: p.TimeoutSeconds, Development: p.Development}
}

func DecodeSearchPolicy(raw []byte) (SearchPolicy, error) {
	var p SearchPolicy
	if decode(raw, &p) != nil || p.Version != SearchVersion || !digestPattern.MatchString(p.SourceSHA) || !digestPattern.MatchString(p.RecipeSHA) || p.Image != searchindex.EngineImage || p.SourceBytes < 1 || p.SourceBytes > 2<<30 || !p.Development || p.MemoryBytes < 2<<30 || p.MemoryBytes > 4<<30 || p.CPUs < 1 || p.CPUs > 2 || p.DiskBytes < 1<<20 || p.DiskBytes > 40<<30 || p.MaxFiles < 1 || p.MaxFiles > 100000 || p.ReserveBytes < 8<<30 || p.ReserveBytes > 32<<30 || p.TimeoutSeconds < 1 || p.TimeoutSeconds > 5400 {
		return p, ErrPolicy
	}
	return p, nil
}

func DecodeSearchRecipe(raw []byte, p SearchPolicy) (SearchRecipe, error) {
	var r SearchRecipe
	if decode(raw, &r) != nil || digest.Hex(raw) != p.RecipeSHA || r.Version != SearchVersion || r.Threads != p.CPUs || r.OutputGroup != 20 || r.CacheMiB < 16 || r.CacheMiB > 256 || r.SharedMiB < 64 || r.SharedMiB > 256 || r.MaintenanceMiB < 64 || r.MaintenanceMiB > 128 || r.WorkMiB != 8 {
		return r, ErrPolicy
	}
	return r, nil
}

//go:embed search-native.sh
var searchNative string

func searchArgs(recipe SearchRecipe, p Policy, c Config, name string) []string {
	// The pinned image's PostgreSQL user is UID100. Group20 is the reviewed
	// local host group, allowing the supervisor to inventory every PG file.
	// These three capabilities only allow dropping to that user and preparing
	// its new output; the root filesystem and source/recipe mounts stay read-only.
	args := containerArgs(p, c, name, "/profile/search.json", searchNative)
	for i := range args {
		if args[i] == "--memory" {
			prefix := []string{"--cap-add", "CHOWN", "--cap-add", "SETUID", "--cap-add", "SETGID", "--tmpfs", "/var/run/postgresql:rw,size=16777216,mode=0777"}
			args = append(append(append([]string{}, args[:i]...), prefix...), args[i:]...)
			break
		}
	}
	for i := range args {
		if args[i] == "--entrypoint" {
			args[i+1] = "/usr/bin/setpriv"
		}
		if args[i] == p.Image {
			args = append(append(append([]string{}, args[:i+1]...), "--regid=20", "--clear-groups", "/bin/sh"), args[i+1:]...)
			break
		}
	}
	return append(args, strconv.Itoa(recipe.Threads), strconv.Itoa(recipe.CacheMiB), strconv.Itoa(recipe.SharedMiB), strconv.Itoa(recipe.MaintenanceMiB), p.SourceSHA, p.ProfileSHA)
}

type SearchResult struct {
	Status          string `json:"status"`
	RunID           string `json:"run_id"`
	SourceSHA       string `json:"source_sha256"`
	RecipeSHA       string `json:"recipe_sha256"`
	PolicySHA       string `json:"policy_sha256"`
	SnapshotSHA     string `json:"snapshot_sha256"`
	SnapshotBytes   int64  `json:"snapshot_bytes"`
	NativeProofSHA  string `json:"native_proof_sha256"`
	SystemID        string `json:"database_system_id"`
	Rows            int64  `json:"placex_rows"`
	MemoryPeakBytes int64  `json:"memory_peak_bytes"`
	ElapsedSeconds  int64  `json:"elapsed_seconds"`
	Production      bool   `json:"production_admitted"`
	Activated       bool   `json:"activated"`
}

var systemID = regexp.MustCompile(`^[1-9][0-9]{10,19}$`)

func sealSearch(ctx context.Context, root *os.Root, p Policy, c Config, id string, started time.Time, peak int64) (any, error) {
	read := func(name string) ([]byte, error) {
		info, e := root.Lstat(name)
		if e != nil || !info.Mode().IsRegular() || info.Size() < 1 || info.Size() > Limit {
			return nil, fault("SEARCH_PROOF_INVALID")
		}
		f, e := root.Open(name)
		if e != nil {
			return nil, fault("SEARCH_PROOF_INVALID")
		}
		defer f.Close()
		raw, e := io.ReadAll(io.LimitReader(f, Limit+1))
		after, se := f.Stat()
		if e != nil || se != nil || len(raw) > Limit || !os.SameFile(info, after) || info.Size() != after.Size() || !info.ModTime().Equal(after.ModTime()) {
			return nil, fault("SEARCH_PROOF_INVALID")
		}
		return raw, nil
	}
	raw, e := read("native-proof.json")
	var proof struct {
		Source     string `json:"source_sha256"`
		Recipe     string `json:"recipe_sha256"`
		Version    string `json:"native_version"`
		SystemID   string `json:"database_system_id"`
		Rows       int64  `json:"placex_rows"`
		Pending    int64  `json:"pending_rows"`
		Frozen     bool   `json:"frozen"`
		PostgreSQL int    `json:"postgres_version_num"`
	}
	if e != nil || decode(raw, &proof) != nil || proof.Source != p.SourceSHA || proof.Recipe != p.ProfileSHA || proof.Version != "5.3.2" || !systemID.MatchString(proof.SystemID) || proof.Rows < 1 || proof.Pending != 0 || !proof.Frozen || proof.PostgreSQL/10000 != 16 {
		return nil, fault("SEARCH_PROOF_INVALID")
	}
	recipe, e := read("search.json")
	if e != nil || digest.Hex(recipe) != p.ProfileSHA {
		return nil, fault("RECIPE_IDENTITY_CHANGED")
	}
	info, e := root.Lstat("index.dump")
	if e != nil || !info.Mode().IsRegular() || info.Size() < 5 || info.Size() > p.DiskBytes {
		return nil, fault("SEARCH_SNAPSHOT_INVALID")
	}
	f, e := root.Open("index.dump")
	if e != nil {
		return nil, fault("SEARCH_SNAPSHOT_INVALID")
	}
	defer f.Close()
	var header [5]byte
	if _, e := io.ReadFull(f, header[:]); e != nil || string(header[:]) != "PGDMP" {
		return nil, fault("SEARCH_SNAPSHOT_INVALID")
	}
	f.Seek(0, 0)
	h := sha256.New()
	n, e := io.CopyBuffer(h, cancelReader{ctx, f}, make([]byte, 65536))
	after, statErr := f.Stat()
	if e != nil {
		return nil, e
	}
	if statErr != nil || !os.SameFile(info, after) || !info.ModTime().Equal(after.ModTime()) || n != info.Size() || after.Size() != n {
		return nil, fault("SEARCH_SNAPSHOT_IDENTITY_CHANGED")
	}
	snapshot := hex.EncodeToString(h.Sum(nil))
	nativeHash, e := read("native-snapshot.sha256")
	if e != nil || strings.TrimSpace(string(nativeHash)) != snapshot {
		return nil, fault("SEARCH_SNAPSHOT_IDENTITY_CHANGED")
	}
	cleanup, e := read("work-cleanup.json")
	var removed struct {
		Removed  bool `json:"owned_work_removed"`
		Retained bool `json:"snapshot_retained"`
	}
	if e != nil || decode(cleanup, &removed) != nil || !removed.Removed || !removed.Retained {
		return nil, fault("OWNED_CLEANUP_FAILED")
	}
	if _, e := root.Lstat("work"); !os.IsNotExist(e) {
		return nil, fault("OWNED_CLEANUP_FAILED")
	}
	return &SearchResult{Status: "native_index_built_pending_restore_and_search_qa", RunID: id, SourceSHA: p.SourceSHA, RecipeSHA: p.ProfileSHA, PolicySHA: c.PolicySHA, SnapshotSHA: snapshot, SnapshotBytes: n, NativeProofSHA: digest.Hex(raw), SystemID: proof.SystemID, Rows: proof.Rows, MemoryPeakBytes: peak, ElapsedSeconds: int64(time.Since(started).Seconds())}, nil
}

// RunSearch never mounts a serving database. Retained physical PG files are
// unsealed scratch; only the dump is a candidate, pending independent restore,
// source/relevance/privacy/coverage QA and a separate serving decision.
func RunSearch(parent context.Context, c Config) (*SearchResult, error) {
	p, e := DecodeSearchPolicy(c.Policy)
	if e != nil || c.PolicySHA != digest.Hex(c.Policy) {
		return nil, ErrPolicy
	}
	if _, e := decodeReview(c.Approval, c.PolicySHA, p.limits(), time.Now().UTC(), "inactive_local_search_development"); e != nil {
		return nil, e
	}
	if os.Getegid() != 20 {
		return nil, fault("LOCAL_OUTPUT_GROUP_UNSUPPORTED")
	}
	f, e := openFile(c.Profile, false)
	if e != nil {
		return nil, e
	}
	raw, e := io.ReadAll(io.LimitReader(f, Limit+1))
	f.Close()
	if e != nil {
		return nil, ErrPolicy
	}
	recipe, e := DecodeSearchRecipe(raw, p)
	if e != nil {
		return nil, e
	}
	// Keep the shared supervisor's public stage vocabulary accurate for this
	// independent engine without changing the approved basemap/routing binary.
	notify := c.Notify
	c.Notify = func(stage string) {
		if notify != nil {
			notify(strings.ReplaceAll(stage, "seal_archive", "seal_index"))
		}
	}
	value, e := runNative(parent, c, p.limits(), func(p Policy, c Config, name string) []string { return searchArgs(recipe, p, c, name) }, sealSearch)
	if e != nil {
		return nil, e
	}
	return value.(*SearchResult), nil
}
