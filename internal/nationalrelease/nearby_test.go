package nationalrelease

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"math/rand"
	"net/http"
	"net/url"
	"reflect"
	"sort"
	"strconv"
	"testing"

	"mapsservice.local/maps/internal/discovery"
)

// poiEngine answers a category query as Nominatim 5.3.2 does (server_glue.py, poi_search.py, helpers.py): it reads
// limit + min(10, limit) places in order of distance in degrees, then drops repeats of the same name and stops at limit.
type poiEngine struct {
	lon, lat float64
	places   []place
	asked    []int
}

func (n *poiEngine) degrees(p place) float64 {
	x, _ := strconv.ParseFloat(p.Lon, 64)
	y, _ := strconv.ParseFloat(p.Lat, 64)
	return math.Hypot(x-n.lon, y-n.lat)
}

func (n *poiEngine) answer(limit int) []place {
	n.asked = append(n.asked, limit)
	sorted := n.places[:min(len(n.places), limit+min(10, limit))]
	out, seen := []place{}, map[string]bool{}
	for _, p := range sorted {
		if !seen[p.Display] {
			out = append(out, p)
		}
		seen[p.Display] = true
		if len(out) == limit {
			break
		}
	}
	return out
}

// RoundTrip serves the engine without a socket, so thousands of layouts stay quick.
func (n *poiEngine) RoundTrip(r *http.Request) (*http.Response, error) {
	limit, err := strconv.Atoi(r.URL.Query().Get("limit"))
	if err != nil {
		return nil, err
	}
	body, err := json.Marshal(n.answer(limit))
	if err != nil {
		return nil, err
	}
	return &http.Response{StatusCode: 200, Header: http.Header{"Content-Type": {"application/json"}}, Body: io.NopCloser(bytes.NewReader(body)), Request: r}, nil
}

func (n *poiEngine) geocoder() *geocoder {
	sort.SliceStable(n.places, func(i, j int) bool { return n.degrees(n.places[i]) < n.degrees(n.places[j]) })
	return &geocoder{engine: &url.URL{Scheme: "http", Host: "engine"}, client: &http.Client{Transport: n}}
}

// same checks that POIs gives exactly the page made from the engine's PageLimit rows, and returns the counts it asked for.
func (n *poiEngine) same(t *testing.T, g *geocoder, radius float64, limit int) []int {
	t.Helper()
	want, _, err := g.nearby(context.Background(), "amenity:cafe", n.lon, n.lat, radius, "en", limit, discovery.PageLimit)
	if err != nil {
		t.Fatal(err)
	}
	n.asked = nil
	got, err := g.POIs(context.Background(), "amenity:cafe", n.lon, n.lat, radius, "en", limit)
	if err != nil {
		t.Fatal(err)
	}
	if !reflect.DeepEqual(got, want) {
		ids := func(p discovery.Page) (out []string) {
			for _, f := range p.Features {
				out = append(out, fmt.Sprintf("%s@%.3f", f.ID, *f.Distance))
			}
			return out
		}
		t.Fatalf("lat %.4f radius %.0f limit %d asked %v: page differs from the full answer\n got %v\nwant %v", n.lat, radius, limit, n.asked, ids(got), ids(want))
	}
	return n.asked
}

func cafe(id int, lon, lat float64, name string) place {
	return place{OSMType: "node", OSMID: int64(id), Lon: coord(lon), Lat: coord(lat), Category: "amenity", Type: "cafe", Name: name, Display: name}
}

