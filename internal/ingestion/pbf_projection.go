package ingestion

import (
	"bytes"
	"context"
	"encoding/binary"
	"encoding/json"
	"errors"
	"io"
	"math"
	"os"
	"path/filepath"
	"strings"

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

// projection is one run of ProjectPBFStream over the files of its workspace.
type projection struct {
	ctx      context.Context
	budget   RegionalBudget
	config   []byte
	rules    OSMConfig
	input    preparedProjection
	prepared *os.Root
	base     int64 // bytes that the prepared bundle takes of the disk budget
	root     *os.Root
	state    projectionState
	spools   streamSpools
	notify   func(string, int64)
}

// ProjectPBFStream writes an inactive NDJSON projection in a SEPARATE owned
// output root. It never changes the prepared bundle or the bounded SQL store.
// A durable coordinate pass precedes a durable feature pass; resume verifies all
// committed prefixes before trimming scratch tails. maxBlocks is per invocation.
func ProjectPBFStream(ctx context.Context, prepared, output *os.Root, config []byte, release string, resume bool, maxBlocks int64, notify func(string, int64)) (*ProjectionResult, error) {
	rules, err := loadOSMConfig(config)
	if err != nil {
		return nil, err
	}
	if !ReleaseID.MatchString(release) || maxBlocks < 0 {
		return nil, issue(400, "INVALID_ARGUMENT", "command")
	}
	// Bound even the initial input verification by the retained regional policy.
	raw, err := projectionRead(prepared, "budget.json")
	if err != nil {
		return nil, err
	}
	budget, err := LoadRegionalBudget(raw)
	if err != nil {
		return nil, err
	}
	ctx, cancel := context.WithTimeout(ctx, timeDurationSeconds(budget.TimeoutSeconds))
	defer cancel()
	if notify == nil {
		notify = func(string, int64) {}
	}
	notify("input_verify", 0)
	input, budget, pin, base, err := verifyProjectionInput(ctx, prepared)
	if err != nil {
		return nil, err
	}
	if input.Release != release {
		return nil, issue(409, "PREPARATION_MISMATCH", "release")
	}
	if err = projectionOutside(prepared, output); err != nil {
		return nil, err
	}
	work, err := openStreamWorkspace(output, release, resume)
	if err != nil {
		return nil, err
	}
	defer work.close()
	p := &projection{ctx, budget, config, rules, input, prepared, base, work.root,
		projectionState{Key: digest.Hex([]byte(PBFProjectionVersion + ":" + release + ":" + pin + ":" + digest.Hex(config))), Phase: "coordinates", Files: map[string]streamFile{}},
		streamSpools{}, notify}
	defer p.spools.close()
	if resume {
		err = p.resume(work)
	} else {
		err = p.begin()
	}
	if err != nil {
		return nil, err
	}
	paused, err := p.run(maxBlocks)
	if err != nil {
		return nil, err
	}
	if paused {
		return p.result("paused"), nil
	}
	if err = p.publish(pin); err != nil {
		return nil, err
	}
	return p.result("projected"), nil
}

// projectionOutside keeps output outside the immutable prepared bundle, including path aliases.
func projectionOutside(prepared, output *os.Root) error {
	inside, err := filepath.EvalSymlinks(prepared.Name())
	if err != nil {
		return err
	}
	outside, err := filepath.EvalSymlinks(output.Name())
	if err != nil {
		return err
	}
	relative, err := filepath.Rel(inside, outside)
	if err != nil || relative != ".." && !strings.HasPrefix(relative, ".."+string(os.PathSeparator)) {
		return issue(409, "ARTIFACT_CONFLICT", "output_root")
	}
	return nil
}

func (p *projection) result(status string) *ProjectionResult {
	return &ProjectionResult{status, p.input.Release, p.state.Nodes, p.state.Features, p.base + p.spools.bytes(), false}
}

func (p *projection) checkpoint() error {
	return writeCheckpoint(p.root, &p.state, p.state.Files, p.spools)
}

func (p *projection) begin() error {
	if err := streamAtomic(p.root, "config.json", p.config); err != nil {
		return err
	}
	if err := p.spools.create(p.root, projectionNames); err != nil {
		return err
	}
	return p.checkpoint()
}

// resume verifies the checkpoint, the configuration and every committed prefix before it trims a tail.
func (p *projection) resume(work *streamWorkspace) error {
	p.notify("resume_verify", 0)
	if err := work.holdsOnly(12, append([]string{"worker.lock", "config.json", "checkpoint.json", "checkpoint.json.pending", "projection.json", "projection.json.pending"}, projectionNames...)...); err != nil {
		return err
	}
	raw, err := projectionRead(p.root, "checkpoint.json")
	if err != nil {
		return err
	}
	key := p.state.Key
	if !openCheckpoint(raw, &p.state) || p.state.Key != key || !p.stateWithin() {
		return issue(409, "CHECKPOINT_MISMATCH", "checkpoint")
	}
	if raw, err = projectionRead(p.root, "config.json"); err != nil {
		return err
	}
	if !bytes.Equal(raw, p.config) {
		return issue(409, "CHECKPOINT_CORRUPT", "config")
	}
	_, err = p.root.Lstat("projection.json")
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return err
	}
	if err = p.restoreSpools(err == nil); err != nil {
		return err
	}
	if p.state.Files["node-coordinates.bin"].Bytes != p.state.Nodes*24 || p.state.Phase == "coordinates" && (p.state.Features != 0 || p.state.Files["features.ndjson"].Bytes != 0) {
		return issue(409, "CHECKPOINT_CORRUPT", "counts")
	}
	return p.spools.dropTails()
}

