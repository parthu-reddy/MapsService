//go:build integration

package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routeinspection"
	"mapsservice.local/maps/internal/routinggraph"
)

// Count actual driver calls without recording SQL or arguments. This duplicates
// no product instrumentation and keeps fixture documents out of system logs.
type profileDB struct {
	pool  *pgxpool.Pool
	calls int
}
type profileTx struct {
	pgx.Tx
	owner *profileDB
}

func (d *profileDB) Begin(ctx context.Context) (pgx.Tx, error) {
	tx, e := d.pool.Begin(ctx)
	return profileTx{tx, d}, e
}
func (t profileTx) Query(ctx context.Context, sql string, args ...any) (pgx.Rows, error) {
	t.owner.calls++
	return t.Tx.Query(ctx, sql, args...)
}
func (t profileTx) QueryRow(ctx context.Context, sql string, args ...any) pgx.Row {
	t.owner.calls++
	return t.Tx.QueryRow(ctx, sql, args...)
}
func (t profileTx) Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error) {
	t.owner.calls++
	return t.Tx.Exec(ctx, sql, args...)
}

type profileRule struct {
	Edges map[string]bool `json:"edges"`
	From  int             `json:"from_ppm"`
	To    int             `json:"to_ppm"`
}

func (f *liveEnrichmentFixture) profileRepeatedRoute(t *testing.T, ctx context.Context, calculate func([]routinggraph.Point) DirectionSet, nativeCalls func() int32, nativeTimings func() []json.RawMessage) {
	t.Helper()
	points := make([]routinggraph.Point, routinggraph.RouteLocationLimit)
	for i := range points {
		points[i] = routinggraph.Point{Lon: 77.602, Lat: 13.11}
		if i%2 == 1 {
			points[i].Lon = 77.638
		}
	}
	nativeStart := len(nativeTimings())
	begin := time.Now()
	before := calculate(points)
	routeOnly := time.Since(begin)
	nativeOnly := nativeTimings()[nativeStart:]
	if len(before.Routes) != 1 || len(before.Routes[0].Legs) != 15 {
		t.Fatal("native repeated route missing")
	}
	var catalog roads.CatalogDocument
	if json.Unmarshal(f.bridge.Catalog().JSON(), &catalog) != nil {
		t.Fatal("catalog")
	}
	expected := map[string]profileRule{}
	for _, edge := range catalog.Edges {
		if edge.Forward {
			for _, r := range f.public[edge.OSMWay] {
				expected[r.ResourceID] = profileRule{map[string]bool{edge.ID: true}, 0, roads.FractionScale}
			}
		}
	}
	// Forty-three independently authored dense interval records on each corridor,
	// with both exact directed edges. A private record per corridor must stay out.
	for _, edge := range catalog.Edges {
		if !edge.Forward || (edge.OSMWay != "9002" && edge.OSMWay != "9003") {
			continue
		}
		anchors := [2]roads.Point{{77.615, 13.115}, {77.625, 13.115}}
		if edge.OSMWay == "9003" {
			anchors = [2]roads.Point{{77.615, 13.105}, {77.625, 13.105}}
		}
		selection, e := f.bridge.Catalog().Resolve(roads.Request{RoadID: edge.RoadID, Scope: "interval", Direction: "both", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: edge.ID, From: 250000, To: 750000}}, Anchors: anchors})
		if e != nil || selection.State() != "matched" {
			t.Fatal("dense selection", e)
		}
		section, e := f.store.CreateSection(ctx, f.saved.actor, "profile-section-"+edge.OSMWay, selection)
		if e != nil {
			t.Fatal(e)
		}
		ids := map[string]bool{}
		for _, other := range catalog.Edges {
			if other.RoadID == edge.RoadID {
				ids[other.ID] = true
			}
		}
		if len(ids) != 2 {
			t.Fatal("explicit opposite edges")
		}
		for i := 0; i < 44; i++ {
			raw := fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"owned_index":%d,"exact":0.123456789012345678901,"text":%q},"sources":["independent-profile-seed-11"]}`, section.ResourceID, i, strings.Repeat("dense", 600))
			document, e := metadata.DecodeRecord(strings.NewReader(raw))
			if e != nil {
				t.Fatal(e)
			}
			record, e := f.store.PutMetadata(ctx, f.saved.actor, "", fmt.Sprintf("profile-record-%s-%d", edge.OSMWay, i), 0, document)
			if e != nil {
				t.Fatal(e)
			}
			if i == 43 {
				continue
			}
			record, e = f.store.PublishMetadata(ctx, f.saved.actor, record.ResourceID, fmt.Sprintf("profile-publish-%s-%d", edge.OSMWay, i), record.Revision, true)
			if e != nil {
				t.Fatal(e)
			}
			expected[record.ResourceID] = profileRule{ids, 250000, 750000}
		}
	}
	nativeStart = len(nativeTimings())
	begin = time.Now()
	after := calculate(points)
	routeWith := time.Since(begin)
	nativeWith := nativeTimings()[nativeStart:]
	if !bytes.Equal(stableDirectionSet(before), stableDirectionSet(after)) {
		t.Fatal("dense metadata changed native geometry/ETA")
	}
	lease, e := f.pool.Pin(after.Routes[0].GraphRelease)
	if e != nil {
		t.Fatal(e)
	}
	begin = time.Now()
	path, e := f.bridge.Direction(ctx, lease, after.Routes[0], routinggraph.ProfileOptions{Profile: "car"})
	verification := time.Since(begin)
	if e != nil {
		t.Fatal(e)
	}
	// Independent native walk cardinality and repeated-edge assertions; a synthetic
	// long catalogue alone is insufficient for this original route benchmark.
	counts := map[string]int{}
	for _, walk := range after.Routes[0].EdgeWalks {
		for _, edge := range walk {
			counts[edge.ID]++
		}
	}
	repeated := 0
	for _, n := range counts {
		if n > 1 {
			repeated += n - 1
		}
	}
	if len(path.Spans) < 40 || repeated < 25 {
		t.Fatal("not a long repeated native path", len(path.Spans), repeated)
	}
	oracle := map[string][]metadata.Match{}
	for id, rule := range expected {
		matches := []metadata.Match{}
		for i, span := range path.Spans {
			if !rule.Edges[span.EdgeID] {
				continue
			}
			lo, hi := min(span.From, span.To), max(span.From, span.To)
			lo = max(lo, rule.From)
			hi = min(hi, rule.To)
			if lo >= hi {
				continue
			}
			from, to := lo, hi
			if span.From > span.To {
				from, to = hi, lo
			}
			matches = append(matches, metadata.Match{Kind: "road_interval", Sequence: i, EdgeID: span.EdgeID, From: from, To: to})
		}
		if len(matches) > 0 {
			oracle[id] = matches
		}
	}
	if len(oracle) < 45 {
		t.Fatal("dense allowed oracle", len(oracle))
	}
	measuredDB := &profileDB{pool: f.saved.pool}
	store := roads.NewStore(measuredDB, f.bridge.Catalog())
	short := path
	short.Spans = append([]roads.Span(nil), path.Spans[:3]...)
	if _, e := store.Enrich(ctx, nil, short, time.Now(), ""); e != nil {
		t.Fatal(e)
	}
	shortCalls := measuredDB.calls
	measuredDB.calls = 0
	nativeBefore := nativeCalls()
	begin = time.Now()
	first, e := store.Enrich(ctx, nil, path, time.Now(), "")
	incremental := time.Since(begin)
	longCalls := measuredDB.calls
	if e != nil || !first.Truncated || len(first.Items) != 20 || shortCalls != longCalls || longCalls > 8 || nativeBefore != nativeCalls() {
		t.Fatal("unbounded SQL/engine fan-out", e, shortCalls, longCalls)
	}
	// Actual signed transport pagination re-resolves the server-owned calculation
	// and verifies its native trace on each page; raw client paths are never used.
	reader := routeinspection.Native(f.saved.staged, f.pool, f.bridge, store)
	handler, e := inspection.Handler(bytes.Repeat([]byte{81}, 32), func(*http.Request) access.Identity { return nil }, map[string]inspection.Reader{"routes": reader})
	if e != nil {
		t.Fatal(e)
	}
	target := "/api/v1/inspection/routes/" + after.SaveSelection + "/0"
	cursor := ""
	firstCursor := ""
	seen := map[string]bool{}
	pages := []map[string]any{}
	effective := ""
	var total time.Duration
	for page := 0; page < 10; page++ {
		endpoint := target
		if cursor != "" {
			endpoint += "?cursor=" + url.QueryEscape(cursor)
		}
		measuredDB.calls = 0
		begin = time.Now()
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest("GET", endpoint, nil))
		elapsed := time.Since(begin)
		total += elapsed
		var body metadata.Enrichment
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &body) != nil || w.Body.Len() > metadata.EnrichmentBytes || measuredDB.calls != longCalls {
			t.Fatal("HTTP page budget", w.Code, measuredDB.calls)
		}
		if effective == "" {
			effective = body.At
		}
		if body.At != effective {
			t.Fatal("cursor effective time drift")
		}
		for _, item := range body.Items {
			want, ok := oracle[item.ID]
			if !ok || seen[item.ID] || !reflect.DeepEqual(item.Matches, want) || !strings.Contains(item.DocumentJSON, "0.123456789012345678901") {
				t.Fatal("record/occurrence/value/privacy oracle", item.ID)
			}
			seen[item.ID] = true
		}
		pages = append(pages, map[string]any{"items": len(body.Items), "bytes": w.Body.Len(), "driver_calls": measuredDB.calls, "duration_ms": float64(elapsed) / float64(time.Millisecond), "truncated": body.Truncated})
		if !body.Truncated {
			if body.NextAfter != "" {
				t.Fatal("terminal cursor")
			}
			break
		}
		if body.NextAfter == "" || body.NextAfter == cursor || page == 9 {
			t.Fatal("lost continuation")
		}
		cursor = body.NextAfter
		if firstCursor == "" {
			firstCursor = cursor
		}
	}
	if len(seen) != len(oracle) || len(pages) < 3 {
		t.Fatal("pagination lost allowed records", len(seen), len(oracle), len(pages))
	}
	for _, endpoint := range []string{target + "?cursor=" + url.QueryEscape("x"+firstCursor), strings.TrimSuffix(target, "/0") + "/1?cursor=" + url.QueryEscape(firstCursor)} {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest("GET", endpoint, nil))
		if w.Code != 400 {
			t.Fatal("tampered/cross-target cursor accepted", w.Code)
		}
	}
	encodedBefore, _ := json.Marshal(after)
	if !bytes.Equal(stableDirectionSet(before), stableDirectionSet(after)) {
		t.Fatal("enrichment mutated native result")
	}
	result := map[string]any{"status": "passed", "errors": []string{}, "seed": 11, "graph": path.Graph, "profile": path.Profile, "catalog_sha256": path.CatalogSHA256, "locations": points, "native_route": json.RawMessage(encodedBefore), "path": path, "record_rules": expected, "expected_occurrences": oracle, "published_records": len(expected), "allowed_records": len(oracle), "repeated_traversals": repeated, "native_route_only_ms": float64(routeOnly) / float64(time.Millisecond), "native_route_with_metadata_ms": float64(routeWith) / float64(time.Millisecond), "native_transport_observations": nativeTimings(), "route_only_native_transport": nativeOnly, "route_with_metadata_native_transport": nativeWith, "native_path_verification_ms": float64(verification) / float64(time.Millisecond), "incremental_enrichment_ms": float64(incremental) / float64(time.Millisecond), "short_path_spans": len(short.Spans), "long_path_spans": len(path.Spans), "short_driver_calls": shortCalls, "long_driver_calls": longCalls, "direct_enrichment_native_calls": 0, "http_pages": pages, "http_total_ms": float64(total) / float64(time.Millisecond), "complete_allowed_ids": seen, "signed_cursor_tamper_and_target_refused": true, "route_geometry_eta_unchanged": true, "scope": "Same graph/seed actual native repeated route and dense PostGIS records, bounded diagnostic; no rated capacity or Java identity/source/deployed acceptance"}
	raw, e := json.MarshalIndent(result, "", "  ")
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile("/results/metadata-route-profile.json", raw, 0600); e != nil {
		t.Fatal(e)
	}
}
