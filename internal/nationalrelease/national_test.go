package nationalrelease

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"log/slog"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"reflect"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/postalgeometry"
	"mapsservice.local/maps/internal/releasebootstrap"
	"mapsservice.local/maps/internal/suggest"
)

func square(code string, x0, y0, x1, y1 float64) string {
	return fmt.Sprintf(`{"type":"Feature","properties":{"Pincode":%q},"geometry":{"type":"Polygon","coordinates":[[[%v,%v],[%v,%v],[%v,%v],[%v,%v],[%v,%v]]]}}`,
		code, x0, y0, x1, y0, x1, y1, x0, y1, x0, y0)
}

// Three PINs: 560001 and 560002 share the edge lon=77.1; 560003 touches 560002 at one corner only.
func postalFixture(t *testing.T, contacts map[string][]Contact) (PostalConfig, string) {
	t.Helper()
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	source := filepath.Join(root, "boundaries.geojson")
	body := `{"type":"FeatureCollection","crs":{"type":"name","properties":{"name":"urn:ogc:def:crs:OGC:1.3:CRS84"}},"features":[` +
		square("560001", 77, 12, 77.1, 12.1) + "," + square("560002", 77.1, 12, 77.2, 12.1) + "," + square("560003", 77.2, 12.1, 77.3, 12.2) + "]}"
	if err = os.WriteFile(source, []byte(body), 0600); err != nil {
		t.Fatal(err)
	}
	m, err := postalgeometry.Inspect(context.Background(), source, digest.Hex([]byte(body)))
	if err != nil {
		t.Fatal(err)
	}
	index, _ := json.Marshal(m)
	indexPath := filepath.Join(root, "index.json")
	_ = os.WriteFile(indexPath, index, 0600)
	if contacts == nil {
		border := 12.1 - 12.0
		metres := border * math.Pi / 180 * 6371008.8
		contacts = map[string][]Contact{
			"560001": {{"560002", "EDGE_NEIGHBOUR", metres}},
			"560002": {{"560001", "EDGE_NEIGHBOUR", metres}, {"560003", "POINT_CONTACT", 0}},
			"560003": {{"560002", "POINT_CONTACT", 0}},
		}
	}
	adjacency, _ := json.Marshal(Adjacency{Version: 1, Algorithm: AdjacencyAlgorithm, SourceSHA: m.SourceSHA, IndexSHA: digest.Hex(index), Contacts: contacts})
	adjacencyPath := filepath.Join(root, "adjacency.json")
	_ = os.WriteFile(adjacencyPath, adjacency, 0600)
	return PostalConfig{Geometry: postalgeometry.Config{Source: source, Index: indexPath, IndexSHA: digest.Hex(index)}, Adjacency: adjacencyPath, AdjacencySHA: digest.Hex(adjacency)}, root
}

func get(t *testing.T, h http.Handler, path string) (int, map[string]any) {
	t.Helper()
	w := httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
	var v map[string]any
	_ = json.Unmarshal(w.Body.Bytes(), &v)
	return w.Code, v
}

func errorCode(v map[string]any) string {
	e, _ := v["error"].(map[string]any)
	s, _ := e["code"].(string)
	return s
}

func TestPostalLookupNeighboursAndPoints(t *testing.T) {
	c, _ := postalFixture(t, nil)
	p, err := openPostal(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	defer p.Close()
	status, code := get(t, p, "/560002")
	if status != 200 || code["state"] != "AVAILABLE" || code["dataset_complete"] != true || code["geometry_available"] != true {
		t.Fatal("lookup", status, code)
	}
	release := code["release"].(map[string]any)["release_id"].(string)
	if status, v := get(t, p, "/999999"); status != 404 || errorCode(v) != "UNKNOWN_POSTAL_CODE" {
		t.Fatal("unknown PIN", status, v)
	}
	if status, v := get(t, p, "/560002/geometry?release_id="+release); status != 200 || v["id"] != "IN:560002" {
		t.Fatal("geometry", status, v)
	}
	if status, v := get(t, p, "/560002/geometry?release_id=00000000-0000-0000-0000-000000000000"); status != 409 || errorCode(v) != "RELEASE_MISMATCH" {
		t.Fatal("release mismatch", status, v)
	}
	codes := func(v map[string]any) []string {
		out := []string{}
		for _, f := range v["features"].([]any) {
			props := f.(map[string]any)["properties"].(map[string]any)
			out = append(out, props["postal_code"].(string)+":"+props["relation"].(string))
		}
		return out
	}
	status, page := get(t, p, "/560002/neighbors?release_id="+release+"&include_corners=false&include_geometry=true&format=geojson&limit=16")
	if status != 200 || fmt.Sprint(codes(page)) != "[560001:EDGE_NEIGHBOUR]" || page["total_count"] != 1.0 || page["complete"] != true || page["next_cursor"] != nil {
		t.Fatal("edge neighbours", status, page)
	}
	// One per page with corners: the cursor carries the offset, bound to PIN and corner choice.
	status, page = get(t, p, "/560002/neighbors?release_id="+release+"&include_corners=true&limit=1")
	if status != 200 || fmt.Sprint(codes(page)) != "[560001:EDGE_NEIGHBOUR]" || page["total_count"] != 2.0 {
		t.Fatal("first page", status, page)
	}
	cursor := page["next_cursor"].(string)
	status, page = get(t, p, "/560002/neighbors?release_id="+release+"&include_corners=true&limit=1&cursor="+cursor)
	if status != 200 || fmt.Sprint(codes(page)) != "[560003:POINT_CONTACT]" || page["next_cursor"] != nil {
		t.Fatal("second page", status, page)
	}
	for _, bad := range []string{"1.000000000000000000000000", strings.Replace(cursor, "1.", "2.", 1), cursor + "0"} {
		if status, _ := get(t, p, "/560002/neighbors?release_id="+release+"&include_corners=true&limit=1&cursor="+bad); status != 400 {
			t.Fatal("forged cursor accepted", bad)
		}
	}
	if status, _ := get(t, p, "/560001/neighbors?release_id="+release+"&include_corners=true&limit=1&cursor="+cursor); status != 400 {
		t.Fatal("cursor reused for another PIN")
	}
	for path, want := range map[string]string{
		"/at-point?lon=77.05&lat=12.05": "MATCH:560001",
		"/at-point?lon=77.1&lat=12.05":  "AMBIGUOUS_MATCH:560001,560002",
		"/at-point?lon=78.5&lat=20":     "COMPLETE_EMPTY:",
		"/at-point?lon=10&lat=10":       "OUT_OF_COVERAGE:",
	} {
		status, v := get(t, p, path)
		matches := []string{}
		for _, m := range v["matches"].([]any) {
			matches = append(matches, m.(map[string]any)["postal_code"].(string))
		}
		if got := fmt.Sprint(v["state"]) + ":" + strings.Join(matches, ","); status != 200 || got != want {
			t.Fatalf("%s: %d %s", path, status, got)
		}
	}
	if status, _ := get(t, p, "/at-point?lon=77&lat=12&x=1"); status != 400 {
		t.Fatal("unknown parameter accepted")
	}
}

// The adjacency table must be the one built from these polygons: hash, symmetry,
// relation shape and the PIN set are all enforced at open.
func TestAdjacencyRefusals(t *testing.T) {
	for name, contacts := range map[string]map[string][]Contact{
		"one_sided":     {"560001": {{"560002", "EDGE_NEIGHBOUR", 5}}},
		"relation":      {"560001": {{"560002", "EDGE_NEIGHBOUR", 5}}, "560002": {{"560001", "POINT_CONTACT", 0}}},
		"zero_border":   {"560001": {{"560002", "EDGE_NEIGHBOUR", 0}}, "560002": {{"560001", "EDGE_NEIGHBOUR", 0}}},
		"unknown_pin":   {"560001": {{"110001", "POINT_CONTACT", 0}}, "110001": {{"560001", "POINT_CONTACT", 0}}},
		"self":          {"560001": {{"560001", "POINT_CONTACT", 0}}},
		"unsorted_list": {"560002": {{"560003", "POINT_CONTACT", 0}, {"560001", "POINT_CONTACT", 0}}, "560001": {{"560002", "POINT_CONTACT", 0}}, "560003": {{"560002", "POINT_CONTACT", 0}}},
	} {
		c, _ := postalFixture(t, contacts)
		if p, err := openPostal(context.Background(), c); err == nil {
			p.Close()
			t.Fatal(name, "accepted")
		}
	}
	c, _ := postalFixture(t, nil)
	c.AdjacencySHA = strings.Repeat("0", 64)
	if p, err := openPostal(context.Background(), c); err == nil {
		p.Close()
		t.Fatal("adjacency hash not enforced")
	}
}

// engineAnswers are Nominatim 5.3.2 jsonv2 answers by request path and query (shapes recorded from the national build,
// testdata/nominatim). The fake serves them as recorded, cut to the limit asked for.
func geocoderFixture(t *testing.T, root string, answers map[string]string) SearchConfig {
	t.Helper()
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		key := r.URL.Path
		switch r.URL.Path {
		case "/search":
			key += "?" + r.URL.Query().Get("q")
		case "/lookup":
			key += "?" + r.URL.Query().Get("osm_ids")
		case "/reverse":
			key += "?" + r.URL.Query().Get("lon") + "," + r.URL.Query().Get("lat")
		}
		body, ok := answers[key]
		if !ok {
			http.Error(w, "unexpected "+key, 500)
			return
		}
		if limit, e := strconv.Atoi(r.URL.Query().Get("limit")); e == nil {
			var rows []json.RawMessage
			if json.Unmarshal([]byte(body), &rows) == nil && len(rows) > limit {
				cut, _ := json.Marshal(rows[:limit])
				body = string(cut)
			}
		}
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		_, _ = w.Write([]byte(body))
	}))
	t.Cleanup(engine.Close)
	manifest, _ := json.Marshal(SearchManifest{Version: 1, SourceSHA: strings.Repeat("c", 64), RecipeSHA: strings.Repeat("d", 64), EngineVersion: EngineVersion, PlacexRows: 10, SearchRows: 9, DatabaseBytes: 1})
	path := filepath.Join(root, "search-manifest.json")
	_ = os.WriteFile(path, manifest, 0600)
	return SearchConfig{EngineURL: engine.URL, Manifest: path, ManifestSHA: digest.Hex(manifest)}
}

