// Package jobs owns bounded, inactive acquired-object jobs. Its workspace is
// operator-private control state, never a source directory or serving release.
package jobs

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"regexp"
	"syscall"

	"mapsservice.local/maps/internal/ingestion"
)

const MaxJobs = 32
const MaxWorkers = 2
const MaxAttempts = 8
const MaxEvents = 64
const DefaultScratch = 8 << 20
const MaxScratch = 16 << 20
const ReserveBytes = 65536

var ownerPattern = regexp.MustCompile(`^[a-z0-9][a-z0-9_-]{0,79}$`)

func fault(status int, code string) error {
	return &ingestion.Issue{Status: status, Code: code, Field: "job"}
}

type Owner struct {
	Version int    `json:"version"`
	Owner   string `json:"owner"`
	Kind    string `json:"kind"`
}

func Init(path, owner string) error {
	if !ownerPattern.MatchString(owner) {
		return fault(400, "INVALID_OWNER")
	}
	if err := os.Mkdir(path, 0700); err != nil && !errors.Is(err, os.ErrExist) {
		return fault(503, "WORKSPACE_UNAVAILABLE")
	}
	r, err := os.OpenRoot(path)
	if err != nil {
		return fault(503, "WORKSPACE_UNAVAILABLE")
	}
	defer r.Close()
	// Initialization is serialized independently of candidate admission. Never
	// adopt a directory containing uploads, release objects or foreign files.
	lock, err := lockFile(r, "init.lock")
	if err != nil {
		return err
	}
	defer unlock(lock)
	if _, err := r.Lstat("owner.json"); err == nil {
		if err := verifyOwner(r, owner); err != nil {
			return err
		}
		// Recover initialization interrupted after the durable owner record.
		if info, err := r.Lstat("candidates"); errors.Is(err, os.ErrNotExist) {
			if err = r.Mkdir("candidates", 0700); err != nil {
				return err
			}
			return syncDir(r)
		} else if err != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
			return fault(409, "UNSAFE_WORKSPACE")
		}
		return nil
	}
	entries, err := fs.ReadDir(r.FS(), ".")
	if err != nil {
		return err
	}
	for _, e := range entries {
		if e.Name() != "init.lock" {
			return fault(409, "WORKSPACE_NOT_EMPTY")
		}
	}
	raw, _ := json.Marshal(Owner{1, owner, "inactive-jobs"})
	if err := atomicWrite(r, "owner.json", raw, DefaultScratch); err != nil {
		return err
	}
	if err = r.Mkdir("candidates", 0700); err != nil {
		return err
	}
	return syncDir(r)
}

func verifyOwner(r *os.Root, owner string) error {
	if !ownerPattern.MatchString(owner) {
		return fault(400, "INVALID_OWNER")
	}
	raw, err := readRegular(r, "owner.json", 1024)
	if err != nil {
		return fault(403, "OWNER_MISMATCH")
	}
	var o Owner
	if json.Unmarshal(raw, &o) != nil || o != (Owner{1, owner, "inactive-jobs"}) {
		return fault(403, "OWNER_MISMATCH")
	}
	return nil
}

func openWorkspace(path, owner string) (*os.Root, error) {
	r, err := os.OpenRoot(path)
	if err != nil {
		return nil, fault(503, "WORKSPACE_UNAVAILABLE")
	}
	if err = verifyOwner(r, owner); err != nil {
		r.Close()
		return nil, err
	}
	return r, nil
}

