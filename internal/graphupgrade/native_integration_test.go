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
	"mapsservice.local/maps/internal/catalogue"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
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
			art := releases.Artifact{Version: 1, Kind: v.k, Release: name, PayloadSHA256: digest.Hex(payload), Requires: map[string]releases.Ref{}}
			for _, dep := range strings.Fields(v.deps) {
				art.Requires[dep] = m.Components[dep]
			}
			if strings.HasSuffix(v.k, "_source") {
				art.SourceTime = "2026-10-22T00:00:00Z"
			}
			raw, _ := json.Marshal(art)
			h := digest.Hex(raw)
			m.Components[v.k] = releases.Ref{Release: name, SHA256: h}
			exec(`INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES($1,$2,$3,$4,true,true,$5)`, h, raw, payload, digest.Hex(payload), strings.Repeat("a", 64))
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
	t.Run("CatalogueConsumesActualReviewedQueue", func(t *testing.T) {
		subject := section()
		targetManifest, catalogueTarget := register("catalogue-target")
		targetProfile, _ := opts.Release("catalogue-target")
		store := Store{DB: routing, Releases: rs, Target: cat("catalogue-target", targetProfile, []roads.Edge{e1, e2}), SourceProfile: ProfileBinding{m1.Components["profiles"].SHA256, pr1}, TargetProfile: ProfileBinding{targetManifest.Components["profiles"].SHA256, targetProfile}}
		j := must(store.Enqueue(ctx, a, key(), Plan{Source: f1, Target: catalogueTarget, Items: []Ref{{subject.ResourceID, 1}}}))
		j = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "start"))
		if e := store.WithReviewed(ctx, a, j.ResourceID, func(context.Context, ReviewedProof) error { t.Fatal("pending queue exposed"); return nil }); !errors.Is(e, ErrState) {
			t.Fatal("pending queue accepted", e)
		}
		j = must(store.Review(ctx, a, j.ResourceID, key(), j.Revision, 1, Ref{subject.ResourceID, 1}, Decision{"accept", "Catalogue consumes explicit split decision", &target}))
		j = must(store.Step(ctx, a, j.ResourceID, key(), j.Revision, 1, "complete"))
		var proof ReviewedProof
		if e := store.WithReviewed(ctx, a, j.ResourceID, func(_ context.Context, v ReviewedProof) error { proof = v; return nil }); e != nil {
			t.Fatal(e)
		}
		// These descriptors are separately owned synthetic catalogue metadata;
		// the trusted bridge pins their exact immutable hash to target f2.
		h := strings.Repeat("a", 64)
		bundle := catalogue.Bundle{Version: 1,
			Sources: []catalogue.Source{{ID: "base", Release: "review-target", DataDate: "2026-10-26", Licence: "Fixture Licence", Attribution: "Synthetic fixture", Visibility: "public", Synthetic: true}},
			Layers:  []catalogue.Layer{{ID: "roads", Source: "base", SourceLayer: "transportation", Kind: "vector", MinZoom: 0, MaxZoom: 14, Bounds: catalogue.Bounds{77, 12, 78, 13}, SchemaSHA256: h}},
			Style:   catalogue.Style{SHA256: h, Sources: []string{"base"}, GlyphsSHA256: h, SpriteJSONSHA256: h, SpritePNGSHA256: h}}
		cs := catalogue.Store{DB: spatial}
		candidate, e := cs.Create(ctx, a, key(), bundle)
		if e != nil {
			t.Fatal(e)
		}
		cv, e := cs.Preview(ctx, a, candidate.CandidateID)
		if e != nil {
			t.Fatal(e)
		}
		cj, e := cs.Enqueue(ctx, a, key(), candidate.CandidateID, "rebinding", 1)
		if e != nil {
			t.Fatal(e)
		}
		ref := catalogue.ReviewRef{ID: proof.ID, ProofSHA256: proof.ProofSHA256}
		wp := RebindingPlan{Upgrade: store, Actor: a, Plan: Plan{Source: f1, Target: catalogueTarget, Items: []Ref{{subject.ResourceID, 1}}}, BundleSHA256: cv.SHA256, QueueID: j.ResourceID}
		planHash, e := wp.SHA256()
		if e != nil {
			t.Fatal(e)
		}
		locks, e := pgxpool.NewWithConfig(ctx, spatial.Config())
		if e != nil {
			t.Fatal(e)
		}
		defer locks.Close()
		worker := catalogue.Worker{Store: cs, Locks: locks, Execute: wp.Execute}
		work := catalogue.Work{CandidateID: candidate.CandidateID, JobID: cj.JobID, Generation: 1, BundleSHA256: cv.SHA256, PlanSHA256: planHash}
		if _, e = worker.Dispatch(ctx, a, work); e != nil {
			t.Fatal(e)
		}
		if _, e = worker.Dispatch(ctx, a, work); e != nil {
			t.Fatal("actual queue worker redelivery", e)
		}
		bridge := CatalogueReview{Upgrade: store, Catalogue: cs, CandidateID: candidate.CandidateID, BundleSHA256: cv.SHA256, Target: catalogueTarget}
		if _, e = bridge.Resolve(ctx, pub, key(), cj.JobID, ref, proof.DecisionSHA256); e == nil {
			t.Fatal("publisher inherited private road authority")
		}
		for _, v := range []struct {
			id  string
			rev int64
		}{{road, 1}, {subject.ResourceID, 2}, {j.ResourceID, j.Revision}} {
			if e = access.NewRouting(routing).Grant(ctx, a, v.id, v.rev, "urn:upgrade-fixture", "publisher", []string{"read"}); e != nil {
				t.Fatal(e)
			}
		}
		for _, change := range []func(*CatalogueReview, *catalogue.ReviewRef, *string){
			func(b *CatalogueReview, _ *catalogue.ReviewRef, _ *string) { b.Target = f1 },
			func(b *CatalogueReview, _ *catalogue.ReviewRef, _ *string) { b.BundleSHA256 = strings.Repeat("f", 64) },
			func(_ *CatalogueReview, r *catalogue.ReviewRef, _ *string) { r.ProofSHA256 = strings.Repeat("f", 64) },
			func(_ *CatalogueReview, _ *catalogue.ReviewRef, d *string) { *d = strings.Repeat("f", 64) },
		} {
			bad, r, d := bridge, ref, proof.DecisionSHA256
			change(&bad, &r, &d)
			if _, e = bad.Resolve(ctx, pub, key(), cj.JobID, r, d); e == nil {
				t.Fatal("mismatched graph/catalogue proof accepted")
			}
		}
		// One routing connection suffices: nested history/subject reads borrow it.
		oneConfig, _ := pgxpool.ParseConfig(dsn(t, "routing"))
		oneConfig.MaxConns = 1
		one, e := pgxpool.NewWithConfig(ctx, oneConfig)
		if e != nil {
			t.Fatal(e)
		}
		defer one.Close()
		bridge.Upgrade.DB = one
		if e = bridge.Upgrade.WithReviewed(ctx, pub, ref.ID, func(_ context.Context, _ ReviewedProof) error {
			barrier, connectErr := pgx.Connect(ctx, dsn(t, "operator"))
			if connectErr != nil {
				t.Fatal(connectErr)
			}
			defer barrier.Close(context.Background())
			bounded, stop := context.WithTimeout(ctx, 150*time.Millisecond)
			defer stop()
			if _, err := barrier.Exec(bounded, `UPDATE routing.resource_authorities SET revision=revision+1 WHERE id=$1`, subject.ResourceID); err == nil {
				t.Fatal("subject lock released before consumer commit")
			}
			return nil
		}); e != nil {
			t.Fatal(e)
		}
		resolveKey := key()
		resolved, e := bridge.Resolve(ctx, pub, resolveKey, cj.JobID, ref, proof.DecisionSHA256)
		if e != nil {
			t.Fatal(e)
		}
		before := scalar(`SELECT count(*)::text FROM platform.catalogue_events`)
		if got, e := bridge.Resolve(ctx, pub, resolveKey, cj.JobID, ref, proof.DecisionSHA256); e != nil || got != resolved || scalar(`SELECT count(*)::text FROM platform.catalogue_events`) != before {
			t.Fatal("resolution retry duplicated effects", e)
		}
		if e = access.NewRouting(routing).Revoke(ctx, a, subject.ResourceID, 2, "urn:upgrade-fixture", "publisher"); e != nil {
			t.Fatal(e)
		}
		if _, e = bridge.Resolve(ctx, pub, resolveKey, cj.JobID, ref, proof.DecisionSHA256); e == nil {
			t.Fatal("revoked related subject replayed receipt")
		}
		if e = access.NewRouting(routing).Grant(ctx, a, subject.ResourceID, 2, "urn:upgrade-fixture", "publisher", []string{"read"}); e != nil {
			t.Fatal(e)
		}
		if _, e = rs.Review(ctx, pub, key(), catalogueTarget.SHA256, catalogueTarget.Revision, false, strings.Repeat("e", 64)); e != nil {
			t.Fatal(e)
		}
		if _, e = bridge.Resolve(ctx, pub, resolveKey, cj.JobID, ref, proof.DecisionSHA256); e == nil {
			t.Fatal("rejected target replayed receipt")
		}
		if scalar(`SELECT count(*)::text FROM platform.catalogue_events`) != before {
			t.Fatal("refused retry wrote an event")
		}
		// Resolution clears only the catalogue queue. Admission remains explicit.
		cv, e = cs.Preview(ctx, pub, candidate.CandidateID)
		if e != nil || cv.UnresolvedReviews != 0 || cv.State != "candidate" {
			t.Fatal("implicit admission or unresolved queue", e)
		}
		if active, e := cs.Public(ctx); e != nil || active.Bundle != nil {
			t.Fatal("review published a bundle", e)
		}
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
		// Reuse the exact numeric edge ID on an independently authored different
		// physical road, then actually activate that catalogue's complete set.
		selected := section()
		doc, err := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"fixture":"old physical road"}}`, selected.ResourceID)))
		if err != nil {
			t.Fatal(err)
		}
		record := must(oldRoads.PutMetadata(ctx, a, "", key(), 0, doc))
		for _, id := range []string{record.ResourceID, road, selected.ResourceID} {
			permissions := []string{"read"}
			if id == record.ResourceID {
				permissions = append(permissions, "publish")
			}
			if err = access.NewRouting(routing).Grant(ctx, a, id, 1, "urn:upgrade-fixture", "publisher", permissions); err != nil {
				t.Fatal(err)
			}
		}
		record = must(oldRoads.PublishMetadata(ctx, pub, record.ResourceID, key(), 1, true))
		newRoad := must(roads.NewStore(routing, nil).CreateRoad(ctx, a, key(), "Different physical road with reused number")).ResourceID
		newProfile, _ := opts.Release("g2-reused-number")
		reused := edge
		reused.RoadID, reused.Segment = newRoad, "different-physical-road"
		reused.Geometry = [2]roads.Point{{78, 13}, {78.001, 13}}
		reused.Nodes = [2]string{"other-a", "other-z"}
		newCatalog := cat("g2-reused-number", newProfile, []roads.Edge{reused})
		newManifest, newFence := register("g2-reused-number")
		newStore := roads.NewStore(routing, newCatalog)
		newRequest := roads.Request{RoadID: newRoad, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: edge.ID, From: 0, To: 1000000}}, Anchors: reused.Geometry}
		queue := Store{DB: routing, Releases: rs, Target: newCatalog, SourceProfile: ProfileBinding{m1.Components["profiles"].SHA256, pr1}, TargetProfile: ProfileBinding{newManifest.Components["profiles"].SHA256, newProfile}}
		job := must(queue.Enqueue(ctx, a, key(), Plan{Source: f1, Target: newFence, Items: []Ref{{selected.ResourceID, 1}}}))
		job = must(queue.Step(ctx, a, job.ResourceID, key(), job.Revision, 1, "start"))
		if _, err = queue.Review(ctx, a, job.ResourceID, key(), job.Revision, 1, Ref{selected.ResourceID, 1}, Decision{"accept", "Same number cannot prove identity", &newRequest}); err == nil {
			t.Fatal("reused number rebound metadata")
		}
		must(queue.Review(ctx, a, job.ResourceID, key(), job.Revision, 1, Ref{selected.ResourceID, 1}, Decision{"quarantine", "Different physical road; new selection required", nil}))
		current, err := rs.Current(ctx)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = rs.Switch(ctx, pub, key(), newFence.SHA256, current.Revision, false); err != nil {
			t.Fatal("activate reused-number set", err)
		}
		current, err = rs.Current(ctx)
		if err != nil || current.SHA256 != newFence.SHA256 {
			t.Fatal("wrong active reused set", err)
		}
		at := time.Now().UTC()
		projection, err := newStore.Enrich(ctx, nil, roads.Path{Graph: "g2-reused-number", Profile: newProfile, CatalogSHA256: newCatalog.Hash(), ID: "reused-number-path", Revision: "selected", Spans: newRequest.Spans}, at, "")
		if err != nil || len(projection.Items) != 0 {
			t.Fatal("old metadata followed bare edge number", err)
		}
		oldRevision, err := oldRoads.ReadSection(ctx, a, selected.ResourceID, 1)
		oldCurrent, readErr := oldRoads.ReadSection(ctx, a, selected.ResourceID, 0)
		if err != nil || readErr != nil || oldRevision.Selection.Graph() != "g1" || oldCurrent.Selection.State() != "review_required" {
			t.Fatal("old subject/history lost", err, readErr)
		}
		if scalar(`SELECT v.section_id::text FROM routing.metadata_records r JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(r.id,r.current_revision) WHERE r.id=$1`, record.ResourceID) != selected.ResourceID {
			t.Fatal("metadata subject moved")
		}
		observation, _ := json.Marshal(map[string]any{"active_set": current.SHA256, "old_graph": "g1", "new_graph": "g2-reused-number", "reused_edge_id": edge.ID, "old_road": road, "new_road": newRoad, "public_metadata_count": len(projection.Items), "old_binding_state": oldCurrent.Selection.State(), "scope": "Authored physical-road/catalogue fixture, actual SQL queue/activation/enrichment; separate from native engine chains"})
		if err = os.WriteFile("/proof/reused-number-activation.json", observation, 0600); err != nil {
			t.Fatal(err)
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
		var catalogueSnapshot string
		if err := admin.QueryRow(ctx, catalogueRecoveryQuery).Scan(&catalogueSnapshot); err != nil {
			t.Fatal(err)
		}
		exec(`CREATE TABLE routing.catalogue_bridge_recovery_seed(snapshot jsonb NOT NULL,sha256 text NOT NULL)`)
		exec(`INSERT INTO routing.catalogue_bridge_recovery_seed VALUES($1::jsonb,$2)`, catalogueSnapshot, digest.Hex([]byte(catalogueSnapshot)))
		t.Logf("catalogue_bridge_before_restart_sha256=%s", digest.Hex([]byte(catalogueSnapshot)))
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
	d := routinggraph.Direction{ProfileRoute: routinggraph.ProfileRoute{Route: routinggraph.Route{GraphRelease: g, ProfileRelease: pr, Profile: "car", ETAModel: "static_model", Summary: routinggraph.RouteSummary{Via: []string{}}}, NativeMode: "drive", NativeType: "car"}}
	d.Requested = []routinggraph.Point{{Lon: 77, Lat: 12}, {Lon: 77.001, Lat: 12}}
	d.Legs = []routinggraph.Leg{{Index: 0, Geometry: [][2]float64{{77, 12}, {77.001, 12}}, Distance: 100, Duration: 10, Maneuvers: []routinggraph.Maneuver{{Type: "continue", StreetNames: []string{}, Instruction: "Continue", Begin: 0, End: 1, Distance: 100, Duration: 10}}}}
	d.ManeuverModes = [][]routinggraph.NativeManeuverMode{{{Mode: "drive", Type: "car"}}}
	d.EdgeWalks = [][]routinggraph.ProfileEdge{{{ID: "9007199254740993", Way: "9007199254740995", Forward: true, Begin: 0, End: 1}}}
	d.Distance = 100
	d.Duration = 10
	raw, _ := json.Marshal(d)
	d.ID = "sha256:" + digest.Hex(raw)
	d.ComputedAt = "2026-10-22T00:00:00Z"
	d.CoverageValidated = true
	p, e := savedroutes.Select(d, o, savedroutes.Context{SetID: "old-set", ProfileGate: "owned-gate", Coverage: "owned-coverage", CoverageSource: "owned-source"})
	if e != nil {
		t.Fatal(e)
	}
	return p
}

const catalogueRecoveryQuery = `SELECT jsonb_build_object('candidates',(SELECT jsonb_agg(to_jsonb(c) ORDER BY c.id) FROM platform.layer_catalogue c),'jobs',(SELECT jsonb_agg(to_jsonb(j) ORDER BY j.id) FROM platform.catalogue_jobs j),'reviews',(SELECT jsonb_agg(to_jsonb(r) ORDER BY r.job_id,r.review_id) FROM platform.catalogue_reviews r),'events',(SELECT jsonb_agg(to_jsonb(e) ORDER BY e.id) FROM platform.catalogue_events e),'outbox',(SELECT jsonb_agg(to_jsonb(o) ORDER BY o.event_id) FROM platform.catalogue_outbox o))::text`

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
	var expected, current, expectedHash string
	if e = admin.QueryRow(ctx, `SELECT snapshot::text,sha256 FROM routing.catalogue_bridge_recovery_seed`).Scan(&expected, &expectedHash); e != nil {
		t.Fatal(e)
	}
	if e = admin.QueryRow(ctx, catalogueRecoveryQuery).Scan(&current); e != nil || current != expected || digest.Hex([]byte(current)) != expectedHash {
		t.Fatal("catalogue review/receipt/outbox restart mismatch", e)
	}
	t.Logf("catalogue_bridge_after_restart_sha256=%s", expectedHash)
	if os.Getenv("MAPS_UPGRADE_NATIVE_GRAPHS") == "owned-disposable" {
		recoverEngineUpgrade(t, ctx, admin, p)
	}
}
