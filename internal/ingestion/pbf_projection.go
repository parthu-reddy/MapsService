package ingestion

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"math"
	"os"
	"path/filepath"
	"strings"
	"syscall"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

const PBFProjectionVersion = "osm-public-disk-v1"

var projectionNames = []string{"node-coordinates.bin", "features.ndjson"}

type preparedProjection struct {
	Schema      int               `json:"schema_version"`
	Release     string            `json:"release_id"`
	Version     string            `json:"preparation_version"`
	ManifestSHA string            `json:"source_manifest_sha256"`
	BudgetSHA   string            `json:"budget_sha256"`
	Admitted    bool              `json:"production_admitted"`
	Complete    bool              `json:"reference_complete"`
	Elements    int64             `json:"elements"`
	References  int64             `json:"references"`
	Artifacts   map[string]string `json:"artifacts_sha256"`
}
type projectionState struct {
	Key      string                `json:"key"`
	Phase    string                `json:"phase"`
	Offset   int64                 `json:"offset"`
	Expanded int64                 `json:"expanded"`
	Blocks   int64                 `json:"blocks"`
	Nodes    int64                 `json:"nodes"`
	Features int64                 `json:"features"`
	Files    map[string]streamFile `json:"files"`
}
type ProjectionResult struct {
	Status             string `json:"status"`
	Release            string `json:"release_id"`
	Nodes              int64  `json:"nodes"`
	Features           int64  `json:"features"`
	DiskBytes          int64  `json:"accounted_disk_bytes"`
	ProductionAdmitted bool   `json:"production_admitted"`
}

func projectionRead(root *os.Root, name string) ([]byte, error) {
	f, e := regularStreamFile(root, name, os.O_RDONLY)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	return bounded(f, ManifestLimit)
}

// verifyProjectionInput hashes the complete immutable preparation closure before
// any projection mutation and again before completion. No acquisition/network or
// serving pointer is consulted, and no prepared artifact is opened for writing.
func verifyProjectionInput(ctx context.Context, root *os.Root) (preparedProjection, RegionalBudget, string, int64, error) {
	var p preparedProjection
	var b RegionalBudget
	raw, e := projectionRead(root, "build-inputs.json")
	if e != nil {
		return p, b, "", 0, e
	}
	if strict(raw) != nil || json.Unmarshal(raw, &p) != nil || p.Schema != 1 || p.Version != PBFStreamVersion || !ReleaseID.MatchString(p.Release) || p.Admitted || !p.Complete || p.Elements < 1 || p.References < 0 || len(p.Artifacts) != 7 {
		return p, b, "", 0, issue(409, "PREPARATION_MISMATCH", "input")
	}
	budget, e := projectionRead(root, "budget.json")
	if e != nil {
		return p, b, "", 0, e
	}
	b, e = LoadRegionalBudget(budget)
	if e != nil {
		return p, b, "", 0, e
	}
	if p.BudgetSHA != digest.Hex(budget) || p.Artifacts["budget.json"] != p.BudgetSHA || p.Artifacts["source-manifest.json"] != p.ManifestSHA || p.Elements > b.Elements || p.References > b.References {
		return p, b, "", 0, issue(409, "PREPARATION_MISMATCH", "input")
	}
	disk := int64(streamReserve)
	sizes := map[string]int64{}
	for _, name := range append([]string{"source.osm.pbf", "source-manifest.json", "budget.json"}, streamNames...) {
		want := p.Artifacts[name]
		if !checksum.MatchString(want) {
			return p, b, "", 0, issue(409, "PREPARATION_MISMATCH", "artifact")
		}
		f, e := regularStreamFile(root, name, os.O_RDONLY)
		if e != nil {
			return p, b, "", 0, e
		}
		limit := b.DiskBytes
		if name == "source.osm.pbf" {
			limit = b.SourceBytes
		}
		n, h, e := streamCopy(ctx, io.Discard, f, limit)
		f.Close()
		if e != nil {
			return p, b, "", 0, e
		}
		if h != want {
			return p, b, "", 0, issue(409, "CHECKPOINT_CORRUPT", "prepared_artifact")
		}
		sizes[name] = n
		disk += n
	}
	if sizes["node.ids"]+sizes["way.ids"]+sizes["relation.ids"] != p.Elements*8 || sizes["references.bin"] != p.References*9 || disk > b.DiskBytes {
		return p, b, "", 0, issue(409, "PREPARATION_MISMATCH", "counts")
	}
	return p, b, digest.Hex(raw), disk, nil
}

