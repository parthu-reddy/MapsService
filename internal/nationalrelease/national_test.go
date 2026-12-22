package nationalrelease

import (
	"context"
	"encoding/json"
	"fmt"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/postalgeometry"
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
	m, err := postalgeometry.Inspect(context.Background(), source, sum([]byte(body)))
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
	adjacency, _ := json.Marshal(Adjacency{Version: 1, Algorithm: AdjacencyAlgorithm, SourceSHA: m.SourceSHA, IndexSHA: sum(index), Contacts: contacts})
	adjacencyPath := filepath.Join(root, "adjacency.json")
	_ = os.WriteFile(adjacencyPath, adjacency, 0600)
	return PostalConfig{Geometry: postalgeometry.Config{Source: source, Index: indexPath, IndexSHA: sum(index)}, Adjacency: adjacencyPath, AdjacencySHA: sum(adjacency)}, root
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
	return SearchConfig{EngineURL: engine.URL, Manifest: path, ManifestSHA: sum(manifest)}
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

func TestSearchAddressesPOIsPinsAndRefusals(t *testing.T) {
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
	status, v = get(t, s, "/pois?lon=77.5946&lat=12.9716&radius_m=1000&category=amenity:cafe&limit=10")
	pois, _ := v["features"].([]any)
	if status != 200 || len(pois) == 0 {
		t.Fatal("pois", status, v)
	}
	last := -1.0
	for _, f := range pois {
		m := f.(map[string]any)
		d := m["distance_m"].(float64)
		if m["category"] != "amenity:cafe" || d > 1000 || d < last {
			t.Fatal("POI outside the radius, of another category or out of order", m)
		}
		last = d
	}
	// The engine answers within 0.1 degree; the radius is applied here, so a smaller radius keeps fewer cafés.
	_, wide := get(t, s, "/pois?lon=77.5946&lat=12.9716&radius_m=1000&category=amenity:cafe&limit=50")
	status, v = get(t, s, "/pois?lon=77.5946&lat=12.9716&radius_m=300&category=amenity:cafe&limit=50")
	near, _ := v["features"].([]any)
	if status != 200 || len(near) == 0 || len(near) >= len(wide["features"].([]any)) {
		t.Fatal("radius not applied", status, len(near), len(wide["features"].([]any)))
	}
	for _, f := range near {
		if f.(map[string]any)["distance_m"].(float64) > 300 {
			t.Fatal("POI outside a 300 m radius", f)
		}
	}
	if status, v = get(t, s, "/pois?lon=77.5946&lat=12.9716&radius_m=20000&category=amenity:cafe"); status != 422 || errorCode(v) != "TOO_COMPLEX" {
		t.Fatal("radius bound", status, v)
	}
	if status, v = get(t, s, "/pois?lon=77.5946&lat=12.9716&radius_m=500&category=amenity%3Bcafe"); status != 400 {
		t.Fatal("category shape", status, v)
	}
	if status, v = get(t, s, "/pois?lon=10&lat=10&radius_m=500&category=amenity:cafe"); status != 422 || errorCode(v) != "OUT_OF_COVERAGE" {
		t.Fatal("POI outside India", status, v)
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
	// A row of another category in the engine's answer is not returned as the requested category.
	key := "/search?[amenity=cafe] 12.9716000,77.5946000"
	var rows []map[string]any
	d := json.NewDecoder(strings.NewReader(answers[key]))
	d.UseNumber()
	if err := d.Decode(&rows); err != nil || len(rows) < 2 {
		t.Fatal("recorded café answer", err)
	}
	rows[0]["type"] = "restaurant"
	other := fmt.Sprintf("osm:%v:%v", rows[0]["osm_type"], rows[0]["osm_id"])
	mixed := map[string]string{}
	for k, v := range answers {
		mixed[k] = v
	}
	raw, _ := json.Marshal(rows)
	mixed[key] = string(raw)
	g, err := openGeocoder(context.Background(), geocoderFixture(t, root, mixed), strings.Repeat("c", 64))
	if err != nil {
		t.Fatal(err)
	}
	page, err := g.POIs(context.Background(), "amenity:cafe", 77.5946, 12.9716, 1000, "en", 50)
	if err != nil || len(page.Features) == 0 {
		t.Fatal("POIs", err)
	}
	for _, f := range page.Features {
		if f.ID == other {
			t.Fatal("a restaurant returned as a café", f.ID)
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Millisecond)
	defer cancel()
	down := config
	down.EngineURL = "http://127.0.0.1:1"
	if _, err := openGeocoder(ctx, down, strings.Repeat("c", 64)); err == nil {
		t.Fatal("unreachable engine accepted")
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
	for name, mutate := range map[string]func(*Config){
		"basemap":  func(c *Config) { c.BasemapRelease = "x" },
		"assets":   func(c *Config) { c.AssetsURL = "http://assets:8793/assets/" },
		"notice":   func(c *Config) { c.OSMNotice = "short" },
		"newline":  func(c *Config) { c.PostalNotice = "PIN boundaries\nCC0 1.0 licence" },
		"engine":   func(c *Config) { c.Routing.EngineURL = "http://maps.example.com:8002" },
		"relative": func(c *Config) { c.Postal.Adjacency = "adjacency.json" },
		"search":   func(c *Config) { c.Search.EngineURL = "http://nominatim:8080/search" },
		"manifest": func(c *Config) { c.Search.ManifestSHA = "x" },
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
	got, err := bootstrapConfig(c, http.NotFoundHandler(), osm, pin)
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
