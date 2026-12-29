package ingestion

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"hash"
	"io"
	"math"
	"os"
	"syscall"
	"time"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

const PBFStreamVersion = "osm-pbf-disk-v1"
const streamReserve = 8 * ManifestLimit

// RegionalBudget is an explicit engineering policy, bounded independently of
// the small PostGIS adapter. It deliberately cannot authorize a national build.
type RegionalBudget struct {
	Version        string `json:"version"`
	SourceBytes    int64  `json:"source_bytes"`
	ExpandedBytes  int64  `json:"expanded_bytes"`
	DiskBytes      int64  `json:"disk_bytes"`
	BlobBytes      int    `json:"blob_bytes"`
	BlockElements  int    `json:"block_elements"`
	Elements       int64  `json:"elements"`
	References     int64  `json:"references"`
	TimeoutSeconds int    `json:"timeout_seconds"`
}

func LoadRegionalBudget(raw []byte) (RegionalBudget, error) {
	var b RegionalBudget
	if len(raw) > ManifestLimit || strict(raw) != nil {
		return b, issue(400, "INVALID_REGIONAL_BUDGET", "budget")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&b) != nil || b.Version != PBFStreamVersion || b.SourceBytes < 1 || b.SourceBytes > 128<<20 || b.ExpandedBytes < 1 || b.ExpandedBytes > 512<<20 || b.DiskBytes <= streamReserve || b.DiskBytes > 512<<20 || b.BlobBytes < 1 || b.BlobBytes > 8<<20 || b.BlockElements < 1 || b.BlockElements > 100000 || b.Elements < 1 || b.Elements > 2000000 || b.References < 1 || b.References > 8000000 || b.TimeoutSeconds < 1 || b.TimeoutSeconds > 300 {
		return b, issue(400, "INVALID_REGIONAL_BUDGET", "budget")
	}
	return b, nil
}

type streamFile struct {
	Bytes int64  `json:"bytes"`
	SHA   string `json:"sha256"`
}
type streamState struct {
	Key        string                `json:"key"`
	Offset     int64                 `json:"offset"`
	Expanded   int64                 `json:"expanded"`
	Blocks     int64                 `json:"blocks"`
	Elements   int64                 `json:"elements"`
	References int64                 `json:"references"`
	LastKind   int                   `json:"last_kind"`
	LastID     int64                 `json:"last_id"`
	Files      map[string]streamFile `json:"files"`
}
type streamSpool struct {
	file *os.File
	hash hash.Hash
	size int64
}

var streamNames = []string{"node.ids", "way.ids", "relation.ids", "references.bin"}
var streamDocuments = []string{"source-manifest.json", "budget.json"}

// StreamResult never represents staging, source admission or engine readiness.
type StreamResult struct {
	Status             string `json:"status"`
	Release            string `json:"release_id"`
	ProductionAdmitted bool   `json:"production_admitted"`
	SourceSHA          string `json:"source_sha256"`
	Elements           int64  `json:"elements"`
	References         int64  `json:"references"`
	Blocks             int64  `json:"blocks"`
	DiskBytes          int64  `json:"accounted_disk_bytes"`
}

// streamReader makes all streamed acquisition/hash passes cancelable without
// introducing background work or allocating the whole acquired object.
type streamReader struct {
	ctx context.Context
	r   io.Reader
}

func (r streamReader) Read(p []byte) (int, error) {
	if r.ctx.Err() != nil {
		return 0, issue(408, "CANCELLED", "worker")
	}
	return r.r.Read(p)
}
func streamCopy(ctx context.Context, out io.Writer, in io.Reader, limit int64) (int64, string, error) {
	h := sha256.New()
	n, err := io.CopyBuffer(io.MultiWriter(out, h), streamReader{ctx, io.LimitReader(in, limit+1)}, make([]byte, 64<<10))
	if n > limit {
		return n, "", issue(413, "REGIONAL_BUDGET_EXCEEDED", "bytes")
	}
	if err != nil {
		return n, "", err
	}
	return n, hex.EncodeToString(h.Sum(nil)), nil
}