func lockFile(r *os.Root, name string) (*os.File, error) {
	if info, err := r.Lstat(name); err == nil && !info.Mode().IsRegular() {
		return nil, fault(409, "UNSAFE_WORKSPACE")
	}
	f, err := r.OpenFile(name, os.O_CREATE|os.O_RDWR, 0600)
	if err != nil {
		return nil, fault(503, "WORKSPACE_UNAVAILABLE")
	}
	if err = syscall.Flock(int(f.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); err != nil {
		f.Close()
		return nil, fault(409, "JOB_BUSY")
	}
	return f, nil
}
func unlock(f *os.File) { _ = syscall.Flock(int(f.Fd()), syscall.LOCK_UN); _ = f.Close() }

func readRegular(r *os.Root, name string, limit int64) ([]byte, error) {
	info, err := r.Lstat(name)
	if err != nil || !info.Mode().IsRegular() {
		return nil, fault(409, "UNSAFE_WORKSPACE")
	}
	f, err := r.Open(name)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	raw, err := io.ReadAll(io.LimitReader(f, limit+1))
	if err != nil || int64(len(raw)) > limit {
		return nil, fault(413, "SCRATCH_QUOTA")
	}
	return raw, nil
}

func diskUsage(r *os.Root) (int64, error) {
	entries, err := fs.ReadDir(r.FS(), ".")
	if err != nil {
		return 0, err
	}
	var total int64
	for _, entry := range entries {
		info, err := r.Lstat(entry.Name())
		if err != nil || !info.Mode().IsRegular() {
			return 0, fault(409, "UNSAFE_WORKSPACE")
		}
		total += info.Size()
	}
	return total, nil
}

func syncDir(r *os.Root) error {
	f, err := r.Open(".")
	if err != nil {
		return err
	}
	defer f.Close()
	return f.Sync()
}

// Temp file + fsync + rename + directory fsync publishes a durable checkpoint.
// A killed writer's fixed temporary is never interpreted as accepted work.
func atomicWrite(r *os.Root, name string, raw []byte, limit int64) error {
	used, err := diskUsage(r)
	if err != nil {
		return err
	}
	if used+int64(len(raw)) > limit {
		return fault(429, "SCRATCH_QUOTA")
	}
	if err = r.Remove("write.tmp"); err != nil && !errors.Is(err, os.ErrNotExist) {
		return err
	}
	f, err := r.OpenFile("write.tmp", os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return err
	}
	_, err = f.Write(raw)
	if err == nil {
		err = f.Sync()
	}
	closeErr := f.Close()
	if err == nil {
		err = closeErr
	}
	if err != nil {
		return err
	}
	if err = r.Rename("write.tmp", name); err != nil {
		return err
	}
	return syncDir(r)
}

type State struct {
	Version      int      `json:"version"`
	ID           string   `json:"job_id"`
	Release      string   `json:"release_id"`
	Owner        string   `json:"owner"`
	Status       string   `json:"status"`
	Checkpoint   string   `json:"checkpoint"`
	Reason       string   `json:"reason,omitempty"`
	Event        int      `json:"event"`
	Attempts     int      `json:"attempts"`
	ManifestSHA  string   `json:"manifest_sha256"`
	SourceSHA    string   `json:"source_sha256"`
	ConfigSHA    string   `json:"config_sha256"`
	ParsedSHA    string   `json:"parsed_sha256,omitempty"`
	OutputSHA    string   `json:"output_sha256,omitempty"`
	ScratchLimit int64    `json:"scratch_limit_bytes"`
	PeakScratch  int64    `json:"peak_scratch_bytes"`
	TotalWritten int64    `json:"total_written_bytes"`
	ParserStages []string `json:"parser_stages,omitempty"`
	UpdatedAt    string   `json:"updated_at_utc"`
}

func readState(r *os.Root) (State, error) {
	var state State
	entries, err := fs.ReadDir(r.FS(), ".")
	if err != nil {
		return state, err
	}
	for _, e := range entries {
		var number int
		if _, err := fmt.Sscanf(e.Name(), "event-%03d.json", &number); err != nil || e.Name() != fmt.Sprintf("event-%03d.json", number) {
			continue
		}
		if number != state.Event+1 || number > MaxEvents {
			return state, fault(409, "CHECKPOINT_CORRUPT")
		}
		raw, err := readRegular(r, e.Name(), 4096)
		if err != nil {
			return state, err
		}
		var next State
		if json.Unmarshal(raw, &next) != nil || next.Version != 1 || next.Event != number || (state.Event > 0 && (next.ID != state.ID || next.Release != state.Release || next.Owner != state.Owner || next.ManifestSHA != state.ManifestSHA || next.SourceSHA != state.SourceSHA || next.ConfigSHA != state.ConfigSHA || next.ScratchLimit != state.ScratchLimit)) {
			return state, fault(409, "CHECKPOINT_CORRUPT")
		}
		state = next
	}
	return state, nil
}

func openCandidate(root *os.Root, release string, create bool) (*os.Root, *os.File, error) {
	if !ingestion.ReleaseID.MatchString(release) {
		return nil, nil, fault(400, "INVALID_RELEASE")
	}
	gate, err := lockFile(root, "gate.lock")
	if err != nil {
		return nil, nil, err
	}
	defer unlock(gate)
	if info, err := root.Lstat("candidates"); err != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
		return nil, nil, fault(409, "UNSAFE_WORKSPACE")
	}
	parent, err := root.OpenRoot("candidates")
	if err != nil {
		return nil, nil, err
	}
	defer parent.Close()
	info, err := parent.Lstat(release)
	if errors.Is(err, os.ErrNotExist) && create {
		entries, err := fs.ReadDir(parent.FS(), ".")
		if err != nil {
			return nil, nil, err
		}
		if len(entries) >= MaxJobs {
			return nil, nil, fault(429, "CANDIDATE_QUOTA")
		}
		if err = parent.Mkdir(release, 0700); err != nil {
			return nil, nil, err
		}
		if err = syncDir(parent); err != nil {
			return nil, nil, err
		}
	} else if err != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
		return nil, nil, fault(409, "UNSAFE_WORKSPACE")
	}
	r, err := parent.OpenRoot(release)
	if err != nil {
		return nil, nil, err
	}
	lock, err := lockFile(r, "job.lock")
	if err != nil {
		r.Close()
		return nil, nil, err
	}
	return r, lock, nil
}
