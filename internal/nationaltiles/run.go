package nationaltiles

import (
	"bufio"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"io/fs"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"
)

type Config struct {
	Source, Profile, Output string
	// Water is the sea's shapes: the basemap needs them, the routing and search builds have none.
	Water            string
	Policy, Approval []byte
	PolicySHA        string
	Notify           func(string)
}

type Result struct {
	Status             string `json:"status"`
	RunID              string `json:"run_id"`
	SourceSHA          string `json:"source_sha256"`
	WaterSHA           string `json:"water_sha256"`
	ProfileSHA         string `json:"profile_sha256"`
	PolicySHA          string `json:"policy_sha256"`
	ArchiveSHA         string `json:"archive_sha256"`
	ArchiveBytes       int64  `json:"archive_bytes"`
	MemoryPeakBytes    int64  `json:"memory_peak_bytes"`
	ElapsedSeconds     int64  `json:"elapsed_seconds"`
	ProductionAdmitted bool   `json:"production_admitted"`
	Activated          bool   `json:"activated"`
	RejectedGeometries int    `json:"rejected_display_geometries"`
	RejectionSHA       string `json:"geometry_rejections_sha256,omitempty"`
	CacheSHA           string `json:"prepared_cache_sha256,omitempty"`
}

type Fault struct{ Code string }

func (f *Fault) Error() string { return f.Code }
func fault(code string) error  { return &Fault{code} }

func SafeCode(err error) string {
	var f *Fault
	if errors.As(err, &f) {
		return f.Code
	}
	if errors.Is(err, ErrApproval) {
		return "REVIEW_REQUIRED"
	}
	if errors.Is(err, ErrPolicy) {
		return "INVALID_POLICY"
	}
	if errors.Is(err, context.Canceled) || errors.Is(err, context.DeadlineExceeded) {
		return "CANCELLED_OR_DEADLINE"
	}
	return "DEPENDENCY_UNAVAILABLE"
}

func sum(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }

func openFile(path string, directory bool) (*os.File, error) {
	if !filepath.IsAbs(path) || filepath.Clean(path) != path {
		return nil, fault("UNSAFE_INPUT")
	}
	resolved, e := filepath.EvalSymlinks(path)
	if e != nil || resolved != path {
		return nil, fault("UNSAFE_INPUT")
	}
	f, e := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW|syscall.O_NONBLOCK, 0)
	if e != nil {
		return nil, fault("INPUT_UNAVAILABLE")
	}
	s, e := f.Stat()
	if e != nil || directory && !s.IsDir() || !directory && (!s.Mode().IsRegular() || s.Size() < 1) {
		f.Close()
		return nil, fault("UNSAFE_INPUT")
	}
	return f, nil
}

// input is one reviewed file a build reads: checked by hash before the build and again after it.
type input struct {
	path, sha string
	size      int64
	file      *os.File
}

type cancelReader struct {
	ctx context.Context
	r   io.Reader
}

func (r cancelReader) Read(b []byte) (int, error) {
	if e := r.ctx.Err(); e != nil {
		return 0, e
	}
	return r.r.Read(b)
}

func verify(ctx context.Context, f *os.File, size int64, expected string) error {
	s, e := f.Stat()
	if e != nil || s.Size() != size {
		return fault("INPUT_IDENTITY_CHANGED")
	}
	if _, e := f.Seek(0, 0); e != nil {
		return e
	}
	h := sha256.New()
	n, e := io.CopyBuffer(h, cancelReader{ctx, io.LimitReader(f, size+1)}, make([]byte, 65536))
	after, statErr := f.Stat()
	if e != nil {
		return e
	}
	if statErr != nil || !os.SameFile(s, after) || !s.ModTime().Equal(after.ModTime()) || after.Size() != size || n != size || hex.EncodeToString(h.Sum(nil)) != expected {
		return fault("INPUT_IDENTITY_CHANGED")
	}
	return nil
}

