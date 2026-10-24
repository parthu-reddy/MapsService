//go:build integration

package areas

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"math"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
)

const revisionShape = `{"type":"MultiPolygon","coordinates":[[[[76,11],[77,11],[77,12],[76,12],[76,11]],[[76.2,11.2],[76.4,11.2],[76.4,11.4],[76.2,11.4],[76.2,11.2]]],[[[79,12],[79.01,12],[79.01,12.01],[79,12.01],[79,12]]]]}`
const revisionBody = `{"name":"Owned area ಕನ್ನಡ é","address":{"formatted":null,"street":"=1+1"},"attributes":{"zero":0,"false":false,"null":null,"decimal":0.12345678901234567890123456789,"__proto__":"<script>"},"geometry":` + revisionShape + `}`

func revisionDSN(t *testing.T, name string) string {
	t.Helper()
	b, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal("private DSN missing")
	}
	return strings.TrimSpace(string(b))
}
func revisionDoc(t *testing.T, body string) Document {
	t.Helper()
	d, e := Decode(strings.NewReader(body))
	if e != nil {
		t.Fatal(e)
	}
	return d
}

func TestNativeAreaRevisions(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/arearevisions/probe.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 110*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, revisionDSN(t, "operator"))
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
	authorityConfig, e := pgxpool.ParseConfig(revisionDSN(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	authorityConfig.MaxConns = 4
	pool, e := pgxpool.NewWithConfig(ctx, authorityConfig)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	vc, e := pgxpool.ParseConfig(revisionDSN(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	vc.MaxConns = 2
	validationPool, e := pgxpool.NewWithConfig(ctx, vc)
	if e != nil {
		t.Fatal(e)
	}
	defer validationPool.Close()
	const release = "91000000-0000-4000-8000-000000000001"
	exec(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,'92000000-0000-4000-8000-000000000001',false,false)`, release)
	exec(`INSERT INTO spatial.postal_sources VALUES($1,'coverage','owned-revision-coverage',repeat('b',64))`, release)
	exec(`INSERT INTO spatial.postal_coverage VALUES($1,'revision','product_supported',public.ST_Multi(public.ST_MakeEnvelope(75,10,80,15,4326)))`, release)
	v, e := NewCandidateValidator(ctx, validationPool, release)
	if e != nil {
		t.Fatal(e)
	}
	a := fixtureIdentity{"A", time.Now().Add(time.Hour)}
	b := fixtureIdentity{"B", a.expires}
	viewer := fixtureIdentity{"viewer", a.expires}
	authority := access.Store{DB: pool}
	repo := Repository{authority, v}
	doc := revisionDoc(t, revisionBody)
	var first access.Receipt
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM spatial.resource_authorities)||'|'||(SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)||'|'||(SELECT count(*) FROM spatial.mutation_receipts)`)
	}
	t.Run("CanonicalSaveSnapshotMetricsAndAtomicEffects", func(t *testing.T) {
		first, e = repo.Create(ctx, a, "revision-create-key-0001", doc)
		if e != nil {
			t.Fatal(e)
		}
		x, e := repo.Get(ctx, a, first.ResourceID)
		if e != nil || x.Revision != 1 || x.Lifecycle != "active" || x.Summary == nil || x.Summary.Parts != 2 || x.Summary.Holes != 1 {
			t.Fatal(x, e)
		}
		if scalar(`SELECT (public.ST_AsEWKB(canonical,'NDR')=public.ST_AsEWKB(public.ST_ForcePolygonCCW(public.ST_SetSRID(public.ST_GeomFromGeoJSON($2::text),4326)),'NDR'))::text FROM spatial.area_revisions WHERE area_id=$1`, first.ResourceID, revisionShape) != "true" {
			t.Fatal("canonical coordinate oracle")
		}
		h := sha256.Sum256(x.Document)
		if x.DocumentSHA256 != hex.EncodeToString(h[:]) || !bytes.Contains(x.Document, []byte("0.12345678901234567890123456789")) {
			t.Fatal("precision/metadata lost")
		}
		if scalar(`SELECT count(*)::text FROM spatial.permission_events e JOIN spatial.mutation_outbox o ON o.event_id=e.id JOIN spatial.mutation_receipts m ON m.event_id=e.id WHERE e.resource_id=$1`, first.ResourceID) != "1" {
			t.Fatal("not atomic")
		}
		if scalar(`SELECT visibility||'|'||publication FROM spatial.resource_authorities WHERE id=$1`, first.ResourceID) != "private|draft" {
			t.Fatal("not private")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("LostReceiptReplayBodyConflictOperationAndActorScopes", func(t *testing.T) {
		// Discarded return models an unknown outcome at the domain boundary;
		// this does not claim a rendered network-loss journey.
		prior := counts()
		withoutValidator := Repository{Authority: authority}
		r, e := withoutValidator.Create(ctx, a, "revision-create-key-0001", doc)
		if e != nil || r != first || counts() != prior {
			t.Fatal("durable replay", r, e)
		}
		_, e = repo.Create(ctx, a, "revision-create-key-0001", revisionDoc(t, strings.Replace(revisionBody, "Owned area", "Changed area", 1)))
		requireGeometryError(t, e, 409, "IDEMPOTENCY_CONFLICT")
		other, e := repo.Create(ctx, b, "revision-create-key-0001", doc)
		if e != nil || other.ResourceID == first.ResourceID {
			t.Fatal("actor scope", e)
		}
		for _, p := range []access.Identity{nil, viewer, fixtureIdentity{"A", time.Now().Add(-time.Second)}} {
			if _, e = repo.Create(ctx, p, "revision-create-key-0001", doc); e == nil {
				t.Fatal("untrusted replay")
			}
		}
	})
	t.Run("MissingStaleETagAndExplicitTypedReplacement", func(t *testing.T) {
		before := counts()
		_, e := repo.Replace(ctx, a, first.ResourceID, 0, "missing-match-key-0001", doc)
		requireGeometryError(t, e, 428, "PRECONDITION_REQUIRED")
		_, e = repo.Replace(ctx, a, first.ResourceID, 42, "stale-match-key-00001", doc)
		requireGeometryError(t, e, 412, "STALE_REVISION")
		if counts() != before {
			t.Fatal("failed write committed")
		}
		changed := revisionDoc(t, strings.Replace(revisionBody, `"null":null,`, "", 1))
		r, e := repo.Replace(ctx, a, first.ResourceID, 1, "revision-create-key-0001", changed)
		if e != nil || r.Revision != 2 {
			t.Fatal(r, e)
		}
		x, e := repo.Get(ctx, a, first.ResourceID)
		if e != nil || bytes.Contains(x.Document, []byte(`"null":null`)) {
			t.Fatal("explicit removal", e)
		}
		old, e := repo.GetRevision(ctx, a, first.ResourceID, 1)
		if e != nil || !bytes.Contains(old.Document, []byte(`"null":null`)) {
			t.Fatal("history altered", e)
		}
		prior := counts()
		again, e := repo.Replace(ctx, a, first.ResourceID, 1, "revision-create-key-0001", changed)
		if e != nil || again != r || counts() != prior {
			t.Fatal("stale successful replay", e)
		}
	})
	t.Run("ConcurrentDifferentEditsOneCommit", func(t *testing.T) {
		start := make(chan struct{})
		var wg sync.WaitGroup
		out := make(chan error, 2)
		for _, name := range []string{"red", "blue"} {
			wg.Add(1)
			go func(name string) {
				defer wg.Done()
				<-start
				_, e := repo.Replace(ctx, a, first.ResourceID, 2, "concurrent-edit-key-"+name, revisionDoc(t, strings.Replace(revisionBody, "Owned area", name, 1)))
				out <- e
			}(name)
		}
		close(start)
		wg.Wait()
		close(out)
		success, stale := 0, 0
		for e := range out {
			if e == nil {
				success++
			} else {
				requireGeometryError(t, e, 412, "STALE_REVISION")
				stale++
			}
		}
		if success != 1 || stale != 1 {
			t.Fatal(success, stale)
		}
		if scalar(`SELECT count(*)::text FROM spatial.area_revisions WHERE area_id=$1`, first.ResourceID) != "3" {
			t.Fatal("duplicate/lost revision")
		}
	})
	t.Run("ArchiveRestoreHistoryAndCurrentDiscovery", func(t *testing.T) {
		r, e := repo.Archive(ctx, a, first.ResourceID, 3, "revision-create-key-0001")
		if e != nil || r.Revision != 4 {
			t.Fatal(r, e)
		}
		list, e := repo.List(ctx, a, "", 50)
		if e != nil {
			t.Fatal(e)
		}
		for _, x := range list.Items {
			if x.ID == first.ResourceID {
				t.Fatal("archived discovered")
			}
		}
		_, e = repo.Replace(ctx, a, first.ResourceID, 4, "archived-replace-key-1", doc)
		requireGeometryError(t, e, 409, "AREA_ARCHIVED")
		h, e := repo.History(ctx, a, first.ResourceID, 0, 2)
		if e != nil || len(h.Items) != 2 || h.NextBefore != 3 {
			t.Fatal(h, e)
		}
		next, e := repo.History(ctx, a, first.ResourceID, h.NextBefore, 2)
		if e != nil || len(next.Items) != 2 || next.Items[0].Revision != 2 {
			t.Fatal(next, e)
		}
		if _, e = repo.Restore(ctx, b, first.ResourceID, 4, "denied-restore-key-01"); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("foreign restore", e)
		}
		r, e = repo.Restore(ctx, a, first.ResourceID, 4, "revision-create-key-0001")
		if e != nil || r.Revision != 5 {
			t.Fatal(r, e)
		}
		_, e = repo.Archive(ctx, a, first.ResourceID, 4, "stale-archive-key-001")
		requireGeometryError(t, e, 412, "STALE_REVISION")
		current, _ := repo.Get(ctx, a, first.ResourceID)
		old, _ := repo.GetRevision(ctx, a, first.ResourceID, 3)
		if !bytes.Equal(current.Document, old.Document) || *current.Summary != *old.Summary {
			t.Fatal("restore shape changed")
		}
	})
	t.Run("CoversBoundaryHoleInteriorIslandAndAmbiguousMatches", func(t *testing.T) {
		// Three same-owner overlaps, plus a foreign containing area and all W01
		// unvalidated drafts. Only permitted validated active shapes may match.
		for _, key := range []string{"point-overlap-key-0001", "point-overlap-key-0002"} {
			if _, e := repo.Create(ctx, a, key, doc); e != nil {
				t.Fatal(e)
			}
		}
		for _, tc := range []struct {
			lon, lat float64
			want     int
		}{{76, 11.5, 3}, {76.2, 11.3, 3}, {76.3, 11.3, 0}, {76.7, 11.7, 3}, {79.005, 12.005, 3}, {78, 11.5, 0}} {
			page, e := repo.AtPoint(ctx, a, tc.lon, tc.lat, "", 50)
			if e != nil || len(page.Items) != tc.want {
				t.Fatalf("%v: %v %v", tc, page, e)
			}
			anon, e := repo.AtPoint(ctx, nil, tc.lon, tc.lat, "", 50)
			if e != nil || len(anon.Items) != 0 {
				t.Fatal("anonymous leak", e)
			}
		}
		seen := map[string]bool{}
		after := ""
		for i := 0; i < 4; i++ {
			page, e := repo.AtPoint(ctx, a, 76, 11.5, after, 1)
			if e != nil {
				t.Fatal(e)
			}
			for _, x := range page.Items {
				if seen[x.ID] {
					t.Fatal("duplicate page")
				}
				seen[x.ID] = true
			}
			after = page.NextAfter
			if after == "" {
				break
			}
		}
		if len(seen) != 3 {
			t.Fatal("lost visible matches", seen)
		}
		if _, e := repo.AtPoint(ctx, a, math.NaN(), 11, "", 1); e == nil {
			t.Fatal("nonfinite accepted")
		}
	})
	t.Run("CurrentGrantsControlHistoryExportAndReplay", func(t *testing.T) {
		if e := authority.Grant(ctx, a, first.ResourceID, 5, "urn:owned-area-fixture", "B", []string{"read", "edit", "export"}); e != nil {
			t.Fatal(e)
		}
		if _, e = repo.History(ctx, b, first.ResourceID, 0, 50); e != nil {
			t.Fatal(e)
		}
		raw, e := repo.Export(ctx, b, first.ResourceID)
		if e != nil {
			t.Fatal(e)
		}
		imported, e := DecodeImport(bytes.NewReader(raw))
		if e != nil {
			t.Fatal(e)
		}
		copy, e := repo.Create(ctx, b, "canonical-import-key-01", imported)
		if e != nil {
			t.Fatal(e)
		}
		original, _ := repo.Get(ctx, a, first.ResourceID)
		copied, _ := repo.Get(ctx, b, copy.ResourceID)
		if !bytes.Equal(original.Document, copied.Document) || original.Summary.ShapeSHA256 != copied.Summary.ShapeSHA256 {
			t.Fatal("export/import precision loss")
		}
		if e = authority.Revoke(ctx, a, first.ResourceID, 5, "urn:owned-area-fixture", "B"); e != nil {
			t.Fatal(e)
		}
		if _, e = repo.GetRevision(ctx, b, first.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("history leak", e)
		}
		if _, e = repo.Export(ctx, b, first.ResourceID); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("export leak", e)
		}
		exec(`UPDATE spatial.actor_authorities SET active=false WHERE subject='A'`)
		if _, e = repo.Create(ctx, a, "revision-create-key-0001", doc); e == nil {
			t.Fatal("inactive replay")
		}
		exec(`UPDATE spatial.actor_authorities SET active=true WHERE subject='A'`)
	})
	t.Run("ValidationFailureCancelledWriteAndRollback", func(t *testing.T) {
		before := counts()
		bad := revisionDoc(t, strings.Replace(revisionBody, revisionShape, `{"type":"Polygon","coordinates":[[[81,11],[82,11],[82,12],[81,11]]]}`, 1))
		_, e := repo.Replace(ctx, a, first.ResourceID, 5, "outside-update-key-01", bad)
		requireGeometryError(t, e, 422, "OUT_OF_COVERAGE")
		_, e = (Repository{Authority: authority}).Replace(ctx, a, first.ResourceID, 5, "missing-validator-001", doc)
		requireGeometryError(t, e, 503, "VALIDATION_UNAVAILABLE")
		cancelled, stop := context.WithCancel(ctx)
		stop()
		if _, e = repo.Replace(cancelled, a, first.ResourceID, 5, "cancelled-update-0001", doc); e == nil {
			t.Fatal("cancelled write committed")
		}
		if counts() != before {
			t.Fatal("failed save partial effects")
		}
		// A real row lock forces timeout. No validation or write can outlive it.
		tx, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = tx.Exec(ctx, `SELECT FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, first.ResourceID); e != nil {
			t.Fatal(e)
		}
		short, stop := context.WithTimeout(ctx, 50*time.Millisecond)
		_, e = repo.Replace(short, a, first.ResourceID, 5, "locked-update-key-01", doc)
		stop()
		_ = tx.Rollback(ctx)
		if e == nil || counts() != before {
			t.Fatal("timeout partial effects", e)
		}
	})
	t.Run("RevocationSerializesBeforeAndAfterSaveAndReplay", func(t *testing.T) {
		fresh, e := repo.Create(ctx, a, "revocation-order-create", doc)
		if e != nil {
			t.Fatal(e)
		}
		if e = authority.Grant(ctx, a, fresh.ResourceID, 1, "urn:owned-area-fixture", "B", []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
		// Revoke wins the resource lock, then a blocked save resumes under the
		// newly committed grant state. Neither payload nor receipt may escape.
		tx, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer tx.Rollback(context.Background())
		if _, e = tx.Exec(ctx, `SELECT FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, fresh.ResourceID); e != nil {
			t.Fatal(e)
		}
		done := make(chan error, 1)
		go func() { _, e := repo.Replace(ctx, b, fresh.ResourceID, 1, "revoke-wins-save-key1", doc); done <- e }()
		deadline := time.Now().Add(time.Second)
		for scalar(`SELECT count(*)::text FROM pg_stat_activity WHERE wait_event_type='Lock' AND query LIKE 'SELECT id::text,kind,%'`) == "0" && time.Now().Before(deadline) {
			time.Sleep(time.Millisecond)
		}
		if scalar(`SELECT count(*)::text FROM pg_stat_activity WHERE wait_event_type='Lock' AND query LIKE 'SELECT id::text,kind,%'`) == "0" {
			_ = tx.Rollback(ctx)
			<-done
			t.Fatal("save lock barrier missing")
		}
		if _, e = tx.Exec(ctx, `DELETE FROM spatial.resource_grants WHERE resource_id=$1 AND subject='B'`, fresh.ResourceID); e != nil {
			t.Fatal(e)
		}
		if _, e = tx.Exec(ctx, `UPDATE spatial.resource_authorities SET epoch=epoch+1 WHERE id=$1`, fresh.ResourceID); e != nil {
			t.Fatal(e)
		}
		if e = tx.Commit(ctx); e != nil {
			t.Fatal(e)
		}
		if e = <-done; !errors.Is(e, access.ErrNotFound) {
			t.Fatal("revoked pending save", e)
		}
		if scalar(`SELECT count(*)::text FROM spatial.area_revisions WHERE area_id=$1`, fresh.ResourceID) != "1" {
			t.Fatal("revoked save mutated")
		}
		if e = authority.Grant(ctx, a, fresh.ResourceID, 1, "urn:owned-area-fixture", "B", []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
		// Save wins the resource lock and is held at real validator capacity.
		one, e := validationPool.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		two, e := validationPool.Acquire(ctx)
		if e != nil {
			one.Release()
			t.Fatal(e)
		}
		go func() { _, e := repo.Replace(ctx, b, fresh.ResourceID, 1, "save-wins-revoke-key1", doc); done <- e }()
		deadline = time.Now().Add(time.Second)
		for len(v.slots) != 1 && time.Now().Before(deadline) {
			time.Sleep(time.Millisecond)
		}
		if len(v.slots) != 1 {
			one.Release()
			two.Release()
			<-done
			t.Fatal("validation barrier missing")
		}
		revoked := make(chan error, 1)
		go func() { revoked <- authority.Revoke(ctx, a, fresh.ResourceID, 2, "urn:owned-area-fixture", "B") }()
		one.Release()
		two.Release()
		if e = <-done; e != nil {
			t.Fatal("first save", e)
		}
		if e = <-revoked; e != nil {
			t.Fatal("serialized revoke", e)
		}
		before := counts()
		_, e = repo.Replace(ctx, b, fresh.ResourceID, 1, "save-wins-revoke-key1", doc)
		if !errors.Is(e, access.ErrNotFound) || counts() != before {
			t.Fatal("revoked receipt replay", e)
		}
	})
	t.Run("ImmutableSQLHeadsOriginalDraftsAndRoleIsolation", func(t *testing.T) {
		for _, sql := range []string{`UPDATE spatial.area_revisions SET document='{}' WHERE area_id=$1`, `DELETE FROM spatial.area_revisions WHERE area_id=$1`, `UPDATE spatial.area_records SET current_revision=1 WHERE id=$1`} {
			if _, e = pool.Exec(ctx, sql, first.ResourceID); e == nil {
				t.Fatal("mutable snapshot/incoherent head")
			}
		}
		if _, e = pool.Exec(ctx, `UPDATE spatial.resource_authorities SET publication='published',visibility='public' WHERE id=$1`, first.ResourceID); e == nil {
			t.Fatal("publication activated")
		}
		if scalar(`SELECT count(*)::text FROM spatial.area_revisions WHERE geometry_state='unvalidated' AND canonical IS NOT NULL`) != "0" {
			t.Fatal("old draft elevated")
		}
		for _, name := range []string{"routing", "martin"} {
			c, e := pgx.Connect(ctx, revisionDSN(t, name))
			if e != nil {
				t.Fatal(e)
			}
			if _, e = c.Exec(ctx, `SELECT canonical_document FROM spatial.area_revisions`); e == nil {
				t.Fatal("private role leak")
			}
			c.Close(ctx)
		}
	})
	t.Run("OriginalDraftLifecycleNeverBecomesValidated", func(t *testing.T) {
		draft, e := (Store{authority}).CreateDraft(ctx, a, "draft-lifecycle-key-01", doc)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = repo.Archive(ctx, a, draft.ResourceID, 1, "draft-archive-key-0001"); e != nil {
			t.Fatal(e)
		}
		if _, e = repo.Restore(ctx, a, draft.ResourceID, 2, "draft-restore-key-0001"); e != nil {
			t.Fatal(e)
		}
		x, e := repo.Get(ctx, a, draft.ResourceID)
		if e != nil || x.Revision != 3 || x.Lifecycle != "draft" || x.Summary != nil {
			t.Fatal("draft elevated", x, e)
		}
		page, e := repo.List(ctx, a, "", 50)
		if e != nil {
			t.Fatal(e)
		}
		for _, x := range page.Items {
			if x.ID == draft.ResourceID {
				t.Fatal("unvalidated discovery")
			}
		}
	})
	t.Run("DurableRecoverySeedAndPoolRelease", func(t *testing.T) {
		if _, e = repo.Create(ctx, a, "restart-recovery-key-01", doc); e != nil {
			t.Fatal(e)
		}
		if validationPool.Stat().AcquiredConns() != 0 || pool.Stat().AcquiredConns() != 0 {
			t.Fatal("database lease leaked")
		}
		if scalar(`SELECT count(*)::text FROM pg_stat_activity WHERE state='idle in transaction'`) != "0" {
			t.Fatal("transaction leaked")
		}
	})
}

// Called in a new process after the actual owned database stop/start, using no
// validator: acknowledged canonical bytes/history and old receipts must survive.
func TestNativeAreaRevisionRecovery(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/arearevisions/probe.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	pool, e := pgxpool.New(ctx, revisionDSN(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	p := fixtureIdentity{"A", time.Now().Add(time.Hour)}
	repo := Repository{Authority: access.Store{DB: pool}}
	doc := revisionDoc(t, revisionBody)
	receipt, e := repo.Create(ctx, p, "restart-recovery-key-01", doc)
	if e != nil || receipt.Revision != 1 {
		t.Fatal(receipt, e)
	}
	x, e := repo.Get(ctx, p, receipt.ResourceID)
	if e != nil || x.Summary == nil || !bytes.Contains(x.Document, []byte("0.12345678901234567890123456789")) {
		t.Fatal(x, e)
	}
	var count int
	if pool.QueryRow(ctx, `SELECT count(*) FROM spatial.area_revisions WHERE area_id=$1`, receipt.ResourceID).Scan(&count) != nil || count != 1 {
		t.Fatal("restart duplicate")
	}
	h, e := repo.History(ctx, p, receipt.ResourceID, 0, 50)
	if e != nil || len(h.Items) != 1 {
		t.Fatal("restart history", e)
	}
}
