package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"regexp"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/routinggraph"
)

type CandidateRequest struct {
	Locations    []httpapi.Coordinate `json:"locations"`
	Profile      string               `json:"profile"`
	GraphRelease string               `json:"graph_release,omitempty"`
	Options      *struct{}            `json:"options,omitempty"`
}

func (q *CandidateRequest) UnmarshalJSON(raw []byte) error {
	// encoding/json otherwise accepts case aliases and null for plain fields.
	var members map[string]json.RawMessage
	if json.Unmarshal(raw, &members) != nil {
		return routinggraph.ErrInput
	}
	for k, v := range members {
		switch k {
		case "locations", "profile", "graph_release", "options":
		default:
			return routinggraph.ErrInput
		}
		if bytes.Equal(bytes.TrimSpace(v), []byte("null")) {
			return routinggraph.ErrInput
		}
		if k == "graph_release" {
			var release string
			if json.Unmarshal(v, &release) != nil || !releasePattern.MatchString(release) {
				return routinggraph.ErrInput
			}
		}
	}
	var locations []map[string]json.RawMessage
	if json.Unmarshal(members["locations"], &locations) != nil {
		return routinggraph.ErrInput
	}
	for _, p := range locations {
		if len(p) != 2 || p["lon"] == nil || p["lat"] == nil {
			return routinggraph.ErrInput
		}
	}
	type plain CandidateRequest
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	return d.Decode((*plain)(q))
}

type Mode struct {
	Profile   string `json:"profile"`
	Available bool   `json:"available"`
	Reason    string `json:"reason"`
}
type CandidateCapabilities struct {
	Scope              string   `json:"scope"`
	GraphRelease       *string  `json:"graph_release"`
	ProfileRelease     *string  `json:"profile_release"`
	ProductionAdmitted bool     `json:"production_admitted"`
	CoverageValidated  bool     `json:"coverage_validated"`
	ETAModel           string   `json:"eta_model"`
	Modes              []Mode   `json:"modes"`
	Options            []string `json:"options"`
	LocationLimit      int      `json:"max_locations"`
	VertexLimit        int      `json:"max_vertices"`
	SnapRadius         int      `json:"snap_radius_m"`
	Deadline           int      `json:"deadline_ms"`
	Concurrency        int      `json:"max_concurrent_requests"`
	ExactEdges         bool     `json:"exact_edges"`
	Matching           bool     `json:"matching"`
	LiveTraffic        bool     `json:"live_traffic"`
}

var releasePattern = regexp.MustCompile(`^sha256:[0-9a-f]{64}$`)

// CandidateHandler is an in-process engineering composition. The product
// command keeps Handler() (unavailable) until coverage/admission integration.
// Only an operator-owned supervised Pool can supply an immutable graph lease.
func CandidateHandler(pool *routinggraph.Pool) http.Handler {
	mux := http.NewServeMux()
	gate := make(chan struct{}, 1)
	admit := func(w http.ResponseWriter, r *http.Request) bool {
		select {
		case gate <- struct{}{}:
			return true
		default:
			httpapi.Fail(w, r, 429, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
			return false
		}
	}
	mux.HandleFunc("/api/v1/routes/capabilities", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.CapabilitiesOperation)
		if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
			return
		}
		if !admit(w, r) {
			return
		}
		defer func() { <-gate }()
		view := CandidateCapabilities{Scope: "inactive_synthetic_candidate", ETAModel: "static_model", Options: []string{}, LocationLimit: 16, VertexLimit: 1000, SnapRadius: 50, Deadline: 4000, Concurrency: 1}
		ready := false
		if pool != nil {
			l, e := pool.Pin("")
			if e == nil {
				if _, e = l.Check(r.Context()); e == nil {
					view.GraphRelease = &l.GraphRelease
					view.ProfileRelease = &l.ProfileRelease
					ready = true
				}
			}
		}
		for _, p := range []string{"car", "truck", "bicycle", "pedestrian", "motorcycle", "transit"} {
			mode := Mode{Profile: p, Reason: "PROFILE_NOT_VALIDATED"}
			if p == "car" {
				mode.Available = ready
				mode.Reason = "GRAPH_UNAVAILABLE"
				if ready {
					mode.Reason = "SYNTHETIC_SMOKE_ONLY"
				}
			}
			view.Modes = append(view.Modes, mode)
		}
		httpapi.JSON(w, 200, view)
	})
	mux.HandleFunc("/api/v1/routes/calculate", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.CalculateRoute)
		if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
			return
		}
		var request CandidateRequest
		if !httpapi.DecodeObject(w, r, &request) {
			return
		}
		if len(request.Locations) < 2 || len(request.Locations) > 16 || (request.GraphRelease != "" && !releasePattern.MatchString(request.GraphRelease)) {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Provide 2 to 16 locations and a valid optional graph release.")
			return
		}
		points := make([]routinggraph.Point, len(request.Locations))
		for i, p := range request.Locations {
			if !p.Valid() {
				httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Each location requires finite lon and lat within coordinate ranges.")
				return
			}
			points[i] = routinggraph.Point{Lon: *p.Longitude, Lat: *p.Latitude}
			if i > 0 && points[i] == points[i-1] {
				httpapi.Fail(w, r, 422, "IDENTICAL_LOCATIONS", "Adjacent locations must differ.")
				return
			}
		}
		switch request.Profile {
		case "car":
		case "truck", "bicycle", "pedestrian", "motorcycle", "transit":
			httpapi.Fail(w, r, 422, "CAPABILITY_UNAVAILABLE", "This profile has not passed the required validation.")
			return
		default:
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Choose a documented profile.")
			return
		}
		if !admit(w, r) {
			return
		}
		defer func() { <-gate }()
		if pool == nil {
			httpapi.Fail(w, r, 503, "GRAPH_UNAVAILABLE", "A verified graph candidate is unavailable.")
			return
		}
		lease, e := pool.Pin(request.GraphRelease)
		if e == nil {
			var result routinggraph.Route
			ctx, cancel := context.WithTimeout(r.Context(), 4*time.Second)
			defer cancel()
			result, e = lease.RouteAuto(ctx, points)
			if e == nil {
				httpapi.JSON(w, 200, result)
				return
			}
		}
		switch {
		case errors.Is(e, routinggraph.ErrStale):
			httpapi.Fail(w, r, 409, "RELEASE_MISMATCH", "The requested graph context is stale.")
		case errors.Is(e, routinggraph.ErrBusy):
			httpapi.Fail(w, r, 429, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
		case errors.Is(e, routinggraph.ErrNoRoute):
			httpapi.Fail(w, r, 422, "NO_ROUTE", "No connected route was found in the candidate graph.")
		default:
			httpapi.Fail(w, r, 503, "GRAPH_UNAVAILABLE", "The graph or routing engine is unavailable.")
		}
	})
	mux.HandleFunc("/", httpapi.NotFound)
	return mux
}
