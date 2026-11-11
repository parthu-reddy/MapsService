//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"net/http"
	"net/http/httptest"
	"os"
	"runtime"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

// Count calls without retaining SQL text, parameters or private document bytes.
type enrichmentCounter struct {
	pool  *pgxpool.Pool
	calls int
}
type enrichmentCountedTx struct {
	pgx.Tx
	owner *enrichmentCounter
}

func (c *enrichmentCounter) Begin(ctx context.Context) (pgx.Tx, error) {
	tx, err := c.pool.Begin(ctx)
	return enrichmentCountedTx{tx, c}, err
}
func (t enrichmentCountedTx) Query(ctx context.Context, sql string, args ...any) (pgx.Rows, error) {
	t.owner.calls++
	return t.Tx.Query(ctx, sql, args...)
}
func (t enrichmentCountedTx) QueryRow(ctx context.Context, sql string, args ...any) pgx.Row {
	t.owner.calls++
	return t.Tx.QueryRow(ctx, sql, args...)
}
func (t enrichmentCountedTx) Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error) {
	t.owner.calls++
	return t.Tx.Exec(ctx, sql, args...)
}

func runEnrichment(t *testing.T, ctx context.Context, s Store, admin *pgx.Conn, pool *pgxpool.Pool, a, b fixtureIdentity) {
	at := time.Date(2026, 10, 21, 12, 0, 0, 0, time.UTC)
	c := s.catalog
	sel := resolve(t, c, request(c, Span{bigEdge, 0, FractionScale}, Span{"9007199254740994", FractionScale, 0}, Span{bigEdge, 0, FractionScale}))
	section, e := s.CreateSection(ctx, a, "enrichment-section-01", sel)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = admin.Exec(ctx, `UPDATE routing.actor_authorities SET role='publisher' WHERE subject='A'`); e != nil {
		t.Fatal(e)
	}
	doc := func(i int) metadata.Document {
		t.Helper()
		d, e := metadata.DecodeRecord(bytes.NewBufferString(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"avoid":%t,"cost":%d,"closed":true,"contractor":"ಕನ್ನಡ","exact":0.123456789012345678901},"sources":["independent-source-%d"],"valid_from":"2026-10-21T00:00:00Z","valid_to":"2026-10-22T00:00:00Z"}`, section.ResourceID, i%2 == 0, i, i)))
		if e != nil {
			t.Fatal(e)
		}
		return d
	}
	t.Run("PrivateSectionInspectionCurrentParentSingleConnection", func(t *testing.T) {
		r, err := s.PutMetadata(ctx, a, "", "private-inspection-note-01", 0, doc(42))
		if err != nil {
			t.Fatal("private note fixture")
		}
		pc, err := pgxpool.ParseConfig(fixtureDSN(t, "routing"))
		if err != nil {
			t.Fatal("pool fixture")
		}
		pc.MaxConns = 1
		one, err := pgxpool.NewWithConfig(ctx, pc)
		if err != nil {
			t.Fatal("single connection fixture")
		}
		defer one.Close()
		bounded, done := context.WithTimeout(ctx, 2*time.Second)
		defer done()
		single := NewStore(one, c)
		page, err := single.EnrichPrivateSection(bounded, a, section.ResourceID, 1, at, "")
		if err != nil || len(page.Items) != 1 || page.Items[0].ID != r.ResourceID || !strings.Contains(page.Items[0].DocumentJSON, "0.123456789012345678901") {
			t.Fatal("private exact note missing or nested pool acquisition")
		}
		for _, actor := range []access.Identity{nil, b} {
			if page, err = single.EnrichPrivateSection(bounded, actor, section.ResourceID, 1, at, ""); err == nil || len(page.Items) != 0 {
				t.Fatal("private parent leaked")
			}
		}
		if page, err = single.EnrichPrivateSection(bounded, a, section.ResourceID, 2, at, ""); err == nil || len(page.Items) != 0 {
			t.Fatal("stale parent revision accepted")
		}
		if _, err = single.PrivateSectionReader()(bounded, a, []string{section.ResourceID, "01"}, at, ""); err == nil {
			t.Fatal("noncanonical revision accepted")
		}

	})

	records := []access.Receipt{}
	t.Run("EnrichmentPublicationConflictProvenanceAndBatchPagination", func(t *testing.T) {
		for i := 0; i < 23; i++ {
			r, e := s.PutMetadata(ctx, a, "", fmt.Sprintf("enrichment-record-%04d", i), 0, doc(i))
			if e != nil {
				t.Fatal(e)
			}
			if i == 22 {
				records = append(records, r)
				continue
			}
			r, e = s.PublishMetadata(ctx, a, r.ResourceID, fmt.Sprintf("enrichment-publish-%04d", i), 1, true)
			if e != nil {
				t.Fatal(e)
			}
			records = append(records, r)
		}
		before := path(c, Span{bigEdge, 0, FractionScale}, Span{"9007199254740994", FractionScale, 0}, Span{bigEdge, 0, FractionScale})
		original := append([]Span{}, before.Spans...)
		first, e := s.Enrich(ctx, nil, before, at, "")
		if e != nil || len(first.Items) != 20 || !first.Truncated || first.NextAfter == "" {
			t.Fatal("first", len(first.Items), first, e)
		}
		second, e := s.Enrich(ctx, nil, before, at, first.NextAfter)
		if e != nil || len(second.Items) != 2 || second.Truncated {
			t.Fatal("second", second, e)
		}
		ids := map[string]bool{}
		for _, v := range append(first.Items, second.Items...) {
			if ids[v.ID] || len(v.Matches) != 3 || !bytes.Contains([]byte(v.DocumentJSON), []byte(`0.123456789012345678901`)) {
				t.Fatal("duplicate or lossy record", v)
			}
			ids[v.ID] = true
			for i, m := range v.Matches {
				if m.Sequence != i || m.EdgeID != before.Spans[i].EdgeID || m.From != before.Spans[i].From || m.To != before.Spans[i].To {
					t.Fatal("interval mismatch", m)
				}
			}
		}
		if ids[records[22].ResourceID] {
			t.Fatal("unpublished leak")
		}
		for i, x := range before.Spans {
			if x != original[i] {
				t.Fatal("path changed")
			}
		}
		outside, e := s.Enrich(ctx, nil, before, at.Add(12*time.Hour), "")
		if e != nil || len(outside.Items) != 0 {
			t.Fatal("exclusive effective end", e)
		}
		other, e := s.Enrich(ctx, nil, path(c, Span{"7", 0, FractionScale}), at, "")
		if e != nil || len(other.Items) != 0 {
			t.Fatal("flyover leak", e)
		}
		bad := before
		bad.Graph = "other-graph"
		if _, e = s.Enrich(ctx, nil, bad, at, ""); e == nil {
			t.Fatal("graph mismatch accepted")
		}
	})
	t.Run("EnrichmentLongPathMeasuredBudgetAndExplicitContinuation", func(t *testing.T) {
		spans := []Span{}
		for i := 0; i < MaxSpans; i++ {
			if i%2 == 0 {
				spans = append(spans, Span{bigEdge, 0, FractionScale})
			} else {
				spans = append(spans, Span{"9007199254740994", FractionScale, 0})
			}
		}
		started := time.Now()
		v, e := s.Enrich(ctx, nil, path(c, spans...), at, "")
		duration := time.Since(started)
		raw, _ := json.Marshal(v)
		if e != nil || len(raw) > metadata.EnrichmentBytes || len(v.Items) > metadata.EnrichmentLimit || len(v.Items) == 0 || !v.Truncated || v.NextAfter == "" || duration > 5*time.Second {
			t.Fatal("bounded path", len(raw), duration, e)
		}
		for _, item := range v.Items {
			if len(item.Matches) != 128 {
				t.Fatal("silent interval truncation")
			}
		}
		t.Logf("128 spans, 22 approved candidates: first page records=%d bytes=%d query_duration=%s; adopted timeout=5s, response<=262144 bytes", len(v.Items), len(raw), duration)
		tooMany := append(spans, Span{bigEdge, 0, FractionScale})
		if _, e = s.Enrich(ctx, nil, path(c, tooMany...), at, ""); e != ErrComplex {
			t.Fatal("path cap", e)
		}
		// Retain the repeated-traversal oracle above and separately exercise
		// distinct connected edges so query fan-out cannot hide behind repeats.
		road, e := NewStore(pool, nil).CreateRoad(ctx, a, "enrichment-many-road", "Owned 128-edge chain")
		if e != nil {
			t.Fatal(e)
		}
		doc := CatalogDocument{Schema: 1, Graph: "enrichment-many-graph", Profile: "enrichment-many-profile", SourceSHA256: strings.Repeat("b", 64)}
		many := []Span{}
		for i := 0; i < MaxSpans; i++ {
			id := fmt.Sprint(10000 + i)
			doc.Edges = append(doc.Edges, Edge{ID: id, Segment: fmt.Sprintf("chain-%d", i), RoadID: road.ResourceID, Forward: true, Carriageway: "owned", Geometry: [2]Point{{77 + float64(i)/10000, 12}, {77 + float64(i+1)/10000, 12}}, Nodes: [2]string{fmt.Sprint(i + 1), fmt.Sprint(i + 2)}})
			many = append(many, Span{id, 0, FractionScale})
		}
		catalog := mustCatalog(t, doc)
		if _, e := admin.Exec(ctx, `INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, doc.Graph, doc.Profile, catalog.Hash(), catalog.JSON()); e != nil {
			t.Fatal(e)
		}
		store := NewStore(pool, catalog)
		selected, e := store.CreateSection(ctx, a, "enrichment-many-section", resolve(t, catalog, request(catalog, many...)))
		if e != nil {
			t.Fatal(e)
		}
		for i := 0; i < 22; i++ {
			d, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"owned_index":%d,"exact":0.123456789012345678901}}`, selected.ResourceID, i)))
			if e != nil {
				t.Fatal(e)
			}
			r, e := store.PutMetadata(ctx, a, "", fmt.Sprintf("enrichment-many-record-%02d", i), 0, d)
			if e != nil {
				t.Fatal(e)
			}
			if _, e := store.PublishMetadata(ctx, a, r.ResourceID, fmt.Sprintf("enrichment-many-publish-%02d", i), r.Revision, true); e != nil {
				t.Fatal(e)
			}
		}
		counter := &enrichmentCounter{pool: pool}
		measured := NewStore(counter, catalog)
		if _, e := measured.Enrich(ctx, nil, path(catalog, many[0]), at, ""); e != nil {
			t.Fatal(e)
		}
		oneEdgeCalls := counter.calls
		counter.calls = 0
		var memBefore, memAfter runtime.MemStats
		runtime.ReadMemStats(&memBefore)
		started = time.Now()
		first, e := measured.Enrich(ctx, nil, path(catalog, many...), at, "")
		encoded, _ := json.Marshal(first)
		duration = time.Since(started)
		runtime.ReadMemStats(&memAfter)
		allocation := memAfter.TotalAlloc - memBefore.TotalAlloc
		if e != nil || len(first.Items) != 20 || !first.Truncated || first.NextAfter == "" || len(encoded) > metadata.EnrichmentBytes || counter.calls != oneEdgeCalls || counter.calls > 8 || duration > 5*time.Second || allocation > 32<<20 {
			t.Fatal("distinct-edge budget", e, len(first.Items), len(encoded), counter.calls, oneEdgeCalls, duration, allocation)
		}
		seen := map[string]bool{}
		for _, item := range first.Items {
			if len(item.Matches) != MaxSpans {
				t.Fatal("distinct intervals lost")
			}
			for i, match := range item.Matches {
				if match.EdgeID != many[i].EdgeID || match.Sequence != i {
					t.Fatal("distinct path order changed")
				}
			}
			seen[item.ID] = true
		}
		second, e := measured.Enrich(ctx, nil, path(catalog, many...), at, first.NextAfter)
		if e != nil || len(second.Items) != 2 || second.Truncated {
			t.Fatal("distinct continuation", e)
		}
		for _, item := range second.Items {
			if seen[item.ID] {
				t.Fatal("duplicate page item")
			}
		}
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer lock.Rollback(ctx)
		if _, e := lock.Exec(ctx, `LOCK TABLE routing.metadata_revisions IN ACCESS EXCLUSIVE MODE`); e != nil {
			t.Fatal(e)
		}
		short, cancel := context.WithTimeout(ctx, 100*time.Millisecond)
		_, cancelled := measured.Enrich(short, nil, path(catalog, many...), at, "")
		cancel()
		_ = lock.Rollback(ctx)
		if cancelled == nil {
			t.Fatal("distinct metadata cancellation ignored")
		}
		if _, e := measured.Enrich(ctx, nil, path(catalog, many...), at, ""); e != nil {
			t.Fatal("distinct cancellation recovery", e)
		}
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("distinct pool leak")
		}
		t.Logf("128 distinct connected edges; 22 records; pages20+2; calls per page=%d equal one-edge=%d; first-page bytes=%d elapsed=%s allocated=%d; adopted budgets5s/262144bytes/32MiB allocations, fixture cgroup256MiB; actual100ms cancellation and recovery", oneEdgeCalls, oneEdgeCalls, len(encoded), duration, allocation)
	})
	t.Run("EnrichmentWithdrawalCorrectionAndCurrentPublisher", func(t *testing.T) {
		r := records[0]
		if _, e := s.PublishMetadata(ctx, b, r.ResourceID, "enrichment-forged-pub-1", r.Revision, false); e == nil {
			t.Fatal("unauthorised withdrawal")
		}
		r, e = s.PublishMetadata(ctx, a, r.ResourceID, "enrichment-withdraw-01", r.Revision, false)
		if e != nil {
			t.Fatal(e)
		}
		// Fresh requests cannot reuse a warmed value, including historical pages.
		for _, after := range []string{"", r.ResourceID} {
			v, e := s.Enrich(ctx, nil, path(c, Span{bigEdge, 0, FractionScale}), at, after)
			if e != nil {
				t.Fatal(e)
			}
			for _, item := range v.Items {
				if item.ID == r.ResourceID {
					t.Fatal("withdrawn leak")
				}
			}
		}
		changed, e := s.PutMetadata(ctx, a, records[1].ResourceID, "enrichment-correct-01", records[1].Revision, doc(90))
		if e != nil {
			t.Fatal(e)
		}
		var visibility string
		if e = admin.QueryRow(ctx, `SELECT visibility FROM routing.resource_authorities WHERE id=$1`, changed.ResourceID).Scan(&visibility); e != nil || visibility != "private" {
			t.Fatal("edit published", e)
		}
		if _, e = pool.Exec(ctx, `UPDATE routing.metadata_revisions SET lifecycle='published'`); e == nil {
			t.Fatal("immutable bytes changed")
		}
	})
	t.Run("EnrichmentHTTPCurrentPublicationAfterPinnedPathBarrier", func(t *testing.T) {
		pinned := path(c, Span{bigEdge, 0, FractionScale})
		paused, release := make(chan struct{}), make(chan struct{})
		var hold atomic.Bool
		handler, e := inspection.Handler(bytes.Repeat([]byte{42}, 32), func(*http.Request) access.Identity { return nil }, map[string]inspection.Reader{"routes": func(ctx context.Context, p access.Identity, parts []string, _ time.Time, after string) (metadata.Enrichment, error) {
			if len(parts) != 1 || parts[0] != "path-1" {
				return metadata.Enrichment{}, access.ErrNotFound
			}
			if hold.Swap(false) {
				close(paused)
				select {
				case <-release:
				case <-ctx.Done():
					return metadata.Enrichment{}, ctx.Err()
				}
			}
			return s.Enrich(ctx, p, pinned, at, after)
		}})
		if e != nil {
			t.Fatal(e)
		}
		server := httptest.NewServer(handler)
		defer server.Close()
		client := &http.Client{Timeout: 6 * time.Second}
		get := func(suffix string) ([]byte, int, error) {
			r, e := client.Get(server.URL + "/api/v1/inspection/routes/path-1" + suffix)
			if e != nil {
				return nil, 0, e
			}
			defer r.Body.Close()
			b, e := io.ReadAll(io.LimitReader(r.Body, metadata.EnrichmentBytes+1))
			return b, r.StatusCode, e
		}
		raw, status, e := get("")
		if e != nil || status != 200 || !bytes.Contains(raw, []byte("independent-source")) {
			t.Fatal(status, e)
		}
		if _, status, e = get("?actor=publisher"); e != nil || status != 400 {
			t.Fatal("forgery", status, e)
		}
		hold.Store(true)
		type result struct {
			raw    []byte
			status int
			e      error
		}
		done := make(chan result, 1)
		go func() { b, s, e := get(""); done <- result{b, s, e} }()
		select {
		case <-paused:
		case <-ctx.Done():
			t.Fatal("barrier")
		}
		revoked := records[2]
		if _, e = s.PublishMetadata(ctx, a, revoked.ResourceID, "enrichment-http-withdraw-01", revoked.Revision, false); e != nil {
			t.Fatal(e)
		}
		close(release)
		got := <-done
		if got.e != nil || got.status != 200 || bytes.Contains(got.raw, []byte(revoked.ResourceID)) {
			t.Fatal("pinned path grandfathered publication", got.status, got.e)
		}
		t.Log("Actual HTTP response rechecked publication after pinned-path barrier; response cache is private, no-store")
	})
	t.Run("EnrichmentCancellationRecoveryAndSQLDomainIsolation", func(t *testing.T) {
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = lock.Exec(ctx, `LOCK TABLE routing.metadata_revisions IN ACCESS EXCLUSIVE MODE`); e != nil {
			t.Fatal(e)
		}
		short, cancel := context.WithTimeout(ctx, 100*time.Millisecond)
		_, e = s.Enrich(short, nil, path(c, Span{bigEdge, 0, FractionScale}), at, "")
		cancel()
		_ = lock.Rollback(ctx)
		if e == nil {
			t.Fatal("cancel ignored")
		}
		if _, e = s.Enrich(ctx, nil, path(c, Span{bigEdge, 0, FractionScale}), at, ""); e != nil {
			t.Fatal("recovery", e)
		}
		if _, e = pool.Exec(ctx, `SELECT * FROM spatial.metadata_record_revisions`); e == nil {
			t.Fatal("routing crossed spatial domain")
		}
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("pool leak")
		}
	})
	t.Run("EnrichmentExactPartialPointDirectionAndDisagreement", func(t *testing.T) {
		publish := func(key string, req Request, attrs, source, from, to string) access.Receipt {
			t.Helper()
			selected, e := s.CreateSection(ctx, a, key+"-section", resolve(t, c, req))
			if e != nil {
				t.Fatal(e)
			}
			doc, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":%s,"sources":[%q],"valid_from":%q,"valid_to":%q}`, selected.ResourceID, attrs, source, from, to)))
			if e != nil {
				t.Fatal(e)
			}
			r, e := s.PutMetadata(ctx, a, "", key+"-record", 0, doc)
			if e != nil {
				t.Fatal(e)
			}
			r, e = s.PublishMetadata(ctx, a, r.ResourceID, key+"-publish", 1, true)
			if e != nil {
				t.Fatal(e)
			}
			return r
		}
		find := func(p Path, id string) *metadata.Projection {
			t.Helper()
			after := ""
			for page := 0; page < 5; page++ {
				out, e := s.Enrich(ctx, nil, p, at, after)
				if e != nil {
					t.Fatal(e)
				}
				for _, row := range out.Items {
					if row.ID == id {
						return &row
					}
				}
				if !out.Truncated {
					return nil
				}
				if out.NextAfter == "" || out.NextAfter == after {
					t.Fatal("invalid continuation")
				}
				after = out.NextAfter
			}
			t.Fatal("bounded fixture pages exceeded")
			return nil
		}
		from, to := "2026-10-21T00:00:00Z", "2026-10-22T00:00:00Z"
		// The two source road resources deliberately share "Market Road".
		// Whole-road scope enumerates the durable group's physical segments;
		// neither the other nearby group nor crossing bridge can inherit it.
		wholeRequest := request(c, Span{bigEdge, 0, FractionScale}, Span{"3", 0, FractionScale}, Span{"6", FractionScale, 0})
		wholeRequest.Scope = "whole_road"
		wholeRequest.Direction = "both"
		whole := publish("scope-whole-durable", wholeRequest, `{"scope":"whole durable road"}`, "whole-group-oracle", from, to)
		for _, tc := range []struct {
			span Span
			want bool
		}{{Span{bigEdge, 0, FractionScale}, true}, {Span{"3", 0, FractionScale}, true}, {Span{"6", FractionScale, 0}, true}, {Span{"5", 0, FractionScale}, false}, {Span{"7", 0, FractionScale}, false}} {
			if (find(path(c, tc.span), whole.ResourceID) != nil) != tc.want {
				t.Fatal("same-name whole-road leakage", tc.span)
			}
		}
		uncertain := request(c, Span{bigEdge, 250000, 750000})
		uncertain.Method = "noisy_trace"
		uncertain.Confidence = 999
		candidate, e := c.Resolve(uncertain)
		if e != nil || candidate.State() != "review_required" {
			t.Fatal("ambiguous trace autoapproved", e)
		}
		selected, e := s.CreateSection(ctx, a, "scope-ambiguous-private", candidate)
		if e != nil {
			t.Fatal(e)
		}
		raw, e := metadata.DecodeRecord(bytes.NewBufferString(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"ambiguous_note":"must not publish"}}`, selected.ResourceID)))
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.PutMetadata(ctx, a, "", "scope-ambiguous-record", 0, raw); !errors.Is(e, ErrReview) {
			t.Fatal("unreviewed binding became publishable", e)
		}
		private, e := s.ReadSection(ctx, a, selected.ResourceID, 1)
		if e != nil || private.Selection.State() != "review_required" || !bytes.Contains(private.Selection.JSON(), []byte(`"confidence_permille":999`)) || !bytes.Contains(private.Selection.JSON(), []byte(`"anchors"`)) {
			t.Fatal("ambiguous provenance lost", e)
		}
		if matches, e := c.Match(candidate, path(c, Span{bigEdge, 0, FractionScale})); !errors.Is(e, ErrReview) || len(matches) != 0 {
			t.Fatal("ambiguous candidate exact match", e)
		}

		// Common noisy observations lie midway between two independent source
		// roads about1.1m apart. Neither a high confidence value nor proximity
		// proves which physical road was observed. Exercise both hypotheses.
		ambiguous := []map[string]any{}
		anchors := [2]Point{{77.00025, 12.000005}, {77.00075, 12.000005}}
		firstEdge, parallel := c.edges[bigEdge], c.edges["5"]
		if firstEdge.RoadID == parallel.RoadID || firstEdge.Geometry[0][1] != 12 || parallel.Geometry[0][1] != 12.00001 {
			t.Fatal("independent parallel-road fixture changed")
		}
		for i, edge := range []string{bigEdge, "5"} {
			hypothesis := request(c, Span{edge, 250000, 750000})
			hypothesis.Method = "noisy_trace"
			hypothesis.Confidence = 1000
			hypothesis.Anchors = anchors
			guess, e := c.Resolve(hypothesis)
			if e != nil || guess.State() != "review_required" || !bytes.Contains(guess.JSON(), []byte(`"NOISY_OR_AMBIGUOUS_MATCH"`)) {
				t.Fatal("confidence selected ambiguous road", e)
			}
			section, e := s.CreateSection(ctx, a, fmt.Sprintf("scope-parallel-ambiguous-%d", i), guess)
			if e != nil {
				t.Fatal(e)
			}
			value, e := s.ReadSection(ctx, a, section.ResourceID, 1)
			if e != nil || !bytes.Equal(value.Selection.JSON(), guess.JSON()) {
				t.Fatal("ambiguous immutable provenance", e)
			}
			if _, e = s.ReadSection(ctx, nil, section.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("private candidate disclosed", e)
			}
			var before, after string
			count := `SELECT (SELECT count(*) FROM routing.metadata_records)||'|'||(SELECT count(*) FROM routing.permission_events)||'|'||(SELECT count(*) FROM routing.mutation_outbox)`
			if e = admin.QueryRow(ctx, count).Scan(&before); e != nil {
				t.Fatal(e)
			}
			document, e := metadata.DecodeRecord(bytes.NewBufferString(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"ambiguous_note":"UNREVIEWED_GUESS_CANARY"}}`, section.ResourceID)))
			if e != nil {
				t.Fatal(e)
			}
			if _, e = s.PutMetadata(ctx, a, "", fmt.Sprintf("scope-parallel-record-%d", i), 0, document); !errors.Is(e, ErrReview) {
				t.Fatal("ambiguous publication prerequisite accepted", e)
			}
			if e = admin.QueryRow(ctx, count).Scan(&after); e != nil || before != after {
				t.Fatal("rejected publication prerequisite wrote state", e)
			}
			if matches, e := c.Match(guess, path(c, Span{edge, 0, FractionScale})); !errors.Is(e, ErrReview) || len(matches) != 0 {
				t.Fatal("unreviewed exact match", e)
			}
			for _, target := range []string{bigEdge, "5"} {
				after := ""
				for pages := 0; pages < 5; pages++ {
					projection, e := s.Enrich(ctx, nil, path(c, Span{target, 0, FractionScale}), at, after)
					if e != nil {
						t.Fatal(e)
					}
					encoded, _ := json.Marshal(projection)
					if bytes.Contains(encoded, []byte("UNREVIEWED_GUESS_CANARY")) || bytes.Contains(encoded, []byte(section.ResourceID)) {
						t.Fatal("public ambiguous enrichment")
					}
					if !projection.Truncated {
						break
					}
					if projection.NextAfter == "" || projection.NextAfter == after || pages == 4 {
						t.Fatal("ambiguous fixture pagination")
					}
					after = projection.NextAfter
				}
			}
			ambiguous = append(ambiguous, map[string]any{"source_edges": []Edge{firstEdge, parallel}, "observed_anchors": anchors, "candidate": json.RawMessage(guess.JSON()), "section_id": section.ResourceID, "confidence_cannot_approve": true, "public_enrichment_both_roads_excludes_guess": true, "failed_metadata_create_no_effects": before == after})
		}
		evidence, _ := json.MarshalIndent(ambiguous, "", "  ")
		if e = os.WriteFile("/results/ambiguous-parallel-roads.json", evidence, 0600); e != nil {
			t.Fatal(e)
		}

		req := request(c, Span{bigEdge, 250000, 750000})
		partial := publish("scope-partial-exact", req, `{"scope":"partial"}`, "partial-oracle", from, to)
		for _, test := range []struct {
			span     Span
			want     bool
			from, to int
		}{
			{Span{bigEdge, 500000, 1000000}, true, 500000, 750000},
			{Span{bigEdge, 750000, 1000000}, false, 0, 0},
			{Span{bigEdge, 0, 250000}, false, 0, 0},
			{Span{"9007199254740994", 1000000, 0}, false, 0, 0},
			{Span{"6", 1000000, 0}, false, 0, 0},
		} {
			row := find(path(c, test.span), partial.ResourceID)
			if (row != nil) != test.want {
				t.Fatal("partial identity leakage", test.span)
			}
			if row != nil && (len(row.Matches) != 1 || row.Matches[0].From != test.from || row.Matches[0].To != test.to) {
				t.Fatal("partial intersection changed")
			}
		}
		req.Direction = "both"
		both := publish("scope-direction-both", req, `{"scope":"same carriageway only"}`, "direction-oracle", from, to)
		reverse := find(path(c, Span{"9007199254740994", 1000000, 0}), both.ResourceID)
		if reverse == nil || len(reverse.Matches) != 1 || reverse.Matches[0].From != 750000 || reverse.Matches[0].To != 250000 {
			t.Fatal("reverse orientation changed")
		}
		if find(path(c, Span{"6", 1000000, 0}), both.ResourceID) != nil {
			t.Fatal("parallel carriageway inherited note")
		}
		req = request(c, Span{bigEdge, 500000, 500000})
		req.Scope = "point"
		point := publish("scope-point-zero-radius", req, `{"scope":"point"}`, "point-oracle", from, to)
		for _, test := range []struct {
			span Span
			want bool
		}{
			{Span{bigEdge, 499999, 500001}, true}, {Span{bigEdge, 500000, 1000000}, true},
			{Span{bigEdge, 0, 500000}, false}, {Span{bigEdge, 499998, 499999}, false},
			{Span{bigEdge, 0, 400000}, false}, {Span{"5", 0, 1000000}, false},
		} {
			row := find(path(c, test.span), point.ResourceID)
			if (row != nil) != test.want {
				t.Fatal("zero-radius point expanded", test.span)
			}
			if row != nil && (len(row.Matches) != 1 || row.Matches[0].From != 500000 || row.Matches[0].To != 500000) {
				t.Fatal("point interval expanded")
			}
		}
		req = request(c, Span{bigEdge, 250000, 750000})
		first := publish("scope-disagree-source-a", req, `{"closed":true}`, "independent-source-alpha", "2026-10-20T00:00:00Z", "2026-10-23T00:00:00Z")
		second := publish("scope-disagree-source-b", req, `{"closed":false}`, "independent-source-beta", from, to)
		for _, test := range []struct{ id, value, source, from string }{{first.ResourceID, "true", "independent-source-alpha", "2026-10-20T00:00:00Z"}, {second.ResourceID, "false", "independent-source-beta", from}} {
			row := find(path(c, Span{bigEdge, 500000, 1000000}), test.id)
			if row == nil || !strings.Contains(row.DocumentJSON, `"closed":`+test.value) || !strings.Contains(row.DocumentJSON, test.source) || !strings.Contains(row.DocumentJSON, test.from) {
				t.Fatal("disagreement/provenance overwritten")
			}
		}
		t.Log("published exact partial/zero-radius/half-open/reverse/carriageway and independent conflicting provenance oracles passed")
	})
}
