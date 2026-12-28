package enginejobs

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"hash"
	"io"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

type streamHash struct{ hash.Hash }

func newHash() *streamHash        { return &streamHash{sha256.New()} }
func (h *streamHash) sum() string { return hex.EncodeToString(h.Sum(nil)) }

type contextReader struct {
	context.Context
	io.Reader
}

func (r contextReader) Read(b []byte) (int, error) {
	if e := r.Err(); e != nil {
		return 0, e
	}
	return r.Reader.Read(b)
}
func copyHash(ctx context.Context, w io.Writer, r io.Reader, limit int64) (int64, error) {
	n, e := io.CopyBuffer(w, contextReader{ctx, io.LimitReader(r, limit+1)}, make([]byte, 64<<10))
	if n > limit {
		return n, fault("JOB_DISK_QUOTA")
	}
	return n, e
}

type Config struct {
	Prepared, Output, Release string
	EngineRoot                string
	RuntimeRoot               string
	Policy                    []byte
	Resume                    bool
	// Stop after a durable native-build checkpoint; resuming seals completion.
	PauseAfterBuild bool
	Notify          func(stage string, attempt int)
}
type Result struct {
	Status             string `json:"status"`
	Release            string `json:"release_id"`
	Attempt            int    `json:"attempt"`
	ProductionAdmitted bool   `json:"production_admitted"`
	ManifestSHA        string `json:"build_manifest_sha256,omitempty"`
}

func binaries(ctx context.Context, p Policy) (map[string]string, error) {
	paths := map[string]string{}
	names := []string{"valhalla_build_tiles", "valhalla_build_config"}
	if p.Version == TileVersion {
		names = []string{"java"}
	} else if p.Version == SearchVersion {
		names = []string{"bash", "nominatim", "pg_dump"}
	}
	for _, name := range names {
		path, e := exec.LookPath(name)
		if e != nil {
			return nil, fault("ENGINE_BINARY_UNAVAILABLE")
		}
		f, e := os.Open(path)
		if e != nil {
			return nil, fault("ENGINE_BINARY_UNAVAILABLE")
		}
		h := newHash()
		_, e = copyHash(ctx, h, f, 256<<20)
		f.Close()
		if e != nil {
			return nil, e
		}
		if h.sum() != p.Binaries[name] {
			return nil, fault("ENGINE_IDENTITY_MISMATCH")
		}
		paths[name] = path
	}
	return paths, nil
}

type limitedBuffer struct{ bytes.Buffer }

func (b *limitedBuffer) Write(p []byte) (int, error) {
	if b.Len()+len(p) > ingestion.ManifestLimit {
		return 0, fault("ENGINE_CONFIG_QUOTA")
	}
	return b.Buffer.Write(p)
}

// Native tools never receive a shell or arbitrary command from policy. A
// cancelled/deadline/quota call kills and waits for its entire process group.
func native(ctx context.Context, root *os.Root, p Policy, dir, path string, args []string, out io.Writer, guard *os.File, onStart func()) error {
	child, cancel := context.WithCancel(ctx)
	defer cancel()
	cmd := exec.CommandContext(child, path, args...)
	cmd.Dir = dir
	cmd.Stdout = out
	cmd.Stderr = io.Discard
	if p.Version == TileVersion || p.Version == SearchVersion {
		// Runtime flags and classpath come only from the reviewed fixed recipe.
		for _, v := range os.Environ() {
			key, _, _ := strings.Cut(v, "=")
			if key != "JAVA_TOOL_OPTIONS" && key != "JDK_JAVA_OPTIONS" && key != "_JAVA_OPTIONS" && key != "CLASSPATH" && (p.Version != SearchVersion || !strings.HasPrefix(key, "PG") && !strings.HasPrefix(key, "NOMINATIM_")) {
				cmd.Env = append(cmd.Env, v)
			}
		}
	}
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	cmd.Cancel = func() error {
		e := syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL)
		if errors.Is(e, syscall.ESRCH) {
			return os.ErrProcessDone
		}
		return e
	}
	if guard != nil {
		cmd.ExtraFiles = []*os.File{guard}
	}
	if p.runtimeGuard != nil {
		cmd.ExtraFiles = append(cmd.ExtraFiles, p.runtimeGuard)
	}
	cmd.WaitDelay = time.Second
	if e := cmd.Start(); e != nil {
		return fault("ENGINE_EXEC_FAILED")
	}
	if onStart != nil {
		onStart()
	}
	done := make(chan error, 1)
	go func() { done <- cmd.Wait() }()
	ticker := time.NewTicker(20 * time.Millisecond)
	defer ticker.Stop()
	for {
		select {
		case e := <-done:
			if ctx.Err() != nil {
				return ctx.Err()
			}
			if e != nil {
				return fault("ENGINE_BUILD_FAILED")
			}
			e = withinBudget(ctx, root, p)
			return e
		case <-ticker.C:
			if e := withinBudget(ctx, root, p); e != nil {
				cancel()
				<-done
				return e
			}
		}
	}
}

