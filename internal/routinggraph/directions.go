package routinggraph

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"encoding/xml"
	"errors"
	"log/slog"
	"math"
	"slices"
	"strconv"
	"strings"
	"time"
)

// Directions retain each native alternative as a complete path/metrics/narrative
// unit. No alternate is synthesized by changing costing or optimizing stops.
var ErrLocationsTooClose = errors.New("LOCATIONS_TOO_CLOSE")
var ErrDirectionPath = errors.New("PATH_VERIFICATION_UNAVAILABLE")

type Direction struct {
	ProfileRoute
	EdgeWalks [][]ProfileEdge `json:"edge_walks"`
}

func (g *ProfileGate) Directions(parent context.Context, l Lease, points []Point, opt ProfileOptions) ([]Direction, error) {
	if g == nil || !g.Allows(opt.Profile) {
		return nil, ErrProfileLegality
	}
	if g.graph != l.GraphRelease {
		return nil, ErrStale
	}
	return l.directions(parent, points, opt)
}
func (l Lease) directions(parent context.Context, points []Point, opt ProfileOptions) ([]Direction, error) {
	return l.directionsConfigured(parent, points, opt, true)
}
func (l Lease) directionsConfigured(parent context.Context, points []Point, opt ProfileOptions, alternatives bool) (out []Direction, err error) {
	costing, mode, kind, controls, e := opt.native()
	if e != nil || len(points) < 2 || len(points) > RouteLocationLimit {
		return nil, ErrInput
	}
	for i, p := range points {
		if !finite(p.Lon) || !finite(p.Lat) || math.Abs(p.Lon) > 180 || math.Abs(p.Lat) > 90 || i > 0 && p == points[i-1] {
			return nil, ErrInput
		}
	}
	for i := 1; i < len(points); i++ {
		if nearMetres([2]float64{points[i].Lon, points[i].Lat}, points[i-1], 5) {
			return nil, ErrLocationsTooClose
		}
	}
	ctx, cancel := context.WithTimeout(parent, l.directionsTimeout(points))
	defer cancel()
	started, attempts, avoided, readinessReused, avoidReused, openRoad := time.Now(), 0, 0, false, false, false
	if l.pool.countryBudget {
		defer func() {
			logCountryDirections(started, attempts, avoided, readinessReused, avoidReused, openRoad, err)
		}()
	}
	// One readiness proof covers every engine call of this request, including
	// source-policy retries; a country pool shares it for CheckReuse. Each engine
	// response is still verified against the pinned graph (profileCallMedia).
	if _, readinessReused, e = l.checkShared(ctx); e != nil {
		return nil, e
	}
	native := nativeRoute{costing: costing, mode: mode, kind: kind, controls: controls, requested: points}
	search := func(points []Point) ([]Direction, error) {
		out, used, reused, n, e := l.directionsSearch(ctx, points, opt, native, alternatives)
		attempts, avoided, avoidReused = attempts+n, used, avoidReused || reused
		return out, e
	}
	out, err = search(points)
	if !l.pool.countryBudget || opt.policy != nil || !needsOpenRoad(err) {
		return out, err
	}
	// No route from the roads beside the stops. Try again from the nearest open ones. A further search never makes the
	// answer worse: the first refusal stands unless one succeeds or the request runs out of time. Classes often name the
	// same roads; those are searched once, as the engine would only give the same answer again.
	searched := [][]Point{points}
	for _, class := range openRoadClasses {
		moved, e := l.openRoads(ctx, points, opt, native, class)
		if e == nil && slices.ContainsFunc(searched, func(p []Point) bool { return slices.Equal(p, moved) }) {
			continue
		}
		if e == nil {
			searched = append(searched, moved)
			var found []Direction
			if found, e = search(moved); e == nil {
				openRoad = true
				return found, nil
			}
		}
		if ctx.Err() != nil {
			return nil, ErrUnavailable
		}
		if errors.Is(e, ErrBusy) {
			return nil, ErrBusy
		}
	}
	return nil, err
}