func mountedIdentity(path string, f *os.File) error {
	opened, e := f.Stat()
	current, err := os.Lstat(path)
	if e != nil || err != nil || !current.Mode().IsRegular() || !os.SameFile(opened, current) || opened.Size() != current.Size() || !opened.ModTime().Equal(current.ModTime()) {
		return fault("INPUT_IDENTITY_CHANGED")
	}
	resolved, err := filepath.EvalSymlinks(path)
	if err != nil || resolved != path {
		return fault("INPUT_IDENTITY_CHANGED")
	}
	return nil
}

func available(f *os.File) (int64, error) {
	var s syscall.Statfs_t
	if syscall.Fstatfs(int(f.Fd()), &s) != nil || s.Bsize < 1 || uint64(s.Bavail) > math.MaxInt64/uint64(s.Bsize) {
		return 0, fault("FILESYSTEM_MEASUREMENT_UNAVAILABLE")
	}
	return int64(uint64(s.Bavail) * uint64(s.Bsize)), nil
}

// Worker resources and every native argument come from this fixed recipe.
// The native shell only records bounded diagnostics and preserves its exit code.
func dockerArgs(p Policy, c Config, name string) []string {
	bounds := make([]string, 4)
	for i, n := range p.Bounds {
		bounds[i] = strconv.FormatFloat(n, 'g', -1, 64)
	}
	jvm := `java -Xmx` + strconv.Itoa(p.HeapMiB) + `m -XX:+ExitOnOutOfMemoryError -XX:+UseSerialGC -XX:MaxDirectMemorySize=268435456 -XX:ActiveProcessorCount=` + strconv.Itoa(p.CPUs) + ` -Duser.timezone=UTC -cp @/app/jib-classpath-file /profile/NationalMapsProfile.java`
	worker := jvm + ` "$@"; result=$?; `
	if p.SplitEncode {
		worker = jvm + ` "$@" --reuse-featuredb=true --prepare-only=true; result=$?; if [ "$result" = 0 ]; then if [ -f /output/prepare-cache.sha256 ] && [ ! -e /output/basemap.mbtiles ]; then ` + jvm + ` "$@" --reuse-featuredb=true --encode-only=true; result=$?; else result=4; fi; fi; `
	}
	worker += `cat /sys/fs/cgroup/memory.peak > /output/memory-peak.txt; cat /sys/fs/cgroup/memory.events > /output/memory-events.txt; exit "$result"`
	geometry := p.GeometryPolicy
	if geometry == "" {
		geometry = "reject"
	}
	args := containerArgs(p, c, name, "/profile/NationalMapsProfile.java", worker)
	for i := range args {
		if args[i] == "--entrypoint" {
			args = append(append(append([]string{}, args[:i]...), "--mount", "type=bind,src="+c.Water+",dst=/input/water.zip,readonly"), args[i:]...)
			break
		}
	}
	return append(args, "--osm-path=/input/source.osm.pbf", "--output=/output/basemap.mbtiles", "--tmpdir=/output/scratch", "--bounds="+strings.Join(bounds, ","), "--minzoom=0", "--maxzoom=14", "--threads="+strconv.Itoa(p.CPUs), "--mmap-temp=false", "--download=false", "--fetch-wikidata=false", "--mbtiles-cache-size=-65536", "--mbtiles-temp-store=FILE", "--geometry-policy="+geometry)
}

