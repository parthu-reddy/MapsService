//go:build integration

package releasepool_test

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"sync/atomic"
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
	// Bounds the fixture, not the product: on a busy machine the seven starts below took five times as long (30 s each).
	fixtureLifetime := 12 * time.Minute
	// The explicit public-load acceptance is a distinct bounded30minute case.
	// Ordinary fixture and all product operation deadlines remain unchanged.
	if os.Getenv("MAPS_BUILD_ISOLATION_RATED") == "owned-disposable" {
		fixtureLifetime = 40 * time.Minute
	}
	ctx, cancel := context.WithTimeout(context.Background(), fixtureLifetime)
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
	if os.Getenv("MAPS_BUILD_ISOLATION_RATED") == "owned-disposable" {
		c.DatabasePoolConnections = 8
	}
	if prefix := os.Getenv("MAPS_RELEASE_ANALYSIS_PREFIX"); prefix != "" {
		c.Analysis = &releasestartup.AnalysisConfig{MatrixURL: "http://" + prefix + "-matrix:8002", IsochroneURL: "http://" + prefix + "-isochrones:8002", MatchURL: "http://" + prefix + "-match:8002", OptimiseURL: "http://" + prefix + "-optimise:8002"}
	}
	configFile := filepath.Join(dir, "config.json")
	raw, _ := json.Marshal(c)
	write(configFile, raw)
	for kind, raw := range descriptors {
		write(filepath.Join(descriptorDir, kind+".json"), raw)
	}
	productPath := "/maps-release"
	command := func() *exec.Cmd {
		cmd := exec.Command(productPath)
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
	registry := releases.Store{DB: db, Engineering: true}
	published, reviewed := prepareCompositionPublication(t, ctx, admin, db, m, descriptors, payloads)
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

	if os.Getenv("MAPS_SCHEMA_CANDIDATE") == "owned-disposable" {
		// This is a real, separately compiled incompatible application, not a
		// version number supplied by a request. Existing domain/ACL assertions
		// have completed; only the owned candidate's forward migration may run.
		stop()
		state := func(column string) string {
			t.Helper()
			rows, err := admin.Query(ctx, `SELECT schemaname,tablename FROM pg_tables WHERE schemaname IN ('spatial','routing','platform') ORDER BY 1,2`)
			if err != nil {
				t.Fatal(err)
			}
			names := [][2]string{}
			for rows.Next() {
				var name [2]string
				if err := rows.Scan(&name[0], &name[1]); err != nil {
					t.Fatal(err)
				}
				names = append(names, name)
			}
			rows.Close()
			if rows.Err() != nil {
				t.Fatal(rows.Err())
			}
			values := map[string]string{}
			for _, name := range names {
				expression := "to_jsonb(t)"
				if name == [2]string{"platform", "release_active"} {
					expression = "(to_jsonb(t)-'" + column + "')||jsonb_build_object('generation',t." + column + ")"
				}
				var raw string
				query := `SELECT COALESCE(jsonb_agg(` + expression + ` ORDER BY (` + expression + `)::text),'[]'::jsonb)::text FROM ` + pgx.Identifier{name[0], name[1]}.Sanitize() + ` t`
				if err := admin.QueryRow(ctx, query).Scan(&raw); err != nil {
					t.Fatal(err)
				}
				sum := sha256.Sum256([]byte(raw))
				values[name[0]+"."+name[1]] = hex.EncodeToString(sum[:])
			}
			raw, _ := json.Marshal(values)
			sum := sha256.Sum256(raw)
			return hex.EncodeToString(sum[:])
		}
		before := state("revision")
		var baselineVersion int
		if err := admin.QueryRow(ctx, `SELECT max(version) FROM maps_migrations.versions`).Scan(&baselineVersion); err != nil {
			t.Fatal("baseline migration identity unavailable", err)
		}
		candidateVersion := baselineVersion + 1
		operator := filepath.Join(dir, "schema-operator")
		write(operator, []byte("postgres://nominatim@localhost/maps?host=/var/run/postgresql&sslmode=disable"))
		migration := exec.CommandContext(ctx, "/maps-db-candidate", "--dsn-file", operator, "--local-insecure", "migrate")
		output, err := migration.CombinedOutput()
		if err != nil {
			t.Fatalf("candidate forward migration: %s", output)
		}
		var applied struct {
			Applied  []int `json:"applied"`
			Versions int   `json:"versions"`
		}
		if json.Unmarshal(output, &applied) != nil || applied.Versions != candidateVersion || len(applied.Applied) != 1 || applied.Applied[0] != candidateVersion {
			t.Fatal("wrong candidate migration")
		}
		refused("incompatible candidate schema")
		schemaCheckSet := func() {
			t.Helper()
			for _, path := range []string{"graph/capabilities", "tiles/map.json", "search/search?q=place:Meridian+Test+Cafe", "postal/123456"} {
				reply, e := client.Get("http://127.0.0.1:8780" + uiBase + "api/v1/release/v1/sets/" + published.SHA256 + "/" + path)
				if e != nil {
					t.Fatal(e)
				}
				_, e = io.Copy(io.Discard, reply.Body)
				reply.Body.Close()
				if e != nil || reply.StatusCode != 200 || reply.Header.Get("X-Maps-Release") != published.SHA256 {
					t.Fatal("compatible native recovery", path, reply.StatusCode, e)
				}
			}
		}
		productPath = "/maps-release-candidate"
		start()
		schemaCheckSet()
		stop()
		start()
		schemaCheckSet()
		if after := state("generation_v2"); before != after {
			t.Fatal("compatible recovery changed user/authority/history/publication state")
		}
		proof := map[string]any{"status": "passed", "schema_version": candidateVersion, "state_sha256": before, "baseline_refused": true, "compatible_native_serving": true, "compatible_process_restart": true, "services": []string{"graph", "tiles", "search", "postal"}, "down_migration": false}
		raw, _ := json.MarshalIndent(proof, "", "  ")
		if err := os.WriteFile("/schema-proof/native-restoration.json", raw, 0600); err != nil {
			t.Fatal(err)
		}
		t.Log("compiled compatible candidate restored graph/tiles/search/postal through native warm, full process restart and unchanged user/authority/history/publication hashes")
		target, _ := url.Parse("http://127.0.0.1:8780")
		return compositionProxy(t, target), func(deny bool) {
			call, done := context.WithTimeout(context.Background(), 3*time.Second)
			defer done()
			if _, err := admin.Exec(call, `UPDATE platform.release_artifacts SET eligible=$1 WHERE sha256=$2`, !deny, m.Components["graph"].SHA256); err != nil {
				t.Error("fixture admission control failed")
			}
		}
	}

	previousConfig := c
	if os.Getenv("MAPS_RECOVERY_ONLY") != "owned-disposable" {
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
		// Extend the same native fixture with an actual durable switch and process
		// reconstruction. The sets share exact native component bytes but have
		// distinct complete manifest identities; none of the four old URLs may fall
		// through to the new set. Native G1/G2 path differences remain covered by the
		// existing independent TestNativePoolGraphChains.
		nextManifest := m
		nextManifest.Name += "_retention"
		nextPrepared, err := registry.Prepare(ctx, startupPrincipal("author"), "retention-prepare-0001", nextManifest)
		if err != nil {
			t.Fatal("retained prepare", err)
		}
		nextReviewed, err := registry.Review(ctx, startupPrincipal("publisher"), "retention-review-0001", nextPrepared.SHA256, nextPrepared.CandidateRevision, true, compositionDigest([]byte("retention review")))
		if err != nil {
			t.Fatal("retained review", err)
		}
		c.Retained = map[string]releasestartup.Config{published.SHA256: previousConfig, nextReviewed.SHA256: previousConfig}
		// Named complete bundles, rather than the fallback bundle's path, must
		// determine which bytes back the durable active publication after a switch.
		c.DescriptorsDirectory = "/primary-bundle-is-not-the-active-bundle"
		raw, _ = json.Marshal(c)
		write(configFile, raw)
		stop()
		start()
		unpublished, err := client.Get("http://127.0.0.1:8780" + uiBase + "api/v1/release/v1/sets/" + nextReviewed.SHA256 + "/graph/capabilities")
		if err != nil {
			t.Fatal(err)
		}
		unpublished.Body.Close()
		if unpublished.StatusCode != 409 {
			t.Fatal("prewarmed candidate served before publication", unpublished.StatusCode)
		}
		nextPublished, err := registry.Switch(ctx, startupPrincipal("publisher"), "retention-publish-0001", nextReviewed.SHA256, published.ActiveRevision, false)
		if err != nil {
			t.Fatal("retained switch", err)
		}
		// The prewarmed candidate becomes current without restarting this host.
		live, err := client.Get("http://127.0.0.1:8780" + uiBase + "api/v1/release/v1/sets/" + nextPublished.SHA256 + "/graph/capabilities")
		if err != nil {
			t.Fatal(err)
		}
		live.Body.Close()
		if live.StatusCode != 200 || live.Header.Get("X-Maps-Release") != nextPublished.SHA256 {
			t.Fatal("prewarmed live switch unavailable", live.StatusCode)
		}
		configure := func() { raw, _ := json.Marshal(c); write(configFile, raw) }
		configure()
		stop()
		start()
		checkSet := func(hash string, status int) {
			t.Helper()
			for _, path := range []string{"graph/capabilities", "tiles/map.json", "search/search?q=place:Meridian+Test+Cafe", "postal/123456"} {
				reply, e := client.Get("http://127.0.0.1:8780" + uiBase + "api/v1/release/v1/sets/" + hash + "/" + path)
				if e != nil {
					t.Fatal(e)
				}
				data, e := io.ReadAll(io.LimitReader(reply.Body, 2<<20))
				reply.Body.Close()
				if e != nil || reply.StatusCode != status || status == 200 && reply.Header.Get("X-Maps-Release") != hash {
					t.Fatalf("retained set %s status=%d want=%d body=%s", path, reply.StatusCode, status, data)
				}
			}
		}
		checkSet(published.SHA256, 200)
		checkSet(nextPublished.SHA256, 200)
		remaining, err := registry.Retention(ctx, published.SHA256, 10*time.Minute)
		if err != nil || remaining <= 0 || remaining >= 10*time.Minute {
			t.Fatal("durable remaining window", remaining, err)
		}
		// Corrupt only the owned journal receipt, preserving its exact original
		// bytes; conflicting pointer revisions must fail rather than use local time.
		var nextReceipt []byte
		if err = admin.QueryRow(ctx, `SELECT receipt FROM platform.release_events WHERE id=$1`, nextPublished.EventID).Scan(&nextReceipt); err != nil {
			t.Fatal(err)
		}
		badReceipt := nextPublished
		badReceipt.ActiveRevision = published.ActiveRevision
		badBytes, _ := json.Marshal(badReceipt)
		execSQL(`UPDATE platform.release_events SET receipt=$2 WHERE id=$1`, nextPublished.EventID, badBytes)
		_, journalError := registry.Retention(ctx, published.SHA256, 10*time.Minute)
		execSQL(`UPDATE platform.release_events SET receipt=$2 WHERE id=$1`, nextPublished.EventID, nextReceipt)
		if journalError == nil {
			t.Fatal("conflicting publication journal accepted")
		}
		// Move only this owned test journal's timestamps, retaining and restoring
		// their exact bytes. No real ten-minute sleep or production mutation occurs.
		originalEventID := published.EventID
		var oldAt, nextAt time.Time
		if err = admin.QueryRow(ctx, `SELECT recorded_at FROM platform.release_events WHERE id=$1`, published.EventID).Scan(&oldAt); err != nil {
			t.Fatal(err)
		}
		if err = admin.QueryRow(ctx, `SELECT recorded_at FROM platform.release_events WHERE id=$1`, nextPublished.EventID).Scan(&nextAt); err != nil {
			t.Fatal(err)
		}
		stop()
		execSQL(`UPDATE platform.release_events SET recorded_at=$2 WHERE id=$1`, published.EventID, oldAt.Add(-20*time.Minute))
		execSQL(`UPDATE platform.release_events SET recorded_at=$2 WHERE id=$1`, nextPublished.EventID, nextAt.Add(-20*time.Minute))
		restoreTimes := func() {
			execSQL(`UPDATE platform.release_events SET recorded_at=$2 WHERE id=$1`, originalEventID, oldAt)
			execSQL(`UPDATE platform.release_events SET recorded_at=$2 WHERE id=$1`, nextPublished.EventID, nextAt)
		}
		defer restoreTimes()
		closedActive := false
		if err := registry.WhileRetirable(ctx, nextPublished.SHA256, 10*time.Minute, func() error { closedActive = true; return nil }); err != releases.ErrGate || closedActive {
			t.Fatal("active publication reached retirement callback", err)
		}
		// A real SQL blocker proves retirement holds the same publication singleton
		// as Switch. Cancel the attempted publication before releasing the barrier,
		// so this fault neither changes the pointer nor renews any retention window.
		held, releaseRetirement := make(chan struct{}), make(chan struct{})
		retirementDone := make(chan error, 1)
		go func() {
			retirementDone <- registry.WhileRetirable(ctx, published.SHA256, 10*time.Minute, func() error {
				close(held)
				select {
				case <-releaseRetirement:
					return nil
				case <-time.After(5 * time.Second):
					return context.DeadlineExceeded
				}
			})
		}()
		select {
		case <-held:
		case <-time.After(2 * time.Second):
			t.Fatal("retirement barrier unavailable")
		}
		publishCtx, cancelPublish := context.WithCancel(ctx)
		publishDone := make(chan error, 1)
		go func() {
			_, e := registry.Switch(publishCtx, startupPrincipal("publisher"), "retirement-race-publish-001", published.SHA256, nextPublished.ActiveRevision, true)
			publishDone <- e
		}()
		blocked := false
		for deadline := time.Now().Add(time.Second); time.Now().Before(deadline); {
			var count int
			if err := admin.QueryRow(ctx, `SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND query='SELECT revision FROM platform.release_active WHERE singleton FOR UPDATE' AND cardinality(pg_blocking_pids(pid))>0`).Scan(&count); err != nil {
				t.Fatal(err)
			}
			if count > 0 {
				blocked = true
				break
			}
			time.Sleep(5 * time.Millisecond)
		}
		cancelPublish()
		publicationError := <-publishDone
		close(releaseRetirement)
		if err := <-retirementDone; err != nil || !blocked || publicationError == nil {
			t.Fatal("retirement/publication ordering", err, blocked, publicationError)
		}
		unchanged, err := registry.Current(ctx)
		if err != nil || unchanged.SHA256 != nextPublished.SHA256 || unchanged.Revision != nextPublished.ActiveRevision {
			t.Fatal("cancelled retirement race changed publication", err)
		}
		t.Log("durable retirement/publication SQL barrier and zero-effect cancellation passed")
		start()
		checkSet(published.SHA256, 409)
		checkSet(nextPublished.SHA256, 200)
		stop()
		start()
		checkSet(published.SHA256, 409)
		restoreTimes()
		// Re-admitting the exact old bytes does not restore their old publication
		// generation. Only a fresh explicit publication may make them current again.
		rejected, err := registry.Review(ctx, startupPrincipal("publisher"), "retention-reject-0001", published.SHA256, reviewed.CandidateRevision, false, compositionDigest([]byte("retention rejection")))
		if err != nil {
			t.Fatal("retained reject", err)
		}
		readmitted, err := registry.Review(ctx, startupPrincipal("publisher"), "retention-readmit-001", published.SHA256, rejected.CandidateRevision, true, compositionDigest([]byte("retention readmission")))
		if err != nil {
			t.Fatal("retained readmit", err)
		}
		remaining, err = registry.Retention(ctx, published.SHA256, 10*time.Minute)
		if err != nil || remaining != 0 {
			t.Fatal("readmission revived retained pin", remaining, err)
		}
		checkSet(published.SHA256, 409)
		republished, err := registry.Switch(ctx, startupPrincipal("publisher"), "retention-revert-0001", readmitted.SHA256, nextPublished.ActiveRevision, true)
		if err != nil {
			t.Fatal("explicit retained revert", err)
		}
		// Restore the original complete set for the unchanged browser journeys.
		c.Retained = map[string]releasestartup.Config{published.SHA256: previousConfig, nextPublished.SHA256: previousConfig}
		configure()
		stop()
		start()
		published = republished
		checkSet(published.SHA256, 200)
		checkSet(nextPublished.SHA256, 200)
		t.Log("durable four-service old pin reconstruction, expiry across repeated process restart, readmission fence and explicit revert passed")
	}
	if os.Getenv("MAPS_OBJECT_ROLLBACK") == "owned-disposable" {
		// The two sets retain separate physical archive roots, even though the
		// tiny compatible data bytes are equal. Original mounted inputs are inert.
		good := previousConfig
		good.MapDirectory = filepath.Join(dir, "object-prior")
		copyOwnedSnapshot(t, c.MapDirectory, good.MapDirectory)
		candidate := good
		candidate.MapDirectory = filepath.Join(dir, "object-current")
		copyOwnedSnapshot(t, c.MapDirectory, candidate.MapDirectory)
		currentManifest := m
		currentManifest.Name += "_object_current"
		prepared, e := registry.Prepare(ctx, startupPrincipal("author"), "object-prepare-0001", currentManifest)
		if e != nil {
			t.Fatal(e)
		}
		reviewed, e := registry.Review(ctx, startupPrincipal("publisher"), "object-review-0001", prepared.SHA256, prepared.CandidateRevision, true, compositionDigest([]byte("independent object rollback recipe")))
		if e != nil {
			t.Fatal(e)
		}
		newer, e := registry.Switch(ctx, startupPrincipal("publisher"), "object-switch-0001", reviewed.SHA256, published.ActiveRevision, false)
		if e != nil {
			t.Fatal(e)
		}
		c = candidate
		c.Retained = map[string]releasestartup.Config{published.SHA256: good, newer.SHA256: candidate}
		configureObject := func() { raw, _ := json.Marshal(c); write(configFile, raw) }
		configureObject()
		stop()
		start()
		hashes := seedRecoveryUser(t, ctx, admin)
		before := hashes()
		canaryProof := compositionCanary(t, client, "http://127.0.0.1:8780"+uiBase+"api/v1/release/v1/sets/"+newer.SHA256+"/graph/capabilities", newer.SHA256)
		canaryRollbackStart := time.Now()
		archive := filepath.Join(candidate.MapDirectory, "basemap.pmtiles")
		original, e := os.ReadFile(archive)
		if e != nil {
			t.Fatal(e)
		}
		corrupt := append([]byte(nil), original...)
		corrupt[len(corrupt)-1] ^= 1
		write(archive, corrupt)
		stop()
		refused("actual current PMTiles corruption")
		current, e := registry.Current(ctx)
		if e != nil || current.SHA256 != newer.SHA256 {
			t.Fatal("failed startup changed publication", e)
		}
		sameUserHashes(t, before, hashes())
		// Rehearsed operator path: switch the compatible durable set and exclude
		// the quarantined bad bundle from serving configuration. No DB restore.
		reverted, e := registry.Switch(ctx, startupPrincipal("publisher"), "object-revert-0001", published.SHA256, current.Revision, true)
		if e != nil {
			t.Fatal(e)
		}
		c = good
		configureObject()
		start()
		for _, path := range []string{"graph/capabilities", "tiles/map.json", "search/search?q=place:Meridian+Test+Cafe", "postal/123456"} {
			res, e := client.Get("http://127.0.0.1:8780" + uiBase + "api/v1/release/v1/sets/" + reverted.SHA256 + "/" + path)
			if e != nil {
				t.Fatal(e)
			}
			body, e := io.ReadAll(io.LimitReader(res.Body, 2<<20))
			res.Body.Close()
			if e != nil || res.StatusCode != 200 || res.Header.Get("X-Maps-Release") != reverted.SHA256 || len(body) == 0 {
				t.Fatal("object rollback useful service", path, res.StatusCode, e)
			}
		}
		sameUserHashes(t, before, hashes())
		priorBytes, e := os.ReadFile(filepath.Join(good.MapDirectory, "basemap.pmtiles"))
		if e != nil || !bytes.Equal(priorBytes, original) {
			t.Fatal("prior object changed", e)
		}
		proof := map[string]any{"status": "passed", "active_corruption_sha256": compositionDigest(corrupt), "prior_archive_sha256": compositionDigest(original), "separate_physical_roots": true, "corrupt_startup_refused": true, "failed_startup_publication_unchanged": true, "compatible_runbook_rollback": true, "useful_services": []string{"graph", "tiles", "search", "postal"}, "user_tables_sha256": before, "no_user_snapshot_restore": true, "current": newer.SHA256, "prior": reverted.SHA256}
		proofRaw, _ := json.MarshalIndent(proof, "", "  ")
		write("/object-proof/rollback.json", proofRaw)
		canaryProof["compatible_native_rollback_ms"] = float64(time.Since(canaryRollbackStart)) / float64(time.Millisecond)
		canaryProof["current_user_tables_preserved"] = before
		canaryProof["rollback_release"] = reverted.SHA256
		canaryProof["useful_services"] = []string{"graph", "tiles", "search", "postal"}
		canaryRaw, _ := json.MarshalIndent(canaryProof, "", "  ")
		write("/object-proof/canary.json", canaryRaw)
		// Restore only this disposable archive for unrelated existing retention
		// assertions. Rollback itself succeeded while the corrupt bytes persisted.
		write(archive, original)
		published = reverted
		t.Log("actual current archive corruption refused, separate prior native set restored with unchanged acknowledged user tables/grants")
	}

	if os.Getenv("MAPS_SEARCH_RECOVERY") == "owned-disposable" && compositionRecoveryState == nil {
		seedRecoveryUser(t, ctx, admin)
	}

	if c.Analysis != nil {
		// Exercise an actual retained prior application concurrently with the new
		// one against the same durable registry/schema. No test-only SQL consumer
		// is presented as a product binary.
		priorConfig := previousConfig
		priorConfig.Analysis = nil
		priorConfig.WebDirectory = "/prior-workspace-assets"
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
		t.Cleanup(func() {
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
		})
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
		for _, port := range []string{"8780", "8782"} {
			for _, item := range []struct {
				path   string
				status int
			}{{"graph/capabilities", 200}, {"tiles/map.json", 200}, {"search/search?q=place:Meridian+Test+Cafe", 200}, {"postal/123456", 200}, {"postal/123456/geometry", 200}, {"postal/123456/neighbors?include_corners=true&limit=1", 200}, {"graph/private", 404}} {
				reply, e := client.Get("http://127.0.0.1:" + port + uiBase + "api/v1/release/v1/sets/" + published.SHA256 + "/" + item.path)
				if e != nil {
					t.Fatal(e)
				}
				body, e := io.ReadAll(io.LimitReader(reply.Body, 2<<20))
				reply.Body.Close()
				if e != nil || reply.StatusCode != item.status || reply.Header.Get("X-Maps-Release") != published.SHA256 || reply.Header.Get("X-Maps-Contract") != "1" {
					t.Fatalf("prior/current API matrix port=%s path=%s status=%d bytes=%d", port, item.path, reply.StatusCode, len(body))
				}
			}
		}
		t.Log("actual prior/current graph/tiles/search/postal API matrix passed")
		t.Log("actual prior/current product overlap on identical durable registry passed")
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
	currentProxy := compositionProxy(t, target)
	var proxy http.Handler = currentProxy
	if c.Analysis != nil {
		previousURL, _ := url.Parse("http://127.0.0.1:8782")
		previousProxy := compositionProxy(t, previousURL)
		var prior atomic.Bool
		router := http.NewServeMux()
		router.HandleFunc("POST /_fixture/application", func(w http.ResponseWriter, r *http.Request) {
			switch r.URL.Query().Get("version") {
			case "prior":
				prior.Store(true)
			case "current":
				prior.Store(false)
			default:
				w.WriteHeader(400)
				return
			}
			w.WriteHeader(204)
		})
		router.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
			if prior.Load() {
				previousProxy.ServeHTTP(w, r)
			} else {
				currentProxy.ServeHTTP(w, r)
			}
		})
		proxy = router
	}
	t.Log("normal product process restart and refusal inventory passed")
	return proxy, func(deny bool) {
		call, done := context.WithTimeout(context.Background(), 3*time.Second)
		defer done()
		if _, err := admin.Exec(call, `UPDATE platform.release_artifacts SET eligible=$1 WHERE sha256=$2`, !deny, m.Components["graph"].SHA256); err != nil {
			t.Error("fixture admission control failed")
		}
	}
}

