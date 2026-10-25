//go:build integration

package graphupgrade

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/savedroutes"
)

type principal struct {
	subject string
	expires time.Time
}

func (p principal) Authority() (string, string, bool, time.Time) {
	return "urn:upgrade-fixture", p.subject, true, p.expires
}
func dsn(t *testing.T, name string) string {
	t.Helper()
	b, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal(e)
	}
	return strings.TrimSpace(string(b))
}
func owned(t *testing.T) {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/graphupgrade/probe.py")
	}
}
func TestNativeUpgrade(t *testing.T) {
	owned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 130*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal(e)
	}
	defer admin.Close(context.Background())
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var v string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&v); e != nil {
			t.Fatal(e)
		}
		return v
	}
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	for _, name := range []string{"routing", "spatial", "martin", "ingest"} {
		c, e := pgx.ParseConfig(dsn(t, name))
		if e != nil {
			t.Fatal(e)
		}
		exec(scalar(`SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password))
		exec(`GRANT maps_` + name + ` TO ` + pgx.Identifier{c.User}.Sanitize())
	}
	poolFor := func(name string) *pgxpool.Pool {
		t.Helper()
		c, _ := pgxpool.ParseConfig(dsn(t, name))
		c.MaxConns = 6
		p, e := pgxpool.NewWithConfig(ctx, c)
		if e != nil {
			t.Fatal(e)
		}
		t.Cleanup(p.Close)
		return p
	}
	routing, spatial := poolFor("routing"), poolFor("spatial")
	a := principal{"author", time.Now().Add(time.Hour)}
	pub := principal{"publisher", a.expires}
	b := principal{"other", a.expires}
	for _, who := range []principal{a, pub, b} {
		role := "editor"
		if who == pub {
			role = "publisher"
		}
		for _, schema := range []string{"routing", "spatial"} {
			exec(`INSERT INTO `+schema+`.actor_authorities(issuer,subject,role,approved) VALUES('urn:upgrade-fixture',$1,$2,true)`, who.subject, role)
		}
	}
	seq := 0
	key := func() string { seq++; return fmt.Sprintf("upgrade-command-%06d", seq) }
	must := func(r access.Receipt, e error) access.Receipt {
		t.Helper()
		if e != nil {
			t.Fatal(e)
		}
		return r
	}
	rs := releases.Store{DB: spatial, Engineering: true}
	// Independently authored complete dependency topology. Payloads deliberately
	// remain synthetic; these do not establish actual native artifact admission.
	topology := []struct {
		k    string
		deps string
	}{{"coverage_source", ""}, {"postal_source", ""}, {"map_source", ""}, {"search_source", ""}, {"coverage", "coverage_source"}, {"postal", "postal_source coverage"}, {"adjacency", "postal coverage"}, {"tile_schema", ""}, {"tiles", "map_source tile_schema coverage"}, {"glyphs", ""}, {"sprite_png", ""}, {"sprite_json", "sprite_png"}, {"style", "tiles tile_schema glyphs sprite_json sprite_png"}, {"profiles", ""}, {"graph", "map_source profiles coverage"}, {"templates", ""}, {"metadata", "templates"}, {"bindings", "graph profiles metadata"}, {"controls", "graph profiles bindings"}, {"search", "search_source coverage"}, {"poi", "search_source coverage"}}
	registerWith := func(name string, native map[string][]byte) (releases.Manifest, releases.Fence) {
		t.Helper()
		m := releases.Manifest{Version: 1, Name: name, Components: map[string]releases.Ref{}, SkewEvidenceSHA256: strings.Repeat("e", 64)}
		for _, v := range topology {
			payload := []byte("synthetic upgrade payload " + name + v.k)
			if value, ok := native[v.k]; ok {
				payload = value
			}
			art := releases.Artifact{Version: 1, Kind: v.k, Release: name, PayloadSHA256: hash(payload), Requires: map[string]releases.Ref{}}
			for _, dep := range strings.Fields(v.deps) {
				art.Requires[dep] = m.Components[dep]
			}
			if strings.HasSuffix(v.k, "_source") {
				art.SourceTime = "2026-10-22T00:00:00Z"
			}
			raw, _ := json.Marshal(art)
			h := hash(raw)
			m.Components[v.k] = releases.Ref{Release: name, SHA256: h}
			exec(`INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES($1,$2,$3,$4,true,true,$5)`, h, raw, payload, hash(payload), strings.Repeat("a", 64))
		}
		r, e := rs.Prepare(ctx, a, key(), m)
		if e != nil {
			t.Fatal(e)
		}
		r, e = rs.Review(ctx, pub, key(), r.SHA256, r.CandidateRevision, true, strings.Repeat("b", 64))
		if e != nil {
			t.Fatal(e)
		}
		return m, releases.Fence{SHA256: r.SHA256, Revision: r.CandidateRevision}
	}
	register := func(name string) (releases.Manifest, releases.Fence) { return registerWith(name, nil) }
	m1, f1 := register("g1")
	m2, f2 := register("g2")
	opts := routinggraph.ProfileOptions{Profile: "car"}
	pr1, _ := opts.Release("g1")
	pr2, _ := opts.Release("g2")
	road := must(roads.NewStore(routing, nil).CreateRoad(ctx, a, key(), "Upgrade road")).ResourceID
	cat := func(graph, profile string, edges []roads.Edge) *roads.Catalog {
		t.Helper()
		c, e := roads.NewCatalog(roads.CatalogDocument{Schema: 1, Graph: graph, Profile: profile, SourceSHA256: strings.Repeat("a", 64), Edges: edges})
		if e != nil {
			t.Fatal(e)
		}
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, graph, profile, c.Hash(), c.JSON())
		return c
	}
	edge := roads.Edge{ID: "9007199254740993", Segment: "main", RoadID: road, Forward: true, Carriageway: "east", Geometry: [2]roads.Point{{77, 12}, {77.001, 12}}, Nodes: [2]string{"a", "z"}}
	c1 := cat("g1", pr1, []roads.Edge{edge})
	e1, e2 := edge, edge
	e1.ID = "10"
	e1.Segment = "split-a"
	e1.Geometry[1] = roads.Point{77.0005, 12}
	e1.Nodes[1] = "mid"
	e2.ID = "11"
	e2.Segment = "split-z"
	e2.Geometry[0] = e1.Geometry[1]
	e2.Nodes[0] = "mid"
	c2 := cat("g2", pr2, []roads.Edge{e1, e2})
	oldRoads := roads.NewStore(routing, c1)
	store := Store{DB: routing, Releases: rs, Target: c2, SourceProfile: ProfileBinding{m1.Components["profiles"].SHA256, pr1}, TargetProfile: ProfileBinding{m2.Components["profiles"].SHA256, pr2}}
	req := roads.Request{RoadID: road, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: edge.ID, From: 0, To: 1000000}}, Anchors: edge.Geometry}
	target := req
	target.Spans = []roads.Span{{EdgeID: "10", From: 0, To: 1000000}, {EdgeID: "11", From: 0, To: 1000000}}
	section := func() access.Receipt {
		t.Helper()
		sel, e := c1.Resolve(req)
		if e != nil {
			t.Fatal(e)
		}
		return must(oldRoads.CreateSection(ctx, a, key(), sel))
	}
	plan := func(refs ...Ref) Plan { return Plan{Source: f1, Target: f2, Items: refs} }
	enqueue := func(refs ...Ref) access.Receipt { t.Helper(); return must(store.Enqueue(ctx, a, key(), plan(refs...))) }
	start := func(j access.Receipt) access.Receipt {
		t.Helper()
		return must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "start"))
	}
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM routing.graph_upgrade_jobs)||'|'||(SELECT count(*) FROM routing.graph_upgrade_decisions)||'|'||(SELECT count(*) FROM routing.road_rebinding_reviews)||'|'||(SELECT count(*) FROM routing.permission_events)||'|'||(SELECT count(*) FROM routing.mutation_outbox)`)
	}
	var durable access.Receipt
	t.Run("PinnedPrivateQueueAndDurableRetry", func(t *testing.T) {
		s := section()
		k := key()
		j := must(store.Enqueue(ctx, a, k, plan(Ref{s.ResourceID, 1})))
		before := counts()
		if must(store.Enqueue(ctx, a, k, plan(Ref{s.ResourceID, 1}))) != j || counts() != before {
			t.Fatal("duplicate")
		}
		v, e := store.Read(ctx, a, j.ResourceID)
		if e != nil || v.Source != f1 || v.Target != f2 || len(v.Items) != 1 || v.Items[0].Availability != "target_review_required" {
			t.Fatal(v, e)
		}
		if _, e = store.Read(ctx, nil, j.ResourceID); e == nil {
			t.Fatal("anonymous")
		}
		if _, e = store.Read(ctx, b, j.ResourceID); e == nil {
			t.Fatal("foreign")
		}
		if _, e = store.Enqueue(ctx, a, k, plan(Ref{s.ResourceID, 2})); !errors.Is(e, access.ErrIdempotencyConflict) {
			t.Fatal(e)
		}
	})
	t.Run("ReviewedSplitAndMetadataStaysDraft", func(t *testing.T) {
		s := section()
		doc, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"exact":0.123456789012345678901,"avoid":true}}`, s.ResourceID)))
		if e != nil {
			t.Fatal(e)
		}
		r := must(oldRoads.PutMetadata(ctx, a, "", key(), 0, doc))
		if e = access.NewRouting(routing).Grant(ctx, a, r.ResourceID, 1, "urn:upgrade-fixture", "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		for _, id := range []string{road, s.ResourceID} {
			if e = access.NewRouting(routing).Grant(ctx, a, id, 1, "urn:upgrade-fixture", "publisher", []string{"read"}); e != nil {
				t.Fatal(e)
			}
		}
		r = must(oldRoads.PublishMetadata(ctx, pub, r.ResourceID, key(), 1, true))
		j := start(enqueue(Ref{s.ResourceID, 1}))
		k := key()
		j = must(store.Review(ctx, a, j.ResourceID, k, j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Independent exact split trace review", &target}))
		before := counts()
		if must(store.Review(ctx, a, j.ResourceID, k, 2, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Independent exact split trace review", &target})) != j || counts() != before {
			t.Fatal("duplicate review")
		}
		if scalar(`SELECT section_revision::text FROM routing.metadata_revisions WHERE record_id=$1 AND revision=$2`, r.ResourceID, r.Revision) != "1" {
			t.Fatal("metadata migrated")
		}
		r = must(roads.NewStore(routing, c2).CorrectMetadataBinding(ctx, a, r.ResourceID, key(), r.Revision, 2, "Reviewed binding correction"))
		if scalar(`SELECT publication FROM routing.resource_authorities WHERE id=$1`, r.ResourceID) != "draft" {
			t.Fatal("implicit publication")
		}
		v, e := store.Read(ctx, a, j.ResourceID)
		if e != nil || v.Items[0].State != "matched" {
			t.Fatal(v, e)
		}
		durable = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "complete"))
	})
	t.Run("ReviewedMergeDirectionAndScope", func(t *testing.T) {
		m3, f3 := register("g3")
		pr3, _ := opts.Release("g3")
		merged := edge
		merged.ID = "30"
		c3 := cat("g3", pr3, []roads.Edge{merged})
		sel, e := c2.Resolve(target)
		if e != nil {
			t.Fatal(e)
		}
		s := must(roads.NewStore(routing, c2).CreateSection(ctx, a, key(), sel))
		ms := Store{DB: routing, Releases: rs, Target: c3, SourceProfile: ProfileBinding{m2.Components["profiles"].SHA256, pr2}, TargetProfile: ProfileBinding{m3.Components["profiles"].SHA256, pr3}}
		j := must(ms.Enqueue(ctx, a, key(), Plan{Source: f2, Target: f3, Items: []Ref{{s.ResourceID, 1}}}))
		j = must(ms.Step(ctx, a, j.ResourceID, key(), 1, 1, "start"))
		candidate := req
		candidate.Spans = []roads.Span{{EdgeID: "30", From: 0, To: 1000000}}
		bad := candidate
		bad.Direction = "both"
		if _, e = ms.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Direction cannot change", &bad}); e == nil {
			t.Fatal("direction changed")
		}
		bad = candidate
		bad.Scope = "whole_road"
		if _, e = ms.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Scope cannot change", &bad}); e == nil {
			t.Fatal("scope changed")
		}
		must(ms.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Independent exact merge trace", &candidate}))
	})
	t.Run("DeletedRealignedAndReusedIdentityQuarantine", func(t *testing.T) {
		for _, kind := range []string{"deleted", "realigned", "reused"} {
			s := section()
			candidate := target
			if kind == "realigned" {
				candidate.Anchors[0][1] += .01
			}
			if kind == "reused" {
				candidate.RoadID = "00000000-0000-4000-8000-000000000099"
			}
			j := start(enqueue(Ref{s.ResourceID, 1}))
			if kind != "deleted" {
				if _, e = store.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Refuse changed identity", &candidate}); e == nil {
					t.Fatal(kind)
				}
			}
			j = must(store.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"quarantine", kind + " requires explicit new selection", nil}))
			snap, e := oldRoads.ReadSection(ctx, a, s.ResourceID, 0)
			if e != nil || snap.Selection.State() != "review_required" || snap.Selection.Graph() != "g1" {
				t.Fatal(kind, e)
			}
			_ = j
		}
	})
	t.Run("SavedHistoryAndControlApprovalNotMigrated", func(t *testing.T) {
		path := savedPath(t, "g1")
		saved := savedroutes.NewStore(routing)
		r := must(saved.Create(ctx, a, key(), "Immutable old path", path))
		before, e := saved.Read(ctx, a, r.ResourceID, 0)
		if e != nil {
			t.Fatal(e)
		}
		compiler, e := routingcontrols.NewCompiler(c1, routingcontrols.Support{Polygon: true}, nil)
		if e != nil {
			t.Fatal(e)
		}
		controls := routingcontrols.NewStore(routing, compiler)
		rule := routingcontrols.Rule{Schema: 1, Kind: "polygon_exclusion", Graph: "g1", ProfileRelease: pr1, Profile: "car", From: "2026-01-01T00:00:00Z", Until: "2027-01-01T00:00:00Z", Polygon: []routingcontrols.Point{{77, 12}, {77.0001, 12}, {77.0001, 12.0001}, {77, 12.0001}, {77, 12}}}
		cr := must(controls.Propose(ctx, a, key(), rule))
		if e = access.NewRouting(routing).Grant(ctx, a, cr.ResourceID, 1, "urn:upgrade-fixture", "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		cr = must(controls.Approve(ctx, pub, cr.ResourceID, key(), 1))
		j := start(enqueue(Ref{r.ResourceID, r.Revision}, Ref{cr.ResourceID, cr.Revision}))
		j = must(store.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{r.ResourceID, r.Revision}, Decision{"retain", "Retain historical path; no current engine replay promised", nil}))
		j = must(store.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{cr.ResourceID, cr.Revision}, Decision{"quarantine", "Fresh target draft and distinct approval required", nil}))
		after, e := saved.Read(ctx, a, r.ResourceID, 0)
		if e != nil || !bytes.Equal(before.Path.JSON(), after.Path.JSON()) || scalar(`SELECT approved_revision::text FROM routing.controls WHERE id=$1`, cr.ResourceID) != fmt.Sprint(cr.Revision) {
			t.Fatal("history or control changed", e)
		}
		// Target compilation must fail rather than ignore the still-approved G1 rule.
		cc, e := routingcontrols.NewCompiler(c2, routingcontrols.Support{Polygon: true}, nil)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = routingcontrols.NewStore(routing, cc).Compile(ctx, "car", "2026-10-22T00:00:00Z"); e == nil {
			t.Fatal("old approval silently migrated")
		}
	})
	t.Run("StaleSubjectRevisionAndCurrentAvailability", func(t *testing.T) {
		s := section()
		j := start(enqueue(Ref{s.ResourceID, 1}))
		sel, _ := c1.Resolve(req)
		must(oldRoads.ReviseSection(ctx, a, s.ResourceID, key(), 1, sel))
		before := counts()
		if _, e = store.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Stale work must conflict", &target}); !errors.Is(e, access.ErrStale) {
			t.Fatal(e)
		}
		if counts() != before {
			t.Fatal("partial stale write")
		}
		v, e := store.Read(ctx, a, j.ResourceID)
		if e != nil || v.Items[0].Availability != "source_revision_changed" {
			t.Fatal(v, e)
		}
	})
	t.Run("CancelRestartAndLateGenerationFence", func(t *testing.T) {
		s := section()
		j := start(enqueue(Ref{s.ResourceID, 1}))
		j = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "cancel"))
		j = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "restart"))
		if _, e = store.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Old worker completion", &target}); !errors.Is(e, ErrState) {
			t.Fatal(e)
		}
		j = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 2, "start"))
		if _, e = store.Step(ctx, a, j.ResourceID, key(), j.Revision, 2, "complete"); !errors.Is(e, ErrState) {
			t.Fatal(e)
		}
		for g := 2; g <= 8; g++ {
			j = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, g, "cancel"))
			if g < 8 {
				j = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, g, "restart"))
				j = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, g+1, "start"))
			} else if _, e = store.Step(ctx, a, j.ResourceID, key(), j.Revision, g, "restart"); !errors.Is(e, ErrQuota) {
				t.Fatal(e)
			}
		}
	})
	t.Run("CurrentACLRevocationAndExpiredDelegation", func(t *testing.T) {
		s := section()
		if e = access.NewRouting(routing).Grant(ctx, a, s.ResourceID, 1, "urn:upgrade-fixture", "other", []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
		j := must(store.Enqueue(ctx, b, key(), plan(Ref{s.ResourceID, 1})))
		if e = access.NewRouting(routing).Revoke(ctx, a, s.ResourceID, 1, "urn:upgrade-fixture", "other"); e != nil {
			t.Fatal(e)
		}
		if _, e = store.Read(ctx, b, j.ResourceID); e == nil {
			t.Fatal("revoked source read")
		}
		must(store.Step(ctx, b, j.ResourceID, key(), j.Revision, 1, "cancel"))
		j = enqueue(Ref{s.ResourceID, 1})
		exec(`UPDATE routing.graph_upgrade_jobs SET delegated_until=clock_timestamp()-interval '1 second' WHERE id=$1`, j.ResourceID)
		if _, e = store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "start"); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "cancel"))
		expired := a
		expired.expires = time.Now().Add(-time.Second)
		if _, e = store.Read(ctx, expired, j.ResourceID); e == nil {
			t.Fatal("expired")
		}
	})
	t.Run("ReleaseRejectionReadmissionFence", func(t *testing.T) {
		s := section()
		j := enqueue(Ref{s.ResourceID, 1})
		cancelled := enqueue(Ref{s.ResourceID, 1})
		r, e := rs.Review(ctx, pub, key(), f2.SHA256, f2.Revision, false, strings.Repeat("c", 64))
		if e != nil {
			t.Fatal(e)
		}
		must(store.Step(ctx, a, cancelled.ResourceID, key(), cancelled.Revision, 1, "cancel"))
		if _, e = store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "start"); !errors.Is(e, releases.ErrGate) {
			t.Fatal(e)
		}
		r, e = rs.Review(ctx, pub, key(), f2.SHA256, r.CandidateRevision, true, strings.Repeat("d", 64))
		if e != nil {
			t.Fatal(e)
		}
		if _, e = store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "start"); !errors.Is(e, releases.ErrGate) {
			t.Fatal(e)
		}
		must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "cancel"))
		f2.Revision = r.CandidateRevision
	})
	t.Run("ConcurrentReviewOneLogicalDecision", func(t *testing.T) {
		s := section()
		j := start(enqueue(Ref{s.ResourceID, 1}))
		k := key()
		var wg sync.WaitGroup
		errs := make(chan error, 4)
		for range 4 {
			wg.Add(1)
			go func() {
				defer wg.Done()
				_, e := store.Review(ctx, a, j.ResourceID, k, j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Concurrent same command", &target})
				errs <- e
			}()
		}
		wg.Wait()
		close(errs)
		for e := range errs {
			if e != nil {
				t.Fatal(e)
			}
		}
		if scalar(`SELECT count(*)::text FROM routing.graph_upgrade_decisions WHERE job_id=$1`, j.ResourceID) != "1" {
			t.Fatal("duplicate")
		}
	})
	t.Run("AtomicDecisionFailureAndCancellation", func(t *testing.T) {
		s := section()
		j := start(enqueue(Ref{s.ResourceID, 1}))
		exec(`CREATE FUNCTION routing.fail_upgrade() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'owned injected failure'; END $$; CREATE TRIGGER fail_upgrade BEFORE INSERT ON routing.graph_upgrade_decisions FOR EACH ROW EXECUTE FUNCTION routing.fail_upgrade()`)
		before := counts()
		if _, e = store.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Atomic failure", &target}); e == nil {
			t.Fatal("injected failure ignored")
		}
		if counts() != before || scalar(`SELECT current_revision::text FROM routing.road_sections WHERE id=$1`, s.ResourceID) != "1" {
			t.Fatal("partial domain commit")
		}
		exec(`DROP TRIGGER fail_upgrade ON routing.graph_upgrade_decisions; DROP FUNCTION routing.fail_upgrade()`)
		dead, c := context.WithCancel(ctx)
		c()
		if _, e = store.Review(dead, a, j.ResourceID, key(), j.Revision, 1, Ref{s.ResourceID, 1}, Decision{"accept", "Cancelled", &target}); e == nil {
			t.Fatal("cancelled")
		}
	})
	t.Run("BoundedQueueAndJobQuota", func(t *testing.T) {
		s := section()
		bad := plan(Ref{s.ResourceID, 1}, Ref{s.ResourceID, 1})
		if _, e = store.Enqueue(ctx, a, key(), bad); e == nil {
			t.Fatal("duplicate subject")
		}
		for _, n := range []int{127, 128} {
			p := plan()
			for i := 0; i < n; i++ {
				r := section()
				p.Items = append(p.Items, Ref{r.ResourceID, 1})
			}
			j := must(store.Enqueue(ctx, a, key(), p))
			v, e := store.Read(ctx, a, j.ResourceID)
			if e != nil || len(v.Items) != n {
				t.Fatal(n, e)
			}
		}
		p := plan()
		for i := 0; i < 129; i++ {
			p.Items = append(p.Items, Ref{fmt.Sprintf("00000000-0000-4000-8000-%012d", i), 1})
		}
		if _, e = store.Enqueue(ctx, a, key(), p); !errors.Is(e, ErrQuota) {
			t.Fatal(e)
		}
	})
	t.Run("OwnerQueuePaginationAndRevocation", func(t *testing.T) {
		first, e := store.List(ctx, a, "", 1)
		if e != nil || len(first) != 1 {
			t.Fatal(first, e)
		}
		second, e := store.List(ctx, a, first[0].ID, 20)
		if e != nil || len(second) == 0 || second[0].ID <= first[0].ID {
			t.Fatal(second, e)
		}
		if _, e = store.List(ctx, a, "", 21); !errors.Is(e, ErrInput) {
			t.Fatal(e)
		}
		if _, e = store.List(ctx, nil, "", 1); e == nil {
			t.Fatal("anonymous list")
		}
		exec(`UPDATE routing.actor_authorities SET active=false WHERE issuer='urn:upgrade-fixture' AND subject='author'`)
		if _, e = store.List(ctx, a, "", 1); e == nil {
			t.Fatal("revoked list")
		}
		exec(`UPDATE routing.actor_authorities SET active=true WHERE issuer='urn:upgrade-fixture' AND subject='author'`)
	})
	t.Run("SQLIsolationAndImmutableDecisions", func(t *testing.T) {
		for _, sql := range []string{`UPDATE routing.graph_upgrade_decisions SET reason='forged'`, `DELETE FROM routing.graph_upgrade_decisions`, `UPDATE routing.graph_upgrade_jobs SET target_set=repeat('0',64)`, `UPDATE routing.actor_authorities SET role='publisher'`, `SELECT * FROM spatial.resource_authorities`, `UPDATE platform.release_sets SET state='admitted'`} {
			if _, e = routing.Exec(ctx, sql); e == nil {
				t.Fatal("routing SQL accepted", sql)
			}
		}
		for _, name := range []string{"spatial", "martin", "ingest"} {
			p := poolFor(name)
			if _, e = p.Exec(ctx, `SELECT * FROM routing.graph_upgrade_items`); e == nil {
				t.Fatal(name, "read private queue")
			}
		}
	})
	t.Run("AdmissionLockHeldThroughDomainCommit", func(t *testing.T) {
		entered, release := make(chan struct{}), make(chan struct{})
		done := make(chan error, 1)
		go func() {
			done <- rs.Hold(ctx, []releases.Fence{f1, f2}, func(ctx context.Context, _ []releases.Snapshot) error {
				close(entered)
				select {
				case <-release:
					return nil
				case <-ctx.Done():
					return ctx.Err()
				}
			})
		}()
		<-entered
		pc := poolFor("spatial")
		tx, e := pc.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer tx.Rollback(context.Background())
		tx.Exec(ctx, `SET LOCAL lock_timeout='150ms'`)
		if _, e = tx.Exec(ctx, `UPDATE platform.release_sets SET revision=revision+1 WHERE sha256=$1`, f2.SHA256); e == nil {
			t.Fatal("admission changed while held")
		}
		close(release)
		if e = <-done; e != nil {
			t.Fatal(e)
		}
	})
	if os.Getenv("MAPS_UPGRADE_NATIVE_GRAPHS") == "owned-disposable" {
		t.Run("EngineBuiltCataloguesAndReviewedUpgrade", func(t *testing.T) { runEngineUpgrade(t, ctx, admin, routing, spatial, a, pub, key, registerWith) })
	}
	t.Run("DurableSeedForRestart", func(t *testing.T) {
		v, e := store.Read(ctx, a, durable.ResourceID)
		if e != nil || v.State != "complete" || len(v.Items) != 1 || v.Items[0].State != "matched" {
			t.Fatal(v, e)
		}
		raw, _ := json.Marshal(v)
		if e = os.WriteFile(os.Getenv("MAPS_UPGRADE_EVIDENCE"), raw, 0600); e != nil {
			t.Fatal(e)
		}
		exec(`CREATE TABLE routing.upgrade_recovery_seed(id uuid PRIMARY KEY)`)
		exec(`INSERT INTO routing.upgrade_recovery_seed VALUES($1)`, durable.ResourceID)
		// The 32-job ceiling includes completed/cancelled records; no unbounded ledger.
		for scalar(`SELECT count(*)::text FROM routing.graph_upgrade_jobs`) != "32" {
			s := section()
			enqueue(Ref{s.ResourceID, 1})
		}
		s := section()
		if _, e = store.Enqueue(ctx, a, key(), plan(Ref{s.ResourceID, 1})); !errors.Is(e, ErrQuota) {
			t.Fatal(e)
		}
	})
}
func savedPath(t *testing.T, g string) savedroutes.Path {
	t.Helper()
	o := routinggraph.ProfileOptions{Profile: "car"}
	pr, _ := o.Release(g)
	d := routinggraph.Direction{ProfileRoute: routinggraph.ProfileRoute{Route: routinggraph.Route{GraphRelease: g, ProfileRelease: pr, Profile: "car", ETAModel: "static_model"}, NativeMode: "drive", NativeType: "car"}}
	d.Requested = []routinggraph.Point{{Lon: 77, Lat: 12}, {Lon: 77.001, Lat: 12}}
	d.Legs = []routinggraph.Leg{{Index: 0, Geometry: [][2]float64{{77, 12}, {77.001, 12}}, Distance: 100, Duration: 10, Maneuvers: []routinggraph.Maneuver{{Instruction: "Continue", Begin: 0, End: 1, Distance: 100, Duration: 10}}}}
	d.ManeuverModes = [][]routinggraph.NativeManeuverMode{{{Mode: "drive", Type: "car"}}}
	d.EdgeWalks = [][]routinggraph.ProfileEdge{{{ID: "9007199254740993", Way: "9007199254740995", Forward: true, Begin: 0, End: 1}}}
	d.Distance = 100
	d.Duration = 10
	raw, _ := json.Marshal(d)
	d.ID = "sha256:" + hash(raw)
	d.ComputedAt = "2026-10-22T00:00:00Z"
	d.CoverageValidated = true
	p, e := savedroutes.Select(d, o, savedroutes.Context{SetID: "old-set", ProfileGate: "owned-gate", Coverage: "owned-coverage", CoverageSource: "owned-source"})
	if e != nil {
		t.Fatal(e)
	}
	return p
}
func TestNativeUpgradeRecovery(t *testing.T) {
	owned(t)
	ctx, c := context.WithTimeout(context.Background(), 20*time.Second)
	defer c()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal(e)
	}
	defer admin.Close(context.Background())
	var id string
	if admin.QueryRow(ctx, `SELECT id::text FROM routing.upgrade_recovery_seed`).Scan(&id) != nil {
		t.Fatal("seed")
	}
	p, e := pgxpool.New(ctx, dsn(t, "routing"))
	if e != nil {
		t.Fatal(e)
	}
	defer p.Close()
	s := Store{DB: p}
	v, e := s.Read(ctx, principal{"author", time.Now().Add(time.Hour)}, id)
	if e != nil || v.State != "complete" || v.Items[0].State != "matched" {
		t.Fatal(v, e)
	}
	var n int
	if admin.QueryRow(ctx, `SELECT count(*) FROM routing.graph_upgrade_decisions WHERE job_id=$1`, id).Scan(&n) != nil || n != 1 {
		t.Fatal("durable decision")
	}
	if os.Getenv("MAPS_UPGRADE_NATIVE_GRAPHS") == "owned-disposable" {
		recoverEngineUpgrade(t, ctx, admin, p)
	}
}
