package routinggraph

import (
	"context"
	"errors"
	"google.golang.org/protobuf/proto"
	enginepb "mapsservice.local/maps/internal/nativevalhalla/enginepb"
	"strings"
	"testing"
	"time"
)

func TestCountryBudgetPreservesRegionalLimitsAndQuantizationBoundary(t *testing.T) {
	s := strings.Repeat("??", 1001)
	if _, e := routeShape(s); e == nil {
		t.Fatal("regional limit weakened")
	}
	if p, e := routeShapeLimit(s, CountryRouteVertexLimit); e != nil || len(p) != 1001 {
		t.Fatal(e)
	}
	// Over budget is a served refusal (TOO_COMPLEX) and still a kind of invalid
	// response for callers that do not distinguish it; a malformed shape is not.
	for _, over := range []string{strings.Repeat("??", 32001), strings.Repeat("?", CountryRouteVertexLimit*12+2)} {
		if _, e := routeShapeLimit(over, CountryRouteVertexLimit); !errors.Is(e, ErrTooComplex) || !errors.Is(e, ErrResponse) {
			t.Fatalf("country limit: %v", e)
		}
	}
	if _, e := routeShapeLimit("??!", CountryRouteVertexLimit); !errors.Is(e, ErrResponse) || errors.Is(e, ErrTooComplex) {
		t.Fatalf("malformed shape classified as too complex: %v", e)
	}
	a := [2]float64{75.741076, 23.831925}
	if !sameBoundaryQuantum(a, [2]float64{75.741076, 23.831926}) {
		t.Fatal("one native boundary quantum refused")
	}
	if sameBoundaryQuantum(a, [2]float64{75.741076, 23.831927}) {
		t.Fatal("multiple quanta accepted")
	}
}
func TestSourceAvoidPreservesHardRulesAndExactNativeIdentity(t *testing.T) {
	opt := ProfileOptions{Profile: "truck", Vehicle: &Vehicle{Height: 3, Width: 2, Length: 5, Weight: 2000}, ExcludeFerries: true, sourceAvoid: []uint64{9007199254740993}}
	raw, e := sourceAvoidRequest(routePoints, opt)
	if e != nil {
		t.Fatal(e)
	}
	var api enginepb.Api
	if proto.Unmarshal(raw, &api) != nil {
		t.Fatal("invalid native request")
	}
	cost := api.Options.Costings[int32(enginepb.Costing_truck)].GetOptions()
	if cost.GetIgnoreAccess() || cost.GetIgnoreRestrictions() || cost.GetIgnoreOneways() || cost.GetIgnoreClosures() || cost.GetIgnoreNonVehicularRestrictions() || !cost.GetExcludeFerries() || cost.GetHeight() != 3 || cost.GetWeight() != 2 || len(cost.GetExcludeEdges()) != 1 || cost.GetExcludeEdges()[0].GetId() != 9007199254740993 {
		t.Fatal("native source avoid lost hard rules or integer identity")
	}
	opt.sourceAvoid = make([]uint64, 65)
	if _, e = sourceAvoidRequest(routePoints, opt); e == nil {
		t.Fatal("source avoid unbounded")
	}
}

func TestOnlyALongCountryRouteKeepsTheCountryBudget(t *testing.T) {
	country, regional := Lease{pool: &Pool{countryBudget: true}}, Lease{pool: &Pool{}}
	start := Point{Lon: 77.59, Lat: 12.97}
	short, long := []Point{start, {Lon: 77.59, Lat: 13.40}}, []Point{start, {Lon: 77.59, Lat: 13.43}}
	legs := []Point{start, {Lon: 77.59, Lat: 13.20}, start}
	for name, c := range map[string]struct {
		lease  Lease
		points []Point
		want   time.Duration
	}{"short": {country, short, 4 * time.Second}, "long": {country, long, 18 * time.Second}, "every leg counts": {country, legs, 18 * time.Second}, "regional": {regional, long, 4 * time.Second}} {
		if got := c.lease.directionsTimeout(c.points); got != c.want {
			t.Fatalf("%s: %v", name, got)
		}
	}
}

// A stalled engine (the graph evicted from the page cache) ends a short route with a named refusal before a client's 5 s.
func TestAStalledEngineRefusesAShortCountryRouteWithinFourSeconds(t *testing.T) {
	f := &countryEngine{traceWays: []int{3}, hold: make(chan struct{})}
	r := countryPool(t, f, func(context.Context) error { return nil })
	defer close(f.hold)
	started := time.Now()
	_, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"})
	if took := time.Since(started); !errors.Is(e, ErrUnavailable) || took > 4900*time.Millisecond {
		t.Fatalf("%v after %v", e, took)
	}
	if s := r.QueueSnapshot(); s.InFlight != 0 {
		t.Fatalf("slot kept: %+v", s)
	}
}
