package routinggraph

import (
	"context"
	"errors"
	"log/slog"
	"mapsservice.local/maps/internal/platform/geodesy"
	"math"
	"time"
)

const CountryRouteVertexLimit = 32000

// CountryBudget is the longest any request to a country engine may take: a long route. The engine's own request timeout
// (countryrouting.ServingTimeoutSeconds) must stay above it.
const CountryBudget = 18 * time.Second

func (l Lease) vertexLimit() int {
	if l.pool != nil && l.pool.countryBudget {
		return CountryRouteVertexLimit
	}
	return RouteVertexLimit
}
func (l Lease) operationTimeout(normal time.Duration) time.Duration {
	if l.pool != nil && l.pool.countryBudget {
		return CountryBudget
	}
	return normal
}

// ShortRouteMetres bounds a short route (workloads.v1.json short_route, "<50 km"), by the straight line through its stops.
const ShortRouteMetres = 50000

// directionsTimeout is how long one directions request may take. A long country route keeps the country budget. A short
// one gets every other handler's 4 s: with the graph evicted from the page cache it otherwise held an engine slot for up
// to 18 s while its client gave up at 5 s with no answer (P14-T017 run 20261218T163717Z).
func (l Lease) directionsTimeout(points []Point) time.Duration {
	const normal = 4 * time.Second
	if straightMetres(points) < ShortRouteMetres {
		return normal
	}
	return l.operationTimeout(normal)
}

// straightMetres is the length of the straight line through the stops.
func straightMetres(points []Point) (metres float64) {
	for i := 1; i < len(points); i++ {
		metres += geodesy.Metres([2]float64{points[i-1].Lon, points[i-1].Lat}, [2]float64{points[i].Lon, points[i].Lat})
	}
	return metres
}

// Native trace limits are independent of route length. Check continuous chunks
// then merge boundary fragments before any whole-leg source-access decisions.
func (l Lease) inspectCountryChunks(parent context.Context, leg Leg, opt ProfileOptions, check bool) ([]ProfileEdge, error) {
	ctx, cancel := context.WithTimeout(parent, CountryBudget)
	defer cancel()
	if check {
		if _, e := l.Check(ctx); e != nil {
			return nil, e
		}
	}
	points := make([][2]float64, 0, len(leg.Geometry))
	for _, p := range leg.Geometry {
		if len(points) == 0 || p != points[len(points)-1] {
			points = append(points, p)
		}
	}
	start := 0
	metres := 0.0
	var out []ProfileEdge
	appendChunk := func(end int) error {
		edges, e := l.walkCountryChunk(ctx, points[start:end+1], opt)
		if e != nil {
			return e
		}
		out = joinWalks(out, edges, start)
		return nil
	}
	for i := 1; i < len(points); i++ {
		metres += geodesy.Metres(points[i-1], points[i])
		if metres >= 100000 || i-start >= 2000 {
			if e := appendChunk(i); e != nil {
				return nil, e
			}
			start = i
			metres = 0
		}
	}
	if start < len(points)-1 {
		if e := appendChunk(len(points) - 1); e != nil {
			return nil, e
		}
	}
	return out, nil
}

// joinWalks adds the edges of a walk that starts at vertex start. An edge cut at the join becomes one again.
func joinWalks(out, edges []ProfileEdge, start int) []ProfileEdge {
	for _, edge := range edges {
		edge.Begin += start
		edge.End += start
		if len(out) > 0 {
			last := &out[len(out)-1]
			if last.ID == edge.ID && last.Way == edge.Way && last.Forward == edge.Forward && last.End == edge.Begin {
				last.End = edge.End
				continue
			}
		}
		out = append(out, edge)
	}
	return out
}

// walkSplits bounds how often one chunk may be cut again after a stopped walk.
const walkSplits = 8

// walkCountryChunk walks one chunk. Valhalla 3.9.3 stops (443) on some of its own paths: on the first edge of a walk it
// takes the first vertex within 2e-5 degrees of the edge's end for that end, so where the last two vertices of that edge
// are that close it arrives one vertex early and the next edge does not fit (thor/route_matcher.cc, check_shape with
// from == 0). Such a path is walked in two pieces that meet at the true end. Each piece is held to the exact geometry.
func (l Lease) walkCountryChunk(ctx context.Context, points [][2]float64, opt ProfileOptions) ([]ProfileEdge, error) {
	started, splits := time.Now(), 0
	edges, e := l.walkPieces(ctx, points, opt, &splits)
	if splits > 0 || errors.Is(e, errWalkStopped) {
		slog.Info("country_directions", "operation", "country_directions", "stage", "path_walk_split", "splits", splits,
			"duration_seconds", time.Since(started).Seconds(), "error_kind", directionErrorKind(e))
	}
	return edges, e
}
func (l Lease) walkPieces(ctx context.Context, points [][2]float64, opt ProfileOptions, splits *int) ([]ProfileEdge, error) {
	edges, stopped := l.inspectProfilePath(ctx, Leg{Geometry: points}, opt, false, false)
	if !errors.Is(stopped, errWalkStopped) {
		return edges, stopped
	}
	for j := 2; j < len(points)-1 && *splits < walkSplits; j++ {
		if !engineTakesForSame(points[j-1], points[j]) {
			continue
		}
		*splits++
		head, e := l.inspectProfilePath(ctx, Leg{Geometry: points[:j+1]}, opt, false, false)
		var tail []ProfileEdge
		if e == nil {
			tail, e = l.walkPieces(ctx, points[j:], opt, splits)
		}
		if e == nil {
			return joinWalks(head, tail, j), nil
		}
		if !errors.Is(e, ErrResponse) {
			return nil, e
		}
	}
	return nil, stopped
}

// engineTakesForSame tells whether the engine may take one vertex for the other: its tolerance (LL_EPSILON), and a
// little more because a graph node is not rounded as a polyline6 vertex is.
func engineTakesForSame(a, b [2]float64) bool {
	const tolerance = 2.2e-5
	return math.Abs(a[0]-b[0]) <= tolerance && math.Abs(a[1]-b[1]) <= tolerance
}

// Splitting a pinned polyline can round its interpolated endpoint once more in
// Valhalla. Permit one 1e-6 degree quantum only at chunk ends, never interiors.
func sameBoundaryQuantum(a, b [2]float64) bool {
	return math.Abs(a[0]-b[0]) <= 1.00001e-6 && math.Abs(a[1]-b[1]) <= 1.00001e-6 && geodesy.Metres(a, b) <= .16
}
