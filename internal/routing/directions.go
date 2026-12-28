package routing

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/pgtx"
	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
	"net/http"
	"time"
)

type DirectionSet struct {
	ID                    string                   `json:"id"`
	Routes                []routinggraph.Direction `json:"routes"`
	CoverageSnapshot      string                   `json:"coverage_snapshot"`
	CoverageSourceRelease string                   `json:"coverage_source_release_id"`
	ProfileGate           string                   `json:"profile_gate"`
	AlternativesSupported bool                     `json:"alternatives_supported"`
	RoadInspection        []int                    `json:"road_inspection,omitempty"`
	SaveSelection         string                   `json:"save_selection,omitempty"`
	ControlPolicy         *ControlContext          `json:"control_policy,omitempty"`
}

// SetID names a direction set by its content: the route ids, coverage and profile gate. Computation time and the
// save token never participate, so the same answer always has the same id (every set producer uses this).
func SetID(set DirectionSet) string {
	ids := make([]string, len(set.Routes))
	for i, r := range set.Routes {
		ids[i] = r.ID
	}
	raw, _ := json.Marshal([]any{ids, set.CoverageSnapshot, set.CoverageSourceRelease, set.ProfileGate})
	sum := sha256.Sum256(raw)
	return "sha256:" + hex.EncodeToString(sum[:])
}

type ControlContext struct {
	Fingerprint   string                     `json:"fingerprint"`
	Epoch         int64                      `json:"epoch"`
	Departure     string                     `json:"accepted_at"`
	PayloadSHA256 string                     `json:"payload_sha256"`
	Revisions     []routingcontrols.Revision `json:"revisions"`
}

type ControlBinding struct {
	CatalogSHA256  string `json:"catalog_sha256"`
	CompilerSHA256 string `json:"compiler_sha256"`
}
type ControlCompiler struct {
	Binding ControlBinding
	Compile func(context.Context, string, string) (routingcontrols.Accepted, error)
}

// DirectionsWithControls compiles currently approved typed rules before native
// pathfinding. It exposes no proposal/approval endpoint or raw policy input.
func DirectionsWithControls(pool *routinggraph.Pool, coverage *Coverage, profiles *routinggraph.ProfileGate, compile ControlCompiler) http.Handler {
	return directionsConfigured(pool, coverage, profiles, nil, &compile)
}

// DirectionsCandidateHandler is operator-configured, inactive candidate serving.
// Production commands keep routing unavailable until source/release admission.
func DirectionsCandidateHandler(pool *routinggraph.Pool, coverage *Coverage, profiles *routinggraph.ProfileGate) http.Handler {
	return DirectionsWithSelection(pool, coverage, profiles, nil)
}

// SelectionPublication identifies a staged set and the alternatives with
// server-verified native road bindings. It carries no private authority.
type SelectionPublication struct {
	Token            string
	RoadAlternatives []int
}

// DirectionsWithSelection stages the exact accepted response in an optional
// trusted store. Public calculations do not acquire private authority.
func DirectionsWithSelection(pool *routinggraph.Pool, coverage *Coverage, profiles *routinggraph.ProfileGate, publish func(context.Context, DirectionSet, routinggraph.ProfileOptions) SelectionPublication) http.Handler {
	return directionsConfigured(pool, coverage, profiles, publish, nil)
}

