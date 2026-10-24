package routing

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/http"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/routinggraph"
)

type CoveredRequest struct {
	CandidateRequest
	CoverageSnapshot string `json:"coverage_snapshot,omitempty"`
}

func (q *CoveredRequest) UnmarshalJSON(raw []byte) error {
	var members map[string]json.RawMessage
	if json.Unmarshal(raw, &members) != nil {
		return routinggraph.ErrInput
	}
	if value, ok := members["coverage_snapshot"]; ok {
		if json.Unmarshal(value, &q.CoverageSnapshot) != nil || !releasePattern.MatchString(q.CoverageSnapshot) {
			return routinggraph.ErrInput
		}
		delete(members, "coverage_snapshot")
	}
	rest, _ := json.Marshal(members)
	return q.CandidateRequest.UnmarshalJSON(rest)
}

type CoveredRoute struct {
	routinggraph.Route
	CoverageSnapshot      string          `json:"coverage_snapshot"`
	CoverageSourceRelease string          `json:"coverage_source_release_id"`
	Snapped               [][2][2]float64 `json:"snapped_leg_endpoints"`
}

// CoveredCandidateHandler is a separate engineering composition. W02's smoke
// API remains available to its own callers; the mounted product remains closed.
// A coverage failure never falls through to the unguarded smoke handler.
func CoveredCandidateHandler(pool *routinggraph.Pool, coverage *Coverage) http.Handler {
	mux := http.NewServeMux()
	gate := make(chan struct{}, 1)
	mux.HandleFunc("/api/v1/routes/calculate", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.CalculateRoute)
		if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
			return
		}
		var q CoveredRequest
		if !httpapi.DecodeObject(w, r, &q) {
			return
		}
		if len(q.Locations) < 2 || len(q.Locations) > routinggraph.RouteLocationLimit {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Provide 2 to 16 locations.")
			return
		}
		points := make([]routinggraph.Point, len(q.Locations))
		for i, p := range q.Locations {
			if !p.Valid() {
				httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Provide finite named coordinates.")
				return
			}
			points[i] = routinggraph.Point{Lon: *p.Longitude, Lat: *p.Latitude}
			if i > 0 && points[i] == points[i-1] {
				httpapi.Fail(w, r, 422, "IDENTICAL_LOCATIONS", "Adjacent locations must differ.")
				return
			}
		}
		if q.Profile != "car" {
			switch q.Profile {
			case "truck", "bicycle", "pedestrian", "motorcycle", "transit":
				httpapi.Fail(w, r, 422, "CAPABILITY_UNAVAILABLE", "This profile has not passed validation.")
			default:
				httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Choose a documented profile.")
			}
			return
		}
		select {
		case gate <- struct{}{}:
			defer func() { <-gate }()
		default:
			httpapi.Fail(w, r, 429, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
			return
		}
		if coverage == nil {
			httpapi.Fail(w, r, 503, "COVERAGE_UNAVAILABLE", "A verified coverage candidate is unavailable.")
			return
		}
		if q.CoverageSnapshot != "" && q.CoverageSnapshot != coverage.id {
			httpapi.Fail(w, r, 409, "RELEASE_MISMATCH", "The requested coverage context is stale.")
			return
		}
		if pool == nil {
			httpapi.Fail(w, r, 503, "GRAPH_UNAVAILABLE", "A verified graph candidate is unavailable.")
			return
		}
		lease, err := pool.Pin(q.GraphRelease)
		if err == nil && lease.GraphRelease != coverage.graph {
			err = routinggraph.ErrStale
		}
		ctx, cancel := context.WithTimeout(r.Context(), 4*time.Second)
		defer cancel()
		if err == nil {
			err = coverage.inputs(ctx, points)
		}
		var route routinggraph.Route
		if err == nil {
			route, err = lease.RouteAuto(ctx, points)
		}
		if err == nil {
			err = coverage.path(ctx, route)
		}
		if err != nil {
			switch {
			case errors.Is(err, ErrOutsideCoverage):
				httpapi.Fail(w, r, 422, "OUT_OF_COVERAGE", "A requested location, snapped endpoint or route segment leaves candidate product coverage.")
			case errors.Is(err, ErrCoverageUnavailable):
				httpapi.Fail(w, r, 503, "COVERAGE_UNAVAILABLE", "Coverage validation is unavailable.")
			case errors.Is(err, routinggraph.ErrStale):
				httpapi.Fail(w, r, 409, "RELEASE_MISMATCH", "The requested graph and coverage context is stale.")
			case errors.Is(err, routinggraph.ErrNoRoute):
				httpapi.Fail(w, r, 422, "NO_ROUTE", "No connected route was found in the candidate graph.")
			case errors.Is(err, routinggraph.ErrBusy):
				httpapi.Fail(w, r, 429, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
			default:
				httpapi.Fail(w, r, 503, "GRAPH_UNAVAILABLE", "The graph or routing engine is unavailable.")
			}
			return
		}
		route.CoverageValidated = true
		out := CoveredRoute{Route: route, CoverageSnapshot: coverage.id, CoverageSourceRelease: coverage.release, Snapped: make([][2][2]float64, len(route.Legs))}
		for i, leg := range route.Legs {
			out.Snapped[i] = [2][2]float64{leg.Geometry[0], leg.Geometry[len(leg.Geometry)-1]}
		}
		// Coverage participates in identity; computation time does not.
		out.ID = ""
		out.ComputedAt = ""
		raw, _ := json.Marshal(out)
		sum := sha256.Sum256(raw)
		out.ID = "sha256:" + hex.EncodeToString(sum[:])
		out.ComputedAt = route.ComputedAt
		httpapi.JSON(w, 200, out)
	})
	mux.HandleFunc("/", httpapi.NotFound)
	return mux
}