// projectionBlock reuses the owning decoder with the same regional wire/block
// budgets. Only one decoded block and one feature's coordinates live in memory.
func projectionBlock(ctx context.Context, f *os.File, s *projectionState, b RegionalBudget, visit func(OSMElement) error) error {
	var size uint32
	if binary.Read(f, binary.BigEndian, &size) != nil || size == 0 || size >= 65536 {
		return malformedPBF()
	}
	hr := make([]byte, int(size))
	if _, e := io.ReadFull(f, hr); e != nil {
		return malformedPBF()
	}
	h := &pb.BlobHeader{}
	if proto.Unmarshal(hr, h) != nil || h.GetDatasize() <= 0 {
		return malformedPBF()
	}
	if h.GetDatasize() > int32(b.BlobBytes) {
		return issue(413, "REGIONAL_BUDGET_EXCEEDED", "blob_bytes")
	}
	br := make([]byte, int(h.GetDatasize()))
	if _, e := io.ReadFull(f, br); e != nil {
		return malformedPBF()
	}
	blob := &pb.Blob{}
	if proto.Unmarshal(br, blob) != nil {
		return malformedPBF()
	}
	data, e := pbfData(blob, int(min(int64(b.BlobBytes), b.ExpandedBytes-s.Expanded)))
	if e != nil {
		return e
	}
	if s.Offset == 0 {
		if h.GetType() != "OSMHeader" {
			return malformedPBF()
		}
	} else {
		if h.GetType() != "OSMData" {
			return malformedPBF()
		}
		if e = decodePBFPrimitive(ctx, data, b.BlockElements, b.BlockElements*8, visit); e != nil {
			return e
		}
	}
	s.Offset += 4 + int64(size) + int64(h.GetDatasize())
	s.Expanded += int64(len(data))
	s.Blocks++
	return nil
}

func projectionCheckpoint(root *os.Root, s *projectionState, spools map[string]*streamSpool) error {
	for n, f := range spools {
		if e := f.file.Sync(); e != nil {
			return e
		}
		s.Files[n] = streamFile{f.size, hex.EncodeToString(f.hash.Sum(nil))}
	}
	raw, _ := json.Marshal(s)
	env, _ := json.Marshal(struct {
		State json.RawMessage `json:"state"`
		SHA   string          `json:"sha256"`
	}{raw, digest.Hex(raw)})
	return streamAtomic(root, "checkpoint.json", env)
}

