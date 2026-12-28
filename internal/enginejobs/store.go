// Package enginejobs owns inactive, bounded native engine build attempts.
// Completed engine bytes are never source admission or an active release.
package enginejobs

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

const Version = "valhalla-regional-job-v1"
const TileVersion = "planetiler-regional-job-v1"
const SearchVersion = "nominatim-regional-job-v1"
const controlReserve = 1 << 20

var digestPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)
var imagePattern = regexp.MustCompile(`^[a-zA-Z0-9./:_-]+@sha256:[0-9a-f]{64}$`)

type Policy struct {
	Version        string            `json:"version"`
	Image          string            `json:"engine_image"`
	Binaries       map[string]string `json:"binaries_sha256"`
	DiskBytes      int64             `json:"disk_bytes"`
	MaxFiles       int               `json:"max_files"`
	Attempts       int               `json:"attempts"`
	TimeoutSeconds int               `json:"timeout_seconds"`
	IDTableSize    int               `json:"id_table_size"`
	Tile           *TilePolicy       `json:"tile,omitempty"`
	Search         *SearchPolicy     `json:"search,omitempty"`
	runtime        *os.Root
	runtimeGuard   *os.File
}

// Tile jobs reuse the existing reviewed profile. Resources are read-only files
// under EngineRoot; the launcher separately attests the pinned runtime image.
type TilePolicy struct {
	Resources map[string]string `json:"resources_sha256"`
	Bounds    []float64         `json:"bounds"`
}

func fault(code string) error { return &ingestion.Issue{Status: 409, Code: code, Field: "engine_job"} }

