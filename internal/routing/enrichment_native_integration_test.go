//go:build integration

package routing

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/roadnative"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routeinspection"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/savedroutes"
)

type liveEnrichmentFixture struct {
	handler http.Handler
	bridge  *roadnative.Bridge
	store   roads.Store
	pool    *routinggraph.Pool
	saved   *liveSavedFixture
	public  map[string][]access.Receipt
}

func liveInspectionSamples() []routinggraph.Point {
	return []routinggraph.Point{{Lon: 77.605, Lat: 13.11}, {Lon: 77.615, Lat: 13.115}, {Lon: 77.625, Lat: 13.115}, {Lon: 77.615, Lat: 13.105}, {Lon: 77.625, Lat: 13.105}, {Lon: 77.635, Lat: 13.11}}
}

func newLiveEnrichmentFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, native *routinggraph.Pool, saved *liveSavedFixture) *liveEnrichmentFixture {
	t.Helper()
	lease, err := native.Pin("")
	if err != nil {
		t.Fatal(err)
	}
	options := routinggraph.ProfileOptions{Profile: "car"}
	// Explicitly authored OSM ways 9001..9004 are separate durable roads. The
	// native IDs/opposites are inspected; names/proximity never define identity.
	samples := liveInspectionSamples()
	evidence, err := lease.InspectRoadCatalog(ctx, samples, options)
	if err != nil {
		t.Fatal(err)
	}
	_, _, _, edges := evidence.Values()
	groups := []roadnative.Group{}
	store := roads.NewStore(saved.pool, nil)
	for _, way := range []string{"9001", "9002", "9003", "9004"} {
		road, err := store.CreateRoad(ctx, saved.actor, "live-enrich-road-"+way, "Owned way "+way)
		if err != nil {
			t.Fatal(err)
		}
		group := roadnative.Group{RoadID: road.ResourceID, Carriageway: "owned", Level: 0}
		for _, edge := range edges {
			if edge.Way != way {
				continue
			}
			if edge.Forward {
				if group.ForwardID != "" {
					t.Fatal("ambiguous forward")
				}
				group.ForwardID = edge.ID
			} else {
				if group.ReverseID != "" {
					t.Fatal("ambiguous reverse")
				}
				group.ReverseID = edge.ID
			}
		}
		groups = append(groups, group)
	}
	bridge, err := roadnative.Import(ctx, lease, options, samples, groups)
	if err != nil {
		t.Fatal(err)
	}
	catalog := bridge.Catalog()
	var doc roads.CatalogDocument
	if json.Unmarshal(catalog.JSON(), &doc) != nil {
		t.Fatal("catalogue JSON")
	}
	if _, err = admin.Exec(ctx, `INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, doc.Graph, doc.Profile, catalog.Hash(), catalog.JSON()); err != nil {
		t.Fatal(err)
	}
	if _, err = admin.Exec(ctx, `UPDATE routing.actor_authorities SET role='publisher' WHERE issuer='urn:owned-live-selection' AND subject='A'`); err != nil {
		t.Fatal(err)
	}
	store = roads.NewStore(saved.pool, catalog)
	f := &liveEnrichmentFixture{bridge: bridge, store: store, pool: native, saved: saved, public: map[string][]access.Receipt{}}
	for _, edge := range doc.Edges {
		if !edge.Forward || (edge.OSMWay != "9002" && edge.OSMWay != "9003") {
			continue
		}
		selection, err := catalog.Resolve(roads.Request{RoadID: edge.RoadID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: edge.ID, From: 0, To: roads.FractionScale}}, Anchors: edge.Geometry})
		if err != nil || selection.State() != "matched" {
			t.Fatal("owned section", err)
		}
		section, err := store.CreateSection(ctx, saved.actor, "live-enrich-section-"+edge.OSMWay, selection)
		if err != nil {
			t.Fatal(err)
		}
		for i := 0; i < 3; i++ {
			raw := fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"corridor":%q,"closed":%t,"cost":%d,"exact":0.12345678901234567890123456789,"note":"<script>inert</script>"},"sources":[%q]}`, section.ResourceID, edge.OSMWay, i == 0, i, "independent-source-"+fmt.Sprint(i))
			d, err := metadata.DecodeRecord(bytes.NewBufferString(raw))
			if err != nil {
				t.Fatal(err)
			}
			r, err := store.PutMetadata(ctx, saved.actor, "", fmt.Sprintf("live-enrich-record-%s-%d", edge.OSMWay, i), 0, d)
			if err != nil {
				t.Fatal(err)
			}
			if i < 2 {
				r, err = store.PublishMetadata(ctx, saved.actor, r.ResourceID, fmt.Sprintf("live-enrich-publish-%s-%d", edge.OSMWay, i), r.Revision, true)
				if err != nil {
					t.Fatal(err)
				}
				f.public[edge.OSMWay] = append(f.public[edge.OSMWay], r)
			}
		}
	}
	if len(f.public) != 2 {
		t.Fatal("missing explicit corridors")
	}
	f.handler, err = inspection.Handler(bytes.Repeat([]byte{57}, 32), func(*http.Request) access.Identity { return saved.actor }, map[string]inspection.Reader{"routes": routeinspection.Native(saved.staged, native, bridge, store), "saved-routes": routeinspection.Saved(saved.store), "saved-route-roads": routeinspection.SavedRoads(saved.store, native, bridge, store)})
	if err != nil {
		t.Fatal(err)
	}
	return f
}