func readAnswers(t *testing.T) map[string]string {
	t.Helper()
	raw, err := os.ReadFile("testdata/nominatim/answers.json")
	if err != nil {
		t.Fatal(err)
	}
	var answers map[string]json.RawMessage
	if err = json.Unmarshal(raw, &answers); err != nil {
		t.Fatal(err)
	}
	out := map[string]string{}
	for k, v := range answers {
		out[k] = string(v)
	}
	return out
}

func TestSearchAddressesPinsAndRefusals(t *testing.T) {
	c, root := postalFixture(t, nil)
	p, err := openPostal(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	defer p.Close()
	answers := readAnswers(t)
	g, err := openGeocoder(context.Background(), geocoderFixture(t, root, answers), strings.Repeat("c", 64))
	if err != nil {
		t.Fatal(err)
	}
	s := &searchService{geocoder: g, postal: p, gate: make(chan struct{}, 1)}
	status, v := get(t, s, "/search?q=MG%20Road%2C%20Bengaluru&limit=5&lang=en")
	features, _ := v["features"].([]any)
	if status != 200 || len(features) == 0 {
		t.Fatal("address", status, v)
	}
	first := features[0].(map[string]any)
	if first["id"] != "osm:"+first["osm_type"].(string)+":"+first["osm_id"].(string) || first["geometry"].(map[string]any)["type"] != "Point" ||
		first["supported_coverage"] != true || first["label"].(map[string]any)["text"] == "" || first["address"].(map[string]any)["addr:state"] != "Karnataka" {
		t.Fatal("address feature shape", first)
	}
	release := v["release"].(map[string]any)
	if release["index_release"] != "sha256:"+g.release.PreparedSHA || release["production_admitted"] != false {
		t.Fatal("release", release)
	}
	if status, d := get(t, s, "/features/"+first["id"].(string)+"?lang=en"); status != 200 || len(d["features"].([]any)) != 1 ||
		d["features"].([]any)[0].(map[string]any)["label"].(map[string]any)["text"] != first["label"].(map[string]any)["text"] {
		t.Fatal("detail differs from the search result", status, d)
	}
	if status, v = get(t, s, "/features/osm:node:1"); status != 404 || errorCode(v) != "FEATURE_UNAVAILABLE" {
		t.Fatal("missing feature", status, v)
	}
	if status, v = get(t, s, "/features/osm:area:1"); status != 400 {
		t.Fatal("invalid feature id", status, v)
	}
	if status, v = get(t, s, "/pois?lon=77.5946&lat=12.9716&radius_m=1000&category=amenity:cafe&limit=10"); status == 200 {
		t.Fatal("the places around a point are read with /places", status, v)
	}
	if status, v = get(t, s, "/reverse?lon=77.5946&lat=12.9716"); status != 200 || len(v["features"].([]any)) != 1 {
		t.Fatal("reverse", status, v)
	}
	if status, v = get(t, s, "/reverse?lon=93&lat=8"); status != 200 || len(v["features"].([]any)) != 0 {
		t.Fatal("reverse with nothing near", status, v)
	}
	if status, v = get(t, s, "/search?q=560003"); status != 200 || v["kind"] != "pin" {
		t.Fatal("PIN", status, v)
	}
	if status, v = get(t, s, "/search?q=110001"); status != 404 || errorCode(v) != "UNKNOWN_POSTAL_CODE" {
		t.Fatal("unknown PIN", status, v)
	}
	if status, v = get(t, s, "/search?q=lonlat:77.05,12.05"); status != 200 || v["kind"] != "coordinate" || v["postal"].(map[string]any)["state"] != "MATCH" {
		t.Fatal("coordinate", status, v)
	}
	if status, v = get(t, s, "/search?q=lonlat:10,10"); status != 422 || errorCode(v) != "OUT_OF_COVERAGE" {
		t.Fatal("coordinate outside India", status, v)
	}
	if status, _ = get(t, s, "/search?q=x&bad=1"); status != 400 {
		t.Fatal("unknown parameter accepted")
	}
	s.gate <- struct{}{}
	if status, v = get(t, s, "/search?q=MG%20Road%2C%20Bengaluru"); status != 429 || errorCode(v) != "SEARCH_BUSY" {
		t.Fatal("busy gate", status, v)
	}
}

// The engine answers in the browser's shape or not at all: a row without an OSM identity is dropped, a malformed row
// fails the whole answer, and a manifest naming another source or a changed manifest file refuses to start.
func TestGeocoderRefusals(t *testing.T) {
	_, root := postalFixture(t, nil)
	answers := readAnswers(t)
	config := geocoderFixture(t, root, answers)
	if _, err := openGeocoder(context.Background(), config, strings.Repeat("e", 64)); err == nil {
		t.Fatal("manifest of another source accepted")
	}
	changed := config
	changed.ManifestSHA = strings.Repeat("0", 64)
	if _, err := openGeocoder(context.Background(), changed, strings.Repeat("c", 64)); err == nil {
		t.Fatal("manifest hash not enforced")
	}
	if _, ok, err := feature(place{Category: "place", Type: "country"}); ok || err != nil {
		t.Fatal("identity-less fallback row not dropped", ok, err)
	}
	if _, _, err := feature(place{OSMType: "area", OSMID: 1, Lat: "12", Lon: "77"}); err == nil {
		t.Fatal("unknown OSM type accepted")
	}
	if _, _, err := feature(place{OSMType: "node", OSMID: 1, Lat: "x", Lon: "77"}); err == nil {
		t.Fatal("malformed coordinate accepted")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Millisecond)
	defer cancel()
	down := config
	down.EngineURL = "http://127.0.0.1:1"
	if _, err := openGeocoder(ctx, down, strings.Repeat("c", 64)); err == nil {
		t.Fatal("unreachable engine accepted")
	}
}

type roundTrip func(*http.Request) (*http.Response, error)

func (f roundTrip) RoundTrip(r *http.Request) (*http.Response, error) { return f(r) }

// A place's details are the seven checked OpenStreetMap facts. Only a lookup asks for them and returns them; a value
// that fails its rule is dropped and never fails the answer.
func TestPlaceDetailsAreCheckedAndLookupOnly(t *testing.T) {
	_, root := postalFixture(t, nil)
	answers := readAnswers(t)
	const searchKey = "/search?MG Road, Bengaluru"
	var rows []map[string]any
	d := json.NewDecoder(strings.NewReader(answers[searchKey]))
	d.UseNumber()
	if err := d.Decode(&rows); err != nil || len(rows) == 0 {
		t.Fatal("recorded search answer", err)
	}
	row := rows[0]
	kind := fmt.Sprint(row["osm_type"])
	id := fmt.Sprintf("osm:%s:%v", kind, row["osm_id"])
	lookupKey := fmt.Sprintf("/lookup?%s%v", osmType[kind], row["osm_id"])
	// answer makes the engine give this row, with these extratags, to both the lookup and the search.
	answer := func(extratags ...any) {
		delete(row, "extratags")
		if len(extratags) == 1 {
			row["extratags"] = extratags[0]
		}
		raw, _ := json.Marshal([]any{row})
		answers[lookupKey], answers[searchKey] = string(raw), string(raw)
	}
	answer()
	g, err := openGeocoder(context.Background(), geocoderFixture(t, root, answers), strings.Repeat("c", 64))
	if err != nil {
		t.Fatal(err)
	}
	asked := map[string]string{}
	next := g.client.Transport
	g.client.Transport = roundTrip(func(r *http.Request) (*http.Response, error) {
		asked[r.URL.Path] = r.URL.Query().Get("extratags")
		return next.RoundTrip(r)
	})
	lookup := func() map[string]string {
		t.Helper()
		page, err := g.Lookup(context.Background(), id, "en")
		if err != nil || len(page.Features) != 1 {
			t.Fatal("lookup", err, page)
		}
		return page.Features[0].Details
	}
	check := func(name string, tags map[string]any, want map[string]string) {
		t.Helper()
		answer(tags)
		if got := lookup(); !reflect.DeepEqual(got, want) {
			t.Fatalf("%s: got %q want %q", name, got, want)
		}
	}
	one := func(key, value string) map[string]any { return map[string]any{key: value} }

	every := map[string]string{"opening_hours": "Mo-Su 09:00-22:00", "phone": "+91 (80) 2345-67.89", "website": "https://example.com/menu?a=1#b",
		"wheelchair": "limited", "cuisine": "indian;chinese", "brand": "Café Coffee Day", "operator": "ಬಿಬಿಎಂಪಿ"}
	tags := map[string]any{"email": "a@example.com", "fax": "+918023456789"}
	for k, v := range every {
		tags[k] = " " + v + " "
	}
	check("every key, trimmed, others left out", tags, every)

	for _, v := range []string{"yes", "no", "limited", "designated"} {
		check("wheelchair "+v, one("wheelchair", v), map[string]string{"wheelchair": v})
	}
	for _, v := range []string{"123456", "+123456789012345", "080-2345 6789", "(080) 2345 6789", "+91.80.2345.6789", "91 (80) 2345 6789"} {
		check("phone "+v, one("phone", v), map[string]string{"phone": v})
	}
	for _, v := range []string{"https://example.com", "https://www.example.co.in:8443/a%20b?q=https://x.example/@y", "https://ಉದಾಹರಣೆ.ಭಾರತ/"} {
		check("website "+v, one("website", v), map[string]string{"website": v})
	}
	long := strings.Repeat("é", 128)
	check("256 bytes", one("brand", long), map[string]string{"brand": long})

	for key, values := range map[string][]string{
		"opening_hours": {"", "   ", long + "x", "Mo\nTu", "Mo\x00", "Mo\u0085Tu", "Mo\ufffd"},
		"phone": {"12345", "1234567890123456", "++9180234567", "91+80234567", "((080) 2345 6789", "080 2345 6789 ext 2", "080/23456789",
			"+91 80 2345 6789,+91 80 2345 6780", "tel:+918023456789", "080\t23456789", "123456-", "phone", ";"},
		"website": {"http://example.com", "javascript:alert(1)", "JavaScript://example.com/%0Aalert(1)", "data:text/html,x", "//example.com",
			"example.com", "HTTPS://example.com", "https://", "https:///path", "https:example.com", "https://user@example.com",
			"https://user:secret@example.com", "https://@example.com", "https://exa mple.com", "https://example.com/a b", "https://example.com\\@evil.example",
			"https://example.com/\u00a0x", "https://exa<mple.com", "https://ex%61mple.com", "https://example.com/%zz", "https://example.com:port",
			"https://example.com;https://other.example/ x", "https://example.com/" + strings.Repeat("a", 240)},
		"wheelchair": {"Yes", "true", "partial", "yes;no"},
		"cuisine":    {long + "x"},
		"brand":      {"a\tb"},
		"operator":   {"a\x7fb"},
	} {
		for _, v := range values {
			check(key+" "+strconv.Quote(v), one(key, v), nil)
		}
	}
	check("first valid phone", one("phone", "call us; +91 80 2345 6789 ;+91 80 2345 6780"), map[string]string{"phone": "+91 80 2345 6789"})
	check("first valid phone of a long list", one("phone", strings.Repeat("080 23456789;", 40)), map[string]string{"phone": "080 23456789"})

	contact := map[string]any{"contact:phone": "+918023456789", "contact:website": "https://contact.example"}
	check("contact fallback when absent", contact, map[string]string{"phone": "+918023456789", "website": "https://contact.example"})
	contact["phone"], contact["website"] = "none", "http://plain.example"
	check("contact fallback when rejected", contact, map[string]string{"phone": "+918023456789", "website": "https://contact.example"})
	contact["phone"], contact["website"] = "080 23456789", "https://plain.example"
	check("own tag before contact", contact, map[string]string{"phone": "080 23456789", "website": "https://plain.example"})
	check("bad contact values", map[string]any{"contact:phone": "x", "contact:website": "http://contact.example"}, nil)
	check("non-string values", map[string]any{"phone": 91802345, "website": []any{"https://a.example"}, "wheelchair": true, "brand": map[string]any{}, "cuisine": nil, "operator": "BBMP"},
		map[string]string{"operator": "BBMP"})

	for name, tags := range map[string][]any{"absent": nil, "null": {nil}, "empty": {map[string]any{}}} {
		answer(tags...)
		if got := lookup(); got != nil {
			t.Fatal(name, "extratags gave details", got)
		}
	}
	answer(map[string]any{"cuisine": "indian", "website": "javascript:alert(1)"})
	s := &searchService{geocoder: g, gate: make(chan struct{}, 1)}
	status, v := get(t, s, "/features/"+id)
	if status != 200 || !reflect.DeepEqual(v["features"].([]any)[0].(map[string]any)["details"], map[string]any{"cuisine": "indian"}) {
		t.Fatal("details in the answer", status, v)
	}
	status, v = get(t, s, "/search?q=MG%20Road%2C%20Bengaluru&limit=5")
	found, _ := v["features"].([]any)
	if status != 200 || len(found) != 1 {
		t.Fatal("search", status, v)
	}
	if _, set := found[0].(map[string]any)["details"]; set {
		t.Fatal("search answered with details", found[0])
	}
	if _, err = g.Reverse(context.Background(), 77.5946, 12.9716, "en"); err != nil {
		t.Fatal(err)
	}
	if asked["/lookup"] != "1" || asked["/search"] != "" || asked["/reverse"] != "" {
		t.Fatal("extratags asked of the engine", asked)
	}
}

func TestConfigShape(t *testing.T) {
	c, root := postalFixture(t, nil)
	h := strings.Repeat("a", 64)
	valid := Config{Postal: c, Search: SearchConfig{EngineURL: "http://nominatim:8080", Manifest: filepath.Join(root, "manifest.json"), ManifestSHA: h}, BasemapRelease: h, AssetsURL: "http://assets:8793", OSMNotice: "© OpenStreetMap contributors, ODbL", PostalNotice: "PIN boundaries, CC0 1.0 licence"}
	valid.Routing.ServingFile, valid.Routing.ServingSHA, valid.Routing.Directory, valid.Routing.BuildSHA = "/d/s.json", h, "/d/g", h
	valid.Routing.AccessFile, valid.Routing.AccessSHA, valid.Routing.CorpusFile, valid.Routing.CorpusSHA = "/d/a.bin", h, "/d/c.json", h
	valid.Routing.QAFile, valid.Routing.QASHA, valid.Routing.EngineURL = "/d/q.json", h, "http://valhalla:8002"
	if !Valid(valid) {
		t.Fatal("valid configuration refused")
	}
	indexed := valid
	indexed.Suggest, indexed.OvertureNotice = &suggest.Config{Directory: "/d/index", ManifestSHA: h}, "Places: Overture Maps Foundation"
	if !Valid(indexed) {
		t.Fatal("configured suggest index refused")
	}
	for name, mutate := range map[string]func(*Config){
		"basemap":                  func(c *Config) { c.BasemapRelease = "x" },
		"assets":                   func(c *Config) { c.AssetsURL = "http://assets:8793/assets/" },
		"notice":                   func(c *Config) { c.OSMNotice = "short" },
		"newline":                  func(c *Config) { c.PostalNotice = "PIN boundaries\nCC0 1.0 licence" },
		"engine":                   func(c *Config) { c.Routing.EngineURL = "http://maps.example.com:8002" },
		"relative":                 func(c *Config) { c.Postal.Adjacency = "adjacency.json" },
		"search":                   func(c *Config) { c.Search.EngineURL = "http://nominatim:8080/search" },
		"manifest":                 func(c *Config) { c.Search.ManifestSHA = "x" },
		"suggest relative":         func(c *Config) { *c = indexed; c.Suggest = &suggest.Config{Directory: "index", ManifestSHA: h} },
		"suggest unclean":          func(c *Config) { *c = indexed; c.Suggest = &suggest.Config{Directory: "/d/../index", ManifestSHA: h} },
		"suggest hash":             func(c *Config) { *c = indexed; c.Suggest = &suggest.Config{Directory: "/d/index", ManifestSHA: "x"} },
		"suggest empty":            func(c *Config) { *c = indexed; c.Suggest = &suggest.Config{} },
		"index without its credit": func(c *Config) { *c = indexed; c.OvertureNotice = "" },
		"credit without its index": func(c *Config) { c.OvertureNotice = indexed.OvertureNotice },
	} {
		c := valid
		mutate(&c)
		if Valid(c) {
			t.Fatal(name, "accepted")
		}
	}
}

// Every derived release id must have the RFC 4122 version-4 shape the browser enforces (apps/web/src/map/directions.ts
// checks coverage_source_release_id with this pattern). The OSM India digest is the live case that failed on 3 Dec 2026.
func TestUUIDOfIsVersion4(t *testing.T) {
	v4 := regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`)
	for _, h := range []string{"ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06", strings.Repeat("0", 64), strings.Repeat("f", 64)} {
		if id := uuidOf(h); !v4.MatchString(id) || id[:8] != h[:8] || id[24:] != h[20:32] {
			t.Fatal(h, id)
		}
	}
	if a, b := uuidOf(strings.Repeat("1", 64)), uuidOf(strings.Repeat("2", 64)); a == b {
		t.Fatal("distinct digests share an id", a)
	}
}

// The startup document names the source each notice covers.
func TestBootstrapNoticesAndOptions(t *testing.T) {
	h, osm, pin := strings.Repeat("a", 64), strings.Repeat("b", 64), strings.Repeat("c", 64)
	c := Config{BasemapRelease: h, AssetsURL: "http://assets:8793", OSMNotice: "© OpenStreetMap contributors, ODbL", PostalNotice: "PIN boundaries, CC0 1.0 licence"}
	config := suggestIndex(t, osm, canaryRows)
	index, err := openSuggest(context.Background(), &config, osm)
	if err != nil {
		t.Fatal(err)
	}
	defer index.Close()
	c.OvertureNotice = "Places: Overture Maps Foundation"
	if open, err := bootstrapConfig(c, http.NotFoundHandler(), osm, pin, index); err != nil || !open.Suggest || len(open.Notices) != 3 ||
		!reflect.DeepEqual(open.Notices[2], releasebootstrap.Notice{Services: []string{"search"}, Text: c.OvertureNotice, SourceSHA256: strings.Repeat("d", 64)}) {
		t.Fatal("an open index is not announced and credited", err, open.Notices)
	}
	got, err := bootstrapConfig(c, http.NotFoundHandler(), osm, pin, nil)
	if err == nil && got.Suggest {
		t.Fatal("an absent index is announced")
	}
	if err != nil || got.Base != Base || got.Assets == nil || len(got.Notices) != 2 {
		t.Fatal(err, got)
	}
	if got.Notices[0].Text != c.OSMNotice || got.Notices[0].SourceSHA256 != osm || got.Notices[1].Text != c.PostalNotice || got.Notices[1].SourceSHA256 != pin {
		t.Fatal("notices", got.Notices)
	}
	if o := got.SearchOptions; o.Scope != "country_development" || o.PostalNeighbors != AdjacencyAlgorithm || o.ProductionAdmitted || o.SearchSource != nil {
		t.Fatal("options", *o)
	}
}

// suggestIndex builds a real index from rows, as cmd/maps-suggest-build does from the exports.
func suggestIndex(t testing.TB, source string, rows []suggest.Row) suggest.Config {
	t.Helper()
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	identity := suggest.Identity{Source: source}
	if slices.ContainsFunc(rows, func(r suggest.Row) bool { return strings.HasPrefix(r.ID, "overture:") }) {
		identity.Overture = strings.Repeat("d", 64)
	}
	if _, err = suggest.Build(context.Background(), dir, identity, func(yield func(suggest.Row) error) error {
		for _, r := range rows {
			if e := yield(r); e != nil {
				return e
			}
		}
		return nil
	}, suggest.Options{}); err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile(filepath.Join(dir, suggest.ManifestFile))
	if err != nil {
		t.Fatal(err)
	}
	return suggest.Config{Directory: dir, ManifestSHA: digest.Hex(raw)}
}

var canaryRows = []suggest.Row{{ID: "osm:node:7", Category: "place:suburb", Importance: 0.3, Lon: 77.123456, Lat: 12.987654,
	Names: map[string]string{"name": "Zzqxcanary Nagar", "name:hi": "कैनरी नगर"}, Context: []string{"Bengaluru", "Karnataka"}},
	{ID: overtureID, Category: "amenity:ice_cream", Importance: 0.009, Lon: 77.59, Lat: 12.97, Names: map[string]string{"name": "Qqcanary Scoops", "name:hi": "स्कूप्स"},
		Context: []string{"4 Church Street", "Bengaluru", "Karnataka"}, Details: suggest.Details{Street: "4 Church Street, first floor", City: "Bengaluru", State: "Karnataka", Postcode: "560001", Website: "https://scoops.example/"}}}

const overtureID = "overture:0000049d-5431-44b2-8711-a2a83cd4d597"

// searchGeocoder is a geocoder over an engine that gives these answers.
func searchGeocoder(t *testing.T, answers map[string]string) *geocoder {
	t.Helper()
	_, root := postalFixture(t, nil)
	g, err := openGeocoder(context.Background(), geocoderFixture(t, root, answers), strings.Repeat("c", 64))
	if err != nil {
		t.Fatal(err)
	}
	return g
}

// suggestService is a search service over the three-PIN fixture and, when rows are given, a real index.
func suggestService(t *testing.T, rows []suggest.Row) *searchService {
	t.Helper()
	c, root := postalFixture(t, nil)
	p, err := openPostal(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(p.Close)
	g, err := openGeocoder(context.Background(), geocoderFixture(t, root, readAnswers(t)), strings.Repeat("c", 64))
	if err != nil {
		t.Fatal(err)
	}
	s := &searchService{geocoder: g, postal: p, gate: make(chan struct{}, 1), suggestGate: make(chan struct{}, 1), placesGate: make(chan struct{}, 1)}
	if rows != nil {
		config := suggestIndex(t, strings.Repeat("c", 64), rows)
		if s.suggest, err = openSuggest(context.Background(), &config, strings.Repeat("c", 64)); err != nil {
			t.Fatal(err)
		}
		t.Cleanup(s.suggest.Close)
	}
	return s
}

// captureLog records every line the package writes while the test runs.
func captureLog(t testing.TB, to io.Writer) {
	t.Helper()
	original := log
	log = slog.New(slog.NewJSONHandler(to, nil))
	t.Cleanup(func() { log = original })
}

func TestSuggestWithoutAnIndex(t *testing.T) {
	s := suggestService(t, nil)
	for _, path := range []string{"/suggest?q=zzq", "/suggest?q=560001", "/suggest?q=zzq&lon=77&lat=12&limit=3&lang=hi"} {
		if status, v := get(t, s, path); status != 503 || errorCode(v) != "SUGGEST_UNAVAILABLE" {
			t.Fatal(path, status, v)
		}
	}
	if status, v := get(t, s, "/search?q=560003"); status != 200 || v["kind"] != "pin" {
		t.Fatal("search must keep working", status, v)
	}
}

func TestSuggestPlacesPinsAndCoordinates(t *testing.T) {
	s := suggestService(t, canaryRows)
	items := func(path string) []any {
		t.Helper()
		status, v := get(t, s, path)
		list, ok := v["suggestions"].([]any)
		if status != 200 || !ok || v["exhaustive"] != false || len(v) != 3 {
			t.Fatal(path, status, v)
		}
		release, _ := json.Marshal(v["release"])
		want, _ := json.Marshal(s.geocoder.release)
		var a, b any
		_, _ = json.Unmarshal(release, &a), json.Unmarshal(want, &b)
		if !reflect.DeepEqual(a, b) {
			t.Fatal("release", string(release), string(want))
		}
		return list
	}
	expect := func(path, want string) {
		t.Helper()
		got, _ := json.Marshal(items(path))
		if string(got) != want {
			t.Fatalf("%s\n got %s\nwant %s", path, got, want)
		}
	}
	expect("/suggest?q=zzqx&lon=77.1&lat=12.9", `[{"category":"place:suburb","group":"","id":"osm:node:7","kind":"place","label":"Zzqxcanary Nagar","match":"exact","point":[77.123456,12.987654],"secondary":"Bengaluru, Karnataka"}]`)
	if got := items("/suggest?q=zzqx&lang=hi")[0].(map[string]any)["label"]; got != "कैनरी नगर" {
		t.Fatal("language", got)
	}
	expect("/suggest?q=560001", `[{"category":"","group":"","id":"pin:560001","kind":"pin_code","label":"560001","match":"exact","point":[77.05,12.05],"secondary":"PIN code"}]`)
	expect("/suggest?q=12.5%2C77.5", `[{"category":"","group":"","id":"lonlat:77.5,12.5","kind":"coordinate","label":"12.5, 77.5","match":"exact","point":[77.5,12.5],"secondary":""}]`)
	expect("/suggest?q=zzqxcanery", `[{"category":"place:suburb","group":"","id":"osm:node:7","kind":"place","label":"Zzqxcanary Nagar","match":"near","point":[77.123456,12.987654],"secondary":"Bengaluru, Karnataka"}]`)
	expect("/suggest?q=110001", `[]`)
	expect("/suggest?q=nothingmatches&limit=1", `[]`)
}

// A place of the index's OpenStreetMap rows that the engine's search missed is shown as the engine's own lookup gives
// it, once, so that opening it finds the same card.
func TestMissedOpenStreetMapPlacesInSearch(t *testing.T) {
	row := func(id, name, category string, lon float64) suggest.Row {
		return suggest.Row{ID: id, Category: category, Importance: .01, Lon: lon, Lat: 17.42, Names: map[string]string{"name": name}, Context: []string{"Gachibowli"}}
	}
	gym := "overture:aa00049d-5431-44b2-8711-a2a83cd4d597"
	answers := readAnswers(t)
	card := func(kind string, id int, name, category, value, lon string) string {
		return fmt.Sprintf(`{"osm_type":%q,"osm_id":%d,"lat":"17.42","lon":%q,"category":%q,"type":%q,"name":%q,"display_name":%q,"address":{"suburb":"Gachibowli"}}`,
			kind, id, lon, category, value, name, name+", Gachibowli, India")
	}
	// The engine finds the school, and nothing of the society. It does not hold way 6.
	answers["/search?qq orange county"] = "[" + card("way", 8, "Qq Orange County School", "amenity", "school", "78.3403") + "]"
	answers["/lookup?W5"] = "[" + card("way", 5, "Qq Orange County", "landuse", "residential", "78.3407") + "]"
	answers["/lookup?W5,W6"] = answers["/lookup?W5"]
	s := suggestService(t, []suggest.Row{canaryRows[1],
		row(gym, "Gym @Qq Orange County", "overture:gym", 78.3408), row("osm:way:5", "Qq Orange County", "landuse:residential", 78.3407),
		row("osm:way:6", "Qq Orange County Annexe", "landuse:residential", 78.36), row("osm:way:8", "Qq Orange County School", "amenity:school", 78.3403),
		row("osm:way:9", "Qq Orange County Road", "highway:residential", 78.34)})
	s.geocoder = searchGeocoder(t, answers)
	_, v := get(t, s, "/search?q=qq%20orange%20county&limit=10&lon=78.34&lat=17.42")
	got := []string{}
	for _, f := range v["features"].([]any) {
		got = append(got, f.(map[string]any)["id"].(string))
	}
	if !slices.Equal(got, []string{"osm:way:5", "osm:way:8", gym}) {
		t.Fatal("the society first, the engine's school once, the gym", got)
	}
	_, opened := get(t, s, "/features/osm:way:5")
	if !reflect.DeepEqual(opened["features"].([]any)[0], v["features"].([]any)[0]) {
		t.Fatal("the card differs from the result", opened, v)
	}
	// An engine that cannot look places up still answers the search.
	delete(answers, "/lookup?W5,W6")
	s.geocoder = searchGeocoder(t, answers)
	status, v := get(t, s, "/search?q=qq%20orange%20county&limit=10&lon=78.34&lat=17.42")
	if status != 200 || len(v["features"].([]any)) != 2 {
		t.Fatal("search without the lookup", status, v)
	}
}

// A search answers from the engine first, then adds the Overture places of the index; each opens by its own id.
func TestOverturePlacesInSearch(t *testing.T) {
	near := func(id, name string, lat float64) suggest.Row {
		return suggest.Row{ID: "overture:" + id + "00049d-5431-44b2-8711-a2a83cd4d597", Category: "overture:road", Importance: 0.009, Lon: 77.6, Lat: lat, Names: map[string]string{"name": name}}
	}
	plain := suggestService(t, nil)
	_, v := get(t, plain, "/search?q=MG%20Road%2C%20Bengaluru&limit=5")
	engine := v["features"].([]any)
	first := engine[0].(map[string]any)
	at := first["geometry"].(map[string]any)["coordinates"].([]any)
	repeated := near("aa", first["name"].(string), at[1].(float64))
	repeated.Lon = at[0].(float64)
	repeated.Names["alt_name"] = "MG Road, Bengaluru"
	rows := append([]suggest.Row{repeated}, canaryRows...)
	for i := range 6 {
		rows = append(rows, near(fmt.Sprintf("b%d", i), fmt.Sprintf("MG Road Bengaluru Shop %d", i), 13+float64(i)))
	}
	s := suggestService(t, rows)
	ids := func(path string) []string {
		t.Helper()
		status, v := get(t, s, path)
		if status != 200 {
			t.Fatal(path, status, v)
		}
		out := []string{}
		for _, f := range v["features"].([]any) {
			out = append(out, f.(map[string]any)["id"].(string))
		}
		return out
	}
	shop := func(i int) string { return fmt.Sprintf("overture:b%d00049d-5431-44b2-8711-a2a83cd4d597", i) }
	want := []string{}
	for _, f := range engine[:min(len(engine), 3)] {
		want = append(want, f.(map[string]any)["id"].(string))
	}
	for i := 0; len(want) < 5; i++ {
		want = append(want, shop(i))
	}
	if got := ids("/search?q=MG%20Road%2C%20Bengaluru&limit=5&lon=77.6&lat=12.9"); !slices.Equal(got, want) {
		t.Fatalf("engine first, nearest shops next, nothing twice\n got %v\nwant %v", got, want)
	}
	// A full page of the engine gives up at most five places, and at most half of the page.
	for limit, kept := range map[int]int{50: 45, 10: 5, 4: 2, 1: 1} {
		full := discovery.Page{}
		for i := range limit {
			full.Features = append(full.Features, discovery.Feature{ID: fmt.Sprintf("osm:node:%d", i+1)})
		}
		merged := s.withIndex(context.Background(), full, "mg road bengaluru shop", "en", nil, limit).Features
		if len(merged) != limit || merged[kept-1].ID != fmt.Sprintf("osm:node:%d", kept) || kept < limit && !strings.HasPrefix(merged[kept].ID, "overture:") {
			t.Fatal("share of a full page", limit, len(merged))
		}
	}
	// Names spelled otherwise than typed are told apart, and take no other place's room.
	wrong := func(limit int, have ...discovery.Feature) []discovery.Feature {
		return s.withIndex(context.Background(), discovery.Page{Features: have}, "mg road bengaluru shpo", "en", nil, limit).Features
	}
	if got := wrong(4); len(got) != 4 || got[0].Match != "near" {
		t.Fatal("a near name", got)
	}
	if got := wrong(2, discovery.Feature{ID: "osm:node:1"}, discovery.Feature{ID: "osm:node:2"}); len(got) != 2 || got[1].ID != "osm:node:2" {
		t.Fatal("a near name took a place's room", got)
	}
	status, v := get(t, s, "/features/"+overtureID+"?lang=hi")
	if status != 200 || len(v["features"].([]any)) != 1 {
		t.Fatal(status, v)
	}
	got, _ := json.Marshal(v["features"].([]any)[0])
	const card = `{"address":{"addr:city":"Bengaluru","addr:postcode":"560001","addr:state":"Karnataka","addr:street":"4 Church Street, first floor"},"category":"amenity:ice_cream","details":{"website":"https://scoops.example/"},` +
		`"distance_m":null,"geometry":{"coordinates":[77.59,12.97],"type":"Point"},"geometry_status":"available","group":"food","id":"` + overtureID + `","label":{"basis":"overture_places","language":null,"text":"स्कूप्स, 4 Church Street, Bengaluru, Karnataka"},"name":"स्कूप्स","names":{},"supported_coverage":true}`
	if string(got) != card {
		t.Fatalf("card\n got %s\nwant %s", got, card)
	}
	for path, code := range map[string]int{"/features/overture:0000049d-5431-44b2-8711-a2a83cd4d598": 404, "/features/overture:x": 404, "/search?q=a&lon=77": 400, "/search?q=a&lon=x&lat=1": 400} {
		if status, _ := get(t, s, path); status != code {
			t.Error(path, status)
		}
	}
	if status, _ := get(t, plain, "/features/"+overtureID); status != 503 {
		t.Error("a place was answered without an index", status)
	}
}

func TestSuggestRefusesBadParameters(t *testing.T) {
	s := suggestService(t, canaryRows)
	for query, want := range map[string]string{
		"q=a&x=1": "MALFORMED_REQUEST", "q=a&q=b": "MALFORMED_REQUEST", "q=a&lon=77": "MALFORMED_REQUEST", "q=a&lat=12": "MALFORMED_REQUEST",
		"q=a&lon=x&lat=12": "MALFORMED_REQUEST", "q=a&lon=NaN&lat=12": "MALFORMED_REQUEST", "q=a&lon=Inf&lat=12": "MALFORMED_REQUEST",
		"q=a&lon=181&lat=12": "MALFORMED_REQUEST", "q=a&lon=77&lat=-91": "MALFORMED_REQUEST", "q=a&lon=&lat=": "MALFORMED_REQUEST",
		"q=a&lang=%21": "MALFORMED_REQUEST", "q=a;b": "MALFORMED_REQUEST", "q=%zz": "MALFORMED_REQUEST",
		"q=a&limit=0": "INVALID_LIMIT", "q=a&limit=11": "INVALID_LIMIT", "q=a&limit=x": "INVALID_LIMIT", "q=a&limit=": "INVALID_LIMIT",
		"": "INVALID_QUERY", "q=": "INVALID_QUERY", "q=%21%21": "INVALID_QUERY", "q=a%0A": "INVALID_QUERY", "q=" + strings.Repeat("a", 65): "INVALID_QUERY",
	} {
		if status, v := get(t, s, "/suggest?"+query); status != 400 || errorCode(v) != want {
			t.Error(query, status, v)
		}
	}
	if status, _ := get(t, s, "/suggest?q=a&limit=10&lon=-180&lat=90&lang=en,hi"); status != 200 {
		t.Fatal("boundary values refused", status)
	}
	w := httptest.NewRecorder()
	s.ServeHTTP(w, httptest.NewRequest("POST", "/suggest?q=a", nil))
	if w.Code != 405 {
		t.Fatal("method", w.Code)
	}
}

// The places a part of the map holds: the box and the groups are checked before the index is read, a full gate and an
// absent index say so, and the log line has neither the box nor a name.
func TestPlacesInView(t *testing.T) {
	rows := slices.Clone(canaryRows)
	rows = append(rows, suggest.Row{ID: "osm:way:8", Category: "building:apartments", Importance: .1, Lon: 77.5912, Lat: 12.9712, Names: map[string]string{"name": "Canary Heights"}})
	s, absent := suggestService(t, rows), suggestService(t, nil)
	var out bytes.Buffer
	captureLog(t, &out)
	names := func(path string) string {
		t.Helper()
		status, v := get(t, s, path)
		list, ok := v["places"].([]any)
		if status != 200 || !ok || len(v) != 3 || v["release"].(map[string]any)["source_id"] == nil {
			t.Fatal(path, status, v)
		}
		found := fmt.Sprint(v["total"], ":")
		for _, p := range list {
			found += fmt.Sprint(" ", p.(map[string]any)["label"], "/", p.(map[string]any)["group"])
		}
		return found
	}
	box := "/places?bbox=77.58,12.96,77.6,12.98"
	for path, want := range map[string]string{
		box:                            "2: Canary Heights/homes Qqcanary Scoops/food",
		box + "&limit=1":               "2: Canary Heights/homes",
		box + "&groups=food":           "1: Qqcanary Scoops/food",
		box + "&groups=food&lang=hi":   "1: स्कूप्स/food",
		box + "&groups=parks,food":     "1: Qqcanary Scoops/food",
		box + "&groups=parks":          "0:",
		"/places?bbox=10,10,10.1,10.1": "0:",
	} {
		if got := names(path); got != want {
			t.Errorf("%s: %s, want %s", path, got, want)
		}
	}
	for path, want := range map[string]string{
		"/places":                             "400 MALFORMED_REQUEST",
		"/places?bbox=77.58,12.96,77.6":       "400 MALFORMED_REQUEST",
		"/places?bbox=77.6,12.96,77.58,12.98": "400 MALFORMED_REQUEST",
		"/places?bbox=NaN,12.96,77.6,12.98":   "400 MALFORMED_REQUEST",
		"/places?bbox=77.58,12.96,77.6,+Inf":  "400 MALFORMED_REQUEST",
		"/places?bbox=77.5,12.96,77.76,12.98": "422 ZOOM_IN",
		box + "&groups=castles":               "400 UNKNOWN_GROUP",
		box + "&groups=":                      "400 UNKNOWN_GROUP",
		box + "&limit=201":                    "400 INVALID_LIMIT",
		box + "&limit=0":                      "400 INVALID_LIMIT",
		box + "&zoom=3":                       "400 MALFORMED_REQUEST",
		box + "&limit=1&limit=2":              "400 MALFORMED_REQUEST",
		box + "&lang=%21":                     "400 MALFORMED_REQUEST",
	} {
		if status, v := get(t, s, path); fmt.Sprint(status, " ", errorCode(v)) != want {
			t.Errorf("%s: %d %v, want %s", path, status, v, want)
		}
	}
	if status, v := get(t, absent, box); status != 503 || errorCode(v) != "PLACES_UNAVAILABLE" {
		t.Error("no index", status, v)
	}
	// Its slots are its own.
	s.gate <- struct{}{}
	s.suggestGate <- struct{}{}
	if status, v := get(t, s, box); status != 200 {
		t.Error("full search and typing gates stopped the map", status, v)
	}
	<-s.gate
	<-s.suggestGate
	s.placesGate <- struct{}{}
	if status, v := get(t, s, box); status != 429 || errorCode(v) != "SEARCH_BUSY" {
		t.Error("full gate", status, v)
	}
	if status, v := get(t, s, "/suggest?q=zzqx"); status != 200 {
		t.Error("a full map gate stopped typing", status, v)
	}
	lines := strings.Split(strings.TrimSpace(out.String()), "\n")
	if len(lines) != 7+13+1+3 {
		t.Error("one line per request", len(lines))
	}
	for _, line := range lines {
		if strings.Contains(strings.ToLower(line), "canary") || strings.Contains(line, "77.") || strings.Contains(line, "12.9") {
			t.Error("a box or a name was logged", line)
		}
	}
	if !strings.Contains(lines[0], `"operation":"places","stage":"complete"`) {
		t.Error(lines[0])
	}
}

// Typing never takes a search slot, and has its own bound.
func TestSuggestHasItsOwnGate(t *testing.T) {
	s := suggestService(t, canaryRows)
	s.gate <- struct{}{}
	if status, v := get(t, s, "/suggest?q=zzqx"); status != 200 {
		t.Fatal("a full search gate stopped suggest", status, v)
	}
	<-s.gate
	s.suggestGate <- struct{}{}
	if status, v := get(t, s, "/suggest?q=zzqx"); status != 429 || errorCode(v) != "SEARCH_BUSY" {
		t.Fatal("suggest gate", status, v)
	}
	if status, v := get(t, s, "/search?q=560003"); status != 200 {
		t.Fatal("a full suggest gate stopped search", status, v)
	}
}

// One line per request, and never what was typed, where the user is or what was found.
func TestSuggestLogsNoQueryBiasOrLabel(t *testing.T) {
	s := suggestService(t, canaryRows)
	absent := suggestService(t, nil)
	var out bytes.Buffer
	captureLog(t, &out)
	paths := []string{"/suggest?q=zzqxcanary&lon=77.123456&lat=12.987654", "/suggest?q=zzqxcanary&lon=77.123456",
		"/suggest?q=zzqxcanary&limit=99", "/suggest?q=12.987654%2C77.123456", "/suggest?q=560001&lang=zzqxcanary"}
	for _, path := range paths {
		get(t, s, path)
		get(t, absent, path)
	}
	s.suggestGate <- struct{}{}
	get(t, s, paths[0])
	text := out.String()
	for _, private := range []string{"zzqx", "canary", "nagar", "77.123456", "12.987654", "osm:node:7", "Bengaluru"} {
		if strings.Contains(strings.ToLower(text), strings.ToLower(private)) {
			t.Fatal("private text logged:", private, text)
		}
	}
	lines := strings.Split(strings.TrimSpace(text), "\n")
	if len(lines) != 2*len(paths)+1 {
		t.Fatal("one line per request", len(lines), text)
	}
	for _, line := range lines {
		var v map[string]any
		if json.Unmarshal([]byte(line), &v) != nil || v["operation"] != "suggest" || v["stage"] == "" || v["stage"] == nil {
			t.Fatal(line)
		}
		for k := range v {
			if !strings.Contains(" time level msg operation stage request_id duration_seconds results status error_kind ", " "+k+" ") {
				t.Fatal("unexpected field", k, line)
			}
		}
		for _, k := range []string{"duration_seconds", "results", "status"} {
			if _, ok := v[k]; !ok {
				t.Fatal("missing", k, line)
			}
		}
		if v["status"] != 200.0 && v["error_kind"] == nil {
			t.Fatal("failure without a cause", line)
		}
	}
	// The request id the host set is carried.
	out.Reset()
	<-s.suggestGate
	w := httptest.NewRecorder()
	w.Header().Set("X-Request-ID", "owned-request")
	s.ServeHTTP(w, httptest.NewRequest("GET", paths[0], nil))
	if w.Code != 200 || !strings.Contains(out.String(), `"request_id":"owned-request"`) || !strings.Contains(out.String(), `"results":1`) {
		t.Fatal(w.Code, out.String())
	}
}

// A PIN whose bounds centre lies outside its own outline is placed on the outline, never in another area.
func TestPINPointStaysOnItsOwnArea(t *testing.T) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	body := `{"type":"FeatureCollection","crs":{"type":"name","properties":{"name":"urn:ogc:def:crs:OGC:1.3:CRS84"}},"features":[` +
		`{"type":"Feature","properties":{"Pincode":"560009"},"geometry":{"type":"Polygon","coordinates":[[[77,12],[77.3,12],[77.3,12.05],[77.05,12.05],[77.05,12.3],[77,12.3],[77,12]]]}},` +
		`{"type":"Feature","properties":{"Pincode":"560010"},"geometry":{"type":"MultiPolygon","coordinates":[[[[78,13],[78.1,13],[78.1,13.1],[78,13.1],[78,13]]],[[[79,14],[79.1,14],[79.1,14.1],[79,14.1],[79,14]]]]}}]}`
	source := filepath.Join(root, "boundaries.geojson")
	_ = os.WriteFile(source, []byte(body), 0600)
	m, err := postalgeometry.Inspect(context.Background(), source, digest.Hex([]byte(body)))
	if err != nil {
		t.Fatal(err)
	}
	index, _ := json.Marshal(m)
	_ = os.WriteFile(filepath.Join(root, "index.json"), index, 0600)
	g, err := postalgeometry.Open(context.Background(), postalgeometry.Config{Source: source, Index: filepath.Join(root, "index.json"), IndexSHA: digest.Hex(index)})
	if err != nil {
		t.Fatal(err)
	}
	defer g.Close()
	lookup := (&postalService{geometry: g}).pinLookup(context.Background())
	for code, want := range map[string][2]float64{"560009": {77, 12}, "560010": {78, 13}} {
		lon, lat, secondary, ok := lookup(code)
		if !ok || lon != want[0] || lat != want[1] || secondary != "PIN code" {
			t.Fatal(code, lon, lat, secondary, ok)
		}
	}
	if _, _, _, ok := lookup("110001"); ok {
		t.Fatal("unknown PIN found")
	}
}

// A configured index is pinned like every other file: it must be this graph's, and it changes the set's identity.
func TestSuggestSourceAndIdentity(t *testing.T) {
	config := suggestIndex(t, strings.Repeat("c", 64), canaryRows)
	if x, err := openSuggest(context.Background(), &config, strings.Repeat("e", 64)); err != ErrInvalid || x != nil {
		t.Fatal("index of another source accepted", x, err)
	}
	changed := config
	changed.ManifestSHA = strings.Repeat("0", 64)
	if _, err := openSuggest(context.Background(), &changed, strings.Repeat("c", 64)); err == nil {
		t.Fatal("manifest hash not enforced")
	}
	if x, err := openSuggest(context.Background(), nil, strings.Repeat("c", 64)); x != nil || err != nil {
		t.Fatal("no index configured", x, err)
	}
	c := Config{OSMNotice: "osm", PostalNotice: "postal"}
	if skewEvidence(c) != digest.Hex([]byte("osm\npostal")) {
		t.Fatal("identity changed without an index")
	}
	without := skewEvidence(c)
	c.Suggest = &config
	with := skewEvidence(c)
	c.Suggest = &changed
	if with == without || skewEvidence(c) == with || skewEvidence(c) == without {
		t.Fatal("index not part of the identity")
	}
}

// BenchmarkSuggestHandler times one request over the index of the retained Bengaluru fixture rows.
func BenchmarkSuggestHandler(b *testing.B) {
	f, err := os.Open("../../tests/fixtures/suggest/rows.ndjson")
	if err != nil {
		b.Fatal(err)
	}
	defer f.Close()
	rows := []suggest.Row{}
	for lines := bufio.NewScanner(f); lines.Scan(); {
		var r struct {
			ID         string
			Category   string
			Importance float64
			Point      [2]float64
			Names      map[string]string
			Context    []string
		}
		if err = json.Unmarshal(lines.Bytes(), &r); err != nil {
			b.Fatal(err)
		}
		row := suggest.Row{ID: r.ID, Category: r.Category, Importance: r.Importance, Lon: r.Point[0], Lat: r.Point[1], Names: r.Names, Context: r.Context}
		rows = append(rows, row)
	}
	config := suggestIndex(b, strings.Repeat("c", 64), rows)
	index, err := openSuggest(context.Background(), &config, strings.Repeat("c", 64))
	if err != nil {
		b.Fatal(err)
	}
	defer index.Close()
	captureLog(b, io.Discard)
	s := &searchService{geocoder: &geocoder{}, postal: &postalService{}, suggest: index, suggestGate: make(chan struct{}, 16)}
	queries := []string{"i", "indir", "koramang", "mg+road", "road", "st"}
	b.ResetTimer()
	for i := range b.N {
		w := httptest.NewRecorder()
		s.ServeHTTP(w, httptest.NewRequest("GET", "/suggest?lon=77.6&lat=12.975&q="+queries[i%len(queries)], nil))
		if w.Code != 200 {
			b.Fatal(w.Code, w.Body)
		}
	}
	b.ReportMetric(float64(len(rows)), "rows")
}