func (p *projection) restoreSpools(complete bool) error {
	disk := p.base
	for _, name := range projectionNames {
		want, ok := p.state.Files[name]
		if !ok || want.Bytes < 0 || want.Bytes > p.budget.DiskBytes || !checksum.MatchString(want.SHA) {
			return issue(409, "CHECKPOINT_CORRUPT", "spool")
		}
		size, err := p.spools.restore(p.ctx, p.root, name, want, complete, "spool")
		if err != nil {
			return err
		}
		disk += size
	}
	if disk > p.budget.DiskBytes {
		return issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
	}
	return nil
}

// stateWithin says whether the counters could have been reached with this input and policy.
func (p *projection) stateWithin() bool {
	s := &p.state
	return len(s.Files) == len(projectionNames) && (s.Phase == "coordinates" || s.Phase == "features" && p.allNodes()) &&
		s.Offset >= 0 && s.Offset <= int64Size(p.prepared, "source.osm.pbf") && s.Expanded >= 0 && s.Expanded <= p.budget.ExpandedBytes &&
		s.Blocks >= 0 && s.Nodes >= 0 && s.Nodes <= p.input.Elements && s.Features >= 0 && s.Features <= p.input.Elements
}

// allNodes says whether the coordinate pass has written every node that the preparation indexed.
func (p *projection) allNodes() bool { return p.state.Nodes*8 == int64Size(p.prepared, "node.ids") }

// run does the coordinate pass, then the feature pass. True when maxBlocks stopped it.
func (p *projection) run(maxBlocks int64) (bool, error) {
	source, err := regularStreamFile(p.prepared, "source.osm.pbf", os.O_RDONLY)
	if err != nil {
		return false, err
	}
	defer source.Close()
	info, err := source.Stat()
	if err != nil {
		return false, err
	}
	if p.state.Offset > info.Size() {
		return false, issue(409, "CHECKPOINT_MISMATCH", "offset")
	}
	if p.state.Phase == "features" && !p.allNodes() {
		return false, issue(409, "CHECKPOINT_CORRUPT", "nodes")
	}
	var last int64
	if maxBlocks > 0 {
		last = p.state.Blocks + maxBlocks
	}
	for {
		if paused, err := p.pass(source, info.Size(), last); paused || err != nil {
			return paused, err
		}
		if p.state.Phase == "features" {
			return false, nil
		}
		if !p.allNodes() {
			return false, issue(409, "PREPARATION_MISMATCH", "nodes")
		}
		p.state.Phase, p.state.Offset, p.state.Expanded = "features", 0, 0
		if err = p.checkpoint(); err != nil {
			return false, err
		}
	}
}

// pass reads the source from the checkpoint to its end. True when it stopped at the block count last (0: no limit).
func (p *projection) pass(source *os.File, size, last int64) (bool, error) {
	if _, err := source.Seek(p.state.Offset, io.SeekStart); err != nil {
		return false, err
	}
	for p.state.Offset < size {
		if p.ctx.Err() != nil {
			return false, issue(408, "CANCELLED", "worker")
		}
		p.notify(p.state.Phase, p.state.Blocks)
		if err := p.block(source); err != nil {
			return false, err
		}
		if err := p.checkpoint(); err != nil {
			return false, err
		}
		p.notify(p.state.Phase+"_checkpoint", p.state.Blocks)
		if last > 0 && p.state.Blocks >= last {
			return true, nil
		}
	}
	if p.state.Offset != size {
		return false, malformedPBF()
	}
	return false, nil
}

