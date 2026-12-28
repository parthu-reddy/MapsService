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

// InspectCompleted verifies a whole completed output while holding the existing
// worker's exclusive lock. It reads no Prepared/EngineRoot/RuntimeRoot files and
// never runs native binaries. The lock fences builders, not external consumers;
// the receipt alone must never drive file retirement or collection.
func InspectCompleted(parent context.Context, c Config, expected string) (out CompletedInspection, err error) {
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	started := time.Now()
	stage := "arguments"
	var random [16]byte
	if _, err = rand.Read(random[:]); err != nil {
		return out, err
	}
	defer func() {
		if err != nil {
			cause, code := SafeCause(err)
			slog.New(slog.NewJSONHandler(os.Stderr, nil)).ErrorContext(ctx, "completed_native_inspection_failed", "operation", "native_completed_inspection", "stage", stage, "run_id", hex.EncodeToString(random[:]), "elapsed_seconds", time.Since(started).Seconds(), "error_kind", cause, "code", code)
		}
	}()
	if !digestPattern.MatchString(expected) || !ingestion.ReleaseID.MatchString(c.Release) || c.Resume || c.PauseAfterBuild || !filepath.IsAbs(c.Output) {
		return out, fault("INVALID_ENGINE_ARGUMENT")
	}
	resolved, e := filepath.EvalSymlinks(c.Output)
	if e != nil || resolved != c.Output {
		return out, fault("UNSAFE_JOB_WORKSPACE")
	}
	stage = "policy"
	p, e := LoadPolicy(c.Policy)
	if e != nil {
		return out, e
	}
	root, e := os.OpenRoot(c.Output)
	if e != nil {
		return out, e
	}
	defer root.Close()
	stage = "worker_lock"
	info, e := root.Lstat("workspace.lock")
	if e != nil || !info.Mode().IsRegular() || info.Sys().(*syscall.Stat_t).Nlink != 1 {
		return out, fault("UNSAFE_JOB_WORKSPACE")
	}
	guard, e := root.Open("workspace.lock")
	if e != nil {
		return out, e
	}
	defer guard.Close()
	opened, e := guard.Stat()
	if e != nil || !os.SameFile(info, opened) {
		return out, fault("UNSAFE_JOB_WORKSPACE")
	}
	if e = syscall.Flock(int(guard.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); e != nil {
		return out, fault("ENGINE_WORKER_BUSY")
	}
	dirInfo, e := root.Lstat(c.Release)
	if e != nil || !dirInfo.IsDir() {
		return out, fault("JOB_NOT_FOUND")
	}
	r, e := root.OpenRoot(c.Release)
	if e != nil {
		return out, e
	}
	defer r.Close()
	stage = "checkpoint"
	s, e := load(r)
	if e != nil {
		return out, e
	}
	if s.Event < 1 || s.Status != "succeeded" || s.Phase != "built" || s.Code != "" {
		return out, fault("JOB_NOT_COMPLETE")
	}
	stage = "manifest"
	manifestInfo, e := r.Lstat("build.json")
	if e != nil || !manifestInfo.Mode().IsRegular() || manifestInfo.Sys().(*syscall.Stat_t).Nlink != 1 {
		return out, fault("ENGINE_OUTPUT_CORRUPT")
	}
	raw, e := readRegular(r, "build.json", ingestion.ManifestLimit)
	if e != nil || digest.Hex(raw) != expected {
		return out, fault("ENGINE_OUTPUT_CORRUPT")
	}
	var m CompletedManifest
	var fields map[string]json.RawMessage
	if decode(raw, &m) != nil || json.Unmarshal(raw, &fields) != nil || len(fields) != 11 {
		return out, fault("ENGINE_OUTPUT_CORRUPT")
	}
	for _, v := range fields {
		if bytes.Equal(bytes.TrimSpace(v), []byte("null")) {
			return out, fault("ENGINE_OUTPUT_CORRUPT")
		}
	}
	key := digest.Hex([]byte(p.Version + "\n" + c.Release + "\n" + s.Prepared + "\n" + digest.Hex(c.Policy)))
	if s.Version != p.Version || m.Version != p.Version || s.Release != c.Release || m.Release != c.Release || s.Key != key || m.Policy != s.Policy || m.Policy != digest.Hex(c.Policy) || m.Prepared != s.Prepared || m.Source != s.Source || !digestPattern.MatchString(m.Prepared) || !digestPattern.MatchString(m.Source) || m.Attempt != s.Attempt || m.Attempt < 1 || m.Attempt > p.Attempts || m.Image != p.Image || !reflect.DeepEqual(m.Binaries, p.Binaries) || m.Admitted || m.Published || !sameTree(m.Files, s.Files) {
		return out, fault("ENGINE_JOB_IDENTITY_CONFLICT")
	}
	a, e := r.OpenRoot(fmt.Sprintf("attempt-%03d", s.Attempt))
	if e != nil {
		return out, e
	}
	defer a.Close()
	stage = "inventory"
	actual, e := inventory(ctx, a, p, false)
	if e != nil {
		return out, e
	}
	if len(actual) != len(m.Files) {
		return out, fault("ENGINE_OUTPUT_CORRUPT")
	}
	for name, file := range m.Files {
		value, ok := actual[name]
		if !ok || value.Bytes != file.Bytes || !digestPattern.MatchString(file.SHA) {
			return out, fault("ENGINE_OUTPUT_CORRUPT")
		}
		before, e := a.Lstat(name)
		if e != nil || !before.Mode().IsRegular() || before.Sys().(*syscall.Stat_t).Nlink != 1 {
			return out, fault("UNSAFE_JOB_WORKSPACE")
		}
		f, e := a.Open(name)
		if e != nil {
			return out, e
		}
		opened, e := f.Stat()
		if e != nil || !os.SameFile(before, opened) {
			f.Close()
			return out, fault("UNSAFE_JOB_WORKSPACE")
		}
		h := newHash()
		size, readErr := copyHash(ctx, h, f, p.DiskBytes)
		f.Close()
		after, e := a.Lstat(name)
		if readErr != nil {
			return out, readErr
		}
		if e != nil || !os.SameFile(before, after) || !before.ModTime().Equal(after.ModTime()) || after.Size() != before.Size() || size != file.Bytes || h.sum() != file.SHA {
			return out, fault("ENGINE_OUTPUT_CORRUPT")
		}
	}
	if e = verifyOutput(p, m.Files); e != nil {
		return out, e
	}
	stage = "final_fence"
	currentDir, e := root.Lstat(c.Release)
	if e != nil || !currentDir.IsDir() || !os.SameFile(dirInfo, currentDir) {
		return out, fault("UNSAFE_JOB_WORKSPACE")
	}
	stage = "final_fence"
	now, e := root.Lstat("workspace.lock")
	if e != nil || !os.SameFile(info, now) {
		return out, fault("UNSAFE_JOB_WORKSPACE")
	}
	final, e := r.Lstat("build.json")
	if e != nil || !os.SameFile(manifestInfo, final) || manifestInfo.Size() != final.Size() || !manifestInfo.ModTime().Equal(final.ModTime()) {
		return out, fault("ENGINE_OUTPUT_CORRUPT")
	}
	if e = ctx.Err(); e != nil {
		return out, e
	}
	return CompletedInspection{Status: "inspected", ManifestSHA256: expected, Manifest: m}, nil
}