// directionsSearch asks for routes between points, and again without the roads that the original source denies. It also
// tells how many roads it avoided, whether it knew them already, and how many searches it made.
func (l Lease) directionsSearch(ctx context.Context, points []Point, opt ProfileOptions, native nativeRoute, alternatives bool) (out []Direction, avoided int, avoidReused bool, attempts int, err error) {
	defer func() { avoided = len(opt.sourceAvoid) }()
	// A repeated country request starts where the previous one's source-policy
	// retries ended, so it does not rediscover the same denied edges.
	key := ""
	if l.pool.countryBudget && opt.policy == nil && len(opt.sourceAvoid) == 0 {
		key = avoidKey(l.GraphRelease, points, opt, alternatives)
		if s, ok := l.pool.knownAvoid(key); ok {
			opt.sourceAvoid, opt.sourceAttempts, alternatives, avoidReused = s.edges, s.attempts, false, true
		}
	}
	for {
		attempts++
		out, denied, e := l.directionsAttempt(ctx, points, opt, native, alternatives)
		if denied == nil {
			if e == nil && key != "" && opt.sourceAttempts > 0 {
				l.pool.rememberAvoid(key, avoidState{edges: opt.sourceAvoid, attempts: opt.sourceAttempts})
			}
			return out, 0, avoidReused, attempts, e
		}
		// Valhalla does not know the original-source access policy. A country route
		// that used denied ways is searched again without them, at most three times
		// and 64 avoided edges, after which the denial is the answer.
		if !l.pool.countryBudget || opt.sourceAttempts >= 3 {
			return nil, 0, avoidReused, attempts, ErrRouteAccess
		}
		added := false
		for _, id := range denied.edges {
			found := false
			for _, old := range opt.sourceAvoid {
				if id == old {
					found = true
				}
			}
			if !found {
				opt.sourceAvoid = append(opt.sourceAvoid, id)
				added = true
			}
		}
		if !added || len(opt.sourceAvoid) > 64 {
			return nil, 0, avoidReused, attempts, ErrRouteAccess
		}
		opt.sourceAttempts++
		alternatives = false
	}
}

type nativeRoute struct {
	costing, mode, kind string
	controls            map[string]any
	requested           []Point // the stops as asked for; the points searched may be the nearest open roads
}

// directionsAttempt runs one native search and checks every returned path. A
// path that uses denied ways returns them in denied for the caller to avoid.
func (l Lease) directionsAttempt(ctx context.Context, points []Point, opt ProfileOptions, native nativeRoute, alternatives bool) ([]Direction, *sourceAccessError, error) {
	locations := make([]map[string]any, len(points))
	for i, p := range points {
		locations[i] = map[string]any{"lon": p.Lon, "lat": p.Lat, "type": "break", "radius": 50, "search_cutoff": 50, "minimum_reachability": 0}
	}
	alternates := 0
	if len(points) == 2 && alternatives {
		alternates = 2
	}
	body, _ := json.Marshal(map[string]any{"locations": locations, "costing": native.costing, "units": "kilometers", "language": "en-US", "shape_format": "polyline6", "costing_options": map[string]any{native.costing: native.controls}, "alternates": alternates})
	media := "application/json"
	var e error
	if opt.policy != nil {
		body, e = controlledRequest(l.GraphRelease, points, opt, alternates)
		if e != nil {
			return nil, nil, e
		}
		media = "application/x-protobuf"
	}
	if len(opt.sourceAvoid) > 0 {
		body, e = sourceAvoidRequest(points, opt)
		if e != nil {
			return nil, nil, e
		}
		media = "application/x-protobuf"
	}
	if !l.pool.acquire(ctx) {
		return nil, nil, ErrBusy
	}
	raw, e := l.profileCallMedia(ctx, "/route", body, media)
	l.pool.release()
	if e != nil {
		// Once trusted source policy rejected a native path, a failed search
		// without those edges is an access refusal. Preserve that cause for
		// callers instead of reporting ordinary disconnected coverage.
		if len(opt.sourceAvoid) > 0 && errors.Is(e, ErrNoRoute) {
			return nil, nil, ErrRouteAccess
		}
		return nil, nil, e
	}
	var doc struct {
		Trip       json.RawMessage   `json:"trip"`
		Alternates []json.RawMessage `json:"alternates"`
	}
	if json.Unmarshal(raw, &doc) != nil || len(doc.Trip) == 0 || len(doc.Alternates) > alternates {
		return nil, nil, ErrResponse
	}
	release, _ := opt.Release(l.GraphRelease)
	out := make([]Direction, 0, 1+len(doc.Alternates))
	seen := map[string]bool{}
	for i, candidate := range append([]json.RawMessage{raw}, doc.Alternates...) {
		d, err := l.checkedDirection(ctx, candidate, points, opt, native, release)
		if err == nil {
			// Duplicated native paths are protocol errors, not extra choices.
			path, _ := json.Marshal(d.EdgeWalks)
			if seen[string(path)] {
				err = ErrResponse
			}
			seen[string(path)] = true
		}
		if err != nil && i > 0 && l.pool.countryBudget {
			// The first route is already proven. On the country graph a second choice that uses a private road, cannot be
			// verified or runs out of time is left out: it must not cost the user the answer they asked for.
			slog.Info("country_directions", "operation", "country_directions", "stage", "alternative_dropped", "error_kind", directionErrorKind(err))
			continue
		}
		if err != nil {
			var denied *sourceAccessError
			errors.As(err, &denied)
			return nil, denied, err
		}
		out = append(out, d)
	}
	return out, nil, nil
}

