package releasestartup

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"

	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/routinggraph"
)

// ManagedGraphConfig opts into one foreground Valhalla in the host's own Linux
// process/filesystem namespace. v1 uses the existing sealed /data recipe and
// fixed argv. v2 permits separately pinned runtime relocation and retained
// engines. Neither version adopts a URL/PID or manages analysis/other providers.
type ManagedGraphConfig struct {
	Version          int    `json:"version"`
	LeaseDirectory   string `json:"lease_directory"`
	ReleaseSetSHA256 string `json:"release_set_sha256"`
	GraphRelease     string `json:"graph_release"`
	Executable       string `json:"executable"`
	ExecutableSHA256 string `json:"executable_sha256"`
	RuntimeFile      string `json:"runtime_file,omitempty"`
	RuntimeSHA256    string `json:"runtime_sha256,omitempty"`
}

func shaValid(s string) bool { return len(s) == 64 && strings.Trim(s, "0123456789abcdef") == "" }

func (c Config) validateManagedGraph() error {
	m := c.ManagedGraph
	if m == nil || c.Mode != "engineering" || c.Analysis != nil || !shaValid(m.ReleaseSetSHA256) || !strings.HasPrefix(m.GraphRelease, "sha256:") || !shaValid(strings.TrimPrefix(m.GraphRelease, "sha256:")) || !shaValid(m.ExecutableSHA256) || filepath.Base(m.Executable) != "valhalla_service" {
		return ErrConfiguration
	}
	switch m.Version {
	case 1:
		if c.Retained != nil || c.GraphDirectory != "/data" || c.GraphEngineURL != "http://127.0.0.1:8002" || m.RuntimeFile != "" || m.RuntimeSHA256 != "" {
			return ErrConfiguration
		}
	case 2:
		if managedPort(c) == 0 || !shaValid(m.RuntimeSHA256) || !filepath.IsAbs(m.RuntimeFile) || filepath.Clean(m.RuntimeFile) != m.RuntimeFile || c.GraphDirectory == "/" {
			return ErrConfiguration
		}
		for _, name := range []string{c.GraphDirectory, m.LeaseDirectory, m.Executable, c.DatabaseFile, c.CursorKeyFile} {
			if overlaps(m.RuntimeFile, name) {
				return ErrConfiguration
			}
		}
	default:
		return ErrConfiguration
	}
	for _, name := range []string{m.LeaseDirectory, m.Executable} {
		if !filepath.IsAbs(name) || filepath.Clean(name) != name || name == "/" {
			return ErrConfiguration
		}
	}
	// A control store must never overlap payloads, credentials or executable.
	for _, name := range []string{c.WebDirectory, c.DatabaseFile, c.CursorKeyFile, c.DescriptorsDirectory, c.GraphDirectory, c.ProfileCorpusFile, c.MapDirectory, c.AssetsDirectory, c.SearchDirectory, m.Executable} {
		if overlaps(m.LeaseDirectory, name) {
			return ErrConfiguration
		}
	}
	if c.Controls != nil {
		for _, name := range []string{c.Controls.DatabaseFile, c.Controls.CatalogueFile, c.Controls.LegalityFile} {
			if overlaps(m.LeaseDirectory, name) {
				return ErrConfiguration
			}
		}
	}
	return nil
}