// ProjectPBFStream writes an inactive NDJSON projection in a SEPARATE owned
// output root. It never changes the prepared bundle or the bounded SQL store.
// A durable coordinate pass precedes a durable feature pass; resume verifies all
// committed prefixes before trimming scratch tails. maxBlocks is per invocation.
func ProjectPBFStream(ctx context.Context, prepared, output *os.Root, config []byte, release string, resume bool, maxBlocks int64, notify func(string, int64)) (*ProjectionResult, error) {
	cfg, e := loadOSMConfig(config)
	if e != nil {
		return nil, e
	}
	if !ReleaseID.MatchString(release) || maxBlocks < 0 {
		return nil, issue(400, "INVALID_ARGUMENT", "command")
	}
	// Bound even the initial input verification by the retained regional policy.
	budgetRaw, e := projectionRead(prepared, "budget.json")
	if e != nil {
		return nil, e
	}
	b, e := LoadRegionalBudget(budgetRaw)
	if e != nil {
		return nil, e
	}
	ctx, cancel := context.WithTimeout(ctx, timeDurationSeconds(b.TimeoutSeconds))
	defer cancel()
	if notify != nil {
		notify("input_verify", 0)
	}
	p, b, pin, baseDisk, e := verifyProjectionInput(ctx, prepared)
	if e != nil {
		return nil, e
	}
	if p.Release != release {
		return nil, issue(409, "PREPARATION_MISMATCH", "release")
	}
	// Keep output outside the immutable prepared bundle, including path aliases.
	preparedPath, e := filepath.EvalSymlinks(prepared.Name())
	if e != nil {
		return nil, e
	}
	outputPath, e := filepath.EvalSymlinks(output.Name())
	if e != nil {
		return nil, e
	}
	relative, e := filepath.Rel(preparedPath, outputPath)
	if e != nil || (relative != ".." && !strings.HasPrefix(relative, ".."+string(os.PathSeparator))) {
		return nil, issue(409, "ARTIFACT_CONFLICT", "output_root")
	}
	key := digest.Hex([]byte(PBFProjectionVersion + ":" + release + ":" + pin + ":" + digest.Hex(config)))
	if !resume {
		if e = output.Mkdir(release, 0700); e != nil {
			return nil, issue(409, "ARTIFACT_CONFLICT", "bundle")
		}
	}
	info, e := output.Lstat(release)
	if e != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
		return nil, issue(409, "ARTIFACT_CONFLICT", "bundle")
	}
	root, e := output.OpenRoot(release)
	if e != nil {
		return nil, e
	}
	defer root.Close()
	lock, e := root.OpenFile("worker.lock", os.O_CREATE|os.O_EXCL|os.O_RDWR, 0600)
	if errors.Is(e, os.ErrExist) {
		lock, e = regularStreamFile(root, "worker.lock", os.O_RDWR)
	}
	if e != nil {
		return nil, e
	}
	defer lock.Close()
	if syscall.Flock(int(lock.Fd()), syscall.LOCK_EX|syscall.LOCK_NB) != nil {
		return nil, issue(409, "WORKER_BUSY", "worker")
	}
	defer syscall.Flock(int(lock.Fd()), syscall.LOCK_UN)
	spools := map[string]*streamSpool{}
	defer func() {
		for _, f := range spools {
			f.file.Close()
		}
	}()
	s := projectionState{Key: key, Phase: "coordinates", Files: map[string]streamFile{}}
	complete := false
	if resume {
		if notify != nil {
			notify("resume_verify", 0)
		}
		d, e := root.Open(".")
		if e != nil {
			return nil, e
		}
		entries, e := d.ReadDir(12)
		d.Close()
		if e != nil && e != io.EOF {
			return nil, e
		}
		allowed := map[string]bool{"worker.lock": true, "config.json": true, "checkpoint.json": true, "checkpoint.json.pending": true, "projection.json": true, "projection.json.pending": true}
		for _, n := range projectionNames {
			allowed[n] = true
		}
		for _, entry := range entries {
			if !allowed[entry.Name()] || !entry.Type().IsRegular() {
				return nil, issue(409, "ARTIFACT_CONFLICT", "workspace")
			}
		}
		if len(entries) >= 12 {
			return nil, issue(409, "ARTIFACT_CONFLICT", "workspace")
		}
		raw, e := projectionRead(root, "checkpoint.json")
		if e != nil {
			return nil, e
		}
		var env struct {
			State json.RawMessage `json:"state"`
			SHA   string          `json:"sha256"`
		}
		if strict(raw) != nil || json.Unmarshal(raw, &env) != nil || digest.Hex(env.State) != env.SHA || json.Unmarshal(env.State, &s) != nil || s.Key != key || len(s.Files) != 2 || (s.Phase != "coordinates" && s.Phase != "features") || s.Offset < 0 || s.Offset > int64Size(prepared, "source.osm.pbf") || s.Phase == "features" && s.Nodes*8 != int64Size(prepared, "node.ids") || s.Expanded < 0 || s.Expanded > b.ExpandedBytes || s.Blocks < 0 || s.Nodes < 0 || s.Nodes > p.Elements || s.Features < 0 || s.Features > p.Elements {
			return nil, issue(409, "CHECKPOINT_MISMATCH", "checkpoint")
		}
		raw, e = projectionRead(root, "config.json")
		if e != nil {
			return nil, e
		}
		if !bytes.Equal(raw, config) {
			return nil, issue(409, "CHECKPOINT_CORRUPT", "config")
		}
		if _, e = root.Lstat("projection.json"); e == nil {
			complete = true
		} else if !errors.Is(e, os.ErrNotExist) {
			return nil, e
		}
		disk := baseDisk
		for _, n := range projectionNames {
			want, ok := s.Files[n]
			if !ok || want.Bytes < 0 || want.Bytes > b.DiskBytes || !checksum.MatchString(want.SHA) {
				return nil, issue(409, "CHECKPOINT_CORRUPT", "spool")
			}
			f, e := regularStreamFile(root, n, os.O_RDWR)
			if e != nil {
				return nil, e
			}
			sp := &streamSpool{file: f, hash: sha256.New()}
			spools[n] = sp
			info, e := f.Stat()
			if e != nil || info.Size() < want.Bytes || complete && info.Size() != want.Bytes {
				return nil, issue(409, "CHECKPOINT_CORRUPT", "spool")
			}
			disk += info.Size()
			count, e := io.CopyBuffer(sp.hash, streamReader{ctx, io.LimitReader(f, want.Bytes)}, make([]byte, 64<<10))
			if e != nil {
				return nil, e
			}
			if count != want.Bytes || hex.EncodeToString(sp.hash.Sum(nil)) != want.SHA {
				return nil, issue(409, "CHECKPOINT_CORRUPT", "spool")
			}
			sp.size = count
		}
		if disk > b.DiskBytes {
			return nil, issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
		}
		if s.Files["node-coordinates.bin"].Bytes != s.Nodes*24 || s.Phase == "coordinates" && (s.Features != 0 || s.Files["features.ndjson"].Bytes != 0) {
			return nil, issue(409, "CHECKPOINT_CORRUPT", "counts")
		}
		for _, sp := range spools {
			info, e := sp.file.Stat()
			if e != nil {
				return nil, e
			}
			if info.Size() != sp.size {
				if e = sp.file.Truncate(sp.size); e != nil {
					return nil, e
				}
			}
			if _, e = sp.file.Seek(sp.size, io.SeekStart); e != nil {
				return nil, e
			}
		}
	} else {
		if e = streamAtomic(root, "config.json", config); e != nil {
			return nil, e
		}
		for _, n := range projectionNames {
			f, e := root.OpenFile(n, os.O_CREATE|os.O_EXCL|os.O_RDWR, 0600)
			if e != nil {
				return nil, e
			}
			spools[n] = &streamSpool{file: f, hash: sha256.New()}
		}
		if e = projectionCheckpoint(root, &s, spools); e != nil {
			return nil, e
		}
	}
	diskBytes := func() int64 {
		n := baseDisk
		for _, sp := range spools {
			n += sp.size
		}
		return n
	}
	result := func(status string) *ProjectionResult {
		return &ProjectionResult{status, release, s.Nodes, s.Features, diskBytes(), false}
	}
	write := func(n string, raw []byte) error {
		if ctx.Err() != nil {
			return issue(408, "CANCELLED", "worker")
		}
		if diskBytes()+int64(len(raw)) > b.DiskBytes {
			return issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
		}
		sp := spools[n]
		count, e := sp.file.Write(raw)
		if e != nil {
			return e
		}
		if count != len(raw) {
			return io.ErrShortWrite
		}
		sp.hash.Write(raw)
		sp.size += int64(count)
		return nil
	}
	nodes := spools["node-coordinates.bin"]
	lookup := func(id int64) ([]float64, error) {
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		lo, hi := int64(0), s.Nodes
		var raw [24]byte
		for lo < hi {
			mid := lo + (hi-lo)/2
			if _, e := nodes.file.ReadAt(raw[:], mid*24); e != nil {
				return nil, e
			}
			if binary.BigEndian.Uint64(raw[:8]) < uint64(id) {
				lo = mid + 1
			} else {
				hi = mid
			}
		}
		if lo >= s.Nodes {
			return nil, issue(422, "OSM_MISSING_REFERENCE", "coordinate")
		}
		if _, e := nodes.file.ReadAt(raw[:], lo*24); e != nil {
			return nil, e
		}
		if binary.BigEndian.Uint64(raw[:8]) != uint64(id) {
			return nil, issue(422, "OSM_MISSING_REFERENCE", "coordinate")
		}
		return []float64{math.Float64frombits(binary.BigEndian.Uint64(raw[8:16])), math.Float64frombits(binary.BigEndian.Uint64(raw[16:]))}, nil
	}
	source, e := regularStreamFile(prepared, "source.osm.pbf", os.O_RDONLY)
	if e != nil {
		return nil, e
	}
	defer source.Close()
	sourceInfo, e := source.Stat()
	if e != nil {
		return nil, e
	}
	if s.Offset > sourceInfo.Size() {
		return nil, issue(409, "CHECKPOINT_MISMATCH", "offset")
	}
	if s.Phase == "features" && s.Nodes*8 != int64Size(prepared, "node.ids") {
		return nil, issue(409, "CHECKPOINT_CORRUPT", "nodes")
	}
	startBlocks := s.Blocks
	for {
		if _, e = source.Seek(s.Offset, io.SeekStart); e != nil {
			return nil, e
		}
		for s.Offset < sourceInfo.Size() {
			if ctx.Err() != nil {
				return nil, issue(408, "CANCELLED", "worker")
			}
			if notify != nil {
				notify(s.Phase, s.Blocks)
			}
			e = projectionBlock(ctx, source, &s, b, func(el OSMElement) error {
				if s.Phase == "coordinates" {
					if el.XMLName.Local != "node" {
						return nil
					}
					var raw [24]byte
					binary.BigEndian.PutUint64(raw[:8], uint64(el.ID))
					binary.BigEndian.PutUint64(raw[8:16], math.Float64bits(*el.Lon))
					binary.BigEndian.PutUint64(raw[16:], math.Float64bits(*el.Lat))
					if e := write("node-coordinates.bin", raw[:]); e != nil {
						return e
					}
					s.Nodes++
					return nil
				}
				if len(el.Tags) == 0 {
					return nil
				}
				f, e := projectOSMFeature(cfg, el, lookup)
				if e != nil {
					return e
				}
				raw, e := json.Marshal(f)
				if e != nil {
					return e
				}
				if e = write("features.ndjson", append(raw, '\n')); e != nil {
					return e
				}
				s.Features++
				return nil
			})
			if e != nil {
				return nil, e
			}
			if e = projectionCheckpoint(root, &s, spools); e != nil {
				return nil, e
			}
			if notify != nil {
				notify(s.Phase+"_checkpoint", s.Blocks)
			}
			if maxBlocks > 0 && s.Blocks-startBlocks >= maxBlocks {
				return result("paused"), nil
			}
		}
		if s.Offset != sourceInfo.Size() {
			return nil, malformedPBF()
		}
		if s.Phase == "features" {
			break
		}
		if s.Nodes*8 != int64Size(prepared, "node.ids") {
			return nil, issue(409, "PREPARATION_MISMATCH", "nodes")
		}
		s.Phase = "features"
		s.Offset = 0
		s.Expanded = 0
		if e = projectionCheckpoint(root, &s, spools); e != nil {
			return nil, e
		}
	}
	if notify != nil {
		notify("completion_verify", s.Blocks)
	}
	_, _, after, _, e := verifyProjectionInput(ctx, prepared)
	if e != nil {
		return nil, e
	}
	if pin != after {
		return nil, issue(409, "PREPARATION_MISMATCH", "input")
	}
	final, _ := json.Marshal(map[string]any{"schema_version": 1, "projection_version": PBFProjectionVersion, "release_id": release, "prepared_manifest_sha256": pin, "source_manifest_sha256": p.ManifestSHA, "source_sha256": p.Artifacts["source.osm.pbf"], "config_sha256": digest.Hex(config), "budget_sha256": p.BudgetSHA, "nodes": s.Nodes, "features": s.Features, "feature_order": "entity_type_then_numeric_id", "production_admitted": false, "database_staged": false, "geometry_policy": OSMTransformVersion, "artifacts": s.Files})
	if notify != nil {
		notify("publish", s.Blocks)
	}
	if ctx.Err() != nil {
		return nil, issue(408, "CANCELLED", "worker")
	}
	if complete {
		old, e := projectionRead(root, "projection.json")
		if e != nil || !bytes.Equal(old, final) {
			return nil, issue(409, "ARTIFACT_CONFLICT", "completion")
		}
	} else if e = streamAtomic(root, "projection.json", final); e != nil {
		return nil, e
	}
	if notify != nil {
		notify("completed", s.Blocks)
	}
	return result("projected"), nil
}

func int64Size(root *os.Root, name string) int64 {
	f, e := regularStreamFile(root, name, os.O_RDONLY)
	if e != nil {
		return -1
	}
	defer f.Close()
	s, e := f.Stat()
	if e != nil {
		return -1
	}
	return s.Size()
}