// Shared durable setup for external-provider and managed-host compositions.
func prepareCompositionPublication(t *testing.T, ctx context.Context, admin *pgx.Conn, db *pgxpool.Pool, m releases.Manifest, descriptors, payloads map[string][]byte) (releases.Receipt, releases.Receipt) {
	t.Helper()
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
	if remaining, err := registry.Retention(ctx, prepared.SHA256, 10*time.Minute); err != nil || remaining != 0 {
		t.Fatal("unpublished admitted candidate acquired a session window", remaining, err)
	}
	current, err := registry.Current(ctx)
	if err != nil {
		t.Fatal(err)
	}
	published, err := registry.Switch(ctx, startupPrincipal("publisher"), "startup-publish-0001", reviewed.SHA256, current.Revision, false)
	if err != nil {
		t.Fatal("publish", err)
	}
	return published, reviewed
}

// The owned HTTP forwarder must retain a pool matching bounded public
// concurrency. DefaultTransport retains only two idle connections per host.
// This changes no product configuration, authority, request deadline or body.
func compositionProxy(t *testing.T, target *url.URL) *httputil.ReverseProxy {
	t.Helper()
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.Proxy = nil
	transport.MaxConnsPerHost = 64
	transport.MaxIdleConns = 64
	transport.MaxIdleConnsPerHost = 64
	proxy := httputil.NewSingleHostReverseProxy(target)
	proxy.Transport = transport
	t.Cleanup(transport.CloseIdleConnections)
	return proxy
}
