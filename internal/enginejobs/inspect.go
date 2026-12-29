package enginejobs

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"log/slog"
	"os"
	"path/filepath"
	"reflect"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

// CompletedManifest is the existing builder's sealed output format. Inspection
// does not certify native compatibility, source admission or exclusive readers.
type CompletedManifest struct {
	Version   string            `json:"version"`
	Release   string            `json:"release_id"`
	Prepared  string            `json:"prepared_manifest_sha256"`
	Source    string            `json:"source_sha256"`
	Policy    string            `json:"policy_sha256"`
	Image     string            `json:"declared_engine_image"`
	Binaries  map[string]string `json:"binaries_sha256"`
	Attempt   int               `json:"attempt"`
	Files     map[string]File   `json:"artifacts"`
	Admitted  bool              `json:"production_admitted"`
	Published bool              `json:"published"`
}
type CompletedInspection struct {
	Status             string            `json:"status"`
	ManifestSHA256     string            `json:"build_manifest_sha256"`
	Manifest           CompletedManifest `json:"manifest"`
	DeletionAuthorized bool              `json:"deletion_authorized"`
}

// inspection reads one completed job under the lock of its builder.
type inspection struct {
	ctx      context.Context
	c        Config
	p        Policy
	expected string
	stage    string // named by the log line of a refusal
	root     *os.Root
	lock     os.FileInfo
	guard    *os.File
	dir      os.FileInfo
	job      *os.Root
	sealed   os.FileInfo // build.json
	manifest CompletedManifest
}

// InspectCompleted verifies a whole completed output while holding the existing
// worker's exclusive lock. It reads no Prepared/EngineRoot/RuntimeRoot files and
// never runs native binaries. The lock fences builders, not external consumers;
// the receipt alone must never drive file retirement or collection.
func InspectCompleted(parent context.Context, c Config, expected string) (CompletedInspection, error) {
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	started := time.Now()
	var random [16]byte
	if _, err := rand.Read(random[:]); err != nil {
		return CompletedInspection{}, err
	}
	i := &inspection{ctx: ctx, c: c, expected: expected, stage: "arguments"}
	defer i.close()
	if err := i.run(); err != nil {
		cause, code := SafeCause(err)
		slog.New(slog.NewJSONHandler(os.Stderr, nil)).ErrorContext(ctx, "completed_native_inspection_failed", "operation", "native_completed_inspection", "stage", i.stage, "run_id", hex.EncodeToString(random[:]), "elapsed_seconds", time.Since(started).Seconds(), "error_kind", cause, "code", code)
		return CompletedInspection{}, err
	}
	return CompletedInspection{Status: "inspected", ManifestSHA256: expected, Manifest: i.manifest}, nil
}

func (i *inspection) close() {
	if i.job != nil {
		i.job.Close()
	}
	if i.guard != nil {
		i.guard.Close()
	}
	if i.root != nil {
		i.root.Close()
	}
}

func (i *inspection) run() error {
	for _, step := range []func() error{i.arguments, i.lockWorker, i.openJob, i.verifyManifest, i.verifyFiles, i.unchanged} {
		if err := step(); err != nil {
			return err
		}
	}
	return i.ctx.Err()
}

func (i *inspection) arguments() (err error) {
	if !digestPattern.MatchString(i.expected) || !ingestion.ReleaseID.MatchString(i.c.Release) || i.c.Resume || i.c.PauseAfterBuild || !filepath.IsAbs(i.c.Output) {
		return fault("INVALID_ENGINE_ARGUMENT")
	}
	resolved, err := filepath.EvalSymlinks(i.c.Output)
	if err != nil || resolved != i.c.Output {
		return fault("UNSAFE_JOB_WORKSPACE")
	}
	i.stage = "policy"
	if i.p, err = LoadPolicy(i.c.Policy); err != nil {
		return err
	}
	i.root, err = os.OpenRoot(i.c.Output)
	return err
}

// ownFile says whether the entry is a regular file that no second name points to.
func ownFile(info os.FileInfo, err error) bool {
	return err == nil && info.Mode().IsRegular() && info.Sys().(*syscall.Stat_t).Nlink == 1
}

// openOwn opens a file that is not linked elsewhere, and not replaced between the look and the opening.
func openOwn(r *os.Root, name string) (*os.File, os.FileInfo, error) {
	info, err := r.Lstat(name)
	if !ownFile(info, err) {
		return nil, nil, fault("UNSAFE_JOB_WORKSPACE")
	}
	f, err := r.Open(name)
	if err != nil {
		return nil, nil, err
	}
	opened, err := f.Stat()
	if err != nil || !os.SameFile(info, opened) {
		f.Close()
		return nil, nil, fault("UNSAFE_JOB_WORKSPACE")
	}
	return f, info, nil
}

func (i *inspection) lockWorker() (err error) {
	i.stage = "worker_lock"
	if i.guard, i.lock, err = openOwn(i.root, "workspace.lock"); err != nil {
		return err
	}
	if syscall.Flock(int(i.guard.Fd()), syscall.LOCK_EX|syscall.LOCK_NB) != nil {
		return fault("ENGINE_WORKER_BUSY")
	}
	return nil
}