func digest(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func managedPort(c Config) int {
	if c.ManagedGraph == nil || c.ManagedGraph.Version == 1 {
		return 8002
	}
	for port := 18002; port <= 18005; port++ {
		if c.GraphEngineURL == "http://127.0.0.1:"+strconv.Itoa(port) {
			return port
		}
	}
	return 0
}

// Retained managed engines use one persistent physical lock namespace. A
// different control root would let two readers bypass each other's fences.
func (c Config) validateManagedTopology() error {
	bundles := []Config{c}
	for hash, previous := range c.Retained {
		if c.ManagedGraph != nil && c.ManagedGraph.Version == 2 && hash == c.ManagedGraph.ReleaseSetSHA256 {
			return ErrConfiguration
		}
		if previous.ManagedGraph != nil && previous.ManagedGraph.ReleaseSetSHA256 != hash {
			return ErrConfiguration
		}
		bundles = append(bundles, previous)
	}
	ports, runtimes := map[int]bool{}, map[string]bool{}
	control := ""
	for _, v := range bundles {
		m := v.ManagedGraph
		if m == nil {
			continue
		}
		if len(bundles) > 1 && m.Version != 2 || ports[managedPort(v)] || runtimes[m.RuntimeFile] {
			return ErrConfiguration
		}
		ports[managedPort(v)], runtimes[m.RuntimeFile] = true, true
		if control != "" && control != m.LeaseDirectory {
			return ErrConfiguration
		}
		control = m.LeaseDirectory
		for _, other := range bundles {
			for _, name := range []string{other.GraphDirectory, other.ProfileCorpusFile, other.MapDirectory, other.AssetsDirectory, other.SearchDirectory, other.DescriptorsDirectory, other.WebDirectory, other.DatabaseFile, other.CursorKeyFile} {
				if overlaps(control, name) {
					return ErrConfiguration
				}
			}
			if other.ManagedGraph == nil && other.GraphEngineURL == v.GraphEngineURL {
				return ErrConfiguration
			}
		}
	}
	return nil
}

// Runtime JSON may relocate only these exact fields of the sealed recipe. All
// costing, limits, shutdown timing, actions and other fields must stay equal.
// Original bytes/manifests are never rewritten or assigned another identity.
func managedRuntime(c Config, sealed, runtime []byte) error {
	decode := func(raw []byte) (map[string]any, error) {
		var out map[string]any
		// Reject duplicate keys before comparing the complete documents.
		if !json.Valid(raw) || len(raw) > routinggraph.MetadataLimit {
			return nil, ErrConfiguration
		}
		d := json.NewDecoder(bytes.NewReader(raw))
		d.UseNumber()
		if d.Decode(&out) != nil || out == nil || uniqueRuntimeJSON(raw) != nil {
			return nil, ErrConfiguration
		}
		return out, nil
	}
	expected, err := decode(sealed)
	if err != nil {
		return err
	}
	actual, err := decode(runtime)
	if err != nil {
		return err
	}
	// Only known file fields relocate; an unknown /data field must fail closed.
	for _, field := range []struct{ group, key string }{{"additional_data", "elevation"}, {"mjolnir", "tile_dir"}, {"mjolnir", "admin"}, {"mjolnir", "landmarks"}, {"mjolnir", "timezone"}, {"mjolnir", "transit_dir"}, {"mjolnir", "transit_feeds_dir"}} {
		if group, ok := expected[field.group].(map[string]any); ok {
			if text, ok := group[field.key].(string); ok && strings.HasPrefix(text, "/data/") {
				group[field.key] = c.GraphDirectory + strings.TrimPrefix(text, "/data")
			}
		}
	}
	port := strconv.Itoa(managedPort(c))
	set := func(group, key, value string) bool {
		parent, ok := expected[group].(map[string]any)
		if !ok {
			return false
		}
		service, ok := parent["service"].(map[string]any)
		if !ok {
			return false
		}
		if _, ok := service[key].(string); !ok {
			return false
		}
		service[key] = value
		return true
	}
	if !set("httpd", "listen", "tcp://127.0.0.1:"+port) || !set("httpd", "interrupt", "ipc:///tmp/maps-managed-"+port+"-interrupt") || !set("httpd", "loopback", "ipc:///tmp/maps-managed-"+port+"-loopback") {
		return ErrConfiguration
	}
	for _, group := range []string{"loki", "thor", "odin", "meili"} {
		if !set(group, "proxy", "ipc:///tmp/maps-managed-"+port+"-"+group) {
			return ErrConfiguration
		}
	}
	if !reflect.DeepEqual(expected, actual) {
		return ErrConfiguration
	}
	return nil
}

func uniqueRuntimeJSON(raw []byte) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	var scan func(int) error
	scan = func(depth int) error {
		if depth > 32 {
			return ErrConfiguration
		}
		token, err := d.Token()
		if err != nil {
			return ErrConfiguration
		}
		if token == json.Delim('{') {
			seen := map[string]bool{}
			for d.More() {
				key, err := d.Token()
				text, ok := key.(string)
				if err != nil || !ok || seen[text] {
					return ErrConfiguration
				}
				seen[text] = true
				if scan(depth+1) != nil {
					return ErrConfiguration
				}
			}
			_, err = d.Token()
		} else if token == json.Delim('[') {
			for d.More() {
				if scan(depth+1) != nil {
					return ErrConfiguration
				}
			}
			_, err = d.Token()
		}
		return err
	}
	return scan(0)
}

