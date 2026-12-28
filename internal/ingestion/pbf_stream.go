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

func streamCheckpoint(root *os.Root, state *streamState, spools map[string]*streamSpool) error {
	for name, s := range spools {
		if e := s.file.Sync(); e != nil {
			return e
		}
		state.Files[name] = streamFile{s.size, hex.EncodeToString(s.hash.Sum(nil))}
	}
	raw, _ := json.Marshal(state)
	envelope, _ := json.Marshal(struct {
		State json.RawMessage `json:"state"`
		SHA   string          `json:"sha256"`
	}{raw, digest.Hex(raw)})
	return streamAtomic(root, "checkpoint.json", envelope)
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
	key := digest.Hex([]byte(PBFStreamVersion + ":" + release + ":" + digest.Hex(manifest) + ":" + digest.Hex(budgetRaw)))
	if !resume {
		if err = output.Mkdir(release, 0700); err != nil {
			return nil, issue(409, "ARTIFACT_CONFLICT", "bundle")
		}
	}
	info, err := output.Lstat(release)
	if err != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
		return nil, issue(409, "ARTIFACT_CONFLICT", "bundle")
	}
	root, err := output.OpenRoot(release)
	if err != nil {
		return nil, err
	}
	defer root.Close()
	// No wait or stale-lock deletion: the kernel releases ownership on process death.
	lock, err := root.OpenFile("worker.lock", os.O_CREATE|os.O_EXCL|os.O_RDWR, 0600)
	if errors.Is(err, os.ErrExist) {
		lock, err = regularStreamFile(root, "worker.lock", os.O_RDWR)
	}
	if err != nil {
		return nil, err
	}
	defer lock.Close()
	if syscall.Flock(int(lock.Fd()), syscall.LOCK_EX|syscall.LOCK_NB) != nil {
		return nil, issue(409, "WORKER_BUSY", "worker")
	}
	defer syscall.Flock(int(lock.Fd()), syscall.LOCK_UN)
	if resume {
		d, e := root.Open(".")
		if e != nil {
			return nil, e
		}
		entries, e := d.ReadDir(16)
		d.Close()
		if e != nil && e != io.EOF {
			return nil, e
		}
		allowed := map[string]bool{"worker.lock": true, "source.osm.pbf": true, "source-manifest.json": true, "budget.json": true, "checkpoint.json": true, "checkpoint.json.pending": true, "build-inputs.json": true, "build-inputs.json.pending": true}
		for _, n := range streamNames {
			allowed[n] = true
		}
		if len(entries) >= 16 {
			return nil, issue(409, "ARTIFACT_CONFLICT", "workspace")
		}
		for _, entry := range entries {
			if !allowed[entry.Name()] || !entry.Type().IsRegular() {
				return nil, issue(409, "ARTIFACT_CONFLICT", "workspace")
			}
		}
	}
	state := streamState{Key: key, Files: map[string]streamFile{}}
	spools := map[string]*streamSpool{}
	defer func() {
		for _, s := range spools {
			s.file.Close()
		}
	}()
	if !resume {
		if source.Bytes+streamReserve > budget.DiskBytes {
			return nil, issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
		}
		f, e := root.OpenFile("source.osm.pbf", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			return nil, e
		}
		n, sha, e := streamCopy(ctx, f, input, budget.SourceBytes)
		if e == nil {
			e = f.Sync()
		}
		ce := f.Close()
		if e != nil {
			return nil, e
		}
		if ce != nil {
			return nil, ce
		}
		if n != source.Bytes || sha != source.SHA256 {
			return nil, issue(400, "HASH_MISMATCH", "source")
		}
		for name, raw := range map[string][]byte{"source-manifest.json": manifest, "budget.json": budgetRaw} {
			if e = streamAtomic(root, name, raw); e != nil {
				return nil, e
			}
		}
		for _, name := range streamNames {
			f, e := root.OpenFile(name, os.O_CREATE|os.O_EXCL|os.O_RDWR, 0600)
			if e != nil {
				return nil, e
			}
			spools[name] = &streamSpool{file: f, hash: sha256.New()}
		}
		if err = streamCheckpoint(root, &state, spools); err != nil {
			return nil, err
		}
	} else {
		// Verify all identity and prefix hashes before changing any scratch file.
		n, sha, e := streamCopy(ctx, io.Discard, input, budget.SourceBytes)
		if e != nil {
			return nil, e
		}
		if n != source.Bytes || sha != source.SHA256 {
			return nil, issue(400, "HASH_MISMATCH", "source")
		}
		f, e := regularStreamFile(root, "checkpoint.json", os.O_RDONLY)
		if e != nil {
			return nil, issue(409, "CHECKPOINT_UNAVAILABLE", "checkpoint")
		}
		raw, e := bounded(f, ManifestLimit)
		f.Close()
		if e != nil {
			return nil, e
		}
		var env struct {
			State json.RawMessage `json:"state"`
			SHA   string          `json:"sha256"`
		}
		if strict(raw) != nil || json.Unmarshal(raw, &env) != nil || digest.Hex(env.State) != env.SHA || json.Unmarshal(env.State, &state) != nil || state.Key != key || len(state.Files) != len(streamNames) || state.Offset < 0 || state.Offset > source.Bytes || state.Blocks < 0 || state.Elements < 0 || state.Elements > budget.Elements || state.References < 0 || state.References > budget.References || state.Expanded < 0 || state.Expanded > budget.ExpandedBytes || state.LastKind < 0 || state.LastKind > 3 || state.LastID < 0 {
			return nil, issue(409, "CHECKPOINT_MISMATCH", "checkpoint")
		}
		for name, expected := range map[string]string{"source-manifest.json": digest.Hex(manifest), "budget.json": digest.Hex(budgetRaw), "source.osm.pbf": source.SHA256} {
			f, e := regularStreamFile(root, name, os.O_RDONLY)
			if e != nil {
				return nil, e
			}
			_, sha, e := streamCopy(ctx, io.Discard, f, budget.SourceBytes+ManifestLimit)
			f.Close()
			if e != nil {
				return nil, e
			}
			if sha != expected {
				return nil, issue(409, "CHECKPOINT_CORRUPT", "snapshot")
			}
		}
		var disk int64 = source.Bytes + streamReserve
		for _, name := range streamNames {
			expected, ok := state.Files[name]
			if !ok || expected.Bytes < 0 || !checksum.MatchString(expected.SHA) {
				return nil, issue(409, "CHECKPOINT_CORRUPT", "spool")
			}
			f, e := regularStreamFile(root, name, os.O_RDWR)
			if e != nil {
				return nil, e
			}
			s := &streamSpool{file: f, hash: sha256.New()}
			spools[name] = s
			info, e := f.Stat()
			if e != nil || info.Size() < expected.Bytes {
				return nil, issue(409, "CHECKPOINT_CORRUPT", "spool")
			}
			if _, e := root.Lstat("build-inputs.json"); e == nil && info.Size() != expected.Bytes {
				return nil, issue(409, "CHECKPOINT_CORRUPT", "completed_spool")
			}
			disk += info.Size()
			n, e := io.CopyBuffer(s.hash, streamReader{ctx, io.LimitReader(f, expected.Bytes)}, make([]byte, 64<<10))
			if e != nil {
				return nil, e
			}
			if n != expected.Bytes || hex.EncodeToString(s.hash.Sum(nil)) != expected.SHA {
				return nil, issue(409, "CHECKPOINT_CORRUPT", "spool")
			}
			s.size = n
		}
		if disk > budget.DiskBytes {
			return nil, issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
		}
		for _, s := range spools {
			info, e := s.file.Stat()
			if e != nil {
				return nil, e
			}
			if info.Size() != s.size {
				if err = s.file.Truncate(s.size); err != nil {
					return nil, err
				}
			}
			if _, err = s.file.Seek(s.size, io.SeekStart); err != nil {
				return nil, err
			}
		}
	}
	diskBytes := func() int64 {
		n := source.Bytes + streamReserve
		for _, s := range spools {
			n += s.size
		}
		return n
	}
	result := func(status string) *StreamResult {
		return &StreamResult{status, release, false, source.SHA256, state.Elements, state.References, state.Blocks, diskBytes()}
	}
	if state.Files["node.ids"].Bytes+state.Files["way.ids"].Bytes+state.Files["relation.ids"].Bytes != state.Elements*8 || state.Files["references.bin"].Bytes != state.References*9 {
		return nil, issue(409, "CHECKPOINT_CORRUPT", "counts")
	}
	if notify != nil {
		notify("snapshot", state.Blocks)
	}
	snapshot, err := regularStreamFile(root, "source.osm.pbf", os.O_RDONLY)
	if err != nil {
		return nil, err
	}
	defer snapshot.Close()
	if _, err = snapshot.Seek(state.Offset, io.SeekStart); err != nil {
		return nil, err
	}
	startBlocks := state.Blocks
	for state.Offset < source.Bytes {
		if notify != nil {
			notify("decode", state.Blocks)
		}
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		var size uint32
		if binary.Read(snapshot, binary.BigEndian, &size) != nil || size == 0 || size >= 65536 {
			return nil, malformedPBF()
		}
		hraw := make([]byte, int(size))
		if _, err = io.ReadFull(snapshot, hraw); err != nil {
			return nil, malformedPBF()
		}
		h := &pb.BlobHeader{}
		if proto.Unmarshal(hraw, h) != nil || h.GetDatasize() <= 0 || int64(h.GetDatasize()) > source.Bytes-state.Offset-int64(size)-4 {
			return nil, malformedPBF()
		}
		if int64(h.GetDatasize()) > int64(budget.BlobBytes) {
			return nil, issue(413, "REGIONAL_BUDGET_EXCEEDED", "blob_bytes")
		}
		braw := make([]byte, int(h.GetDatasize()))
		if _, err = io.ReadFull(snapshot, braw); err != nil {
			return nil, malformedPBF()
		}
		blob := &pb.Blob{}
		if proto.Unmarshal(braw, blob) != nil {
			return nil, malformedPBF()
		}
		remaining := min(int64(budget.BlobBytes), budget.ExpandedBytes-state.Expanded)
		data, e := pbfData(blob, int(remaining))
		if e != nil {
			return nil, e
		}
		state.Expanded += int64(len(data))
		if state.Blocks == 0 {
			if h.GetType() != "OSMHeader" {
				return nil, malformedPBF()
			}
			block := &pb.HeaderBlock{}
			if proto.Unmarshal(data, block) != nil {
				return nil, malformedPBF()
			}
			schema := false
			for _, feature := range block.RequiredFeatures {
				switch feature {
				case "OsmSchema-V0.6":
					schema = true
				case "DenseNodes":
				default:
					return nil, issue(422, "PBF_FEATURE_DISABLED", "pbf.required_features")
				}
			}
			if !schema {
				return nil, malformedPBF()
			}
		} else {
			if h.GetType() != "OSMData" {
				return nil, malformedPBF()
			}
			blockCount := 0
			err = decodePBFPrimitive(ctx, data, budget.BlockElements, budget.BlockElements*8, func(el OSMElement) error {
				blockCount++
				if blockCount > budget.BlockElements {
					return issue(413, "REGIONAL_BUDGET_EXCEEDED", "block_elements")
				}
				kind := 0
				switch el.XMLName.Local {
				case "node":
					kind = 1
				case "way":
					kind = 2
				case "relation":
					kind = 3
				}
				if el.ID <= 0 || kind == 0 || el.Visible != "" {
					return issue(400, "INVALID_OSM_ELEMENT", "element")
				}
				if kind < state.LastKind || kind == state.LastKind && el.ID <= state.LastID {
					return issue(422, "OSM_SORT_ORDER_REQUIRED", "element")
				}
				if len(el.Tags) > 128 {
					return issue(422, "TOO_COMPLEX", "osm.tags")
				}
				tags := map[string]bool{}
				for _, tag := range el.Tags {
					if tag.Key == "" || len(tag.Key) > 256 || len(tag.Value) > 4096 || tags[tag.Key] {
						return issue(400, "INVALID_OSM_TAG", "element")
					}
					tags[tag.Key] = true
				}
				if kind == 1 && (el.Lat == nil || el.Lon == nil || math.IsNaN(*el.Lat) || math.IsNaN(*el.Lon) || math.Abs(*el.Lat) > 90 || math.Abs(*el.Lon) > 180) {
					return issue(422, "INVALID_COORDINATE", "element")
				}
				if kind == 2 && len(el.Nodes) < 2 || kind == 3 && len(el.Members) == 0 {
					return issue(400, "INVALID_OSM_ELEMENT", "element")
				}
				refs := len(el.Nodes) + len(el.Members)
				if state.Elements+1 > budget.Elements || state.References+int64(refs) > budget.References {
					return issue(413, "REGIONAL_BUDGET_EXCEEDED", "elements_references")
				}
				if diskBytes()+8+int64(refs)*9 > budget.DiskBytes {
					return issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
				}
				write := func(name string, raw []byte) error {
					s := spools[name]
					n, e := s.file.Write(raw)
					if e != nil {
						return e
					}
					if n != len(raw) {
						return io.ErrShortWrite
					}
					s.hash.Write(raw)
					s.size += int64(n)
					return nil
				}
				var id [8]byte
				binary.BigEndian.PutUint64(id[:], uint64(el.ID))
				if e := write(streamNames[kind-1], id[:]); e != nil {
					return e
				}
				refWrite := func(k byte, id int64) error {
					if id <= 0 {
						return issue(400, "INVALID_OSM_MEMBER", "reference")
					}
					var raw [9]byte
					raw[0] = k
					binary.BigEndian.PutUint64(raw[1:], uint64(id))
					return write("references.bin", raw[:])
				}
				for _, ref := range el.Nodes {
					if e := refWrite(1, ref.Ref); e != nil {
						return e
					}
				}
				for _, ref := range el.Members {
					k := byte(0)
					switch ref.Type {
					case "node":
						k = 1
					case "way":
						k = 2
					case "relation":
						k = 3
					}
					if k == 0 {
						return issue(400, "INVALID_OSM_MEMBER", "reference")
					}
					if e := refWrite(k, ref.Ref); e != nil {
						return e
					}
				}
				state.LastKind = kind
				state.LastID = el.ID
				state.Elements++
				state.References += int64(refs)
				return nil
			})
			if err != nil {
				return nil, err
			}
		}
		state.Offset += 4 + int64(size) + int64(h.GetDatasize())
		state.Blocks++
		if err = streamCheckpoint(root, &state, spools); err != nil {
			return nil, err
		}
		if notify != nil {
			notify("checkpoint", state.Blocks)
		}
		if maxBlocks > 0 && state.Blocks-startBlocks >= maxBlocks {
			return result("paused"), nil
		}
	}
	if state.Blocks < 2 || state.Elements == 0 {
		return nil, issue(400, "EMPTY_OSM", "pbf")
	}
	if notify != nil {
		notify("references", state.Blocks)
	}
	refs := spools["references.bin"].file
	if _, err = refs.Seek(0, io.SeekStart); err != nil {
		return nil, err
	}
	var ref [9]byte
	for i := int64(0); i < state.References; i++ {
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		if _, err = io.ReadFull(refs, ref[:]); err != nil {
			return nil, err
		}
		kind := int(ref[0])
		if kind < 1 || kind > 3 {
			return nil, issue(409, "CHECKPOINT_CORRUPT", "reference")
		}
		s := spools[streamNames[kind-1]]
		id := binary.BigEndian.Uint64(ref[1:])
		lo, hi := int64(0), s.size/8
		var raw [8]byte
		for lo < hi {
			mid := lo + (hi-lo)/2
			if _, err = s.file.ReadAt(raw[:], mid*8); err != nil {
				return nil, err
			}
			if binary.BigEndian.Uint64(raw[:]) < id {
				lo = mid + 1
			} else {
				hi = mid
			}
		}
		if lo >= s.size/8 {
			return nil, issue(422, "OSM_MISSING_REFERENCE", "reference")
		}
		if _, err = s.file.ReadAt(raw[:], lo*8); err != nil {
			return nil, err
		}
		if binary.BigEndian.Uint64(raw[:]) != id {
			return nil, issue(422, "OSM_MISSING_REFERENCE", "reference")
		}
	}
	// Rehash the pinned snapshot at completion, detecting changes during parsing.
	if _, err = snapshot.Seek(0, io.SeekStart); err != nil {
		return nil, err
	}
	n, sha, err := streamCopy(ctx, io.Discard, snapshot, budget.SourceBytes)
	if err != nil {
		return nil, err
	}
	if n != source.Bytes || sha != source.SHA256 {
		return nil, issue(400, "HASH_MISMATCH", "snapshot")
	}
	artifacts := map[string]string{"source.osm.pbf": source.SHA256, "source-manifest.json": digest.Hex(manifest), "budget.json": digest.Hex(budgetRaw)}
	for name, f := range state.Files {
		artifacts[name] = f.SHA
	}
	final, _ := json.Marshal(map[string]any{"schema_version": 1, "release_id": release, "preparation_version": PBFStreamVersion, "source_manifest_sha256": digest.Hex(manifest), "source": json.RawMessage(manifest), "budget_sha256": digest.Hex(budgetRaw), "production_admitted": false, "reference_complete": true, "elements": state.Elements, "references": state.References, "input_roles": map[string]string{"graph": "source.osm.pbf", "basemap": "source.osm.pbf", "native_search_import": "source.osm.pbf"}, "artifacts_sha256": artifacts, "owned_feature_projection": "not_generated", "engine_compatibility": "not_verified"})
	if f, e := regularStreamFile(root, "build-inputs.json", os.O_RDONLY); e == nil {
		old, e := bounded(f, ManifestLimit)
		f.Close()
		if e != nil || !bytes.Equal(old, final) {
			return nil, issue(409, "ARTIFACT_CONFLICT", "completion")
		}
	} else if _, e := root.Lstat("build-inputs.json"); !errors.Is(e, os.ErrNotExist) {
		return nil, issue(409, "ARTIFACT_CONFLICT", "completion")
	} else if err = streamAtomic(root, "build-inputs.json", final); err != nil {
		return nil, err
	}
	if notify != nil {
		notify("completed", state.Blocks)
	}
	return result("prepared"), nil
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