// Only content-addressed acquired objects and explicitly verified immediate
// parents are opened. Original/derived source documents stay byte-exact.
func streamSource(ctx context.Context, root *os.Root, raw []byte, budget RegionalBudget) (Manifest, *os.File, error) {
	if len(raw) > ManifestLimit || strict(raw) != nil {
		return Manifest{}, nil, issue(400, "INVALID_MANIFEST", "manifest")
	}
	var fields map[string]json.RawMessage
	if json.Unmarshal(raw, &fields) != nil {
		return Manifest{}, nil, issue(400, "INVALID_MANIFEST", "manifest")
	}
	var kind, parent string
	_ = json.Unmarshal(fields["record_kind"], &kind)
	normalized := raw
	if kind == "derived" {
		if json.Unmarshal(fields["parent_sha256"], &parent) != nil || !checksum.MatchString(parent) || !bytes.Equal(fields["original_object_uri"], []byte("null")) {
			return Manifest{}, nil, issue(400, "INVALID_MANIFEST", "parent_sha256")
		}
		fields["record_kind"] = json.RawMessage(`"original"`)
		fields["original_object_uri"] = fields["derived_object_uri"]
		normalized, _ = json.Marshal(fields)
	}
	m, err := LoadManifest(normalized)
	if err != nil {
		return m, nil, err
	}
	if m.CRS != "EPSG:4326" {
		return m, nil, issue(422, "CRS_UNRESOLVED", "osm.crs")
	}
	if m.Bytes > budget.SourceBytes {
		return m, nil, issue(413, "REGIONAL_BUDGET_EXCEEDED", "source_bytes")
	}
	if parent != "" {
		if parent == m.SHA256 {
			return m, nil, issue(400, "INVALID_MANIFEST", "parent_sha256")
		}
		p, e := regularStreamFile(root, "data/originals/sha256/"+parent[:2]+"/"+parent+"/original", os.O_RDONLY)
		if e != nil {
			return m, nil, issue(400, "PBF_PARENT_UNAVAILABLE", "parent_sha256")
		}
		_, sha, e := streamCopy(ctx, io.Discard, p, budget.SourceBytes)
		_ = p.Close()
		if e != nil {
			return m, nil, e
		}
		if sha != parent {
			return m, nil, issue(400, "HASH_MISMATCH", "parent_sha256")
		}
	}
	f, err := regularStreamFile(root, m.OriginalURI, os.O_RDONLY)
	if err != nil {
		return m, nil, issue(400, "OBJECT_UNAVAILABLE", "source")
	}
	info, err := f.Stat()
	if err != nil || info.Size() != m.Bytes {
		f.Close()
		return m, nil, issue(400, "HASH_MISMATCH", "source_bytes")
	}
	if parent != "" {
		m.RecordKind = "derived"
		m.OriginalURI = ""
	}
	return m, f, nil
}

func regularStreamFile(root *os.Root, name string, flags int) (*os.File, error) {
	info, err := root.Lstat(name)
	if err != nil || !info.Mode().IsRegular() {
		return nil, issue(409, "ARTIFACT_CONFLICT", "file")
	}
	f, err := root.OpenFile(name, flags, 0600)
	if err != nil {
		return nil, err
	}
	after, e := f.Stat()
	if e != nil || !os.SameFile(info, after) {
		f.Close()
		return nil, issue(409, "ARTIFACT_CONFLICT", "file")
	}
	return f, nil
}

