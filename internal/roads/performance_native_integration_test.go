//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http/httptest"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/freshness"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/jobs"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
)

func nineWrite(t *testing.T, name string, value any) {
	t.Helper()
	raw, e := json.MarshalIndent(value, "", "  ")
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile("/results/"+name+".json", raw, 0600); e != nil {
		t.Fatal(e)
	}
}

func runNinePerformance(t *testing.T, parent context.Context, admin *pgx.Conn, pool *pgxpool.Pool, s Store, a, b fixtureIdentity) {
	t.Helper()
	ctx, cancel := context.WithTimeout(parent, 90*time.Second)
	defer cancel()
	t.Run("MixedActorConcurrencyRevocationAndDensePool", func(t *testing.T) {
		// Native trusted principals exercise actual Maps authority; this is not a
		// Java login or browser identity journey. No shared private response cache.
		attrs := func(section, label string) metadata.Document {
			t.Helper()
			d, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"canary":%q}}`, section, label)))
			if e != nil {
				t.Fatal(e)
			}
			return d
		}
		section, e := s.CreateSection(ctx, a, "nine-load-section-001", resolve(t, s.catalog, request(s.catalog, Span{bigEdge, 0, FractionScale})))
		if e != nil {
			t.Fatal(e)
		}
		private, e := s.PutMetadata(ctx, a, "", "nine-private-record-001", 0, attrs(section.ResourceID, "A_PRIVATE_NINE_CANARY"))
		if e != nil {
			t.Fatal(e)
		}
		read := func(p access.Identity) error {
			return s.authority.Apply(ctx, p, "read", private.ResourceID, 0, func(c context.Context, tx pgx.Tx, _ access.Resource) error {
				var raw []byte
				if e := tx.QueryRow(c, `SELECT v.canonical_document FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1`, private.ResourceID).Scan(&raw); e != nil {
					return e
				}
				if !bytes.Contains(raw, []byte("A_PRIVATE_NINE_CANARY")) {
					return errors.New("private read oracle mismatch")
				}
				return nil
			})
		}
		for i := 0; i < 3; i++ {
			if read(a) != nil || !errors.Is(read(b), access.ErrNotFound) || !errors.Is(read(nil), access.ErrNotFound) {
				t.Fatal("warm actor isolation")
			}
		}
		start := make(chan struct{})
		failures := make(chan error, 24)
		durations := make(chan time.Duration, 24)
		var wg sync.WaitGroup
		// 24 simultaneous clients exceed the existing four-connection pool while
		// eight independent keyed writes and16reads retain deterministic oracles.
		for i := 0; i < 24; i++ {
			wg.Add(1)
			go func(i int) {
				defer wg.Done()
				<-start
				at := time.Now()
				var e error
				if i < 8 {
					_, e = s.PutMetadata(ctx, a, "", fmt.Sprintf("nine-concurrent-record-%02d", i), 0, attrs(section.ResourceID, fmt.Sprintf("OWNED_%02d", i)))
				} else if i%3 == 0 {
					e = read(a)
				} else {
					p := access.Identity(b)
					if i%3 == 2 {
						p = nil
					}
					e = read(p)
					if errors.Is(e, access.ErrNotFound) {
						e = nil
					} else if e == nil {
						e = errors.New("private projection disclosed")
					}
				}
				// Exercise dense PostGIS work concurrently on the same bounded pool.
				var vertices int
				geometryErr := pool.QueryRow(ctx, `SELECT public.ST_NPoints(public.ST_Buffer(public.ST_SetSRID(public.ST_Point(77.6,12.97),4326)::public.geography,1000,1024)::public.geometry)`).Scan(&vertices)
				if geometryErr != nil {
					e = geometryErr
				} else if vertices != 4097 {
					e = errors.New("dense work oracle")
				}
				durations <- time.Since(at)
				if e != nil {
					failures <- e
				}
			}(i)
		}
		close(start)
		wg.Wait()
		close(failures)
		close(durations)
		for e := range failures {
			t.Fatal("concurrent invariant", e)
		}
		issuer, subject, _, _ := b.Authority()
		if e = s.authority.Grant(ctx, a, private.ResourceID, private.Revision, issuer, subject, []string{"read"}); e != nil {
			t.Fatal(e)
		}
		if read(b) != nil {
			t.Fatal("grant absent")
		}

		var revoked atomic.Bool
		concurrent := make(chan error, 25)
		beginRevoke := make(chan struct{})
		var revokeWG sync.WaitGroup
		for i := 0; i < 24; i++ {
			revokeWG.Add(1)
			go func(i int) {
				defer revokeWG.Done()
				<-beginRevoke
				if i < 8 {
					_, err := s.PutMetadata(ctx, a, "", fmt.Sprintf("nine-revoke-write-%02d", i), 0, attrs(section.ResourceID, "CONCURRENT_PUBLICATION_INERT"))
					concurrent <- err
					return
				}
				startedAfterRevoke := revoked.Load()
				err := read(b)
				if startedAfterRevoke && !errors.Is(err, access.ErrNotFound) {
					concurrent <- errors.New("new read after revoke leaked")
					return
				}
				if err != nil && !errors.Is(err, access.ErrNotFound) {
					concurrent <- err
					return
				}
				concurrent <- nil
			}(i)
		}
		revokeWG.Add(1)
		go func() {
			defer revokeWG.Done()
			<-beginRevoke
			err := s.authority.Revoke(ctx, a, private.ResourceID, private.Revision, issuer, subject)
			if err == nil {
				revoked.Store(true)
			}
			concurrent <- err
		}()
		close(beginRevoke)
		revokeWG.Wait()
		close(concurrent)
		for err := range concurrent {
			if err != nil {
				t.Fatal("concurrent revoke/read/write", err)
			}
		}

		for i := 0; i < 24; i++ {
			if !errors.Is(read(b), access.ErrNotFound) {
				t.Fatal("warm revoked actor read")
			}
		}
		// Actual dense geometry, geodesic measurement and query-plan evidence use a
		// private temporary table, not serving data or an assumed literal plan node.
		if _, e = admin.Exec(ctx, `CREATE TEMP TABLE nine_geometry AS SELECT public.ST_Buffer(public.ST_SetSRID(public.ST_Point(77.6,12.97),4326)::public.geography,1000,1024)::public.geometry AS geom`); e != nil {
			t.Fatal(e)
		}
		var vertices int
		var area float64
		if e = admin.QueryRow(ctx, `SELECT public.ST_NPoints(geom),public.ST_Area(geom::public.geography) FROM nine_geometry`).Scan(&vertices, &area); e != nil || vertices != 4097 || area < 3.13e6 || area > 3.15e6 {
			t.Fatal("dense independent disk area", vertices, area, e)
		}
		var plan json.RawMessage
		if e = admin.QueryRow(ctx, `EXPLAIN(ANALYZE,BUFFERS,FORMAT JSON) SELECT public.ST_Area(geom::public.geography),public.ST_Covers(geom,public.ST_SetSRID(public.ST_Point(77.6,12.97),4326)) FROM nine_geometry`).Scan(&plan); e != nil {
			t.Fatal(e)
		}
		held := []*pgxpool.Conn{}
		for i := 0; i < 4; i++ {
			c, e := pool.Acquire(ctx)
			if e != nil {
				t.Fatal(e)
			}
			held = append(held, c)
		}
		short, stop := context.WithTimeout(ctx, 50*time.Millisecond)
		_, e = pool.Acquire(short)
		stop()
		for _, c := range held {
			c.Release()
		}
		if !errors.Is(e, context.DeadlineExceeded) {
			t.Fatal("unbounded pool wait", e)
		}
		c, e := pool.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		c.Release()
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = lock.Exec(ctx, `LOCK TABLE routing.metadata_revisions IN ACCESS EXCLUSIVE MODE`); e != nil {
			t.Fatal(e)
		}
		bounded, stop := context.WithTimeout(ctx, 75*time.Millisecond)
		_, e = s.Enrich(bounded, nil, path(s.catalog, Span{bigEdge, 0, FractionScale}), time.Now(), "")
		stop()
		_ = lock.Rollback(ctx)
		if e == nil {
			t.Fatal("blocked query ignored cancellation")
		}
		if _, e = s.Enrich(ctx, nil, path(s.catalog, Span{bigEdge, 0, FractionScale}), time.Now(), ""); e != nil {
			t.Fatal("cancel recovery", e)
		}
		deadline := time.Now().Add(time.Second)
		for pool.Stat().AcquiredConns() != 0 && time.Now().Before(deadline) {
			time.Sleep(time.Millisecond)
		}
		stat := pool.Stat()
		if stat.TotalConns() > 4 || stat.AcquiredConns() != 0 || stat.CanceledAcquireCount() < 1 {
			t.Fatal("pool envelope", stat.TotalConns(), stat.AcquiredConns(), stat.CanceledAcquireCount())
		}
		times := []float64{}
		for d := range durations {
			times = append(times, float64(d)/float64(time.Millisecond))
		}
		nineWrite(t, "mixed-actor-pool", map[string]any{"status": "passed", "errors": []string{}, "clients": 24, "revocation_concurrent_clients": 25, "actual_private_document_oracle": true, "writes": 8, "read_duration_ms": times, "revoked_reads_denied": 24, "warmup_reads": 9, "pool_max": 4, "pool_total": stat.TotalConns(), "pool_acquired_final": stat.AcquiredConns(), "pool_empty_wait_count": stat.EmptyAcquireCount(), "pool_cancelled_acquires": stat.CanceledAcquireCount(), "pool_wait_ns": stat.EmptyAcquireWaitTime().Nanoseconds(), "dense_vertices": vertices, "dense_area_m2": area, "dense_plan": plan, "private_response_cache": "absent; prepared statements and DB buffers warmed, all responses reauthorize", "product_statement_timeout_ms": 5000, "product_lock_timeout_ms": 3000, "test_cancel_ms": 75, "scope": "Actual concurrent Maps native principals, DB/pool and dense geometry. No Java identity, production/rated capacity claim."})
	})
	t.Run("BeforeAfterIndexPreservesIndependentOracles", func(t *testing.T) {
		// Actual isolated query-plan tuning on an owned fixture table plus ordinary
		// domain projections. Freeze before indexing, compare GEO/ROUTE/MATCH/META/ACL.
		p := path(s.catalog, Span{bigEdge, 0, FractionScale}, Span{"9007199254740994", FractionScale, 0}, Span{bigEdge, 0, FractionScale})
		at := time.Date(2026, 10, 21, 12, 0, 0, 0, time.UTC)

		selection := resolve(t, s.catalog, request(s.catalog, Span{bigEdge, 0, FractionScale}))
		owned, e := s.CreateSection(ctx, a, "nine-tuning-private-section", selection)
		if e != nil {
			t.Fatal(e)
		}
		capture := func() map[string]any {
			pages := []metadata.Enrichment{}
			after := ""
			for i := 0; i < 12; i++ {
				page, e := s.Enrich(ctx, nil, p, at, after)
				if e != nil {
					t.Fatal(e)
				}
				pages = append(pages, page)
				if !page.Truncated {
					break
				}
				if page.NextAfter == "" || page.NextAfter == after || i == 11 {
					t.Fatal("continuation")
				}
				after = page.NextAfter
			}
			invalid := p
			invalid.Graph = "wrong-graph"
			_, e := s.Enrich(ctx, nil, invalid, at, "")
			if !errors.Is(e, ErrGraph) {
				t.Fatal("graph refusal")
			}
			matches, e := s.catalog.Match(selection, p)
			want := []Occurrence{{Sequence: 0, SectionSequence: 0, EdgeID: bigEdge, From: 0, To: FractionScale}, {Sequence: 2, SectionSequence: 0, EdgeID: bigEdge, From: 0, To: FractionScale}}
			if e != nil || !reflect.DeepEqual(matches, want) {
				t.Fatal("independent repeated match oracle", matches, e)
			}
			_, ownerErr := s.ReadSection(ctx, a, owned.ResourceID, 1)
			_, deniedErr := s.ReadSection(ctx, b, owned.ResourceID, 1)
			_, anonymousErr := s.ReadSection(ctx, nil, owned.ResourceID, 1)
			if ownerErr != nil || !errors.Is(deniedErr, access.ErrNotFound) || !errors.Is(anonymousErr, access.ErrNotFound) {
				t.Fatal("tuning authority oracle")
			}
			var area float64
			var covers bool
			if e = admin.QueryRow(ctx, `SELECT public.ST_Area(geom::public.geography),public.ST_Covers(geom,public.ST_SetSRID(public.ST_Point(77.6,12.97),4326)) FROM nine_geometry`).Scan(&area, &covers); e != nil || !covers || area < 3.13e6 || area > 3.15e6 {
				t.Fatal("independent GEO oracle", area, covers, e)
			}
			return map[string]any{"independent_geo": map[string]any{"area_m2": area, "covers_center": covers}, "independent_match": matches, "independent_authority": map[string]bool{"owner_read": ownerErr == nil, "other_denied": errors.Is(deniedErr, access.ErrNotFound), "anonymous_denied": errors.Is(anonymousErr, access.ErrNotFound)}, "route": p, "metadata": pages, "invalid_graph_code": ErrGraph.Error(), "matches_and_values": "full exact pages", "geography_radius_area": "4097point 1000metre circle uses independent area envelope", "numeric_tolerance_area_m2": 10000}
		}
		before := capture()
		nineWrite(t, "tuning-frozen-oracles", before)
		if _, e := admin.Exec(ctx, `CREATE INDEX nine_metadata_current_lookup ON routing.metadata_revisions(record_id,revision) INCLUDE(document_sha256); ANALYZE routing.metadata_revisions`); e != nil {
			t.Fatal(e)
		}
		defer admin.Exec(context.Background(), `DROP INDEX routing.nine_metadata_current_lookup`)
		after := capture()
		if !reflect.DeepEqual(before, after) {
			t.Fatal("tuning changed exact result")
		}
		nineWrite(t, "tuning-comparison", map[string]any{"status": "passed", "errors": []string{}, "before": before, "after": after, "change": "test-only covering index + ANALYZE on actual owned routing metadata revisions", "missing_native_or_source_acceptance": "No native engine or simplification change; canonical road path/directed matches/errors/actual authority regressions remain required. No representative national/rated claim."})
	})
	t.Run("FreshnessActualScheduledSuccessFailure", func(t *testing.T) {
		base := "/results/freshness-owned"
		if e := os.Mkdir(base, 0700); e != nil {
			t.Fatal(e)
		}
		source := filepath.Join(base, "source")
		if e := os.Mkdir(source, 0700); e != nil {
			t.Fatal(e)
		}
		raw := []byte(`{"type":"FeatureCollection","features":[{"type":"Feature","id":"1","properties":{"name":"Owned stale source"},"geometry":{"type":"Point","coordinates":[77.6,12.97]}}]}`)
		h := digest.Hex(raw)
		uri := "data/originals/sha256/" + h[:2] + "/" + h + "/original"
		if e := os.MkdirAll(filepath.Dir(filepath.Join(source, uri)), 0700); e != nil {
			t.Fatal(e)
		}
		if e := os.WriteFile(filepath.Join(source, uri), raw, 0600); e != nil {
			t.Fatal(e)
		}
		manifest, _ := json.Marshal(ingestion.Manifest{SchemaVersion: 1, SourceID: "owned-stale-clock", RecordKind: "original", SHA256: h, Bytes: int64(len(raw)), OriginalURI: uri, CRS: "EPSG:4326", Synthetic: true, Acquisition: "acquired", Availability: "passed"})
		if e := os.WriteFile(filepath.Join(source, "manifest.json"), manifest, 0600); e != nil {
			t.Fatal(e)
		}
		workspace := filepath.Join(base, "jobs")
		if e := jobs.Init(workspace, "nine-freshness"); e != nil {
			t.Fatal(e)
		}
		config := jobs.Config{Workspace: workspace, Owner: "nine-freshness", SourceRoot: source, Manifest: "manifest.json", Format: "geojson", Compression: "none", Release: "00000000-0000-4000-8000-000000009901", Connect: func(c context.Context) (*pgx.Conn, error) { return pgx.Connect(c, fixtureDSN(t, "operator")) }}
		success, e := jobs.Run(ctx, config)
		if e != nil || success.Status != "succeeded" {
			t.Fatal("real scheduled success", success, e)
		}
		effective := time.Date(2020, 1, 2, 0, 0, 0, 0, time.UTC)
		published := effective.Add(24 * time.Hour)
		acquired := time.Now().UTC().Add(-2 * time.Hour)
		activated := acquired.Add(time.Hour)
		projection := freshness.Store{Clocks: freshness.Clocks{Source: "Owned stale upstream", SourceSHA256: h, SourceEffective: &effective, SourcePublished: &published, Acquired: acquired, Activated: activated, StaleAfterSeconds: 30 * 86400}, Jobs: func(context.Context) ([]jobs.State, error) { return jobs.Summaries(workspace, "nine-freshness") }}
		before, e := projection.Read(ctx)
		if e != nil || before.LastSuccess == nil || before.SourceAgeState != "stale" {
			t.Fatal(before, e)
		}
		config.Release = "00000000-0000-4000-8000-000000009902"
		config.Compression = "gzip"
		// Real scheduled invocation (timer only controls start), original bytes are
		// intentionally declared gzip. Existing parser persists a terminal failure.
		scheduled := time.NewTimer(10 * time.Millisecond)
		defer scheduled.Stop()
		select {
		case <-scheduled.C:
		case <-ctx.Done():
			t.Fatal(ctx.Err())
		}
		failed, e := jobs.Run(ctx, config)
		if e == nil || failed.Status != "failed" {
			t.Fatal("failed update absent", failed, e)
		}
		after, e := projection.Read(ctx)
		if e != nil || after.LastSuccess == nil || !after.LastSuccess.Equal(*before.LastSuccess) || after.LatestStatus != "failed" || after.SourceAgeState != "stale" {
			t.Fatal("failure advanced success", after, e)
		}
		projection.Clocks.Acquired = time.Now().UTC()
		recent, e := projection.Read(ctx)
		if e != nil || recent.SourceAgeState != "stale" {
			t.Fatal("acquisition hid old source")
		}
		capture := func(path string) json.RawMessage {
			w := httptest.NewRecorder()
			projection.ServeHTTP(w, httptest.NewRequest("GET", "http://localhost"+path, nil))
			if w.Code != 200 {
				t.Fatal("freshness HTTP", w.Code)
			}
			if path == "/freshness" {
				if !bytes.Contains(w.Body.Bytes(), []byte("Source publication time")) {
					t.Fatal("labels missing")
				}
				if e := os.WriteFile("/results/freshness.html", w.Body.Bytes(), 0600); e != nil {
					t.Fatal(e)
				}
				return nil
			}
			return append(json.RawMessage(nil), w.Body.Bytes()...)
		}
		caps := capture("/api/freshness")
		capture("/freshness")
		nineWrite(t, "freshness-report", map[string]any{"status": "passed", "errors": []string{}, "before": before, "failed_attempt": failed, "after": after, "recent_acquisition": recent, "capabilities": caps, "workspace": workspace, "owner": "nine-freshness", "clocks": projection.Clocks, "scheduled_delay_ms": 10, "real_job_success": success, "source_sha256": h})
	})
}
