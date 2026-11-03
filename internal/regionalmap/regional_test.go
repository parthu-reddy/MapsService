package regionalmap

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/countrysearch"
	"mapsservice.local/maps/internal/placeindex"
	"mapsservice.local/maps/internal/postaldirectory"
	"mapsservice.local/maps/internal/postalgeometry"
	"mapsservice.local/maps/internal/routinggraph"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// Distinct regional contracts: local-only configuration, exact postal contacts,
// and range-hashed canonical source reads. Existing native parsers retain their
// own response/path/profile coverage.
func TestRegionalConfigurationAndSourceIntegrity(t *testing.T) {
	// Optional source dates come from the pinned manifest. An absent date stays
	// unknown; neither build time nor a non-UTC/zero timestamp is substituted.
	date := time.Date(2026, 10, 18, 20, 25, 6, 0, time.UTC)
	zero := time.Time{}
	local := date.In(time.FixedZone("offset", 3600))
	if !validSourceDate(nil) || !validSourceDate(&date) || validSourceDate(&zero) || validSourceDate(&local) {
		t.Fatal("source date contract")
	}
	for _, value := range []*time.Time{nil, &date} {
		s := server{m: Manifest{SourceEffectiveAt: value}}
		raw, err := json.Marshal(s.page(nil))
		if err != nil || value == nil && !strings.Contains(string(raw), `"source_effective_at":null`) || value != nil && !strings.Contains(string(raw), `"source_effective_at":"2026-10-18T20:25:06Z"`) {
			t.Fatal("pinned source date projection", err)
		}
	}
	for _, raw := range []string{"http://127.0.0.1:8810/", "http://127.0.0.1:8810/maps-service/", "https://owned-preview.trycloudflare.com/", "https://maps.example:443/maps-service/"} {
		if !ValidPublicURL(raw) {
			t.Fatalf("configured public origin refused: %s", raw)
		}
	}
	for _, raw := range []string{"http://maps.example/", "https://127.0.0.1/", "https://user@maps.example/", "https://maps.example/?token=x", "https://maps.example/?", "https://maps.example/#x", "https://maps.example:444/", "https://maps..example/", "https://maps.example/%2e%2e/", "https://-maps.example/", "https://maps.example"} {
		if ValidPublicURL(raw) {
			t.Fatalf("unsafe public origin accepted: %s", raw)
		}
	}
	good := Config{Directory: t.TempDir(), ManifestSHA256: strings.Repeat("a", 64), GraphURL: "http://127.0.0.1:8002", SearchURL: "http://127.0.0.1:8080"}
	if !Valid(good) {
		t.Fatal("valid local configuration refused")
	}
	national := good
	national.CountrySearch = &countrysearch.Config{Directory: "/country", BuildSHA: strings.Repeat("a", 64), QAFile: "/qa.json", QASHA: strings.Repeat("b", 64), EngineURL: "http://127.0.0.1:8833", ProofURL: "http://127.0.0.1:8834"}
	if !Valid(national) {
		t.Fatal("separate local country search refused")
	}
	national.CountrySearch.EngineURL = good.SearchURL
	if Valid(national) {
		t.Fatal("country index confused with regional native endpoint")
	}
	for _, endpoint := range []string{"https://127.0.0.1:8080", "http://example.com:8080", "http://user@127.0.0.1:8080", "http://127.0.0.1:8080/path", "http://127.0.0.1:8080?x=1"} {
		bad := good
		bad.SearchURL = endpoint
		if Valid(bad) {
			t.Fatalf("accepted endpoint %q", endpoint)
		}
	}
	raw := []byte(`{"id":"osm:node:9007199254740993","geometry":{"type":"Point","coordinates":[77.6,12.97]},"supported_coverage":true}` + "\n")
	path := filepath.Join(good.Directory, "features.ndjson")
	if e := os.WriteFile(path, raw, 0600); e != nil {
		t.Fatal(e)
	}
	file, e := os.Open(path)
	if e != nil {
		t.Fatal(e)
	}
	defer file.Close()
	row, _ := json.Marshal([]any{0, len(raw), hash(raw)})
	var record []json.RawMessage
	_ = json.Unmarshal(row, &record)
	s := server{features: file, index: map[string][]json.RawMessage{"osm:node:9007199254740993": record}}
	if _, e = s.feature("osm:node:9007199254740993"); e != nil {
		t.Fatal(e)
	}
	raw[10] = 'x'
	if e = os.WriteFile(path, raw, 0600); e != nil {
		t.Fatal(e)
	}
	if _, e = s.feature("osm:node:9007199254740993"); e == nil {
		t.Fatal("changed source range was accepted")
	}
}
func TestRegionalPostalHolesAndIncompleteState(t *testing.T) {
	rings := [][][]float64{{{0, 0}, {4, 0}, {4, 4}, {0, 4}, {0, 0}}, {{1, 1}, {3, 1}, {3, 3}, {1, 3}, {1, 1}}}
	for _, c := range []struct {
		p          routinggraph.Point
		in, border bool
	}{{routinggraph.Point{Lon: .5, Lat: .5}, true, false}, {routinggraph.Point{Lon: 2, Lat: 2}, false, false}, {routinggraph.Point{Lon: 1, Lat: 2}, true, true}, {routinggraph.Point{Lon: 0, Lat: 2}, true, true}, {routinggraph.Point{Lon: -.0000000000001, Lat: 2}, false, false}} {
		in, b := insidePolygon(c.p, rings)
		if in != c.in || b != c.border {
			t.Fatalf("point %#v: %v %v", c.p, in, b)
		}
	}
	s := &server{m: Manifest{Bounds: []float64{0, 0, 4, 4}}, postal: map[string]postalEntry{"560001": {Geometry: json.RawMessage(`{"type":"Polygon","coordinates":[[[0,0],[4,0],[4,4],[0,4],[0,0]]]}`), Offices: []json.RawMessage{}}}}
	c, e := s.code("560001")
	if e != nil || c.DatasetComplete || c.State != "INCOMPLETE_DATASET" || !c.GeometryAvailable {
		t.Fatal(c, e)
	}
	v := s.atPoint(routinggraph.Point{Lon: 2, Lat: 2})
	if len(v.Matches) != 1 || v.Complete || !v.Supported {
		t.Fatal(v)
	}
	w := httptest.NewRecorder()
	req := httptest.NewRequest("GET", "/560001/neighbors?release_id="+PostalID, nil)
	s.postalHandler(w, req)
	if w.Code != 422 || !strings.Contains(w.Body.String(), "INCOMPLETE_DATASET") {
		t.Fatal(w.Code, w.Body.String())
	}
}
func TestRegionalNativeSearchRejectsRedirectsAndMissingCanaries(t *testing.T) {
	origin := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/status" {
			reply(w, map[string]any{"status": 0, "software_version": "5.3.2"})
			return
		}
		reply(w, []any{})
	}))
	defer origin.Close()
	s := server{config: Config{SearchURL: origin.URL}, client: origin.Client(), m: Manifest{POIs: []string{"osm:node:303924572"}}}
	if s.searchReady(context.Background()) == nil {
		t.Fatal("missing canary accepted")
	}
}

