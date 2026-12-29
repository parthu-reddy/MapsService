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
	"os"
	"syscall"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

// What the preparation and the projection of a PBF share: one locked folder per
// release, append-only spools with their hashes, a checkpoint and the wire format.

// streamWorkspace is the folder of one release, held by one worker.
type streamWorkspace struct {
	root *os.Root
	lock *os.File
}

func openStreamWorkspace(output *os.Root, release string, resume bool) (*streamWorkspace, error) {
	if !resume {
		if err := output.Mkdir(release, 0700); err != nil {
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
	lock, err := lockStreamWorkspace(root)
	if err != nil {
		root.Close()
		return nil, err
	}
	return &streamWorkspace{root, lock}, nil
}

// No wait or stale-lock deletion: the kernel releases ownership on process death.
func lockStreamWorkspace(root *os.Root) (*os.File, error) {
	lock, err := root.OpenFile("worker.lock", os.O_CREATE|os.O_EXCL|os.O_RDWR, 0600)
	if errors.Is(err, os.ErrExist) {
		lock, err = regularStreamFile(root, "worker.lock", os.O_RDWR)
	}
	if err != nil {
		return nil, err
	}
	if syscall.Flock(int(lock.Fd()), syscall.LOCK_EX|syscall.LOCK_NB) != nil {
		lock.Close()
		return nil, issue(409, "WORKER_BUSY", "worker")
	}
	return lock, nil
}

func (w *streamWorkspace) close() {
	_ = syscall.Flock(int(w.lock.Fd()), syscall.LOCK_UN)
	w.lock.Close()
	w.root.Close()
}

// holdsOnly refuses a folder with a name that this worker never writes, or with limit names or more.
func (w *streamWorkspace) holdsOnly(limit int, names ...string) error {
	d, err := w.root.Open(".")
	if err != nil {
		return err
	}
	entries, err := d.ReadDir(limit)
	d.Close()
	if err != nil && err != io.EOF {
		return err
	}
	allowed := map[string]bool{}
	for _, name := range names {
		allowed[name] = true
	}
	for _, entry := range entries {
		if !allowed[entry.Name()] || !entry.Type().IsRegular() {
			return issue(409, "ARTIFACT_CONFLICT", "workspace")
		}
	}
	if len(entries) >= limit {
		return issue(409, "ARTIFACT_CONFLICT", "workspace")
	}
	return nil
}

// sealed is a control document with its own hash.
type sealed struct {
	State json.RawMessage `json:"state"`
	SHA   string          `json:"sha256"`
}

// writeCheckpoint makes the spools durable first, then the state that names their hashes.
func writeCheckpoint(root *os.Root, state any, files map[string]streamFile, spools streamSpools) error {
	for name, s := range spools {
		if err := s.file.Sync(); err != nil {
			return err
		}
		files[name] = streamFile{s.size, hex.EncodeToString(s.hash.Sum(nil))}
	}
	raw, _ := json.Marshal(state)
	envelope, _ := json.Marshal(sealed{raw, digest.Hex(raw)})
	return streamAtomic(root, "checkpoint.json", envelope)
}

// openCheckpoint reads the state out of a checkpoint; false when it is not one that was written here.
func openCheckpoint(raw []byte, state any) bool {
	var env sealed
	return strict(raw) == nil && json.Unmarshal(raw, &env) == nil && digest.Hex(env.State) == env.SHA && json.Unmarshal(env.State, state) == nil
}

// publishOnce writes a completion document, or accepts the identical one of an earlier run.
func publishOnce(root *os.Root, name string, final []byte) error {
	if _, err := root.Lstat(name); errors.Is(err, os.ErrNotExist) {
		return streamAtomic(root, name, final)
	}
	old, err := projectionRead(root, name)
	if err != nil || !bytes.Equal(old, final) {
		return issue(409, "ARTIFACT_CONFLICT", "completion")
	}
	return nil
}

type streamSpools map[string]*streamSpool

func (s streamSpools) close() {
	for _, spool := range s {
		spool.file.Close()
	}
}

func (s streamSpools) bytes() (n int64) {
	for _, spool := range s {
		n += spool.size
	}
	return n
}

func (s streamSpools) create(root *os.Root, names []string) error {
	for _, name := range names {
		f, err := root.OpenFile(name, os.O_CREATE|os.O_EXCL|os.O_RDWR, 0600)
		if err != nil {
			return err
		}
		s[name] = &streamSpool{file: f, hash: sha256.New()}
	}
	return nil
}

// restore opens one spool and verifies its committed prefix; the size on disk is returned, tail included.
// A complete release has no tail: its spools must have exactly the committed size (named by detail).
func (s streamSpools) restore(ctx context.Context, root *os.Root, name string, want streamFile, complete bool, detail string) (int64, error) {
	f, err := regularStreamFile(root, name, os.O_RDWR)
	if err != nil {
		return 0, err
	}
	spool := &streamSpool{file: f, hash: sha256.New()}
	s[name] = spool
	info, err := f.Stat()
	if err != nil || info.Size() < want.Bytes {
		return 0, issue(409, "CHECKPOINT_CORRUPT", "spool")
	}
	if complete && info.Size() != want.Bytes {
		return 0, issue(409, "CHECKPOINT_CORRUPT", detail)
	}
	n, err := io.CopyBuffer(spool.hash, streamReader{ctx, io.LimitReader(f, want.Bytes)}, make([]byte, 64<<10))
	if err != nil {
		return 0, err
	}
	if n != want.Bytes || hex.EncodeToString(spool.hash.Sum(nil)) != want.SHA {
		return 0, issue(409, "CHECKPOINT_CORRUPT", "spool")
	}
	spool.size = n
	return info.Size(), nil
}

// dropTails discards what a killed worker appended after its last checkpoint. Only for verified spools.
func (s streamSpools) dropTails() error {
	for _, spool := range s {
		info, err := spool.file.Stat()
		if err != nil {
			return err
		}
		if info.Size() != spool.size {
			if err = spool.file.Truncate(spool.size); err != nil {
				return err
			}
		}
		if _, err = spool.file.Seek(spool.size, io.SeekStart); err != nil {
			return err
		}
	}
	return nil
}

func (s *streamSpool) append(raw []byte) error {
	n, err := s.file.Write(raw)
	if err != nil {
		return err
	}
	if n != len(raw) {
		return io.ErrShortWrite
	}
	s.hash.Write(raw)
	s.size += int64(n)
	return nil
}

// find leaves in record the entry of id among the sorted fixed-size records of the spool, each starting with its id.
func (s *streamSpool) find(id uint64, record []byte) (bool, error) {
	width := int64(len(record))
	lo, count := int64(0), s.size/width
	for hi := count; lo < hi; {
		mid := lo + (hi-lo)/2
		if _, err := s.file.ReadAt(record, mid*width); err != nil {
			return false, err
		}
		if binary.BigEndian.Uint64(record) < id {
			lo = mid + 1
		} else {
			hi = mid
		}
	}
	if lo >= count {
		return false, nil
	}
	if _, err := s.file.ReadAt(record, lo*width); err != nil {
		return false, err
	}
	return binary.BigEndian.Uint64(record) == id, nil
}

// pbfBlob is one frame of the file: its kind, its inflated data and its size on the wire.
type pbfBlob struct {
	kind string
	data []byte
	wire int64
}

// readPBFBlob reads the next frame. left bounds what the file still holds, expandedLeft what may still be inflated.
func readPBFBlob(r io.Reader, budget RegionalBudget, left, expandedLeft int64) (pbfBlob, error) {
	var size uint32
	if binary.Read(r, binary.BigEndian, &size) != nil || size == 0 || size >= 65536 {
		return pbfBlob{}, malformedPBF()
	}
	raw := make([]byte, int(size))
	if _, err := io.ReadFull(r, raw); err != nil {
		return pbfBlob{}, malformedPBF()
	}
	head := &pb.BlobHeader{}
	if proto.Unmarshal(raw, head) != nil || head.GetDatasize() <= 0 {
		return pbfBlob{}, malformedPBF()
	}
	length := int64(head.GetDatasize())
	if length > left-int64(size)-4 {
		return pbfBlob{}, malformedPBF()
	}
	if length > int64(budget.BlobBytes) {
		return pbfBlob{}, issue(413, "REGIONAL_BUDGET_EXCEEDED", "blob_bytes")
	}
	raw = make([]byte, int(length))
	if _, err := io.ReadFull(r, raw); err != nil {
		return pbfBlob{}, malformedPBF()
	}
	blob := &pb.Blob{}
	if proto.Unmarshal(raw, blob) != nil {
		return pbfBlob{}, malformedPBF()
	}
	data, err := pbfData(blob, int(min(int64(budget.BlobBytes), expandedLeft)))
	return pbfBlob{head.GetType(), data, 4 + int64(size) + length}, err
}
