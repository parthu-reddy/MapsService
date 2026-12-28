package nationalrelease

import (
	"errors"
	"net/http"

	"mapsservice.local/maps/internal/countryrouting"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/routinggraph"
)

// maxStops is the documented stop limit of a directions request.
const maxStops = 16

type graphService struct {
	graph    *countryrouting.Graph
	coverage string
}

func (g *graphService) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	graph, coverage, gate := "sha256:"+g.graph.GraphSHA, "sha256:"+g.graph.SourceSHA, "sha256:"+g.graph.ProfileSHA
	if r.URL.RawQuery != "" {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	if r.URL.Path == "/capabilities" && r.Method == "GET" {
		if g.graph.Check(r.Context()) != nil {
			issue(w, 503, "GRAPH_UNAVAILABLE")
			return
		}
		modes := []map[string]any{}
		for _, p := range []string{"car", "truck", "bicycle", "pedestrian"} {
			modes = append(modes, map[string]any{"profile": p, "available": true, "reason": "COUNTRY_DEVELOPMENT_SOURCE_GUARDED"})
		}
		httpapi.Reply(w, map[string]any{"graph_release": graph, "coverage_snapshot": coverage, "profile_gate": gate, "production_admitted": false, "eta_model": "static_model",
			"live_traffic": false, "departure_time": false, "ferry_exclusion": true, "modes": modes, "scope": "country_development",
			"coverage_model": "extract_envelope_and_original_way_membership", "alternatives_supported": true})
		return
	}
	if r.URL.Path != "/directions" || r.Method != "POST" {
		issue(w, 405, "METHOD_NOT_ALLOWED")
		return
	}
	var q struct {
		RoutingScope   string                   `json:"routing_scope,omitempty"`
		Locations      []routinggraph.RouteStop `json:"locations"`
		Profile        string                   `json:"profile"`
		Graph          string                   `json:"graph_release"`
		Coverage       string                   `json:"coverage_snapshot"`
		Gate           string                   `json:"profile_gate"`
		ExcludeFerries bool                     `json:"exclude_ferries"`
		Alternatives   *bool                    `json:"alternatives,omitempty"`
		Vehicle        *routinggraph.Vehicle    `json:"vehicle,omitempty"`
	}
	if !httpapi.DecodeObjectLimit(w, r, &q, 16384) {
		return
	}
	if q.RoutingScope != "" && q.RoutingScope != "country_development" || len(q.Locations) < 2 || len(q.Locations) > maxStops || q.Alternatives == nil || *q.Alternatives && len(q.Locations) != 2 {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	points, heading, e := routinggraph.RouteStops(q.Locations)
	if e != nil {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	if q.Graph != graph || q.Coverage != coverage || q.Gate != gate {
		issue(w, 409, "RELEASE_MISMATCH")
		return
	}
	for _, p := range points {
		if !india(p.Lon, p.Lat) {
			issue(w, 422, "OUT_OF_COVERAGE")
			return
		}
	}
	find := g.graph.Directions
	if *q.Alternatives {
		find = g.graph.Alternatives
	}
	rs, e := find(r.Context(), points, routinggraph.ProfileOptions{Heading: heading, Profile: q.Profile, Vehicle: q.Vehicle, ExcludeFerries: q.ExcludeFerries})
	if e != nil {
		code, status := "GRAPH_UNAVAILABLE", 503
		for _, v := range []struct {
			err    error
			code   string
			status int
		}{{routinggraph.ErrInput, "MALFORMED_REQUEST", 400}, {routinggraph.ErrNoRoute, "NO_ROUTE", 422}, {routinggraph.ErrRouteAccess, "ROUTE_ACCESS_REJECTED", 422}, {routinggraph.ErrLocationsTooClose, "LOCATIONS_TOO_CLOSE", 422}, {routinggraph.ErrDirectionPath, "PATH_VERIFICATION_UNAVAILABLE", 422}, {routinggraph.ErrBusy, "ROUTING_BUSY", 429}, {routinggraph.ErrTooComplex, "TOO_COMPLEX", 422}, {routinggraph.ErrNoNearbyRoad, "NO_NEARBY_ROAD", 422}} {
			if errors.Is(e, v.err) {
				code, status = v.code, v.status
			}
		}
		issue(w, status, code)
		return
	}
	for i := range rs {
		for _, l := range rs[i].Legs {
			for _, p := range l.Geometry {
				if !india(p[0], p[1]) {
					issue(w, 422, "OUT_OF_COVERAGE")
					return
				}
			}
		}
		rs[i].CoverageValidated = true
	}
	set := routing.DirectionSet{Routes: rs, CoverageSnapshot: coverage, CoverageSourceRelease: g.coverage, ProfileGate: gate, AlternativesSupported: *q.Alternatives}
	set.ID = routing.SetID(set)
	httpapi.Reply(w, set)
}
