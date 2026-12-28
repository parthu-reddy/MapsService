package routing

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"math/big"
	"net/http"
	"strconv"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/pgtx"
	"mapsservice.local/maps/internal/routinggraph"
)

type ProfileCandidateRequest struct {
	CoveredRequest
	Vehicle        *routinggraph.Vehicle `json:"vehicle,omitempty"`
	ExcludeFerries bool                  `json:"exclude_ferries,omitempty"`
	ProfileGate    string                `json:"profile_gate,omitempty"`
	ProfileRelease string                `json:"profile_release,omitempty"`
	Heading        *int                  `json:"-"` // from the first of the locations
}

func (q *ProfileCandidateRequest) UnmarshalJSON(raw []byte) error {
	var fields map[string]json.RawMessage
	if json.Unmarshal(raw, &fields) != nil {
		return routinggraph.ErrInput
	}
	for _, name := range []string{"vehicle", "exclude_ferries", "profile_gate", "profile_release"} {
		value, ok := fields[name]
		if !ok {
			continue
		}
		if bytes.Equal(bytes.TrimSpace(value), []byte("null")) {
			return routinggraph.ErrInput
		}
		switch name {
		case "vehicle":
			var members map[string]json.RawMessage
			if json.Unmarshal(value, &members) != nil || len(members) != 4 {
				return routinggraph.ErrInput
			}
			for _, key := range []string{"height_m", "width_m", "length_m", "weight_kg"} {
				if members[key] == nil || bytes.Equal(bytes.TrimSpace(members[key]), []byte("null")) {
					return routinggraph.ErrInput
				}
				// Inspect the original number before float64 can erase a subprecision
				// excess such as 3.0000000000000001. Bound arithmetic before big.Rat.
				var number json.Number
				if json.Unmarshal(members[key], &number) != nil || len(number) > 64 {
					return routinggraph.ErrInput
				}
				value, err := strconv.ParseFloat(number.String(), 64)
				if err != nil || value <= 0 || value > 100000 {
					return routinggraph.ErrInput
				}
				r, ok := new(big.Rat).SetString(number.String())
				if !ok {
					return routinggraph.ErrInput
				}
				scale := big.NewRat(100, 1)
				if key == "weight_kg" {
					scale = big.NewRat(1, 10)
				}
				if !r.Mul(r, scale).IsInt() {
					return routinggraph.ErrInput
				}
			}
			decoder := json.NewDecoder(bytes.NewReader(value))
			decoder.DisallowUnknownFields()
			if decoder.Decode(&q.Vehicle) != nil {
				return routinggraph.ErrInput
			}
		case "exclude_ferries":
			if json.Unmarshal(value, &q.ExcludeFerries) != nil {
				return routinggraph.ErrInput
			}
		case "profile_gate":
			if json.Unmarshal(value, &q.ProfileGate) != nil || !releasePattern.MatchString(q.ProfileGate) {
				return routinggraph.ErrInput
			}
		case "profile_release":
			if json.Unmarshal(value, &q.ProfileRelease) != nil || !releasePattern.MatchString(q.ProfileRelease) {
				return routinggraph.ErrInput
			}
		}
		delete(fields, name)
	}
	var err error
	if fields["locations"], q.Heading, err = routinggraph.TakeHeading(fields["locations"]); err != nil {
		return routinggraph.ErrInput
	}
	remaining, _ := json.Marshal(fields)
	return q.CoveredRequest.UnmarshalJSON(remaining)
}