func config(ctx context.Context, r *os.Root, p Policy, dir string, paths map[string]string, guard *os.File) error {
	var out limitedBuffer
	if e := native(ctx, r, p, dir, paths["valhalla_build_config"], []string{"--mjolnir-tile-dir", filepath.Join(dir, "tiles"), "--mjolnir-concurrency", "1"}, &out, guard, nil); e != nil {
		return e
	}
	var c map[string]any
	if json.Unmarshal(out.Bytes(), &c) != nil {
		return fault("ENGINE_CONFIG_INVALID")
	}
	m, ok := c["mjolnir"].(map[string]any)
	if !ok {
		return fault("ENGINE_CONFIG_INVALID")
	}
	m["tile_extract"] = ""
	m["traffic_extract"] = ""
	m["id_table_size"] = p.IDTableSize
	m["tile_dir"] = filepath.Join(dir, "tiles")
	m["concurrency"] = 1
	if limits, ok := c["service_limits"].(map[string]any); ok {
		if status, ok := limits["status"].(map[string]any); ok {
			status["allow_verbose"] = true
		}
	}
	raw, _ := json.Marshal(c)
	if len(raw) > ingestion.ManifestLimit {
		return fault("ENGINE_CONFIG_QUOTA")
	}
	stage, e := r.OpenRoot(filepath.Base(dir))
	if e != nil {
		return e
	}
	defer stage.Close()
	return writeNew(stage, "valhalla.json", raw)
}

