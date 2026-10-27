//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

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