func (i *inspection) openJob() (err error) {
	if i.dir, err = i.root.Lstat(i.c.Release); err != nil || !i.dir.IsDir() {
		return fault("JOB_NOT_FOUND")
	}
	i.job, err = i.root.OpenRoot(i.c.Release)
	return err
}

// verifyManifest reads the sealed manifest and binds it to the last checkpoint and to the policy.
func (i *inspection) verifyManifest() error {
	i.stage = "checkpoint"
	s, err := load(i.job)
	if err != nil {
		return err
	}
	if s.Event < 1 || s.Status != "succeeded" || s.Phase != "built" || s.Code != "" {
		return fault("JOB_NOT_COMPLETE")
	}
	i.stage = "manifest"
	info, err := i.job.Lstat("build.json")
	if !ownFile(info, err) {
		return fault("ENGINE_OUTPUT_CORRUPT")
	}
	i.sealed = info
	raw, err := readRegular(i.job, "build.json", ingestion.ManifestLimit)
	if err != nil || digest.Hex(raw) != i.expected || !decodeCompleted(raw, &i.manifest) {
		return fault("ENGINE_OUTPUT_CORRUPT")
	}
	if !i.sameState(s) || !i.samePolicy() {
		return fault("ENGINE_JOB_IDENTITY_CONFLICT")
	}
	return nil
}

// decodeCompleted reads a manifest that has every field, and none of them null.
func decodeCompleted(raw []byte, m *CompletedManifest) bool {
	var fields map[string]json.RawMessage
	if decode(raw, m) != nil || json.Unmarshal(raw, &fields) != nil || len(fields) != 11 {
		return false
	}
	for _, v := range fields {
		if bytes.Equal(bytes.TrimSpace(v), []byte("null")) {
			return false
		}
	}
	return true
}

func (i *inspection) sameState(s State) bool {
	m := &i.manifest
	return s.Version == m.Version && s.Release == m.Release && s.Key == jobKey(s) && s.Policy == m.Policy && s.Prepared == m.Prepared && s.Source == m.Source && s.Attempt == m.Attempt && sameTree(m.Files, s.Files)
}

func (i *inspection) samePolicy() bool {
	m := &i.manifest
	return m.Version == i.p.Version && m.Release == i.c.Release && m.Policy == digest.Hex(i.c.Policy) && digestPattern.MatchString(m.Prepared) && digestPattern.MatchString(m.Source) && m.Attempt >= 1 && m.Attempt <= i.p.Attempts && m.Image == i.p.Image && reflect.DeepEqual(m.Binaries, i.p.Binaries) && !m.Admitted && !m.Published
}

// verifyFiles compares every file of the last attempt with the manifest, byte for byte.
func (i *inspection) verifyFiles() error {
	a, err := i.job.OpenRoot(fmt.Sprintf("attempt-%03d", i.manifest.Attempt))
	if err != nil {
		return err
	}
	defer a.Close()
	i.stage = "inventory"
	actual, err := inventory(i.ctx, a, i.p, false)
	if err != nil {
		return err
	}
	if len(actual) != len(i.manifest.Files) {
		return fault("ENGINE_OUTPUT_CORRUPT")
	}
	for name, file := range i.manifest.Files {
		value, ok := actual[name]
		if !ok || value.Bytes != file.Bytes || !digestPattern.MatchString(file.SHA) {
			return fault("ENGINE_OUTPUT_CORRUPT")
		}
		if err = i.verifyFile(a, name, file); err != nil {
			return err
		}
	}
	return verifyOutput(i.p, i.manifest.Files)
}

func (i *inspection) verifyFile(a *os.Root, name string, file File) error {
	f, before, err := openOwn(a, name)
	if err != nil {
		return err
	}
	h := newHash()
	size, readErr := copyHash(i.ctx, h, f, i.p.DiskBytes)
	f.Close()
	if readErr != nil {
		return readErr
	}
	if !untouched(a, name, before) || size != file.Bytes || h.sum() != file.SHA {
		return fault("ENGINE_OUTPUT_CORRUPT")
	}
	return nil
}

// untouched says whether name is still the same file with the same size and time.
func untouched(r *os.Root, name string, before os.FileInfo) bool {
	after, err := r.Lstat(name)
	return err == nil && os.SameFile(before, after) && before.Size() == after.Size() && before.ModTime().Equal(after.ModTime())
}

// unchanged looks once more at the names that everything above was read through.
func (i *inspection) unchanged() error {
	i.stage = "final_fence"
	dir, err := i.root.Lstat(i.c.Release)
	if err != nil || !dir.IsDir() || !os.SameFile(i.dir, dir) {
		return fault("UNSAFE_JOB_WORKSPACE")
	}
	lock, err := i.root.Lstat("workspace.lock")
	if err != nil || !os.SameFile(i.lock, lock) {
		return fault("UNSAFE_JOB_WORKSPACE")
	}
	if !untouched(i.job, "build.json", i.sealed) {
		return fault("ENGINE_OUTPUT_CORRUPT")
	}
	return nil
}
