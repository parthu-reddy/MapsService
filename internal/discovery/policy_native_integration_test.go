//go:build integration

package discovery

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
)

func testNativePolicy(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, input *ingestion.OSM, index *os.Root, service Service, request func(*testing.T, string, int, string) map[string]any) {
	const release = "00000000-0000-4000-8000-000000001101"
	evidence := map[string]any{}
	defer func() {
		b, _ := json.MarshalIndent(evidence, "", "  ")
		if e := os.WriteFile("/results/policy.json", b, 0600); e != nil {
			t.Error(e)
		}
	}()

	t.Run("CountryHintNeverExpandsProductFootprint", func(t *testing.T) {
		endpoint := "http://127.0.0.1:8080/search?format=jsonv2&addressdetails=1&countrycodes=in&limit=5&q=Outside+Test+Cafe"
		req, _ := http.NewRequestWithContext(ctx, "GET", endpoint, nil)
		response, e := (&http.Client{Timeout: 3 * time.Second}).Do(req)
		if e != nil {
			t.Fatal(e)
		}
		raw, e := io.ReadAll(io.LimitReader(response.Body, 1<<20))
		response.Body.Close()
		if e != nil || response.StatusCode != 200 {
			t.Fatal("native country hint", e)
		}
		var native []struct {
			ID      int64             `json:"osm_id"`
			Type    string            `json:"osm_type"`
			Address map[string]string `json:"address"`
		}
		if json.Unmarshal(raw, &native) != nil {
			t.Fatal("native country JSON")
		}
		found := false
		for _, row := range native {
			if row.ID == 110 && row.Type == "node" && row.Address["country_code"] == "in" {
				found = true
			}
		}
		if !found {
			t.Fatal("native hinted outside fixture absent", string(raw))
		}
		// Country membership is an engine hint. The independent service polygon
		// excludes77.8/13.2 even though the native country's assignment is India.
		forward := request(t, "/api/v1/search?q=Outside+Test+Cafe", 200, "")
		if len(forward["features"].([]any)) != 0 {
			t.Fatal("country admitted outside source")
		}
		request(t, "/api/v1/reverse?lon=77.8&lat=13.2", 422, "OUT_OF_COVERAGE")
		request(t, "/api/v1/features/osm:node:110", 422, "OUT_OF_COVERAGE")
		request(t, "/api/v1/search?q=Outside+Test+Cafe&countrycodes=in", 400, "MALFORMED_REQUEST")
		inside := request(t, "/api/v1/features/osm:node:103", 200, "")
		f := inside["features"].([]any)[0].(map[string]any)
		if f["name"] != nil || len(f["address"].(map[string]any)) != 0 {
			t.Fatal("invented missing address")
		}
		if !strings.Contains(fmt.Sprint(inside["interpretation"]), "unassessed") {
			t.Fatal("certainty omitted")
		}
		evidence["country_product_disagreement"] = map[string]any{"native_country_hint_response": json.RawMessage(raw), "native_country": "in", "excluded_source_id": "osm:node:110", "outside_point": []float64{77.8, 13.2}, "product_supported_bounds": []float64{77.59, 12.97, 77.62, 12.99}, "forward": forward, "inside_missing_fields": inside, "country_query_override_refused": true}
	})
	t.Run("PolicyLanguageFallbackAndStableIdentity", func(t *testing.T) {
		base := request(t, "/api/v1/features/osm:node:101", 200, "")
		var variants []any
		for _, c := range []struct{ lang, text, basis string }{{"kn-IN,en", "ಪರೀಕ್ಷಾ ಕೆಫೆ", "preferred_name"}, {"ta,hi,en", "परीक्षण कैफे", "preferred_name"}, {"ta", "Meridian Test Cafe", "source_name"}, {"EN", "Test Cafe", "preferred_name"}} {
			b := request(t, "/api/v1/features/osm:node:101?lang="+url.QueryEscape(c.lang), 200, "")
			f := b["features"].([]any)[0].(map[string]any)
			l := f["label"].(map[string]any)
			if l["text"] != c.text || l["basis"] != c.basis {
				t.Fatal(c, b)
			}
			original := base["features"].([]any)[0].(map[string]any)
			for _, k := range []string{"id", "name", "names", "geometry", "address"} {
				if !reflect.DeepEqual(f[k], original[k]) {
					t.Fatal("language altered source", k)
				}
			}
			variants = append(variants, b)
		}
		b := request(t, "/api/v1/features/osm:node:103?lang=kn", 200, "")
		f := b["features"].([]any)[0].(map[string]any)
		if f["label"].(map[string]any)["basis"] != "typed_identity" || f["name"] != nil || len(f["address"].(map[string]any)) != 0 {
			t.Fatal(b)
		}
		request(t, "/api/v1/search?q=012345&lang=en,en", 400, "INVALID_LANGUAGE")
		request(t, "/api/v1/reverse?lon=77.61&lat=12.98&lang=kn,hi,en,ta", 400, "INVALID_LANGUAGE")
		evidence["language_variants"] = variants
	})
	// Each coverage variant is built through the actual operator candidate path.
	// Geometry expectations below are authored independently of SQL predicates.
	candidate := func(t *testing.T, num int, geo string) *Store {
		t.Helper()
		id := fmt.Sprintf("00000000-0000-4000-8000-%012d", num)
		for _, sql := range []string{`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, `INSERT INTO spatial.postal_coverage SELECT $1,'policy-'||g.path[1]::text,'product_supported',public.ST_Multi(g.geom) FROM public.ST_Dump(public.ST_SetSRID(public.ST_GeomFromGeoJSON($2),4326)) g`} {
			args := []any{id}
			if bytes.Contains([]byte(sql), []byte("$2")) {
				args = append(args, geo)
			}
			if _, e := admin.Exec(ctx, sql, args...); e != nil {
				t.Fatal(e)
			}
		}
		if e := BuildCandidate(ctx, admin, id, id, input, index); e != nil {
			t.Fatal(e)
		}
		s, e := New(pool, id, service.Store.index, bytes.Repeat([]byte{42}, 32))
		if e != nil {
			t.Fatal(e)
		}
		return s
	}
	t.Run("PolicyCoverageHolesGapsWholeGeometryAndBorders", func(t *testing.T) {
		hole := candidate(t, 1131, `{"type":"MultiPolygon","coordinates":[[[[77.59,12.97],[77.62,12.97],[77.62,12.99],[77.59,12.99],[77.59,12.97]],[[77.6005,12.9795],[77.6005,12.9805],[77.6015,12.9805],[77.6015,12.9795],[77.6005,12.9795]]]]}`)
		_, e := hole.Detail(ctx, "osm:way:301")
		code(t, e, "OUT_OF_COVERAGE")
		// Political display envelope is deliberately larger; it cannot admit holes.
		_, e = admin.Exec(ctx, `INSERT INTO spatial.postal_coverage SELECT release_id,'display','political_display',public.ST_Multi(public.ST_MakeEnvelope(77,12,78,14,4326)) FROM spatial.postal_coverage WHERE release_id=$1`, release)
		if e != nil {
			t.Fatal(e)
		}
		_, e = hole.geocode(ctx, Native{}, "", &[2]float64{77.601, 12.98}, 1)
		code(t, e, "OUT_OF_COVERAGE")
		_, e = hole.POIs(ctx, POIQuery{Category: "amenity:cafe", Center: &[2]float64{77.601, 12.98}, Radius: 1000, Limit: 10})
		code(t, e, "OUT_OF_COVERAGE")
		gap := candidate(t, 1132, `{"type":"MultiPolygon","coordinates":[[[[77.59,12.97],[77.6,12.97],[77.6,12.99],[77.59,12.99],[77.59,12.97]]],[[[77.61,12.97],[77.62,12.97],[77.62,12.99],[77.61,12.99],[77.61,12.97]]]]}`)
		_, e = gap.Detail(ctx, "osm:way:301")
		code(t, e, "OUT_OF_COVERAGE")
		if _, e = gap.Detail(ctx, "osm:node:101"); e != nil {
			t.Fatal("inclusive edge rejected", e)
		}
		for _, c := range []struct {
			x, y float64
			want string
		}{{77.6, 12.98, "SEARCH_UNAVAILABLE"}, {77.60000001, 12.98, "OUT_OF_COVERAGE"}, {77.59999999, 12.98, "SEARCH_UNAVAILABLE"}, {77.59, 12.97, "SEARCH_UNAVAILABLE"}} {
			_, e = gap.geocode(ctx, Native{}, "", &[2]float64{c.x, c.y}, 1)
			code(t, e, c.want)
		}
		// Polygon endpoints/centre cannot replace a complete canonical-geometry check.
		poly := candidate(t, 1133, `{"type":"MultiPolygon","coordinates":[[[[77.59,12.97],[77.62,12.97],[77.62,12.99],[77.59,12.99],[77.59,12.97]],[[77.6031,12.9831],[77.6031,12.9832],[77.6032,12.9832],[77.6032,12.9831],[77.6031,12.9831]]]]}`)
		_, e = poly.Detail(ctx, "osm:way:101")
		code(t, e, "OUT_OF_COVERAGE")
		union := candidate(t, 1134, `{"type":"MultiPolygon","coordinates":[[[[77.59,12.97],[77.6,12.97],[77.6,12.99],[77.59,12.99],[77.59,12.97]]],[[[77.6,12.97],[77.62,12.97],[77.62,12.99],[77.6,12.99],[77.6,12.97]]]]}`)
		if _, e = union.Detail(ctx, "osm:way:301"); e != nil {
			t.Fatal("shared-region union rejected", e)
		}
		// A far-away query can never acquire an unrelated covered POI.
		_, e = gap.POIs(ctx, POIQuery{Category: "amenity:cafe", BBox: &[4]float64{77.7, 13.2, 77.71, 13.21}, Limit: 10})
		code(t, e, "OUT_OF_COVERAGE")
		evidence["coverage_expectations"] = []string{"hole and gap deny crossing line", "polygon interior hole denies whole polygon", "inclusive edge/corner and adjacent union pass", "political display does not expand support", "outside query rejected"}
	})
	t.Run("PolicyReverseCandidateOutsideCoverageAndHonestSemantics", func(t *testing.T) {
		narrow := candidate(t, 1135, `{"type":"MultiPolygon","coordinates":[[[[77.6101,12.9801],[77.6102,12.9801],[77.6102,12.9802],[77.6101,12.9802],[77.6101,12.9801]]]]}`)
		p := &[2]float64{77.61015, 12.98015}
		ids, _, e := service.Native.query(ctx, "", p, 1)
		if e != nil || len(ids) == 0 {
			t.Fatal("no real outside native candidate", ids, e)
		}
		v, e := narrow.geocode(ctx, service.Native, "", p, 1)
		if e != nil || len(v.(Page).Features) != 0 {
			t.Fatal("outside native result admitted", v, e)
		}
		b := request(t, "/api/v1/reverse?lon=77.61&lat=12.98&lang=kn", 200, "")
		i := b["interpretation"].(map[string]any)
		if i["method"] != "native_nearest_suitable_source" || i["address_verified"] != false || i["confidence"] != "unassessed" || i["ambiguity"] != "not_resolved" {
			t.Fatal(b)
		}
		evidence["reverse_response"] = b
		// Same-name results and missing address fields must retain uncertainty.
		b = request(t, "/api/v1/search?q="+url.QueryEscape("Meridian Test Cafe")+"&lang=kn", 200, "")
		if b["interpretation"].(map[string]any)["ambiguity"] != "not_resolved" {
			t.Fatal(b)
		}
		evidence["outside_reverse_native_ids"] = ids
		evidence["forward_ambiguity_response"] = b
		// Keep an independent HTTPS observation of the narrow candidate as well.
		svc := service
		svc.Store = narrow
		srv := httptest.NewTLSServer(Handler(svc))
		defer srv.Close()
		res, e := srv.Client().Get(srv.URL + "/api/v1/reverse?lon=77.61015&lat=12.98015")
		if e != nil {
			t.Fatal(e)
		}
		defer res.Body.Close()
		var body map[string]any
		if json.NewDecoder(res.Body).Decode(&body) != nil || res.StatusCode != 200 || len(body["features"].([]any)) != 0 {
			t.Fatal(body)
		}
		evidence["narrow_https_response"] = body
	})
	t.Run("PolicySecondLatitudeMetricAndLanguageCursor", func(t *testing.T) {
		var oracle struct {
			Distance float64 `json:"distance_m"`
		}
		raw, e := os.ReadFile("/acquired/second-distance.json")
		if e != nil || json.Unmarshal(raw, &oracle) != nil {
			t.Fatal(e)
		}
		q := POIQuery{Category: "amenity:cafe", Center: &[2]float64{77.6, 28.6}, Limit: 10}
		for _, delta := range []float64{-0.01, 0, 0.01} {
			q.Radius = oracle.Distance + delta
			v, e := service.Store.POIs(ctx, q)
			if e != nil {
				t.Fatal(e)
			}
			fs := v.(Page).Features
			if (len(fs) == 1) != (delta >= 0) {
				t.Fatal(delta, fs)
			}
			if len(fs) > 0 && (*fs[0].Distance < oracle.Distance-0.001 || *fs[0].Distance > oracle.Distance+0.001) {
				t.Fatal(fs, oracle)
			}
		}
		base := "/api/v1/pois?category=amenity:cafe&bbox=77.59,12.97,77.62,12.99&limit=1"
		b := request(t, base+"&lang=kn,en", 200, "")
		token := b["next_cursor"].(string)
		request(t, base+"&lang=en,kn&cursor="+url.QueryEscape(token), 409, "STALE_SEARCH_CONTEXT")
		request(t, base+"&lang=KN,EN&cursor="+url.QueryEscape(token), 200, "")
		evidence["second_latitude_distance_m"] = oracle.Distance
	})
}