func TestNamedPointReadinessIsIndependentOfRegionalGeocoder(t *testing.T) {
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	data := []byte(`{"osm_id":"1","name":"Owned City","place":"city","lon":77.5,"lat":12.9,"aliases":[],"address":{}}` + "\n")
	os.WriteFile(filepath.Join(dir, "places.ndjson"), data, 0600)
	raw, _ := json.Marshal(map[string]any{"version": 1, "scope": "local_named_settlement_points_only", "source_sha256": strings.Repeat("a", 64), "places_sha256": hash(data), "records": 1, "bytes": len(data), "review_sha256": strings.Repeat("b", 64), "production_admitted": false})
	os.WriteFile(filepath.Join(dir, "manifest.json"), raw, 0600)
	places, e := placeindex.Open(context.Background(), placeindex.Config{Directory: dir, ManifestSHA: hash(raw)})
	if e != nil {
		t.Fatal(e)
	}
	root, e := os.OpenRoot(dir)
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	requests := 0
	native := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { requests++; w.WriteHeader(503) }))
	defer native.Close()
	s := server{root: root, raw: raw, places: places, config: Config{SearchURL: native.URL}, client: native.Client()}
	if e = s.searchReady(context.Background()); e != nil || requests != 0 {
		t.Fatal("compact readiness called regional native engine", e, requests)
	}
	os.WriteFile(filepath.Join(dir, "places.ndjson"), []byte("changed"), 0600)
	if e = s.searchReady(context.Background()); e == nil {
		t.Fatal("changed compact source served")
	}
}

