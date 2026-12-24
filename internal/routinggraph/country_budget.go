package routinggraph

import (
	"context"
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
		metres += segmentMetres([2]float64{points[i-1].Lon, points[i-1].Lat}, [2]float64{points[i].Lon, points[i].Lat})
	}
	return metres
}
func segmentMetres(a, b [2]float64) float64 {
	const r = math.Pi / 180
	v := math.Pow(math.Sin((b[1]-a[1])*r/2), 2) + math.Cos(a[1]*r)*math.Cos(b[1]*r)*math.Pow(math.Sin((b[0]-a[0])*r/2), 2)
	return 12742008.8 * math.Asin(math.Sqrt(min(1, v)))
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
		chunk := leg
		chunk.Geometry = points[start : end+1]
		edges, e := l.inspectProfilePath(ctx, chunk, opt, false, false)
		if e != nil {
			return e
		}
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
		return nil
	}
	for i := 1; i < len(points); i++ {
		metres += segmentMetres(points[i-1], points[i])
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

// Splitting a pinned polyline can round its interpolated endpoint once more in
// Valhalla. Permit one 1e-6 degree quantum only at chunk ends, never interiors.
func sameBoundaryQuantum(a, b [2]float64) bool {
	return math.Abs(a[0]-b[0]) <= 1.00001e-6 && math.Abs(a[1]-b[1]) <= 1.00001e-6 && segmentMetres(a, b) <= .16
}