func TestNearbyPlacesAreTheSameWithFewerRowsAsked(t *testing.T) {
	random := rand.New(rand.NewSource(20261221))
	short, long := 0, 0
	for range 120 {
		n := &poiEngine{lon: 70 + 25*random.Float64(), lat: 8 + 28*random.Float64()}
		if !india(n.lon, n.lat) {
			continue
		}
		spread := []float64{0.002, 0.01, 0.04, 0.1}[random.Intn(4)]
		names := []int{1000000, 1000000, 30, 6}[random.Intn(4)] // few names: the engine drops many repeats
		for i := range random.Intn(90) {
			// Clusters on one side make the order in degrees and in metres disagree often.
			x, y := (random.Float64()*2-1)*spread, (random.Float64()*2-1)*spread
			if random.Intn(2) == 0 {
				x /= 4
			}
			n.places = append(n.places, cafe(i+1, n.lon+x, n.lat+y, fmt.Sprintf("cafe %d", random.Intn(names))))
		}
		g := n.geocoder()
		for _, limit := range []int{1, 2, 5, 10, 20, 33, 34, 50} {
			for _, radius := range []float64{150, 1000, 4000, POIRadiusM} {
				if asked := n.same(t, g, radius, limit); asked[0] < discovery.PageLimit {
					if len(asked) == 1 {
						short++
					} else {
						long++
					}
				}
			}
		}
	}
	if short < 1000 || long < 200 {
		t.Fatalf("short answers used %d times, full answers %d: both paths must be exercised", short, long)
	}
	t.Logf("short answer enough %d times, full answer needed %d", short, long)
}

func TestTheRecordedCafesNeedOneShortAnswer(t *testing.T) {
	n := &poiEngine{lon: 77.5946, lat: 12.9716}
	if err := json.Unmarshal([]byte(readAnswers(t)["/search?[amenity=cafe] 12.9716000,77.5946000"]), &n.places); err != nil || len(n.places) != 50 {
		t.Fatal("recorded answer", err, len(n.places))
	}
	if !sort.SliceIsSorted(n.places, func(i, j int) bool { return n.degrees(n.places[i]) < n.degrees(n.places[j]) }) {
		t.Fatal("the engine's recorded answer is not in order of distance in degrees")
	}
	g := n.geocoder()
	if asked := n.same(t, g, 1000, 10); !reflect.DeepEqual(asked, []int{15}) {
		t.Fatalf("asked %v, want one answer of 15 rows", asked)
	}
	for limit := 1; limit <= discovery.PageLimit; limit++ {
		n.same(t, g, 1000, limit)
	}
}

// Ten rows by degrees are not the ten nearest in metres: north of the equator a degree east-west is shorter.
func TestAPlaceFurtherInDegreesButNearerInMetresIsNotMissed(t *testing.T) {
	n := &poiEngine{lon: 77, lat: 34}
	for i := range 15 {
		n.places = append(n.places, cafe(i+1, 77, 34+0.0100+float64(i)*0.00001, fmt.Sprint("north ", i)))
	}
	n.places = append(n.places, cafe(99, 77+0.0105, 34, "east"))
	page, err := n.geocoder().POIs(context.Background(), "amenity:cafe", n.lon, n.lat, 5000, "en", 10)
	if err != nil || len(page.Features) != 10 || page.Features[0].ID != "osm:node:99" || !reflect.DeepEqual(n.asked, []int{15, 50}) {
		t.Fatal("nearest place missed", err, n.asked, page.Features)
	}
}

// Repeats are dropped after the engine's count, so a short answer does not mean there is nothing more.
func TestAShortAnswerIsNotTakenAsTheLast(t *testing.T) {
	n := &poiEngine{lon: 77, lat: 12}
	for i := range 25 {
		n.places = append(n.places, cafe(i+1, 77, 12+0.0001*float64(i+1), "same name"))
	}
	n.places = append(n.places, cafe(99, 77, 12+0.003, "other name"))
	page, err := n.geocoder().POIs(context.Background(), "amenity:cafe", n.lon, n.lat, 1000, "en", 10)
	if err != nil || len(page.Features) != 2 {
		t.Fatal("a place behind repeats was lost", err, n.asked, len(page.Features))
	}
}

func TestNoPlaceAtAllIsAnsweredOnce(t *testing.T) {
	n := &poiEngine{lon: 77, lat: 12}
	page, err := n.geocoder().POIs(context.Background(), "amenity:cafe", n.lon, n.lat, 1000, "en", 10)
	if err != nil || len(page.Features) != 0 || !reflect.DeepEqual(n.asked, []int{15}) {
		t.Fatal(err, n.asked, page.Features)
	}
}
