//go:build integration

package graphupgrade

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"sort"
	"testing"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
)

// P10-T043: an engine-built G2 changes the edge IDs under a section that a
// separately approved G1 road_preference control depends on. The upgrade must
// block the old approval on G2 (never drop it, never reuse its G1 edge IDs),
// and only a fresh target revision with its own approval may compile on G2.
//
// The window is disjoint from the polygon control of
// SavedHistoryAndControlApprovalNotMigrated so each compile sees exactly the
// rules this procedure owns.
const (
	controlFrom   = "2027-06-01T00:00:00Z"
	controlUntil  = "2028-01-01T00:00:00Z"
	controlDepart = "2027-07-01T00:00:00Z"
)

type controlUpgrade struct {
	t                *testing.T
	ctx              context.Context
	catalogues       [2]*roads.Catalog
	documents        [2]roads.CatalogDocument
	leases           [2]routinggraph.Lease
	stores           [2]routingcontrols.Store
	points           []routinggraph.Point
	section, control string
	g1Accepted       routingcontrols.Accepted
	g1Spans          []roads.Span
	changed          map[string]string
	approved         int64
	proof            map[string]any
}

// Trusted fixture legality: every directed edge of the engine-built catalogue
// is car-routable (the car route below traverses them). Absent entries fail
// closed in the compiler.
func fixtureLegality(d roads.CatalogDocument) map[string]routingcontrols.Legality {
	out := map[string]routingcontrols.Legality{}
	for _, e := range d.Edges {
		out["car:"+e.ID] = routingcontrols.Legality{Allowed: true}
	}
	return out
}

// factorSpans is the compiled policy's exact edge intervals.
func factorSpans(a routingcontrols.Accepted) []roads.Span {
	out := []roads.Span{}
	for _, f := range a.Policy().Payload.Factors {
		out = append(out, roads.Span{EdgeID: f.Edge, From: f.From, To: f.To})
	}
	sort.Slice(out, func(i, j int) bool {
		return out[i].EdgeID < out[j].EdgeID || out[i].EdgeID == out[j].EdgeID && out[i].From < out[j].From
	})
	return out
}

// sectionSpans is what the catalogue resolved for one stored section revision.
func sectionSpans(t *testing.T, selection roads.Selection) []roads.Span {
	t.Helper()
	var d struct {
		Bindings []roads.Span `json:"bindings"`
	}
	if err := json.Unmarshal(selection.JSON(), &d); err != nil || len(d.Bindings) == 0 {
		t.Fatal("section bindings", err)
	}
	sort.Slice(d.Bindings, func(i, j int) bool {
		a, b := d.Bindings[i], d.Bindings[j]
		return a.EdgeID < b.EdgeID || a.EdgeID == b.EdgeID && a.From < b.From
	})
	return d.Bindings
}

func geometry(d roads.CatalogDocument) map[string]string {
	out := map[string]string{}
	for _, e := range d.Edges {
		raw, _ := json.Marshal([]any{e.Geometry, e.Shape})
		out[e.ID] = string(raw)
	}
	return out
}

func spansJSON(s []roads.Span) string { raw, _ := json.Marshal(s); return string(raw) }

func controlledRoute(ctx context.Context, lease routinggraph.Lease, points []routinggraph.Point, a routingcontrols.Accepted) error {
	opt, err := (routinggraph.ProfileOptions{Profile: "car"}).WithControls(a)
	if err != nil {
		return err
	}
	_, err = lease.RouteProfileCandidate(ctx, points, opt)
	return err
}