func TestSelectedOriginalPINGeometryReleaseRolesAndReadFailures(t *testing.T) {
	ctx := context.Background()
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	source := filepath.Join(dir, "source.geojson")
	raw := []byte(`{"type":"FeatureCollection","crs":{"type":"name","properties":{"name":"urn:ogc:def:crs:OGC:1.3:CRS84"}},"features":[{"type":"Feature","properties":{"Pincode":"012345"},"geometry":{"type":"Polygon","coordinates":[[[77.000000000000001,12],[78,12],[78,13],[77.000000000000001,12]]]}}]}`)
	os.WriteFile(source, raw, 0600)
	manifest, e := postalgeometry.Inspect(ctx, source, hash(raw))
	if e != nil {
		t.Fatal(e)
	}
	index, _ := json.Marshal(manifest)
	path := filepath.Join(dir, "ranges.json")
	os.WriteFile(path, index, 0600)
	geometry, e := postalgeometry.Open(ctx, postalgeometry.Config{Source: source, Index: path, IndexSHA: hash(index)})
	if e != nil {
		t.Fatal(e)
	}
	defer geometry.Close()
	csv := []byte("circlename,regionname,divisionname,officename,pincode,officetype,delivery,district,statename,latitude,longitude\nC,R,D,Directory only,654321,BO,Delivery,D,S,12,77\n")
	file := filepath.Join(dir, "directory.csv")
	os.WriteFile(file, csv, 0600)
	directory, e := postaldirectory.Open(ctx, postaldirectory.Config{Path: file, SHA: hash(csv)})
	if e != nil {
		t.Fatal(e)
	}
	s := server{geometry: geometry, directory: directory, postal: map[string]postalEntry{}, m: Manifest{PostalParents: map[string]string{"directory": hash(csv), "boundaries": hash(raw)}}}
	code, e := s.code("012345")
	if e != nil || !code.GeometryAvailable || code.DirectoryPresent || len(code.Offices) != 0 || code.DatasetComplete || code.Status != "unknown" || code.Release.Boundary == PostalID {
		t.Fatal(code, e)
	}
	known, e := s.code("654321")
	if e != nil || known.GeometryAvailable || !known.DirectoryPresent {
		t.Fatal("office point invented geometry", known, e)
	}
	get := func(path string) *httptest.ResponseRecorder {
		w := httptest.NewRecorder()
		s.postalHandler(w, httptest.NewRequest("GET", path, nil))
		return w
	}
	w := get("/012345/geometry?release_id=" + code.Release.ID)
	if w.Code != 200 || !strings.Contains(w.Body.String(), "77.000000000000001") || !strings.Contains(w.Body.String(), code.Release.Boundary) {
		t.Fatal(w.Code, w.Body.String())
	}
	for _, path := range []string{"/012345/neighbors?release_id=" + code.Release.ID, "/654321/geometry?release_id=" + known.Release.ID} {
		w = get(path)
		if w.Code != 422 {
			t.Fatal(path, w.Code, w.Body.String())
		}
	}
	w = get("/012345/geometry?release_id=" + PostalID)
	if w.Code != 409 {
		t.Fatal("wrong old release accepted")
	}
	os.WriteFile(source, []byte("changed"), 0600)
	w = get("/012345")
	if w.Code != 503 || !strings.Contains(w.Body.String(), "POSTAL_UNAVAILABLE") {
		t.Fatal("unavailable geometry disguised as unknown code", w.Code, w.Body.String())
	}
}

func TestRegionalMapBootstrapCarriesExactBounds(t *testing.T) {
	s := server{m: Manifest{Bounds: []float64{77.55, 12.92, 77.66, 13.04}, SourceSHA: strings.Repeat("a", 64)}, origin: "http://127.0.0.1:8810", base: "/api/v1/release/", hash: strings.Repeat("b", 64)}
	w := httptest.NewRecorder()
	s.tile(w, httptest.NewRequest("GET", "/map.json", nil))
	var got struct {
		Bounds []float64 `json:"bounds"`
	}
	if json.Unmarshal(w.Body.Bytes(), &got) != nil || len(got.Bounds) != 4 {
		t.Fatal("missing browser camera bounds")
	}
	for i, v := range s.m.Bounds {
		if got.Bounds[i] != v {
			t.Fatal("camera bounds changed")
		}
	}
}
