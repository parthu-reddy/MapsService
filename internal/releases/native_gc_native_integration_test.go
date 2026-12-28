//go:build integration

package releases

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/routinggraph"
)

// Actual native graph copies and a separate disposable database. This is the
// original operator retention/GC procedure, not a browser/source/India claim.
func TestNativePhysicalCollection(t *testing.T) {
	requireOwned(t)
	if os.Getenv("MAPS_NATIVE_COLLECTOR_FIXTURE") != "owned-disposable" {
		t.Skip("selected owned native collector fixture required")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Second)
	defer cancel()
	connection, err := pgx.Connect(ctx, dsn(t, "operator"))
	if err != nil {
		t.Fatal("operator connection")
	}
	defer connection.Close(context.Background())
	if _, err = connection.Exec(ctx, `CREATE DATABASE maps_owned_native_gc`); err != nil {
		t.Fatal("owned GC database")
	}
	config, err := pgxpool.ParseConfig(dsn(t, "operator"))
	if err != nil {
		t.Fatal("operator configuration")
	}
	config.ConnConfig.Database = "maps_owned_native_gc"
	config.MaxConns = 1
	db, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("operator pool")
	}
	defer db.Close()
	adminConfig := config.ConnConfig.Copy()
	admin, err := pgx.ConnectConfig(ctx, adminConfig)
	if err != nil {
		t.Fatal("owned database connection")
	}
	defer admin.Close(context.Background())
	if database.Bootstrap(ctx, admin) != nil {
		t.Fatal("bootstrap")
	}
	if _, err = database.Migrate(ctx, admin); err != nil {
		t.Fatal("migrate")
	}
	if _, err = database.Fixtures(ctx, admin, true); err != nil {
		t.Fatal("owned user fixtures")
	}
	execute := func(sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal("owned fixture statement", err)
		}
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var out string
		if err := admin.QueryRow(ctx, sql, args...).Scan(&out); err != nil {
			t.Fatal("owned scalar", err)
		}
		return out
	}
	for _, person := range []struct{ subject, role string }{{"gc-author", "editor"}, {"gc-publisher", "publisher"}} {
		execute(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:release-fixture',$1,$2,true)`, person.subject, person.role)
	}
	store := Store{DB: db, Engineering: true}
	author := principal{"gc-author", time.Now().Add(time.Hour), true}
	publisher := principal{"gc-publisher", author.expires, true}
	command := 0
	key := func() string { command++; return fmt.Sprintf("native-gc-fixture-%06d", command) }
	base, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	cache := filepath.Join(base, "generated-cache")
	control := filepath.Join(base, "leases")
	for _, dir := range []string{cache, control} {
		if os.Mkdir(dir, 0700) != nil {
			t.Fatal("owned root")
		}
	}
	if os.WriteFile(filepath.Join(cache, NativeCacheMarkerName), []byte(NativeCacheMarker), 0600) != nil || os.WriteFile(filepath.Join(control, nativelease.MarkerName), []byte(nativelease.Marker), 0600) != nil {
		t.Fatal("owned markers")
	}
	leases, err := nativelease.Open(control)
	if err != nil {
		t.Fatal(err)
	}
	defer leases.Close()
	originalHashes := map[string]string{}
	ownership := NativeOwnership{Version: 1, Directory: cache, LeaseDirectory: control, GraphDirectories: map[string]string{}, RuntimeFiles: []string{}, Bindings: []NativeBinding{}, Files: []NativeOwnedFile{}}
	roots := []*os.Root{}
	manifests := []routinggraph.Manifest{}
	directories := []string{}
	receipts := []Receipt{}
	for i, source := range []string{"/native-sources/g1", "/native-sources/g2", "/native-sources/g4", "/native-sources/g1p"} {
		sourceRoot, err := os.OpenRoot(source)
		if err != nil {
			t.Fatal("source root")
		}
		graph, err := routinggraph.Verify(ctx, sourceRoot)
		sourceRoot.Close()
		if err != nil {
			t.Fatal("sealed source graph", err)
		}
		destination := filepath.Join(cache, fmt.Sprintf("graph-%d", i))
		directories = append(directories, destination)
		if os.Mkdir(destination, 0700) != nil {
			t.Fatal("generated graph root")
		}
		names := []string{"manifest.json"}
		for name := range graph.Files {
			names = append(names, name)
		}
		sort.Strings(names)
		for _, name := range names {
			raw, err := os.ReadFile(filepath.Join(source, name))
			if err != nil {
				t.Fatal("source bytes")
			}
			originalHashes[filepath.Join(source, name)] = digest.Hex(raw)
			target := filepath.Join(destination, name)
			if os.MkdirAll(filepath.Dir(target), 0700) != nil || os.WriteFile(target, raw, 0400) != nil {
				t.Fatal("generated copy")
			}
		}
		r, err := os.OpenRoot(destination)
		if err != nil {
			t.Fatal(err)
		}
		defer r.Close()
		roots = append(roots, r)
		manifests = append(manifests, graph)
		m, artifacts, payloads := fixture(fmt.Sprintf("native-gc-set-%d", i), 86400)
		payloads["graph"], _ = json.Marshal(map[string]any{"version": 1, "graph_release": graph.Release, "profile_release": "sha256:" + graph.ProfileSHA})
		payloads["profiles"], _ = json.Marshal(map[string]any{"version": 1, "graph_release": graph.Release, "profile_gate": "sha256:" + digest.Hex([]byte("synthetic GC binding; not a new profile certificate"))})
		for _, entry := range fixtureOrder {
			kind := entry.kind
			a := artifacts[kind]
			a.PayloadSHA256 = digest.Hex(payloads[kind])
			a.Requires = map[string]Ref{}
			for _, dep := range entry.deps {
				a.Requires[dep] = m.Components[dep]
			}
			raw, _ := json.Marshal(a)
			m.Components[kind] = Ref{Release: a.Release, SHA256: digest.Hex(raw)}
			execute(`INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES($1,$2,$3,$4,true,true,$5)`, digest.Hex(raw), raw, payloads[kind], a.PayloadSHA256, digest.Hex([]byte("owned native GC engineering descriptor")))
		}
		prepared, err := store.Prepare(ctx, author, key(), m)
		if err != nil {
			t.Fatal("prepare", err)
		}
		reviewed, err := store.Review(ctx, publisher, key(), prepared.SHA256, prepared.CandidateRevision, true, digest.Hex([]byte("owned native GC review")))
		if err != nil {
			t.Fatal("review", err)
		}
		current, err := store.Current(ctx)
		if err != nil {
			t.Fatal("current", err)
		}
		published, err := store.Switch(ctx, publisher, key(), reviewed.SHA256, current.Revision, false)
		if err != nil {
			t.Fatal("publish", err)
		}
		receipts = append(receipts, published)
		ownership.Bindings = append(ownership.Bindings, NativeBinding{published.SHA256, graph.Release, "sha256:" + graph.ProfileSHA})
		ownership.GraphDirectories[published.SHA256] = fmt.Sprintf("graph-%d", i)
		for _, name := range names {
			raw, _ := os.ReadFile(filepath.Join(destination, name))
			ownership.Files = append(ownership.Files, NativeOwnedFile{Name: filepath.ToSlash(filepath.Join(fmt.Sprintf("graph-%d", i), name)), SHA256: digest.Hex(raw), Bytes: int64(len(raw)), Sets: []string{published.SHA256}})
		}
	}
	// An explicit physical shared object survives collection of its expired owner.
	shared := []byte("owned shared style bytes")
	if os.WriteFile(filepath.Join(cache, "shared.style"), shared, 0400) != nil {
		t.Fatal("shared fixture")
	}
	ownership.Files = append(ownership.Files, NativeOwnedFile{Name: "shared.style", SHA256: digest.Hex(shared), Bytes: int64(len(shared)), Sets: []string{receipts[0].SHA256, receipts[3].SHA256}})
	sourceCanary := filepath.Join(base, "ORIGINAL-UPLOAD-NOT-A-CACHE")
	if os.WriteFile(sourceCanary, []byte("retain original input"), 0400) != nil {
		t.Fatal("source canary")
	}
	originalHashes[sourceCanary] = digest.Hex([]byte("retain original input"))
	// The second graph has an immutable catalogue reference, independently of the
	// active/minimum prior/session windows. The third is minimum prior, fourth active.
	rawCatalogue := []byte(`{"owned":"saved native graph catalogue"}`)
	execute(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, manifests[1].Release, "sha256:"+manifests[1].ProfileSHA, digest.Hex(rawCatalogue), rawCatalogue)
	userBefore := scalar(`SELECT encode(sha256(convert_to((SELECT jsonb_agg(x ORDER BY x::text)::text FROM (SELECT row_to_json(a)::jsonb x FROM spatial.engineering_fixtures a UNION ALL SELECT row_to_json(b)::jsonb FROM routing.road_graph_catalogs b UNION ALL SELECT row_to_json(c)::jsonb FROM routing.engineering_fixtures c) t),'UTF8')),'hex')`)
	manifestProjection := `SELECT encode(sha256(convert_to((SELECT jsonb_agg(x ORDER BY x::text)::text FROM (
 SELECT jsonb_build_object('artifact',sha256,'document_sha',encode(sha256(document),'hex'),'payload_sha',payload_sha256) x FROM platform.release_artifacts
 UNION ALL SELECT jsonb_build_object('set',sha256,'document_sha',encode(sha256(document),'hex'),'revision',revision,'state',state) FROM platform.release_sets) t),'UTF8')),'hex')`
	manifestBefore := scalar(manifestProjection)
	var databaseNow time.Time
	if admin.QueryRow(ctx, `SELECT clock_timestamp()`).Scan(&databaseNow) != nil {
		t.Fatal("database clock")
	}
	boundary := databaseNow.Add(-10 * time.Second).Truncate(time.Microsecond)
	for i, r := range receipts {
		at := boundary.Add(-25 * time.Hour)
		if i == 1 {
			at = boundary.Add(-24 * time.Hour)
		}
		if i == 2 {
			at = boundary.Add(-24*time.Hour + time.Second)
		}
		if i == 3 {
			at = boundary.Add(-time.Hour)
		}
		execute(`UPDATE platform.release_events SET recorded_at=$2 WHERE operation='publish' AND release_sha256=$1`, r.SHA256, at)
	}
	hostAvailable, err := strconv.ParseUint(os.Getenv("MAPS_GC_HOST_AVAILABLE_BYTES"), 10, 64)
	if err != nil || hostAvailable == 0 {
		t.Fatal("measured host capacity required")
	}
	measured, err := time.Parse(time.RFC3339Nano, os.Getenv("MAPS_GC_HOST_MEASURED_AT"))
	if err != nil {
		t.Fatal("host capacity timestamp")
	}
	policyDocument, err := os.ReadFile("/retention-policy.json")
	if err != nil {
		t.Fatal("exact operator retention policy")
	}
	_, rules, err := DecodeRetentionPolicy(policyDocument)
	if err != nil {
		t.Fatal("policy decode")
	}
	policy := NativeGCPolicy{Document: policyDocument, Rules: rules, SHA256: digest.Hex(policyDocument), Capacity: NativeCapacity{MeasuredAt: measured, HostAvailableBytes: hostAvailable, ContainerAvailableBytes: 32 << 20, ReserveBytes: 1 << 20}, DryRun: true}

	executable, err := exec.LookPath("valhalla_service")
	if err != nil {
		t.Fatal(err)
	}
	executable, err = filepath.EvalSymlinks(executable)
	if err != nil {
		t.Fatal(err)
	}
	children := map[int]*nativelease.Process{}
	stopChildren := func() {
		var wg sync.WaitGroup
		for _, child := range children {
			wg.Add(1)
			go func(child *nativelease.Process) {
				defer wg.Done()
				bounded, cancel := context.WithTimeout(context.Background(), 32*time.Second)
				defer cancel()
				if child.Stop(bounded) != nil {
					if child.Stop(bounded) != nil {
						t.Error("exact native teardown")
					}
				}
			}(child)
		}
		wg.Wait()
	}
	defer stopChildren()
	route := func(i int) {
		t.Helper()
		pool, err := routinggraph.New(ctx, roots[i], fmt.Sprintf("http://127.0.0.1:%d", 18002+i))
		if err != nil {
			t.Fatal(err)
		}
		defer pool.Close()
		lease, err := pool.Pin(manifests[i].Release)
		if err != nil {
			t.Fatal(err)
		}
		if _, err := lease.Check(ctx); err != nil {
			t.Fatal("retained native canary", i, err)
		}
	}
	for _, i := range []int{0, 2, 3} {
		sealed, err := os.ReadFile(filepath.Join(directories[i], "valhalla.json"))
		if err != nil {
			t.Fatal(err)
		}
		var document map[string]any
		decoder := json.NewDecoder(strings.NewReader(string(sealed)))
		decoder.UseNumber()
		if decoder.Decode(&document) != nil {
			t.Fatal("runtime recipe")
		}
		for _, field := range [][2]string{{"additional_data", "elevation"}, {"mjolnir", "tile_dir"}, {"mjolnir", "admin"}, {"mjolnir", "landmarks"}, {"mjolnir", "timezone"}, {"mjolnir", "transit_dir"}, {"mjolnir", "transit_feeds_dir"}} {
			group := document[field[0]].(map[string]any)
			group[field[1]] = strings.Replace(group[field[1]].(string), "/data/", directories[i]+"/", 1)
		}
		port := strconv.Itoa(18002 + i)
		service := document["httpd"].(map[string]any)["service"].(map[string]any)
		service["listen"] = "tcp://127.0.0.1:" + port
		service["interrupt"] = "ipc:///tmp/native-gc-" + port + "-interrupt"
		service["loopback"] = "ipc:///tmp/native-gc-" + port + "-loopback"
		for _, name := range []string{"loki", "thor", "odin", "meili"} {
			document[name].(map[string]any)["service"].(map[string]any)["proxy"] = "ipc:///tmp/native-gc-" + port + "-" + name
		}
		runtimeRaw, _ := json.Marshal(document)
		runtimeName := fmt.Sprintf("runtime-%d.json", i)
		runtimeFile := filepath.Join(cache, runtimeName)
		if os.WriteFile(runtimeFile, runtimeRaw, 0400) != nil {
			t.Fatal("runtime copy")
		}
		ownership.RuntimeFiles = append(ownership.RuntimeFiles, runtimeName)
		ownership.Files = append(ownership.Files, NativeOwnedFile{Name: runtimeName, SHA256: digest.Hex(runtimeRaw), Bytes: int64(len(runtimeRaw)), Sets: []string{receipts[i].SHA256}})
		files := []string{runtimeFile, executable}
		for _, file := range ownership.Files {
			if strings.HasPrefix(file.Name, fmt.Sprintf("graph-%d/", i)) {
				files = append(files, filepath.Join(cache, filepath.FromSlash(file.Name)))
			}
		}
		cmd := exec.Command(executable, runtimeFile, "1")
		cmd.Env = []string{"PATH=/usr/local/bin:/usr/bin:/bin", "LANG=C", "LD_LIBRARY_PATH=/usr/local/lib"}
		cmd.Stdout, cmd.Stderr = nil, nil
		child, err := leases.Start(ctx, cmd, files)
		if err != nil {
			t.Fatal("owned native child", err)
		}
		children[i] = child
		ready := time.Now().Add(15 * time.Second)
		for child.OwnsTCPPort(uint16(18002+i)) != nil {
			select {
			case <-child.Done():
				t.Fatal("native child exited")
			default:
			}
			if time.Now().After(ready) {
				t.Fatal("native readiness deadline")
			}
			time.Sleep(25 * time.Millisecond)
		}
		route(i)
	}
	catalog, _ := json.Marshal(ownership)
	policy.OwnershipSHA256 = digest.Hex(catalog)
	writeProof := func(name string, value any) {
		t.Helper()
		raw, _ := json.MarshalIndent(value, "", "  ")
		if os.WriteFile("/proof/"+name, append(raw, '\n'), 0600) != nil {
			t.Fatal("native proof write")
		}
	}
	writeProof("native-ownership.json", ownership)
	collect := func(asOf time.Time, dry bool) (NativeGCResult, error) {
		policy.AsOf = asOf
		policy.DryRun = dry
		return store.CollectNative(ctx, catalog, policy, leases, nil)
	}
	weakened := policy
	weakened.Rules.RollbackWindow = time.Second
	if _, e := store.CollectNative(ctx, catalog, weakened, leases, nil); !errors.Is(e, ErrInput) {
		t.Fatal("policy rules detached from reviewed bytes", e)
	}
	// Selection must bind the actual configured lease namespace and each
	// physical graph path. Valid-looking labels cannot assign active bytes to old sets.
	alternate := filepath.Join(base, "wrong-control")
	if os.Mkdir(alternate, 0700) != nil || os.WriteFile(filepath.Join(alternate, nativelease.MarkerName), []byte(nativelease.Marker), 0600) != nil {
		t.Fatal("alternate control fixture")
	}
	wrongLeases, e := nativelease.Open(alternate)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = store.CollectNative(ctx, catalog, policy, wrongLeases, nil); !errors.Is(e, ErrInput) {
		t.Fatal("substitute lease namespace accepted", e)
	}
	wrongLeases.Close()
	unknown := filepath.Join(cache, "UNRELATED-RECORD.json")
	if os.WriteFile(unknown, []byte(`{"owned":"preserve"}`), 0400) != nil {
		t.Fatal("unknown cache fixture")
	}
	if _, e = store.CollectNative(ctx, catalog, policy, leases, nil); !errors.Is(e, ErrCompatibility) {
		t.Fatal("unknown owned-root object accepted", e)
	}
	if os.Remove(unknown) != nil {
		t.Fatal("owned unknown fixture teardown")
	}
	var reassigned NativeOwnership
	if json.Unmarshal(catalog, &reassigned) != nil {
		t.Fatal("catalog clone")
	}
	changed := false
	for i := range reassigned.Files {
		if strings.HasPrefix(reassigned.Files[i].Name, "graph-3/") {
			reassigned.Files[i].Sets = []string{receipts[0].SHA256}
			changed = true
			break
		}
	}
	if !changed {
		t.Fatal("active ownership negative fixture")
	}
	invalidCatalog, _ := json.Marshal(reassigned)
	badPolicy := policy
	badPolicy.OwnershipSHA256 = digest.Hex(invalidCatalog)
	if _, e = store.CollectNative(ctx, invalidCatalog, badPolicy, leases, nil); !errors.Is(e, ErrCompatibility) {
		t.Fatal("active bytes reassigned to expired set", e)
	}
	domainConfig, e := pgxpool.ParseConfig(dsn(t, "spatial"))
	if e != nil {
		t.Fatal("domain configuration")
	}
	domainConfig.ConnConfig.Database = "maps_owned_native_gc"
	domainConfig.MaxConns = 1
	domainDB, e := pgxpool.NewWithConfig(ctx, domainConfig)
	if e != nil {
		t.Fatal("domain pool")
	}
	if _, e = (Store{DB: domainDB, Engineering: true}).CollectNative(ctx, catalog, policy, leases, nil); !errors.Is(e, ErrGate) {
		t.Fatal("domain role gained physical collection", e)
	}
	domainDB.Close()
	observations := []map[string]any{}
	for _, step := range []struct {
		name string
		at   time.Time
	}{{"cutoff_minus_1ns", boundary.Add(-time.Nanosecond)}, {"cutoff_exact", boundary}} {
		for _, dry := range []bool{true, false} {
			out, err := collect(step.at, dry)
			if err != nil || len(out.Deleted) != 0 || len(out.Eligible) != 0 {
				t.Fatal("cutoff retained actual files", step.name, dry, err)
			}
			observations = append(observations, map[string]any{"step": step.name, "dry_run": dry, "result": out})
			writeProof("native-gc-observations.json", observations)
		}
	}
	after := boundary.Add(time.Nanosecond)
	if _, err = collect(after, false); !errors.Is(err, nativelease.ErrBusy) {
		t.Fatal("live child did not fence physical collection", err)
	}
	if scalar(`SELECT count(*)::text FROM platform.release_native_retirements`) != "0" {
		t.Fatal("busy readers mutated durable retirement")
	}
	session, err := leases.Acquire(ctx, filepath.Join(cache, ownership.Files[0].Name))
	if err != nil {
		t.Fatal("old-session physical lease")
	}
	stopStarted := time.Now()
	if children[0].Stop(ctx) != nil {
		t.Fatal("obsolete child exact drain")
	}
	stopMillis := time.Since(stopStarted).Milliseconds()
	if _, err = collect(after, false); !errors.Is(err, nativelease.ErrBusy) {
		t.Fatal("old session/inflight read lost", err)
	}
	session.Close()
	dry, err := collect(after, true)
	if err != nil || len(dry.Eligible) == 0 || len(dry.Deleted) != 0 {
		t.Fatal("dry native collection", err)
	}
	policy.Capacity.HostAvailableBytes = (1 << 20) - 1
	if _, err = collect(after, false); !errors.Is(err, ErrNativeCapacity) {
		t.Fatal("host capacity not an explicit gate", err)
	}
	policy.Capacity.HostAvailableBytes = hostAvailable
	if scalar(`SELECT count(*)::text FROM platform.release_native_retirements`) != "0" {
		t.Fatal("dry/capacity call retired data")
	}
	actual, err := collect(after, false)
	if err != nil || len(actual.Deleted) != len(dry.Eligible) || len(actual.RetiredSets) != 1 || actual.RetiredSets[0] != receipts[0].SHA256 {
		t.Fatal("actual native collection", err, actual)
	}
	observations = append(observations, map[string]any{"step": "cutoff_plus_1ns", "dry": dry, "actual": actual, "obsolete_native_drain_ms": stopMillis})
	writeProof("native-gc-observations.json", observations)
	route(2)
	route(3)
	// Durable denial survives readmission attempts, new manifests, and new saved
	// reference inserts. Existing user/catalogue/registry bytes are untouched.
	if _, err = store.Lookup(ctx, receipts[0].SHA256); !errors.Is(err, ErrNativeRetired) {
		t.Fatal("retired lookup revived", err)
	}
	var oldDocument []byte
	if admin.QueryRow(ctx, `SELECT document FROM platform.release_sets WHERE sha256=$1`, receipts[0].SHA256).Scan(&oldDocument) != nil {
		t.Fatal("retired manifest snapshot")
	}
	var attempted Manifest
	if json.Unmarshal(oldDocument, &attempted) != nil {
		t.Fatal("retired manifest decode")
	}
	attempted.Name = "native-gc-forged-new-name"
	if _, err = store.Prepare(ctx, author, key(), attempted); !errors.Is(err, ErrNativeRetired) {
		t.Fatal("retired graph resurrected under another set", err)
	}
	current, err := store.Current(ctx)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = store.Switch(ctx, publisher, key(), receipts[0].SHA256, current.Revision, true); !errors.Is(err, ErrNativeRetired) {
		t.Fatal("retired publication revived", err)
	}
	_, err = admin.Exec(ctx, `INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, manifests[0].Release, "sha256:"+manifests[0].ProfileSHA, digest.Hex(rawCatalogue), rawCatalogue)
	if !nativeRefusalSQL(err) {
		t.Fatal("new saved-reference catalogue resurrected collected graph")
	}
	if _, err = store.Switch(ctx, publisher, key(), receipts[2].SHA256, current.Revision, true); err != nil {
		t.Fatal("retained rollback failed", err)
	}
	if _, err = collect(boundary.Add(2*time.Second), false); !errors.Is(err, ErrNativeDecisionTime) {
		t.Fatal("pre-rollback frozen decision was not explicitly refused", err)
	}
	rollbackResult, err := collect(time.Time{}, false)
	if err != nil || len(rollbackResult.Deleted) != 0 {
		t.Fatal("collection during rollback lost retained/saved files", err)
	}
	route(2)
	route(3)
	// Reconstruct the collector from its exact persisted catalog/control store.
	again, err := nativelease.Open(control)
	if err != nil {
		t.Fatal(err)
	}
	policy.AsOf = time.Time{}
	recovered, err := store.CollectNative(ctx, catalog, policy, again, nil)
	again.Close()
	if err != nil || len(recovered.PreviouslyCollected) != len(actual.Deleted) || len(recovered.Deleted) != 0 {
		t.Fatal("durable collection recovery", err)
	}
	if scalar(manifestProjection) != manifestBefore {
		t.Fatal("manifest/component identity or references changed")
	}
	if _, e := admin.Exec(ctx, `UPDATE platform.release_native_retirements SET policy_sha256=repeat('a',64)`); !nativeRefusalSQL(e) {
		t.Fatal("durable retirement rewritten")
	}
	if _, e := admin.Exec(ctx, `DELETE FROM platform.release_native_retirements`); !nativeRefusalSQL(e) {
		t.Fatal("durable retirement removed")
	}
	if scalar(`SELECT encode(sha256(convert_to((SELECT jsonb_agg(x ORDER BY x::text)::text FROM (SELECT row_to_json(a)::jsonb x FROM spatial.engineering_fixtures a UNION ALL SELECT row_to_json(b)::jsonb FROM routing.road_graph_catalogs b UNION ALL SELECT row_to_json(c)::jsonb FROM routing.engineering_fixtures c) t),'UTF8')),'hex')`) != userBefore {
		t.Fatal("acknowledged user/catalogue data changed")
	}
	for path, want := range originalHashes {
		raw, err := os.ReadFile(path)
		if err != nil || digest.Hex(raw) != want {
			t.Fatal("original source/upload changed")
		}
	}
	for _, file := range ownership.Files {
		full := filepath.Join(cache, filepath.FromSlash(file.Name))
		if strings.HasPrefix(file.Name, "graph-0/") || file.Name == "runtime-0.json" {
			if _, err := os.Stat(full); !os.IsNotExist(err) {
				t.Fatal("eligible native bytes remain")
			}
		} else {
			raw, err := os.ReadFile(full)
			if err != nil || digest.Hex(raw) != file.SHA256 {
				t.Fatal("retained/shared/saved bytes changed", file.Name)
			}
		}
	}
	writeProof("native-gc-procedure.json", map[string]any{"observations": observations, "rollback": rollbackResult, "recovery": recovered, "actual_native_graphs": 4, "active_minimum_prior_saved_shared_session_protected": true, "source_uploads_and_user_records_unchanged": true, "durable_republication_and_reference_denial": true, "domain_role_wrong_store_unknown_root_and_reassigned_owner_refused": true, "manifest_components_unchanged": true, "production_ready": false})
	t.Logf("NativeGCProof graphs=4 actual_deleted=%d bytes=%d cutoff_minus_exact_plus=true rollback=true saved_shared_sessions=true capacity_gate=true durable_recovery=true sources_users_unchanged=true drain_ms=%d", len(actual.Deleted), actual.DeletedBytes, stopMillis)
}

func nativeRefusalSQL(err error) bool {
	var p *pgconn.PgError
	return errors.As(err, &p) && p.Code == "55000"
}

func TestNativePhysicalRetirementRecovery(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	config, err := pgxpool.ParseConfig(dsn(t, "operator"))
	if err != nil {
		t.Fatal("operator configuration")
	}
	config.ConnConfig.Database = "maps_owned_native_gc"
	config.MaxConns = 1
	db, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal("retirement recovery database")
	}
	defer db.Close()
	var hash, graph, profile string
	if db.QueryRow(ctx, `SELECT release_sha256,graph_release,profile_release FROM platform.release_native_retirements`).Scan(&hash, &graph, &profile) != nil {
		t.Fatal("durable native retirement missing after database/process restart")
	}
	store := Store{DB: db, Engineering: true}
	if _, err = store.Lookup(ctx, hash); !errors.Is(err, ErrNativeRetired) {
		t.Fatal("restart revived native retirement", err)
	}
	current, err := store.Current(ctx)
	if err != nil {
		t.Fatal("retained active set recovery", err)
	}
	publisher := principal{"gc-publisher", time.Now().Add(time.Hour), true}
	if _, err = store.Switch(ctx, publisher, "native-gc-restart-revert-0001", hash, current.Revision, true); !errors.Is(err, ErrNativeRetired) {
		t.Fatal("restart permitted retired publication", err)
	}
	raw := []byte(`{"owned":"restart reference refusal"}`)
	_, err = db.Exec(ctx, `INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, graph, profile, digest.Hex(raw), raw)
	if !nativeRefusalSQL(err) {
		t.Fatal("restart permitted retired native reference", err)
	}
	result, _ := json.Marshal(map[string]any{"database_and_process_restart": true, "retired_lookup_and_publication_refused": true, "new_reference_refused": true, "retained_active_ready": true, "production_ready": false})
	if os.WriteFile("/proof/native-retirement-restart.json", result, 0600) != nil {
		t.Fatal("recovery proof")
	}
	t.Log("NativeGCRestartProof durable_retirement=true republish_and_new_reference_refused=true retained_active_ready=true")
}
