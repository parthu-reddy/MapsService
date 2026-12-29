package routing

import (
	"context"
	"errors"
	"fmt"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
)

func TestEveryFailureOfACalculationHasItsPublicAnswer(t *testing.T) {
	for _, c := range []struct {
		cause  error
		status int
		code   string
	}{
		{routingcontrols.ErrUnsupported, 422, "UNSUPPORTED_ROUTING_CONTROL"},
		{routingcontrols.ErrConflict, 422, "CONTROL_POLICY_CONFLICT"},
		{routingcontrols.ErrGraph, 409, "CONTROL_POLICY_STALE"},
		{errControlCompile, 503, "CONTROL_POLICY_UNAVAILABLE"},
		{routinggraph.ErrDirectionPath, 422, "PATH_VERIFICATION_UNAVAILABLE"},
		{routinggraph.ErrLocationsTooClose, 422, "LOCATIONS_TOO_CLOSE"},
		{ErrOutsideCoverage, 422, "OUT_OF_COVERAGE"},
		{routinggraph.ErrRouteAccess, 422, "ROUTE_ACCESS_REJECTED"},
		{routinggraph.ErrNoRoute, 422, "NO_ROUTE"},
		{routinggraph.ErrNoNearbyRoad, 422, "NO_NEARBY_ROAD"},
		{ErrCoverageUnavailable, 503, "COVERAGE_UNAVAILABLE"},
		{routinggraph.ErrStale, 409, "RELEASE_MISMATCH"},
		{routinggraph.ErrBusy, 429, "ROUTING_BUSY"},
		{routinggraph.ErrTooComplex, 422, "TOO_COMPLEX"},
		{errors.New("password=secret"), 503, "GRAPH_UNAVAILABLE"},
	} {
		w := httptest.NewRecorder()
		failRoute(w, httptest.NewRequest("POST", "/", nil), fmt.Errorf("while routing: %w", c.cause))
		if w.Code != c.status || !strings.Contains(w.Body.String(), `"`+c.code+`"`) || strings.Contains(w.Body.String(), "secret") {
			t.Error(c.code, w.Code, w.Body)
		}
	}
}

// A control that could not be compiled must stop the route, whatever its cause was.
func TestARouteIsNeverGivenWithoutItsRequiredControls(t *testing.T) {
	for cause, want := range map[error]error{
		routingcontrols.ErrUnsupported: routingcontrols.ErrUnsupported,
		routingcontrols.ErrConflict:    routingcontrols.ErrConflict,
		routingcontrols.ErrGraph:       routingcontrols.ErrGraph,
		routinggraph.ErrBusy:           errControlCompile,
		context.DeadlineExceeded:       errControlCompile,
	} {
		d := directions{compile: &ControlCompiler{Compile: func(context.Context, string, string) (routingcontrols.Accepted, error) {
			return routingcontrols.Accepted{}, cause
		}}}
		if _, controls, err := d.withControls(context.Background(), routinggraph.ProfileOptions{Profile: "car"}); !errors.Is(err, want) || controls != nil {
			t.Error(cause, err)
		}
	}
	d := directions{compile: &ControlCompiler{}}
	if _, _, err := d.withControls(context.Background(), routinggraph.ProfileOptions{Profile: "car"}); !errors.Is(err, routingcontrols.ErrUnsupported) {
		t.Error(err)
	}
	d.compile = nil
	if _, controls, err := d.withControls(context.Background(), routinggraph.ProfileOptions{}); err != nil || controls != nil {
		t.Error(err)
	}
}
