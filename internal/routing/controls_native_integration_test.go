//go:build integration

package routing

import (
	"context"
	"encoding/json"
	"io"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/roadnative"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
)

type controlPrincipal struct {
	subject string
	expires time.Time
}

func (p controlPrincipal) Authority() (string, string, bool, time.Time) {
	return "urn:analysis-control-fixture", p.subject, true, p.expires
}

// Extend the existing actual profile/coverage fixture; approval/store invariants
// stay with routingcontrols. These assertions own the newly composed public
// handler and native protocol, current policy selection and analysis isolation.
func nativeControlledServing(t *testing.T, ctx context.Context, admin *pgx.Conn, db *pgxpool.Pool, pool *routinggraph.Pool, lease routinggraph.Lease, gate *routinggraph.ProfileGate, coverage *Coverage, workers AnalysisWorkers, request func(*testing.T, *httptest.Server, string, any, int, string) json.RawMessage) {
	t.Helper()
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	exec(`GRANT maps_routing TO ` + pgx.Identifier{db.Config().ConnConfig.User}.Sanitize())
	exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:analysis-control-fixture','editor','editor',true),('urn:analysis-control-fixture','publisher','publisher',true)`)
	a := controlPrincipal{"editor", time.Now().Add(time.Hour)}
	publisher := controlPrincipal{"publisher", a.expires}
	road, e := roads.NewStore(db, nil).CreateRoad(ctx, a, "analysis-control-road-01", "Owned matrix component")
	if e != nil {
		t.Fatal(e)
	}
	points := []routinggraph.Point{{Lon: 77.65, Lat: 12.95}, {Lon: 77.655, Lat: 12.95}}
	opt := routinggraph.ProfileOptions{Profile: "car"}
	evidence, e := lease.InspectRoadCatalog(ctx, []routinggraph.Point{{Lon: 77.6525, Lat: 12.95}}, opt)
	if e != nil {
		t.Fatal(e)
	}
	_, _, _, edges := evidence.Values()
	forward, reverse := "", ""
	for _, edge := range edges {
		if len(edge.Shape) > 1 && edge.Shape[0] == [2]float64{77.65, 12.95} && edge.Shape[len(edge.Shape)-1] == [2]float64{77.655, 12.95} {
			if edge.Forward {
				forward = edge.ID
			} else {
				reverse = edge.ID
			}
		}
	}
	if forward == "" || reverse == "" {
		t.Fatal("independent authored matrix edge missing")
	}
	bridge, e := roadnative.Import(ctx, lease, opt, []routinggraph.Point{{Lon: 77.6525, Lat: 12.95}}, []roadnative.Group{{ForwardID: forward, ReverseID: reverse, RoadID: road.ResourceID, Carriageway: "matrix"}})
	if e != nil {
		t.Fatal(e)
	}
	catalog := bridge.Catalog()
	var doc roads.CatalogDocument
	_ = json.Unmarshal(catalog.JSON(), &doc)
	exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, doc.Graph, doc.Profile, catalog.Hash(), catalog.JSON())
	// This authored component has no height/access restrictions; the existing
	// source/90-case gate remains authoritative for paths leaving this component.
	legal := map[string]routingcontrols.Legality{}
	for _, edge := range doc.Edges {
		for _, profile := range []string{"car", "truck", "bicycle", "pedestrian"} {
			legal[profile+":"+edge.ID] = routingcontrols.Legality{Allowed: true}
		}
	}
	compiler, e := routingcontrols.NewCompiler(catalog, routingcontrols.Support{Vehicle: true, Polygon: true, Preference: true, Partial: true}, legal)
	if e != nil {
		t.Fatal(e)
	}
	store := routingcontrols.NewStore(db, compiler)
	configured := ControlCompiler{Binding: ControlBinding{CatalogSHA256: catalog.Hash(), CompilerSHA256: compiler.Fingerprint()}, Compile: store.Compile}
	h := DirectionsWithControls(pool, coverage, gate, configured)
	s := httptest.NewTLSServer(server.HandlerWithTelemetry("routing", h, nil, httpapi.NewTelemetry("routing", io.Discard)))
	defer s.Close()
	analysis, e := AnalysisWithControls(workers, coverage, gate, nil, configured)
	if e != nil {
		t.Fatal(e)
	}
	as := httptest.NewTLSServer(server.HandlerWithTelemetry("routing", analysis, nil, httpapi.NewTelemetry("routing", io.Discard)))
	defer as.Close()
	body := map[string]any{"locations": points, "profile": "car", "graph_release": lease.GraphRelease, "profile_gate": gate.Release(), "coverage_snapshot": coverage.id}
	calculate := func() DirectionSet {
		t.Helper()
		raw := request(t, s, "/api/v1/routes/directions", body, 200, "")
		var v DirectionSet
		if json.Unmarshal(raw, &v) != nil || len(v.Routes) == 0 || v.ControlPolicy == nil || v.ControlPolicy.Fingerprint == "" || !v.Routes[0].CoverageValidated {
			t.Fatal("controlled response lost policy/path", string(raw))
		}
		return v
	}
	baseline := calculate()
	if len(baseline.ControlPolicy.Revisions) != 0 {
		t.Fatal("unexpected baseline rules")
	}
	now := time.Now().UTC().Truncate(time.Microsecond)
	rule := routingcontrols.Rule{Schema: 1, Graph: doc.Graph, ProfileRelease: doc.Profile, Profile: "car", Kind: "polygon_exclusion", From: now.Add(-time.Minute).Format(time.RFC3339Nano), Until: now.Add(time.Hour).Format(time.RFC3339Nano), Polygon: []routingcontrols.Point{{77.6522, 12.9498}, {77.6528, 12.9498}, {77.6528, 12.9502}, {77.6522, 12.9502}, {77.6522, 12.9498}}}
	proposal, e := store.Propose(ctx, a, "analysis-polygon-propose", rule)
	if e != nil {
		t.Fatal(e)
	}
	draft := calculate()
	if draft.Routes[0].Distance != baseline.Routes[0].Distance || len(draft.ControlPolicy.Revisions) != 0 {
		t.Fatal("draft changed pathfinding")
	}
	if e = access.NewRouting(db).Grant(ctx, a, proposal.ResourceID, 1, "urn:analysis-control-fixture", "publisher", []string{"read", "publish"}); e != nil {
		t.Fatal(e)
	}
	approved, e := store.Approve(ctx, publisher, proposal.ResourceID, "analysis-polygon-approve", 1)
	if e != nil {
		t.Fatal(e)
	}
	changed := calculate()
	if changed.Routes[0].Distance < baseline.Routes[0].Distance*2 || len(changed.ControlPolicy.Revisions) != 1 || changed.ControlPolicy.Revisions[0].ID != approved.ResourceID || changed.ControlPolicy.Epoch <= draft.ControlPolicy.Epoch {
		t.Fatal("approval did not precede pathfinding", baseline.Routes[0].Distance, changed.Routes[0].Distance)
	}
	matrix := request(t, as, "/api/v1/routes/matrix", map[string]any{"profile": "car", "sources": points[:1], "targets": points[1:]}, 200, "")
	var mv struct {
		ControlPolicy *ControlContext `json:"control_policy"`
		Data          analysisMatrix  `json:"data"`
	}
	if json.Unmarshal(matrix, &mv) != nil || mv.ControlPolicy == nil || len(mv.ControlPolicy.Revisions) != 1 || mv.Data.Cells[0][0].Distance == nil || *mv.Data.Cells[0][0].Distance < baseline.Routes[0].Distance*2 {
		t.Fatal("matrix bypassed mandatory policy", string(matrix))
	}
	request(t, as, "/api/v1/routes/isochrones", map[string]any{"profile": "car", "origin": points[0], "metric": "time_s", "cutoffs": []int{60}}, 422, "CONTROL_POLICY_UNSUPPORTED")
	pinned, e := store.Compile(ctx, "car", time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))
	if e != nil {
		t.Fatal(e)
	}
	if _, e = store.Withdraw(ctx, publisher, approved.ResourceID, "analysis-polygon-withdraw", approved.Revision); e != nil {
		t.Fatal(e)
	}
	withdrawn := calculate()
	if withdrawn.Routes[0].Distance != baseline.Routes[0].Distance || len(withdrawn.ControlPolicy.Revisions) != 0 || withdrawn.ControlPolicy.Epoch <= changed.ControlPolicy.Epoch {
		t.Fatal("new request retained withdrawn policy")
	}
	acceptedOpt, e := opt.WithControls(pinned)
	if e != nil {
		t.Fatal(e)
	}
	inflight, e := gate.Directions(ctx, lease, points, acceptedOpt)
	if e != nil || len(inflight) == 0 || inflight[0].Distance < baseline.Routes[0].Distance*2 {
		t.Fatal("accepted context changed in flight", e)
	}
	selection, e := catalog.Resolve(roads.Request{RoadID: road.ResourceID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: forward, From: 0, To: roads.FractionScale}}, Anchors: [2]roads.Point{{77.65, 12.95}, {77.655, 12.95}}})
	if e != nil {
		t.Fatal(e)
	}
	section, e := roads.NewStore(db, catalog).CreateSection(ctx, a, "analysis-control-section", selection)
	if e != nil {
		t.Fatal(e)
	}
	approve := func(key string, r routingcontrols.Rule) access.Receipt {
		t.Helper()
		x, e := store.Propose(ctx, a, key, r)
		if e != nil {
			t.Fatal(e)
		}
		if e = access.NewRouting(db).Grant(ctx, a, x.ResourceID, 1, "urn:analysis-control-fixture", "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		x, e = store.Approve(ctx, publisher, x.ResourceID, key+"-approve", 1)
		if e != nil {
			t.Fatal(e)
		}
		return x
	}
	rule.Kind = "road_preference"
	rule.Polygon = nil
	rule.Section = section.ResourceID
	rule.SectionRevision = 1
	rule.Factor = 100
	pref := approve("analysis-preference", rule)
	preferred := calculate()
	if preferred.Routes[0].Distance < baseline.Routes[0].Distance*2 || len(preferred.ControlPolicy.Revisions) != 1 {
		t.Fatal("preference absent before pathfinding")
	}
	if _, e = store.Withdraw(ctx, publisher, pref.ResourceID, "analysis-preference-withdraw", pref.Revision); e != nil {
		t.Fatal(e)
	}
	// The existing independently authored low/high corridor has a 2.5 m low
	// bridge. The approved 3 m minimum must outweigh the request's 2 m height.
	body["profile"] = "truck"
	body["vehicle"] = routinggraph.Vehicle{Height: 2, Width: 2.5, Length: 8, Weight: 10000}
	body["locations"] = []routinggraph.Point{{Lon: 77.59, Lat: 12.97}, {Lon: 77.61, Lat: 12.97}}
	low := calculate()
	rule.Kind = "vehicle_constraints"
	rule.Profile = "truck"
	rule.Height = 3
	rule.Section = ""
	rule.SectionRevision = 0
	rule.Factor = 0
	vehicle := approve("analysis-vehicle-height", rule)
	high := calculate()
	lowWay, highWay := true, true
	for _, walk := range low.Routes[0].EdgeWalks {
		for _, edge := range walk {
			lowWay = lowWay && edge.Way == "101"
		}
	}
	for _, walk := range high.Routes[0].EdgeWalks {
		for _, edge := range walk {
			highWay = highWay && edge.Way == "102"
		}
	}
	if !lowWay || !highWay || low.Routes[0].Distance < 2165 || low.Routes[0].Distance > 2175 || high.Routes[0].Distance < 3100 || high.Routes[0].Distance > 3120 || len(high.ControlPolicy.Revisions) != 1 {
		t.Fatal("approved vehicle constraint ignored", low.Routes[0].Distance, high.Routes[0].Distance)
	}
	if _, e = store.Withdraw(ctx, publisher, vehicle.ResourceID, "analysis-vehicle-withdraw", vehicle.Revision); e != nil {
		t.Fatal(e)
	}
	body["control_policy"] = map[string]any{"height": 1}
	request(t, s, "/api/v1/routes/directions", body, 400, "MALFORMED_REQUEST")
}
