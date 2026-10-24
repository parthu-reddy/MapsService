//go:build integration

package routingcontrols

import (
	"context"
	"encoding/json"
	"os"
	"testing"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/roads"
)

func nativeEnginePolicies(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, a, p principal) {
	t.Helper()
	dir := os.Getenv("MAPS_PROBE_OUTPUT")
	var fixture struct {
		Graph string              `json:"graph"`
		IDs   []string            `json:"ids"`
		Legal map[string]Legality `json:"legal"`
	}
	b, e := os.ReadFile(dir + "/fixture.json")
	if e != nil || json.Unmarshal(b, &fixture) != nil || len(fixture.IDs) != 2 {
		t.Fatal("native fixture evidence missing", e)
	}
	rs := roads.NewStore(pool, nil)
	road, e := rs.CreateRoad(ctx, a, "engine-road-create-01", "Reviewed straight native fixture")
	if e != nil {
		t.Fatal(e)
	}
	d := roads.CatalogDocument{Schema: 1, Graph: fixture.Graph, Profile: "p02-native-v1", SourceSHA256: "8cdaa786c5ccf9a50e9bbcfe54b082add3921ff93c779d744a89a9ce13634310", Edges: []roads.Edge{
		{ID: fixture.IDs[0], Segment: "low-1", RoadID: road.ResourceID, Forward: true, Carriageway: "low", OSMWay: "101", Geometry: [2]roads.Point{{77.590, 12.970}, {77.600, 12.970}}, Nodes: [2]string{"1", "2"}},
		{ID: fixture.IDs[1], Segment: "low-2", RoadID: road.ResourceID, Forward: true, Carriageway: "low", OSMWay: "101", Geometry: [2]roads.Point{{77.600, 12.970}, {77.610, 12.970}}, Nodes: [2]string{"2", "3"}},
	}}
	catalog, e := roads.NewCatalog(d)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = admin.Exec(ctx, `INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, d.Graph, d.Profile, catalog.Hash(), catalog.JSON()); e != nil {
		t.Fatal(e)
	}
	c, e := NewCompiler(catalog, Support{true, true, true, true}, fixture.Legal)
	if e != nil {
		t.Fatal(e)
	}
	s := NewStore(pool, c)
	authority := access.NewRouting(pool)
	type engineCase struct {
		Name    string          `json:"name"`
		Policy  json.RawMessage `json:"policy"`
		Points  [][2]float64    `json:"points"`
		High    bool            `json:"high"`
		NoRoute bool            `json:"no_route"`
	}
	cases := []engineCase{}
	points := [][2]float64{{77.590, 12.970}, {77.610, 12.970}}
	calculate := func(name, profile, at string, high, noRoute bool, pts [][2]float64) {
		t.Helper()
		x, e := s.Compile(ctx, profile, at)
		if e != nil {
			t.Fatal(name, e)
		}
		cases = append(cases, engineCase{name, x.JSON(), pts, high, noRoute})
	}
	approve := func(key string, r Rule) access.Receipt {
		t.Helper()
		x, e := s.Propose(ctx, a, key, r)
		if e != nil {
			t.Fatal(e)
		}
		if e = authority.Grant(ctx, a, x.ResourceID, 1, "urn:owned-control-fixture", "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		x, e = s.Approve(ctx, p, x.ResourceID, key+"-approve", 1)
		if e != nil {
			t.Fatal(e)
		}
		return x
	}
	withdraw := func(x access.Receipt, key string) {
		t.Helper()
		if _, e := s.Withdraw(ctx, p, x.ResourceID, key, 2); e != nil {
			t.Fatal(e)
		}
	}
	r := base()
	r.Graph = d.Graph
	r.ProfileRelease = d.Profile
	r.Polygon = []Point{{77.5945, 12.9695}, {77.5955, 12.9695}, {77.5955, 12.9705}, {77.5945, 12.9705}, {77.5945, 12.9695}}
	calculate("baseline", "car", r.From, false, false, points)
	if _, e = s.Propose(ctx, a, "engine-draft-only", r); e != nil {
		t.Fatal(e)
	}
	calculate("draft-inert", "car", r.From, false, false, points)
	poly := approve("engine-polygon-01", r)
	calculate("polygon-approved", "car", r.From, true, false, points)
	calculate("polygon-offset", "car", "2026-10-22T05:30:00+05:30", true, false, points)
	calculate("future-after-expiry", "car", r.Until, false, false, points)
	withdraw(poly, "engine-polygon-withdraw")
	calculate("polygon-withdrawn", "car", r.From, false, false, points)
	r.Kind = "vehicle_constraints"
	r.Polygon = nil
	r.Profile = "truck"
	r.Height = 2
	truck := approve("engine-truck-low", r)
	calculate("truck-low", "truck", r.From, false, false, points)
	withdraw(truck, "engine-truck-low-withdraw")
	r.Height = 3
	truck = approve("engine-truck-high", r)
	calculate("truck-high", "truck", r.From, true, false, points)
	withdraw(truck, "engine-truck-high-withdraw")
	rs = roads.NewStore(pool, catalog)
	selection, e := catalog.Resolve(roads.Request{RoadID: road.ResourceID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: fixture.IDs[0], From: 0, To: 1000000}, {EdgeID: fixture.IDs[1], From: 0, To: 1000000}}, Anchors: [2]roads.Point{{77.590, 12.970}, {77.610, 12.970}}})
	if e != nil {
		t.Fatal(e)
	}
	section, e := rs.CreateSection(ctx, a, "engine-section-create", selection)
	if e != nil {
		t.Fatal(e)
	}
	r.Kind = "road_preference"
	r.Profile = "car"
	r.Height = 0
	r.Section = section.ResourceID
	r.SectionRevision = 1
	r.Factor = 100
	pref := approve("engine-preference-01", r)
	calculate("directed-preference", "car", r.From, true, false, points)
	calculate("reverse-unaffected", "car", r.From, false, false, [][2]float64{points[1], points[0]})
	withdraw(pref, "engine-preference-withdraw")
	selection, e = catalog.Resolve(roads.Request{RoadID: road.ResourceID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: fixture.IDs[0], From: 250000, To: 750000}}, Anchors: [2]roads.Point{{77.5925, 12.970}, {77.5975, 12.970}}})
	if e != nil {
		t.Fatal(e)
	}
	section, e = rs.CreateSection(ctx, a, "engine-partial-create", selection)
	if e != nil {
		t.Fatal(e)
	}
	r.Section = section.ResourceID
	pref = approve("engine-partial-pref", r)
	calculate("partial-outside", "car", r.From, false, false, [][2]float64{{77.5901, 12.970}, {77.5915, 12.970}})
	calculate("partial-inside", "car", r.From, true, false, points)
	withdraw(pref, "engine-partial-withdraw")
	r.Kind = "polygon_exclusion"
	r.Section = ""
	r.SectionRevision = 0
	r.Factor = 0
	r.Polygon = []Point{{77.5945, 12.968}, {77.5955, 12.968}, {77.5955, 12.982}, {77.5945, 12.982}, {77.5945, 12.968}}
	poly = approve("engine-all-excluded", r)
	calculate("policy-no-route", "car", r.From, false, true, points)
	withdraw(poly, "engine-all-withdraw")
	raw, _ := json.Marshal(cases)
	if e = os.WriteFile(dir+"/engine-cases.json", raw, 0600); e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile(dir+"/reviewed-native-catalog.json", catalog.JSON(), 0600); e != nil {
		t.Fatal(e)
	}
}