func Run(parent context.Context, c Config) (result Result, returned error) {
	c.Prepared, _ = filepath.Abs(c.Prepared)
	c.Output, _ = filepath.Abs(c.Output)
	p, e := LoadPolicy(c.Policy)
	if e != nil {
		return result, e
	}
	if !ingestion.ReleaseID.MatchString(c.Release) || !disjoint(c.Prepared, c.Output) {
		return result, fault("INVALID_ENGINE_ARGUMENT")
	}
	ctx, cancel := context.WithTimeout(parent, time.Duration(p.TimeoutSeconds)*time.Second)
	defer cancel()
	attempt := 0
	notify := func(s string) {
		if c.Notify != nil {
			c.Notify(s, attempt)
		}
	}
	input, e := os.OpenRoot(c.Prepared)
	if e != nil {
		return result, e
	}
	defer input.Close()
	openInput := func() (*ingestion.RegionalBuildInput, error) {
		in, e := ingestion.OpenRegionalBuildInput(ctx, input)
		if e == nil {
			in.File.Close()
			if in.Release != c.Release || in.Bytes > 64<<20 || in.Elements > 2000000 {
				return nil, fault("ENGINE_INPUT_MISMATCH")
			}
		}
		return in, e
	}
	notify("input")
	in, e := openInput()
	if e != nil {
		return result, e
	}
	notify("engine_identity")
	paths, e := binaries(ctx, p)
	if e != nil {
		return result, e
	}
	if p.Version == TileVersion {
		if c.EngineRoot == "" {
			return result, fault("INVALID_ENGINE_ARGUMENT")
		}
		c.EngineRoot, e = filepath.Abs(c.EngineRoot)
		if e != nil || !disjoint(c.EngineRoot, c.Output) {
			return result, fault("INVALID_ENGINE_ARGUMENT")
		}
		if e = tileResources(ctx, c.EngineRoot, p); e != nil {
			return result, e
		}
		// The reviewed profile still supports synthetic engineering only.
		if e = syntheticTileSource(input); e != nil {
			return result, e
		}
	} else if p.Version == SearchVersion {
		if c.EngineRoot == "" || c.RuntimeRoot == "" {
			return result, fault("INVALID_ENGINE_ARGUMENT")
		}
		c.EngineRoot, _ = filepath.Abs(c.EngineRoot)
		c.RuntimeRoot, _ = filepath.Abs(c.RuntimeRoot)
		for _, pair := range [][2]string{{c.EngineRoot, c.Output}, {c.EngineRoot, c.Prepared}, {c.RuntimeRoot, c.Output}, {c.RuntimeRoot, c.Prepared}, {c.RuntimeRoot, c.EngineRoot}} {
			if !disjoint(pair[0], pair[1]) {
				return result, fault("INVALID_ENGINE_ARGUMENT")
			}
		}
		if e = searchResources(ctx, c.EngineRoot, p); e != nil {
			return result, e
		}
		if e = syntheticTileSource(input); e != nil {
			return result, e
		}
		p.runtime, e = os.OpenRoot(c.RuntimeRoot)
		if e != nil {
			return result, e
		}
		defer p.runtime.Close()
		runtimeLock, err := lock(p.runtime, "workspace.lock")
		if err != nil {
			return result, err
		}
		defer runtimeLock.Close()
		p.runtimeGuard = runtimeLock
	} else if c.EngineRoot != "" || c.RuntimeRoot != "" {
		return result, fault("INVALID_ENGINE_ARGUMENT")
	}
	out, e := os.OpenRoot(c.Output)
	if e != nil {
		return result, e
	}
	defer out.Close()
	guard, e := lock(out, "workspace.lock")
	if e != nil {
		return result, e
	}
	defer guard.Close()
	entries, e := fs.ReadDir(out.FS(), ".")
	if e != nil {
		return result, e
	}
	jobs := 0
	for _, v := range entries {
		if v.Name() == "workspace.lock" {
			continue
		}
		info, e := out.Lstat(v.Name())
		if e != nil || !ingestion.ReleaseID.MatchString(v.Name()) || !info.IsDir() {
			return result, fault("UNSAFE_JOB_WORKSPACE")
		}
		jobs++
	}
	if !c.Resume {
		if jobs >= 32 {
			return result, fault("ENGINE_JOB_QUOTA")
		}
		if e = out.Mkdir(c.Release, 0700); e != nil {
			return result, fault("JOB_OUTPUT_CONFLICT")
		}
		if e = syncDir(out); e != nil {
			return result, e
		}
	}
	r, e := out.OpenRoot(c.Release)
	if e != nil {
		return result, fault("JOB_NOT_FOUND")
	}
	defer r.Close()
	notify("checkpoint_verify")
	s, e := load(r)
	if e != nil {
		return result, e
	}
	key := digest.Hex([]byte(p.Version + "\n" + c.Release + "\n" + in.ManifestSHA + "\n" + digest.Hex(c.Policy)))
	if s.Event > 0 && (s.Version != p.Version || s.Key != key || s.Release != c.Release || s.Prepared != in.ManifestSHA || s.Source != in.SourceSHA || s.Policy != digest.Hex(c.Policy)) {
		return result, fault("ENGINE_JOB_IDENTITY_CONFLICT")
	}
	if s.Event == 0 {
		if c.Resume {
			return result, fault("JOB_CHECKPOINT_CORRUPT")
		}
		s = State{Version: p.Version, Key: key, Release: c.Release, Prepared: in.ManifestSHA, Source: in.SourceSHA, Policy: digest.Hex(c.Policy)}
	}
	attempt = s.Attempt
	if e = withinBudget(ctx, r, p); e != nil {
		return result, e
	}
	defer func() {
		if returned != nil && s.Event > 0 && s.Status != "succeeded" {
			_, code := SafeCause(returned)
			if e := checkpoint(r, &s, "failed", s.Phase, code); e != nil {
				returned = fault("ENGINE_CHECKPOINT_FAILED")
			}
		}
	}()
	if s.Phase != "built" && s.Status != "succeeded" {
		if s.Status == "running" {
			if e = checkpoint(r, &s, "interrupted", s.Phase, "PREVIOUS_WORKER_EXITED"); e != nil {
				return result, e
			}
		}
		if s.Attempt >= p.Attempts {
			return result, fault("ENGINE_RETRY_QUOTA")
		}
		s.Attempt++
		attempt = s.Attempt
		s.Files = nil
		if e = checkpoint(r, &s, "running", "native_build", ""); e != nil {
			return result, e
		}
		name := fmt.Sprintf("attempt-%03d", s.Attempt)
		if e = r.Mkdir(name, 0700); e != nil {
			return result, e
		}
		if e = syncDir(r); e != nil {
			return result, e
		}
		dir := filepath.Join(r.Name(), name)
		notify("configuration")
		if p.Version == TileVersion {
			if e = buildTiles(ctx, r, p, dir, input.Name(), c.EngineRoot, paths["java"], guard, func() { notify("native_execution") }); e != nil {
				return result, e
			}
		} else if p.Version == SearchVersion {
			if e = buildSearch(ctx, r, p, dir, input.Name(), c.EngineRoot, paths["bash"], guard, func() { notify("native_execution") }, notify, s.Key, in.SourceSHA); e != nil {
				return result, e
			}
		} else {
			if e = config(ctx, r, p, dir, paths, guard); e != nil {
				return result, e
			}
			notify("native_build")
			if e = native(ctx, r, p, dir, paths["valhalla_build_tiles"], []string{"-c", filepath.Join(dir, "valhalla.json"), "-j", "1", filepath.Join(input.Name(), "source.osm.pbf")}, io.Discard, guard, func() { notify("native_execution") }); e != nil {
				return result, e
			}
		}
		notify("build_verify")
		a, e := r.OpenRoot(name)
		if e != nil {
			return result, e
		}
		s.Files, e = inventory(ctx, a, p, true)
		a.Close()
		if e != nil {
			return result, e
		}
		if e = verifyOutput(p, s.Files); e != nil {
			return result, e
		}
		if e = checkpoint(r, &s, "paused", "built", ""); e != nil {
			return result, e
		}
		notify("build_checkpoint")
		if c.PauseAfterBuild {
			return Result{Status: "paused", Release: c.Release, Attempt: attempt}, nil
		}
	}
	notify("completion_verify")
	current, e := openInput()
	if e != nil {
		return result, e
	}
	if current.ManifestSHA != in.ManifestSHA {
		return result, fault("ENGINE_INPUT_MISMATCH")
	}
	if _, e = binaries(ctx, p); e != nil {
		return result, e
	}
	if p.Version == TileVersion {
		if e = tileResources(ctx, c.EngineRoot, p); e != nil {
			return result, e
		}
	} else if p.Version == SearchVersion {
		if e = searchResources(ctx, c.EngineRoot, p); e != nil {
			return result, e
		}
	}
	a, e := r.OpenRoot(fmt.Sprintf("attempt-%03d", s.Attempt))
	if e != nil {
		return result, e
	}
	files, e := inventory(ctx, a, p, true)
	a.Close()
	if e != nil {
		return result, e
	}
	if !sameTree(files, s.Files) {
		return result, fault("ENGINE_OUTPUT_CORRUPT")
	}
	if ctx.Err() != nil {
		return result, ctx.Err()
	}
	manifest := struct {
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
	}{p.Version, c.Release, in.ManifestSHA, in.SourceSHA, digest.Hex(c.Policy), p.Image, p.Binaries, s.Attempt, s.Files, false, false}
	raw, _ := json.Marshal(manifest)
	notify("completion")
	if e = publish(r, "build.json", raw); e != nil {
		return result, e
	}
	if s.Status != "succeeded" {
		if e = checkpoint(r, &s, "succeeded", "built", ""); e != nil {
			return result, e
		}
	}
	if ctx.Err() != nil {
		return result, ctx.Err()
	}
	return Result{Status: "built", Release: c.Release, Attempt: s.Attempt, ManifestSHA: digest.Hex(raw)}, nil
}