// checkedDirection holds one native path to the profile, ferry, path and source-access rules.
func (l Lease) checkedDirection(ctx context.Context, candidate json.RawMessage, points []Point, opt ProfileOptions, native nativeRoute, release string) (Direction, error) {
	route, ferry, modes, err := parseProfileCandidateLimit(ctx, candidate, points, native.mode, native.kind, l.vertexLimit())
	if err != nil {
		return Direction{}, err
	}
	if opt.ExcludeFerries && ferry {
		return Direction{}, ErrRouteAccess
	}
	walks, err := l.directionAccess(ctx, route, opt)
	if err != nil {
		return Direction{}, err
	}
	route.GraphRelease, route.ProfileRelease = l.GraphRelease, release
	route.Profile, route.ETAModel = opt.Profile, "static_model"
	route.Requested = append([]Point(nil), native.requested...)
	d := Direction{ProfileRoute: ProfileRoute{Route: route, NativeMode: native.mode, NativeType: native.kind, UsesFerry: ferry, ManeuverModes: modes}, EdgeWalks: walks}
	identity, _ := json.Marshal(d)
	sum := sha256.Sum256(identity)
	d.ID = "sha256:" + hex.EncodeToString(sum[:])
	d.ComputedAt = time.Now().UTC().Format(time.RFC3339Nano)
	return d, nil
}

// logCountryDirections records one line per country directions request. It names
// counts and a finite cause only: no coordinates, way or edge identifiers.
func logCountryDirections(started time.Time, attempts, avoided int, readinessReused, avoidReused, openRoad bool, err error) {
	slog.Info("country_directions", "operation", "country_directions", "stage", "response", "attempts", attempts,
		"avoided_edges", avoided, "readiness_reused", readinessReused, "avoid_reused", avoidReused, "open_road", openRoad, "duration_seconds", time.Since(started).Seconds(), "error_kind", directionErrorKind(err))
}
func directionErrorKind(err error) string {
	switch {
	case err == nil:
		return "none"
	case errors.Is(err, ErrRouteAccess):
		return "route_access"
	case errors.Is(err, ErrBusy):
		return "busy"
	case errors.Is(err, ErrNoRoute):
		return "no_route"
	case errors.Is(err, ErrUnavailable), errors.Is(err, ErrStale):
		return "unavailable"
	case errors.Is(err, ErrInput), errors.Is(err, ErrLocationsTooClose), errors.Is(err, ErrNoNearbyRoad), errors.Is(err, ErrTooComplex):
		return "input"
	}
	return "engine_response"
}

