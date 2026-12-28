//go:build integration

package metadata

import (
	"bytes"
	"context"
	"errors"
	"fmt"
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

type fixtureIdentity struct {
	subject string
	expires time.Time
}

// retryNow retries a failed event on the next Dispatch call (zero backoff).
var retryNow = access.DispatchPolicy{MaxAttempts: 100}

func (p fixtureIdentity) Authority() (string, string, bool, time.Time) {
	return "urn:owned-metadata-fixture", p.subject, true, p.expires
}

// Trusted fixed identities are domain integration fixtures, not a login or
// rendered editor journey. Only the owned disposable harness may run this.
func TestNativeMetadata(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/implementation/probe_metadata.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 110*time.Second)
	defer cancel()
	dsn := func(name string) string {
		t.Helper()
		b, e := os.ReadFile("/secrets/" + name + "_dsn")
		if e != nil {
			t.Fatal("private DSN missing")
		}
		return strings.TrimSpace(string(b))
	}
	admin, e := pgx.Connect(ctx, dsn("operator"))
	if e != nil {
		t.Fatal("fixture connection")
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
	if _, e = database.Fixtures(ctx, admin, true); e != nil {
		t.Fatal(e)
	}
	for _, name := range []string{"spatial", "routing", "martin"} {
		c, e := pgx.ParseConfig(dsn(name))
		if e != nil {
			t.Fatal("config")
		}
		var sql string
		if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password).Scan(&sql); e != nil {
			t.Fatal("login provisioning")
		}
		exec(sql)
		exec(`GRANT maps_` + name + ` TO ` + pgx.Identifier{c.User}.Sanitize())
	}
	pc, e := pgxpool.ParseConfig(dsn("spatial"))
	if e != nil {
		t.Fatal(e)
	}
	pc.MaxConns = 4
	pool, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	authority := access.Store{DB: pool}
	s := SpatialStore{authority}
	a := fixtureIdentity{"A", time.Now().Add(time.Hour)}
	b := fixtureIdentity{"B", a.expires}
	viewer := fixtureIdentity{"viewer", a.expires}
	for _, p := range []fixtureIdentity{a, b, viewer} {
		role := "editor"
		if p.subject == "viewer" {
			role = "viewer"
		}
		exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-metadata-fixture',$1,$2,true)`, p.subject, role)
	}
	// Actual native validation produces the area subject; no state injection is
	// described as a user journey. This disposable release is never activated.
	const release = "93000000-0000-4000-8000-000000000001"
	exec(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,'94000000-0000-4000-8000-000000000001',false,false)`, release)
	exec(`INSERT INTO spatial.postal_sources VALUES($1,'coverage','owned-metadata-coverage',repeat('b',64))`, release)
	exec(`INSERT INTO spatial.postal_coverage VALUES($1,'metadata','product_supported',public.ST_Multi(public.ST_MakeEnvelope(75,10,80,15,4326)))`, release)
	v, e := areas.NewCandidateValidator(ctx, pool, release, "synthetic")
	if e != nil {
		t.Fatal(e)
	}
	areaRepo := areas.Repository{Authority: authority, Validator: v}
	areaDoc, e := areas.Decode(strings.NewReader(`{"name":"Metadata subject","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`))
	if e != nil {
		t.Fatal(e)
	}
	area, e := areaRepo.Create(ctx, a, "metadata-area-subject-01", areaDoc)
	if e != nil {
		t.Fatal(e)
	}
	doc := func(attrs string, template string) Document {
		t.Helper()
		raw := strings.Replace(record(attrs), "00000000-0000-4000-8000-000000000101", area.ResourceID, 1)
		if template != "" {
			raw = strings.TrimSuffix(raw, "}") + `,"template":` + template + `}`
		}
		return mustRecord(t, raw)
	}
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM spatial.metadata_objects)||'|'||(SELECT count(*) FROM spatial.metadata_template_revisions)||'|'||(SELECT count(*) FROM spatial.metadata_record_revisions)||'|'||(SELECT count(*) FROM spatial.resource_authorities)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)||'|'||(SELECT count(*) FROM spatial.mutation_receipts)`)
	}
	var first, template access.Receipt
	free := doc(`{"n":null,"empty":"","false":false,"zero":0,"decimal":0.123456789012345678901,"é":1,"é":2,"ಕನ್ನಡ":"👋","__proto__":{"constructor":"<script>"},"url":"http://127.0.0.1/no-fetch","speed_override":900}`, "")
	t.Run("UntemplatedCanonicalAreaSubjectAndAtomicEffects", func(t *testing.T) {
		first, e = s.CreateAreaRecord(ctx, a, "metadata-free-record-01", free)
		if e != nil {
			t.Fatal(e)
		}
		x, e := s.ReadRecord(ctx, a, first.ResourceID)
		if e != nil || !bytes.Equal(x.Document.JSON(), free.JSON()) || x.AuthorSubject != "A" || x.RecordedAt == "" || x.Revision != 1 || x.Template != nil {
			t.Fatal("snapshot changed", e)
		}
		if scalar(`SELECT owner_subject||'|'||visibility||'|'||publication FROM spatial.resource_authorities WHERE id=$1`, first.ResourceID) != "A|private|draft" {
			t.Fatal("private ownership")
		}
		if scalar(`SELECT count(*)::text FROM spatial.permission_events e JOIN spatial.mutation_outbox o ON o.event_id=e.id JOIN spatial.mutation_receipts m ON m.event_id=e.id WHERE e.resource_id=$1`, first.ResourceID) != "1" {
			t.Fatal("non-atomic audit/outbox")
		}
		for key, want := range map[string]string{"n": "null", "empty": "string", "false": "boolean", "zero": "number"} {
			if scalar(`SELECT jsonb_typeof(document->'attributes'->$2) FROM spatial.metadata_record_revisions WHERE object_id=$1`, first.ResourceID, key) != want {
				t.Fatal("value changed", key)
			}
		}
		if scalar(`SELECT (document->'attributes' ? 'absent')::text FROM spatial.metadata_record_revisions WHERE object_id=$1`, first.ResourceID) != "false" {
			t.Fatal("absent materialized")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("TypedTemplateSnapshotAndPinnedEvolution", func(t *testing.T) {
		tmpl := mustTemplate(t, allFields)
		template, e = s.CreateTemplate(ctx, a, "metadata-template-key-01", tmpl)
		if e != nil {
			t.Fatal(e)
		}
		ref := fmt.Sprintf(`{"id":%q,"revision":1}`, template.ResourceID)
		typed := doc(allValues, ref)
		r, e := s.CreateAreaRecord(ctx, a, "metadata-typed-record-01", typed)
		if e != nil {
			t.Fatal(e)
		}
		changed := mustTemplate(t, strings.Replace(strings.Replace(strings.Replace(allFields, `"text":{"type":"text"}`, `"text":{"type":"text","label":"Renamed visible label"}`, 1), `"unit":"m"`, `"unit":"cm"`, 1), `["new","old"]`, `["changed"]`, 1))
		_, e = s.ReviseTemplate(ctx, a, template.ResourceID, "metadata-template-rev-02", 1, changed, false)
		if e != nil {
			t.Fatal(e)
		}
		x, e := s.ReadRecord(ctx, a, r.ResourceID)
		if e != nil || x.Template == nil || !bytes.Equal(x.Template.JSON(), tmpl.JSON()) || !bytes.Equal(x.Document.JSON(), typed.JSON()) {
			t.Fatal("history reinterpreted", e)
		}
		old, e := s.ReadTemplate(ctx, a, template.ResourceID, 1)
		if e != nil || !bytes.Equal(old.JSON(), tmpl.JSON()) {
			t.Fatal("template history changed", e)
		}
		// Old forms may explicitly pin v1 while the template is active.
		if _, e = s.CreateAreaRecord(ctx, a, "metadata-old-form-save-01", typed); e != nil {
			t.Fatal(e)
		}
		before := counts()
		bad := doc(allValues, fmt.Sprintf(`{"id":%q,"revision":2}`, template.ResourceID))
		_, e = s.CreateAreaRecord(ctx, a, "metadata-bad-enum-key-01", bad)
		requireIssue(t, e, 422, "TEMPLATE_MISMATCH")
		if counts() != before {
			t.Fatal("invalid type committed")
		}
	})
	t.Run("ConcurrentIdempotencyAndBodyActorOperationScopes", func(t *testing.T) {
		const n = 8
		start := make(chan struct{})
		errs := make(chan error, n)
		receipts := make(chan access.Receipt, n)
		var wg sync.WaitGroup
		for i := 0; i < n; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				<-start
				r, e := s.CreateAreaRecord(ctx, a, "metadata-concurrent-key-01", free)
				errs <- e
				receipts <- r
			}()
		}
		close(start)
		wg.Wait()
		close(errs)
		close(receipts)
		for e := range errs {
			if e != nil {
				t.Fatal(e)
			}
		}
		var id string
		for r := range receipts {
			if id != "" && id != r.ResourceID {
				t.Fatal("aliased retries")
			}
			id = r.ResourceID
		}
		if scalar(`SELECT count(*)::text FROM spatial.permission_events WHERE resource_id=$1`, id) != "1" {
			t.Fatal("duplicate event")
		}
		before := counts()
		_, e = s.CreateAreaRecord(ctx, a, "metadata-free-record-01", doc(`{"other":1}`, ""))
		if !errors.Is(e, access.ErrIdempotencyConflict) {
			t.Fatal("body conflict", e)
		}
		if counts() != before {
			t.Fatal("conflict committed")
		}
		if e = authority.Grant(ctx, a, area.ResourceID, 1, "urn:owned-metadata-fixture", "B", []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
		other, e := s.CreateAreaRecord(ctx, b, "metadata-free-record-01", free)
		if e != nil || other.ResourceID == first.ResourceID {
			t.Fatal("actor alias", e)
		}
		tr, e := s.CreateTemplate(ctx, a, "metadata-free-record-01", mustTemplate(t, allFields))
		if e != nil || tr.ResourceID == first.ResourceID {
			t.Fatal("operation alias", e)
		}
	})
	t.Run("TemplatePreconditionsConcurrencyAndRetirement", func(t *testing.T) {
		current, e := s.ReadTemplate(ctx, a, template.ResourceID, 2)
		if e != nil {
			t.Fatal(e)
		}
		before := counts()
		_, e = s.ReviseTemplate(ctx, a, template.ResourceID, "metadata-missing-match-01", 0, current, false)
		if !errors.Is(e, access.ErrPreconditionRequired) {
			t.Fatal(e)
		}
		_, e = s.ReviseTemplate(ctx, a, template.ResourceID, "metadata-stale-match-001", 1, current, false)
		if !errors.Is(e, access.ErrStale) {
			t.Fatal(e)
		}
		if counts() != before {
			t.Fatal("precondition failure committed")
		}
		issuer, subject, _, _ := b.Authority()
		if e := s.Authority.Grant(ctx, a, template.ResourceID, 2, issuer, subject, []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
		transport := func(actor fixtureIdentity, key, tag string) int {
			request := httptest.NewRequest("PUT", "/api/v1/metadata/templates/"+template.ResourceID, bytes.NewReader(current.JSON()))
			request.Header.Set("Content-Type", "application/json")
			request.Header.Set("Idempotency-Key", key)
			request.Header.Set("If-Match", tag)
			response := httptest.NewRecorder()
			Handler(s, func(*http.Request) access.Identity { return actor }).ServeHTTP(response, request)
			return response.Code
		}
		prior := counts()
		for i, tag := range []string{"", "null", ETag(template.ResourceID, 1)} {
			want := 412
			if i == 0 {
				want = 428
			}
			if got := transport(a, fmt.Sprintf("metadata-template-wire-invalid-%d", i), tag); got != want || counts() != prior {
				t.Fatal("template HTTP precondition/effects", got, want)
			}
		}
		start := make(chan struct{})
		result := make(chan error, 2)
		for index, key := range []string{"metadata-template-race-01", "metadata-template-race-02"} {
			actor := []fixtureIdentity{a, b}[index]

			go func(key string) {
				<-start
				code := transport(actor, key, ETag(template.ResourceID, 2))
				switch code {
				case 200:
					result <- nil
				case 412:
					result <- access.ErrStale
				default:
					result <- fmt.Errorf("unexpected template HTTP status %d", code)
				}
			}(key)
		}
		close(start)
		win, stale := 0, 0
		for i := 0; i < 2; i++ {
			e := <-result
			if e == nil {
				win++
			} else if errors.Is(e, access.ErrStale) {
				stale++
			} else {
				t.Fatal(e)
			}
		}
		if win != 1 || stale != 1 {
			t.Fatal("lost concurrency protection")
		}
		_, e = s.ReviseTemplate(ctx, a, template.ResourceID, "metadata-template-retire-01", 3, current, true)
		if e != nil {
			t.Fatal(e)
		}
		before = counts()
		_, e = s.CreateAreaRecord(ctx, a, "metadata-retired-form-001", doc(allValues, fmt.Sprintf(`{"id":%q,"revision":1}`, template.ResourceID)))
		requireIssue(t, e, 422, "TEMPLATE_RETIRED")
		if counts() != before {
			t.Fatal("retired save committed")
		}
		if _, e = s.ReadTemplate(ctx, a, template.ResourceID, 1); e != nil {
			t.Fatal("retirement erased history", e)
		}
	})
	t.Run("CurrentAuthoritySubjectGrantAndReplayDenials", func(t *testing.T) {
		before := counts()
		for _, p := range []access.Identity{nil, viewer, fixtureIdentity{"A", time.Now().Add(-time.Second)}} {
			if _, e = s.CreateAreaRecord(ctx, p, "metadata-free-record-01", free); e == nil {
				t.Fatal("unauthorized replay")
			}
			if _, e = s.ReadRecord(ctx, p, first.ResourceID); e == nil {
				t.Fatal("unauthorized read")
			}
		}
		if _, e = s.ReadRecord(ctx, b, first.ResourceID); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("other-owner read", e)
		}
		if counts() != before {
			t.Fatal("denial side effects")
		}
		exec(`UPDATE spatial.actor_authorities SET active=false WHERE issuer='urn:owned-metadata-fixture' AND subject='A'`)
		if _, e = s.CreateAreaRecord(ctx, a, "metadata-free-record-01", free); e == nil {
			t.Fatal("inactive replay")
		}
		if _, e = s.ReadRecord(ctx, a, first.ResourceID); e == nil {
			t.Fatal("inactive read")
		}
		exec(`UPDATE spatial.actor_authorities SET active=true WHERE issuer='urn:owned-metadata-fixture' AND subject='A'`)
		if e = authority.Revoke(ctx, a, area.ResourceID, 1, "urn:owned-metadata-fixture", "B"); e != nil {
			t.Fatal(e)
		}
		before = counts()
		if _, e = s.CreateAreaRecord(ctx, b, "metadata-revoked-subject-1", free); e == nil {
			t.Fatal("revoked subject write")
		}
		if counts() != before {
			t.Fatal("revoked side effect")
		}
	})
	t.Run("ImmutableSQLDomainIsolationAndHeadGuards", func(t *testing.T) {
		for _, sql := range []string{`UPDATE spatial.metadata_record_revisions SET document='{}'`, `DELETE FROM spatial.metadata_template_revisions`, `UPDATE spatial.metadata_objects SET current_revision=99 WHERE id='` + first.ResourceID + `'`, `UPDATE spatial.resource_authorities SET visibility='public',publication='published',revision=2 WHERE id='` + first.ResourceID + `'`} {
			if _, e = pool.Exec(ctx, sql); e == nil {
				t.Fatal("unsafe SQL permitted", sql)
			}
		}
		for _, role := range []string{"routing", "martin", "ingest"} {
			tx, e := admin.Begin(ctx)
			if e != nil {
				t.Fatal(e)
			}
			if _, e = tx.Exec(ctx, `SET LOCAL ROLE maps_`+role); e != nil {
				t.Fatal(e)
			}
			_, denied := tx.Exec(ctx, `SELECT * FROM spatial.metadata_record_revisions`)
			_ = tx.Rollback(ctx)
			if denied == nil {
				t.Fatal("foreign SQL access", role)
			}
		}
		if _, e = s.CreateAreaRecord(ctx, a, "metadata-routing-domain-1", mustRecord(t, strings.Replace(string(free.JSON()), "custom_area", "road_section", 1))); e == nil {
			t.Fatal("spatial accepted routing subject")
		}
		if _, e = s.ReadTemplate(ctx, a, first.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("record became template", e)
		}
		if _, e = s.ReadRecord(ctx, a, template.ResourceID); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("template became record", e)
		}
	})
	t.Run("RejectedInputsRollbackAndCancellation", func(t *testing.T) {
		before := counts()
		bad := mustRecord(t, strings.Replace(string(free.JSON()), `"subject_revision":"1"`, `"subject_revision":"99"`, 1))
		_, e = s.CreateAreaRecord(ctx, a, "metadata-missing-subject-1", bad)
		requireIssue(t, e, 422, "SUBJECT_REVISION_UNAVAILABLE")
		if counts() != before {
			t.Fatal("partial record")
		}
		if _, e = s.CreateAreaRecord(ctx, a, "metadata-zero-document-01", Document{}); e == nil {
			t.Fatal("zero document")
		}
		// Cancel a real SQL wait on the subject; actor/metadata work must roll back.
		block, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = block.Exec(ctx, `SELECT id FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, area.ResourceID); e != nil {
			t.Fatal(e)
		}
		short, stop := context.WithTimeout(ctx, 150*time.Millisecond)
		_, e = s.CreateAreaRecord(short, a, "metadata-cancel-sql-key-1", free)
		stop()
		_ = block.Rollback(ctx)
		if e == nil {
			t.Fatal("cancelled write succeeded")
		}
		if counts() != before {
			t.Fatal("cancelled partial record")
		}
		if _, e = s.CreateAreaRecord(ctx, a, "metadata-cancel-sql-key-1", free); e != nil {
			t.Fatal("retry recovery", e)
		}
	})
	t.Run("OutboxFailureDoesNotEraseAcknowledgedRecord", func(t *testing.T) {
		before := counts()
		out, e := authority.Dispatch(ctx, retryNow, 1, func(context.Context, pgx.Tx, access.Receipt) error { return fmt.Errorf("owned failed sink") })
		if e != nil || out != (access.Dispatched{Failed: 1}) {
			t.Fatal(out, e)
		}
		if counts() != before {
			t.Fatal("failed delivery erased effects")
		}
		r, e := s.CreateAreaRecord(ctx, a, "metadata-free-record-01", free)
		if e != nil || r != first {
			t.Fatal("acknowledged receipt lost", e)
		}
		if _, e = s.ReadRecord(ctx, a, first.ResourceID); e != nil {
			t.Fatal("acknowledged data lost", e)
		}
		// A real Dispatch worker loses acknowledgement after the subscriber's
		// effect. Event-ID deduplication must make the subsequent delivery inert.
		seen := map[string]bool{}
		var lost access.Receipt
		effects, deliveries := 0, 0
		sink := func(c context.Context, _ pgx.Tx, event access.Receipt) error {
			deliveries++
			if seen[event.EventID] {
				return nil
			}
			seen[event.EventID] = true
			if event.ResourceID == first.ResourceID {
				current, err := s.ReadRecord(c, a, event.ResourceID)
				if err != nil || !bytes.Equal(current.Document.JSON(), free.JSON()) {
					return access.ErrUnavailable
				}
				effects++
				if lost.EventID == "" {
					lost = event
					return access.ErrUnavailable
				}
			}
			return nil
		}
		if out, e = authority.Dispatch(ctx, retryNow, 100, sink); e != nil || out.Failed != 1 || lost.ResourceID != first.ResourceID || effects != 1 {
			t.Fatal("lost subscriber acknowledgement not observed", e)
		}
		if current, err := s.ReadRecord(ctx, a, first.ResourceID); err != nil || !bytes.Equal(current.Document.JSON(), free.JSON()) {
			t.Fatal("read-your-write lost during delivery lag", err)
		}
		if out, e = authority.Dispatch(ctx, retryNow, 100, sink); e != nil || out.Failed != 0 || out.Delivered < 1 {
			t.Fatal("outbox retry", out, e)
		}
		if out, err := authority.Dispatch(ctx, retryNow, 100, sink); err != nil || out != (access.Dispatched{}) {
			t.Fatal("duplicate worker retry", out, err)
		}
		if e = sink(ctx, nil, lost); e != nil || effects != 1 || counts() != before {
			t.Fatal("duplicate event repeated domain effect", e)
		}
		if scalar(`SELECT attempts::text||'/'||(delivered_at IS NOT NULL)::text FROM spatial.mutation_outbox WHERE event_id=$1`, lost.EventID) != "2/true" {
			t.Fatal("outbox delivery history missing")
		}
		if _, e = s.ReadRecord(ctx, nil, first.ResourceID); e == nil {
			t.Fatal("private outbox effect became public")
		}
		t.Logf("outbox lost_ack_event=%s retry_attempts=2 subscriber_effects=%d deliveries=%d backlog=0 acknowledged_private_record_retained=true", lost.EventID, effects, deliveries)
	})
	t.Run("DurableSeedAndPoolRelease", func(t *testing.T) {
		x, e := s.ReadRecord(ctx, a, first.ResourceID)
		if e != nil || !bytes.Equal(x.Document.JSON(), free.JSON()) {
			t.Fatal("seed changed", e)
		}
		exec(`UPDATE spatial.engineering_fixtures SET private_value=jsonb_build_object('metadata_record',$1::text,'metadata_sha256',$2::text,'area_id',$3::text) WHERE id='00000000-0000-4000-8000-000000000101'`, first.ResourceID, digest.Hex(free.JSON()), area.ResourceID)
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("connection leak")
		}
	})
	runLifecycle(t, ctx, s, admin, pool, a, b, free)
	t.Run("OutboxWorkerCrashReverseDeliveryAndCurrentWithdrawal", func(t *testing.T) {
		runOutboxCrash(t, ctx, s, admin, a, free)
	})
}

