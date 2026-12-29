package routinggraph

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"mapsservice.local/maps/internal/platform/geodesy"
	"math"
	"net/http"
	"time"
)

var ErrBusy = errors.New("ROUTING_BUSY")
var ErrNoRoute = errors.New("NO_ROUTE")
var ErrResponse = errors.New("INVALID_ENGINE_RESPONSE")
var ErrInput = errors.New("INVALID_ROUTE_INPUT")

// ErrNoNearbyRoad is Valhalla's error 171 ("No suitable edges near location"): a stop has no routable edge within the
// 50 m search cutoff. It is the caller's input, not an outage; directions handlers answer 422 NO_NEARBY_ROAD (until
// 3 Dec 2026 it fell through to 503 GRAPH_UNAVAILABLE, so a stop in a park or a settlement point read as an outage).
var ErrNoNearbyRoad = errors.New("NO_NEARBY_ROAD")

// engineFailure classifies a non-200 Valhalla answer. Only the pinned native codes are caller errors: 442 is a
// disconnected path and 171 a stop with no edge in reach. 443 is a path walk that stopped before the end of the path: the
// engine works, the path is unproven. Everything else stays ErrUnavailable.
func engineFailure(status int, raw []byte) error {
	var failure struct {
		Code *int `json:"error_code"`
	}
	if status != 400 || json.Unmarshal(raw, &failure) != nil || failure.Code == nil {
		return ErrUnavailable
	}
	switch *failure.Code {
	case 442:
		return ErrNoRoute
	case 171:
		return ErrNoNearbyRoad
	case 443:
		return errWalkStopped
	}
	return ErrUnavailable
}

// errWalkStopped is Valhalla's error 443: edge_walk did not follow the path to its end. As a kind of ErrResponse it
// leaves the path unverified (422 PATH_VERIFICATION_UNAVAILABLE); until 29 December 2026 it was answered as an outage.
var errWalkStopped = fmt.Errorf("PATH_WALK_STOPPED: %w", ErrResponse)

// ErrTooComplex is a well-formed engine route whose geometry exceeds the vertex
// budget. It is a kind of ErrResponse (the route cannot be served), so callers
// that do not tell them apart still refuse; directions handlers answer it as a
// 422 TOO_COMPLEX instead of reporting the engine unavailable.
var ErrTooComplex = fmt.Errorf("ROUTE_TOO_COMPLEX: %w", ErrResponse)

const RouteLocationLimit = 16
const RouteVertexLimit = 1000

type Maneuver struct {
	Type                string   `json:"type"`
	StreetNames         []string `json:"street_names"`
	RoundaboutExitCount int      `json:"roundabout_exit_count,omitempty"`
	Instruction         string   `json:"instruction"`
	SayAhead            string   `json:"say_ahead,omitempty"`
	SayNow              string   `json:"say_now,omitempty"`
	SayAfter            string   `json:"say_after,omitempty"`
	Begin               int      `json:"begin_shape_index"`
	End                 int      `json:"end_shape_index"`
	Distance            float64  `json:"distance_m"`
	Duration            float64  `json:"duration_s"`
}
type Leg struct {
	Index     int          `json:"index"`
	Geometry  [][2]float64 `json:"coordinates"`
	Distance  float64      `json:"distance_m"`
	Duration  float64      `json:"duration_s"`
	Maneuvers []Maneuver   `json:"maneuvers"`
}
type Route struct {
	ID                 string       `json:"id"`
	GraphRelease       string       `json:"graph_release"`
	ProfileRelease     string       `json:"profile_release"`
	Profile            string       `json:"profile"`
	ETAModel           string       `json:"eta_model"`
	ComputedAt         string       `json:"computed_at_utc"`
	ProductionAdmitted bool         `json:"production_admitted"`
	CoverageValidated  bool         `json:"coverage_validated"`
	Requested          []Point      `json:"requested_locations"`
	Summary            RouteSummary `json:"summary"`
	Distance           float64      `json:"distance_m"`
	Duration           float64      `json:"duration_s"`
	Legs               []Leg        `json:"legs"`
}