// Keep the W04 source guard for every alternative, including destination-only
// endpoints and unsupported conditional access. Native penalties are preferences.
func (l Lease) directionAccess(ctx context.Context, route Route, opt ProfileOptions) ([][]ProfileEdge, error) {
	policy := map[string]string{}
	if l.pool.sourcePolicy != nil {
		// Disk-backed original-source policies are read for every returned edge.
	} else if l.pool.regionalAccess != nil {
		for id, tags := range l.pool.regionalAccess {
			policy[id] = sourceAccess(tags, opt.Profile)
		}
	} else {
		raw, e := Read(l.pool.root, "source.osm", 1<<20)
		if e != nil {
			return nil, ErrUnavailable
		}
		var source struct {
			Ways []struct {
				ID   int64 `xml:"id,attr"`
				Tags []struct {
					K string `xml:"k,attr"`
					V string `xml:"v,attr"`
				} `xml:"tag"`
			} `xml:"way"`
		}
		if xml.Unmarshal(raw, &source) != nil {
			return nil, ErrResponse
		}
		for _, w := range source.Ways {
			tags := map[string]string{}
			for _, t := range w.Tags {
				tags[t.K] = t.V
			}
			v := tags["access"]
			keys := []string{"vehicle", "motor_vehicle", "motorcar"}
			switch opt.Profile {
			case "truck":
				keys = []string{"vehicle", "motor_vehicle", "hgv"}
			case "bicycle":
				keys = []string{"vehicle", "bicycle"}
			case "pedestrian":
				keys = []string{"foot"}
			}
			for _, k := range keys {
				if x, ok := tags[k]; ok {
					v = x
				}
			}
			for k := range tags {
				if strings.HasSuffix(k, ":conditional") {
					v = "unsupported_conditional"
				}
			}
			policy[strconv.FormatInt(w.ID, 10)] = v
		}

	}
	out := make([][]ProfileEdge, len(route.Legs))
	var deniedAcrossLegs []uint64
	for i, leg := range route.Legs {
		// The request's readiness proof already covers this inspection.
		edges, e := l.inspectProfilePath(ctx, leg, opt, false, true)
		if errors.Is(e, ErrResponse) {
			return nil, ErrDirectionPath
		}
		if e != nil {
			return nil, e
		}
		var denied []uint64
		for j, edge := range edges {
			v, ok := policy[edge.Way]
			if l.pool.sourcePolicy != nil {
				v, ok = l.pool.sourcePolicy(ctx, edge.Way, opt.Profile)
			}
			if !ok {
				return nil, ErrResponse
			}
			if v == "no" || v == "private" || v == "unsupported_conditional" || v == "destination" && j != 0 && j != len(edges)-1 {
				if l.pool.countryBudget {
					denied = append(denied, deniedEdgeID(edge))
					continue
				}
				return nil, ErrRouteAccess
			}
		}
		if len(denied) > 0 {
			// A multi-stop retry must avoid denied edges from every leg at
			// once. Returning on the first leg spends the bounded retry budget
			// rediscovering other legs' restrictions on successive attempts.
			deniedAcrossLegs = append(deniedAcrossLegs, denied...)
			continue
		}
		// InspectProfilePath indexes the compact walk. Publish indexes into
		// this original leg, keeping its duplicate vertices and instructions.
		original := make([]int, 0, len(leg.Geometry))
		for j, p := range leg.Geometry {
			if j == 0 || p != leg.Geometry[j-1] {
				original = append(original, j)
			}
		}
		for j := range edges {
			if edges[j].Begin >= len(original) || edges[j].End >= len(original) {
				return nil, ErrResponse
			}
			edges[j].Begin = original[edges[j].Begin]
			edges[j].End = original[edges[j].End]
		}
		out[i] = edges
	}
	if len(deniedAcrossLegs) > 0 {
		return nil, &sourceAccessError{edges: deniedAcrossLegs}
	}
	return out, nil
}