func SafeCause(e error) (string, string) {
	if errors.Is(e, os.ErrInvalid) {
		return "invalid_input", "INVALID_ENGINE_ARGUMENT"
	}
	if errors.Is(e, context.Canceled) {
		return "canceled", "CANCELLED"
	}
	if errors.Is(e, context.DeadlineExceeded) {
		return "timeout", "TIMEOUT"
	}
	if errors.Is(e, syscall.ENOSPC) {
		return "disk_full", "ENGINE_DISK_FULL"
	}
	var i *ingestion.Issue
	if errors.As(e, &i) {
		// Only fixed code values from this package or the prepared-input adapter.
		for _, code := range []string{"JOB_NOT_COMPLETE", "SOURCE_NOT_ADMITTED", "INVALID_ENGINE_ARGUMENT", "INVALID_ENGINE_POLICY", "INVALID_JOB_DOCUMENT", "JOB_DISK_QUOTA", "JOB_FILE_QUOTA", "ENGINE_WORKER_BUSY", "ENGINE_JOB_QUOTA", "ENGINE_RETRY_QUOTA", "ENGINE_BINARY_UNAVAILABLE", "ENGINE_IDENTITY_MISMATCH", "ENGINE_INPUT_MISMATCH", "ENGINE_JOB_IDENTITY_CONFLICT", "ENGINE_EXEC_FAILED", "ENGINE_BUILD_FAILED", "ENGINE_CONFIG_QUOTA", "ENGINE_CONFIG_INVALID", "ENGINE_OUTPUT_EMPTY", "ENGINE_OUTPUT_CORRUPT", "JOB_OUTPUT_CONFLICT", "JOB_NOT_FOUND", "JOB_CHECKPOINT_CORRUPT", "UNSAFE_JOB_WORKSPACE", "ENGINE_CHECKPOINT_FAILED", "JOB_HISTORY_QUOTA", "CHECKPOINT_CORRUPT", "PREPARATION_MISMATCH", "CANCELLED", "REGIONAL_BUDGET_EXCEEDED", "HASH_MISMATCH"} {
			if i.Code == code {
				return "refused", code
			}
		}
	}
	return "dependency", "ENGINE_UNAVAILABLE"
}