// Duplicate object keys are refused as well as unknown fields and trailing JSON.
func decode(raw []byte, dest any) error {
	if len(raw) > ingestion.ManifestLimit {
		return fault("INVALID_JOB_DOCUMENT")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	var walk func() error
	walk = func() error {
		t, err := d.Token()
		if err != nil {
			return err
		}
		if delim, ok := t.(json.Delim); ok {
			keys := map[string]bool{}
			for d.More() {
				if delim == '{' {
					k, e := d.Token()
					if e != nil {
						return e
					}
					s, ok := k.(string)
					if !ok || keys[s] {
						return fault("INVALID_JOB_DOCUMENT")
					}
					keys[s] = true
				}
				if e := walk(); e != nil {
					return e
				}
			}
			_, err = d.Token()
			return err
		}
		return nil
	}
	if err := walk(); err != nil {
		return fault("INVALID_JOB_DOCUMENT")
	}
	if _, err := d.Token(); err != io.EOF {
		return fault("INVALID_JOB_DOCUMENT")
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(dest) != nil {
		return fault("INVALID_JOB_DOCUMENT")
	}
	return nil
}

func LoadPolicy(raw []byte) (Policy, error) {
	var p Policy
	if decode(raw, &p) != nil || !imagePattern.MatchString(p.Image) || p.DiskBytes < controlReserve || p.DiskBytes > 1<<30 || p.MaxFiles < 1 || p.MaxFiles > 4096 || p.Attempts < 1 || p.Attempts > 4 || p.TimeoutSeconds < 1 || p.TimeoutSeconds > 300 {
		return p, fault("INVALID_ENGINE_POLICY")
	}
	names := []string{"valhalla_build_tiles", "valhalla_build_config"}
	switch p.Version {
	case Version:
		if p.Tile != nil || p.Search != nil || p.IDTableSize < 1000 || p.IDTableSize > 1000000 {
			return p, fault("INVALID_ENGINE_POLICY")
		}
	case TileVersion:
		if p.Search != nil || p.IDTableSize != 0 || p.Tile == nil || len(p.Tile.Bounds) != 4 || len(p.Tile.Resources) != 3 {
			return p, fault("INVALID_ENGINE_POLICY")
		}
		b := p.Tile.Bounds
		for _, n := range b {
			if math.IsNaN(n) || math.IsInf(n, 0) {
				return p, fault("INVALID_ENGINE_POLICY")
			}
		}
		if b[0] < -180 || b[2] > 180 || b[1] < -85 || b[3] > 85 || b[2] <= b[0] || b[3] <= b[1] || b[2]-b[0] > 1 || b[3]-b[1] > 1 {
			return p, fault("INVALID_ENGINE_POLICY")
		}
		for _, n := range []string{"MapsProfile.java", "schema.v1.json", "jib-classpath-file"} {
			if !digestPattern.MatchString(p.Tile.Resources[n]) {
				return p, fault("INVALID_ENGINE_POLICY")
			}
		}
		names = []string{"java"}
	case SearchVersion:
		if !validSearchPolicy(p) {
			return p, fault("INVALID_ENGINE_POLICY")
		}
		names = []string{"bash", "nominatim", "pg_dump"}
	default:
		return p, fault("INVALID_ENGINE_POLICY")
	}
	if len(p.Binaries) != len(names) {
		return p, fault("INVALID_ENGINE_POLICY")
	}
	for _, n := range names {
		if !digestPattern.MatchString(p.Binaries[n]) {
			return p, fault("INVALID_ENGINE_POLICY")
		}
	}
	return p, nil
}

type File struct {
	Bytes int64  `json:"bytes"`
	SHA   string `json:"sha256"`
}
type State struct {
	Version  string          `json:"version"`
	Key      string          `json:"key"`
	Release  string          `json:"release_id"`
	Prepared string          `json:"prepared_manifest_sha256"`
	Source   string          `json:"source_sha256"`
	Policy   string          `json:"policy_sha256"`
	Event    int             `json:"event"`
	Attempt  int             `json:"attempt"`
	Phase    string          `json:"phase"`
	Status   string          `json:"status"`
	Code     string          `json:"code"`
	Files    map[string]File `json:"files,omitempty"`
}

func readRegular(r *os.Root, n string, limit int64) ([]byte, error) {
	i, e := r.Lstat(n)
	if e != nil || !i.Mode().IsRegular() || i.Size() > limit {
		return nil, fault("UNSAFE_JOB_WORKSPACE")
	}
	f, e := r.Open(n)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	after, e := f.Stat()
	if e != nil || !os.SameFile(i, after) {
		return nil, fault("UNSAFE_JOB_WORKSPACE")
	}
	b, e := io.ReadAll(io.LimitReader(f, limit+1))
	if int64(len(b)) > limit {
		return nil, fault("JOB_DISK_QUOTA")
	}
	return b, e
}
func lock(r *os.Root, n string) (*os.File, error) {
	i, e := r.Lstat(n)
	if e == nil && (!i.Mode().IsRegular() || i.Sys().(*syscall.Stat_t).Nlink != 1) {
		return nil, fault("UNSAFE_JOB_WORKSPACE")
	}
	if e != nil && !errors.Is(e, os.ErrNotExist) {
		return nil, e
	}
	f, e := r.OpenFile(n, os.O_CREATE|os.O_RDWR, 0600)
	if e != nil {
		return nil, e
	}
	if e = syscall.Flock(int(f.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); e != nil {
		f.Close()
		return nil, fault("ENGINE_WORKER_BUSY")
	}
	return f, nil
}
func syncDir(r *os.Root) error {
	f, e := r.Open(".")
	if e != nil {
		return e
	}
	defer f.Close()
	return f.Sync()
}
func writeNew(r *os.Root, n string, raw []byte) error {
	f, e := r.OpenFile(n, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if e != nil {
		return e
	}
	_, e = f.Write(raw)
	if e == nil {
		e = f.Sync()
	}
	if c := f.Close(); e == nil {
		e = c
	}
	if e != nil {
		return e
	}
	return syncDir(r)
}
func publish(r *os.Root, n string, raw []byte) error {
	if b, e := readRegular(r, n, ingestion.ManifestLimit); e == nil {
		if bytes.Equal(b, raw) {
			return nil
		}
		return fault("JOB_OUTPUT_CONFLICT")
	}
	if _, e := r.Lstat(n); !errors.Is(e, os.ErrNotExist) {
		return fault("UNSAFE_JOB_WORKSPACE")
	}
	// Only a fixed unaccepted control temporary can be discarded after a kill.
	if i, e := r.Lstat("control.tmp"); e == nil {
		if !i.Mode().IsRegular() || i.Sys().(*syscall.Stat_t).Nlink != 1 {
			return fault("UNSAFE_JOB_WORKSPACE")
		}
		if e = r.Remove("control.tmp"); e != nil {
			return e
		}
	} else if !errors.Is(e, os.ErrNotExist) {
		return e
	}
	if e := writeNew(r, "control.tmp", raw); e != nil {
		return e
	}
	if e := r.Rename("control.tmp", n); e != nil {
		return e
	}
	return syncDir(r)
}
func checkpoint(r *os.Root, s *State, status, phase, code string) error {
	if s.Event >= 24 {
		return fault("JOB_HISTORY_QUOTA")
	}
	next := *s
	next.Event++
	next.Status = status
	next.Phase = phase
	next.Code = code
	raw, _ := json.Marshal(next)
	body, _ := json.Marshal(struct {
		State State  `json:"state"`
		SHA   string `json:"sha256"`
	}{next, digest.Hex(raw)})
	if len(body) > ingestion.ManifestLimit {
		return fault("JOB_FILE_QUOTA")
	}
	if e := publish(r, fmt.Sprintf("event-%03d.json", next.Event), body); e != nil {
		return e
	}
	*s = next
	return nil
}
func load(r *os.Root) (State, error) {
	var s State
	entries, e := fs.ReadDir(r.FS(), ".")
	if e != nil {
		return s, e
	}
	for _, v := range entries {
		n := v.Name()
		if n == "control.tmp" || n == "build.json" {
			continue
		}
		if strings.HasPrefix(n, "attempt-") && regexp.MustCompile(`^attempt-00[1-4]$`).MatchString(n) {
			i, e := r.Lstat(n)
			if e != nil || !i.IsDir() {
				return s, fault("UNSAFE_JOB_WORKSPACE")
			}
			continue
		}
		if n != fmt.Sprintf("event-%03d.json", s.Event+1) {
			return s, fault("UNSAFE_JOB_WORKSPACE")
		}
		raw, e := readRegular(r, n, ingestion.ManifestLimit)
		if e != nil {
			return s, e
		}
		var envelope struct {
			State State  `json:"state"`
			SHA   string `json:"sha256"`
		}
		if decode(raw, &envelope) != nil {
			return s, fault("JOB_CHECKPOINT_CORRUPT")
		}
		b, _ := json.Marshal(envelope.State)
		if digest.Hex(b) != envelope.SHA || envelope.State.Event != s.Event+1 || envelope.State.Event > 24 || envelope.State.Attempt < 1 || envelope.State.Attempt > 4 || (envelope.State.Version != Version && envelope.State.Version != TileVersion && envelope.State.Version != SearchVersion) {
			return s, fault("JOB_CHECKPOINT_CORRUPT")
		}
		s = envelope.State
	}
	return s, nil
}
func inventory(ctx context.Context, r *os.Root, p Policy, seal bool) (map[string]File, error) {
	files := map[string]File{}
	var used int64
	entries := 0
	e := fs.WalkDir(r.FS(), ".", func(n string, d fs.DirEntry, e error) error {
		if !seal && errors.Is(e, os.ErrNotExist) {
			return nil
		}
		if e != nil {
			return e
		}
		if e = ctx.Err(); e != nil {
			return e
		}
		entries++
		if entries > p.MaxFiles*8 {
			return fault("JOB_FILE_QUOTA")
		}
		i, e := r.Lstat(n)
		if !seal && errors.Is(e, os.ErrNotExist) {
			return nil
		}
		if e != nil {
			return e
		}
		if i.IsDir() {
			if seal {
				dir, e := r.Open(n)
				if e != nil {
					return e
				}
				e = dir.Sync()
				dir.Close()
				return e
			}
			return nil
		}
		if !i.Mode().IsRegular() || i.Sys().(*syscall.Stat_t).Nlink != 1 {
			return fault("UNSAFE_JOB_WORKSPACE")
		}
		used += i.Size()
		if used > p.DiskBytes-controlReserve {
			return fault("JOB_DISK_QUOTA")
		}
		if len(files) >= p.MaxFiles {
			return fault("JOB_FILE_QUOTA")
		}
		if seal {
			f, e := r.Open(n)
			if e != nil {
				return e
			}
			h := newHash()
			size, e := copyHash(ctx, h, f, p.DiskBytes)
			if e == nil {
				e = f.Sync()
			}
			f.Close()
			if e != nil {
				return e
			}
			files[n] = File{size, h.sum()}
		} else {
			files[n] = File{Bytes: i.Size()}
		}
		return nil
	})
	return files, e
}
func sameTree(a, b map[string]File) bool {
	if len(a) != len(b) {
		return false
	}
	for n, v := range a {
		if b[n] != v {
			return false
		}
	}
	return true
}
func disjoint(a, b string) bool {
	a, e := filepath.EvalSymlinks(a)
	if e != nil {
		return false
	}
	b, e = filepath.EvalSymlinks(b)
	if e != nil {
		return false
	}
	a, _ = filepath.Abs(a)
	b, _ = filepath.Abs(b)
	return a != b && !strings.HasPrefix(a, b+string(os.PathSeparator)) && !strings.HasPrefix(b, a+string(os.PathSeparator))
}
