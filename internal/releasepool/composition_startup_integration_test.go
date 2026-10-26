//go:build integration

package releasepool_test

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/releasestartup"
)

type startupPrincipal string

func (p startupPrincipal) Authority() (string, string, bool, time.Time) {
	return "urn:startup-fixture", string(p), true, time.Now().Add(time.Hour)
}

// This extends the owned three-adapter fixture. Fixed principals prepare the
// durable synthetic release; the browser then uses the normal compiled process.
func compositionProduct(t *testing.T, admin *pgx.Conn, db *pgxpool.Pool, m releases.Manifest, descriptors, payloads map[string][]byte) (http.Handler, func(bool)) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	defer cancel()
	dir := t.TempDir()
	descriptorDir := filepath.Join(dir, "descriptors")
	if err := os.Mkdir(descriptorDir, 0700); err != nil {
		t.Fatal(err)
	}
	write := func(name string, raw []byte) {
		t.Helper()
		if err := os.WriteFile(name, raw, 0600); err != nil {
			t.Fatal(err)
		}
	}
	dsnFile, keyFile := filepath.Join(dir, "dsn"), filepath.Join(dir, "cursor-key")
	write(dsnFile, []byte("host=/var/run/postgresql user=www-data dbname=maps sslmode=disable"))
	write(keyFile, bytes.Repeat([]byte{47}, 32))
	uiBase := os.Getenv("MAPS_POOL_UI_BASE")
	c := releasestartup.Config{Version: 1, Mode: "engineering", Listen: "127.0.0.1:8780", PublicURL: os.Getenv("MAPS_RELEASE_WORKSPACE_ORIGIN") + uiBase, WebDirectory: "/workspace-assets", DatabaseFile: dsnFile, CursorKeyFile: keyFile, DescriptorsDirectory: descriptorDir, GraphDirectory: "/graphs/g4", GraphEngineURL: os.Getenv("MAPS_RELEASE_COMPOSITION_GRAPH"), ProfileCorpusFile: "/graphs/corpus.json", CoverageRelease: compositionReleaseID, PostalRelease: compositionReleaseID, MapDirectory: "/tiles/snapshot", AssetsDirectory: "/tiles/assets", MartinURL: os.Getenv("MAPS_RELEASE_COMPOSITION_MARTIN"), SearchDirectory: "/candidate", DiscoveryRelease: compositionReleaseID}
	if prefix := os.Getenv("MAPS_RELEASE_ANALYSIS_PREFIX"); prefix != "" {
		c.Analysis = &releasestartup.AnalysisConfig{MatrixURL: "http://" + prefix + "-matrix:8002", IsochroneURL: "http://" + prefix + "-isochrones:8002", MatchURL: "http://" + prefix + "-match:8002", OptimiseURL: "http://" + prefix + "-optimise:8002"}
	}
	configFile := filepath.Join(dir, "config.json")
	raw, _ := json.Marshal(c)
	write(configFile, raw)
	for kind, raw := range descriptors {
		write(filepath.Join(descriptorDir, kind+".json"), raw)
	}
	command := func() *exec.Cmd {
		cmd := exec.Command("/maps-release")
		cmd.Env = append(os.Environ(), "MAPS_RELEASE_CONFIG="+configFile)
		cmd.Stdout = os.Stdout
		cmd.Stderr = os.Stderr
		return cmd
	}
	client := &http.Client{Timeout: 25 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	refused := func(name string) {
		t.Helper()
		bounded, done := context.WithTimeout(context.Background(), 15*time.Second)
		defer done()
		cmd := exec.CommandContext(bounded, "/maps-release")
		cmd.Env = append(os.Environ(), "MAPS_RELEASE_CONFIG="+configFile)
		output, err := cmd.CombinedOutput()
		if err == nil || bounded.Err() != nil {
			t.Fatalf("%s did not refuse bounded startup", name)
		}
		if !bytes.Contains(output, []byte(`"public_startup_failed"`)) {
			t.Fatalf("%s missing structured startup diagnostic", name)
		}
		if bytes.Contains(output, []byte(dsnFile)) || bytes.Contains(output, []byte("www-data")) {
			t.Fatal("private startup values logged")
		}
		_, _ = os.Stdout.Write(output)
		if response, e := client.Get("http://127.0.0.1:8780/healthz"); e == nil {
			response.Body.Close()
			t.Fatal("failed startup left a listener")
		}
		t.Log("startup refusal:", name)
	}
	refused("missing durable active publication")
	execSQL := func(sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal("owned publication setup failed")
		}
	}
	for _, who := range []string{"author", "publisher"} {
		role := "editor"
		if who == "publisher" {
			role = "publisher"
		}
		execSQL(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:startup-fixture',$1,$2,true)`, who, role)
	}
	for kind, raw := range descriptors {
		artifact, err := releases.DecodeArtifact(raw)
		if err != nil {
			t.Fatal(err)
		}
		execSQL(`INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES($1,$2,$3,$4,true,true,$5)`, m.Components[kind].SHA256, raw, payloads[kind], artifact.PayloadSHA256, compositionDigest([]byte("owned startup registry review")))
	}
	registry := releases.Store{DB: db, Engineering: true}
	prepared, err := registry.Prepare(ctx, startupPrincipal("author"), "startup-prepare-0001", m)
	if err != nil {
		t.Fatal("prepare", err)
	}
	reviewed, err := registry.Review(ctx, startupPrincipal("publisher"), "startup-review-0001", prepared.SHA256, prepared.CandidateRevision, true, compositionDigest([]byte("owned startup publisher review")))
	if err != nil {
		t.Fatal("review", err)
	}
	current, err := registry.Current(ctx)
	if err != nil {
		t.Fatal(err)
	}
	published, err := registry.Switch(ctx, startupPrincipal("publisher"), "startup-publish-0001", reviewed.SHA256, current.Revision, false)
	if err != nil {
		t.Fatal("publish", err)
	}
	bad := filepath.Join(descriptorDir, "graph.json")
	write(bad, []byte(`{}`))
	refused("mismatched local descriptor")
	write(bad, descriptors["graph"])
	var process *exec.Cmd
	stop := func() {
		t.Helper()
		if process == nil {
			return
		}
		_ = process.Process.Signal(syscall.SIGTERM)
		exited := make(chan error, 1)
		go func() { exited <- process.Wait() }()
		select {
		case err := <-exited:
			if err != nil {
				t.Error("product process failed shutdown")
			}
		case <-time.After(30 * time.Second):
			_ = process.Process.Kill()
			<-exited
			t.Error("product shutdown exceeded drain")
		}
		process = nil
	}
	t.Cleanup(stop)
	start := func() {
		t.Helper()
		process = command()
		if err := process.Start(); err != nil {
			t.Fatal(err)
		}
		deadline := time.Now().Add(40 * time.Second)
		for time.Now().Before(deadline) {
			response, e := client.Get("http://127.0.0.1:8780/readyz")
			if e == nil {
				response.Body.Close()
				if response.StatusCode == 204 {
					return
				}
			}
			time.Sleep(100 * time.Millisecond)
		}
		t.Fatal("normal startup readiness exceeded deadline")
	}
	start()
	response, err := client.Get("http://127.0.0.1:8780" + uiBase + "api/v1/release/v1/context")
	if err != nil {
		t.Fatal(err)
	}
	body, _ := io.ReadAll(response.Body)
	response.Body.Close()
	if response.StatusCode != 200 || !bytes.Contains(body, []byte(published.SHA256)) {
		t.Fatal("durable context not served")
	}
	checkAnalysis := func() {
		t.Helper()
		if c.Analysis == nil {
			return
		}
		base := "http://127.0.0.1:8780" + uiBase + "api/v1/release/v1/sets/" + published.SHA256 + "/graph/"
		call := func(method, path string, raw []byte, status int) []byte {
			t.Helper()
			req, _ := http.NewRequest(method, base+path, bytes.NewReader(raw))
			req.Header.Set("Content-Type", "application/json")
			reply, e := client.Do(req)
			if e != nil {
				t.Fatal(e)
			}
			data, e := io.ReadAll(io.LimitReader(reply.Body, 2<<20))
			reply.Body.Close()
			if e != nil || reply.StatusCode != status || reply.Header.Get("X-Maps-Release") != published.SHA256 || reply.Header.Get("Cache-Control") != "no-store" {
				t.Fatalf("analysis projection %s: %d %s %v", path, reply.StatusCode, data, e)
			}
			t.Logf("release analysis %s status=%d bytes=%d", path, status, len(data))
			return data
		}
		caps := call("GET", "analyses/capabilities", nil, 200)
		var capability struct {
			Graph    string `json:"graph_release"`
			Gate     string `json:"profile_gate"`
			Coverage string `json:"coverage_snapshot"`
		}
		if json.Unmarshal(caps, &capability) != nil || capability.Graph == "" || capability.Gate == "" || capability.Coverage == "" {
			t.Fatal("analysis context missing")
		}
		q := map[string]any{"profile": "car", "graph_release": capability.Graph, "profile_gate": capability.Gate, "coverage_snapshot": capability.Coverage, "sources": []map[string]float64{{"lon": 77.65, "lat": 12.95}}, "targets": []map[string]float64{{"lon": 77.655, "lat": 12.95}}}
		raw, _ := json.Marshal(q)
		data := call("POST", "matrix", raw, 200)
		if !bytes.Contains(data, []byte(`"coverage_validated":true`)) || !bytes.Contains(data, []byte(`"source_index":0`)) || !bytes.Contains(data, []byte(`"status":"OK"`)) {
			t.Fatal("matrix path proof absent", string(data))
		}
		q["graph_release"] = "sha256:" + compositionDigest([]byte("wrong analysis graph"))
		raw, _ = json.Marshal(q)
		call("POST", "matrix", raw, 409)
		call("POST", "matrix", []byte(`{`), 400)
		elevation, _ := json.Marshal(map[string]any{"geometry": [][2]float64{{77.65, 12.95}, {77.655, 12.95}}, "spacing_m": 10, "elevation_unit": "m", "interpolation": "none", "graph_release": capability.Graph})
		call("POST", "elevation", elevation, 503)
	}
	checkAnalysis()
	if c.Analysis != nil {
		// Exercise an actual retained prior application concurrently with the new
		// one against the same durable registry/schema. No test-only SQL consumer
		// is presented as a product binary.
		priorConfig := c
		priorConfig.Analysis = nil
		priorConfig.Listen = "127.0.0.1:8782"
		priorPath := filepath.Join(dir, "prior-config.json")
		raw, _ := json.Marshal(priorConfig)
		write(priorPath, raw)
		prior := exec.Command("/maps-release-prior")
		prior.Env = append(os.Environ(), "MAPS_RELEASE_CONFIG="+priorPath)
		prior.Stdout = os.Stdout
		prior.Stderr = os.Stderr
		if e := prior.Start(); e != nil {
			t.Fatal(e)
		}
		defer func() {
			_ = prior.Process.Signal(syscall.SIGTERM)
			exited := make(chan error, 1)
			go func() { exited <- prior.Wait() }()
			select {
			case e := <-exited:
				if e != nil {
					t.Error("prior product drain", e)
				}
			case <-time.After(30 * time.Second):
				_ = prior.Process.Kill()
				<-exited
				t.Error("prior product drain exceeded")
			}
		}()
		ready := false
		for until := time.Now().Add(40 * time.Second); time.Now().Before(until); {
			reply, e := client.Get("http://127.0.0.1:8782/readyz")
			if e == nil {
				reply.Body.Close()
				if reply.StatusCode == 204 {
					ready = true
					break
				}
			}
			time.Sleep(100 * time.Millisecond)
		}
		if !ready {
			t.Fatal("prior product startup exceeded")
		}
		reply, e := client.Get("http://127.0.0.1:8782" + uiBase + "api/v1/release/v1/context")
		if e != nil {
			t.Fatal(e)
		}
		data, _ := io.ReadAll(reply.Body)
		reply.Body.Close()
		if reply.StatusCode != 200 || !bytes.Contains(data, []byte(published.SHA256)) {
			t.Fatal("prior/current publication differed")
		}
		t.Log("actual prior/current product overlap on identical durable registry passed")
	}
	// Capture a real opaque page cursor before killing the original process.
	postalPath := uiBase + "api/v1/release/v1/sets/" + published.SHA256 + "/postal/123456/neighbors"
	pageQuery := "?include_geometry=true&format=geojson&include_corners=true&limit=1"
	firstPage, err := client.Get("http://127.0.0.1:8780" + postalPath + pageQuery)
	if err != nil {
		t.Fatal(err)
	}
	var postalPage struct {
		Next     *string           `json:"next_cursor"`
		Features []json.RawMessage `json:"features"`
	}
	rawPage, _ := io.ReadAll(firstPage.Body)
	firstPage.Body.Close()
	if firstPage.StatusCode != 200 || json.Unmarshal(rawPage, &postalPage) != nil || postalPage.Next == nil {
		t.Fatal("pre-restart postal continuation missing")
	}
	cursor := *postalPage.Next
	stop()
	start()
	checkAnalysis()
	continued, err := client.Get("http://127.0.0.1:8780" + postalPath + pageQuery + "&cursor=" + url.QueryEscape(cursor))
	if err != nil {
		t.Fatal(err)
	}
	continuedBody, _ := io.ReadAll(continued.Body)
	continued.Body.Close()
	if continued.StatusCode != 200 || !bytes.Contains(continuedBody, []byte(`"postal_code":"456789"`)) {
		t.Fatal("postal cursor did not survive actual process restart", continued.StatusCode)
	}
	// A real process restart reconstructs the same admitted active publication.
	check, err := registry.Current(ctx)
	if err != nil || check.SHA256 != published.SHA256 || check.Revision != published.ActiveRevision {
		t.Fatal("startup changed durable publication")
	}
	for _, path := range []string{uiBase + "api/v1/resources", uiBase + "api/v1/auth/session", uiBase + "../config.json", uiBase + "assets/", uiBase + "api/v1/release/v1/sets/" + published.SHA256 + "/graph/private"} {
		reply, err := client.Get("http://127.0.0.1:8780" + path)
		if err != nil {
			t.Fatal(err)
		}
		reply.Body.Close()
		if reply.StatusCode >= 200 && reply.StatusCode < 300 {
			t.Fatalf("unexpected private/static projection %s", path)
		}
	}
	target, _ := url.Parse("http://127.0.0.1:8780")
	proxy := httputil.NewSingleHostReverseProxy(target)
	t.Log("normal product process restart and refusal inventory passed")
	return proxy, func(deny bool) {
		call, done := context.WithTimeout(context.Background(), 3*time.Second)
		defer done()
		if _, err := admin.Exec(call, `UPDATE platform.release_artifacts SET eligible=$1 WHERE sha256=$2`, !deny, m.Components["graph"].SHA256); err != nil {
			t.Error("fixture admission control failed")
		}
	}
}
