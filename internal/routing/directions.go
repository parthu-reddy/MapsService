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
	"slices"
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
	d := &directions{pool: pool, coverage: coverage, profiles: profiles, publish: publish, compile: compile, gate: make(chan struct{}, 1)}
	mux := http.NewServeMux()
	mux.HandleFunc("/api/v1/routes/capabilities", d.capabilities)
	mux.HandleFunc("/api/v1/routes/directions", d.calculate)
	mux.HandleFunc("/", httpapi.NotFound)
	return mux
}

// directions serves one graph, with the profiles and the coverage that were verified for it.
type directions struct {
	pool     *routinggraph.Pool
	coverage *Coverage
	profiles *routinggraph.ProfileGate
	publish  func(context.Context, DirectionSet, routinggraph.ProfileOptions) SelectionPublication
	compile  *ControlCompiler
	gate     chan struct{} // holds the one request that works
}

func (d *directions) enter(w http.ResponseWriter, r *http.Request) bool {
	select {
	case d.gate <- struct{}{}:
		return true
	default:
		httpapi.Fail(w, r, 429, "ROUTING_BUSY", "The routing worker is busy. Retry later.")
		return false
	}
}

func (d *directions) leave() { <-d.gate }

// ready asks the graph and the database now, so that no mode is offered that would fail.
func (d *directions) ready(ctx context.Context) bool {
	if d.pool == nil || d.coverage == nil || d.profiles == nil || d.profiles.Graph() != d.coverage.graph {
		return false
	}
	lease, e := d.pool.Pin(d.profiles.Graph())
	if e != nil {
		return false
	}
	if _, e = lease.Check(ctx); e != nil {
		return false
	}
	tx, e := coverageTx(ctx, d.coverage.db)
	if e != nil {
		return false
	}
	defer pgtx.Rollback(tx)
	var valid bool
	e = tx.QueryRow(ctx, `SELECT public.ST_IsValid(public.ST_GeomFromEWKB($1))`, d.coverage.ewkb).Scan(&valid)
	return e == nil && valid
}

func (d *directions) capabilities(w http.ResponseWriter, r *http.Request) {
	httpapi.Observe(r, httpapi.CapabilitiesOperation)
	if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) || !d.enter(w, r) {
		return
	}
	defer d.leave()
	view := ProfileCandidateCapabilities{Scope: "inactive_synthetic_validated_profiles", ETAModel: "static_model", AccessPolicy: "source_guarded_private_denial_destination_endpoints_only", Modes: []Mode{}, TruckDimensions: []string{}}
	if d.compile != nil {
		view.TypedControls = &d.compile.Binding
	}
	active := d.ready(r.Context())
	if active {
		view.GraphRelease = d.profiles.Graph()
		view.ProfileGate = d.profiles.Release()
		view.CoverageSnapshot = d.coverage.id
		view.TruckDimensions = []string{"height_m", "width_m", "length_m", "weight_kg"}
		view.FerryExclusion = true
	}
	for _, p := range []string{"car", "truck", "bicycle", "pedestrian", "motorcycle", "transit"} {
		mode := Mode{Profile: p, Reason: "PROFILE_NOT_VALIDATED"}
		switch {
		case d.profiles.Allows(p) && active:
			mode.Available = true
			mode.Reason = "SYNTHETIC_CORPUS_ONLY"
		case d.profiles.Allows(p):
			// Validated, but the graph or coverage cannot be checked now.
			mode.Reason = "GRAPH_UNAVAILABLE"
		}
		view.Modes = append(view.Modes, mode)
	}
	httpapi.JSON(w, 200, view)
}

// refusal is an answer that names what the client can do.
type refusal struct {
	status        int
	code, message string
}

func (f *refusal) Error() string { return f.code }

func malformedRoute(message string) error { return &refusal{400, "MALFORMED_REQUEST", message} }

func (d *directions) calculate(w http.ResponseWriter, r *http.Request) {
	httpapi.Observe(r, httpapi.CalculateRoute)
	if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
		return
	}
	var q ProfileCandidateRequest
	if !httpapi.DecodeObject(w, r, &q) {
		return
	}
	points, options, err := d.read(q)
	if err != nil {
		failRoute(w, r, err)
		return
	}
	if !d.enter(w, r) {
		return
	}
	defer d.leave()
	if err = d.current(q, options); err != nil {
		failRoute(w, r, err)
		return
	}
	set, options, err := d.route(r.Context(), q, points, options)
	if err != nil {
		failRoute(w, r, err)
		return
	}
	if d.publish != nil {
		published := d.publish(r.Context(), set, options)
		set.SaveSelection = published.Token
		if published.Token != "" {
			set.RoadInspection = published.RoadAlternatives
		}
	}
	httpapi.JSON(w, 200, set)
}