func overlaps(a, b string) bool {
	return a == b || strings.HasPrefix(a, b+"/") || strings.HasPrefix(b, a+"/")
}

type managedGraph struct {
	process *nativelease.Process
	store   *nativelease.Store
	mu      sync.Mutex
	closed  bool
	port    int
}

// stop reports refusal and retains ownership on timeout; a later explicit call
// can confirm reap and close the control handle. Payloads/lock files remain.
func (m *managedGraph) stop(ctx context.Context) error {
	m.mu.Lock()
	defer m.mu.Unlock()
	if m.closed {
		return nil
	}
	if err := m.process.Stop(ctx); err != nil {
		return err
	}
	if err := m.store.Close(); err != nil {
		return nativelease.ErrIntegrity
	}
	m.closed = true
	return nil
}

// guardProbe binds every successful graph projection to this exact live
// child, including after the native operation. An endpoint replacement after
// startup cannot become an owned backend merely by replaying the same canary.
func (m *managedGraph) guardProbe(probe func(context.Context) (routinggraph.Proof, error)) func(context.Context) (routinggraph.Proof, error) {
	return func(ctx context.Context) (routinggraph.Proof, error) {
		if ctx.Err() != nil || m.process.OwnsTCPPort(uint16(m.port)) != nil {
			return routinggraph.Proof{}, routinggraph.ErrUnavailable
		}
		proof, err := probe(ctx)
		if err != nil {
			return routinggraph.Proof{}, err
		}
		if ctx.Err() != nil || m.process.OwnsTCPPort(uint16(m.port)) != nil {
			return routinggraph.Proof{}, routinggraph.ErrUnavailable
		}
		return proof, nil
	}
}

