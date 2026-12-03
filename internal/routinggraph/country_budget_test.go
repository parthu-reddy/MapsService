package routinggraph

import (
	"errors"
	"google.golang.org/protobuf/proto"
	enginepb "mapsservice.local/maps/internal/nativevalhalla/enginepb"
	"strings"
	"testing"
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
