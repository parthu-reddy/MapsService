//go:build integration

package graphupgrade

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/roadnative"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/savedroutes"
)

type engineUpgradeSeed struct {
	Job, Pending, Saved, Metadata string
	Sections                      []string
	Before, After                 []json.RawMessage
	SavedPath                     json.RawMessage
	MetadataHash                  string
	SourceGraph, TargetGraph      string
}

func runEngineUpgrade(t *testing.T, ctx context.Context, admin *pgx.Conn, routing, spatial *pgxpool.Pool, author, publisher principal, key func() string, register func(string, map[string][]byte) (releases.Manifest, releases.Fence)) {
	t.Helper()
	must := func(r access.Receipt, e error) access.Receipt {
		t.Helper()
		if e != nil {
			t.Fatal(e)
		}
		return r
	}
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var v string
		if err := admin.QueryRow(ctx, sql, args...).Scan(&v); err != nil {
			t.Fatal(err)
		}
		return v
	}
	worker := principal{"native-worker", author.expires}
	exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:upgrade-fixture',$1,'editor',true)`, worker.subject)
	issuer, _, _, _ := author.Authority()
	grant := func(id string, rev int64, who principal, permissions ...string) {
		t.Helper()
		if err := access.NewRouting(routing).Grant(ctx, author, id, rev, issuer, who.subject, permissions); err != nil {
			t.Fatal(err)
		}
	}
	roadIDs := []string{must(roads.NewStore(routing, nil).CreateRoad(ctx, author, key(), "Native compatible split")).ResourceID, must(roads.NewStore(routing, nil).CreateRoad(ctx, author, key(), "Native interior realignment")).ResourceID}
	inputs := [2]NativeCatalog{}
	catalogues := [2]*roads.Catalog{}
	leas := [2]routinggraph.Lease{}
	requests := [2][2]roads.Request{}
	points := [][]routinggraph.Point{{{Lon: 77.63, Lat: 12.99}, {Lon: 77.634, Lat: 12.994}}, {{Lon: 77.65, Lat: 12.99}, {Lon: 77.654, Lat: 12.994}}}
	samples := []routinggraph.Point{{Lon: 77.632, Lat: 12.99}, {Lon: 77.634, Lat: 12.992}, {Lon: 77.652, Lat: 12.99}, {Lon: 77.654, Lat: 12.992}, {Lon: 77.65, Lat: 12.992}, {Lon: 77.652, Lat: 12.994}}
	opt := routinggraph.ProfileOptions{Profile: "car"}
	manifests := [2]releases.Manifest{}
	fences := [2]releases.Fence{}
	var actualDirection routinggraph.Direction
	for i := 0; i < 2; i++ {
		root, err := os.OpenRoot(fmt.Sprintf("/native/g%d", i+1))
		if err != nil {
			t.Fatal(err)
		}
		defer root.Close()
		pool, err := routinggraph.New(ctx, root, os.Getenv(fmt.Sprintf("MAPS_UPGRADE_ENGINE_%d", i+1)))
		if err != nil {
			t.Fatal(err)
		}
		defer pool.Close()
		lease, err := pool.Pin("")
		if err != nil {
			t.Fatal(err)
		}
		leas[i] = lease
		evidence, err := lease.InspectRoadCatalog(ctx, samples, opt)
		if err != nil {
			t.Fatal(err)
		}
		_, _, _, edges := evidence.Values()
		groups := []roadnative.Group{}
		// Explicit authored way-to-durable-road decisions belong to this fixture.
		// Production callers must supply reviewed groups, never infer them by name.
		for _, edge := range edges {
			if !edge.Forward || (edge.Way != "9001" && edge.Way != "9101") {
				continue
			}
			road := roadIDs[0]
			if edge.Way == "9101" {
				road = roadIDs[1]
			}
			g := roadnative.Group{ForwardID: edge.ID, RoadID: road, Carriageway: "authored"}
			for _, opposite := range edges {
				if !opposite.Forward && opposite.Way == edge.Way && bytes.Equal(nativeJSON(opposite.Shape), nativeJSON(edge.Shape)) {
					g.ReverseID = opposite.ID
				}
			}
			groups = append(groups, g)
		}
		sort.Slice(groups, func(a, b int) bool { return groups[a].ForwardID < groups[b].ForwardID })
		bridge, err := roadnative.Import(ctx, lease, opt, samples, groups)
		if err != nil {
			t.Fatal(err)
		}
		catalogues[i] = bridge.Catalog()
		inputs[i] = NativeCatalog{Lease: lease, Bridge: bridge}
		var document roads.CatalogDocument
		_ = json.Unmarshal(bridge.Catalog().JSON(), &document)
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, document.Graph, document.Profile, bridge.Catalog().Hash(), bridge.Catalog().JSON())
		for j := 0; j < 2; j++ {
			route, err := lease.RouteProfileCandidate(ctx, points[j], opt)
			if err != nil {
				t.Fatal(err)
			}
			proof, err := lease.InspectRoadPath(ctx, route.Legs[0], opt)
			if err != nil {
				t.Fatal(err)
			}
			path, err := bridge.Path(proof, "native-upgrade-path", "original")
			if err != nil {
				t.Fatal(err)
			}
			requests[i][j] = roads.Request{RoadID: roadIDs[j], Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: path.Spans, Anchors: [2]roads.Point{roads.Point{points[j][0].Lon, points[j][0].Lat}, roads.Point{points[j][1].Lon, points[j][1].Lat}}}
			selection, err := bridge.Catalog().Resolve(requests[i][j])
			if err != nil || selection.State() != "matched" {
				t.Fatal("native full-path selection", err)
			}
			if i == 0 && j == 0 {
				walk, err := lease.InspectProfilePath(ctx, route.Legs[0], opt)
				if err != nil {
					t.Fatal(err)
				}
				route.ID = ""
				route.ComputedAt = ""
				actualDirection = routinggraph.Direction{ProfileRoute: route, EdgeWalks: [][]routinggraph.ProfileEdge{walk}}
				actualDirection.ID = "sha256:" + digest.Hex(nativeJSON(actualDirection))
				actualDirection.ComputedAt = "2026-10-25T00:00:00Z"
				actualDirection.CoverageValidated = true
			}
		}
		payloads, err := NativePayloads(lease, bridge)
		if err != nil {
			t.Fatal(err)
		}
		manifests[i], fences[i] = register(fmt.Sprintf("native-g%d", i+1), payloads)
		for kind, target := range map[string]*[]byte{"graph": &inputs[i].GraphDescriptor, "profiles": &inputs[i].ProfileDescriptor} {
			if err := admin.QueryRow(ctx, `SELECT document FROM platform.release_artifacts WHERE sha256=$1`, manifests[i].Components[kind].SHA256).Scan(target); err != nil {
				t.Fatal(err)
			}
		}
		if err := os.WriteFile(filepath.Join("/proof", fmt.Sprintf("native-catalogue-g%d.json", i+1)), bridge.Catalog().JSON(), 0600); err != nil {
			t.Fatal(err)
		}
	}
	if leas[0].GraphRelease == leas[1].GraphRelease || len(requests[0][0].Spans) != 1 || len(requests[1][0].Spans) != 2 {
		t.Fatal("engine-built split absent")
	}
	rs := releases.Store{DB: spatial, Engineering: true}
	// Pin calculation before activation; extract its exact native edge walk
	// afterwards. Publication selects a new set without rewriting old leases.
	activate := func(index int) {
		t.Helper()
		current, err := rs.Current(ctx)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = rs.Switch(ctx, publisher, key(), fences[index].SHA256, current.Revision, false); err != nil {
			t.Fatal(err)
		}
		current, err = rs.Current(ctx)
		if err != nil || current.SHA256 != fences[index].SHA256 {
			t.Fatal("native activation", err)
		}
	}
	activate(0)
	chainRoute, err := leas[0].RouteProfileCandidate(ctx, points[0], opt)
	if err != nil {
		t.Fatal("G1 chain calculation", err)
	}
	activate(1)
	chainProof, err := leas[0].InspectRoadPath(ctx, chainRoute.Legs[0], opt)
	if err != nil {
		t.Fatal("retained G1 exact extraction", err)
	}
	chainPath, err := inputs[0].Bridge.Path(chainProof, "retained-native-chain", "original")
	if err != nil || chainPath.Graph != leas[0].GraphRelease {
		t.Fatal("mixed old chain", err)
	}
	if _, err = inputs[1].Bridge.Path(chainProof, "wrong-target-chain", "original"); err == nil {
		t.Fatal("G1 proof accepted by G2 bridge")
	}
	newRoute, err := leas[1].RouteProfileCandidate(ctx, points[0], opt)
	if err != nil {
		t.Fatal("new G2 calculation", err)
	}
	newProof, err := leas[1].InspectRoadPath(ctx, newRoute.Legs[0], opt)
	if err != nil {
		t.Fatal(err)
	}
	newPath, err := inputs[1].Bridge.Path(newProof, "new-native-chain", "original")
	if err != nil || newPath.Graph != leas[1].GraphRelease || newPath.Graph == chainPath.Graph || bytes.Equal(nativeJSON(newPath.Spans), nativeJSON(chainPath.Spans)) {
		t.Fatal("new chain context", err)
	}
	chainObservation, _ := json.Marshal(map[string]any{"active_set": fences[1].SHA256, "old_graph": chainPath.Graph, "new_graph": newPath.Graph, "old_spans": chainPath.Spans, "new_spans": newPath.Spans, "old_proof_rejected_by_new_bridge": true, "scope": "Actual native G1/G2 calculation and extraction; no private projection requested"})
	if err = os.WriteFile("/proof/native-chain-switch.json", chainObservation, 0600); err != nil {
		t.Fatal(err)
	}
	store, err := NewNative(ctx, routing, rs, inputs[0], inputs[1])
	if err != nil {
		t.Fatal(err)
	}
	bad := inputs[1]
	bad.ProfileDescriptor = inputs[0].ProfileDescriptor
	if _, err := NewNative(ctx, routing, rs, inputs[0], bad); !errors.Is(err, releases.ErrCompatibility) {
		t.Fatal("mixed native descriptor admitted", err)
	}
	seed := engineUpgradeSeed{SourceGraph: leas[0].GraphRelease, TargetGraph: leas[1].GraphRelease}
	old := roads.NewStore(routing, catalogues[0])
	fresh := roads.NewStore(routing, catalogues[1])
	for j := 0; j < 2; j++ {
		selection, _ := catalogues[0].Resolve(requests[0][j])
		s := must(old.CreateSection(ctx, author, key(), selection))
		seed.Sections = append(seed.Sections, s.ResourceID)
		seed.Before = append(seed.Before, selection.JSON())
		grant(roadIDs[j], 1, worker, "read", "edit")
		grant(s.ResourceID, 1, worker, "read", "edit")
	}
	doc, err := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"exact":0.123456789012345678901,"native":"original"}}`, seed.Sections[0])))
	if err != nil {
		t.Fatal(err)
	}
	meta := must(old.PutMetadata(ctx, author, "", key(), 0, doc))
	grant(meta.ResourceID, 1, publisher, "read", "publish")
	grant(roadIDs[0], 1, publisher, "read")
	grant(seed.Sections[0], 1, publisher, "read")
	meta = must(old.PublishMetadata(ctx, publisher, meta.ResourceID, key(), 1, true))
	g1Selection, _ := catalogues[0].Resolve(requests[0][0])
	controls := beforeUpgrade(t, ctx, routing, catalogues, leas, points[0], seed.Sections[0], g1Selection, author, publisher, key, grant)
	path, err := savedroutes.Select(actualDirection, opt, savedroutes.Context{SetID: "native-engineering-set", ProfileGate: "synthetic-coverage-fixture", Coverage: "synthetic-coverage", CoverageSource: "synthetic-source"})
	if err != nil {
		t.Fatal(err)
	}
	saved := must(savedroutes.NewStore(routing).Create(ctx, author, key(), "Original native calculation", path))
	seed.Saved = saved.ResourceID
	seed.SavedPath = path.JSON()
	grant(saved.ResourceID, 1, worker, "read", "edit")
	plan := Plan{Source: fences[0], Target: fences[1], Items: []Ref{{seed.Sections[0], 1}, {seed.Sections[1], 1}, {saved.ResourceID, 1}}}
	enqueueKey := key()
	job := must(store.Enqueue(ctx, worker, enqueueKey, plan))
	if must(store.Enqueue(ctx, worker, enqueueKey, plan)) != job {
		t.Fatal("native enqueue replay")
	}
	if err := access.NewRouting(routing).Revoke(ctx, author, roadIDs[0], 1, issuer, worker.subject); err != nil {
		t.Fatal(err)
	}
	if _, err := store.Enqueue(ctx, worker, enqueueKey, plan); err == nil {
		t.Fatal("revoked related road enqueue replay")
	}
	grant(roadIDs[0], 1, worker, "read", "edit")
	job = must(store.Step(ctx, worker, job.ResourceID, key(), job.Revision, 1, "start"))
	before := scalar(`SELECT count(*)::text FROM routing.graph_upgrade_decisions`)
	if _, err := store.Review(ctx, worker, job.ResourceID, key(), job.Revision, 1, Ref{seed.Sections[1], 1}, Decision{"accept", "Interior realignment must require review", &requests[1][1]}); !errors.Is(err, roads.ErrReview) {
		t.Fatal("native interior realignment admitted", err)
	}
	if scalar(`SELECT count(*)::text FROM routing.graph_upgrade_decisions`) != before {
		t.Fatal("failed native review mutated state")
	}
	reviewKey := key()
	decision := Decision{"accept", "Explicit native split preserving the complete original trace", &requests[1][0]}
	previousRevision := job.Revision
	job = must(store.Review(ctx, worker, job.ResourceID, reviewKey, previousRevision, 1, Ref{seed.Sections[0], 1}, decision))
	if must(store.Review(ctx, worker, job.ResourceID, reviewKey, previousRevision, 1, Ref{seed.Sections[0], 1}, decision)) != job {
		t.Fatal("native review replay")
	}
	if err := access.NewRouting(routing).Revoke(ctx, author, roadIDs[0], 1, issuer, worker.subject); err != nil {
		t.Fatal(err)
	}
	if _, err := store.Review(ctx, worker, job.ResourceID, reviewKey, previousRevision, 1, Ref{seed.Sections[0], 1}, decision); err == nil {
		t.Fatal("revoked related road review replay")
	}
	grant(roadIDs[0], 1, worker, "read", "edit")
	if _, err := store.Review(ctx, worker, job.ResourceID, key(), job.Revision, 1, Ref{seed.Sections[0], 1}, decision); !errors.Is(err, ErrState) {
		t.Fatal("resolved native review rerun", err)
	}
	job = must(store.Review(ctx, worker, job.ResourceID, key(), job.Revision, 1, Ref{seed.Sections[1], 1}, Decision{"quarantine", "Realigned native interior retains original scope", nil}))
	job = must(store.Review(ctx, worker, job.ResourceID, key(), job.Revision, 1, Ref{saved.ResourceID, 1}, Decision{"retain", "Keep exact native history; no old-engine replay promise", nil}))
	job = must(store.Step(ctx, worker, job.ResourceID, key(), job.Revision, 1, "complete"))
	seed.Job = job.ResourceID
	t.Run("ControlGraphCompatibility", func(t *testing.T) {
		var revision int64
		if err := admin.QueryRow(ctx, `SELECT current_revision FROM routing.road_sections WHERE id=$1`, seed.Sections[0]).Scan(&revision); err != nil || revision < 2 {
			t.Fatal("accepted target section revision", err, revision)
		}
		current, err := fresh.ReadSection(ctx, author, seed.Sections[0], 0)
		if err != nil {
			t.Fatal(err)
		}
		controls.afterUpgrade(t, routing, store, worker, author, publisher, key, grant, revision, current.Selection, func(items ...Ref) Plan {
			return Plan{Source: fences[0], Target: fences[1], Items: items}
		})
	})
	meta = must(fresh.CorrectMetadataBinding(ctx, author, meta.ResourceID, key(), meta.Revision, 2, "Explicit native reviewed binding"))
	if scalar(`SELECT publication FROM routing.resource_authorities WHERE id=$1`, meta.ResourceID) != "draft" {
		t.Fatal("implicit native publication")
	}
	for j, id := range seed.Sections {
		historic, err := old.ReadSection(ctx, author, id, 1)
		if err != nil || !bytes.Equal(historic.Selection.JSON(), seed.Before[j]) {
			t.Fatal("original native section changed", err)
		}
		current, err := fresh.ReadSection(ctx, author, id, 0)
		if err != nil {
			t.Fatal(err)
		}
		seed.After = append(seed.After, current.Selection.JSON())
		if j == 0 && current.Selection.Graph() != seed.TargetGraph || j == 1 && (current.Selection.Graph() != seed.SourceGraph || current.Selection.State() != "review_required") {
			t.Fatal("wrong native review result")
		}
	}
	seed.Metadata = meta.ResourceID
	seed.MetadataHash = scalar(`SELECT string_agg(document_sha256,',' ORDER BY revision) FROM routing.metadata_revisions WHERE record_id=$1`, meta.ResourceID)
	// A queued native job remains cancellable/history-readable after physical G1 retirement.
	selection, _ := catalogues[0].Resolve(requests[0][0])
	pendingSection := must(old.CreateSection(ctx, author, key(), selection))
	grant(pendingSection.ResourceID, 1, worker, "read", "edit")
	pending := must(store.Enqueue(ctx, worker, key(), Plan{Source: fences[0], Target: fences[1], Items: []Ref{{pendingSection.ResourceID, 1}}}))
	seed.Pending = pending.ResourceID
	selection, _ = catalogues[0].Resolve(requests[0][0])
	must(old.ReviseSection(ctx, author, pendingSection.ResourceID, key(), 1, selection))
	if _, err := store.Enqueue(ctx, worker, key(), Plan{Source: fences[0], Target: fences[1], Items: []Ref{{pendingSection.ResourceID, 1}}}); !errors.Is(err, access.ErrStale) {
		t.Fatal("stale native subject", err)
	}
	seedRaw := nativeJSON(seed)
	if err := os.WriteFile("/proof/native-upgrade.json", seedRaw, 0600); err != nil {
		t.Fatal(err)
	}
}

func nativeJSON(value any) []byte { raw, _ := json.Marshal(value); return raw }

func recoverEngineUpgrade(t *testing.T, ctx context.Context, admin *pgx.Conn, routing *pgxpool.Pool) {
	t.Helper()
	raw, err := os.ReadFile("/proof/native-upgrade.json")
	var seed engineUpgradeSeed
	if err != nil || json.Unmarshal(raw, &seed) != nil {
		t.Fatal("native recovery seed", err)
	}
	a := principal{"author", time.Now().Add(time.Hour)}
	worker := principal{"native-worker", a.expires}
	store := Store{DB: routing}
	job, err := store.Read(ctx, worker, seed.Job)
	if err != nil || job.State != "complete" || len(job.Items) != 3 {
		t.Fatal("native job restart", err)
	}
	for i, id := range seed.Sections {
		for _, version := range []int64{1, 2} {
			snap, err := roads.NewStore(routing, nil).ReadSection(ctx, a, id, version)
			expected := seed.Before[i]
			if version == 2 {
				expected = seed.After[i]
			}
			if err != nil || !bytes.Equal(snap.Selection.JSON(), expected) {
				t.Fatal("native exact section recovery", err)
			}
		}
	}
	saved, err := savedroutes.NewStore(routing).Read(ctx, a, seed.Saved, 0)
	if err != nil || !bytes.Equal(saved.Path.JSON(), seed.SavedPath) {
		t.Fatal("native saved history changed", err)
	}
	root, err := os.OpenRoot("/native/g1")
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	pool, err := routinggraph.New(ctx, root, os.Getenv("MAPS_UPGRADE_ENGINE_1"))
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	lease, _ := pool.Pin("")
	if _, err := lease.Check(ctx); err == nil {
		t.Fatal("physically retired source engine remained available")
	}
	// Retirement removes engine replay, not stored history. Explicitly ask the
	// still-live target engine for a fresh path and append a new revision.
	targetRoot, err := os.OpenRoot("/native/g2")
	if err != nil {
		t.Fatal(err)
	}
	defer targetRoot.Close()
	targetPool, err := routinggraph.New(ctx, targetRoot, os.Getenv("MAPS_UPGRADE_ENGINE_2"))
	if err != nil {
		t.Fatal(err)
	}
	defer targetPool.Close()
	targetLease, err := targetPool.Pin("")
	if err != nil || targetLease.GraphRelease != seed.TargetGraph {
		t.Fatal("targetpin", err)
	}
	options := routinggraph.ProfileOptions{Profile: "car"}
	calculated, err := targetLease.RouteProfileCandidate(ctx, []routinggraph.Point{{Lon: 77.63, Lat: 12.99}, {Lon: 77.634, Lat: 12.994}}, options)
	if err != nil {
		t.Fatal("explicit target recalculation", err)
	}
	walk, err := targetLease.InspectProfilePath(ctx, calculated.Legs[0], options)
	if err != nil {
		t.Fatal(err)
	}
	calculated.ID = ""
	calculated.ComputedAt = ""
	direction := routinggraph.Direction{ProfileRoute: calculated, EdgeWalks: [][]routinggraph.ProfileEdge{walk}}
	direction.ID = "sha256:" + digest.Hex(nativeJSON(direction))
	direction.ComputedAt = time.Now().UTC().Format(time.RFC3339Nano)
	direction.CoverageValidated = true
	newPath, err := savedroutes.Select(direction, options, savedroutes.Context{SetID: "native-target-engineering-set", ProfileGate: "synthetic-coverage-fixture", Coverage: "synthetic-coverage", CoverageSource: "synthetic-source"})
	if err != nil {
		t.Fatal(err)
	}
	savedStore := savedroutes.NewStore(routing)
	replacement, err := savedStore.ReplacePath(ctx, a, seed.Saved, "native-retired-recalculate-01", saved.Revision, newPath)
	if err != nil {
		t.Fatal("explicit replacement", err)
	}
	old, oldErr := savedStore.Read(ctx, a, seed.Saved, saved.Revision)
	current, currentErr := savedStore.Read(ctx, a, seed.Saved, 0)
	if oldErr != nil || currentErr != nil || !bytes.Equal(old.Path.JSON(), seed.SavedPath) || !bytes.Equal(current.Path.JSON(), newPath.JSON()) || current.PathRevision != replacement.Revision || bytes.Equal(current.Path.JSON(), old.Path.JSON()) {
		t.Fatal("recalculation rewrote retained history", oldErr, currentErr)
	}
	t.Logf("Explicit G2 native recalculation afterphysicalG1retirement: oldrevision=%d oldsha=%s newrevision=%d newsha=%s targetgraph=%s; declaredsyntheticcoveragefixture unchanged", saved.Revision, old.Path.SHA256(), replacement.Revision, current.Path.SHA256(), seed.TargetGraph)
	pending, err := store.Read(ctx, worker, seed.Pending)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := store.Step(ctx, worker, seed.Pending, "native-retired-cancel-01", pending.Revision, pending.Generation, "cancel"); err != nil {
		t.Fatal("retired-engine cancellation", err)
	}
	var recoveredMetadata string
	if admin.QueryRow(ctx, `SELECT string_agg(document_sha256,',' ORDER BY revision) FROM routing.metadata_revisions WHERE record_id=$1`, seed.Metadata).Scan(&recoveredMetadata) != nil || recoveredMetadata != seed.MetadataHash {
		t.Fatal("native metadata history changed")
	}
	var n int
	if admin.QueryRow(ctx, `SELECT count(*) FROM routing.graph_upgrade_decisions WHERE job_id=$1`, seed.Job).Scan(&n) != nil || n != 3 {
		t.Fatal("native durable decisions")
	}
	t.Log("native engine upgrade exact history recovered after database/process restart and physical source engine retirement")
}