// read checks everything that the request alone can get wrong, before it takes the worker.
func (d *directions) read(q ProfileCandidateRequest) ([]routinggraph.Point, routinggraph.ProfileOptions, error) {
	options := routinggraph.ProfileOptions{Profile: q.Profile, Vehicle: q.Vehicle, ExcludeFerries: q.ExcludeFerries, Heading: q.Heading}
	if len(q.Locations) < 2 || len(q.Locations) > routinggraph.RouteLocationLimit {
		return nil, options, malformedRoute("Provide 2 to 16 locations.")
	}
	points := make([]routinggraph.Point, len(q.Locations))
	for i, p := range q.Locations {
		if !p.Valid() {
			return nil, options, malformedRoute("Provide finite named coordinates.")
		}
		points[i] = routinggraph.Point{Lon: *p.Longitude, Lat: *p.Latitude}
		if i > 0 && points[i] == points[i-1] {
			return nil, options, &refusal{422, "IDENTICAL_LOCATIONS", "Adjacent locations must differ."}
		}
	}
	switch q.Profile {
	case "car", "truck", "bicycle", "pedestrian":
	case "motorcycle", "transit":
		return nil, options, &refusal{422, "CAPABILITY_UNAVAILABLE", "This profile has not passed validation."}
	default:
		return nil, options, malformedRoute("Choose a documented profile.")
	}
	if q.GraphRelease == "" || q.ProfileGate == "" || q.CoverageSnapshot == "" {
		return nil, options, malformedRoute("Pin the graph, profile gate and coverage from current capabilities.")
	}
	if _, e := options.Release(d.profiles.Graph()); e != nil {
		return nil, options, malformedRoute("Truck requires four finite named SI dimensions within bounds; other modes cannot supply a vehicle.")
	}
	return points, options, nil
}

// current refuses a request that was made against another profile gate or coverage than the one served.
func (d *directions) current(q ProfileCandidateRequest, options routinggraph.ProfileOptions) error {
	if d.profiles == nil || !d.profiles.Allows(q.Profile) {
		return &refusal{503, "PROFILE_UNAVAILABLE", "A validated profile candidate is unavailable."}
	}
	if d.coverage == nil {
		return &refusal{503, "COVERAGE_UNAVAILABLE", "A verified coverage candidate is unavailable."}
	}
	if d.pool == nil {
		return &refusal{503, "GRAPH_UNAVAILABLE", "A verified graph candidate is unavailable."}
	}
	profileRelease, e := options.Release(d.profiles.Graph())
	if e != nil || q.ProfileGate != d.profiles.Release() || q.ProfileRelease != "" && q.ProfileRelease != profileRelease || q.CoverageSnapshot != d.coverage.id {
		return &refusal{409, "RELEASE_MISMATCH", "The requested profile or coverage context is stale."}
	}
	return nil
}

// route calculates on the pinned graph. Every input and every returned path must lie in the coverage.
func (d *directions) route(parent context.Context, q ProfileCandidateRequest, points []routinggraph.Point, options routinggraph.ProfileOptions) (DirectionSet, routinggraph.ProfileOptions, error) {
	lease, e := d.pool.Pin(q.GraphRelease)
	if e != nil {
		return DirectionSet{}, options, e
	}
	if lease.GraphRelease != d.profiles.Graph() || d.coverage.graph != d.profiles.Graph() {
		return DirectionSet{}, options, routinggraph.ErrStale
	}
	ctx, cancel := context.WithTimeout(parent, 4*time.Second)
	defer cancel()
	if e = d.coverage.inputs(ctx, points); e != nil {
		return DirectionSet{}, options, e
	}
	options, controls, e := d.withControls(ctx, options)
	if e != nil {
		return DirectionSet{}, options, e
	}
	routes, e := d.profiles.Directions(ctx, lease, points, options)
	if e != nil {
		return DirectionSet{}, options, e
	}
	for i := range routes {
		if e = d.coverage.path(ctx, routes[i].Route); e != nil {
			return DirectionSet{}, options, e
		}
		routes[i].CoverageValidated = true
	}
	set := DirectionSet{Routes: routes, CoverageSnapshot: d.coverage.id, CoverageSourceRelease: d.coverage.release, ProfileGate: d.profiles.Release(), AlternativesSupported: len(points) == 2, ControlPolicy: controls}
	set.ID = SetID(set)
	return set, options, nil
}

