//go:build integration

package areapublication

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"sort"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/server"
)

const issuer = "urn:owned-area-publication"
const coverage = "94000000-0000-4000-8000-000000000001"

type identity struct {
	subject string
	mfa     bool
}

func (p identity) Authority() (string, string, bool, time.Time) {
	return issuer, p.subject, p.mfa, time.Now().Add(time.Hour)
}
func dsn(t *testing.T, name string) string {
	t.Helper()
	raw, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal("private DSN missing")
	}
	return strings.TrimSpace(string(raw))
}
func document(t *testing.T, name, shape string) areas.Document {
	t.Helper()
	raw, _ := json.Marshal(name)
	d, e := areas.Decode(strings.NewReader(`{"name":` + string(raw) + `,"attributes":{"decimal":0.12345678901234567890123456789},"geometry":` + shape + `}`))
	if e != nil {
		t.Fatal(e)
	}
	return d
}
func TestNativeAreaPublication(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/arearevisions/probe.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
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
		var x string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&x); e != nil {
			t.Fatal(e)
		}
		return x
	}
	cfg, e := pgxpool.ParseConfig(dsn(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	cfg.MaxConns = 4
	pool, e := pgxpool.NewWithConfig(ctx, cfg)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	var frozen struct {
		Coverage []struct {
			ID, Purpose string
			Geometry    json.RawMessage
		}
		Cases []struct {
			ID        string
			Geometry  json.RawMessage
			Area      float64 `json:"area_m2"`
			Perimeter float64 `json:"perimeter_m"`
		}
	}
	raw, e := os.ReadFile("/fixtures/geometry.json")
	if e != nil || json.Unmarshal(raw, &frozen) != nil {
		t.Fatal("independent geometry oracle missing")
	}
	exec(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,'94000000-0000-4000-8000-000000000002',false,false)`, coverage)
	exec(`INSERT INTO spatial.postal_sources VALUES($1,'coverage','owned-publication-coverage',repeat('c',64))`, coverage)
	for _, c := range frozen.Coverage {
		exec(`INSERT INTO spatial.postal_coverage VALUES($1,$2,$3,public.ST_Multi(public.ST_GeomFromGeoJSON($4::text)))`, coverage, c.ID, c.Purpose, string(c.Geometry))
	}
	v, e := areas.NewCandidateValidator(ctx, pool, coverage, "synthetic")
	if e != nil {
		t.Fatal(e)
	}
	a, b, p := identity{"A", true}, identity{"B", true}, identity{"publisher", true}
	for _, x := range []identity{a, b, p} {
		role := "editor"
		if x == p {
			role = "publisher"
		}
		exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,$3,true)`, issuer, x.subject, role)
	}
	repo := areas.Repository{Authority: access.Store{DB: pool}, Validator: v}
	service := Service{Areas: repo}
	md := metadata.SpatialStore{Authority: repo.Authority}
	grant := func(id string, revision int64) {
		t.Helper()
		if e := repo.Authority.Grant(ctx, a, id, revision, issuer, p.subject, []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
	}
	var shape string
	var areaM, perimeter float64
	for _, c := range frozen.Cases {
		if c.ID == "multipart_hole_island" {
			shape = string(c.Geometry)
			areaM, perimeter = c.Area, c.Perimeter
		}
	}
	if shape == "" {
		t.Fatal("missing multipart oracle")
	}
	create := func(key, name string) access.Receipt {
		t.Helper()
		r, e := repo.Create(ctx, a, key, document(t, name, shape))
		if e != nil {
			t.Fatal(e)
		}
		grant(r.ResourceID, 1)
		return r
	}
	candidate := create("publication-area-create-01", "Reviewed whole area ಕನ್ನಡ")
	private := create("publication-area-private-01", "PRIVATE_AREA_CANARY")
	createRecord := func(key, attrs string) access.Receipt {
		t.Helper()
		d, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"custom_area","subject_id":%q,"subject_revision":"1","attributes":%s}`, candidate.ResourceID, attrs)))
		if e != nil {
			t.Fatal(e)
		}
		r, e := md.CreateAreaRecord(ctx, a, key, d)
		if e != nil {
			t.Fatal(e)
		}
		return r
	}
	publishable := createRecord("publication-record-public-01", `{"approved":"PUBLIC_RECORD_ORACLE","decimal":0.12345678901234567890123456789}`)
	grant(publishable.ResourceID, 1)
	secret := createRecord("publication-record-private-01", `{"secret":"PRIVATE_RECORD_CANARY"}`)
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.area_publication_reviews)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_receipts)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)`)
	}
	observations := map[string]any{"candidate_id": candidate.ResourceID, "private_area_id": private.ResourceID, "publishable_record_id": publishable.ResourceID, "private_record_id": secret.ResourceID, "fixture_scope": "fixed-principal domain/HTTP; no login or Java integration"}
	save := func() {
		t.Helper()
		out, _ := json.MarshalIndent(observations, "", "  ")
		if e := os.WriteFile("/results/publication-native.json", out, 0600); e != nil {
			t.Fatal(e)
		}
	}
	t.Run("DistinctCurrentPublisherMFAAndExactValidatedContent", func(t *testing.T) {
		x, e := repo.Get(ctx, a, candidate.ResourceID)
		if e != nil || x.Summary == nil || x.Summary.Parts != 2 || x.Summary.Holes != 1 || math.Abs(x.Summary.AreaM2-areaM) > 0.05 || math.Abs(x.Summary.PerimeterM-perimeter) > 0.001 {
			t.Fatal("independent multipart/metric oracle", e)
		}
		before := counts()
		for i, actor := range []access.Identity{nil, a, b, identity{"publisher", false}} {
			if _, e := repo.Publish(ctx, actor, candidate.ResourceID, 1, fmt.Sprintf("publication-denied-key-%03d", i)); e == nil {
				t.Fatal("unprivileged publisher")
			}
		}
		exec(`UPDATE spatial.actor_authorities SET role='publisher' WHERE issuer=$1 AND subject='A'`, issuer)
		_, e = repo.Publish(ctx, a, candidate.ResourceID, 1, "publication-same-author-01")
		var issue *areas.Issue
		if !errors.As(e, &issue) || issue.Code != "DISTINCT_PUBLISHER_REQUIRED" {
			t.Fatal("same author", e)
		}
		exec(`UPDATE spatial.actor_authorities SET role='editor' WHERE issuer=$1 AND subject='A'`, issuer)
		if _, e = (areas.Repository{Authority: repo.Authority}).Publish(ctx, p, candidate.ResourceID, 1, "publication-no-coverage-01"); e == nil {
			t.Fatal("unbound coverage")
		}
		if _, e = pool.Exec(ctx, `UPDATE spatial.resource_authorities SET visibility='public',publication='published' WHERE id=$1`, candidate.ResourceID); e == nil {
			t.Fatal("unreviewed direct SQL publication")
		}
		if counts() != before {
			t.Fatal("denial changed audit/snapshots")
		}
		observations["denied_publication_no_effects"] = true
	})
	if t.Failed() {
		save()
		return
	}
	var published access.Receipt
	t.Run("ExplicitHTTPPublicationOnlyPublicRecordsAndPrivateHistory", func(t *testing.T) {
		if _, e = md.Publish(ctx, p, publishable.ResourceID, "publication-metadata-publish-01", 1, "Explicit complete public record review"); e != nil {
			t.Fatal(e)
		}
		h := server.Handler("spatial", Handler(service, func(*http.Request) access.Identity { return p }))
		request := httptest.NewRequest("POST", "/api/v1/areas/"+candidate.ResourceID+"/publish", strings.NewReader(`{}`))
		request.Header.Set("Content-Type", "application/json")
		request.Header.Set("If-Match", areas.RevisionInfo{ID: candidate.ResourceID, Revision: 1}.ETag())
		request.Header.Set("Idempotency-Key", "publication-http-publish-01")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, request)
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &published) != nil || published.Revision != 2 {
			t.Fatal(w.Code, w.Body.String())
		}
		before := counts()
		replay, e := repo.Publish(ctx, p, candidate.ResourceID, 1, "publication-http-publish-01")
		if e != nil || replay != published || counts() != before {
			t.Fatal("receipt replay", e)
		}
		projection, e := service.Public(ctx, candidate.ResourceID, "")
		if e != nil || projection.ContentRevision != 1 || projection.Area.Revision != 2 || projection.Area.Publication != "published" || len(projection.Metadata.Items) != 1 || projection.Metadata.Items[0].ID != publishable.ResourceID {
			t.Fatal("public composition", e, projection)
		}
		out, _ := json.Marshal(projection)
		for _, canary := range []string{"PRIVATE_RECORD_CANARY", "PRIVATE_AREA_CANARY", "author_subject", "reviewer_subject"} {
			if bytes.Contains(out, []byte(canary)) {
				t.Fatal("public disclosure", canary)
			}
		}
		if !bytes.Contains(out, []byte("0.12345678901234567890123456789")) {
			t.Fatal("canonical decimal lost")
		}
		for _, actor := range []access.Identity{nil, b} {
			if _, e := md.GetRevision(ctx, actor, secret.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("private record", e)
			}
			if _, e := repo.History(ctx, actor, candidate.ResourceID, 0, 20); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("public inherited private history", e)
			}
		}
		publicRequest := httptest.NewRequest("GET", "/api/v1/areas/"+candidate.ResourceID+"/publication", nil)
		publicRequest.Header.Set("Cookie", "fixture-owner-cookie")
		publicRequest.Header.Set("If-None-Match", "*")
		read := httptest.NewRecorder()
		h.ServeHTTP(read, publicRequest)
		if read.Code != 200 || read.Header().Get("Cache-Control") != "no-store" || read.Header().Get("ETag") != "" || strings.Contains(read.Body.String(), "PRIVATE_RECORD_CANARY") {
			t.Fatal("anonymous-only uncached representation", read.Code)
		}
		observations["public_projection"] = projection
		observations["publication_http"] = map[string]any{"status": w.Code, "headers": w.Header(), "receipt": published, "public_status": read.Code, "public_headers": read.Header()}
	})
	if t.Failed() {
		save()
		return
	}
	t.Run("PointLookupExactAnonymousBOwnerSets", func(t *testing.T) {
		expected := map[string][]string{"anonymous": {candidate.ResourceID}, "B": {candidate.ResourceID}, "A": {candidate.ResourceID, private.ResourceID}}
		results := map[string]any{}
		for _, entry := range []struct {
			name  string
			actor access.Identity
		}{{"anonymous", nil}, {"B", b}, {"A", a}} {
			page, e := repo.AtPoint(ctx, entry.actor, 76.201, 12.201, "", 20)
			if e != nil {
				t.Fatal(e)
			}
			ids := []string{}
			for _, x := range page.Items {
				ids = append(ids, x.ID)
			}
			sort.Strings(ids)
			sort.Strings(expected[entry.name])
			if fmt.Sprint(ids) != fmt.Sprint(expected[entry.name]) {
				t.Fatal("point authority", entry.name, ids)
			}
			results[entry.name] = page
			if entry.name != "A" {
				if _, e := repo.Get(ctx, entry.actor, private.ResourceID); !errors.Is(e, access.ErrNotFound) {
					t.Fatal("private detail disclosure", e)
				}
			}
		}
		observations["point_sets"] = results
	})
	t.Run("OneConnectionCurrentChildWithdrawalAndParentSerialization", func(t *testing.T) {
		oneConfig, e := pgxpool.ParseConfig(dsn(t, "spatial"))
		if e != nil {
			t.Fatal(e)
		}
		oneConfig.MaxConns = 1
		one, e := pgxpool.NewWithConfig(ctx, oneConfig)
		if e != nil {
			t.Fatal(e)
		}
		defer one.Close()
		bounded, cancel := context.WithTimeout(ctx, 2*time.Second)
		defer cancel()
		if _, e = (Service{Areas: areas.Repository{Authority: access.Store{DB: one}}}).Public(bounded, candidate.ResourceID, ""); e != nil {
			t.Fatal("nested pool acquisition", e)
		}
		if _, e = md.Withdraw(ctx, p, publishable.ResourceID, "publication-record-withdraw-01", 2, "Withdraw complete record"); e != nil {
			t.Fatal(e)
		}
		projection, e := service.Public(ctx, candidate.ResourceID, "")
		if e != nil || len(projection.Metadata.Items) != 0 {
			t.Fatal("stale child publication", e)
		}
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer lock.Rollback(context.Background())
		if _, e = lock.Exec(ctx, `SELECT id FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, candidate.ResourceID); e != nil {
			t.Fatal(e)
		}
		done := make(chan error, 1)
		go func() {
			_, e := repo.Withdraw(ctx, p, candidate.ResourceID, 2, "publication-parent-withdraw-01")
			done <- e
		}()
		deadline := time.Now().Add(2 * time.Second)
		blocked := false
		for time.Now().Before(deadline) {
			if scalar(`SELECT EXISTS(SELECT FROM pg_stat_activity WHERE usename='fixture_spatial' AND cardinality(pg_blocking_pids(pid))>0)::text`) == "true" {
				blocked = true
				break
			}
			time.Sleep(10 * time.Millisecond)
		}
		if !blocked {
			t.Fatal("withdrawal did not wait for current authority lock")
		}
		if e = lock.Commit(ctx); e != nil {
			t.Fatal(e)
		}
		if e = <-done; e != nil {
			t.Fatal(e)
		}
		for i := 0; i < 3; i++ {
			if _, e = service.Public(ctx, candidate.ResourceID, ""); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("new authorization after withdrawal", e)
			}
		}
		observations["one_connection_projection"] = true
		observations["withdrawal_after_effective_commit_denied"] = true
	})
	if t.Failed() {
		save()
		return
	}
	t.Run("EditArchiveRestoreWithdrawAndNeverImplicitlyRepublish", func(t *testing.T) {
		r := create("publication-lifecycle-create-01", "Publication lifecycle oracle")
		r, e = repo.Publish(ctx, p, r.ResourceID, 1, "publication-lifecycle-publish-01")
		if e != nil {
			t.Fatal(e)
		}
		old, e := repo.Get(ctx, a, r.ResourceID)
		if e != nil {
			t.Fatal(e)
		}
		r, e = repo.Archive(ctx, a, r.ResourceID, r.Revision, "publication-lifecycle-archive-01")
		if e != nil {
			t.Fatal(e)
		}
		if _, e = service.Public(ctx, r.ResourceID, ""); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("archive public", e)
		}
		r, e = repo.Restore(ctx, a, r.ResourceID, r.Revision, "publication-lifecycle-restore-01")
		if e != nil {
			t.Fatal(e)
		}
		if _, e = service.Public(ctx, r.ResourceID, ""); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("restore republished", e)
		}
		r, e = repo.Publish(ctx, p, r.ResourceID, r.Revision, "publication-lifecycle-republish-01")
		if e != nil {
			t.Fatal(e)
		}
		r, e = repo.Replace(ctx, a, r.ResourceID, r.Revision, "publication-lifecycle-edit-01", document(t, "Edited private revision", shape))
		if e != nil {
			t.Fatal(e)
		}
		if _, e = service.Public(ctx, r.ResourceID, ""); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("edit public", e)
		}
		var prior []byte
		if e = admin.QueryRow(ctx, `SELECT canonical_document FROM spatial.area_revisions WHERE area_id=$1 AND revision=2`, r.ResourceID).Scan(&prior); e != nil || !bytes.Equal(prior, old.Document) {
			t.Fatal("immutable publication history changed", e)
		}
		observations["edit_archive_restore_no_implicit_publication"] = true
	})
	t.Run("CurrentApprovalReplayAndImmutableReviewSQL", func(t *testing.T) {
		before := counts()
		exec(`UPDATE spatial.actor_authorities SET approved=false WHERE issuer=$1 AND subject='publisher'`, issuer)
		if _, e = repo.Publish(ctx, p, candidate.ResourceID, 1, "publication-http-publish-01"); e == nil {
			t.Fatal("revoked publisher replay")
		}
		exec(`UPDATE spatial.actor_authorities SET approved=true WHERE issuer=$1 AND subject='publisher'`, issuer)
		if _, e = pool.Exec(ctx, `UPDATE spatial.area_publication_reviews SET reason_code=reason_code WHERE area_id=$1`, candidate.ResourceID); e == nil {
			t.Fatal("review mutation allowed")
		}
		if _, e = pool.Exec(ctx, `DELETE FROM spatial.area_publication_reviews WHERE area_id=$1`, candidate.ResourceID); e == nil {
			t.Fatal("review deletion allowed")
		}
		if counts() != before {
			t.Fatal("denial side effects")
		}
		observations["current_approval_replay_and_immutable_review"] = true
	})
	t.Run("DurablePublicationRecoverySeed", func(t *testing.T) {
		// Re-publish only by explicit review; content revision stays pinned to1.
		if _, e = md.Publish(ctx, p, publishable.ResourceID, "publication-record-republish-01", 3, "Explicit recovery seed record review"); e != nil {
			t.Fatal(e)
		}
		r, e := repo.Publish(ctx, p, candidate.ResourceID, 3, "publication-recovery-publish-01")
		if e != nil {
			t.Fatal(e)
		}
		projection, e := service.Public(ctx, candidate.ResourceID, "")
		if e != nil || r.Revision != 4 || projection.ContentRevision != 1 || len(projection.Metadata.Items) != 1 {
			t.Fatal("recovery seed", e)
		}
		observations["recovery_projection"] = projection
	})
	save()
	if t.Failed() {
		return
	}
	if os.Getenv("MAPS_PUBLICATION_HOLD") == "owned" {
		runPublicationBrowser(t, repo, v, a, p, md)
	}
}
func TestNativeAreaPublicationRecovery(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("owning runner required")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	pool, e := pgxpool.New(ctx, dsn(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	raw, e := os.ReadFile("/results/publication-native.json")
	if e != nil {
		t.Fatal(e)
	}
	var seed struct {
		Candidate string     `json:"candidate_id"`
		Private   string     `json:"private_area_id"`
		Secret    string     `json:"private_record_id"`
		Recovery  Projection `json:"recovery_projection"`
	}
	if json.Unmarshal(raw, &seed) != nil {
		t.Fatal("recovery seed")
	}
	service := Service{Areas: areas.Repository{Authority: access.Store{DB: pool}}}
	p, e := service.Public(ctx, seed.Candidate, "")
	if e != nil || p.Area.DocumentSHA256 != seed.Recovery.Area.DocumentSHA256 || p.Area.Revision != 4 || p.ContentRevision != 1 || len(p.Metadata.Items) != 1 || p.Metadata.Items[0].ID != seed.Recovery.Metadata.Items[0].ID {
		t.Fatal("durable reviewed publication", e)
	}
	if _, e = service.Public(ctx, seed.Private, ""); !errors.Is(e, access.ErrNotFound) {
		t.Fatal("private recovery leak", e)
	}
	if _, e = (metadata.SpatialStore{Authority: service.Areas.Authority}).GetRevision(ctx, nil, seed.Secret, 1); !errors.Is(e, access.ErrNotFound) {
		t.Fatal("private metadata recovery leak", e)
	}
}