func streamAtomic(root *os.Root, name string, raw []byte) error {
	if len(raw) > ManifestLimit {
		return issue(413, "REGIONAL_BUDGET_EXCEEDED", "control_bytes")
	}
	// The only replaceable files are these worker-owned control temporaries.
	pending := name + ".pending"
	if _, e := root.Lstat(pending); e == nil {
		f, e := regularStreamFile(root, pending, os.O_RDONLY)
		if e != nil {
			return e
		}
		info, _ := f.Stat()
		f.Close()
		if info.Size() > ManifestLimit {
			return issue(409, "CHECKPOINT_CORRUPT", "pending")
		}
		if e = root.Remove(pending); e != nil {
			return e
		}
	} else if !errors.Is(e, os.ErrNotExist) {
		return e
	}
	f, err := root.OpenFile(pending, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	_, err = f.Write(raw)
	if err == nil {
		err = f.Sync()
	}
	ce := f.Close()
	if err != nil {
		return err
	}
	if ce != nil {
		return ce
	}
	if err = root.Rename(pending, name); err != nil {
		return err
	}
	d, err := root.Open(".")
	if err != nil {
		return err
	}
	defer d.Close()
	return d.Sync()
}

// preparation is one run of PreparePBFStream over the files of its workspace.
type preparation struct {
	ctx       context.Context
	budget    RegionalBudget
	source    Manifest
	documents map[string][]byte // source manifest and budget, kept beside the snapshot byte for byte
	root      *os.Root
	state     streamState
	spools    streamSpools
	notify    func(string, int64)
}

// PreparePBFStream snapshots to disk, checks sorted type/ID indices and keeps
// pending references on disk. Memory depends on one policy-bounded PBF block,
// never on total node/way/reference count. maxBlocks pauses only after fsync.
// notify receives only finite stages/counts; it cannot add private content.
func PreparePBFStream(ctx context.Context, acquisition, output *os.Root, manifest, budgetRaw []byte, release string, resume bool, maxBlocks int64, notify func(string, int64)) (*StreamResult, error) {
	budget, err := LoadRegionalBudget(budgetRaw)
	if err != nil {
		return nil, err
	}
	if !ReleaseID.MatchString(release) || maxBlocks < 0 {
		return nil, issue(400, "INVALID_ARGUMENT", "command")
	}
	ctx, cancel := context.WithTimeout(ctx, timeDurationSeconds(budget.TimeoutSeconds))
	defer cancel()
	source, input, err := streamSource(ctx, acquisition, manifest, budget)
	if err != nil {
		return nil, err
	}
	defer input.Close()
	work, err := openStreamWorkspace(output, release, resume)
	if err != nil {
		return nil, err
	}
	defer work.close()
	if notify == nil {
		notify = func(string, int64) {}
	}
	p := &preparation{ctx, budget, source, map[string][]byte{"source-manifest.json": manifest, "budget.json": budgetRaw}, work.root,
		streamState{Key: digest.Hex([]byte(PBFStreamVersion + ":" + release + ":" + digest.Hex(manifest) + ":" + digest.Hex(budgetRaw))), Files: map[string]streamFile{}},
		streamSpools{}, notify}
	defer p.spools.close()
	if resume {
		err = p.resume(work, input)
	} else {
		err = p.begin(input)
	}
	if err != nil {
		return nil, err
	}
	if !p.state.countsAgree() {
		return nil, issue(409, "CHECKPOINT_CORRUPT", "counts")
	}
	notify("snapshot", p.state.Blocks)
	snapshot, err := regularStreamFile(p.root, "source.osm.pbf", os.O_RDONLY)
	if err != nil {
		return nil, err
	}
	defer snapshot.Close()
	paused, err := p.decode(snapshot, maxBlocks)
	if err != nil {
		return nil, err
	}
	if paused {
		return p.result("paused", release), nil
	}
	if p.state.Blocks < 2 || p.state.Elements == 0 {
		return nil, issue(400, "EMPTY_OSM", "pbf")
	}
	notify("references", p.state.Blocks)
	if err = p.checkReferences(); err != nil {
		return nil, err
	}
	// Rehash the pinned snapshot at completion, detecting changes during parsing.
	if _, err = snapshot.Seek(0, io.SeekStart); err != nil {
		return nil, err
	}
	if err = p.isSource(snapshot, io.Discard, "snapshot"); err != nil {
		return nil, err
	}
	if err = publishOnce(p.root, "build-inputs.json", p.buildInputs(release)); err != nil {
		return nil, err
	}
	notify("completed", p.state.Blocks)
	return p.result("prepared", release), nil
}

func (p *preparation) result(status, release string) *StreamResult {
	return &StreamResult{status, release, false, p.source.SHA256, p.state.Elements, p.state.References, p.state.Blocks, p.diskBytes()}
}

func (p *preparation) diskBytes() int64 { return p.source.Bytes + streamReserve + p.spools.bytes() }

func (p *preparation) checkpoint() error {
	return writeCheckpoint(p.root, &p.state, p.state.Files, p.spools)
}

// isSource copies r to out and refuses it unless it is the acquired source.
func (p *preparation) isSource(r io.Reader, out io.Writer, detail string) error {
	n, sha, err := streamCopy(p.ctx, out, r, p.budget.SourceBytes)
	if err != nil {
		return err
	}
	if n != p.source.Bytes || sha != p.source.SHA256 {
		return issue(400, "HASH_MISMATCH", detail)
	}
	return nil
}

// begin takes the snapshot and creates the control documents, the spools and the first checkpoint.
func (p *preparation) begin(input io.Reader) error {
	if p.source.Bytes+streamReserve > p.budget.DiskBytes {
		return issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
	}
	f, err := p.root.OpenFile("source.osm.pbf", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	copied := p.isSource(input, f, "source")
	synced := f.Sync()
	closed := f.Close()
	for _, err = range []error{copied, synced, closed} {
		if err != nil {
			return err
		}
	}
	for _, name := range streamDocuments {
		if err = streamAtomic(p.root, name, p.documents[name]); err != nil {
			return err
		}
	}
	if err = p.spools.create(p.root, streamNames); err != nil {
		return err
	}
	return p.checkpoint()
}

// resume verifies all identity and prefix hashes before changing any scratch file.
func (p *preparation) resume(work *streamWorkspace, input io.Reader) error {
	if err := work.holdsOnly(16, append([]string{"worker.lock", "source.osm.pbf", "source-manifest.json", "budget.json", "checkpoint.json", "checkpoint.json.pending", "build-inputs.json", "build-inputs.json.pending"}, streamNames...)...); err != nil {
		return err
	}
	if err := p.isSource(input, io.Discard, "source"); err != nil {
		return err
	}
	if err := p.loadCheckpoint(); err != nil {
		return err
	}
	if err := p.checkSnapshot(); err != nil {
		return err
	}
	_, err := p.root.Lstat("build-inputs.json")
	complete := err == nil
	disk := p.source.Bytes + streamReserve
	for _, name := range streamNames {
		want, ok := p.state.Files[name]
		if !ok || want.Bytes < 0 || !checksum.MatchString(want.SHA) {
			return issue(409, "CHECKPOINT_CORRUPT", "spool")
		}
		size, err := p.spools.restore(p.ctx, p.root, name, want, complete, "completed_spool")
		if err != nil {
			return err
		}
		disk += size
	}
	if disk > p.budget.DiskBytes {
		return issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
	}
	return p.spools.dropTails()
}

func (p *preparation) loadCheckpoint() error {
	f, err := regularStreamFile(p.root, "checkpoint.json", os.O_RDONLY)
	if err != nil {
		return issue(409, "CHECKPOINT_UNAVAILABLE", "checkpoint")
	}
	raw, err := bounded(f, ManifestLimit)
	f.Close()
	if err != nil {
		return err
	}
	key := p.state.Key
	if !openCheckpoint(raw, &p.state) || p.state.Key != key || !p.state.within(p.source, p.budget) {
		return issue(409, "CHECKPOINT_MISMATCH", "checkpoint")
	}
	return nil
}

// within says whether the counters could have been reached with this source and policy.
func (s *streamState) within(source Manifest, budget RegionalBudget) bool {
	return len(s.Files) == len(streamNames) && s.Offset >= 0 && s.Offset <= source.Bytes && s.Blocks >= 0 &&
		s.Elements >= 0 && s.Elements <= budget.Elements && s.References >= 0 && s.References <= budget.References &&
		s.Expanded >= 0 && s.Expanded <= budget.ExpandedBytes && s.LastKind >= 0 && s.LastKind <= 3 && s.LastID >= 0
}

func (s *streamState) countsAgree() bool {
	return s.Files["node.ids"].Bytes+s.Files["way.ids"].Bytes+s.Files["relation.ids"].Bytes == s.Elements*8 && s.Files["references.bin"].Bytes == s.References*9
}

// artifacts are the hashes of the files that never change after the first checkpoint.
func (p *preparation) artifacts() map[string]string {
	known := map[string]string{"source.osm.pbf": p.source.SHA256}
	for name, raw := range p.documents {
		known[name] = digest.Hex(raw)
	}
	return known
}

func (p *preparation) checkSnapshot() error {
	known := p.artifacts()
	for _, name := range append([]string{"source.osm.pbf"}, streamDocuments...) {
		f, err := regularStreamFile(p.root, name, os.O_RDONLY)
		if err != nil {
			return err
		}
		_, sha, err := streamCopy(p.ctx, io.Discard, f, p.budget.SourceBytes+ManifestLimit)
		f.Close()
		if err != nil {
			return err
		}
		if sha != known[name] {
			return issue(409, "CHECKPOINT_CORRUPT", "snapshot")
		}
	}
	return nil
}

// decode indexes the blocks after the checkpoint, each followed by a checkpoint. True when maxBlocks stopped it.
func (p *preparation) decode(snapshot *os.File, maxBlocks int64) (bool, error) {
	if _, err := snapshot.Seek(p.state.Offset, io.SeekStart); err != nil {
		return false, err
	}
	for start := p.state.Blocks; p.state.Offset < p.source.Bytes; {
		p.notify("decode", p.state.Blocks)
		if p.ctx.Err() != nil {
			return false, issue(408, "CANCELLED", "worker")
		}
		blob, err := readPBFBlob(snapshot, p.budget, p.source.Bytes-p.state.Offset, p.budget.ExpandedBytes-p.state.Expanded)
		if err != nil {
			return false, err
		}
		p.state.Expanded += int64(len(blob.data))
		if err = p.block(blob); err != nil {
			return false, err
		}
		p.state.Offset += blob.wire
		p.state.Blocks++
		if err = p.checkpoint(); err != nil {
			return false, err
		}
		p.notify("checkpoint", p.state.Blocks)
		if maxBlocks > 0 && p.state.Blocks-start >= maxBlocks {
			return true, nil
		}
	}
	return false, nil
}

func (p *preparation) block(blob pbfBlob) error {
	if p.state.Blocks == 0 {
		return checkPBFHeader(blob)
	}
	if blob.kind != "OSMData" {
		return malformedPBF()
	}
	count := 0
	return decodePBFPrimitive(p.ctx, blob.data, p.budget.BlockElements, p.budget.BlockElements*8, func(el OSMElement) error {
		if count++; count > p.budget.BlockElements {
			return issue(413, "REGIONAL_BUDGET_EXCEEDED", "block_elements")
		}
		return p.element(el)
	})
}

func checkPBFHeader(blob pbfBlob) error {
	head := &pb.HeaderBlock{}
	if blob.kind != "OSMHeader" || proto.Unmarshal(blob.data, head) != nil {
		return malformedPBF()
	}
	schema := false
	for _, feature := range head.RequiredFeatures {
		switch feature {
		case "OsmSchema-V0.6":
			schema = true
		case "DenseNodes":
		default:
			return issue(422, "PBF_FEATURE_DISABLED", "pbf.required_features")
		}
	}
	if !schema {
		return malformedPBF()
	}
	return nil
}

// elementKind is 1 for a node, 2 for a way, 3 for a relation: the order in the file and in streamNames.
func elementKind(name string) int {
	switch name {
	case "node":
		return 1
	case "way":
		return 2
	case "relation":
		return 3
	}
	return 0
}

// element checks one element and appends its ID and its references to the spools.
func (p *preparation) element(el OSMElement) error {
	kind := elementKind(el.XMLName.Local)
	if err := p.state.accepts(el, kind); err != nil {
		return err
	}
	refs := int64(len(el.Nodes) + len(el.Members))
	if p.state.Elements+1 > p.budget.Elements || p.state.References+refs > p.budget.References {
		return issue(413, "REGIONAL_BUDGET_EXCEEDED", "elements_references")
	}
	if p.diskBytes()+8+refs*9 > p.budget.DiskBytes {
		return issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
	}
	var id [8]byte
	binary.BigEndian.PutUint64(id[:], uint64(el.ID))
	if err := p.spools[streamNames[kind-1]].append(id[:]); err != nil {
		return err
	}
	for _, ref := range el.Nodes {
		if err := p.reference(1, ref.Ref); err != nil {
			return err
		}
	}
	for _, ref := range el.Members {
		if err := p.reference(elementKind(ref.Type), ref.Ref); err != nil {
			return err
		}
	}
	p.state.LastKind, p.state.LastID = kind, el.ID
	p.state.Elements++
	p.state.References += refs
	return nil
}

// accepts checks what the element says of itself and that it comes after the one before.
func (s *streamState) accepts(el OSMElement, kind int) error {
	if el.ID <= 0 || kind == 0 || el.Visible != "" {
		return issue(400, "INVALID_OSM_ELEMENT", "element")
	}
	if kind < s.LastKind || kind == s.LastKind && el.ID <= s.LastID {
		return issue(422, "OSM_SORT_ORDER_REQUIRED", "element")
	}
	if err := checkStreamTags(el); err != nil {
		return err
	}
	if kind == 1 && (el.Lat == nil || el.Lon == nil || math.IsNaN(*el.Lat) || math.IsNaN(*el.Lon) || math.Abs(*el.Lat) > 90 || math.Abs(*el.Lon) > 180) {
		return issue(422, "INVALID_COORDINATE", "element")
	}
	if kind == 2 && len(el.Nodes) < 2 || kind == 3 && len(el.Members) == 0 {
		return issue(400, "INVALID_OSM_ELEMENT", "element")
	}
	return nil
}

func checkStreamTags(el OSMElement) error {
	if len(el.Tags) > 128 {
		return issue(422, "TOO_COMPLEX", "osm.tags")
	}
	seen := map[string]bool{}
	for _, tag := range el.Tags {
		if tag.Key == "" || len(tag.Key) > 256 || len(tag.Value) > 4096 || seen[tag.Key] {
			return issue(400, "INVALID_OSM_TAG", "element")
		}
		seen[tag.Key] = true
	}
	return nil
}

func (p *preparation) reference(kind int, id int64) error {
	if kind == 0 || id <= 0 {
		return issue(400, "INVALID_OSM_MEMBER", "reference")
	}
	var raw [9]byte
	raw[0] = byte(kind)
	binary.BigEndian.PutUint64(raw[1:], uint64(id))
	return p.spools["references.bin"].append(raw[:])
}

// checkReferences looks every reference up in the sorted IDs of its kind.
func (p *preparation) checkReferences() error {
	refs := p.spools["references.bin"].file
	if _, err := refs.Seek(0, io.SeekStart); err != nil {
		return err
	}
	var ref [9]byte
	var record [8]byte
	for i := int64(0); i < p.state.References; i++ {
		if p.ctx.Err() != nil {
			return issue(408, "CANCELLED", "worker")
		}
		if _, err := io.ReadFull(refs, ref[:]); err != nil {
			return err
		}
		kind := int(ref[0])
		if kind < 1 || kind > 3 {
			return issue(409, "CHECKPOINT_CORRUPT", "reference")
		}
		found, err := p.spools[streamNames[kind-1]].find(binary.BigEndian.Uint64(ref[1:]), record[:])
		if err != nil {
			return err
		}
		if !found {
			return issue(422, "OSM_MISSING_REFERENCE", "reference")
		}
	}
	return nil
}

func (p *preparation) buildInputs(release string) []byte {
	artifacts := p.artifacts()
	manifest, budget := artifacts["source-manifest.json"], artifacts["budget.json"]
	for name, f := range p.state.Files {
		artifacts[name] = f.SHA
	}
	raw, _ := json.Marshal(map[string]any{"schema_version": 1, "release_id": release, "preparation_version": PBFStreamVersion, "source_manifest_sha256": manifest, "source": json.RawMessage(p.documents["source-manifest.json"]), "budget_sha256": budget, "production_admitted": false, "reference_complete": true, "elements": p.state.Elements, "references": p.state.References, "input_roles": map[string]string{"graph": "source.osm.pbf", "basemap": "source.osm.pbf", "native_search_import": "source.osm.pbf"}, "artifacts_sha256": artifacts, "owned_feature_projection": "not_generated", "engine_compatibility": "not_verified"})
	return raw
}

// Named conversion avoids policy arithmetic at call sites.
func timeDurationSeconds(seconds int) time.Duration { return time.Duration(seconds) * time.Second }

// SafeStreamCause deliberately excludes arbitrary filesystem/protobuf errors.
func SafeStreamCause(err error) (string, string) {
	var i *Issue
	if errors.As(err, &i) {
		switch i.Status {
		case 408:
			return "canceled", i.Code
		case 413:
			return "budget", i.Code
		case 409:
			return "conflict", i.Code
		default:
			return "invalid_input", i.Code
		}
	}
	if errors.Is(err, syscall.ENOSPC) {
		return "disk_full", "ARTIFACT_UNAVAILABLE"
	}
	if errors.Is(err, context.Canceled) || errors.Is(err, context.DeadlineExceeded) {
		return "canceled", "CANCELLED"
	}
	return "dependency_unavailable", "ARTIFACT_UNAVAILABLE"
}