func directionsConfigured(pool *routinggraph.Pool, coverage *Coverage, profiles *routinggraph.ProfileGate, publish func(context.Context, DirectionSet, routinggraph.ProfileOptions) SelectionPublication, compile *ControlCompiler) http.Handler {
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
		if pool == nil || coverage == nil || profiles == nil || profiles.Graph() != coverage.graph {
			return false
		}
		lease, e := pool.Pin(profiles.Graph())
		if e != nil {
			return false
		}
		_, e = lease.Check(ctx)
		if e != nil {
			return false
		}
		tx, e := coverageTx(ctx, coverage.db)
		if e != nil {
			return false
		}
		defer pgtx.Rollback(tx)
		var valid bool
		e = tx.QueryRow(ctx, `SELECT public.ST_IsValid(public.ST_GeomFromEWKB($1))`, coverage.ewkb).Scan(&valid)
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
		if compile != nil {
			view.TypedControls = &compile.Binding
		}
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
	mux.HandleFunc("/api/v1/routes/directions", func(w http.ResponseWriter, r *http.Request) {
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
		if q.GraphRelease == "" || q.ProfileGate == "" || q.CoverageSnapshot == "" {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Pin the graph, profile gate and coverage from current capabilities.")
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
		var routes []routinggraph.Direction
		var accepted *routingcontrols.Accepted
		controlFailure := false
		if e == nil && compile != nil {
			compileStarted := time.Now()
			var policy routingcontrols.Accepted
			var err error
			if compile.Compile == nil {
				err = routingcontrols.ErrUnsupported
			} else {
				policy, err = compile.Compile(ctx, q.Profile, time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))
			}
			if err == nil {
				options, err = options.WithControls(policy)
				accepted = &policy
			}
			e = err
			controlFailure = err != nil
			if err != nil {
				httpapi.DependencyFailure(ctx, httpapi.RoutingControlCompile, compileStarted, err)
			}
		}
		if e == nil {
			routes, e = profiles.Directions(ctx, lease, points, options)
		}
		if e == nil {
			for _, route := range routes {
				if e = coverage.path(ctx, route.Route); e != nil {
					break
				}
			}
		}

		if e != nil {
			switch {
			case errors.Is(e, routingcontrols.ErrUnsupported):
				httpapi.Fail(w, r, 422, "UNSUPPORTED_ROUTING_CONTROL", "An approved required control is unsupported by this engine context.")
			case errors.Is(e, routingcontrols.ErrConflict):
				httpapi.Fail(w, r, 422, "CONTROL_POLICY_CONFLICT", "Approved controls conflict with each other or hard restrictions.")
			case errors.Is(e, routingcontrols.ErrGraph):
				httpapi.Fail(w, r, 409, "CONTROL_POLICY_STALE", "The approved control catalogue does not match this graph context.")
			case controlFailure:
				httpapi.Fail(w, r, 503, "CONTROL_POLICY_UNAVAILABLE", "Required control compilation is unavailable. Retry after the dependency recovers.")
			case errors.Is(e, routinggraph.ErrDirectionPath):
				httpapi.Fail(w, r, 422, "PATH_VERIFICATION_UNAVAILABLE", "The native engine could not verify the exact directed path. Move a stop or try a longer route.")
			case errors.Is(e, routinggraph.ErrLocationsTooClose):
				httpapi.Fail(w, r, 422, "LOCATIONS_TOO_CLOSE", "Adjacent stops must be more than 5 metres apart for a verified directed path.")
			case errors.Is(e, ErrOutsideCoverage):
				httpapi.Fail(w, r, 422, "OUT_OF_COVERAGE", "The input, snapped endpoint or path leaves candidate coverage.")
			case errors.Is(e, routinggraph.ErrRouteAccess):
				httpapi.Fail(w, r, 422, "ROUTE_ACCESS_REJECTED", "The native path cannot satisfy the declared source access policy.")
			case errors.Is(e, routinggraph.ErrNoRoute):
				httpapi.Fail(w, r, 422, "NO_ROUTE", "No connected route was found in the candidate graph.")
			case errors.Is(e, routinggraph.ErrNoNearbyRoad):
				httpapi.Fail(w, r, 422, "NO_NEARBY_ROAD", "A stop has no routable road within 50 metres.")
			case errors.Is(e, ErrCoverageUnavailable):
				httpapi.Fail(w, r, 503, "COVERAGE_UNAVAILABLE", "Coverage validation is unavailable.")
			case errors.Is(e, routinggraph.ErrStale):
				httpapi.Fail(w, r, 409, "RELEASE_MISMATCH", "The requested release context is stale.")
			case errors.Is(e, routinggraph.ErrBusy):
				httpapi.Fail(w, r, 429, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
			case errors.Is(e, routinggraph.ErrTooComplex):
				httpapi.Fail(w, r, 422, "TOO_COMPLEX", "The route geometry exceeds the vertex budget. Add a stop part way or choose closer stops.")
			default:
				httpapi.Fail(w, r, 503, "GRAPH_UNAVAILABLE", "The graph or routing engine is unavailable.")
			}
			return
		}
		out := DirectionSet{Routes: routes, CoverageSnapshot: coverage.id, CoverageSourceRelease: coverage.release, ProfileGate: profiles.Release(), AlternativesSupported: len(points) == 2}
		if accepted != nil {
			p := accepted.Policy()
			out.ControlPolicy = &ControlContext{Fingerprint: accepted.CacheKey(), Epoch: p.Epoch, Departure: p.Departure, PayloadSHA256: p.PayloadHash, Revisions: p.Revisions}
		}
		for i := range out.Routes {
			out.Routes[i].CoverageValidated = true
		}
		out.ID = SetID(out)
		if publish != nil {
			published := publish(r.Context(), out, options)
			out.SaveSelection = published.Token
			if published.Token != "" {
				out.RoadInspection = published.RoadAlternatives
			}
		}
		httpapi.JSON(w, 200, out)
	})
	mux.HandleFunc("/", httpapi.NotFound)
	return mux
}
