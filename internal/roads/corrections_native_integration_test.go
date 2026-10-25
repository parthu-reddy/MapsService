//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
)

type headBarrier struct {
	pool            *pgxpool.Pool
	paused, release chan struct{}
	seen            atomic.Bool
}
type headBarrierTx struct {
	pgx.Tx
	barrier *headBarrier
}

func (b *headBarrier) Begin(ctx context.Context) (pgx.Tx, error) {
	tx, e := b.pool.Begin(ctx)
	if e != nil {
		return nil, e
	}
	return headBarrierTx{tx, b}, nil
}
func (t headBarrierTx) Query(ctx context.Context, sql string, args ...any) (pgx.Rows, error) {
	if strings.HasPrefix(sql, "SELECT v.record_id::text") && !t.barrier.seen.Swap(true) {
		close(t.barrier.paused)
		select {
		case <-t.barrier.release:
		case <-ctx.Done():
			return nil, ctx.Err()
		}
	}
	return t.Tx.Query(ctx, sql, args...)
}

func runCorrections(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, a, b fixtureIdentity) {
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
	s := NewStore(pool, nil)
	ra, e := s.CreateRoad(ctx, a, "correction-road-create-01", "Reviewed road")
	if e != nil {
		t.Fatal(e)
	}
	rb, e := s.CreateRoad(ctx, a, "correction-road-create-02", "Other road")
	if e != nil {
		t.Fatal(e)
	}
	cd := catalogFixture(ra.ResourceID, rb.ResourceID)
	cd.Graph = "corrections-G1"
	c := mustCatalog(t, cd)
	s = NewStore(pool, c)
	install := func(c *Catalog) {
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, c.doc.Graph, c.doc.Profile, c.hash, c.raw)
	}
	install(c)
	makeSection := func(key string, spans ...Span) access.Receipt {
		t.Helper()
		r, e := s.CreateSection(ctx, a, key, resolve(t, c, request(c, spans...)))
		if e != nil {
			t.Fatal(e)
		}
		return r
	}
	makeRecord := func(section string) metadata.Document {
		t.Helper()
		d, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"exact":0.123456789012345678901,"null":null,"unknown":"","avoid":true,"ಕನ್ನಡ":"é"},"sources":["owned fixture; not verified fact"]}`, section)))
		if e != nil {
			t.Fatal(e)
		}
		return d
	}
	put := func(section, key string) access.Receipt {
		t.Helper()
		r, e := s.PutMetadata(ctx, a, "", key, 0, makeRecord(section))
		if e != nil {
			t.Fatal(e)
		}
		r, e = s.PublishMetadata(ctx, a, r.ResourceID, key+"-pub", 1, true)
		if e != nil {
			t.Fatal(e)
		}
		return r
	}
	count := func() string {
		return scalar(`SELECT (SELECT count(*) FROM routing.road_section_revisions)||'|'||(SELECT count(*) FROM routing.road_rebinding_reviews)||'|'||(SELECT count(*) FROM routing.permission_events)||'|'||(SELECT count(*) FROM routing.mutation_receipts)||'|'||(SELECT count(*) FROM routing.mutation_outbox)`)
	}
	var accepted, imported string
	for _, kind := range []string{"split", "merge", "deleted", "realigned", "reused"} {
		t.Run("CorrectionReviewedGraph_"+kind, func(t *testing.T) {
			spans := []Span{{bigEdge, 0, FractionScale}}
			if kind == "merge" {
				spans = append(spans, Span{"3", 0, FractionScale})
			}
			section := makeSection("correction-section-"+kind, spans...)
			record := put(section.ResourceID, "correction-record-"+kind)
			d := catalogFixture(ra.ResourceID, rb.ResourceID)
			d.Graph = "corrections-G2-" + kind
			var candidate *Request
			var targetSpans []Span
			switch kind {
			case "split":
				d.Edges = []Edge{{ID: "10", Segment: "split-1", RoadID: ra.ResourceID, Forward: true, Carriageway: "east", Geometry: [2]Point{{77, 12}, {77.0005, 12}}, Nodes: [2]string{"n1", "mid"}}, {ID: "11", Segment: "split-2", RoadID: ra.ResourceID, Forward: true, Carriageway: "east", Geometry: [2]Point{{77.0005, 12}, {77.001, 12}}, Nodes: [2]string{"mid", "n2"}}}
				targetSpans = []Span{{"10", 0, FractionScale}, {"11", 0, FractionScale}}
			case "merge":
				d.Edges = []Edge{{ID: "20", Segment: "merged", RoadID: ra.ResourceID, Forward: true, Carriageway: "east", Geometry: [2]Point{{77, 12}, {77.002, 12}}, Nodes: [2]string{"n1", "n3"}}}
				targetSpans = []Span{{"20", 0, FractionScale}}
			case "deleted":
				d.Edges = d.Edges[4:5]
			case "realigned":
				d.Edges = d.Edges[:1]
				d.Edges[0].Geometry = [2]Point{{77, 12.001}, {77.001, 12.001}}
				targetSpans = []Span{{bigEdge, 0, FractionScale}}
			case "reused":
				d.Edges = d.Edges[:1]
				d.Edges[0].RoadID = rb.ResourceID
				targetSpans = []Span{{bigEdge, 0, FractionScale}}
			}
			c2 := mustCatalog(t, d)
			install(c2)
			s2 := NewStore(pool, c2)
			if kind != "deleted" {
				r := request(c2, targetSpans...)
				candidate = &r
			}
			before := count()
			if candidate != nil {
				if _, e := s2.ReviseSection(ctx, a, section.ResourceID, "correction-bypass-"+kind, 1, resolve(t, c2, *candidate)); e == nil {
					t.Fatal("unreviewed graph edit")
				}
			}
			if count() != before {
				t.Fatal("bypass mutated")
			}
			decision := "accept"
			if kind == "deleted" || kind == "realigned" || kind == "reused" {
				decision = "quarantine"
			}
			if kind == "realigned" || kind == "reused" {
				if _, e := s2.ReviewRebinding(ctx, a, section.ResourceID, "correction-refuse-"+kind, 1, "accept", "Cannot silently move", candidate); !errors.Is(e, ErrReview) {
					t.Fatal(e)
				}
			}
			r, e := s2.ReviewRebinding(ctx, a, section.ResourceID, "correction-review-"+kind, 1, decision, "Explicit graph change review", candidate)
			if e != nil {
				t.Fatal(e)
			}
			after := count()
			again, e := s2.ReviewRebinding(ctx, a, section.ResourceID, "correction-review-"+kind, 1, decision, "Explicit graph change review", candidate)
			if e != nil || again != r || count() != after {
				t.Fatal("review retry", e)
			}
			if _, e = s2.ReviewRebinding(ctx, a, section.ResourceID, "correction-review-"+kind, 1, decision, "Changed reason", candidate); !errors.Is(e, access.ErrIdempotencyConflict) {
				t.Fatal(e)
			}
			head, e := s2.ReadSection(ctx, a, section.ResourceID, 0)
			if e != nil || head.Revision != 2 || head.ID != section.ResourceID {
				t.Fatal(e)
			}
			old, e := s2.ReadSection(ctx, a, section.ResourceID, 1)
			if e != nil || old.Selection.Graph() != c.doc.Graph {
				t.Fatal("lost history", e)
			}
			page, e := s.Enrich(ctx, nil, path(c, spans...), time.Now(), "")
			if e != nil || len(page.Items) != 0 {
				t.Fatal("old projection survived head change", e)
			}
			if decision == "quarantine" {
				if head.Selection.State() != "review_required" {
					t.Fatal("not quarantined")
				}
				if _, e = s2.CorrectMetadataBinding(ctx, a, record.ResourceID, "correction-quarantine-"+kind, 2, 2, "Do not move ambiguous data"); !errors.Is(e, ErrReview) {
					t.Fatal(e)
				}
				return
			}
			page, e = s2.Enrich(ctx, nil, path(c2, targetSpans...), time.Now(), "")
			if e != nil || len(page.Items) != 0 {
				t.Fatal("implicit publication", e)
			}
			r, e = s2.CorrectMetadataBinding(ctx, a, record.ResourceID, "correction-metadata-"+kind, 2, 2, "Reviewed scope retained")
			if e != nil {
				t.Fatal(e)
			}
			page, e = s2.Enrich(ctx, nil, path(c2, targetSpans...), time.Now(), "")
			if e != nil || len(page.Items) != 0 {
				t.Fatal("draft leaked", e)
			}
			r, e = s2.PublishMetadata(ctx, a, record.ResourceID, "correction-republish-"+kind, r.Revision, true)
			if e != nil {
				t.Fatal(e)
			}
			page, e = s2.Enrich(ctx, nil, path(c2, targetSpans...), time.Now(), "")
			if e != nil || len(page.Items) != 1 || page.Items[0].ID != record.ResourceID {
				t.Fatal("reviewed projection absent", e)
			}
			if kind == "split" {
				accepted = section.ResourceID
				x, e := s2.ExportMetadata(ctx, a, record.ResourceID, "correction-import-key")
				if e != nil {
					t.Fatal(e)
				}
				imp, e := s2.ImportMetadata(ctx, a, bytes.NewReader(x.JSON()))
				if e != nil {
					t.Fatal(e)
				}
				imported = imp.ResourceID
				x2, e := s2.ExportMetadata(ctx, a, imp.ResourceID, "correction-import-key")
				if e != nil || !bytes.Equal(x.JSON(), x2.JSON()) {
					t.Fatal("transfer lost content/context", e)
				}
				if scalar(`SELECT visibility||'|'||publication FROM routing.resource_authorities WHERE id=$1`, imp.ResourceID) != "private|draft" {
					t.Fatal("import forged approval")
				}
			}
		})
	}
	if t.Failed() {
		return
	}
	t.Run("CorrectionTransferIdempotencyAuthorityAndMalformed", func(t *testing.T) {
		var raw []byte
		if e := pool.QueryRow(ctx, `SELECT c.canonical_document FROM routing.road_sections s JOIN routing.road_section_revisions v ON (v.section_id,v.revision)=(s.id,s.current_revision) JOIN routing.road_graph_catalogs c ON (c.graph_release,c.profile_release,c.catalog_sha256)=(v.graph_release,v.profile_release,v.catalog_sha256) WHERE s.id=$1`, accepted).Scan(&raw); e != nil {
			t.Fatal(e)
		}
		var d CatalogDocument
		json.Unmarshal(raw, &d)
		s2 := NewStore(pool, mustCatalog(t, d))
		x, e := s2.ExportMetadata(ctx, a, imported, "correction-import-key")
		if e != nil {
			t.Fatal(e)
		}
		before := count()
		r, e := s2.ImportMetadata(ctx, a, bytes.NewReader(x.JSON()))
		if e != nil || r.ResourceID != imported || before != count() {
			t.Fatal("duplicate import", e)
		}
		changed := bytes.Replace(x.JSON(), []byte(`"avoid":true`), []byte(`"avoid":false`), 1)
		if _, e = s2.ImportMetadata(ctx, a, bytes.NewReader(changed)); !errors.Is(e, access.ErrIdempotencyConflict) {
			t.Fatal("source-key conflict", e)
		}
		forgedCoordinate := bytes.Replace(x.JSON(), []byte(`[77,12]`), []byte(`[77.000000000000000001,12]`), 1)
		forgedCoordinate = bytes.Replace(forgedCoordinate, []byte(`"correction-import-key"`), []byte(`"forged-coordinate-key"`), 1)
		if bytes.Equal(forgedCoordinate, x.JSON()) {
			t.Fatal("coordinate fixture did not change")
		}
		if _, e = s2.ImportMetadata(ctx, a, bytes.NewReader(forgedCoordinate)); !errors.Is(e, ErrReview) {
			t.Fatal("lossy catalog comparison", e)
		}
		for _, raw := range [][]byte{bytes.Replace(x.JSON(), []byte(`"source_key":`), []byte(`"owner":"victim","source_key":`), 1), bytes.Replace(x.JSON(), []byte(`"source_key":`), []byte(`"approved":true,"source_key":`), 1), bytes.Replace(x.JSON(), []byte(`"schema_version":1,"source_key"`), []byte(`"schema_version":2,"source_key"`), 1)} {
			if _, e = s2.ImportMetadata(ctx, a, bytes.NewReader(raw)); e == nil {
				t.Fatal("forged envelope")
			}
		}
		if _, e = s2.ExportMetadata(ctx, b, imported, "denied-export"); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("private export leaked", e)
		}
		auth := access.NewRouting(pool)
		for _, id := range []string{ra.ResourceID, accepted, imported} {
			var revision int64
			if e := pool.QueryRow(ctx, `SELECT revision FROM routing.resource_authorities WHERE id=$1`, id).Scan(&revision); e != nil {
				t.Fatal(e)
			}
			if e := auth.Grant(ctx, a, id, revision, "urn:owned-road-fixture", "B", []string{"read", "export"}); e != nil {
				t.Fatal(e)
			}
		}
		if _, e = s2.ExportMetadata(ctx, b, imported, "allowed-export"); e != nil {
			t.Fatal(e)
		}
		if e := auth.Revoke(ctx, a, imported, 1, "urn:owned-road-fixture", "B"); e != nil {
			t.Fatal(e)
		}
		if _, e = s2.ExportMetadata(ctx, b, imported, "allowed-export"); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("revoked warmed export", e)
		}
		if _, e = s2.ImportMetadata(ctx, b, bytes.NewReader(x.JSON())); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("import without subject edit", e)
		}
		seed, _ := json.Marshal(map[string]string{"section": accepted, "record": imported})
		exec(`INSERT INTO routing.engineering_fixtures(id,source_kind,label,revision,geom,private_value) VALUES('00000000-0000-4000-8000-000000000122','synthetic','correction-restart',1,public.ST_GeomFromText('LINESTRING(77 12,77.001 12)',4326),$1::jsonb)`, string(seed))
	})
	t.Run("CorrectionReviewConcurrencyRollbackCancellationAndSQLIsolation", func(t *testing.T) {
		section := makeSection("correction-concurrent-section", Span{bigEdge, 0, FractionScale})
		d := catalogFixture(ra.ResourceID, rb.ResourceID)
		d.Graph = "correction-concurrent-G2"
		c2 := mustCatalog(t, d)
		install(c2)
		s2 := NewStore(pool, c2)
		req := request(c2, Span{bigEdge, 0, FractionScale})
		before := count()
		exec(`CREATE FUNCTION routing.reject_owned_review() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'owned review failure'; END $$; CREATE TRIGGER reject_owned_review BEFORE INSERT ON routing.road_rebinding_reviews FOR EACH ROW EXECUTE FUNCTION routing.reject_owned_review()`)
		if _, e = s2.ReviewRebinding(ctx, a, section.ResourceID, "correction-rollback-key-01", 1, "accept", "Inject failure", &req); e == nil {
			t.Fatal("injection missing")
		}
		exec(`DROP TRIGGER reject_owned_review ON routing.road_rebinding_reviews; DROP FUNCTION routing.reject_owned_review()`)
		if count() != before {
			t.Fatal("partial review/audit")
		}
		cancelled, cancel := context.WithCancel(ctx)
		cancel()
		if _, e = s2.ReviewRebinding(cancelled, a, section.ResourceID, "correction-cancel-key-01", 1, "accept", "Cancelled", &req); e == nil {
			t.Fatal("cancelled success")
		}
		var wg sync.WaitGroup
		errs := make(chan error, 2)
		for i := range 2 {
			wg.Add(1)
			go func(i int) {
				defer wg.Done()
				_, e := s2.ReviewRebinding(ctx, a, section.ResourceID, fmt.Sprintf("correction-concurrent-%02d", i), 1, "accept", "Concurrent review", &req)
				errs <- e
			}(i)
		}
		wg.Wait()
		close(errs)
		ok, stale := 0, 0
		for e := range errs {
			if e == nil {
				ok++
			} else if errors.Is(e, access.ErrStale) {
				stale++
			} else {
				t.Fatal(e)
			}
		}
		if ok != 1 || stale != 1 {
			t.Fatal(ok, stale)
		}
		for _, sql := range []string{`UPDATE routing.road_rebinding_reviews SET reason='forged'`, `DELETE FROM routing.road_rebinding_reviews`, `UPDATE routing.metadata_binding_corrections SET reason='forged'`, `SELECT * FROM spatial.metadata_record_revisions`} {
			if _, e := pool.Exec(ctx, sql); e == nil {
				t.Fatal("SQL isolation", sql)
			}
		}
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("leaked leases")
		}
	})
	t.Run("CorrectionEnrichmentRechecksHeadBeforeProjection", func(t *testing.T) {
		section := makeSection("correction-barrier-section", Span{bigEdge, 0, FractionScale})
		put(section.ResourceID, "correction-barrier-record")
		d := catalogFixture(ra.ResourceID, rb.ResourceID)
		d.Graph = "correction-barrier-G2"
		c2 := mustCatalog(t, d)
		install(c2)
		s2 := NewStore(pool, c2)
		barrier := &headBarrier{pool: pool, paused: make(chan struct{}), release: make(chan struct{})}
		guarded := NewStore(barrier, c)
		done := make(chan error, 1)
		go func() {
			page, e := guarded.Enrich(ctx, nil, path(c, Span{bigEdge, 0, FractionScale}), time.Now(), "")
			if e == nil && len(page.Items) != 0 {
				e = errors.New("stale head leaked after review")
			}
			done <- e
		}()
		select {
		case <-barrier.paused:
		case <-ctx.Done():
			t.Fatal("barrier deadline")
		}
		req := request(c2, Span{bigEdge, 0, FractionScale})
		_, e := s2.ReviewRebinding(ctx, a, section.ResourceID, "correction-barrier-review", 1, "accept", "Changed head before projection", &req)
		close(barrier.release)
		if e != nil {
			t.Fatal(e)
		}
		if e = <-done; e != nil {
			t.Fatal(e)
		}
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("leaked barrier lease")
		}
	})
	t.Run("CorrectionTemplateTransferAndAdmission", func(t *testing.T) {
		runTemplateTransfers(t, ctx, admin, pool)
	})
}

func runCorrectionRecovery(t *testing.T, ctx context.Context, pool *pgxpool.Pool, a fixtureIdentity) {
	runTemplateTransferRecovery(t, ctx, pool)
	var raw []byte
	if e := pool.QueryRow(ctx, `SELECT private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000122'`).Scan(&raw); e != nil {
		t.Fatal(e)
	}
	var seed map[string]string
	json.Unmarshal(raw, &seed)
	s := NewStore(pool, nil)
	head, e := s.ReadSection(ctx, a, seed["section"], 0)
	if e != nil || head.Revision != 2 || head.Selection.State() != "matched" {
		t.Fatal("review restart", e)
	}
	x, e := s.ExportMetadata(ctx, a, seed["record"], "correction-import-key")
	if e != nil || !bytes.Contains(x.JSON(), []byte(`0.123456789012345678901`)) {
		t.Fatal("transfer restart", e)
	}
	var count int
	if e = pool.QueryRow(ctx, `SELECT count(*) FROM routing.road_rebinding_reviews WHERE section_id=$1`, seed["section"]).Scan(&count); e != nil || count != 1 {
		t.Fatal("review history lost", e)
	}
}
