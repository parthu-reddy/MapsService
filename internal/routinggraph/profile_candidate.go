package routinggraph

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"math"
	"math/big"
	"net/http"
	"strconv"
	"time"

	"mapsservice.local/maps/internal/routingcontrols"
)

// Vehicle uses named SI units. No native defaults or clamp can silently choose
// a different vehicle. Axle/hazmat/departure/traffic remain unsupported.
type Vehicle struct {
	Height float64 `json:"height_m"`
	Width  float64 `json:"width_m"`
	Length float64 `json:"length_m"`
	Weight float64 `json:"weight_kg"`
}
type ProfileOptions struct {
	Profile        string   `json:"profile"`
	Vehicle        *Vehicle `json:"vehicle,omitempty"`
	ExcludeFerries bool     `json:"exclude_ferries"`
	// Heading is the direction of travel at the first stop. It belongs to one request: no release, saved route or log has it.
	Heading        *int `json:"-"`
	sourceAvoid    []uint64
	sourceAttempts int
	policy         *routingcontrols.Accepted
}

func (o ProfileOptions) native() (string, string, string, map[string]any, error) {
	costing, mode, kind := "", "", ""
	switch o.Profile {
	case "car":
		costing, mode, kind = "auto", "drive", "car"
	case "truck":
		costing, mode, kind = "truck", "drive", "truck"
	case "bicycle":
		costing, mode, kind = "bicycle", "bicycle", "hybrid"
	case "pedestrian":
		costing, mode, kind = "pedestrian", "pedestrian", "foot"
	default:
		return "", "", "", nil, ErrInput
	}
	if (o.Vehicle != nil) != (o.Profile == "truck") {
		return "", "", "", nil, ErrInput
	}
	controls := map[string]any{"ignore_restrictions": false, "ignore_oneways": false, "ignore_access": false, "ignore_closures": false, "ignore_non_vehicular_restrictions": false, "exclude_ferries": o.ExcludeFerries, "shortest": false, "private_access_penalty": 450, "speed_types": []string{}, "use_ferry": 1.0}
	if o.Profile == "truck" {
		v := o.Vehicle
		for _, b := range [][3]float64{{v.Height, .1, 10}, {v.Width, .1, 5}, {v.Length, .1, 30}, {v.Weight, 100, 100000}} {
			if !finite(b[0]) || b[0] < b[1] || b[0] > b[2] {
				return "", "", "", nil, ErrInput
			}
		}
		for i, value := range []float64{v.Height, v.Width, v.Length, v.Weight} {
			r, ok := new(big.Rat).SetString(strconv.FormatFloat(value, 'f', -1, 64))
			if !ok {
				return "", "", "", nil, ErrInput
			}
			step := big.NewRat(100, 1)
			if i == 3 {
				step = big.NewRat(1, 10)
			}
			if !r.Mul(r, step).IsInt() {
				return "", "", "", nil, ErrInput
			}
		}
		controls["height"], controls["width"], controls["length"], controls["weight"] = v.Height, v.Width, v.Length, v.Weight/1000
	}
	if o.Profile == "bicycle" {
		controls["bicycle_type"] = "hybrid"
	}
	if o.Profile == "pedestrian" {
		controls["type"] = "foot"
	}
	return costing, mode, kind, controls, nil
}
func (o ProfileOptions) Release(graph string) (string, error) {
	costing, mode, kind, controls, e := o.native()
	if e != nil {
		return "", e
	}
	raw, _ := json.Marshal([]any{"profile-candidate-v1", EngineImage, graph, costing, mode, kind, controls})
	if o.policy != nil {
		p := o.policy.Policy()
		if p.Graph != graph || p.Profile != o.Profile || o.policy.CacheKey() == "" {
			return "", ErrStale
		}
		// The accepted catalogue/profile identity is distinct from this request's
		// vehicle/options identity. Both are included in the controlled release.
		if p.ProfileRelease == "" {
			return "", ErrStale
		}
		raw, _ = json.Marshal([]any{"controlled-profile-v1", raw, o.policy.CacheKey()})
	}
	sum := sha256.Sum256(raw)
	return "sha256:" + hex.EncodeToString(sum[:]), nil
}

