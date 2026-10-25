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
	c := releasestartup.Config{Version: 1, Mode: "engineering", Listen: "127.0.0.1:8780", PublicURL: os.Getenv("MAPS_RELEASE_WORKSPACE_ORIGIN") + uiBase, WebDirectory: "/workspace-assets", DatabaseFile: dsnFile, CursorKeyFile: keyFile, DescriptorsDirectory: descriptorDir, GraphDirectory: "/graphs/g4", GraphEngineURL: os.Getenv("MAPS_RELEASE_COMPOSITION_GRAPH"), ProfileCorpusFile: "/graphs/corpus.json", CoverageRelease: compositionReleaseID, MapDirectory: "/tiles/snapshot", AssetsDirectory: "/tiles/assets", MartinURL: os.Getenv("MAPS_RELEASE_COMPOSITION_MARTIN"), SearchDirectory: "/candidate", DiscoveryRelease: compositionReleaseID}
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
	stop()
	start()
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
