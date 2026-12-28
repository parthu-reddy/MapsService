//go:build integration

package catalogue

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
)

type principal struct {
	subject string
	expires time.Time
	mfa     bool
}

func (p principal) Authority() (string, string, bool, time.Time) {
	return "urn:catalogue-fixture", p.subject, p.mfa, p.expires
}
func dsn(t *testing.T, name string) string {
	t.Helper()
	b, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal("DSN file missing")
	}
	return strings.TrimSpace(string(b))
}
func requireOwned(t *testing.T) {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("run scripts/catalogue/probe.py")
	}
}
func TestNativeCatalogue(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 130*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal("connect")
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
	for _, name := range []string{"spatial", "routing", "martin", "ingest"} {
		c, e := pgx.ParseConfig(dsn(t, name))
		if e != nil {
			t.Fatal(e)
		}
		sql := scalar(`SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password)
		exec(sql)
		exec(`GRANT maps_` + name + ` TO ` + pgx.Identifier{c.User}.Sanitize())
	}
	pc, e := pgxpool.ParseConfig(dsn(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	pc.MaxConns = 6
	pool, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	s := Store{DB: pool}
	a := principal{"author", time.Now().Add(time.Hour), true}
	b := principal{"other", a.expires, true}
	p := principal{"publisher", a.expires, true}
	q := principal{"publisher-two", a.expires, true}
	// Catalogue administration is the current publisher capability with MFA;
	// there is no generic role string accepted from an HTTP request.
	administrator := principal{"catalogue-admin", a.expires, true}
	for _, who := range []principal{a, b, p, q, administrator} {
		role := "editor"
		if strings.HasPrefix(who.subject, "publisher") || who.subject == administrator.subject {
			role = "publisher"
		}
		exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:catalogue-fixture',$1,$2,true)`, who.subject, role)
	}
	key := 0
	next := func() string { key++; return fmt.Sprintf("catalogue-command-%06d", key) }
	create := func(release string) Receipt {
		t.Helper()
		r, e := s.Create(ctx, a, next(), fixtureBundle(release))
		if e != nil {
			t.Fatal("create", e)
		}
		return r
	}
	preview := func(id string) Preview {
		t.Helper()
		v, e := s.Preview(ctx, p, id)
		if e != nil {
			t.Fatal(e)
		}
		return v
	}
	decision := Decision{true, true, true, true, digest.Hex([]byte("independent-fixture-review")), "healthy"}
	admit := func(r Receipt) Receipt {
		t.Helper()
		v := preview(r.CandidateID)
		r, e := s.Review(ctx, p, next(), r.CandidateID, v.Revision, decision)
		if e != nil {
			t.Fatal(e)
		}
		return r
	}
	active := func() Public {
		t.Helper()
		v, e := s.Public(ctx)
		if e != nil {
			t.Fatal(e)
		}
		return v
	}
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM platform.layer_catalogue)||'|'||(SELECT count(*) FROM platform.catalogue_events)||'|'||(SELECT count(*) FROM platform.catalogue_outbox)||'|'||(SELECT revision FROM platform.catalogue_active)||'|'||(SELECT count(*) FROM platform.catalogue_jobs)`)
	}
	var first Receipt
	// An acknowledged independent user draft/grant must survive catalogue
	// publication and revert; a generic sentinel cannot establish that behavior.
	userDocument, e := areas.Decode(strings.NewReader(`{"name":"Acknowledged user draft","address":{"formatted":null},"attributes":{"exact":0.123456789012345678901},"geometry":{"type":"Polygon","coordinates":[[[77,12],[77.01,12],[77.01,12.01],[77,12]]]}}`))
	if e != nil {
		t.Fatal(e)
	}
	userAuthority := access.Store{DB: pool}
	userDraft, e := (areas.Store{Authority: userAuthority}).CreateDraft(ctx, a, "catalogue-user-retention", userDocument)
	if e != nil {
		t.Fatal(e)
	}
	if e := userAuthority.Grant(ctx, a, userDraft.ResourceID, 1, "urn:catalogue-fixture", b.subject, []string{"read"}); e != nil {
		t.Fatal(e)
	}
	userRepo := areas.Repository{Authority: userAuthority}
	userBefore, e := userRepo.Get(ctx, b, userDraft.ResourceID)
	if e != nil {
		t.Fatal(e)
	}
	t.Run("PublicSafeInventoryAndPrivateIsolation", func(t *testing.T) {
		if v := active(); v.Bundle != nil || v.ActiveRevision != 1 {
			t.Fatal("unexpected active")
		}
		first = create("release-first")
		if active().Bundle != nil {
			t.Fatal("create auto-published")
		}
		if _, e = s.Preview(ctx, nil, first.CandidateID); !errors.Is(e, access.ErrUnauthenticated) {
			t.Fatal(e)
		}
		if _, e = s.Preview(ctx, b, first.CandidateID); !errors.Is(e, access.ErrNotFound) {
			t.Fatal(e)
		}
		own, e := s.Candidates(ctx, a, "", 20)
		if e != nil || len(own) != 1 || own[0].Bundle.Sources[0].Licence != "Fixture Licence" || own[0].Health != "unknown" {
			t.Fatal(e)
		}
		other, e := s.Candidates(ctx, b, "", 20)
		if e != nil || len(other) != 0 {
			t.Fatal("private inventory leak")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("RightsQACompatibilityAndPrivateAdmissionRefused", func(t *testing.T) {
		for n := 0; n < 5; n++ {
			r := create(fmt.Sprintf("rejected-%d", n))
			d := decision
			switch n {
			case 0:
				d.Rights = false
			case 1:
				d.QA = false
			case 2:
				d.PublicFields = false
			case 3:
				d.CompatibleAssets = false
			case 4:
				d.Health = "degraded"
			}
			if _, e = s.Review(ctx, p, next(), r.CandidateID, 1, d); e != nil {
				t.Fatal(e)
			}
			if preview(r.CandidateID).State != "rejected" {
				t.Fatal("gate accepted")
			}
			if _, e = s.Switch(ctx, p, next(), r.CandidateID, 1, false); !errors.Is(e, ErrGate) {
				t.Fatal(e)
			}
		}
		private := fixtureBundle("private-source")
		private.Sources[0].Visibility = "private"
		r, e := s.Create(ctx, a, next(), private)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.Review(ctx, p, next(), r.CandidateID, 1, decision); e != nil {
			t.Fatal(e)
		}
		if preview(r.CandidateID).State != "rejected" || active().Bundle != nil {
			t.Fatal("private source admitted")
		}
	})
	t.Run("DistinctCurrentPublisherAndImmutableAdmission", func(t *testing.T) {
		if _, e = s.Review(ctx, a, next(), first.CandidateID, 1, decision); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		noMFA := p
		noMFA.mfa = false
		if _, e = s.Review(ctx, noMFA, next(), first.CandidateID, 1, decision); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		self, e := s.Create(ctx, p, next(), fixtureBundle("self-owned"))
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.Review(ctx, p, next(), self.CandidateID, 1, decision); !errors.Is(e, access.ErrDenied) {
			t.Fatal("self approved", e)
		}
		first = admit(first)
		v := preview(first.CandidateID)
		if v.State != "admitted" || v.Review == nil || !v.Review.Rights {
			t.Fatal("admission metadata")
		}
		if active().Bundle != nil {
			t.Fatal("review auto-published")
		}
	})
	var winner Receipt
	t.Run("AtomicPublishRaceAuditAndDurableRetry", func(t *testing.T) {
		k := next()
		r, e := s.Switch(ctx, p, k, first.CandidateID, 1, false)
		if e != nil || r.ActiveRevision != 2 {
			t.Fatal(e)
		}
		before := counts()
		again, e := s.Switch(ctx, p, k, first.CandidateID, 1, false)
		if e != nil || again != r || counts() != before {
			t.Fatal("lost response retry", e)
		}
		if _, e = s.Switch(ctx, p, k, first.CandidateID, 2, false); !errors.Is(e, access.ErrIdempotencyConflict) {
			t.Fatal(e)
		}
		c1, c2 := admit(create("race-one")), admit(create("race-two"))
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer lock.Rollback(ctx)
		if _, e := lock.Exec(ctx, `SELECT revision FROM platform.catalogue_active FOR UPDATE`); e != nil {
			t.Fatal(e)
		}
		prior := counts()
		short, cancel := context.WithTimeout(ctx, 50*time.Millisecond)
		_, interrupted := s.Switch(short, p, next(), c1.CandidateID, 2, false)
		cancel()
		_ = lock.Rollback(ctx)
		if interrupted == nil || counts() != prior || active().ActiveRevision != 2 {
			t.Fatal("interrupted publisher partially committed", interrupted)
		}
		var wg sync.WaitGroup
		results := make(chan Receipt, 2)
		errs := make(chan error, 2)
		keys := []string{next(), next()}
		for i, c := range []Receipt{c1, c2} {
			wg.Add(1)
			go func(i int, c Receipt) {
				defer wg.Done()
				r, e := s.Switch(ctx, []principal{p, q}[i], keys[i], c.CandidateID, 2, false)
				results <- r
				errs <- e
			}(i, c)
		}
		wg.Wait()
		close(results)
		close(errs)
		passes, stale := 0, 0
		for e := range errs {
			if e == nil {
				passes++
			} else if errors.Is(e, access.ErrStale) {
				stale++
			} else {
				t.Fatal(e)
			}
		}
		for r := range results {
			if r.ActiveRevision == 3 {
				winner = r
			}
		}
		if passes != 1 || stale != 1 || active().ActiveRevision != 3 {
			t.Fatal("race outcome")
		}
		if scalar(`SELECT count(*)::text FROM platform.catalogue_events e JOIN platform.catalogue_outbox o ON o.event_id=e.id WHERE operation IN ('publish','revert')`) != "2" {
			t.Fatal("atomic outbox")
		}
		if scalar(`SELECT bundle_sha256 FROM platform.catalogue_events WHERE id=$1`, winner.EventID) != active().SHA256 {
			t.Fatal("audit missing exact artifact")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("WholeBundleRevertAndRejectedActiveWithdrawal", func(t *testing.T) {
		never := admit(create("never-active"))
		if _, e = s.Switch(ctx, p, next(), never.CandidateID, 3, true); !errors.Is(e, ErrGate) {
			t.Fatal("revert unused release", e)
		}
		r, e := s.Switch(ctx, p, next(), first.CandidateID, 3, true)
		if e != nil || r.ActiveRevision != 4 {
			t.Fatal(e)
		}
		got, _ := json.Marshal(active().Bundle)
		want, _ := json.Marshal(fixtureBundle("release-first"))
		if !bytes.Equal(got, want) {
			t.Fatal("partial rollback")
		}
		retained, e := userRepo.Get(ctx, b, userDraft.ResourceID)
		if e != nil || retained.Revision != userBefore.Revision || retained.DocumentSHA256 != userBefore.DocumentSHA256 || !bytes.Equal(retained.Document, userBefore.Document) {
			t.Fatal("catalogue revert lost acknowledged user draft/grant", e)
		}
		d := decision
		d.Rights = false
		if _, e = s.Review(ctx, p, next(), first.CandidateID, preview(first.CandidateID).Revision, d); e != nil {
			t.Fatal(e)
		}
		if v := active(); v.Bundle != nil || v.ActiveRevision != 5 {
			t.Fatal("active rights revocation leak")
		}
		first = admit(first)
		if active().Bundle != nil {
			t.Fatal("re-admission silently reactivated")
		}
		if _, e = s.Switch(ctx, p, next(), first.CandidateID, 5, false); e != nil {
			t.Fatal(e)
		}
	})
	var jobCandidate, job Receipt
	t.Run("JobCancelRestartFenceAndCheckpoint", func(t *testing.T) {
		jobCandidate = create("job-candidate")
		job, e = s.Enqueue(ctx, a, next(), jobCandidate.CandidateID, "rebinding", 1)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.StepJob(ctx, a, next(), job.CandidateID, job.JobID, Step{Action: "start", Generation: 1}); e != nil {
			t.Fatal(e)
		}
		if _, e = s.StepJob(ctx, a, next(), job.CandidateID, job.JobID, Step{Action: "checkpoint", Generation: 1, Progress: 55}); e != nil {
			t.Fatal(e)
		}
		if _, e = s.StepJob(ctx, a, next(), job.CandidateID, job.JobID, Step{Action: "checkpoint", Generation: 1, Progress: 54}); !errors.Is(e, ErrState) {
			t.Fatal("regression progress", e)
		}
		if _, e = s.StepJob(ctx, p, next(), job.CandidateID, job.JobID, Step{Action: "cancel", Generation: 1}); e != nil {
			t.Fatal(e)
		}
		if _, e = s.StepJob(ctx, a, next(), job.CandidateID, job.JobID, Step{Action: "complete", Generation: 1, Progress: 100, ResultSHA256: preview(job.CandidateID).SHA256}); !errors.Is(e, ErrState) {
			t.Fatal("cancelled complete", e)
		}
		r, e := s.StepJob(ctx, a, next(), job.CandidateID, job.JobID, Step{Action: "restart", Generation: 1})
		if e != nil || r.Generation != 2 {
			t.Fatal(e)
		}
		if _, e = s.StepJob(ctx, a, next(), job.CandidateID, job.JobID, Step{Action: "start", Generation: 1}); !errors.Is(e, ErrState) {
			t.Fatal("old generation accepted", e)
		}
		if _, e = s.StepJob(ctx, a, next(), job.CandidateID, job.JobID, Step{Action: "start", Generation: 2}); e != nil {
			t.Fatal(e)
		}
	})
	refs := []ReviewRef{}
	t.Run("JobAttemptAndReviewReferenceLimits", func(t *testing.T) {
		candidate := create("attempt-limits")
		j, e := s.Enqueue(ctx, a, next(), candidate.CandidateID, "rebinding", 1)
		if e != nil {
			t.Fatal(e)
		}
		for generation := 1; generation <= 8; generation++ {
			if _, e = s.StepJob(ctx, a, next(), j.CandidateID, j.JobID, Step{Action: "start", Generation: generation}); e != nil {
				t.Fatal(e)
			}
			tooMany := make([]ReviewRef, 129)
			if _, e = s.StepJob(ctx, a, next(), j.CandidateID, j.JobID, Step{Action: "complete", Generation: generation, Progress: 100, ResultSHA256: preview(j.CandidateID).SHA256, Reviews: tooMany}); !errors.Is(e, ErrInput) {
				t.Fatal("review limit", e)
			}
			if _, e = s.StepJob(ctx, a, next(), j.CandidateID, j.JobID, Step{Action: "cancel", Generation: generation}); e != nil {
				t.Fatal(e)
			}
			_, e = s.StepJob(ctx, a, next(), j.CandidateID, j.JobID, Step{Action: "restart", Generation: generation})
			if generation < 8 && e != nil || generation == 8 && !errors.Is(e, ErrQuota) {
				t.Fatal("attempt limit", e)
			}
		}
		if active().Bundle == nil {
			t.Fatal("attempt limit changed active")
		}
	})

	t.Run("BoundedCompletionReplayAndRebindingQueue", func(t *testing.T) {
		v := preview(job.CandidateID)
		if _, e = s.Review(ctx, p, next(), job.CandidateID, v.Revision, decision); e != nil {
			t.Fatal(e)
		}
		if preview(job.CandidateID).State != "rejected" {
			t.Fatal("pending job admission")
		}
		for n := 0; n < 128; n++ {
			refs = append(refs, ReviewRef{id("review", fmt.Sprint(n)), digest.Hex([]byte(fmt.Sprint(n)))})
		}
		k := next()
		step := Step{Action: "complete", Generation: 2, Progress: 100, ResultSHA256: v.SHA256, Reviews: refs}
		r, e := s.StepJob(ctx, a, k, job.CandidateID, job.JobID, step)
		if e != nil {
			t.Fatal(e)
		}
		before := counts()
		again, e := s.StepJob(ctx, a, k, job.CandidateID, job.JobID, step)
		if e != nil || r != again || counts() != before {
			t.Fatal("completion redelivery", e)
		}
		if preview(job.CandidateID).UnresolvedReviews != 128 {
			t.Fatal("queue lost")
		}
		after := ""
		seen := map[string]bool{}
		for {
			items, e := s.ReviewQueue(ctx, p, after, 20)
			if e != nil {
				t.Fatal(e)
			}
			if len(items) == 0 {
				break
			}
			for _, item := range items {
				if seen[item.Ref.ID] || item.State != "review_required" {
					t.Fatal("queue duplication")
				}
				seen[item.Ref.ID] = true
			}
			last := items[len(items)-1]
			after = last.JobID + "_" + last.Ref.ID
		}
		if len(seen) != 128 {
			t.Fatal("queue pagination", len(seen))
		}
		if _, e = s.ReviewQueue(ctx, p, "", 21); !errors.Is(e, ErrInput) {
			t.Fatal(e)
		}
		if _, e = s.ReviewQueue(ctx, a, "", 20); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		if _, e = s.Review(ctx, p, next(), job.CandidateID, preview(job.CandidateID).Revision, decision); e != nil {
			t.Fatal(e)
		}
		if _, e = s.Switch(ctx, p, next(), job.CandidateID, 6, false); !errors.Is(e, ErrGate) {
			t.Fatal("unreviewed published", e)
		}
	})
	t.Run("RebindingVerifierFailsClosedAndPinsProof", func(t *testing.T) {
		decisionHash := digest.Hex([]byte("catalogue-review-decision"))
		if _, e = s.ResolveReview(ctx, p, next(), job.CandidateID, job.JobID, refs[0], decisionHash); !errors.Is(e, ErrGate) {
			t.Fatal(e)
		}
		called := false
		verified := s
		verified.VerifyRebinding = func(ctx context.Context, r ReviewRef, d string) error {
			called = true
			if r != refs[0] || d != decisionHash {
				return ErrGate
			}
			return nil
		}
		forged := refs[0]
		forged.ProofSHA256 = digest.Hex([]byte("forged"))
		if _, e = verified.ResolveReview(ctx, p, next(), job.CandidateID, job.JobID, forged, decisionHash); !errors.Is(e, ErrState) || called {
			t.Fatal("forged verifier context", e)
		}
		if _, e = verified.ResolveReview(ctx, p, next(), job.CandidateID, job.JobID, refs[0], decisionHash); e != nil || !called {
			t.Fatal(e)
		}
		if preview(job.CandidateID).UnresolvedReviews != 127 {
			t.Fatal("resolved unrelated reviews")
		}
	})
	t.Run("OriginalActorRevocationExpiryAndCurrentPublisher", func(t *testing.T) {
		candidate := create("revocation-job")
		j, e := s.Enqueue(ctx, a, next(), candidate.CandidateID, "build", 1)
		if e != nil {
			t.Fatal(e)
		}
		before := counts()
		exec(`UPDATE spatial.actor_authorities SET active=false WHERE subject='author'`)
		if _, e = s.StepJob(ctx, a, next(), j.CandidateID, j.JobID, Step{Action: "start", Generation: 1}); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		if counts() != before {
			t.Fatal("revoked worker changed state")
		}
		exec(`UPDATE spatial.actor_authorities SET active=true WHERE subject='author'`)
		exec(`UPDATE platform.catalogue_jobs SET identity_expires=now()-interval '1 second' WHERE id=$1`, j.JobID)
		if _, e = s.StepJob(ctx, a, next(), j.CandidateID, j.JobID, Step{Action: "start", Generation: 1}); !errors.Is(e, access.ErrDenied) {
			t.Fatal("delegation renewed implicitly", e)
		}
		if _, e = s.StepJob(ctx, p, next(), j.CandidateID, j.JobID, Step{Action: "cancel", Generation: 1}); e != nil {
			t.Fatal(e)
		}
		exec(`UPDATE spatial.actor_authorities SET active=false WHERE subject='publisher'`)
		if _, e = s.Switch(ctx, p, next(), first.CandidateID, 6, false); !errors.Is(e, access.ErrDenied) {
			t.Fatal(e)
		}
		exec(`UPDATE spatial.actor_authorities SET active=true WHERE subject='publisher'`)
	})
	t.Run("AtomicFailureCancellationAndPoolRelease", func(t *testing.T) {
		before := counts()
		exec(`CREATE FUNCTION platform.fixture_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'fixture outbox failure'; END $$; CREATE TRIGGER fixture_fail BEFORE INSERT ON platform.catalogue_outbox FOR EACH ROW EXECUTE FUNCTION platform.fixture_fail()`)
		if _, e = s.Create(ctx, a, next(), fixtureBundle("must-rollback")); e == nil {
			t.Fatal("outbox failure success")
		}
		exec(`DROP TRIGGER fixture_fail ON platform.catalogue_outbox; DROP FUNCTION platform.fixture_fail()`)
		if counts() != before {
			t.Fatal("partial transaction")
		}
		cancelled, c := context.WithCancel(ctx)
		c()
		if _, e = s.Preview(cancelled, p, first.CandidateID); e == nil {
			t.Fatal("cancel accepted")
		}
		if _, e = s.Preview(ctx, p, first.CandidateID); e != nil {
			t.Fatal("pool not recovered", e)
		}
	})
	t.Run("TLSHTTPVisibilityStrictPathsAndNoMutations", func(t *testing.T) {
		handler := Handler{Store: s, Identity: func(r *http.Request) access.Identity {
			switch r.Header.Get("X-Owned-Actor") {
			case "author":
				return a
			case "publisher":
				return p
			case "other":
				return b
			case "admin":
				return administrator
			}
			return nil
		}}
		server := httptest.NewTLSServer(handler)
		defer server.Close()
		observations := 0
		proofPath := os.Getenv("MAPS_CATALOGUE_HTTP_EVIDENCE")
		var proof *os.File
		if proofPath != "" {
			proof, e = os.Create(proofPath)
			if e != nil {
				t.Fatal(e)
			}
			defer proof.Close()
		}
		for _, cell := range []struct {
			path, actor, method string
			status              int
		}{
			{"/api/v1/catalogue", "", "GET", 200}, {"/api/v1/catalogue", "author", "GET", 200}, {"/api/v1/catalogue", "publisher", "GET", 200}, {"/api/v1/catalogue", "admin", "GET", 200}, {"/api/v1/catalogue/candidates/" + job.CandidateID + "/tiles/0/0/0.pbf", "", "GET", 401}, {"/api/v1/catalogue/candidates/" + job.CandidateID + "/tiles/0/0/0.pbf", "publisher", "GET", 404}, {"/api/v1/catalogue?actor=publisher", "", "GET", 400}, {"/api/v1/catalogue/candidates", "", "GET", 401}, {"/api/v1/catalogue/candidates", "other", "GET", 200}, {"/api/v1/catalogue/candidates/" + first.CandidateID, "other", "GET", 404}, {"/api/v1/catalogue/candidates/" + first.CandidateID, "author", "GET", 200}, {"/api/v1/catalogue/candidates/" + job.CandidateID + "/jobs", "publisher", "GET", 200}, {"/api/v1/catalogue/candidates?limit=0", "publisher", "GET", 400}, {"/api/v1/catalogue/candidates?limit=1&limit=2", "publisher", "GET", 400}, {"/api/v1/catalogue/reviews?after=bad", "publisher", "GET", 400}, {"/api/v1/catalogue/reviews?limit=2", "publisher", "GET", 200}, {"/api/v1/catalogue/reviews", "author", "GET", 403}, {"/api/v1/catalogue/candidates/unknown", "publisher", "GET", 404}, {"/api/v1/catalogue", "publisher", "POST", 405}, {"/api/v1/catalogue/candidates/" + first.CandidateID + "/publish", "publisher", "GET", 404},
		} {
			req, _ := http.NewRequest(cell.method, server.URL+cell.path, nil)
			req.Header.Set("X-Owned-Actor", cell.actor)
			res, e := server.Client().Do(req)
			if e != nil {
				t.Fatal(e)
			}
			raw, e := io.ReadAll(res.Body)
			res.Body.Close()
			if e != nil || res.StatusCode != cell.status {
				t.Fatalf("HTTP %s %s expected %d observed %d %s", cell.method, cell.path, cell.status, res.StatusCode, raw)
			}
			if !strings.Contains(res.Header.Get("Cache-Control"), "no-store") {
				t.Fatal("cache")
			}
			for _, secret := range []string{"postgres://", "/secrets/", "identity_expires", "owner_issuer", "password"} {
				if bytes.Contains(raw, []byte(secret)) {
					t.Fatal("internal field leaked")
				}
			}
			if proof != nil {
				var body any
				if len(raw) > 0 && json.Unmarshal(raw, &body) != nil {
					t.Fatal("invalid response JSON")
				}
				if e = json.NewEncoder(proof).Encode(map[string]any{"path": cell.path, "actor": cell.actor, "method": cell.method, "status": res.StatusCode, "body": body, "cache_control": res.Header.Get("Cache-Control")}); e != nil {
					t.Fatal(e)
				}
			}
			observations++
		}
		t.Logf("TLS observations=%d", observations)
	})
	t.Run("ImmutableSQLAndServiceRoleIsolation", func(t *testing.T) {
		for _, sql := range []string{`UPDATE platform.layer_catalogue SET document='{}'::bytea`, `DELETE FROM platform.layer_catalogue`, `UPDATE platform.catalogue_events SET operation='forged'`, `DELETE FROM platform.catalogue_events`} {
			if _, e = pool.Exec(ctx, sql); e == nil {
				t.Fatal("immutable privilege", sql)
			}
		}
		for _, role := range []string{"routing", "martin", "ingest"} {
			conn, e := pgx.Connect(ctx, dsn(t, role))
			if e != nil {
				t.Fatal(e)
			}
			_, e = conn.Exec(ctx, `SELECT * FROM platform.layer_catalogue`)
			conn.Close(ctx)
			if e == nil {
				t.Fatal("cross-domain catalogue leak", role)
			}
		}
	})
	t.Run("DistributedWorkerClaimCancelRecoveryAndRecipePins", func(t *testing.T) {
		nativeWorkerDispatch(t, ctx, s, pool, a, p, next, create)
	})
	if os.Getenv("MAPS_CATALOGUE_ENGINE_FIXTURE") == "owned-disposable" {
		t.Run("ActualNativeEngineDispatchAndCompletedRetry", func(t *testing.T) { nativeEngineDispatch(t, ctx, s, pool, a, next, create) })
	}
	t.Run("JobQuotaAndCandidateSafePreservation", func(t *testing.T) {
		var existing int
		if e = admin.QueryRow(ctx, `SELECT count(*) FROM platform.catalogue_jobs WHERE state<>'complete'`).Scan(&existing); e != nil {
			t.Fatal(e)
		}
		for n := existing; n < 32; n++ {
			c := create(fmt.Sprintf("quota-%02d", n))
			if _, e = s.Enqueue(ctx, a, next(), c.CandidateID, "build", 1); e != nil {
				t.Fatal("within quota", n, e)
			}
		}
		c := create("over-quota")
		before := counts()
		if _, e = s.Enqueue(ctx, a, next(), c.CandidateID, "build", 1); !errors.Is(e, ErrQuota) {
			t.Fatal(e)
		}
		if before != counts() || active().Bundle == nil {
			t.Fatal("quota changed active")
		}
	})
	t.Run("DurableSeedAndCurrentHashes", func(t *testing.T) {
		r := admit(create("restart-seed"))
		k := "catalogue-durable-publish"
		v := active()
		if _, e = s.Switch(ctx, p, k, r.CandidateID, v.ActiveRevision, false); e != nil {
			t.Fatal(e)
		}
		if scalar(`SELECT count(*)::text FROM platform.catalogue_events e LEFT JOIN platform.catalogue_outbox o ON o.event_id=e.id WHERE o.event_id IS NULL`) != "0" {
			t.Fatal("event without outbox")
		}
		t.Log("active", active().SHA256, "events", scalar(`SELECT count(*)::text FROM platform.catalogue_events`))
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("pool leak")
		}
	})
}
func TestNativeCatalogueRecovery(t *testing.T) {
	requireOwned(t)
	ctx, c := context.WithTimeout(context.Background(), 15*time.Second)
	defer c()
	pool, e := pgxpool.New(ctx, dsn(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	s := Store{DB: pool}
	v, e := s.Public(ctx)
	if e != nil || v.Bundle == nil || v.Bundle.Sources[0].Release != "restart-seed" {
		t.Fatal("restart active", e)
	}
	a := principal{"author", time.Now().Add(time.Hour), true}
	p := principal{"publisher", a.expires, true}
	if os.Getenv("MAPS_CATALOGUE_ENGINE_FIXTURE") == "owned-disposable" {
		nativeEngineWorkerRecovery(t, ctx, s, pool, a)
	}

	// Locate through the bounded authorised inventory rather than resurrecting a
	// process-local object. Native IDs and bytes remain database-owned.
	items, e := s.Candidates(ctx, p, "", 20)
	if e != nil || len(items) == 0 {
		t.Fatal(e)
	}
	jobs, e := s.ReviewQueue(ctx, p, "", 20)
	if e != nil || len(jobs) != 20 {
		t.Fatal("restart review queue", e)
	}
	var jobState string
	if e = pool.QueryRow(ctx, `SELECT state FROM platform.catalogue_jobs WHERE state='cancelled' LIMIT 1`).Scan(&jobState); e != nil {
		t.Fatal("cancelled job lost")
	}
	var events, outbox int
	if e = pool.QueryRow(ctx, `SELECT (SELECT count(*) FROM platform.catalogue_events),(SELECT count(*) FROM platform.catalogue_outbox)`).Scan(&events, &outbox); e != nil || events != outbox {
		t.Fatal("restart audit")
	}
	t.Log("restart bundle", v.SHA256, "events", events, "reviews", len(jobs))
}