// beforeUpgrade approves a road_preference control on the G1 section revision
// and proves it compiles and routes on G1.
func beforeUpgrade(t *testing.T, ctx context.Context, routing access.Beginner, catalogues [2]*roads.Catalog, leases [2]routinggraph.Lease, points []routinggraph.Point, section string, g1Selection roads.Selection, author, publisher principal, key func() string, grant func(string, int64, principal, ...string)) *controlUpgrade {
	t.Helper()
	c := &controlUpgrade{t: t, ctx: ctx, catalogues: catalogues, leases: leases, points: points, section: section, proof: map[string]any{}}
	for i := 0; i < 2; i++ {
		if err := json.Unmarshal(catalogues[i].JSON(), &c.documents[i]); err != nil {
			t.Fatal(err)
		}
		compiler, err := routingcontrols.NewCompiler(catalogues[i], routingcontrols.Support{Preference: true, Partial: true}, fixtureLegality(c.documents[i]))
		if err != nil {
			t.Fatal(err)
		}
		c.stores[i] = routingcontrols.NewStore(routing, compiler)
	}
	g1, g2 := geometry(c.documents[0]), geometry(c.documents[1])
	rule := routingcontrols.Rule{Schema: 1, Kind: "road_preference", Graph: c.documents[0].Graph, ProfileRelease: c.documents[0].Profile, Profile: "car", From: controlFrom, Until: controlUntil, Section: section, SectionRevision: 1, Factor: 5}
	r, err := c.stores[0].Propose(ctx, author, key(), rule)
	if err != nil {
		t.Fatal("G1 control proposal", err)
	}
	c.control = r.ResourceID
	grant(c.control, r.Revision, publisher, "read", "publish")
	if r, err = c.stores[0].Approve(ctx, publisher, c.control, key(), r.Revision); err != nil {
		t.Fatal("G1 control approval", err)
	}
	c.approved = r.Revision
	if c.g1Accepted, err = c.stores[0].Compile(ctx, "car", controlDepart); err != nil {
		t.Fatal("G1 compile", err)
	}
	c.g1Spans = factorSpans(c.g1Accepted)
	if len(c.g1Spans) == 0 || c.g1Accepted.Policy().Graph != c.documents[0].Graph {
		t.Fatal("G1 policy carries no section factors", c.g1Spans)
	}
	if spansJSON(c.g1Spans) != spansJSON(sectionSpans(t, g1Selection)) {
		t.Fatal("G1 factors are not the G1 section resolution", c.g1Spans)
	}
	// Precondition: G2 removes or reshapes every controlled G1 edge, so a
	// carried bare ID would name a different road extent (or nothing).
	c.changed = map[string]string{}
	for _, span := range c.g1Spans {
		old, ok := g1[span.EdgeID]
		if !ok {
			t.Fatal("G1 factor outside the G1 catalogue", span.EdgeID)
		}
		switch now, kept := g2[span.EdgeID]; {
		case !kept:
			c.changed[span.EdgeID] = "removed_in_g2"
		case now != old:
			c.changed[span.EdgeID] = "geometry_changed_in_g2"
		}
	}
	if len(c.changed) != len(c.g1Spans) {
		t.Fatal("fixture precondition: G2 must change every controlled edge ID or geometry", c.changed, c.g1Spans)
	}
	if err = controlledRoute(ctx, leases[0], points, c.g1Accepted); err != nil {
		t.Fatal("G1 controlled route", err)
	}
	c.proof["g1"] = map[string]any{"graph": c.documents[0].Graph, "control": c.control, "approved_revision": c.approved, "section_revision": 1, "factor_spans": c.g1Spans, "g2_edge_change": c.changed, "compiled_policy_sha256": digest.Hex(c.g1Accepted.JSON()), "controlled_route": "ok"}
	return c
}