func (f *liveEnrichmentFixture) verify(t *testing.T, ctx context.Context, set DirectionSet) {
	t.Helper()
	before, _ := json.Marshal(set)
	paths := []roads.Path{}
	expected := [][]string{}
	persisted := []string{}
	for i, d := range set.Routes {
		lease, err := f.pool.Pin(d.GraphRelease)
		if err != nil {
			t.Fatal(err)
		}
		path, err := f.bridge.Direction(ctx, lease, d, routinggraph.ProfileOptions{Profile: "car"})
		if err != nil {
			t.Fatal(err)
		}
		paths = append(paths, path)
		w := httptest.NewRecorder()
		f.handler.ServeHTTP(w, httptest.NewRequest("GET", fmt.Sprintf("/api/v1/inspection/routes/%s/%d", set.SaveSelection, i), nil))
		var page metadata.Enrichment
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &page) != nil || len(page.Items) != 2 || page.Truncated || w.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatal("native enrichment", w.Code, w.Body.String())
		}
		var way string
		for _, walk := range d.EdgeWalks {
			for _, edge := range walk {
				if edge.Way == "9002" || edge.Way == "9003" {
					way = edge.Way
				}
			}
		}
		ids := []string{}
		for _, item := range page.Items {
			known := false
			for _, r := range f.public[way] {
				known = known || r.ResourceID == item.ID
			}
			if !known || len(item.Matches) != 1 || item.Matches[0].Kind != "road_interval" || item.Matches[0].From != 0 || item.Matches[0].To != roads.FractionScale || !bytes.Contains([]byte(item.DocumentJSON), []byte("0.12345678901234567890123456789")) {
				t.Fatal("wrong corridor, private record, fraction or exact value", item)
			}
			ids = append(ids, item.ID)
		}
		exact, err := f.saved.staged.Inspect(set.SaveSelection, i)
		if err != nil {
			t.Fatal(err)
		}
		route, err := f.saved.store.Create(ctx, f.saved.actor, fmt.Sprintf("persisted-inspection-route-%d", i), "Persisted corridor", exact)
		if err != nil {
			t.Fatal(err)
		}
		persisted = append(persisted, route.ResourceID)
		savedTarget := fmt.Sprintf("saved-route-roads/%s/1", route.ResourceID)
		roadReader := routeinspection.SavedRoads(f.saved.store, f.pool, f.bridge, f.store)
		savedPage, err := roadReader(ctx, f.saved.actor, []string{route.ResourceID, "1"}, time.Now(), "")
		if err != nil || len(savedPage.Items) != 2 {
			t.Fatal("persisted public roads", err)
		}
		for j, item := range savedPage.Items {
			if item.ID != ids[j] || item.Matches[0].Kind != "road_interval" {
				t.Fatal("persisted scope changed")
			}
		}
		denied, _ := inspection.Handler(bytes.Repeat([]byte{57}, 32), func(*http.Request) access.Identity { return savedSelectionActor{"B"} }, map[string]inspection.Reader{"saved-route-roads": roadReader})
		w = httptest.NewRecorder()
		denied.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/inspection/"+savedTarget, nil))
		if w.Code != 404 || bytes.Contains(w.Body.Bytes(), []byte(ids[0])) {
			t.Fatal("persisted geometry authority bypass", w.Code)
		}
		unavailable := routeinspection.SavedRoads(f.saved.store, nil, nil, f.store)
		if _, err := unavailable(ctx, f.saved.actor, []string{route.ResourceID, "1"}, time.Now(), ""); err != access.ErrUnavailable {
			t.Fatal("missing native graph became empty success", err)
		}
		notes, err := routeinspection.Saved(f.saved.store)(ctx, f.saved.actor, []string{route.ResourceID, "1"}, time.Now(), "")
		if err != nil || len(notes.Items) != 0 {
			t.Fatal("public roads became private notes", err)
		}
		expected = append(expected, ids)
	}
	if len(expected) != 2 || expected[0][0] == expected[1][0] {
		t.Fatal("alternatives share road metadata")
	}
	// Publication withdrawal after a calculation never inherits its earlier read.
	r := f.public["9002"][0]
	withdrawn, err := f.store.PublishMetadata(ctx, f.saved.actor, r.ResourceID, "live-enrich-withdraw-01", r.Revision, false)
	if err != nil {
		t.Fatal(err)
	}
	for i := range set.Routes {
		w := httptest.NewRecorder()
		f.handler.ServeHTTP(w, httptest.NewRequest("GET", fmt.Sprintf("/api/v1/inspection/routes/%s/%d", set.SaveSelection, i), nil))
		if w.Code != 200 || bytes.Contains(w.Body.Bytes(), []byte(r.ResourceID)) {
			t.Fatal("withdrawn native record leaked", w.Code, w.Body.String())
		}
	}
	for _, id := range persisted {
		w := httptest.NewRecorder()
		f.handler.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/inspection/saved-route-roads/"+id+"/1", nil))
		if w.Code != 200 || bytes.Contains(w.Body.Bytes(), []byte(r.ResourceID)) {
			t.Fatal("persisted withdrawn record leaked", w.Code, w.Body.String())
		}
	}
	r, err = f.store.PublishMetadata(ctx, f.saved.actor, r.ResourceID, "live-enrich-republish-1", withdrawn.Revision, true)
	if err != nil {
		t.Fatal(err)
	}
	f.public["9002"][0] = r
	first, err := f.saved.staged.Inspect(set.SaveSelection, 0)
	if err != nil {
		t.Fatal(err)
	}
	second, err := f.saved.staged.Inspect(set.SaveSelection, 1)
	if err != nil {
		t.Fatal(err)
	}
	scratch, err := f.saved.store.Create(ctx, f.saved.actor, "persisted-inspection-change", "Changing", first)
	if err != nil {
		t.Fatal(err)
	}
	scratch, err = f.saved.store.ReplacePath(ctx, f.saved.actor, scratch.ResourceID, "persisted-inspection-replace", scratch.Revision, second)
	if err != nil {
		t.Fatal(err)
	}
	reader := routeinspection.SavedRoads(f.saved.store, f.pool, f.bridge, f.store)
	if _, err := reader(ctx, f.saved.actor, []string{scratch.ResourceID, "1"}, time.Now(), ""); err != access.ErrNotFound {
		t.Fatal("historical path projection", err)
	}
	if page, err := reader(ctx, f.saved.actor, []string{scratch.ResourceID, "2"}, time.Now(), ""); err != nil || len(page.Items) != 2 {
		t.Fatal("replacement path projection", err)
	}
	// Retained route deletion and sharing must not mutate the independently
	// published road facts actually referenced by this native saved path.
	roadBytes := func() string {
		var raw string
		if err := f.saved.pool.QueryRow(ctx, `SELECT coalesce(string_agg(v.record_id::text || ':' || v.revision::text || ':' || encode(v.canonical_document,'hex'),',' ORDER BY v.record_id,v.revision),'') FROM routing.metadata_revisions v`).Scan(&raw); err != nil {
			t.Fatal(err)
		}
		return raw
	}
	independentBefore := roadBytes()
	note, err := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"saved_route","subject_id":%q,"subject_revision":"2","attributes":{"private_note":"route retention only"}}`, scratch.ResourceID)))
	if err != nil {
		t.Fatal(err)
	}
	scratch, err = f.saved.store.PutAnnotation(ctx, f.saved.actor, scratch.ResourceID, "", "persisted-retention-note", scratch.Revision, 2, savedroutes.Scope{Kind: "whole_route"}, note)
	if err != nil {
		t.Fatal(err)
	}
	authority := access.NewRouting(f.saved.pool)
	if err := authority.Grant(ctx, f.saved.actor, scratch.ResourceID, scratch.Revision, "urn:owned-live-selection", "B", []string{"read"}); err != nil {
		t.Fatal(err)
	}
	if value, err := f.saved.store.Read(ctx, savedSelectionActor{"B"}, scratch.ResourceID, 0); err != nil || len(value.Annotations) != 1 {
		t.Fatal("shared route note before archive", err)
	}
	scratch, err = f.saved.store.Archive(ctx, f.saved.actor, scratch.ResourceID, "persisted-inspection-archive", scratch.Revision, true)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := reader(ctx, f.saved.actor, []string{scratch.ResourceID, "2"}, time.Now(), ""); err != access.ErrNotFound {
		t.Fatal("archived path projection", err)
	}
	if value, err := f.saved.store.Read(ctx, f.saved.actor, scratch.ResourceID, 0); err != nil || value.State != "archived" || len(value.Annotations) != 1 {
		t.Fatal("archive lost retained route history/notes", err)
	}
	if err := authority.Revoke(ctx, f.saved.actor, scratch.ResourceID, scratch.Revision, "urn:owned-live-selection", "B"); err != nil {
		t.Fatal(err)
	}
	if _, err := f.saved.store.Read(ctx, savedSelectionActor{"B"}, scratch.ResourceID, 1); err != access.ErrNotFound {
		t.Fatal("revoked archive history leaked", err)
	}
	if independentBefore != roadBytes() {
		t.Fatal("route archive/revocation changed independent road facts")
	}
	if page, err := f.store.Enrich(ctx, nil, paths[1], time.Now(), ""); err != nil || len(page.Items) != 2 {
		t.Fatal("independent road facts disappeared", err)
	}
	if _, err := f.saved.store.ProjectPath(ctx, f.saved.actor, persisted[0], 1, func(context.Context, savedroutes.Path) (metadata.Enrichment, error) {
		return metadata.NewEnrichment(time.Now()), context.Canceled
	}); err != context.Canceled {
		t.Fatal("cancelled callback result retained", err)
	}
	for _, suffix := range []string{"routes/forged/0", "routes/" + set.SaveSelection + "/3", "routes/" + set.Routes[0].ID, "routes/" + set.SaveSelection + "/0?actor=publisher"} {
		w := httptest.NewRecorder()
		f.handler.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/inspection/"+suffix, nil))
		if w.Code == 200 {
			t.Fatal("forged inspection", suffix)
		}
	}
	after, _ := json.Marshal(set)
	if !bytes.Equal(before, after) {
		t.Fatal("enrichment changed path/ETA")
	}
	raw, _ := json.Marshal(map[string]any{"catalog": json.RawMessage(f.bridge.Catalog().JSON()), "paths": paths, "expected_ids": expected, "persisted_ids": persisted})
	if err = os.WriteFile("/results/live-enrichment.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
}

func stableDirectionSet(set DirectionSet) []byte {
	set.SaveSelection = ""
	set.Routes = append([]routinggraph.Direction{}, set.Routes...)
	for i := range set.Routes {
		set.Routes[i].ComputedAt = ""
	}
	raw, _ := json.Marshal(set)
	return raw
}

func (f *liveEnrichmentFixture) verifyAreaIsolation(t *testing.T, ctx context.Context, admin *pgx.Conn, spatial *pgxpool.Pool, coverage string, calculate func() DirectionSet) {
	t.Helper()
	before := calculate()
	if _, err := admin.Exec(ctx, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-live-selection','A','editor',true),('urn:owned-live-selection','B','editor',true)`); err != nil {
		t.Fatal(err)
	}
	validator, err := areas.NewCandidateValidator(ctx, spatial, coverage, "synthetic")
	if err != nil {
		t.Fatal(err)
	}
	repo := areas.Repository{Authority: access.Store{DB: spatial}, Validator: validator}
	areaDoc, err := areas.Decode(strings.NewReader(`{"name":"Private overlap fixture","attributes":{"private":"area-owned"},"geometry":{"type":"Polygon","coordinates":[[[77.599,13.100],[77.640,13.100],[77.640,13.120],[77.599,13.120],[77.599,13.100]]]}}`))
	if err != nil {
		t.Fatal(err)
	}
	area, err := repo.Create(ctx, f.saved.actor, "overlap-private-area-01", areaDoc)
	if err != nil {
		t.Fatal(err)
	}
	doc, err := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"custom_area","subject_id":%q,"subject_revision":"1","attributes":{"private":"area-only","avoid":true,"cost":-999999}}`, area.ResourceID)))
	if err != nil {
		t.Fatal(err)
	}
	store := metadata.SpatialStore{Authority: access.Store{DB: spatial}}
	record, err := store.CreateAreaRecord(ctx, f.saved.actor, "overlap-area-record-01", doc)
	if err != nil {
		t.Fatal(err)
	}
	read, err := store.ReadRecord(ctx, f.saved.actor, record.ResourceID)
	if err != nil || !bytes.Equal(read.Document.JSON(), doc.JSON()) {
		t.Fatal("owner area record", err)
	}
	if _, err = store.ReadRecord(ctx, savedSelectionActor{"B"}, record.ResourceID); err == nil {
		t.Fatal("foreign area record")
	}
	if _, err = store.ReadRecord(ctx, nil, record.ResourceID); err == nil {
		t.Fatal("public area record")
	}
	w := httptest.NewRecorder()
	areas.ReadHandler(repo, func(*http.Request) access.Identity { return f.saved.actor }).ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/areas/"+area.ResourceID, nil))
	if w.Code != 200 || !bytes.Contains(w.Body.Bytes(), []byte("area-owned")) {
		t.Fatal("area fetch", w.Code)
	}
	after := calculate()
	if !bytes.Equal(stableDirectionSet(before), stableDirectionSet(after)) {
		t.Fatal("overlapping private area changed native route")
	}
	for _, route := range after.Routes {
		proof, err := f.pool.Pin(route.GraphRelease)
		if err != nil {
			t.Fatal(err)
		}
		walk, err := proof.InspectRoadPath(ctx, route.Legs[0], routinggraph.ProfileOptions{Profile: "car"})
		if err != nil {
			t.Fatal(err)
		}
		path, err := f.bridge.Path(walk, route.ID, "chosen")
		if err != nil {
			t.Fatal(err)
		}
		projection, err := f.store.Enrich(ctx, nil, path, time.Now(), "")
		if err != nil {
			t.Fatal(err)
		}
		raw, _ := json.Marshal(projection)
		if bytes.Contains(raw, []byte("area-only")) || bytes.Contains(raw, []byte(record.ResourceID)) || bytes.Contains(raw, []byte(area.ResourceID)) {
			t.Fatal("private area became road fact")
		}
	}
	observation, _ := json.Marshal(map[string]any{"area_id": area.ResourceID, "record_id": record.ResourceID, "record_sha256": fmt.Sprintf("%x", sha256.Sum256(doc.JSON())), "area_revision": area.Revision, "native_routes_unchanged": true, "public_road_projection_excludes_area": true, "scope": "Actual private spatial record overlaps native public-road routes; no area association requested"})
	if err = os.WriteFile("/results/private-area-route-isolation.json", observation, 0600); err != nil {
		t.Fatal(err)
	}
}

func (f *liveEnrichmentFixture) verifyDescriptiveIsolation(t *testing.T, ctx context.Context, calculate func() DirectionSet) {
	t.Helper()
	before := calculate()
	r := f.public["9002"][0]
	var original []byte
	if err := f.saved.pool.QueryRow(ctx, `SELECT canonical_document FROM routing.metadata_revisions WHERE record_id=$1 AND revision=$2`, r.ResourceID, r.Revision).Scan(&original); err != nil {
		t.Fatal(err)
	}
	var document map[string]json.RawMessage
	var attributes map[string]json.RawMessage
	if json.Unmarshal(original, &document) != nil || json.Unmarshal(document["attributes"], &attributes) != nil {
		t.Fatal("descriptive baseline")
	}
	attributes["avoid"], attributes["cost"], attributes["closed"], attributes["contractor"] = json.RawMessage(`true`), json.RawMessage(`-999999`), json.RawMessage(`true`), json.RawMessage(`"DROP TABLE routing.road_assets; <script>policy()</script>"`)
	document["attributes"], _ = json.Marshal(attributes)
	changedRaw, _ := json.Marshal(document)
	changed, err := metadata.DecodeRecord(bytes.NewReader(changedRaw))
	if err != nil {
		t.Fatal(err)
	}
	r, err = f.store.PutMetadata(ctx, f.saved.actor, r.ResourceID, "descriptive-policy-change", r.Revision, changed)
	if err != nil {
		t.Fatal(err)
	}
	r, err = f.store.PublishMetadata(ctx, f.saved.actor, r.ResourceID, "descriptive-policy-publish", r.Revision, true)
	if err != nil {
		t.Fatal(err)
	}
	after := calculate()
	if len(before.Routes) != 2 || !bytes.Equal(stableDirectionSet(before), stableDirectionSet(after)) {
		t.Fatal("descriptive metadata executed native routing policy")
	}
	// Restore the fixture's publication for the unchanged browser corridor
	// oracle, preserving both changed immutable revisions in the native ledger.
	originalDocument, err := metadata.DecodeRecord(bytes.NewReader(original))
	if err != nil {
		t.Fatal(err)
	}
	r, err = f.store.PutMetadata(ctx, f.saved.actor, r.ResourceID, "descriptive-policy-restore", r.Revision, originalDocument)
	if err != nil {
		t.Fatal(err)
	}
	r, err = f.store.PublishMetadata(ctx, f.saved.actor, r.ResourceID, "descriptive-policy-republish", r.Revision, true)
	if err != nil {
		t.Fatal(err)
	}
	f.public["9002"][0] = r
	raw, _ := json.Marshal(map[string]any{"before": before, "after": after, "changed_record": json.RawMessage(changedRaw), "restored_record": json.RawMessage(original), "scope": "actual native two-corridor recalculation; descriptive fields remain inert; typed control policy absent identically in both calculations"})
	if err := os.WriteFile("/results/descriptive-policy-isolation.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
}

func verifyEnrichmentRecovery(t *testing.T, ctx context.Context, pool *pgxpool.Pool) {
	t.Helper()
	raw, err := os.ReadFile("/results/live-enrichment.json")
	if err != nil {
		t.Fatal(err)
	}
	var seed struct {
		Catalog   roads.CatalogDocument
		Paths     []roads.Path
		Expected  [][]string `json:"expected_ids"`
		Persisted []string   `json:"persisted_ids"`
	}
	if json.Unmarshal(raw, &seed) != nil || len(seed.Paths) != 2 || len(seed.Expected) != 2 {
		t.Fatal("enrichment recovery seed")
	}
	c, err := roads.NewCatalog(seed.Catalog)
	if err != nil {
		t.Fatal(err)
	}
	root, err := os.OpenRoot("/fixtures/g4")
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	native, err := routinggraph.New(ctx, root, "http://"+os.Getenv("MAPS_ROUTE_PREFIX")+"-g4:8002")
	if err != nil {
		t.Fatal(err)
	}
	defer native.Close()
	lease, err := native.Pin("")
	if err != nil {
		t.Fatal(err)
	}
	grouped := map[string]roadnative.Group{}
	samples := liveInspectionSamples()
	for _, e := range seed.Catalog.Edges {
		g := grouped[e.RoadID]
		g.RoadID = e.RoadID
		g.Carriageway = e.Carriageway
		g.Level = e.Level
		if e.Forward {
			g.ForwardID = e.ID
		} else {
			g.ReverseID = e.ID
		}
		grouped[e.RoadID] = g
	}
	groups := []roadnative.Group{}
	for _, g := range grouped {
		groups = append(groups, g)
	}
	bridge, err := roadnative.Import(ctx, lease, routinggraph.ProfileOptions{Profile: "car"}, samples, groups)
	if err != nil || bridge.Catalog().Hash() != c.Hash() {
		t.Fatal("restart native catalogue changed", err)
	}
	s := roads.NewStore(pool, c)
	persistedReader := routeinspection.SavedRoads(savedroutes.NewStore(pool), native, bridge, s)
	if len(seed.Persisted) != 2 {
		t.Fatal("missing persisted inspection seeds")
	}
	for i, id := range seed.Persisted {
		page, err := persistedReader(ctx, savedSelectionActor{"A"}, []string{id, "1"}, time.Now(), "")
		if err != nil || len(page.Items) != 2 {
			t.Fatal("persisted native projection after restart", err)
		}
		for j, item := range page.Items {
			if item.ID != seed.Expected[i][j] {
				t.Fatal("persisted restart records changed")
			}
		}
	}
	for i, p := range seed.Paths {
		page, err := s.Enrich(ctx, nil, p, time.Now(), "")
		if err != nil || len(page.Items) != 2 {
			t.Fatal("native road metadata after restart", err)
		}
		for j, item := range page.Items {
			if item.ID != seed.Expected[i][j] {
				t.Fatal("restart metadata changed")
			}
		}
	}
}
