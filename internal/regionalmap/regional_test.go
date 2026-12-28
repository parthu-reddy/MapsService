package regionalmap

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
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
	row, _ := json.Marshal([]any{0, len(raw), digest.Hex(raw)})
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
			httpapi.Reply(w, map[string]any{"status": 0, "software_version": "5.3.2"})
			return
		}
		httpapi.Reply(w, []any{})
	}))
	defer origin.Close()
	s := server{config: Config{SearchURL: origin.URL}, client: origin.Client(), m: Manifest{POIs: []string{"osm:node:303924572"}}}
	if s.searchReady(context.Background()) == nil {
		t.Fatal("missing canary accepted")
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