func startManagedGraph(ctx context.Context, c Config, setSHA string) (managed *managedGraph, err error) {
	started := time.Now()
	stage := "configuration"
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	defer func() {
		if err != nil {
			cause := "dependency_unavailable"
			if errors.Is(err, ErrConfiguration) || errors.Is(err, nativelease.ErrIntegrity) {
				cause = "input_integrity"
			}
			if errors.Is(err, nativelease.ErrExit) {
				cause = "child_exit_unsuccessful"
			}
			if ctx.Err() != nil || errors.Is(err, nativelease.ErrContext) {
				cause = "context_unavailable"
			}
			log.Error("managed_graph_failed", "operation", "managed_graph_start", "stage", stage, "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
		}
	}()
	if runtime.GOOS != "linux" || c.validate() != nil || c.ManagedGraph == nil || c.ManagedGraph.ReleaseSetSHA256 != setSHA || ctx.Err() != nil {
		return nil, ErrConfiguration
	}
	stage = "input_privacy"
	if ValidateNativePrivateFiles(c, nil) != nil {
		return nil, ErrConfiguration
	}
	stage = "graph_integrity"
	root, err := os.OpenRoot(c.GraphDirectory)
	if err != nil {
		return nil, ErrConfiguration
	}
	defer root.Close()
	manifest, err := routinggraph.Verify(ctx, root)
	if err != nil || manifest.Release != c.ManagedGraph.GraphRelease || len(manifest.Files)+1 > nativelease.MaxProcessFiles {
		return nil, ErrConfiguration
	}
	files := []string{filepath.Join(c.GraphDirectory, "manifest.json")}
	for name := range manifest.Files {
		files = append(files, filepath.Join(c.GraphDirectory, name))
	}
	runtimeFile := filepath.Join(c.GraphDirectory, "valhalla.json")
	if c.ManagedGraph.Version == 2 {
		stage = "runtime_integrity"
		runtimeFile = c.ManagedGraph.RuntimeFile
		raw, e := ReadFile(runtimeFile, routinggraph.MetadataLimit)
		sealed, se := routinggraph.Read(root, "valhalla.json", routinggraph.MetadataLimit)
		if e != nil || se != nil || digest(raw) != c.ManagedGraph.RuntimeSHA256 || managedRuntime(c, sealed, raw) != nil {
			return nil, ErrConfiguration
		}
		files = append(files, runtimeFile, c.ManagedGraph.Executable)
	}
	if len(files) > nativelease.MaxProcessFiles {
		return nil, ErrConfiguration
	}
	sort.Strings(files)
	stage = "executable_integrity"
	raw, err := ReadFile(c.ManagedGraph.Executable, 128<<20)
	if err != nil {
		return nil, ErrConfiguration
	}
	sum := sha256.Sum256(raw)
	if hex.EncodeToString(sum[:]) != c.ManagedGraph.ExecutableSHA256 {
		return nil, ErrConfiguration
	}
	stage = "endpoint_unowned"
	dial := net.Dialer{Timeout: 200 * time.Millisecond}
	if conn, e := dial.DialContext(ctx, "tcp", strings.TrimPrefix(c.GraphEngineURL, "http://")); e == nil {
		_ = conn.Close()
		return nil, ErrConfiguration
	}
	stage = "reader_leases"
	store, err := nativelease.Open(c.ManagedGraph.LeaseDirectory)
	if err != nil {
		return nil, err
	}
	// Verify again while holding every cooperating physical reader fence. The
	// initial manifest read only discovers the bounded closure; it is not a
	// substitute for checking the bytes under the same lifetime guards.
	guards := []*nativelease.Lease{}
	defer func() {
		for _, guard := range guards {
			_ = guard.Close()
		}
	}()
	for _, name := range files {
		guard, e := store.Acquire(ctx, name)
		if e != nil {
			_ = store.Close()
			return nil, e
		}
		guards = append(guards, guard)
	}
	verified, e := routinggraph.Verify(ctx, root)
	if e != nil || verified.Release != manifest.Release {
		_ = store.Close()
		return nil, ErrConfiguration
	}
	if c.ManagedGraph.Version == 2 {
		raw, e := ReadFile(runtimeFile, routinggraph.MetadataLimit)
		executable, ee := ReadFile(c.ManagedGraph.Executable, 128<<20)
		if e != nil || ee != nil || digest(raw) != c.ManagedGraph.RuntimeSHA256 || digest(executable) != c.ManagedGraph.ExecutableSHA256 {
			_ = store.Close()
			return nil, ErrConfiguration
		}
	}
	cmd := exec.Command(c.ManagedGraph.Executable, runtimeFile, "1")
	// The host/image supplies native libraries. Do not inherit arbitrary loader
	// or service credentials; native text is excluded from application logs.
	cmd.Env = []string{"PATH=/usr/local/bin:/usr/bin:/bin", "LANG=C", "LD_LIBRARY_PATH=/usr/local/lib"}
	cmd.Stdout, cmd.Stderr = io.Discard, io.Discard
	p, err := store.Start(ctx, cmd, files)
	if err != nil {
		_ = store.Close()
		return nil, err
	}
	managed = &managedGraph{process: p, store: store, port: managedPort(c)}
	defer func() {
		if err != nil {
			cleanup, cancel := context.WithTimeout(context.Background(), 35*time.Second)
			defer cancel()
			if e := managed.stop(cleanup); e != nil {
				// Stop may kill at its bound; confirm actual reap separately.
				err = errors.Join(err, e)
				_ = managed.stop(cleanup)
			}
		}
	}()
	stage = "native_readiness"
	pool, err := routinggraph.New(ctx, root, c.GraphEngineURL)
	if err != nil {
		return managed, err
	}
	defer pool.Close()
	lease, err := pool.Pin(c.ManagedGraph.GraphRelease)
	if err != nil {
		return managed, err
	}
	ready, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	for {
		if p.OwnsTCPPort(uint16(managed.port)) == nil {
			if _, e := lease.Check(ready); e == nil {
				return managed, nil
			}
		}
		select {
		case <-p.Done():
			return managed, nativelease.ErrExit
		case <-ready.Done():
			return managed, nativelease.ErrContext
		case <-time.After(50 * time.Millisecond):
		}
	}
}

// All children receive TERM within one operator deadline. Each Stop still
// requires exact reap; failures do not skip teardown of the other children.
func drainManaged(ctx context.Context, stops []func(context.Context) error) error {
	results := make([]error, len(stops))
	var wait sync.WaitGroup
	for i, stop := range stops {
		wait.Add(1)
		go func(i int, stop func(context.Context) error) { defer wait.Done(); results[i] = stop(ctx) }(i, stop)
	}
	wait.Wait()
	return errors.Join(results...)
}