// afterUpgrade runs once the section's target revision is accepted onto G2
// and G2 is the active set.
func (c *controlUpgrade) afterUpgrade(t *testing.T, routing access.Beginner, store Store, worker, author, publisher principal, key func() string, grant func(string, int64, principal, ...string), sectionRevision int64, target roads.Selection, plan func(...Ref) Plan) {
	t.Helper()
	target2Spans := sectionSpans(t, target)
	if target.Graph() != c.documents[1].Graph || target.State() != "matched" {
		t.Fatal("accepted G2 section", target.Graph(), target.State())
	}
	ctx := c.ctx
	// The upgrade reviews the control instead of carrying it: its only
	// decision is quarantine, and its availability is target reapproval.
	grant(c.control, c.approved, worker, "read", "edit")
	job, err := store.Enqueue(ctx, worker, key(), plan(Ref{c.control, c.approved}))
	if err != nil {
		t.Fatal("control upgrade enqueue", err)
	}
	if job, err = store.Step(ctx, worker, job.ResourceID, key(), job.Revision, 1, "start"); err != nil {
		t.Fatal(err)
	}
	if _, err = store.Review(ctx, worker, job.ResourceID, key(), job.Revision, 1, Ref{c.control, c.approved}, Decision{"accept", "A G1 control cannot be accepted onto G2", nil}); !errors.Is(err, ErrInput) {
		t.Fatal("control accepted by the upgrade", err)
	}
	if job, err = store.Review(ctx, worker, job.ResourceID, key(), job.Revision, 1, Ref{c.control, c.approved}, Decision{"quarantine", "G2 changed the controlled edge IDs; a fresh target revision needs its own approval", nil}); err != nil {
		t.Fatal("control quarantine", err)
	}
	if job, err = store.Step(ctx, worker, job.ResourceID, key(), job.Revision, 1, "complete"); err != nil {
		t.Fatal("control upgrade completion", err)
	}
	read, err := store.Read(ctx, worker, job.ResourceID)
	if err != nil || len(read.Items) != 1 || read.Items[0].Availability != "target_reapproval_required" {
		t.Fatal("control availability", err, read.Items)
	}
	// Blocked, not dropped: the still-approved G1 rule fails the whole G2
	// compile, and G1 can no longer compile it against the revised section.
	if _, err = c.stores[1].Compile(ctx, "car", controlDepart); !errors.Is(err, routingcontrols.ErrGraph) {
		t.Fatal("G2 compile dropped or migrated the G1 policy", err)
	}
	if _, err = c.stores[0].Compile(ctx, "car", controlDepart); !errors.Is(err, routingcontrols.ErrGraph) {
		t.Fatal("G1 compile against the upgraded section", err)
	}
	// The pinned G1 acceptance cannot reach the G2 engine.
	if err = controlledRoute(ctx, c.leases[1], c.points, c.g1Accepted); !errors.Is(err, routinggraph.ErrStale) {
		t.Fatal("G1 policy applied to G2", err)
	}
	// A G2 rule naming the G1 section revision is refused.
	stale := routingcontrols.Rule{Schema: 1, Kind: "road_preference", Graph: c.documents[1].Graph, ProfileRelease: c.documents[1].Profile, Profile: "car", From: controlFrom, Until: controlUntil, Section: c.section, SectionRevision: 1, Factor: 5}
	if _, err = c.stores[1].Revise(ctx, author, c.control, key(), c.approved, stale); !errors.Is(err, routingcontrols.ErrGraph) {
		t.Fatal("G2 rule on the G1 section revision", err)
	}
	// The target revision on the accepted G2 section compiles only after a
	// distinct approval.
	revised := stale
	revised.SectionRevision = sectionRevision
	r, err := c.stores[1].Revise(ctx, author, c.control, key(), c.approved, revised)
	if err != nil {
		t.Fatal("G2 target revision", err)
	}
	// The author cannot approve their own target revision; it stays a draft.
	if _, err = c.stores[1].Approve(ctx, author, c.control, key(), r.Revision); err == nil {
		t.Fatal("author approved the target revision")
	}
	// Revise explicitly clears the G1 approval: until a publisher approves the
	// target, the draft is recorded and enforced nowhere, never half-applied.
	if draft, err := c.stores[1].Compile(ctx, "car", controlDepart); err != nil || len(draft.Policy().Revisions) != 0 {
		t.Fatal("G2 compile with only a draft target revision", err)
	}
	if r, err = c.stores[1].Approve(ctx, publisher, c.control, key(), r.Revision); err != nil {
		t.Fatal("G2 approval", err)
	}
	g2Accepted, err := c.stores[1].Compile(ctx, "car", controlDepart)
	if err != nil {
		t.Fatal("G2 compile after approval", err)
	}
	// Recompiled from the G2 section revision, never carried: the factors are
	// exactly the G2 catalogue's resolution of that revision, and differ from
	// the G1 factors.
	g2Spans := factorSpans(g2Accepted)
	if spansJSON(g2Spans) != spansJSON(target2Spans) || spansJSON(g2Spans) == spansJSON(c.g1Spans) {
		t.Fatal("G2 factors are not the G2 section resolution", g2Spans, target2Spans, c.g1Spans)
	}
	g2Geometry := geometry(c.documents[1])
	for _, span := range g2Spans {
		if _, ok := g2Geometry[span.EdgeID]; !ok {
			t.Fatal("G2 factor outside the G2 catalogue", span.EdgeID)
		}
	}
	if len(g2Spans) == 0 || g2Accepted.Policy().Graph != c.documents[1].Graph || len(g2Accepted.Policy().Revisions) != 1 || g2Accepted.Policy().Revisions[0] != (routingcontrols.Revision{ID: c.control, Revision: r.Revision}) {
		t.Fatal("G2 policy", g2Accepted.Policy())
	}
	if err = controlledRoute(ctx, c.leases[1], c.points, g2Accepted); err != nil {
		t.Fatal("G2 controlled route", err)
	}
	c.proof["g2"] = map[string]any{"graph": c.documents[1].Graph, "approved_revision": r.Revision, "section_revision": sectionRevision, "factor_spans": g2Spans, "section_spans": target2Spans, "compiled_policy_sha256": digest.Hex(g2Accepted.JSON()), "controlled_route": "ok"}
	c.proof["upgrade"] = map[string]any{"job": job.ResourceID, "decision": "quarantine", "accept_refused": true, "availability": "target_reapproval_required",
		"g2_compile_with_g1_approval": "CONTROL_GRAPH_INCOMPATIBLE", "g1_compile_after_section_upgrade": "CONTROL_GRAPH_INCOMPATIBLE",
		"g1_policy_on_g2_engine": "stale", "g2_rule_on_g1_section_revision": "CONTROL_GRAPH_INCOMPATIBLE", "author_approval": "refused", "between_revision_and_approval": "explicit author draft; no approved revision is compiled", "bare_g1_ids_reused": false}
	raw, _ := json.MarshalIndent(c.proof, "", "  ")
	if err = os.WriteFile("/proof/policy-graph-compatibility.json", append(raw, '\n'), 0600); err != nil {
		t.Fatal(err)
	}
}
