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
// cancelled/deadline/quota call kills and waits for its entire process group, and
// nothing that an engine started outlives it.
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
		endGroup(cmd.Process.Pid)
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
			endGroup(cmd.Process.Pid) // whatever the engine started and left
			if ctx.Err() != nil {
				return ctx.Err()
			}
			if e != nil {
				return fault("ENGINE_BUILD_FAILED")
			}
			return withinBudget(ctx, root, p)
		case <-ticker.C:
			if e := withinBudget(ctx, root, p); e != nil {
				cancel()
				<-done
				endGroup(cmd.Process.Pid)
				return e
			}
		}
	}
}

// endGroup kills the process group of an engine that has ended until nobody is left in it. One signal is not enough: a child
// that is born while the group is killed can miss it, and it may hold no pipe that would show it. A group that cannot
// end within the time limit (a zombie that nobody collects) is left, as after the one signal.
// The engine itself can survive the one signal too: on a busy Mac 9 of 200 cancelled ones lived until WaitDelay ended.
func endGroup(group int) {
	for limit := time.Now().Add(2 * time.Second); time.Now().Before(limit); time.Sleep(5 * time.Millisecond) {
		if errors.Is(syscall.Kill(-group, syscall.SIGKILL), syscall.ESRCH) {
			return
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

// job is one run of a builder over its own locked output folder.
type job struct {
	ctx     context.Context
	c       Config
	p       Policy
	engine  engine
	input   *os.Root
	in      *ingestion.RegionalBuildInput
	paths   map[string]string
	guard   *os.File
	root    *os.Root // the folder of this release
	state   State
	attempt int
	closers []func() error
}

func (j *job) notify(stage string) {
	if j.c.Notify != nil {
		j.c.Notify(stage, j.attempt)
	}
}

func (j *job) onClose(f func() error) { j.closers = append(j.closers, f) }

func (j *job) close() {
	for i := len(j.closers) - 1; i >= 0; i-- {
		_ = j.closers[i]()
	}
}

// Run builds one release with the engine that the policy names, or continues it from its last checkpoint.
func Run(parent context.Context, c Config) (Result, error) {
	c.Prepared, _ = filepath.Abs(c.Prepared)
	c.Output, _ = filepath.Abs(c.Output)
	p, e := LoadPolicy(c.Policy)
	if e != nil {
		return Result{}, e
	}
	if !ingestion.ReleaseID.MatchString(c.Release) || !disjoint(c.Prepared, c.Output) {
		return Result{}, fault("INVALID_ENGINE_ARGUMENT")
	}
	ctx, cancel := context.WithTimeout(parent, time.Duration(p.TimeoutSeconds)*time.Second)
	defer cancel()
	j := &job{ctx: ctx, c: c, p: p, engine: engineOf(p)}
	defer j.close()
	if e = j.openInputs(); e != nil {
		return Result{}, e
	}
	if e = j.openWorkspace(); e != nil {
		return Result{}, e
	}
	if e = j.openState(); e != nil {
		return Result{}, e
	}
	result, e := j.advance()
	if e != nil {
		return Result{}, j.failed(e)
	}
	return result, nil
}

// failed keeps the code of a failure in the checkpoint, unless the job never began or is already sealed.
func (j *job) failed(cause error) error {
	if j.state.Event > 0 && j.state.Status != "succeeded" {
		_, code := SafeCause(cause)
		if checkpoint(j.root, &j.state, "failed", j.state.Phase, code) != nil {
			return fault("ENGINE_CHECKPOINT_FAILED")
		}
	}
	return cause
}

// openInputs verifies the prepared input, the identity of the native programs and what the engine reads.
func (j *job) openInputs() (e error) {
	if j.input, e = os.OpenRoot(j.c.Prepared); e != nil {
		return e
	}
	j.onClose(j.input.Close)
	j.notify("input")
	if j.in, e = j.readInput(); e != nil {
		return e
	}
	j.notify("engine_identity")
	if j.paths, e = binaries(j.ctx, j.p); e != nil {
		return e
	}
	return j.engine.open(j)
}

func (j *job) readInput() (*ingestion.RegionalBuildInput, error) {
	in, e := ingestion.OpenRegionalBuildInput(j.ctx, j.input)
	if e != nil {
		return nil, e
	}
	in.File.Close()
	if in.Release != j.c.Release || in.Bytes > 64<<20 || in.Elements > 2000000 {
		return nil, fault("ENGINE_INPUT_MISMATCH")
	}
	return in, nil
}

// openWorkspace locks the output folder and opens the folder of this release in it.
func (j *job) openWorkspace() error {
	out, e := os.OpenRoot(j.c.Output)
	if e != nil {
		return e
	}
	j.onClose(out.Close)
	if j.guard, e = lock(out, "workspace.lock"); e != nil {
		return e
	}
	j.onClose(j.guard.Close)
	jobs, e := countJobs(out)
	if e != nil {
		return e
	}
	if !j.c.Resume {
		if jobs >= 32 {
			return fault("ENGINE_JOB_QUOTA")
		}
		if e = out.Mkdir(j.c.Release, 0700); e != nil {
			return fault("JOB_OUTPUT_CONFLICT")
		}
		if e = syncDir(out); e != nil {
			return e
		}
	}
	if j.root, e = out.OpenRoot(j.c.Release); e != nil {
		return fault("JOB_NOT_FOUND")
	}
	j.onClose(j.root.Close)
	return nil
}

// countJobs refuses an output folder that holds anything but the lock and the folders of releases.
func countJobs(out *os.Root) (int, error) {
	entries, e := fs.ReadDir(out.FS(), ".")
	if e != nil {
		return 0, e
	}
	jobs := 0
	for _, v := range entries {
		if v.Name() == "workspace.lock" {
			continue
		}
		info, e := out.Lstat(v.Name())
		if e != nil || !ingestion.ReleaseID.MatchString(v.Name()) || !info.IsDir() {
			return 0, fault("UNSAFE_JOB_WORKSPACE")
		}
		jobs++
	}
	return jobs, nil
}

// openState reads the checkpoint, which must be of exactly this input, policy and release, or begins one.
func (j *job) openState() error {
	j.notify("checkpoint_verify")
	s, e := load(j.root)
	if e != nil {
		return e
	}
	fresh := State{Version: j.p.Version, Release: j.c.Release, Prepared: j.in.ManifestSHA, Source: j.in.SourceSHA, Policy: digest.Hex(j.c.Policy)}
	fresh.Key = jobKey(fresh)
	if s.Event == 0 {
		if j.c.Resume {
			return fault("JOB_CHECKPOINT_CORRUPT")
		}
		s = fresh
	} else if s.Version != fresh.Version || s.Key != fresh.Key || s.Release != fresh.Release || s.Prepared != fresh.Prepared || s.Source != fresh.Source || s.Policy != fresh.Policy {
		return fault("ENGINE_JOB_IDENTITY_CONFLICT")
	}
	j.state, j.attempt = s, s.Attempt
	return withinBudget(j.ctx, j.root, j.p)
}

func jobKey(s State) string {
	return digest.Hex([]byte(s.Version + "\n" + s.Release + "\n" + s.Prepared + "\n" + s.Policy))
}

// advance does what the checkpoint leaves open: the native build, then the sealed manifest.
func (j *job) advance() (Result, error) {
	if j.state.Phase != "built" && j.state.Status != "succeeded" {
		if e := j.build(); e != nil {
			return Result{}, e
		}
		if j.c.PauseAfterBuild {
			return Result{Status: "paused", Release: j.c.Release, Attempt: j.attempt}, nil
		}
	}
	return j.complete()
}

func (j *job) checkpoint(status, phase, code string) error {
	return checkpoint(j.root, &j.state, status, phase, code)
}

// build runs one more attempt in a folder of its own and seals the files that it left.
func (j *job) build() error {
	if j.state.Status == "running" {
		if e := j.checkpoint("interrupted", j.state.Phase, "PREVIOUS_WORKER_EXITED"); e != nil {
			return e
		}
	}
	if j.state.Attempt >= j.p.Attempts {
		return fault("ENGINE_RETRY_QUOTA")
	}
	j.state.Attempt++
	j.attempt = j.state.Attempt
	j.state.Files = nil
	if e := j.checkpoint("running", "native_build", ""); e != nil {
		return e
	}
	if e := j.root.Mkdir(j.attemptName(), 0700); e != nil {
		return e
	}
	if e := syncDir(j.root); e != nil {
		return e
	}
	j.notify("configuration")
	if e := j.engine.build(j, filepath.Join(j.root.Name(), j.attemptName())); e != nil {
		return e
	}
	j.notify("build_verify")
	files, e := j.inventory()
	j.state.Files = files // what was read before a failure stays in its checkpoint
	if e != nil {
		return e
	}
	if e = verifyOutput(j.p, files); e != nil {
		return e
	}
	if e = j.checkpoint("paused", "built", ""); e != nil {
		return e
	}
	j.notify("build_checkpoint")
	return nil
}

func (j *job) attemptName() string { return fmt.Sprintf("attempt-%03d", j.state.Attempt) }

func (j *job) inventory() (map[string]File, error) {
	a, e := j.root.OpenRoot(j.attemptName())
	if e != nil {
		return nil, e
	}
	defer a.Close()
	return inventory(j.ctx, a, j.p, true)
}

// complete verifies every input and output once more, then publishes the manifest.
func (j *job) complete() (Result, error) {
	j.notify("completion_verify")
	current, e := j.readInput()
	if e != nil {
		return Result{}, e
	}
	if current.ManifestSHA != j.in.ManifestSHA {
		return Result{}, fault("ENGINE_INPUT_MISMATCH")
	}
	if _, e = binaries(j.ctx, j.p); e != nil {
		return Result{}, e
	}
	if e = j.engine.resources(j); e != nil {
		return Result{}, e
	}
	files, e := j.inventory()
	if e != nil {
		return Result{}, e
	}
	if !sameTree(files, j.state.Files) {
		return Result{}, fault("ENGINE_OUTPUT_CORRUPT")
	}
	if j.ctx.Err() != nil {
		return Result{}, j.ctx.Err()
	}
	raw, _ := json.Marshal(CompletedManifest{j.p.Version, j.c.Release, j.in.ManifestSHA, j.in.SourceSHA, digest.Hex(j.c.Policy), j.p.Image, j.p.Binaries, j.state.Attempt, j.state.Files, false, false})
	j.notify("completion")
	if e = publish(j.root, "build.json", raw); e != nil {
		return Result{}, e
	}
	if j.state.Status != "succeeded" {
		if e = j.checkpoint("succeeded", "built", ""); e != nil {
			return Result{}, e
		}
	}
	if j.ctx.Err() != nil {
		return Result{}, j.ctx.Err()
	}
	return Result{Status: "built", Release: j.c.Release, Attempt: j.state.Attempt, ManifestSHA: digest.Hex(raw)}, nil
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