var errControlCompile = errors.New("CONTROL_POLICY_UNAVAILABLE")

// withControls adds the approved road controls of now. A route without a required control is never given.
func (d *directions) withControls(ctx context.Context, options routinggraph.ProfileOptions) (routinggraph.ProfileOptions, *ControlContext, error) {
	if d.compile == nil {
		return options, nil, nil
	}
	started := time.Now()
	policy, e := routingcontrols.Accepted{}, routingcontrols.ErrUnsupported
	if d.compile.Compile != nil {
		policy, e = d.compile.Compile(ctx, options.Profile, started.UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano))
	}
	if e == nil {
		options, e = options.WithControls(policy)
	}
	if e != nil {
		httpapi.DependencyFailure(ctx, httpapi.RoutingControlCompile, started, e)
		if !errors.Is(e, routingcontrols.ErrUnsupported) && !errors.Is(e, routingcontrols.ErrConflict) && !errors.Is(e, routingcontrols.ErrGraph) {
			e = errControlCompile
		}
		return options, nil, e
	}
	p := policy.Policy()
	return options, &ControlContext{Fingerprint: policy.CacheKey(), Epoch: p.Epoch, Departure: p.Departure, PayloadSHA256: p.PayloadHash, Revisions: p.Revisions}, nil
}

// routeRefusals gives each failure of the calculation its public answer; the first match counts.
var routeRefusals = []struct {
	cause  error
	answer refusal
}{
	{routingcontrols.ErrUnsupported, refusal{422, "UNSUPPORTED_ROUTING_CONTROL", "An approved required control is unsupported by this engine context."}},
	{routingcontrols.ErrConflict, refusal{422, "CONTROL_POLICY_CONFLICT", "Approved controls conflict with each other or hard restrictions."}},
	{routingcontrols.ErrGraph, refusal{409, "CONTROL_POLICY_STALE", "The approved control catalogue does not match this graph context."}},
	{errControlCompile, refusal{503, "CONTROL_POLICY_UNAVAILABLE", "Required control compilation is unavailable. Retry after the dependency recovers."}},
	{routinggraph.ErrDirectionPath, refusal{422, "PATH_VERIFICATION_UNAVAILABLE", "The native engine could not verify the exact directed path. Move a stop or try a longer route."}},
	{routinggraph.ErrLocationsTooClose, refusal{422, "LOCATIONS_TOO_CLOSE", "Adjacent stops must be more than 5 metres apart for a verified directed path."}},
	{ErrOutsideCoverage, refusal{422, "OUT_OF_COVERAGE", "The input, snapped endpoint or path leaves candidate coverage."}},
	{routinggraph.ErrRouteAccess, refusal{422, "ROUTE_ACCESS_REJECTED", "The native path cannot satisfy the declared source access policy."}},
	{routinggraph.ErrNoRoute, refusal{422, "NO_ROUTE", "No connected route was found in the candidate graph."}},
	{routinggraph.ErrNoNearbyRoad, refusal{422, "NO_NEARBY_ROAD", "A stop has no routable road within 50 metres."}},
	{ErrCoverageUnavailable, refusal{503, "COVERAGE_UNAVAILABLE", "Coverage validation is unavailable."}},
	{routinggraph.ErrStale, refusal{409, "RELEASE_MISMATCH", "The requested release context is stale."}},
	{routinggraph.ErrBusy, refusal{429, "ROUTING_BUSY", "The routing worker is busy. Retry later."}},
	{routinggraph.ErrTooComplex, refusal{422, "TOO_COMPLEX", "The route geometry exceeds the vertex budget. Add a stop part way or choose closer stops."}},
}

func failRoute(w http.ResponseWriter, r *http.Request, err error) {
	answer := refusal{503, "GRAPH_UNAVAILABLE", "The graph or routing engine is unavailable."}
	var named *refusal
	if errors.As(err, &named) {
		answer = *named
	} else if i := slices.IndexFunc(routeRefusals, func(f struct {
		cause  error
		answer refusal
	}) bool {
		return errors.Is(err, f.cause)
	}); i >= 0 {
		answer = routeRefusals[i].answer
	}
	httpapi.Fail(w, r, answer.status, answer.code, answer.message)
}
