//go:build integration

package routingcontrols

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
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
	calculate("truck-preference-baseline", "truck", r.From, true, false, points)
	calculate("bicycle-preference-baseline", "bicycle", r.From, false, false, points)
	pref := approve("engine-preference-01", r)
	calculate("directed-preference", "car", r.From, true, false, points)
	calculate("reverse-unaffected", "car", r.From, false, false, [][2]float64{points[1], points[0]})
	calculate("truck-preference-unaffected", "truck", r.From, true, false, points)
	calculate("bicycle-preference-unaffected", "bicycle", r.From, false, false, points)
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
	// Approval is current at acceptance; explicit departure determines validity.
	// This future interval is relative to the observed fixture wall clock.
	future := r
	future.Kind, future.Section, future.SectionRevision, future.Factor = "polygon_exclusion", "", 0, 0
	future.Polygon = []Point{{77.5945, 12.9695}, {77.5955, 12.9695}, {77.5955, 12.9705}, {77.5945, 12.9705}, {77.5945, 12.9695}}
	from := time.Now().UTC().Add(30 * time.Minute).Truncate(time.Second)
	until := from.Add(30 * time.Minute)
	future.From, future.Until = from.Format(time.RFC3339Nano), until.Format(time.RFC3339Nano)
	temporal := approve("engine-future-departure", future)
	calculate("future-departure-before-start", "car", from.Add(-time.Microsecond).Format(time.RFC3339Nano), false, false, points)
	calculate("future-departure-at-start", "car", future.From, true, false, points)
	calculate("future-departure-offset", "car", from.In(time.FixedZone("owned-offset", 19800)).Format(time.RFC3339Nano), true, false, points)
	calculate("departure-before-expiry-route-crosses", "car", until.Add(-time.Second).Format(time.RFC3339Nano), true, false, points)
	calculate("future-departure-at-expiry", "car", future.Until, false, false, points)
	calculate("future-departure-after-expiry", "car", until.Add(time.Microsecond).Format(time.RFC3339Nano), false, false, points)
	withdraw(temporal, "engine-future-withdraw")
	calculate("future-departure-withdrawn", "car", future.From, false, false, points)
	// Hold the exact accepted policy across an actual clock boundary. The next
	// acceptance uses a post-expiry departure; retained bytes never change.
	expiring := future
	expiring.From = time.Now().UTC().Truncate(time.Microsecond).Add(-time.Minute).Format(time.RFC3339Nano)
	expiry := time.Now().UTC().Truncate(time.Microsecond).Add(1500 * time.Millisecond)
	expiring.Until = expiry.Format(time.RFC3339Nano)
	exp := approve("engine-inflight-expiry", expiring)
	accepted, e := s.Compile(ctx, "car", time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))
	if e != nil || len(accepted.Policy().Revisions) != 1 {
		t.Fatal("expiry acceptance", e)
	}
	before := accepted.JSON()
	select {
	case <-time.After(time.Until(expiry) + 20*time.Millisecond):
	case <-ctx.Done():
		t.Fatal(ctx.Err())
	}
	if !bytes.Equal(before, accepted.JSON()) {
		t.Fatal("expired accepted snapshot changed")
	}
	cases = append(cases, engineCase{"inflight-pinned-across-expiry", accepted.JSON(), points, true, false})
	calculate("new-acceptance-after-expiry", "car", time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano), false, false, points)
	if e = os.WriteFile(dir+"/clock-boundaries.json", []byte(fmt.Sprintf(`{"expiry":%q,"accepted_departure":%q,"resumed_at":%q,"route_crosses_expiry_seconds":1}`, expiring.Until, accepted.Policy().Departure, time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))), 0600); e != nil {
		t.Fatal(e)
	}
	withdraw(exp, "engine-inflight-expiry-withdraw")
	// Adjacent windows use one frozen departure interpretation. Simulate the
	// trusted acceptance clock moving across the boundary through explicit UTC
	// instants, and compare an equivalent +05:30 departure. Never alter host time.
	boundary := time.Now().UTC().Add(time.Hour).Truncate(time.Microsecond)
	left, right := future, future
	left.From, left.Until = boundary.Add(-time.Hour).Format(time.RFC3339Nano), boundary.Format(time.RFC3339Nano)
	right.From, right.Until = left.Until, boundary.Add(time.Hour).Format(time.RFC3339Nano)
	right.Polygon = []Point{{77.5945, 12.9795}, {77.5955, 12.9795}, {77.5955, 12.9805}, {77.5945, 12.9805}, {77.5945, 12.9795}}
	leftReceipt := approve("engine-adjacent-left", left)
	rightReceipt := approve("engine-adjacent-right", right)
	leftAccepted, e := s.Compile(ctx, "car", boundary.Add(-time.Microsecond).Format(time.RFC3339Nano))
	if e != nil || len(leftAccepted.Policy().Revisions) != 1 || leftAccepted.Policy().Revisions[0].ID != leftReceipt.ResourceID {
		t.Fatal("adjacent left policy", e)
	}
	retainedLeft := leftAccepted.JSON()
	withdraw(leftReceipt, "engine-adjacent-left-withdraw")
	rightAccepted, e := s.Compile(ctx, "car", boundary.In(time.FixedZone("owned-offset", 19800)).Format(time.RFC3339Nano))
	if e != nil || len(rightAccepted.Policy().Revisions) != 1 || rightAccepted.Policy().Revisions[0].ID != rightReceipt.ResourceID || rightAccepted.Policy().Departure != boundary.Format(time.RFC3339Nano) {
		t.Fatal("adjacent right policy", e)
	}
	if !bytes.Equal(retainedLeft, leftAccepted.JSON()) || rightAccepted.Policy().Epoch <= leftAccepted.Policy().Epoch {
		t.Fatal("withdrawal changed accepted policy or omitted new epoch")
	}
	cases = append(cases, engineCase{"adjacent-before-boundary-pinned", leftAccepted.JSON(), points, true, false}, engineCase{"adjacent-at-boundary-offset", rightAccepted.JSON(), points, false, false})
	withdraw(rightReceipt, "engine-adjacent-right-withdraw")
	calculate("adjacent-at-boundary-withdrawn", "car", right.From, false, false, points)
	adjacent, _ := json.Marshal(map[string]any{"boundary": boundary.Format(time.RFC3339Nano), "before": leftAccepted.Policy(), "at_boundary": rightAccepted.Policy(), "retained_before_sha256": digest.Hex(retainedLeft), "retained_after_sha256": digest.Hex(leftAccepted.JSON()), "clock": "Explicit trusted departure clock advances across frozen boundary; host wall clock unchanged", "left_withdrawn_before_new_acceptance": true})
	if e = os.WriteFile(dir+"/adjacent-clock-boundaries.json", adjacent, 0600); e != nil {
		t.Fatal(e)
	}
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