// RouteAuto is an inactive candidate operation. The frozen smoke profile is the
// only mode verified here; W03 coverage and W04 legality remain separate gates.
// No arbitrary costing/options, engine origin, or public release activation.
func (l Lease) RouteAuto(parent context.Context, points []Point) (Route, error) {
	if len(points) < 2 || len(points) > RouteLocationLimit {
		return Route{}, ErrInput
	}
	for i, point := range points {
		if !finite(point.Lon) || !finite(point.Lat) || math.Abs(point.Lon) > 180 || math.Abs(point.Lat) > 90 || (i > 0 && point == points[i-1]) {
			return Route{}, ErrInput
		}
	}
	ctx, cancel := context.WithTimeout(parent, 4*time.Second)
	defer cancel()
	if _, err := l.Check(ctx); err != nil {
		return Route{}, err
	}
	p := l.pool
	select {
	case p.gate <- struct{}{}:
		defer func() { <-p.gate }()
	default:
		return Route{}, ErrBusy
	}
	locations := make([]map[string]any, len(points))
	for i, point := range points {
		locations[i] = map[string]any{"lon": point.Lon, "lat": point.Lat, "type": "break", "radius": 50, "search_cutoff": 50}
	}
	body, _ := json.Marshal(map[string]any{"locations": locations, "costing": "auto", "units": "kilometers", "language": "en-US", "shape_format": "polyline6", "costing_options": map[string]any{"auto": map[string]any{"use_highways": p.profile.UseHighways}}})
	req, _ := http.NewRequestWithContext(ctx, "POST", p.base+"/route", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	response, err := p.client.Do(req)
	if err != nil {
		return Route{}, ErrUnavailable
	}
	defer response.Body.Close()
	raw, err := io.ReadAll(io.LimitReader(response.Body, MetadataLimit+1))
	if err != nil || len(raw) > MetadataLimit {
		return Route{}, ErrResponse
	}
	if response.StatusCode != 200 {
		m, verifyErr := Verify(ctx, p.root)
		if verifyErr != nil || m.Release != l.GraphRelease || ctx.Err() != nil {
			return Route{}, ErrUnavailable
		}
		return Route{}, engineFailure(response.StatusCode, raw)
	}
	result, err := parseRoute(ctx, raw, points)
	if err != nil {
		return Route{}, err
	}
	// Detect live mutation even when Valhalla has cached graph tiles.
	m, err := Verify(ctx, p.root)
	if err != nil || m.Release != l.GraphRelease || ctx.Err() != nil {
		return Route{}, ErrUnavailable
	}
	result.GraphRelease, result.ProfileRelease = l.GraphRelease, l.ProfileRelease
	result.Profile, result.ETAModel = "car", "static_model"
	result.Requested = append([]Point(nil), points...)
	identity, _ := json.Marshal(result)
	sum := sha256.Sum256(identity)
	result.ID = "sha256:" + hex.EncodeToString(sum[:])
	result.ComputedAt = time.Now().UTC().Format(time.RFC3339Nano)
	return result, nil
}

type nativeSummary struct {
	Length *float64 `json:"length"`
	Time   *float64 `json:"time"`
}

func (s nativeSummary) valid() bool {
	return s.Length != nil && s.Time != nil && finite(*s.Length*1000) && finite(*s.Time) && *s.Length >= 0 && *s.Time >= 0
}
func parseRoute(ctx context.Context, raw []byte, requested []Point) (Route, error) {
	return parseRouteLimit(ctx, raw, requested, RouteVertexLimit)
}
func parseRouteLimit(ctx context.Context, raw []byte, requested []Point, vertexLimit int) (Route, error) {
	started := time.Now()
	var native struct {
		Trip struct {
			Status    *int          `json:"status"`
			Units     string        `json:"units"`
			Summary   nativeSummary `json:"summary"`
			Locations []struct {
				Lon   *float64 `json:"lon"`
				Lat   *float64 `json:"lat"`
				Index *int     `json:"original_index"`
				Type  string   `json:"type"`
			} `json:"locations"`
			Legs []struct {
				Shape     string        `json:"shape"`
				Summary   nativeSummary `json:"summary"`
				Maneuvers []struct {
					Type        *int64   `json:"type"`
					StreetNames []string `json:"street_names"`
					ExitCount   int      `json:"roundabout_exit_count"`
					Instruction string   `json:"instruction"`
					SayAhead    string   `json:"verbal_transition_alert_instruction"`
					SayNow      string   `json:"verbal_pre_transition_instruction"`
					SayAfter    string   `json:"verbal_post_transition_instruction"`
					Begin       *int     `json:"begin_shape_index"`
					End         *int     `json:"end_shape_index"`
					Length      *float64 `json:"length"`
					Time        *float64 `json:"time"`
					Mode        string   `json:"travel_mode"`
					TravelType  string   `json:"travel_type"`
				} `json:"maneuvers"`
			} `json:"legs"`
		} `json:"trip"`
	}
	if json.Unmarshal(raw, &native) != nil {
		return Route{}, ErrResponse
	}
	t := native.Trip
	if t.Status == nil || *t.Status != 0 || t.Units != "kilometers" || !t.Summary.valid() || len(t.Legs) != len(requested)-1 || len(t.Locations) != len(requested) {
		return Route{}, ErrResponse
	}
	for i, loc := range t.Locations {
		if loc.Index == nil || *loc.Index != i || loc.Lon == nil || loc.Lat == nil || !finite(*loc.Lon) || !finite(*loc.Lat) || math.Abs(*loc.Lon-requested[i].Lon) > 0.000002 || math.Abs(*loc.Lat-requested[i].Lat) > 0.000002 || loc.Type != "break" {
			return Route{}, ErrResponse
		}
	}
	out := Route{Distance: *t.Summary.Length * 1000, Duration: *t.Summary.Time, Legs: make([]Leg, 0, len(t.Legs))}
	vertices, distance, duration := 0, 0.0, 0.0
	unknown, firstUnknown := 0, int64(0)
	for i, leg := range t.Legs {
		shape, err := routeShapeLimit(leg.Shape, vertexLimit)
		vertices += len(shape)
		if err != nil {
			return Route{}, err
		}
		if vertices > vertexLimit {
			return Route{}, ErrTooComplex
		}
		if !leg.Summary.valid() || len(leg.Maneuvers) < 1 || !nearMetres(shape[0], requested[i], 51) || !nearMetres(shape[len(shape)-1], requested[i+1], 51) {
			return Route{}, ErrResponse
		}
		v := Leg{Index: i, Geometry: shape, Distance: *leg.Summary.Length * 1000, Duration: *leg.Summary.Time, Maneuvers: make([]Maneuver, 0, len(leg.Maneuvers))}
		end, maneuverDistance, maneuverDuration := 0, 0.0, 0.0
		for _, m := range leg.Maneuvers {
			if m.Type == nil || m.Begin == nil || m.End == nil || *m.Begin != end || *m.End < *m.Begin || *m.End >= len(shape) || m.Instruction == "" || len(m.Instruction) > 1024 || !sayable(m.SayAhead, m.SayNow, m.SayAfter) || !(nativeSummary{Length: m.Length, Time: m.Time}).valid() || m.Mode != "drive" || m.TravelType != "car" {
				return Route{}, ErrResponse
			}
			end = *m.End
			maneuverDistance += *m.Length * 1000
			maneuverDuration += *m.Time
			kind, known := maneuverType(*m.Type)
			if !known {
				if unknown == 0 {
					firstUnknown = *m.Type
				}
				unknown++
			}
			v.Maneuvers = append(v.Maneuvers, Maneuver{Type: kind, StreetNames: streetNames(m.StreetNames), RoundaboutExitCount: exitCount(m.ExitCount),
				Instruction: m.Instruction, SayAhead: m.SayAhead, SayNow: m.SayNow, SayAfter: m.SayAfter, Begin: *m.Begin, End: *m.End, Distance: *m.Length * 1000, Duration: *m.Time})
		}
		if end != len(shape)-1 || math.Abs(maneuverDistance-v.Distance) > float64(len(v.Maneuvers)+1) || math.Abs(maneuverDuration-v.Duration) > 0.01*float64(len(v.Maneuvers)+1) {
			return Route{}, ErrResponse
		}
		distance += v.Distance
		duration += v.Duration
		out.Legs = append(out.Legs, v)
	}
	// Native summaries round kilometres to three decimals, independently per leg.
	if math.Abs(distance-out.Distance) > float64(len(t.Legs)+1) || math.Abs(duration-out.Duration) > 0.01*float64(len(t.Legs)+1) {
		return Route{}, ErrResponse
	}
	out.Summary = RouteSummary{Via: routeVia(out.Legs)}
	if unknown > 0 {
		logUnknownManeuvers(ctx, unknown, firstUnknown, started)
	}
	return out, nil
}
func nearMetres(p [2]float64, q Point, limit float64) bool {
	return geodesy.Metres(p, [2]float64{q.Lon, q.Lat}) <= limit
}
func routeShape(s string) ([][2]float64, error) { return routeShapeLimit(s, RouteVertexLimit) }
func routeShapeLimit(s string, vertexLimit int) ([][2]float64, error) {
	if len(s) == 0 {
		return nil, ErrResponse
	}
	if len(s) > max(MetadataLimit, vertexLimit*12) {
		return nil, ErrTooComplex // a polyline6 vertex is at most 12 characters
	}
	offset, lat, lon := 0, int64(0), int64(0)
	next := func() (int64, bool) {
		var n uint64
		var shift uint
		for {
			if offset >= len(s) || shift > 30 {
				return 0, false
			}
			ch := s[offset]
			offset++
			if ch < 63 || ch > 126 {
				return 0, false
			}
			v := uint64(ch - 63)
			n |= (v & 31) << shift
			if v < 32 {
				break
			}
			shift += 5
		}
		if n&1 != 0 {
			return ^int64(n >> 1), true
		}
		return int64(n >> 1), true
	}
	out := make([][2]float64, 0)
	for offset < len(s) {
		a, ok := next()
		if !ok {
			return nil, ErrResponse
		}
		b, ok := next()
		if !ok {
			return nil, ErrResponse
		}
		lat += a
		lon += b
		p := [2]float64{float64(lon) / 1e6, float64(lat) / 1e6}
		if math.Abs(p[0]) > 180 || math.Abs(p[1]) > 90 {
			return nil, ErrResponse
		}
		if len(out) >= vertexLimit {
			return nil, ErrTooComplex
		}
		out = append(out, p)
	}
	if len(out) < 2 {
		return nil, ErrResponse
	}
	return out, nil
}