// block reuses the owning decoder with the same regional wire/block budgets.
// Only one decoded block and one feature's coordinates live in memory.
func (p *projection) block(source io.Reader) error {
	blob, err := readPBFBlob(source, p.budget, math.MaxInt64, p.budget.ExpandedBytes-p.state.Expanded)
	if err != nil {
		return err
	}
	kind, visit := "OSMData", p.feature
	if p.state.Offset == 0 {
		kind = "OSMHeader"
	}
	if blob.kind != kind {
		return malformedPBF()
	}
	if p.state.Phase == "coordinates" {
		visit = p.coordinate
	}
	if p.state.Offset > 0 {
		if err = decodePBFPrimitive(p.ctx, blob.data, p.budget.BlockElements, p.budget.BlockElements*8, visit); err != nil {
			return err
		}
	}
	p.state.Offset += blob.wire
	p.state.Expanded += int64(len(blob.data))
	p.state.Blocks++
	return nil
}

func (p *projection) coordinate(el OSMElement) error {
	if el.XMLName.Local != "node" {
		return nil
	}
	var raw [24]byte
	binary.BigEndian.PutUint64(raw[:8], uint64(el.ID))
	binary.BigEndian.PutUint64(raw[8:16], math.Float64bits(*el.Lon))
	binary.BigEndian.PutUint64(raw[16:], math.Float64bits(*el.Lat))
	if err := p.write("node-coordinates.bin", raw[:]); err != nil {
		return err
	}
	p.state.Nodes++
	return nil
}

func (p *projection) feature(el OSMElement) error {
	if len(el.Tags) == 0 {
		return nil
	}
	f, err := projectOSMFeature(p.rules, el, p.lookup)
	if err != nil {
		return err
	}
	raw, err := json.Marshal(f)
	if err != nil {
		return err
	}
	if err = p.write("features.ndjson", append(raw, '\n')); err != nil {
		return err
	}
	p.state.Features++
	return nil
}

func (p *projection) write(name string, raw []byte) error {
	if p.ctx.Err() != nil {
		return issue(408, "CANCELLED", "worker")
	}
	if p.base+p.spools.bytes()+int64(len(raw)) > p.budget.DiskBytes {
		return issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
	}
	return p.spools[name].append(raw)
}

func (p *projection) lookup(id int64) ([]float64, error) {
	if p.ctx.Err() != nil {
		return nil, issue(408, "CANCELLED", "worker")
	}
	var raw [24]byte
	found, err := p.spools["node-coordinates.bin"].find(uint64(id), raw[:])
	if err != nil {
		return nil, err
	}
	if !found {
		return nil, issue(422, "OSM_MISSING_REFERENCE", "coordinate")
	}
	return []float64{math.Float64frombits(binary.BigEndian.Uint64(raw[8:16])), math.Float64frombits(binary.BigEndian.Uint64(raw[16:]))}, nil
}

// publish verifies the prepared input again and writes the completion document last.
func (p *projection) publish(pin string) error {
	p.notify("completion_verify", p.state.Blocks)
	_, _, after, _, err := verifyProjectionInput(p.ctx, p.prepared)
	if err != nil {
		return err
	}
	if pin != after {
		return issue(409, "PREPARATION_MISMATCH", "input")
	}
	final, _ := json.Marshal(map[string]any{"schema_version": 1, "projection_version": PBFProjectionVersion, "release_id": p.input.Release, "prepared_manifest_sha256": pin, "source_manifest_sha256": p.input.ManifestSHA, "source_sha256": p.input.Artifacts["source.osm.pbf"], "config_sha256": digest.Hex(p.config), "budget_sha256": p.input.BudgetSHA, "nodes": p.state.Nodes, "features": p.state.Features, "feature_order": "entity_type_then_numeric_id", "production_admitted": false, "database_staged": false, "geometry_policy": OSMTransformVersion, "artifacts": p.state.Files})
	p.notify("publish", p.state.Blocks)
	if p.ctx.Err() != nil {
		return issue(408, "CANCELLED", "worker")
	}
	if err = publishOnce(p.root, "projection.json", final); err != nil {
		return err
	}
	p.notify("completed", p.state.Blocks)
	return nil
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
