//go:build integration

package routing

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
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

// Reuse the complete authored legality graph and its separate covered API. The
// prohibited directed ways/factors are authored before graph construction, while
// eligibility is independently reconstructed from the pinned SDK and source.
func nativePreferenceLegality(t *testing.T, ctx context.Context, admin *pgx.Conn, db *pgxpool.Pool, pool *routinggraph.Pool, lease routinggraph.Lease, gate *routinggraph.ProfileGate, coverage *Coverage, cases []routinggraph.ProfileCase) {
	t.Helper()
	read := func(name string) []byte {
		t.Helper()
		b, e := os.ReadFile("/fixtures/" + name)
		if e != nil {
			t.Fatal(e)
		}
		return b
	}
	var seal routinggraph.RoadInventorySeal
	var targets []struct {
		Case    string  `json:"case_id"`
		Way     string  `json:"way"`
		Forward bool    `json:"forward"`
		Factor  float64 `json:"factor"`
	}
	if json.Unmarshal(read("inventory/seal.json"), &seal) != nil || json.Unmarshal(read("preferences.json"), &targets) != nil || len(targets) != 27 {
		t.Fatal("incomplete independent preference corpus")
	}
	raw := read("inventory/inventory.json")
	evidence, e := lease.InspectRoadInventory(ctx, raw, seal)
	if e != nil {
		t.Fatal(e)
	}
	_, _, _, edges := evidence.Values()
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	exec(`GRANT maps_routing TO ` + pgx.Identifier{db.Config().ConnConfig.User}.Sanitize())
	exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:analysis-control-fixture','legality-editor','editor',true),('urn:analysis-control-fixture','legality-publisher','publisher',true)`)
	editor := controlPrincipal{"legality-editor", time.Now().Add(time.Hour)}
	publisher := controlPrincipal{"legality-publisher", editor.expires}
	byCase := map[string]routinggraph.ProfileCase{}
	wanted := map[string]bool{}
	for _, c := range cases {
		byCase[c.ID] = c
	}
	for _, target := range targets {
		wanted[target.Way] = true
		if target.Factor != .1 {
			t.Fatal("strongest approved factor changed")
		}
	}
	roadStore := roads.NewStore(db, nil)
	groups := []roadnative.Group{}
	for _, edge := range edges {
		if !wanted[edge.Way] || !edge.Forward {
			continue
		}
		reverse := ""
		for _, r := range edges {
			if r.Way == edge.Way && !r.Forward && len(r.Shape) == len(edge.Shape) && r.EndNode != edge.EndNode {
				same := true
				for i := range r.Shape {
					same = same && r.Shape[i] == edge.Shape[i]
				}
				if same {
					if reverse != "" {
						t.Fatal("ambiguous authored physical edge")
					}
					reverse = r.ID
				}
			}
		}
		if reverse == "" {
			t.Fatal("missing physical opposite", edge.Way)
		}
		road, err := roadStore.CreateRoad(ctx, editor, "legality-road-"+edge.ID, "Owned hard restriction "+edge.Way)
		if err != nil {
			t.Fatal(err)
		}
		groups = append(groups, roadnative.Group{ForwardID: edge.ID, ReverseID: reverse, RoadID: road.ResourceID, Carriageway: "owned"})
	}
	bridge, compiler, e := roadnative.InventoryCompiler(ctx, lease, routinggraph.ProfileOptions{Profile: "car"}, raw, seal, groups, routingcontrols.Support{Preference: true, Partial: true})
	if e != nil {
		t.Fatal(e)
	}
	catalog := bridge.Catalog()
	var doc roads.CatalogDocument
	_ = json.Unmarshal(catalog.JSON(), &doc)
	exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, doc.Graph, doc.Profile, catalog.Hash(), catalog.JSON())
	roadStore = roads.NewStore(db, catalog)
	controls := routingcontrols.NewStore(db, compiler)
	configured := ControlCompiler{Binding: ControlBinding{CatalogSHA256: catalog.Hash(), CompilerSHA256: compiler.Fingerprint()}, Compile: controls.Compile}
	handler := server.HandlerWithTelemetry("routing", DirectionsWithControls(pool, coverage, gate, configured), nil, httpapi.NewTelemetry("routing", io.Discard))
	observations := []map[string]any{}
	section := func(way string, forward bool, key string) string {
		t.Helper()
		var edge *roads.Edge
		for i := range doc.Edges {
			if doc.Edges[i].OSMWay == way && doc.Edges[i].Forward == forward {
				if edge != nil {
					t.Fatal("oracle expected one directed physical edge", way)
				}
				edge = &doc.Edges[i]
			}
		}
		if edge == nil {
			t.Fatal("authored edge absent", way, forward)
		}
		from, to := 0, roads.FractionScale
		anchors := edge.Geometry
		if !forward {
			from, to = to, from
			anchors = [2]roads.Point{anchors[1], anchors[0]}
		}
		sel, err := catalog.Resolve(roads.Request{RoadID: edge.RoadID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: edge.ID, From: from, To: to}}, Anchors: anchors})
		if err != nil {
			t.Fatal(err)
		}
		saved, err := roadStore.CreateSection(ctx, editor, key, sel)
		if err != nil {
			t.Fatal(err)
		}
		return saved.ResourceID
	}
	propose := func(c routinggraph.ProfileCase, way string, forward bool, key string) access.Receipt {
		t.Helper()
		now := time.Now().UTC().Truncate(time.Microsecond)
		rule := routingcontrols.Rule{Schema: 1, Graph: doc.Graph, ProfileRelease: doc.Profile, Profile: c.Profile, Kind: "road_preference", From: now.Add(-time.Minute).Format(time.RFC3339Nano), Until: now.Add(time.Hour).Format(time.RFC3339Nano), Section: section(way, forward, key+"-section"), SectionRevision: 1, Factor: .1}
		draft, err := controls.Propose(ctx, editor, key+"-propose", rule)
		if err != nil {
			t.Fatal(err)
		}
		if err = access.NewRouting(db).Grant(ctx, editor, draft.ResourceID, 1, "urn:analysis-control-fixture", publisher.subject, []string{"read", "publish"}); err != nil {
			t.Fatal(err)
		}
		return draft
	}
	calculate := func(c routinggraph.ProfileCase, wantRules int) (int, json.RawMessage) {
		t.Helper()
		body := map[string]any{"locations": c.Locations, "profile": c.Profile, "graph_release": lease.GraphRelease, "coverage_snapshot": coverage.id, "profile_gate": gate.Release()}
		if c.Vehicle != nil {
			body["vehicle"] = c.Vehicle
		}
		raw, _ := json.Marshal(body)
		req := httptest.NewRequest(http.MethodPost, "/api/v1/routes/directions", strings.NewReader(string(raw)))
		req.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, req)
		if c.AccessRejection {
			if w.Code != 422 || !strings.Contains(w.Body.String(), `"ROUTE_ACCESS_REJECTED"`) {
				t.Fatal("source restriction hidden", c.ID, w.Code, w.Body.String())
			}
			return w.Code, json.RawMessage(w.Body.Bytes())
		}
		var result DirectionSet
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &result) != nil || result.ControlPolicy == nil || len(result.ControlPolicy.Revisions) != wantRules || len(result.Routes) == 0 {
			t.Fatal(c.ID, w.Code, w.Body.String())
		}
		for _, route := range result.Routes {
			if len(route.EdgeWalks) != 1 {
				t.Fatal("expected one complete legal leg")
			}
			collapsed := []routinggraph.ExpectedProfileEdge{}
			for _, edge := range route.EdgeWalks[0] {
				v := routinggraph.ExpectedProfileEdge{Way: edge.Way, Forward: edge.Forward}
				if len(collapsed) == 0 || collapsed[len(collapsed)-1] != v {
					collapsed = append(collapsed, v)
				}
			}
			if len(collapsed) != len(c.Expected) {
				t.Fatal("preferred route differs from independent legal walk", c.ID, collapsed, c.Expected)
			}
			for i, v := range collapsed {
				if v != c.Expected[i] {
					t.Fatal("prohibited directed way selected", c.ID, collapsed, c.Expected)
				}
			}
		}
		return w.Code, json.RawMessage(w.Body.Bytes())
	}
	for i, target := range targets {
		c, ok := byCase[target.Case]
		if !ok {
			t.Fatal("missing independent profile case")
		}
		found := false
		for _, edge := range doc.Edges {
			found = found || edge.OSMWay == target.Way && edge.Forward == target.Forward
		}
		if !found {
			// The native builder removes a wholly inaccessible source way. It
			// cannot acquire a fabricated graph identity or section through a
			// preference; the real proposal must refuse the missing binding.
			now := time.Now().UTC().Truncate(time.Microsecond)
			_, err := controls.Propose(ctx, editor, fmt.Sprintf("legality-absent-%03d", i), routingcontrols.Rule{Schema: 1, Graph: doc.Graph, ProfileRelease: doc.Profile, Profile: c.Profile, Kind: "road_preference", From: now.Add(-time.Minute).Format(time.RFC3339Nano), Until: now.Add(time.Hour).Format(time.RFC3339Nano), Section: "10000000-0000-4000-8000-000000000099", SectionRevision: 1, Factor: target.Factor})
			if !errors.Is(err, access.ErrNotFound) {
				t.Fatal("native-excluded way gained a section", c.ID, err)
			}
			status, body := calculate(c, 0)
			observations = append(observations, map[string]any{"case": c.ID, "prohibited_way": target.Way, "prohibited_forward": target.Forward, "requested_factor": target.Factor, "proposal_refusal": "native_edge_absent_unbound_section", "status": status, "body": body})
			continue
		}
		draft := propose(c, target.Way, target.Forward, fmt.Sprintf("legality-case-%03d", i))
		var before string
		counts := func() string {
			var n string
			if err := admin.QueryRow(ctx, `SELECT (SELECT count(*) FROM routing.control_revisions)||'|'||(SELECT count(*) FROM routing.permission_events)||'|'||(SELECT count(*) FROM routing.mutation_receipts)||'|'||(SELECT count(*) FROM routing.mutation_outbox)`).Scan(&n); err != nil {
				t.Fatal(err)
			}
			return n
		}
		before = counts()
		_, err := controls.Approve(ctx, publisher, draft.ResourceID, fmt.Sprintf("legality-approve-%03d", i), 1)
		kind := ""
		switch {
		case errors.Is(err, routingcontrols.ErrConflict):
			kind = "hard_legality_conflict"
		case errors.Is(err, routingcontrols.ErrUnsupported):
			kind = "uncertified_semantics"
		default:
			t.Fatal("strongest illegal preference accepted", c.ID, err)
		}
		if counts() != before {
			t.Fatal("refused approval changed revision/audit/outbox")
		}
		pin, err := controls.Compile(ctx, c.Profile, time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))
		if err != nil || len(pin.Policy().Payload.Factors) != 0 || len(pin.Policy().Revisions) != 0 {
			t.Fatal("refused preference became active", err)
		}
		status, body := calculate(c, 0)
		observations = append(observations, map[string]any{"case": c.ID, "prohibited_way": target.Way, "prohibited_forward": target.Forward, "requested_factor": target.Factor, "approval_refusal": kind, "status": status, "body": body, "policy": pin.Policy(), "atomic_refusal": true})
	}
	// The same real compiler/engine does accept the strongest factor on a legal
	// directed forward way; global preference disablement cannot satisfy the negatives.
	c := byCase["oneway-forward-car"]
	positive := propose(c, "1001", true, "legality-positive-001")
	approved, e := controls.Approve(ctx, publisher, positive.ResourceID, "legality-positive-approve", 1)
	if e != nil {
		t.Fatal("legal strongest preference unsupported", e)
	}
	pin, e := controls.Compile(ctx, c.Profile, time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))
	if e != nil || len(pin.Policy().Payload.Factors) != 1 || pin.Policy().Payload.Factors[0].Factor != .1 {
		t.Fatal("legal preference absent", e)
	}
	status, body := calculate(c, 1)
	observations = append(observations, map[string]any{"case": "legal-strongest-positive", "status": status, "body": body, "policy": pin.Policy()})
	if _, e = controls.Withdraw(ctx, publisher, approved.ResourceID, "legality-positive-withdraw", 2); e != nil {
		t.Fatal(e)
	}
	proof, _ := json.MarshalIndent(map[string]any{"cases": observations, "catalog": json.RawMessage(catalog.JSON()), "compiler_sha256": compiler.Fingerprint(), "scope": "27 source/native hard-restriction refusal paths and legal strongest-factor positive on authored two-corridor graph; fixed principals; no source/production admission."}, "", "  ")
	if e = os.WriteFile("/results/preference-legality.json", proof, 0600); e != nil {
		t.Fatal(e)
	}
}