type NativeManeuverMode struct {
	Mode string `json:"travel_mode"`
	Type string `json:"travel_type"`
}

type ProfileRoute struct {
	Route
	NativeMode    string                 `json:"native_mode"`
	NativeType    string                 `json:"native_type"`
	UsesFerry     bool                   `json:"uses_ferry"`
	ManeuverModes [][]NativeManeuverMode `json:"maneuver_modes"`
}

// RouteProfileCandidate is a raw inactive engineering operation, not an
// advertised capability. A completed legality certificate gates API use.
func (l Lease) RouteProfileCandidate(parent context.Context, points []Point, options ProfileOptions) (ProfileRoute, error) {
	return l.routeProfileCandidate(parent, points, options, true)
}
func (l Lease) routeProfileCandidate(parent context.Context, points []Point, options ProfileOptions, check bool) (ProfileRoute, error) {
	costing, mode, kind, controls, e := options.native()
	if e != nil || len(points) < 2 || len(points) > RouteLocationLimit || !validHeading(options.Heading) {
		return ProfileRoute{}, ErrInput
	}
	for i, p := range points {
		if !finite(p.Lon) || !finite(p.Lat) || math.Abs(p.Lon) > 180 || math.Abs(p.Lat) > 90 || (i > 0 && p == points[i-1]) {
			return ProfileRoute{}, ErrInput
		}
	}
	ctx, cancel := context.WithTimeout(parent, 4*time.Second)
	defer cancel()
	if check {
		if _, e = l.Check(ctx); e != nil {
			return ProfileRoute{}, e
		}
	}
	p := l.pool
	select {
	case p.gate <- struct{}{}:
		defer func() { <-p.gate }()
	default:
		return ProfileRoute{}, ErrBusy
	}
	locations := routeStops(points, options.Heading)
	body, _ := json.Marshal(map[string]any{"locations": locations, "costing": costing, "units": "kilometers", "language": "en-US", "shape_format": "polyline6", "costing_options": map[string]any{costing: controls}})
	media := "application/json"
	if options.policy != nil {
		body, e = controlledRequest(l.GraphRelease, points, options, 0)
		if e != nil {
			return ProfileRoute{}, e
		}
		media = "application/x-protobuf"
	}
	raw, e := l.profileCallMedia(ctx, "/route", body, media)
	if e != nil {
		return ProfileRoute{}, e
	}
	route, ferry, modes, e := parseProfileCandidate(ctx, raw, points, mode, kind)
	if e != nil {
		return ProfileRoute{}, e
	}
	release, e := options.Release(l.GraphRelease)
	if e != nil {
		return ProfileRoute{}, e
	}
	route.GraphRelease, route.ProfileRelease = l.GraphRelease, release
	route.Profile, route.ETAModel = options.Profile, "static_model"
	route.Requested = append([]Point(nil), points...)
	out := ProfileRoute{Route: route, NativeMode: mode, NativeType: kind, UsesFerry: ferry, ManeuverModes: modes}
	identity, _ := json.Marshal(out)
	sum := sha256.Sum256(identity)
	out.ID = "sha256:" + hex.EncodeToString(sum[:])
	out.ComputedAt = time.Now().UTC().Format(time.RFC3339Nano)
	return out, nil
}
func (l Lease) profileCall(ctx context.Context, path string, body []byte) ([]byte, error) {
	return l.profileCallMedia(ctx, path, body, "application/json")
}
func (l Lease) profileCallMedia(ctx context.Context, path string, body []byte, media string) ([]byte, error) {
	req, _ := http.NewRequestWithContext(ctx, "POST", l.pool.base+path, bytes.NewReader(body))
	req.Header.Set("Content-Type", media)
	response, e := l.pool.client.Do(req)
	if e != nil {
		return nil, ErrUnavailable
	}
	defer response.Body.Close()
	limit := MetadataLimit
	if l.pool.countryBudget {
		limit = 2 << 20
	}
	raw, e := io.ReadAll(io.LimitReader(response.Body, int64(limit+1)))
	if e != nil || len(raw) > limit {
		return nil, ErrResponse
	}
	m, e := l.pool.verify(ctx)
	if e != nil || m.Release != l.GraphRelease || ctx.Err() != nil {
		return nil, ErrUnavailable
	}
	if response.StatusCode != 200 {
		return nil, engineFailure(response.StatusCode, raw)
	}
	return raw, nil
}
func parseProfileCandidate(ctx context.Context, raw []byte, points []Point, mode, kind string) (Route, bool, [][]NativeManeuverMode, error) {
	return parseProfileCandidateLimit(ctx, raw, points, mode, kind, RouteVertexLimit)
}
func parseProfileCandidateLimit(ctx context.Context, raw []byte, points []Point, mode, kind string, vertexLimit int) (Route, bool, [][]NativeManeuverMode, error) {
	// Verify actual native mode before adapting its common geometry/metrics to
	// the existing strict W02 parser. This explicit DTO normalization cannot
	// convert a wrongly costed route into an accepted mode.
	var doc map[string]json.RawMessage
	if json.Unmarshal(raw, &doc) != nil {
		return Route{}, false, nil, ErrResponse
	}
	var trip map[string]json.RawMessage
	if json.Unmarshal(doc["trip"], &trip) != nil {
		return Route{}, false, nil, ErrResponse
	}
	var warnings []struct {
		Code int `json:"code"`
	}
	if json.Unmarshal(trip["warnings"], &warnings) != nil && trip["warnings"] != nil {
		return Route{}, false, nil, ErrResponse
	}
	for _, warning := range warnings {
		if warning.Code == 500 {
			return Route{}, false, nil, ErrResponse
		}
	}
	var summary struct {
		Ferry *bool `json:"has_ferry"`
	}
	if json.Unmarshal(trip["summary"], &summary) != nil || summary.Ferry == nil {
		return Route{}, false, nil, ErrResponse
	}
	var legs []map[string]json.RawMessage
	if json.Unmarshal(trip["legs"], &legs) != nil || len(legs) == 0 {
		return Route{}, false, nil, ErrResponse
	}
	modes := make([][]NativeManeuverMode, len(legs))
	for i, leg := range legs {
		var maneuvers []map[string]json.RawMessage
		if json.Unmarshal(leg["maneuvers"], &maneuvers) != nil || len(maneuvers) == 0 {
			return Route{}, false, nil, ErrResponse
		}
		for _, m := range maneuvers {
			var a, b string
			if json.Unmarshal(m["travel_mode"], &a) != nil || json.Unmarshal(m["travel_type"], &b) != nil || !((a == mode && b == kind) || (mode == "bicycle" && a == "pedestrian" && b == "foot")) {
				return Route{}, false, nil, ErrResponse
			}
			modes[i] = append(modes[i], NativeManeuverMode{a, b})
			m["travel_mode"], m["travel_type"] = json.RawMessage(`"drive"`), json.RawMessage(`"car"`)
		}
		leg["maneuvers"], _ = json.Marshal(maneuvers)
	}
	trip["legs"], _ = json.Marshal(legs)
	doc["trip"], _ = json.Marshal(trip)
	adapted, _ := json.Marshal(doc)
	route, e := parseRouteLimit(ctx, adapted, points, vertexLimit)
	return route, *summary.Ferry, modes, e
}

