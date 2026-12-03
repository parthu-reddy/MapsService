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
	"strings"
	"testing"

	"mapsservice.local/maps/internal/placeindex"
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

func placesFixture(t *testing.T, root string) placeindex.Config {
	t.Helper()
	dir := filepath.Join(root, "places")
	_ = os.Mkdir(dir, 0700)
	rows := `{"address":{},"aliases":[],"lat":12.9716,"lon":77.5946,"name":"Bengaluru","osm_id":"3401391999","place":"city"}` + "\n" +
		`{"address":{},"aliases":[],"lat":28.6139,"lon":77.209,"name":"New Delhi","osm_id":"16173236","place":"city"}` + "\n"
	_ = os.WriteFile(filepath.Join(dir, "places.ndjson"), []byte(rows), 0600)
	manifest, _ := json.Marshal(map[string]any{"version": 1, "scope": "local_named_settlement_points_only", "source_sha256": strings.Repeat("c", 64),
		"places_sha256": sum([]byte(rows)), "records": 2, "bytes": len(rows), "production_admitted": false, "review_sha256": strings.Repeat("d", 64)})
	_ = os.WriteFile(filepath.Join(dir, "manifest.json"), manifest, 0600)
	return placeindex.Config{Directory: dir, ManifestSHA: sum(manifest)}
}

func TestSearchPlacesPinsCoordinatesAndRefusals(t *testing.T) {
	c, root := postalFixture(t, nil)
	p, err := openPostal(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	defer p.Close()
	places, err := placeindex.Open(context.Background(), placesFixture(t, root))
	if err != nil {
		t.Fatal(err)
	}
	s := &searchService{places: places, postal: p, gate: make(chan struct{}, 1)}
	status, v := get(t, s, "/search?q=new%20delhi&limit=5&lang=en")
	if status != 200 || len(v["features"].([]any)) != 1 || v["features"].([]any)[0].(map[string]any)["id"] != "osm:node:16173236" {
		t.Fatal("place", status, v)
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
	if status, v = get(t, s, "/reverse?lon=77.6&lat=12.97"); status != 200 || len(v["features"].([]any)) != 1 {
		t.Fatal("reverse", status, v)
	}
	if status, v = get(t, s, "/reverse?lon=93&lat=8"); status != 200 || len(v["features"].([]any)) != 0 {
		t.Fatal("reverse beyond radius", status, v)
	}
	if status, v = get(t, s, "/features/osm:node:3401391999"); status != 200 {
		t.Fatal("feature", status, v)
	}
	if status, v = get(t, s, "/features/osm:node:1"); status != 404 || errorCode(v) != "FEATURE_UNAVAILABLE" {
		t.Fatal("missing feature", status, v)
	}
	if status, v = get(t, s, "/pois?lon=77.6&lat=12.97&radius_m=500&category=amenity:cafe"); status != 404 || errorCode(v) != "FEATURE_UNAVAILABLE" {
		t.Fatal("pois", status, v)
	}
	if status, _ = get(t, s, "/search?q=x&bad=1"); status != 400 {
		t.Fatal("unknown parameter accepted")
	}
	s.gate <- struct{}{}
	if status, v = get(t, s, "/search?q=new%20delhi"); status != 429 || errorCode(v) != "SEARCH_BUSY" {
		t.Fatal("busy gate", status, v)
	}
}

func TestConfigShape(t *testing.T) {
	c, root := postalFixture(t, nil)
	h := strings.Repeat("a", 64)
	valid := Config{Postal: c, Places: placesFixture(t, root), BasemapRelease: h, OSMNotice: "© OpenStreetMap contributors, ODbL", PostalNotice: "PIN boundaries, CC0 1.0 licence"}
	valid.Routing.ServingFile, valid.Routing.ServingSHA, valid.Routing.Directory, valid.Routing.BuildSHA = "/d/s.json", h, "/d/g", h
	valid.Routing.AccessFile, valid.Routing.AccessSHA, valid.Routing.CorpusFile, valid.Routing.CorpusSHA = "/d/a.bin", h, "/d/c.json", h
	valid.Routing.QAFile, valid.Routing.QASHA, valid.Routing.EngineURL = "/d/q.json", h, "http://valhalla:8002"
	if !Valid(valid) {
		t.Fatal("valid configuration refused")
	}
	for name, mutate := range map[string]func(*Config){
		"basemap":  func(c *Config) { c.BasemapRelease = "x" },
		"notice":   func(c *Config) { c.OSMNotice = "short" },
		"newline":  func(c *Config) { c.PostalNotice = "PIN boundaries\nCC0 1.0 licence" },
		"engine":   func(c *Config) { c.Routing.EngineURL = "http://maps.example.com:8002" },
		"relative": func(c *Config) { c.Postal.Adjacency = "adjacency.json" },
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