// Fixed resource envelope shared by the independently reviewed native recipes. --cpu-shares 2 is the kernel's lowest
// weight: --cpus bounds what a build may take, the weight makes it yield to every serving container that wants the CPU
// (P14-T018 run 20261218T170727Z: at equal weight a one-CPU build took the tile p95 from 79 to 208 ms).
func containerArgs(p Policy, c Config, name, target, worker string) []string {
	return []string{"run", "--name", name, "--label", "mapsservice.national.job=" + name, "--pull", "never", "--platform", "linux/arm64", "--network", "none", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true", "--memory", strconv.FormatInt(p.MemoryBytes, 10), "--memory-swap", strconv.FormatInt(p.MemoryBytes, 10), "--cpus", strconv.Itoa(p.CPUs), "--cpu-shares", "2", "--pids-limit", "256", "--log-driver", "none", "--tmpfs", "/tmp:rw,exec,size=268435456", "--mount", "type=bind,src=" + c.Source + ",dst=/input/source.osm.pbf,readonly", "--mount", "type=bind,src=" + c.Profile + ",dst=" + target + ",readonly", "--mount", "type=bind,src=" + c.Output + ",dst=/output", "--entrypoint", "/bin/sh", p.Image, "-c", worker, "worker"}
}

func geometryRejections(root *os.Root, p Policy) (int, string, error) {
	f, e := root.Open("geometry-rejections.ndjson")
	if os.IsNotExist(e) && p.GeometryPolicy != "quarantine" {
		return 0, "", nil
	}
	if e != nil {
		return 0, "", fault("GEOMETRY_REJECTION_REPORT_UNAVAILABLE")
	}
	defer f.Close()
	info, e := f.Stat()
	if e != nil || !info.Mode().IsRegular() || info.Size() > 32<<20 {
		return 0, "", fault("GEOMETRY_REJECTION_REPORT_INVALID")
	}
	h := sha256.New()
	scanner := bufio.NewScanner(io.TeeReader(io.LimitReader(f, (32<<20)+1), h))
	scanner.Buffer(make([]byte, 1024), 1024)
	count := 0
	seen := map[string]bool{}
	for scanner.Scan() {
		var row struct {
			Version   *int     `json:"schema_version"`
			Feature   string   `json:"feature_ref"`
			Cause     string   `json:"cause"`
			Rejected  []string `json:"rejected_layers"`
			Preserved []string `json:"preserved_layers"`
		}
		if decode(scanner.Bytes(), &row) != nil || !geometryReference.MatchString(row.Feature) || seen[row.Feature] {
			return 0, "", fault("GEOMETRY_REJECTION_REPORT_INVALID")
		}
		seen[row.Feature] = true
		var fields map[string]json.RawMessage
		if json.Unmarshal(scanner.Bytes(), &fields) != nil {
			return 0, "", fault("GEOMETRY_REJECTION_REPORT_INVALID")
		}
		if row.Version == nil || *row.Version != 2 || len(fields) != 5 || row.Cause != "UNSUPPORTED_DISPLAY_GEOMETRY" || len(row.Rejected) == 0 || row.Preserved == nil {
			return 0, "", fault("GEOMETRY_REJECTION_REPORT_INVALID")
		}
		layers := map[string]bool{}
		for index, list := range [][]string{row.Rejected, row.Preserved} {
			previous := ""
			for _, layer := range list {
				allowed := layer == "boundaries" || layer == "buildings" || layer == "land" || layer == "pois" || layer == "water" || (index == 1 && (layer == "roads" || layer == "labels"))
				if !allowed || layer <= previous || layers[layer] {
					return 0, "", fault("GEOMETRY_REJECTION_REPORT_INVALID")
				}
				previous, layers[layer] = layer, true
			}
		}
		if _, e := strconv.ParseInt(row.Feature[strings.LastIndex(row.Feature, ":")+1:], 10, 64); e != nil {
			return 0, "", fault("GEOMETRY_REJECTION_REPORT_INVALID")
		}
		count++
		if count > maxRejections || p.GeometryPolicy != "quarantine" {
			return 0, "", fault("GEOMETRY_REJECTION_REPORT_INVALID")
		}
	}
	if scanner.Err() != nil {
		return 0, "", fault("GEOMETRY_REJECTION_REPORT_INVALID")
	}
	return count, hex.EncodeToString(h.Sum(nil)), nil
}

func cleanEnv() []string {
	env := []string{}
	for _, value := range os.Environ() {
		key, _, _ := strings.Cut(value, "=")
		if key != "DOCKER_HOST" && key != "DOCKER_CONTEXT" && key != "JAVA_TOOL_OPTIONS" && key != "JDK_JAVA_OPTIONS" && key != "_JAVA_OPTIONS" && key != "CLASSPATH" {
			env = append(env, value)
		}
	}
	return env
}

func inspect(ctx context.Context, args ...string) ([]byte, error) {
	bounded, cancel := context.WithTimeout(ctx, 10*time.Second)
	defer cancel()
	cmd := exec.CommandContext(bounded, "docker", args...)
	cmd.Env = cleanEnv()
	var b limitedLog
	b.limit = Limit
	cmd.Stdout = &b
	cmd.Stderr = io.Discard
	if e := cmd.Run(); e != nil || b.exceeded {
		return nil, fault("ENGINE_INSPECTION_UNAVAILABLE")
	}
	return b.data, nil
}

type limitedLog struct {
	file     *os.File
	data     []byte
	bytes    int
	limit    int
	exceeded bool
}

func (b *limitedLog) Write(p []byte) (int, error) {
	if len(p) > b.limit-b.bytes {
		b.exceeded = true
		return 0, fault("NATIVE_LOG_QUOTA")
	}
	b.bytes += len(p)
	if b.file != nil {
		return b.file.Write(p)
	}
	b.data = append(b.data, p...)
	return len(p), nil
}

func within(ctx context.Context, root *os.Root, dir *os.File, p Policy) error {
	var size int64
	files := 0
	e := fs.WalkDir(root.FS(), ".", func(name string, entry os.DirEntry, e error) error {
		if e != nil {
			return fault("WORKSPACE_UNAVAILABLE")
		}
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if entry.Type()&os.ModeSymlink != 0 {
			return fault("UNSAFE_WORKSPACE")
		}
		if entry.IsDir() {
			return nil
		}
		info, e := entry.Info()
		if e != nil || !info.Mode().IsRegular() {
			return fault("UNSAFE_WORKSPACE")
		}
		files++
		if files > p.MaxFiles || info.Size() > p.DiskBytes-size {
			return fault("JOB_DISK_QUOTA")
		}
		size += info.Size()
		return nil
	})
	if e != nil {
		return e
	}
	free, e := available(dir)
	if e != nil {
		return e
	}
	if free < p.ReserveBytes {
		return fault("HOST_RESERVE_REACHED")
	}
	return nil
}

// Run accepts only a new, private output directory and never overwrites an old
// attempt. Retry uses a new path; interrupted native stages are not resumed.
func Run(parent context.Context, c Config) (result *Result, err error) {
	p, err := DecodePolicy(c.Policy)
	if err != nil || c.PolicySHA != sum(c.Policy) {
		return nil, ErrPolicy
	}
	if _, err := DecodeApproval(c.Approval, c.PolicySHA, p, time.Now().UTC()); err != nil {
		return nil, err
	}
	value, e := runNative(parent, c, p, dockerArgs, sealBasemap)
	if e != nil {
		return nil, e
	}
	return value.(*Result), nil
}

type outputSealer func(context.Context, *os.Root, Policy, Config, string, time.Time, int64) (any, error)

func runNative(parent context.Context, c Config, p Policy, args func(Policy, Config, string) []string, seal outputSealer) (result any, err error) {
	ctx, cancel := context.WithTimeout(parent, time.Duration(p.TimeoutSeconds)*time.Second)
	defer cancel()
	notify := func(stage string) {
		if c.Notify != nil {
			c.Notify(stage)
		}
	}
	notify("verify_inputs")
	if (c.Water == "") != (p.WaterSHA == "") {
		return nil, fault("UNSAFE_INPUT")
	}
	inputs := []*input{{path: c.Source, size: p.SourceBytes, sha: p.SourceSHA}, {path: c.Profile, sha: p.ProfileSHA}}
	if c.Water != "" {
		inputs = append(inputs, &input{path: c.Water, size: p.WaterBytes, sha: p.WaterSHA})
	}
	for _, in := range inputs {
		if in.file, err = openFile(in.path, false); err != nil {
			return nil, err
		}
		defer in.file.Close()
		if in.path == c.Profile {
			info, e := in.file.Stat()
			if e != nil || info.Size() > Limit {
				return nil, fault("PROFILE_QUOTA")
			}
			in.size = info.Size()
		}
		if err := verify(ctx, in.file, in.size, in.sha); err != nil {
			return nil, err
		}
	}
	if !filepath.IsAbs(c.Output) || filepath.Clean(c.Output) != c.Output || strings.ContainsAny(c.Output+c.Source+c.Profile+c.Water, ",\n\r") || c.Output == filepath.Dir(c.Source) || c.Output == filepath.Dir(c.Profile) || c.Output == filepath.Dir(c.Water) {
		return nil, fault("UNSAFE_OUTPUT")
	}
	outputParent, err := openFile(filepath.Dir(c.Output), true)
	if err != nil {
		return nil, err
	}
	defer outputParent.Close()
	free, err := available(outputParent)
	if err != nil || free < p.DiskBytes+p.ReserveBytes {
		return nil, fault("INSUFFICIENT_HOST_CAPACITY")
	}
	endpoint, err := inspect(ctx, "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
	if err != nil || !strings.HasPrefix(strings.TrimSpace(string(endpoint)), "unix://") || os.Getenv("DOCKER_HOST") != "" || os.Getenv("DOCKER_CONTEXT") != "" {
		return nil, fault("LOCAL_DOCKER_REQUIRED")
	}
	engine, err := inspect(ctx, "info", "--format", "{{.MemTotal}}")
	engineMemory, parseErr := strconv.ParseInt(strings.TrimSpace(string(engine)), 10, 64)
	if err != nil || parseErr != nil || engineMemory < p.MemoryBytes+(1<<30) {
		return nil, fault("INSUFFICIENT_ENGINE_MEMORY")
	}
	if _, err := inspect(ctx, "image", "inspect", "--format", "{{.Id}}", p.Image); err != nil {
		return nil, fault("PINNED_IMAGE_UNAVAILABLE")
	}
	for _, in := range inputs {
		if e := mountedIdentity(in.path, in.file); e != nil {
			return nil, e
		}
	}
	if err := os.Mkdir(c.Output, 0700); err != nil {
		return nil, fault("OUTPUT_CONFLICT")
	}
	root, err := os.OpenRoot(c.Output)
	if err != nil {
		return nil, err
	}
	defer root.Close()
	var random [16]byte
	if _, err := rand.Read(random[:]); err != nil {
		return nil, err
	}
	id := hex.EncodeToString(random[:])
	name := "maps-national-" + id
	started := time.Now()
	write := func(name string, value any) error {
		raw, e := json.MarshalIndent(value, "", "  ")
		if e != nil {
			return e
		}
		f, e := root.OpenFile(name, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			return e
		}
		defer f.Close()
		if _, e := f.Write(append(raw, '\n')); e != nil {
			return e
		}
		return f.Sync()
	}
	defer func() {
		// Inspect the exact label before stopping/removing only this owned job.
		cleanup, stop := context.WithTimeout(context.Background(), 20*time.Second)
		defer stop()
		label, e := inspect(cleanup, "inspect", "--format", "{{index .Config.Labels \"mapsservice.national.job\"}}", name)
		if e == nil && strings.TrimSpace(string(label)) == name {
			// Preserve finite native exit diagnostics before retiring this exact
			// container; arbitrary Docker Error text never enters public logs.
			stateRaw, stateErr := inspect(cleanup, "inspect", "--format", "{{json .State}}", name)
			var state struct {
				ExitCode  int  `json:"ExitCode"`
				OOMKilled bool `json:"OOMKilled"`
				Running   bool `json:"Running"`
			}
			if stateErr == nil && json.Unmarshal(stateRaw, &state) == nil {
				_ = write("native-exit.json", map[string]any{"run_id": id, "exit_code": state.ExitCode, "oom_killed": state.OOMKilled, "running_before_cleanup": state.Running, "elapsed_seconds": time.Since(started).Seconds()})
				if err != nil && SafeCode(err) == "ENGINE_BUILD_FAILED" && outOfMemory(p, state.ExitCode, state.OOMKilled) {
					err = fault("ENGINE_MEMORY_LIMIT")
				}
			}
			_, _ = inspect(cleanup, "stop", "--time", "2", name)
			if _, e := inspect(cleanup, "rm", "-f", name); e != nil && err == nil {
				err = fault("OWNED_CLEANUP_FAILED")
				result = nil
			}
		}
		if err != nil {
			_ = write("failure.json", map[string]any{"run_id": id, "code": SafeCode(err), "elapsed_seconds": time.Since(started).Seconds(), "source_sha256": p.SourceSHA, "policy_sha256": c.PolicySHA, "activated": false})
		}
	}()
	if err := write("pins.json", map[string]any{"run_id": id, "source_sha256": p.SourceSHA, "water_sha256": p.WaterSHA, "profile_sha256": p.ProfileSHA, "policy_sha256": c.PolicySHA, "approval_sha256": sum(c.Approval), "engine_image": p.Image}); err != nil {
		return nil, err
	}
	logfile, err := root.OpenFile("native.log", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return nil, err
	}
	defer logfile.Close()
	log := &limitedLog{file: logfile, limit: 8 << 20}
	notify("native_build")
	child, stop := context.WithCancel(ctx)
	defer stop()
	cmd := exec.CommandContext(child, "docker", args(p, c, name)...)
	cmd.Env = cleanEnv()
	cmd.Stdout, cmd.Stderr = log, log
	cmd.WaitDelay = 3 * time.Second
	if err := cmd.Start(); err != nil {
		return nil, fault("ENGINE_EXEC_FAILED")
	}
	done := make(chan error, 1)
	go func() { done <- cmd.Wait() }()
	ticker := time.NewTicker(time.Second)
	defer ticker.Stop()
	for running := true; running; {
		select {
		case e := <-done:
			if ctx.Err() != nil {
				return nil, ctx.Err()
			}
			if e != nil {
				return nil, fault("ENGINE_BUILD_FAILED")
			}
			running = false
		case <-ticker.C:
			if e := within(ctx, root, outputParent, p); e != nil {
				stop()
				<-done
				return nil, e
			}
		}
	}
	if err := within(ctx, root, outputParent, p); err != nil {
		return nil, err
	}
	if p.Version == RoutingVersion {
		notify("seal_graph")
	} else {
		notify("seal_archive")
	}
	peak, err := nativeMemory(root, p.MemoryBytes)
	if err != nil {
		return nil, err
	}
	for _, in := range inputs {
		if err := verify(ctx, in.file, in.size, in.sha); err != nil {
			return nil, err
		}
		if e := mountedIdentity(in.path, in.file); e != nil {
			return nil, e
		}
	}
	result, err = seal(ctx, root, p, c, id, started, peak)
	if err != nil {
		return nil, err
	}
	if err := write("build.json", result); err != nil {
		return nil, err
	}
	return result, nil
}

// memoryOvershoot is how far memory.peak may pass the container's limit. memory.peak counts file cache, so a long build
// always fills its limit, and the kernel charges a page before it reclaims one: a finished national build read one page
// over 4 GiB with no OOM kill (P14-T018 calibration, 18 December 2026). A peak further over means no limit was applied.
const memoryOvershoot = 16 << 20

// nativeMemory returns the worker's memory peak. The kernel enforces the limit, so its OOM kills decide whether the
// build ran out of memory; the peak only has to agree that the limit was in force.
func nativeMemory(root *os.Root, limit int64) (int64, error) {
	read := func(name string) (string, bool) {
		f, err := root.Open(name)
		if err != nil {
			return "", false
		}
		defer f.Close()
		raw, err := io.ReadAll(io.LimitReader(f, 1025))
		return string(raw), err == nil && len(raw) <= 1024
	}
	text, ok := read("memory-peak.txt")
	peak, err := strconv.ParseInt(strings.TrimSpace(text), 10, 64)
	if !ok || err != nil || peak < 1 || peak > limit+memoryOvershoot {
		return 0, fault("MEMORY_MEASUREMENT_INVALID")
	}
	events, ok := read("memory-events.txt")
	kills := int64(-1)
	for _, line := range strings.Split(events, "\n") {
		if value, found := strings.CutPrefix(line, "oom_kill "); found {
			if n, err := strconv.ParseInt(value, 10, 64); err == nil {
				kills = n
			}
		}
	}
	if !ok || kills < 0 {
		return 0, fault("MEMORY_MEASUREMENT_INVALID")
	}
	if kills > 0 {
		return 0, fault("ENGINE_MEMORY_LIMIT")
	}
	return peak, nil
}

func sealBasemap(ctx context.Context, root *os.Root, p Policy, c Config, id string, started time.Time, peak int64) (any, error) {
	f, err := root.Open("basemap.mbtiles")
	if err != nil {
		return nil, fault("ARCHIVE_UNAVAILABLE")
	}
	defer f.Close()
	stat, err := f.Stat()
	if err != nil || !stat.Mode().IsRegular() || stat.Size() < 16 || stat.Size() > p.ArchiveBytes {
		return nil, fault("ARCHIVE_QUOTA")
	}
	var header [16]byte
	if _, err := io.ReadFull(f, header[:]); err != nil || string(header[:]) != "SQLite format 3\x00" {
		return nil, fault("ARCHIVE_CORRUPT")
	}
	f.Seek(0, 0)
	h := sha256.New()
	if _, err := io.CopyBuffer(h, cancelReader{ctx, f}, make([]byte, 65536)); err != nil {
		return nil, err
	}
	rejected, rejectionSHA, err := geometryRejections(root, p)
	if err != nil {
		return nil, err
	}
	if rejected > p.MaxRejected {
		return nil, fault("GEOMETRY_REJECTIONS_ABOVE_REVIEW")
	}
	result := &Result{Status: "native_built_pending_cartographic_qa", RunID: id, SourceSHA: p.SourceSHA, WaterSHA: p.WaterSHA, ProfileSHA: p.ProfileSHA, PolicySHA: c.PolicySHA, ArchiveSHA: hex.EncodeToString(h.Sum(nil)), ArchiveBytes: stat.Size(), MemoryPeakBytes: peak, ElapsedSeconds: int64(time.Since(started).Seconds())}
	result.RejectedGeometries, result.RejectionSHA = rejected, rejectionSHA
	if p.SplitEncode {
		cache, e := root.ReadFile("prepare-cache.sha256")
		verified, ve := root.ReadFile("encode-cache-verified.txt")
		if e != nil || ve != nil || len(cache) < 1 || len(cache) > 1000000 || string(verified) != sum(cache) {
			return nil, fault("PREPARED_CACHE_IDENTITY_INVALID")
		}
		result.CacheSHA = sum(cache)
	}
	return result, nil
}

// jvmOutOfMemoryExit is the JVM's exit code under -XX:+ExitOnOutOfMemoryError (dockerArgs).
const jvmOutOfMemoryExit = 3

// outOfMemory reports a failed build that ran out of memory: the kernel killed it, or the basemap recipe's JVM
// exhausted its heap inside the container's limit.
func outOfMemory(p Policy, exitCode int, oomKilled bool) bool {
	return oomKilled || p.Version == Version && exitCode == jvmOutOfMemoryExit
}