type ProfileEdge struct {
	ID      string `json:"edge_id"`
	Way     string `json:"osm_way_id"`
	Forward bool   `json:"forward"`
	Begin   int    `json:"begin_shape_index"`
	End     int    `json:"end_shape_index"`
}

// InspectProfilePath is a bounded engineering edge_walk of one returned leg.
// JSON uint64 IDs stay decimal strings; no rounded fractions or durable road
// binding claim is made. There is never a map_snap fallback.
func (l Lease) InspectProfilePath(parent context.Context, leg Leg, options ProfileOptions) ([]ProfileEdge, error) {
	return l.inspectProfilePath(parent, leg, options, true, true)
}

// inspectProfilePath walks one leg through the engine. check runs the readiness
// proof first; a caller that already holds one for this request passes false.
// chunk splits long country legs at native trace limits (inspectCountryChunks).
func (l Lease) inspectProfilePath(parent context.Context, leg Leg, options ProfileOptions, check, chunk bool) ([]ProfileEdge, error) {
	costing, mode, _, controls, e := options.native()
	if e != nil || len(leg.Geometry) < 2 || len(leg.Geometry) > l.vertexLimit() {
		return nil, ErrInput
	}
	if l.pool.countryBudget && chunk && len(leg.Geometry) > 2 {
		return l.inspectCountryChunks(parent, leg, options, check)
	}
	ctx, cancel := context.WithTimeout(parent, l.operationTimeout(3*time.Second))
	defer cancel()
	if check {
		if _, e = l.Check(ctx); e != nil {
			return nil, e
		}
	}
	if !l.pool.acquire(ctx) {
		return nil, ErrBusy
	}
	defer l.pool.release()
	shape := make([]map[string]float64, len(leg.Geometry))
	for i, p := range leg.Geometry {
		shape[i] = map[string]float64{"lon": p[0], "lat": p[1]}
	}
	attrs := []string{"edge.id", "edge.way_id", "edge.forward", "edge.begin_shape_index", "edge.end_shape_index", "edge.travel_mode", "shape"}
	body, _ := json.Marshal(map[string]any{"shape": shape, "shape_match": "edge_walk", "costing": costing, "units": "kilometers", "costing_options": map[string]any{costing: controls}, "filters": map[string]any{"action": "include", "attributes": attrs}})
	raw, e := l.profileCall(ctx, "/trace_attributes", body)
	if e != nil {
		return nil, e
	}
	var doc struct {
		Shape string `json:"shape"`
		Edges []struct {
			ID      json.Number `json:"id"`
			Way     json.Number `json:"way_id"`
			Forward *bool       `json:"forward"`
			Begin   *int        `json:"begin_shape_index"`
			End     *int        `json:"end_shape_index"`
			Mode    string      `json:"travel_mode"`
		} `json:"edges"`
	}
	if json.Unmarshal(raw, &doc) != nil || len(doc.Edges) < 1 || len(doc.Edges) > l.vertexLimit() {
		return nil, ErrResponse
	}
	decoded, e := routeShapeLimit(doc.Shape, l.vertexLimit())
	if e != nil {
		return nil, ErrResponse
	}
	// Pinned native edge_walk may append the zero-length beginning of the next
	// edge at an exact node endpoint. Remove only consecutive identical points
	// and reject every actual geometric difference from the calculated path.
	compact := make([][2]float64, 0, len(decoded))
	index := make([]int, len(decoded))
	for i, p := range decoded {
		if len(compact) == 0 || p != compact[len(compact)-1] {
			compact = append(compact, p)
		}
		index[i] = len(compact) - 1
	}
	expected := make([][2]float64, 0, len(leg.Geometry))
	for _, p := range leg.Geometry {
		if len(expected) == 0 || p != expected[len(expected)-1] {
			expected = append(expected, p)
		}
	}
	if len(compact) != len(expected) {
		return nil, ErrResponse
	}
	for i, p := range compact {
		if p != expected[i] && !(l.pool.countryBudget && (i == 0 || i == len(compact)-1) && sameBoundaryQuantum(p, expected[i])) {
			return nil, ErrResponse
		}
	}
	out := make([]ProfileEdge, 0, len(doc.Edges))
	last := 0
	for _, edge := range doc.Edges {
		id, a := strconv.ParseUint(edge.ID.String(), 10, 64)
		way, b := strconv.ParseUint(edge.Way.String(), 10, 64)
		if a != nil || b != nil || id == 0 || way == 0 || edge.Forward == nil || edge.Begin == nil || edge.End == nil || *edge.Begin != last || *edge.End <= *edge.Begin || *edge.End >= len(decoded) || !(edge.Mode == mode || (mode == "bicycle" && edge.Mode == "pedestrian")) {
			return nil, ErrResponse
		}
		last = *edge.End
		if index[*edge.Begin] == index[*edge.End] {
			continue
		}
		out = append(out, ProfileEdge{edge.ID.String(), edge.Way.String(), *edge.Forward, index[*edge.Begin], index[*edge.End]})
	}
	if last != len(decoded)-1 || len(out) == 0 {
		return nil, ErrResponse
	}
	return out, nil
}
