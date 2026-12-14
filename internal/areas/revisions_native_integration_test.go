//go:build integration

package areas

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"sync/atomic"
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

// Gate the response's authorized read independently of the preceding receipt
// lookup, and observe the HTTP header boundary without changing product code.
type savedResponseReadGate struct {
	Repository
	beforeRead func(context.Context) error
}

func (g savedResponseReadGate) GetSavedView(ctx context.Context, p access.Identity, id string) (SavedView, error) {
	if err := g.beforeRead(ctx); err != nil {
		return SavedView{}, err
	}
	return g.Repository.GetSavedView(ctx, p, id)
}

type savedResponseWriterGate struct {
	*httptest.ResponseRecorder
	writing chan<- int
	release <-chan struct{}
	ctx     context.Context
}

func (w savedResponseWriterGate) WriteHeader(status int) {
	w.writing <- status
	select {
	case <-w.release:
	case <-w.ctx.Done():
	}
	w.ResponseRecorder.WriteHeader(status)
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
	v, e := NewCandidateValidator(ctx, validationPool, release, "synthetic")
	if e != nil {
		t.Fatal(e)
	}
	a := fixtureIdentity{"A", time.Now().Add(time.Hour)}
	b := fixtureIdentity{"B", a.expires}
	viewer := fixtureIdentity{"viewer", a.expires}
	exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-area-fixture','coverage-publisher','publisher',true) ON CONFLICT (issuer,subject) DO NOTHING`)
	authority := access.Store{DB: pool}
	repo := Repository{Authority: authority, Validator: v}
	doc := revisionDoc(t, revisionBody)
	var first access.Receipt
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM spatial.resource_authorities)||'|'||(SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)||'|'||(SELECT count(*) FROM spatial.mutation_receipts)`)
	}
	t.Run("CompressedIngressAndDirectServiceBeforeIdentitySQL", func(t *testing.T) {
		testCompressedNative(t, ctx, admin, pool, validationPool, repo)
	})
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
		beforeConflict, err := repo.Get(ctx, a, first.ResourceID)
		if err != nil {
			t.Fatal(err)
		}
		withoutValidator := Repository{Authority: authority}
		r, e := withoutValidator.Create(ctx, a, "revision-create-key-0001", doc)
		if e != nil || r != first || counts() != prior {
			t.Fatal("durable replay", r, e)
		}
		_, e = repo.Create(ctx, a, "revision-create-key-0001", revisionDoc(t, strings.Replace(revisionBody, "Owned area", "Changed area", 1)))
		requireGeometryError(t, e, 409, "IDEMPOTENCY_CONFLICT")
		unchanged, err := repo.Get(ctx, a, first.ResourceID)
		if err != nil || unchanged.Revision != 1 || !bytes.Equal(unchanged.Document, beforeConflict.Document) || counts() != prior {
			t.Fatal("body conflict changed original durable state", err)
		}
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

		beforeSnapshot, err := repo.Get(ctx, a, first.ResourceID)
		if err != nil {
			t.Fatal(err)
		}
		var diagnostics bytes.Buffer
		handler := server.HandlerWithTelemetry("spatial", ReplacementHandler(repo, func(*http.Request) access.Identity { return a }), nil, httpapi.NewTelemetry("spatial", &diagnostics))
		request := httptest.NewRequest("PATCH", "/api/v1/areas/"+first.ResourceID, bytes.NewReader(doc.JSON()))
		request.Header.Set("Content-Type", "application/json")
		request.Header.Set("Idempotency-Key", "http-missing-match-key-01")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		var envelope httpapi.ErrorEnvelope
		if response.Code != 428 || json.Unmarshal(response.Body.Bytes(), &envelope) != nil || envelope.Error.Code != "PRECONDITION_REQUIRED" || envelope.Error.RequestID == "" {
			t.Fatal("PATCH precondition", response.Code, response.Body.String())
		}
		afterSnapshot, err := repo.Get(ctx, a, first.ResourceID)
		if err != nil || afterSnapshot.Revision != beforeSnapshot.Revision || !bytes.Equal(afterSnapshot.Document, beforeSnapshot.Document) || counts() != before {
			t.Fatal("PATCH without precondition changed state", err)
		}
		retained, _ := json.Marshal(map[string]any{"method": "PATCH", "status": response.Code, "error": envelope, "before_revision": beforeSnapshot.Revision, "after_revision": afterSnapshot.Revision, "document_sha256": afterSnapshot.DocumentSHA256, "counts_unchanged": true})
		if err = os.WriteFile("/results/patch-precondition.json", retained, 0600); err != nil {
			t.Fatal(err)
		}
		_, e := repo.Replace(ctx, a, first.ResourceID, 0, "missing-match-key-0001", doc)
		requireGeometryError(t, e, 428, "PRECONDITION_REQUIRED")
		_, e = repo.Replace(ctx, a, first.ResourceID, 42, "stale-match-key-00001", doc)
		requireGeometryError(t, e, 412, "STALE_REVISION")
		if counts() != before {
			t.Fatal("failed write committed")
		}
		changed := revisionDoc(t, strings.Replace(revisionBody, `"null":null,`, "", 1))

		update := httptest.NewRequest("PATCH", "/api/v1/areas/"+first.ResourceID, bytes.NewReader(changed.JSON()))
		update.Header.Set("Content-Type", "application/json")
		update.Header.Set("If-Match", beforeSnapshot.ETag())
		update.Header.Set("Idempotency-Key", "revision-create-key-0001")
		ack := httptest.NewRecorder()
		handler.ServeHTTP(ack, update)
		var r access.Receipt
		if ack.Code != 200 || json.Unmarshal(ack.Body.Bytes(), &r) != nil {
			t.Fatal("current PATCH", ack.Code, ack.Body.String())
		}
		e = nil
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

		barrier := make(chan struct{})
		restored := make(chan access.Receipt, 1)
		failures := make(chan error, 2)
		var group sync.WaitGroup
		group.Add(2)
		go func() {
			defer group.Done()
			<-barrier
			x, err := repo.Restore(ctx, a, first.ResourceID, 4, "revision-create-key-0001")
			restored <- x
			failures <- err
		}()
		go func() {
			defer group.Done()
			<-barrier
			_, err := repo.Replace(ctx, a, first.ResourceID, 3, "stale-before-restore-001", doc)
			if issue, ok := err.(*Issue); ok && issue.Status == 412 {
				failures <- nil
				return
			}
			failures <- fmt.Errorf("stale restore competitor: %v", err)
		}()
		close(barrier)
		group.Wait()
		close(failures)
		for err := range failures {
			if err != nil {
				t.Fatal(err)
			}
		}
		r = <-restored
		if r.Revision != 5 || scalar(`SELECT count(*)::text FROM spatial.area_revisions WHERE area_id=$1`, first.ResourceID) != "5" {
			t.Fatal("restore race changed history", r)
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
			// Exercise the actual areas/at-point transport against the same
			// independently authored outer/hole/island/overlap oracle.
			h := server.Handler("spatial", ReadHandler(repo, func(*http.Request) access.Identity { return a }))
			w := httptest.NewRecorder()
			h.ServeHTTP(w, httptest.NewRequest("GET", fmt.Sprintf("/api/v1/areas/at-point?lon=%g&lat=%g", tc.lon, tc.lat), nil))
			var httpPage AreaPage
			if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &httpPage) != nil || len(httpPage.Items) != tc.want || w.Header().Get("X-Request-ID") == "" || w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatal("actual point HTTP", tc, w.Code, w.Body.String())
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
		// Public area publication remains unavailable under the existing SQL
		// guard. Test only admitted private/granted reads; never bypass that gate
		// to manufacture the public/private-overlap scenario precondition.
		responses := []map[string]any{}
		for _, actor := range []struct {
			name     string
			identity access.Identity
			expected int
		}{{"anonymous", nil, 0}, {"B", b, 1}, {"A", a, 3}} {
			h := server.Handler("spatial", ReadHandler(repo, func(*http.Request) access.Identity { return actor.identity }))
			w := httptest.NewRecorder()
			r := httptest.NewRequest("GET", "/api/v1/areas/at-point?lon=76.7&lat=11.7", nil)
			r.Header.Set("X-User-ID", "A")
			h.ServeHTTP(w, r)
			var page AreaPage
			if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &page) != nil || len(page.Items) != actor.expected {
				t.Fatal("actor point HTTP", actor.name, w.Code, w.Body.String())
			}
			for _, item := range page.Items {
				if actor.name != "A" && seen[item.ID] {
					t.Fatal("private containing A identity leaked", actor.name)
				}
			}
			if bytes.Contains(w.Body.Bytes(), []byte("0.12345678901234567890123456789")) {
				t.Fatal("point summary leaked document")
			}
			responses = append(responses, map[string]any{"actor": actor.name, "status": w.Code, "body": json.RawMessage(w.Body.Bytes()), "request_id": w.Header().Get("X-Request-ID")})
		}
		raw, _ := json.MarshalIndent(responses, "", "  ")
		if err := os.WriteFile("/results/area-point-http.json", raw, 0600); err != nil {
			t.Fatal(err)
		}
		t.Log("Actualareas/at-point HTTP covers outer/hole boundaries,island and3ambiguousoverlaps; A3/B1/anonymous0 permittedcontainingrecords; private document/names/geometry absent fromsummaries. Publicarea fixture remains blocked by existing publication SQL guard.")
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
		if _, e = repo.Get(ctx, b, first.ResourceID); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("revoked full geometry read", e)
		}
		if _, e = repo.History(ctx, b, first.ResourceID, 0, 20); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("revoked history list", e)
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
		initial, err := repo.Get(ctx, a, first.ResourceID)
		if err != nil {
			t.Fatal(err)
		}
		tx, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer tx.Rollback(context.Background())
		if _, e = tx.Exec(ctx, `SELECT FROM spatial.resource_authorities WHERE id=$1 FOR UPDATE`, first.ResourceID); e != nil {
			t.Fatal(e)
		}
		short, stop := context.WithTimeout(ctx, 50*time.Millisecond)

		var diagnostics bytes.Buffer
		handler := server.HandlerWithTelemetry("spatial", ReplacementHandler(repo, func(*http.Request) access.Identity { return a }), nil, httpapi.NewTelemetry("spatial", &diagnostics))
		request := httptest.NewRequest("PUT", "/api/v1/areas/"+first.ResourceID, bytes.NewReader(doc.JSON())).WithContext(short)
		request.Header.Set("Content-Type", "application/json")
		request.Header.Set("If-Match", initial.ETag())
		request.Header.Set("Idempotency-Key", "locked-update-http-001")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		var envelope httpapi.ErrorEnvelope
		if response.Code != 504 || json.Unmarshal(response.Body.Bytes(), &envelope) != nil || envelope.Error.Code != "AREA_TIMEOUT" || envelope.Error.RequestID == "" {
			t.Fatal("typed lock timeout", response.Code, response.Body.String())
		}
		if !strings.Contains(diagnostics.String(), `"stage":"area_revision_write"`) || strings.Contains(diagnostics.String(), first.ResourceID) || strings.Contains(diagnostics.String(), "coordinates") {
			t.Fatal("unsafe or absent timeout diagnostic")
		}
		e = short.Err()
		stop()
		_ = tx.Rollback(ctx)
		if e == nil || counts() != before {
			t.Fatal("timeout partial effects", e)
		}
		current, err := repo.Get(ctx, a, first.ResourceID)
		if err != nil || current.Revision != initial.Revision || current.Lifecycle != "active" || !bytes.Equal(current.Document, initial.Document) || current.DocumentSHA256 != initial.DocumentSHA256 {
			t.Fatal("timeout changed current canonical overlay", err)
		}
		retained, _ := json.Marshal(map[string]any{"method": "PUT", "status": response.Code, "error": envelope, "before_revision": initial.Revision, "after_revision": current.Revision, "document_sha256": current.DocumentSHA256, "counts_unchanged": true, "diagnostics": diagnostics.String()})
		if err = os.WriteFile("/results/row-lock-timeout.json", retained, 0600); err != nil {
			t.Fatal(err)
		}
	})
	t.Run("SavedCoverageCorpusAtomicRejectionAndOrientation", func(t *testing.T) {
		var fixture struct {
			Coverage []struct {
				ID       string          `json:"id"`
				Purpose  string          `json:"purpose"`
				Geometry json.RawMessage `json:"geometry"`
			} `json:"coverage"`
			Cases []struct {
				ID       string          `json:"id"`
				Geometry json.RawMessage `json:"geometry"`
				Code     string          `json:"code"`
				Status   int             `json:"status"`
				Area     float64         `json:"area_m2"`
			} `json:"cases"`
		}
		raw, e := os.ReadFile("/fixtures/geometry.json")
		if e != nil || json.Unmarshal(raw, &fixture) != nil {
			t.Fatal("independent corpus unavailable", e)
		}
		const release = "93000000-0000-4000-8000-000000000001"
		exec(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,'94000000-0000-4000-8000-000000000001',false,false)`, release)
		exec(`INSERT INTO spatial.postal_sources VALUES($1,'coverage','saved-independent-corpus',repeat('c',64))`, release)
		for _, c := range fixture.Coverage {
			exec(`INSERT INTO spatial.postal_coverage VALUES($1,$2,$3,public.ST_Multi(public.ST_GeomFromGeoJSON($4::text)))`, release, c.ID, c.Purpose, string(c.Geometry))
		}
		validator, e := NewCandidateValidator(ctx, validationPool, release, "synthetic")
		if e != nil {
			t.Fatal(e)
		}
		candidate := Repository{Authority: authority, Validator: validator}
		for _, who := range []struct{ subject, role string }{{"A", "editor"}, {"B", "editor"}, {"coverage-publisher", "publisher"}} {
			exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-area-fixture',$1,$2,true) ON CONFLICT (issuer,subject) DO NOTHING`, who.subject, who.role)
		}
		if scalar(`SELECT count(*)::text FROM spatial.actor_authorities WHERE issuer='urn:owned-area-fixture' AND subject IN ('A','B','coverage-publisher') AND approved`) != "3" {
			t.Fatal("required fixture actors missing")
		}
		document := func(geometry []byte) Document {
			return revisionDoc(t, `{"name":"Independent saved corpus","attributes":{},"geometry":`+string(geometry)+`}`)
		}
		var saved Snapshot
		valid, rejected := 0, 0
		for _, c := range fixture.Cases {
			before := counts()
			receipt, e := candidate.Create(ctx, a, "saved-corpus-"+c.ID, document(c.Geometry))
			if c.Code != "" {
				requireGeometryError(t, e, c.Status, c.Code)
				if c.ID == "bowtie" {
					var issue *GeometryIssue
					if !errors.As(e, &issue) || issue.Field != "geometry" || issue.Reason == "" || issue.Location == nil {
						t.Fatal("missing self-intersection diagnostic")
					}
				}
				if counts() != before {
					t.Fatal("rejected save changed canonical/audit state", c.ID)
				}
				if _, e = candidate.Replace(ctx, a, first.ResourceID, 5, "saved-corpus-replace-"+c.ID, document(c.Geometry)); e == nil {
					t.Fatal("invalid replacement accepted", c.ID)
				}
				prior, e := repo.Get(ctx, a, first.ResourceID)
				if e != nil || prior.Revision != 5 || counts() != before {
					t.Fatal("rejected replacement changed prior head", c.ID, e)
				}
				rejected++
				continue
			}
			if e != nil {
				t.Fatal(c.ID, e)
			}
			current, e := candidate.Get(ctx, a, receipt.ResourceID)
			if e != nil || current.Summary == nil || math.Abs(current.Summary.AreaM2-c.Area) > math.Max(.002, c.Area*1e-9) {
				t.Fatal("saved independent area oracle", c.ID, e)
			}
			var equal bool
			if e = admin.QueryRow(ctx, `SELECT public.ST_Equals(canonical,public.ST_GeomFromGeoJSON($2::text)) FROM spatial.area_revisions WHERE area_id=$1 AND revision=1`, receipt.ResourceID, string(c.Geometry)).Scan(&equal); e != nil || !equal {
				t.Fatal("save clipped/changed intended geometry", c.ID, e)
			}
			if c.ID == "hole_precision_12" {
				saved = current
			}
			valid++
		}
		if valid != 8 || rejected != 10 {
			t.Fatal("corpus inventory incomplete", valid, rejected)
		}
		// Persist opposite ring orientation through a new revision; closure,
		// membership and canonical shape/area remain exactly the same.
		var envelope map[string]json.RawMessage
		if e = json.Unmarshal(saved.Document, &envelope); e != nil {
			t.Fatal(e)
		}
		var geometry struct {
			Type        string        `json:"type"`
			Coordinates [][][]float64 `json:"coordinates"`
		}
		if e = json.Unmarshal(envelope["geometry"], &geometry); e != nil {
			t.Fatal(e)
		}
		for _, ring := range geometry.Coordinates {
			for i, j := 0, len(ring)-1; i < j; i, j = i+1, j-1 {
				ring[i], ring[j] = ring[j], ring[i]
			}
		}
		reversed, e := json.Marshal(geometry)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = candidate.Replace(ctx, a, saved.ID, 1, "saved-orientation-reverse", document(reversed)); e != nil {
			t.Fatal(e)
		}
		again, e := candidate.Get(ctx, a, saved.ID)
		if e != nil || again.Summary.ShapeSHA256 != saved.Summary.ShapeSHA256 || again.Summary.AreaM2 != saved.Summary.AreaM2 || again.Summary.Holes != saved.Summary.Holes {
			t.Fatal("saved orientation changed shape", e)
		}
		for _, shape := range []string{`{"type":"Polygon","coordinates":[]}`, `{"type":"Polygon","coordinates":[[[181,11],[76,11],[76,12],[181,11]]]}`, `{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12]]]}`} {
			before := counts()
			_, e = candidate.Create(ctx, a, fmt.Sprintf("saved-invalid-shape-%d", len(shape)), document([]byte(shape)))
			requireGeometryError(t, e, 422, "INVALID_GEOMETRY")
			if counts() != before {
				t.Fatal("invalid shape committed")
			}
		}
		metadataRaw := `{"name":"ಬೆಂಗಳೂರು é 👋","address":{"formatted":"12, 市場","street":"Inspection Street","country_iso":"IN"},"category":"ecology","attributes":{"null":null,"empty":"","empty_array":[],"empty_object":{},"false":false,"zero":0,"number":1.25,"date":"2026-10-27","list":[1,true,null],"nested":{"inspection":"tree"},"ಕನ್ನಡ":"é 👋","é":1,"é":2},"geometry":{"type":"Polygon","coordinates":[[[76.5,11.5],[76.6,11.5],[76.6,11.6],[76.5,11.6],[76.5,11.5]]]}}`
		metadataDoc := revisionDoc(t, metadataRaw)
		created, e := candidate.Create(ctx, a, "saved-corpus-metadata-create", metadataDoc)
		if e != nil {
			t.Fatal(e)
		}
		current, e := candidate.Get(ctx, a, created.ResourceID)
		if e != nil || !bytes.Equal(current.Document, metadataDoc.JSON()) {
			t.Fatal("metadata create/reload changed", e)
		}
		if scalar(`SELECT owner_subject||'|'||visibility||'|'||publication FROM spatial.resource_authorities WHERE id=$1`, created.ResourceID) != "A|private|draft" {
			t.Fatal("metadata ownership/default changed")
		}
		for _, other := range []access.Identity{nil, b} {
			if _, e = candidate.Get(ctx, other, created.ResourceID); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("metadata private read disclosed", e)
			}
		}
		var body map[string]json.RawMessage
		var attrs map[string]json.RawMessage
		if json.Unmarshal(current.Document, &body) != nil || json.Unmarshal(body["attributes"], &attrs) != nil {
			t.Fatal("canonical metadata shape")
		}
		if _, present := attrs["missing"]; present {
			t.Fatal("absent field invented")
		}
		for key, want := range map[string]string{"null": "null", "empty": `""`, "empty_array": "[]", "empty_object": "{}", "false": "false", "zero": "0", "é": "1", "é": "2"} {
			if string(attrs[key]) != want {
				t.Fatal("typed presence/Unicode changed", key)
			}
		}
		// Full canonical replacement is the explicit set/remove operation; null
		// remains a value until that exact key is deliberately omitted.
		delete(attrs, "null")
		attrs["novel_field_without_migration"] = json.RawMessage(`{"ecology":"canopy"}`)
		body["attributes"], e = json.Marshal(attrs)
		if e != nil {
			t.Fatal(e)
		}
		changedRaw, e := json.Marshal(body)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = candidate.Replace(ctx, a, created.ResourceID, 1, "saved-corpus-metadata-replace", revisionDoc(t, string(changedRaw))); e != nil {
			t.Fatal(e)
		}
		exported, e := candidate.Export(ctx, a, created.ResourceID)
		if e != nil {
			t.Fatal(e)
		}
		imported, e := DecodeImport(bytes.NewReader(exported))
		if e != nil {
			t.Fatal(e)
		}
		current, e = candidate.Get(ctx, a, created.ResourceID)
		if e != nil || !bytes.Equal(current.Document, imported.JSON()) {
			t.Fatal("canonical metadata export changed", e)
		}
		if bytes.Contains(current.Document, []byte(`"null":null`)) || !bytes.Contains(current.Document, []byte(`"novel_field_without_migration"`)) || !bytes.Contains(current.Document, []byte("ಬೆಂಗಳೂರು é 👋")) {
			t.Fatal("explicit removal/new field/Unicode changed")
		}
		old, e := candidate.GetRevision(ctx, a, created.ResourceID, 1)
		if e != nil || !bytes.Contains(old.Document, []byte(`"null":null`)) {
			t.Fatal("prior null history changed", e)
		}
		// Explicit set-null and each selected key removal keep every other
		// supported value byte-identical and preserve the prior revision.
		attrs["null"] = json.RawMessage("null")
		keys := []string{"null", "empty", "empty_array", "empty_object", "false", "zero"}
		expectedRevision := int64(2)
		for step := -1; step < len(keys); step++ {
			prior := current
			if step >= 0 {
				delete(attrs, keys[step])
			}
			body["attributes"], e = json.Marshal(attrs)
			if e != nil {
				t.Fatal(e)
			}
			raw, e := json.Marshal(body)
			if e != nil {
				t.Fatal(e)
			}
			d := revisionDoc(t, string(raw))
			_, e = candidate.Replace(ctx, a, created.ResourceID, expectedRevision, fmt.Sprintf("saved-presence-explicit-step-%02d", step+1), d)
			if e != nil {
				t.Fatal(e)
			}
			expectedRevision++
			current, e = candidate.Get(ctx, a, created.ResourceID)
			if e != nil || current.Revision != expectedRevision || !bytes.Equal(current.Document, d.JSON()) {
				t.Fatal("typed set/remove changed unrelated values", e)
			}
			history, e := candidate.GetRevision(ctx, a, created.ResourceID, expectedRevision-1)
			if e != nil || !bytes.Equal(history.Document, prior.Document) {
				t.Fatal("set/remove rewrote history", e)
			}
		}
		exported, e = candidate.Export(ctx, a, created.ResourceID)
		if e != nil {
			t.Fatal(e)
		}
		imported, e = DecodeImport(bytes.NewReader(exported))
		if e != nil || !bytes.Equal(imported.JSON(), current.Document) {
			t.Fatal("set/remove export changed", e)
		}
		for _, raw := range []string{strings.Replace(metadataRaw, `"zero":0`, `"zero":0,"zero":1`, 1), strings.Replace(metadataRaw, `"formatted":"12, 市場"`, `"formatted":"a","formatted":"b"`, 1)} {
			before := counts()
			_, e := Decode(strings.NewReader(raw))
			var issue *Issue
			if !errors.As(e, &issue) || issue.Status != 400 || issue.Code != "DUPLICATE_KEY" || counts() != before {
				t.Fatal("duplicate parser mutated/accepted", e)
			}
		}
		for _, shape := range []string{`{"type":"LineString","coordinates":[[76,11],[77,12]]}`, `{"type":"Polygon","coordinates":[[[NaN,11],[77,11],[77,12],[NaN,11]]]}`, `{"type":"Polygon","coordinates":[[[Infinity,11],[77,11],[77,12],[Infinity,11]]]}`} {
			before := counts()
			_, e := Decode(strings.NewReader(`{"name":"Invalid raw","attributes":{},"geometry":` + shape + `}`))
			var issue *Issue
			if !errors.As(e, &issue) || issue.Status != 400 || issue.Code != "MALFORMED_REQUEST" || counts() != before {
				t.Fatal("raw malformed geometry changed/accepted", e)
			}
		}
		t.Log("saved_metadata_presence_unicode_explicit_removal_new_field_and_private_isolation=passed")
		t.Logf("saved_coverage_corpus valid=%d rejected=%d full_shape_metric_and_atomic_non_effects=passed", valid, rejected)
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
	t.Run("SavedResponsesSerializeAuthorizationBeforeFirstByte", func(t *testing.T) {
		const issuer = "urn:owned-area-fixture"
		const canary = "private-response-canary"
		payload := strings.Replace(revisionBody, "Owned area", canary, 1)
		fresh, err := repo.Create(ctx, a, "response-barrier-create-001", doc)
		if err != nil {
			t.Fatal(err)
		}
		id := fresh.ResourceID
		grant := func(revision int64) {
			t.Helper()
			if err := authority.Grant(ctx, a, id, revision, issuer, "B", []string{"read", "edit"}); err != nil {
				t.Fatal(err)
			}
		}
		revoke := func() {
			t.Helper()
			if err := authority.Revoke(ctx, a, id, 2, issuer, "B"); err != nil {
				t.Fatal(err)
			}
		}
		epoch := func() string {
			return scalar(`SELECT epoch::text FROM spatial.resource_authorities WHERE id=$1`, id)
		}
		const key = "response-barrier-replay-001"
		mainHandler := repo.SavedHandler(func(*http.Request) access.Identity { return b })
		request := func(ctx context.Context, method, area string) *http.Request {
			body := ""
			if method == http.MethodPut {
				body = payload
			}
			r := savedHTTPRequest(method, "/api/v1/areas/"+area, body).WithContext(ctx)
			r.Header.Set("Idempotency-Key", key)
			r.Header.Set("If-Match", `"area:`+area+`:1"`)
			return r
		}
		unknown := httptest.NewRecorder()
		mainHandler.ServeHTTP(unknown, request(ctx, http.MethodGet, "ffffffff-ffff-4fff-8fff-ffffffffffff"))
		if unknown.Code != http.StatusNotFound {
			t.Fatal("unknown area did not return 404", unknown.Code)
		}
		// A blind edit grant cannot satisfy a write that returns a document.
		// Preserve distinct low-level grants and refuse before revision or receipt effects.
		if err := authority.Grant(ctx, a, id, 1, issuer, "B", []string{"edit"}); err != nil {
			t.Fatal(err)
		}
		blindEdit := httptest.NewRecorder()
		mainHandler.ServeHTTP(blindEdit, request(ctx, http.MethodPut, id))
		if blindEdit.Code != unknown.Code || blindEdit.Body.String() != unknown.Body.String() ||
			scalar(`SELECT count(*)::text FROM spatial.area_revisions WHERE area_id=$1`, id) != "1" ||
			scalar(`SELECT count(*)::text FROM spatial.permission_events WHERE resource_id=$1 AND operation='edit'`, id) != "0" {
			t.Fatal("a blind edit must be non-disclosing and leave the original revision and audit unchanged", blindEdit.Code)
		}
		grant(1)
		if _, err = repo.Replace(ctx, b, id, 1, key, revisionDoc(t, payload)); err != nil {
			t.Fatal(err)
		}
		for _, method := range []string{http.MethodGet, http.MethodPut} {
			t.Run(method, func(t *testing.T) {
				run, cancel := context.WithTimeout(ctx, 5*time.Second)
				defer cancel()
				checking, releaseRead := make(chan struct{}), make(chan struct{})
				transportRepo := repo
				transportRepo.requireReadableMutation = true
				gated := savedResponseReadGate{transportRepo, func(ctx context.Context) error {
					close(checking)
					select {
					case <-releaseRead:
						return nil
					case <-ctx.Done():
						return ctx.Err()
					}
				}}
				pending, denied := make(chan struct{}), httptest.NewRecorder()
				go func() {
					defer close(pending)
					SavedHandler(gated, func(*http.Request) access.Identity { return b }).ServeHTTP(denied, request(run, method, id))
				}()
				select {
				case <-checking:
				case <-pending:
					t.Fatal("request returned before the response read barrier")
				case <-run.Done():
					t.Fatal("response read barrier timed out")
				}
				before := epoch()
				revoke()
				if before == epoch() {
					t.Fatal("revoke did not advance the authority epoch")
				}
				close(releaseRead)
				<-pending
				if denied.Code != unknown.Code || denied.Body.String() != unknown.Body.String() || denied.Header().Get("ETag") != "" {
					t.Fatal("a revoke before response authorization was distinguishable from an unknown ID", denied.Code)
				}

				grant(2)
				writing, releaseWrite := make(chan int, 1), make(chan struct{})
				sent, response := make(chan struct{}), httptest.NewRecorder()
				go func() {
					defer close(sent)
					mainHandler.ServeHTTP(savedResponseWriterGate{response, writing, releaseWrite, run}, request(run, method, id))
				}()
				select {
				case status := <-writing:
					if status != http.StatusOK {
						t.Fatal("protected snapshot was not authorized before revoke", status)
					}
				case <-run.Done():
					t.Fatal("first-byte barrier timed out")
				}
				before = epoch()
				revoke()
				if before == epoch() {
					t.Fatal("revoke did not advance the epoch while the response was held")
				}
				close(releaseWrite)
				<-sent
				if response.Code != http.StatusOK || !strings.Contains(response.Body.String(), canary) {
					t.Fatal("authorized response lost its captured snapshot", response.Code)
				}
				following := httptest.NewRecorder()
				mainHandler.ServeHTTP(following, request(run, method, id))
				if following.Code != unknown.Code || following.Body.String() != unknown.Body.String() || following.Header().Get("ETag") != "" {
					t.Fatal("new request after revoke disclosed the protected snapshot", following.Code)
				}
				grant(2)
			})
		}
		if scalar(`SELECT count(*)::text FROM spatial.area_revisions WHERE area_id=$1`, id) != "2" ||
			scalar(`SELECT count(*)::text FROM spatial.permission_events WHERE resource_id=$1 AND operation='edit'`, id) != "1" {
			t.Fatal("response replays created an extra edit")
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

	t.Run("InertMetadataDoesNotFetchURLsOrChangeAccess", func(t *testing.T) {
		var calls atomic.Int32
		canary := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { calls.Add(1); w.WriteHeader(204) }))
		defer canary.Close()
		doc := revisionDoc(t, fmt.Sprintf(`{"name":"Inert literal","address":{"formatted":"<img src=x onerror=alert(1)>"},"attributes":{"__proto__":{"polluted":"inert"},"constructor":{"prototype":{"polluted":"inert"}},"url":%q,"formula":"=HYPERLINK(https://unowned.invalid)","scheme":"javascript:alert(1)"},"geometry":%s}`, canary.URL, revisionShape))
		created, err := repo.Create(ctx, a, "inert-area-url-key-001", doc)
		if err != nil {
			t.Fatal(err)
		}
		x, err := repo.Get(ctx, a, created.ResourceID)
		if err != nil {
			t.Fatal(err)
		}
		raw, err := repo.Export(ctx, a, created.ResourceID)
		if err != nil || !bytes.Contains(raw, []byte(canary.URL)) || !bytes.Contains(raw, []byte("javascript:alert(1)")) || calls.Load() != 0 {
			t.Fatal("URL executed or literal changed", err, calls.Load())
		}
		if _, err = repo.Get(ctx, b, created.ResourceID); !errors.Is(err, access.ErrNotFound) {
			t.Fatal("literal changed access", err)
		}
		if _, err = repo.Get(ctx, nil, created.ResourceID); !errors.Is(err, access.ErrNotFound) {
			t.Fatal("anonymous literal leak", err)
		}
		observation, _ := json.Marshal(map[string]any{"canonical_document_sha256": x.DocumentSHA256, "outbound_canary_requests": calls.Load(), "private_denials": 2, "format": "maps-area-v1 JSON only"})
		if err = os.WriteFile("/results/inert-literals.json", observation, 0600); err != nil {
			t.Fatal(err)
		}
	})

	t.Run("ProductSavedTransportUsesCurrentNativeDomainAuthority", func(t *testing.T) {
		principal := fixtureIdentity{"saved-http-contract", time.Now().Add(time.Hour)}
		exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-area-fixture','saved-http-contract','editor',true)`)
		handler := repo.SavedHandler(func(*http.Request) access.Identity { return principal })
		call := func(method, path, body string) *httptest.ResponseRecorder {
			r := httptest.NewRequest(method, path, strings.NewReader(body))
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("Idempotency-Key", "native-http-contract-key-0001")
			w := httptest.NewRecorder()
			handler.ServeHTTP(w, r)
			return w
		}
		created := call("POST", "/api/v1/areas", revisionBody)
		var saved struct {
			SavedView
			CommittedRevision int64 `json:"committed_revision"`
		}
		if created.Code != 200 || json.Unmarshal(created.Body.Bytes(), &saved) != nil || saved.CommittedRevision != 1 || saved.Summary == nil || !strings.Contains(saved.DocumentJSON, "0.12345678901234567890123456789") {
			t.Fatal("native saved wire/commit mismatch", created.Code)
		}
		replay := call("POST", "/api/v1/areas", revisionBody)
		var same SavedView
		if replay.Code != 200 || json.Unmarshal(replay.Body.Bytes(), &same) != nil || same.ID != saved.ID || same.DocumentSHA256 != saved.DocumentSHA256 {
			t.Fatal("native transport replay changed the committed area", replay.Code)
		}
		exec(`UPDATE spatial.actor_authorities SET active=false WHERE issuer='urn:owned-area-fixture' AND subject='saved-http-contract'`)
		denied := call("GET", "/api/v1/areas/"+saved.ID, "")
		if denied.Code != 404 || strings.Contains(denied.Body.String(), "0.12345678901234567890123456789") {
			t.Fatal("inactive owner obtained saved area", denied.Code)
		}
		exec(`UPDATE spatial.actor_authorities SET active=true WHERE issuer='urn:owned-area-fixture' AND subject='saved-http-contract'`)
		restored := call("GET", "/api/v1/areas/"+saved.ID, "")
		if restored.Code != 200 || restored.Header().Get("ETag") != saved.ETag {
			t.Fatal("current domain restoration failed", restored.Code)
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