type ProfileCandidateRoute struct {
	routinggraph.ProfileRoute
	CoverageSnapshot      string          `json:"coverage_snapshot"`
	CoverageSourceRelease string          `json:"coverage_source_release_id"`
	ProfileGate           string          `json:"profile_gate"`
	Snapped               [][2][2]float64 `json:"snapped_leg_endpoints"`
}
type ProfileCandidateCapabilities struct {
	TypedControls      *ControlBinding `json:"typed_controls,omitempty"`
	Scope              string          `json:"scope"`
	GraphRelease       string          `json:"graph_release"`
	CoverageSnapshot   string          `json:"coverage_snapshot"`
	ProfileGate        string          `json:"profile_gate"`
	ProductionAdmitted bool            `json:"production_admitted"`
	Modes              []Mode          `json:"modes"`
	TruckDimensions    []string        `json:"truck_dimensions"`
	FerryExclusion     bool            `json:"ferry_exclusion"`
	AccessPolicy       string          `json:"access_policy"`
	ETAModel           string          `json:"eta_model"`
	DepartureTime      bool            `json:"departure_time"`
	LiveTraffic        bool            `json:"live_traffic"`
}

// ProfileCandidateHandler composes only locally validated, coverage-bound
// synthetic profiles. The product command remains unchanged. No certificate
// can be installed through HTTP; nil/stale gates fail closed.
func ProfileCandidateHandler(pool *routinggraph.Pool, coverage *Coverage, profiles *routinggraph.ProfileGate) http.Handler {
	mux := http.NewServeMux()
	gate := make(chan struct{}, 1)
	enter := func(w http.ResponseWriter, r *http.Request) bool {
		select {
		case gate <- struct{}{}:
			return true
		default:
			httpapi.Fail(w, r, 429, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
			return false
		}
	}
	ready := func(ctx context.Context) bool {
		started := time.Now()
		if pool == nil || coverage == nil || profiles == nil || profiles.Graph() != coverage.graph {
			httpapi.DependencyFailure(ctx, httpapi.RoutingProfileGraph, started, errors.New("profile_configuration_unavailable"))
			return false
		}
		lease, e := pool.Pin(profiles.Graph())
		if e != nil {
			httpapi.DependencyFailure(ctx, httpapi.RoutingProfileGraph, started, e)
			return false
		}
		_, e = lease.Check(ctx)
		if e != nil {
			httpapi.DependencyFailure(ctx, httpapi.RoutingProfileGraph, started, e)
			return false
		}
		tx, e := coverageTx(ctx, coverage.db)
		if e != nil {
			httpapi.DependencyFailure(ctx, httpapi.RoutingProfileCoverage, started, e)
			return false
		}
		defer pgtx.Rollback(tx)
		var valid bool
		e = tx.QueryRow(ctx, `SELECT public.ST_IsValid(public.ST_GeomFromEWKB($1))`, coverage.ewkb).Scan(&valid)
		if e != nil || !valid {
			httpapi.DependencyFailure(ctx, httpapi.RoutingProfileCoverage, started, e)
		}
		return e == nil && valid
	}
	mux.HandleFunc("/api/v1/routes/capabilities", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.CapabilitiesOperation)
		if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
			return
		}
		if !enter(w, r) {
			return
		}
		defer func() { <-gate }()
		view := ProfileCandidateCapabilities{Scope: "inactive_synthetic_validated_profiles", ETAModel: "static_model", AccessPolicy: "source_guarded_private_denial_destination_endpoints_only", Modes: []Mode{}, TruckDimensions: []string{}}
		active := ready(r.Context())
		if active {
			view.GraphRelease = profiles.Graph()
			view.ProfileGate = profiles.Release()
			view.CoverageSnapshot = coverage.id
			view.TruckDimensions = []string{"height_m", "width_m", "length_m", "weight_kg"}
			view.FerryExclusion = true
		}
		for _, p := range []string{"car", "truck", "bicycle", "pedestrian", "motorcycle", "transit"} {
			mode := Mode{Profile: p, Reason: "PROFILE_NOT_VALIDATED"}
			switch {
			case profiles.Allows(p) && active:
				mode.Available = true
				mode.Reason = "SYNTHETIC_CORPUS_ONLY"
			case profiles.Allows(p):
				// Validated, but the graph or coverage cannot be checked now.
				mode.Reason = "GRAPH_UNAVAILABLE"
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
		var q ProfileCandidateRequest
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
		switch q.Profile {
		case "car", "truck", "bicycle", "pedestrian":
		case "motorcycle", "transit":
			httpapi.Fail(w, r, 422, "CAPABILITY_UNAVAILABLE", "This profile has not passed validation.")
			return
		default:
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Choose a documented profile.")
			return
		}
		options := routinggraph.ProfileOptions{Profile: q.Profile, Vehicle: q.Vehicle, ExcludeFerries: q.ExcludeFerries, Heading: q.Heading}
		profileRelease, e := options.Release(profiles.Graph())
		if e != nil {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Truck requires four finite named SI dimensions within bounds; other modes cannot supply a vehicle.")
			return
		}
		if !enter(w, r) {
			return
		}
		defer func() { <-gate }()
		if profiles == nil || !profiles.Allows(q.Profile) {
			httpapi.Fail(w, r, 503, "PROFILE_UNAVAILABLE", "A validated profile candidate is unavailable.")
			return
		}
		if coverage == nil {
			httpapi.Fail(w, r, 503, "COVERAGE_UNAVAILABLE", "A verified coverage candidate is unavailable.")
			return
		}
		if pool == nil {
			httpapi.Fail(w, r, 503, "GRAPH_UNAVAILABLE", "A verified graph candidate is unavailable.")
			return
		}
		if (q.ProfileGate != "" && q.ProfileGate != profiles.Release()) || (q.ProfileRelease != "" && q.ProfileRelease != profileRelease) || (q.CoverageSnapshot != "" && q.CoverageSnapshot != coverage.id) {
			httpapi.Fail(w, r, 409, "RELEASE_MISMATCH", "The requested profile or coverage context is stale.")
			return
		}
		lease, e := pool.Pin(q.GraphRelease)
		if e == nil && (lease.GraphRelease != profiles.Graph() || coverage.graph != profiles.Graph()) {
			e = routinggraph.ErrStale
		}
		ctx, cancel := context.WithTimeout(r.Context(), 4*time.Second)
		defer cancel()
		if e == nil {
			e = coverage.inputs(ctx, points)
		}
		var route routinggraph.ProfileRoute
		if e == nil {
			route, e = profiles.Route(ctx, lease, points, options)
		}
		if e == nil {
			e = coverage.path(ctx, route.Route)
		}
		if e != nil {
			switch {
			case errors.Is(e, ErrOutsideCoverage):
				httpapi.Fail(w, r, 422, "OUT_OF_COVERAGE", "The input, snapped endpoint or path leaves candidate coverage.")
			case errors.Is(e, routinggraph.ErrRouteAccess):
				httpapi.Fail(w, r, 422, "ROUTE_ACCESS_REJECTED", "The native path cannot satisfy the declared source access policy.")
			case errors.Is(e, routinggraph.ErrNoRoute):
				httpapi.Fail(w, r, 422, "NO_ROUTE", "No connected route was found in the candidate graph.")
			case errors.Is(e, ErrCoverageUnavailable):
				httpapi.Fail(w, r, 503, "COVERAGE_UNAVAILABLE", "Coverage validation is unavailable.")
			case errors.Is(e, routinggraph.ErrStale):
				httpapi.Fail(w, r, 409, "RELEASE_MISMATCH", "The requested release context is stale.")
			case errors.Is(e, routinggraph.ErrBusy):
				httpapi.Fail(w, r, 429, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
			default:
				httpapi.Fail(w, r, 503, "GRAPH_UNAVAILABLE", "The graph or routing engine is unavailable.")
			}
			return
		}
		route.CoverageValidated = true
		out := ProfileCandidateRoute{ProfileRoute: route, CoverageSnapshot: coverage.id, CoverageSourceRelease: coverage.release, ProfileGate: profiles.Release(), Snapped: make([][2][2]float64, len(route.Legs))}
		for i, l := range route.Legs {
			out.Snapped[i] = [2][2]float64{l.Geometry[0], l.Geometry[len(l.Geometry)-1]}
		}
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
