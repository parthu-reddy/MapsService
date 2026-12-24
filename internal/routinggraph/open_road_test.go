package routinggraph

import (
	"context"
	"encoding/json"
	"errors"
	"strings"
	"testing"
)

// Two stops about 220 m north of the fixture's road, as the middle of a park is.
var parkStops = []Point{{Lon: 77.592, Lat: 12.972}, {Lon: 77.608, Lat: 12.972}}

// Beside each stop: a nearer private road (way 1), then the open road of the fixture route (way 3), then one farther away.
const nearbyRoads = `[{"edges":[{"way_id":3,"correlated_lat":12.97,"correlated_lon":77.592},{"way_id":1,"correlated_lat":12.9719,"correlated_lon":77.592},{"way_id":4,"correlated_lat":12.969,"correlated_lon":77.592}]},` +
	`{"edges":[{"way_id":1,"correlated_lat":12.9719,"correlated_lon":77.608},{"way_id":4,"correlated_lat":12.969,"correlated_lon":77.608},{"way_id":3,"correlated_lat":12.97,"correlated_lon":77.608}]}]`

func openRoadPool(t *testing.T, refuses int32, locates ...string) (*countryEngine, *RegionalDevelopment) {
	f := &countryEngine{traceWays: []int{3}, locates: locates}
	f.refuses.Store(refuses)
	return f, countryPool(t, f, func(context.Context) error { return nil })
}

func TestAStopFarFromARoadStartsAtTheNearestOpenOne(t *testing.T) {
	f, r := openRoadPool(t, 1, nearbyRoads)
	out, e := r.Directions(context.Background(), parkStops, ProfileOptions{Profile: "car"})
	if e != nil || len(out) != 1 {
		t.Fatal(out, e)
	}
	// The answer still names the stops as asked for; its line begins and ends on the road.
	if out[0].Requested[0] != parkStops[0] || out[0].Requested[1] != parkStops[1] || out[0].Legs[0].Geometry[0] != [2]float64{77.592, 12.97} {
		t.Fatal(out[0].Requested, out[0].Legs[0].Geometry)
	}
	var sent struct {
		Locations []struct{ Lon, Lat float64 }
	}
	_, body, _ := strings.Cut(string(f.routeBodies[1]), "\n")
	if json.Unmarshal([]byte(body), &sent) != nil || len(sent.Locations) != 2 || sent.Locations[0].Lat != 12.97 || sent.Locations[1].Lat != 12.97 {
		t.Fatal("not searched from the nearest open road", body)
	}
}

func TestAStopBesideARoadIsNotMoved(t *testing.T) {
	f, r := openRoadPool(t, 0, nearbyRoads)
	if _, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"}); e != nil || len(f.asked) != 0 {
		t.Fatal(len(f.asked), e)
	}
}

func TestEachStepAsksForLargerRoads(t *testing.T) {
	const none = `[{"edges":[]},{"edges":[]}]`
	f, r := openRoadPool(t, 1, none, none, nearbyRoads)
	if _, e := r.Directions(context.Background(), parkStops, ProfileOptions{Profile: "car"}); e != nil || len(f.asked) != 3 {
		t.Fatal(len(f.asked), e)
	}
	for i, class := range []string{"service_other", "residential", "tertiary"} {
		var q struct {
			Locations []struct {
				Radius int `json:"radius"`
				Cutoff int `json:"search_cutoff"`
				Filter struct {
					Min    string `json:"min_road_class"`
					Max    string `json:"max_road_class"`
					Bridge bool   `json:"exclude_bridge"`
					Tunnel bool   `json:"exclude_tunnel"`
					Ramp   bool   `json:"exclude_ramp"`
				} `json:"search_filter"`
			}
		}
		if json.Unmarshal(f.asked[i], &q) != nil || len(q.Locations) != 2 {
			t.Fatal(string(f.asked[i]))
		}
		v := q.Locations[0]
		if v.Radius != 200 || v.Cutoff != OpenRoadReach || v.Filter.Min != class || v.Filter.Max != "trunk" || !v.Filter.Bridge || !v.Filter.Tunnel || !v.Filter.Ramp {
			t.Fatal(i, string(f.asked[i]))
		}
	}
}

// Every class often names the same road. A route across India takes about a second a search, so asking it again from there
// only delays the same refusal; a class that names another road is still searched.
func TestTheSameOpenRoadsAreSearchedOnce(t *testing.T) {
	other := strings.ReplaceAll(nearbyRoads, "12.97,", "12.9705,")
	for name, c := range map[string]struct {
		locates []string
		routes  int32
	}{
		"the same roads each time":       {[]string{nearbyRoads, nearbyRoads, nearbyRoads}, 2},
		"another road in the last class": {[]string{nearbyRoads, nearbyRoads, other}, 3},
		"back to an earlier road":        {[]string{nearbyRoads, other, nearbyRoads}, 3},
	} {
		f, r := openRoadPool(t, 9, c.locates...)
		if _, e := r.Directions(context.Background(), parkStops, ProfileOptions{Profile: "car"}); !errors.Is(e, ErrNoNearbyRoad) || f.routes.Load() != c.routes || len(f.asked) != 3 {
			t.Error(name, e, f.routes.Load(), len(f.asked))
		}
	}
}

func TestAFurtherSearchNeverMakesTheAnswerWorse(t *testing.T) {
	far := strings.NewReplacer("12.97,", "12.9,", "12.969,", "12.9,").Replace(nearbyRoads)
	private := strings.NewReplacer(`"way_id":3`, `"way_id":1`, `"way_id":4`, `"way_id":2`).Replace(nearbyRoads)
	for name, c := range map[string]struct {
		refuses int32
		locates string
		routes  int32
	}{
		"roads too far away":      {1, far, 1},
		"only private roads":      {1, private, 1},
		"the engine fails":        {1, "", 1},
		"an answer cut short":     {1, `[{"edges":[]}]`, 1},
		"no route from there too": {9, nearbyRoads, 2},
	} {
		f, r := openRoadPool(t, c.refuses, c.locates)
		if _, e := r.Directions(context.Background(), parkStops, ProfileOptions{Profile: "car"}); !errors.Is(e, ErrNoNearbyRoad) || f.routes.Load() != c.routes {
			t.Error(name, e, f.routes.Load())
		}
	}
	// Both stops beside the same point of one road: there is no route to show.
	_, r := openRoadPool(t, 1, strings.ReplaceAll(nearbyRoads, "77.608", "77.592"))
	if _, e := r.Directions(context.Background(), []Point{{Lon: 77.592, Lat: 12.972}, {Lon: 77.592, Lat: 12.971}}, ProfileOptions{Profile: "car"}); !errors.Is(e, ErrNoNearbyRoad) {
		t.Error(e)
	}
}