func TestNativeMetadataRecovery(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use probe_metadata.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	dsn, e := os.ReadFile("/secrets/spatial_dsn")
	if e != nil {
		t.Fatal("private DSN missing")
	}
	pool, e := pgxpool.New(ctx, strings.TrimSpace(string(dsn)))
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	var id, want, area string
	if e = pool.QueryRow(ctx, `SELECT private_value->>'metadata_record',private_value->>'metadata_sha256',private_value->>'area_id' FROM spatial.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000101'`).Scan(&id, &want, &area); e != nil {
		t.Fatal(e)
	}
	s := SpatialStore{access.Store{DB: pool}}
	p := fixtureIdentity{"A", time.Now().Add(time.Hour)}
	x, e := s.ReadRecord(ctx, p, id)
	if e != nil || digest.Hex(x.Document.JSON()) != want || x.Document.Subject().ID != area || !bytes.Contains(x.Document.JSON(), []byte("0.123456789012345678901")) {
		t.Fatal("restart changed acknowledged snapshot", e)
	}
	var lifecycleID string
	if e = pool.QueryRow(ctx, `SELECT private_value->>'lifecycle_record' FROM spatial.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000101'`).Scan(&lifecycleID); e != nil {
		t.Fatal(e)
	}
	head, e := s.GetRevision(ctx, p, lifecycleID, 0)
	if e != nil || head.Revision != 7 || head.Lifecycle != "draft" {
		t.Fatal("lifecycle restart", e)
	}
	past, e := s.GetRevision(ctx, p, lifecycleID, 3)
	if e != nil || past.Lifecycle != "published" || past.Reason != "Reviewed this complete record" {
		t.Fatal("immutable lifecycle history restart", e)
	}

	retry, e := s.CreateAreaRecord(ctx, p, "metadata-free-record-01", x.Document)
	if e != nil || retry.ResourceID != id || retry.Revision != 1 {
		t.Fatal("restart lost durable receipt", e)
	}
}
