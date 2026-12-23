package regionalmap

import (
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/routinggraph"
	"math"
	"net/http"
)

func (s *server) routingInside(p routinggraph.Point) bool {
	if s.countryGraph == nil {
		return s.inside(p)
	}
	return !math.IsNaN(p.Lon) && !math.IsNaN(p.Lat) && !math.IsInf(p.Lon, 0) && !math.IsInf(p.Lat, 0) && p.Lon >= 67 && p.Lon <= 99 && p.Lat >= 5 && p.Lat <= 38
}
func (s *server) route(w http.ResponseWriter, r *http.Request) {
	graph := "sha256:" + s.componentHash("graph/")
	coverage := "sha256:" + s.m.SourceSHA
	gate := "sha256:" + s.componentHash("source/")
	scope, reason := "regional_development", "REGIONAL_DEVELOPMENT_SOURCE_CANARIES"
	if s.countryGraph != nil {
		graph = "sha256:" + s.countryGraph.GraphSHA
		coverage = "sha256:" + s.countryGraph.SourceSHA
		gate = "sha256:" + s.countryGraph.ProfileSHA
		scope = "country_development"
		reason = "COUNTRY_DEVELOPMENT_SOURCE_GUARDED"
	}
	if r.URL.RawQuery != "" {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	if r.URL.Path == "/capabilities" && r.Method == "GET" {
		if s.graph.Check(r.Context()) != nil {
			issue(w, 503, "GRAPH_UNAVAILABLE")
			return
		}
		modes := []map[string]any{}
		for _, p := range []string{"car", "truck", "bicycle", "pedestrian"} {
			modes = append(modes, map[string]any{"profile": p, "available": true, "reason": reason})
		}
		reply(w, map[string]any{"graph_release": graph, "coverage_snapshot": coverage, "profile_gate": gate, "production_admitted": false, "eta_model": "static_model", "live_traffic": false, "departure_time": false, "ferry_exclusion": true, "modes": modes, "scope": scope, "coverage_model": "extract_envelope_and_original_way_membership", "alternatives_supported": false})
		return
	}
	if r.URL.Path != "/directions" || r.Method != "POST" {
		issue(w, 405, "METHOD_NOT_ALLOWED")
		return
	}
	var q struct {
		RoutingScope   string                `json:"routing_scope,omitempty"`
		Locations      []routinggraph.Point  `json:"locations"`
		Profile        string                `json:"profile"`
		Graph          string                `json:"graph_release"`
		Coverage       string                `json:"coverage_snapshot"`
		Gate           string                `json:"profile_gate"`
		ExcludeFerries bool                  `json:"exclude_ferries"`
		Alternatives   *bool                 `json:"alternatives,omitempty"`
		Vehicle        *routinggraph.Vehicle `json:"vehicle,omitempty"`
	}
	if !httpapi.DecodeObjectLimit(w, r, &q, 16384) {
		return
	}
	if q.RoutingScope != "" && (q.RoutingScope != "country_development" || s.countryGraph == nil) {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	if len(q.Locations) < 2 || len(q.Locations) > 16 {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	if q.Alternatives == nil || *q.Alternatives {
		issue(w, 400, "MALFORMED_REQUEST")
		return
	}
	if q.Graph != graph || q.Coverage != coverage || q.Gate != gate {
		issue(w, 409, "RELEASE_MISMATCH")
		return
	}
	for _, p := range q.Locations {
		if !s.routingInside(p) {
			issue(w, 422, "OUT_OF_COVERAGE")
			return
		}
	}
	rs, e := s.graph.Directions(r.Context(), q.Locations, routinggraph.ProfileOptions{Profile: q.Profile, Vehicle: q.Vehicle, ExcludeFerries: q.ExcludeFerries})
	if e != nil {
		code, status := "GRAPH_UNAVAILABLE", 503
		for _, v := range []struct {
			err    error
			code   string
			status int
		}{{routinggraph.ErrInput, "MALFORMED_REQUEST", 400}, {routinggraph.ErrNoRoute, "NO_ROUTE", 422}, {routinggraph.ErrRouteAccess, "ROUTE_ACCESS_REJECTED", 422}, {routinggraph.ErrLocationsTooClose, "LOCATIONS_TOO_CLOSE", 422}, {routinggraph.ErrDirectionPath, "PATH_VERIFICATION_UNAVAILABLE", 422}, {routinggraph.ErrBusy, "ROUTING_BUSY", 429}} {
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
				if !s.routingInside(routinggraph.Point{Lon: p[0], Lat: p[1]}) {
					issue(w, 422, "OUT_OF_COVERAGE")
					return
				}
			}
		}
		rs[i].CoverageValidated = true
	}
	set := routing.DirectionSet{Routes: rs, CoverageSnapshot: coverage, CoverageSourceRelease: CoverageID, ProfileGate: gate, AlternativesSupported: false}
	identity, _ := json.Marshal(set)
	set.ID = "sha256:" + hash(identity)
	reply(w, set)
}
