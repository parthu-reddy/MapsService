package routinggraph

import (
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/geodesy"
	"math"
	"strconv"
)

// OpenRoadReach is how far, in metres, a country route may start or end from a stop that the ordinary 50 m search cannot
// serve: the centre of a stadium, park or airport often has no road, a private one, or one joined to nothing.
const OpenRoadReach = 2000

// openRoadRadius is within the engine's service limit (max_radius 200). It gives every road that near; farther out the
// engine gives only the nearest.
const openRoadRadius = 200

// openRoadClasses are the searches made in turn: any road, then only streets, which passes over driveways and service
// roads, then only through roads, which passes over the streets inside a campus or an airport.
var openRoadClasses = []string{"service_other", "residential", "tertiary"}

// needsOpenRoad tells whether another place to start or end could answer the request. A path that could not be verified
// is one: it often is the few metres beside a stop.
func needsOpenRoad(err error) bool {
	return errors.Is(err, ErrNoNearbyRoad) || errors.Is(err, ErrNoRoute) || errors.Is(err, ErrRouteAccess) || errors.Is(err, ErrDirectionPath)
}

// openRoads moves every stop to the nearest point of a road that the original source leaves open to this profile and that
// is joined to others. Bridges, tunnels and ramps are left out, as a stop is not beside them. ErrNoNearbyRoad means that
// a stop has no such road within OpenRoadReach.
func (l Lease) openRoads(ctx context.Context, points []Point, opt ProfileOptions, native nativeRoute, class string) ([]Point, error) {
	locations := make([]map[string]any, len(points))
	for i, p := range points {
		locations[i] = map[string]any{"lon": p.Lon, "lat": p.Lat, "radius": openRoadRadius, "search_cutoff": OpenRoadReach, "minimum_reachability": 50,
			"search_filter": map[string]any{"min_road_class": class, "max_road_class": "trunk", "exclude_bridge": true, "exclude_tunnel": true, "exclude_ramp": true}}
	}
	body, _ := json.Marshal(map[string]any{"locations": locations, "costing": native.costing, "costing_options": map[string]any{native.costing: native.controls}, "verbose": false})
	if !l.pool.acquire(ctx) {
		return nil, ErrBusy
	}
	raw, err := l.profileCall(ctx, "/locate", body)
	l.pool.release()
	if err != nil {
		return nil, err
	}
	var found []struct {
		Edges []struct {
			Way uint64   `json:"way_id"`
			Lat *float64 `json:"correlated_lat"`
			Lon *float64 `json:"correlated_lon"`
		} `json:"edges"`
	}
	if json.Unmarshal(raw, &found) != nil || len(found) != len(points) {
		return nil, ErrResponse
	}
	out := make([]Point, len(points))
	for i, p := range points {
		nearest := math.Inf(1)
		for _, edge := range found[i].Edges {
			if edge.Lat == nil || edge.Lon == nil {
				return nil, ErrResponse
			}
			away := geodesy.Metres([2]float64{p.Lon, p.Lat}, [2]float64{*edge.Lon, *edge.Lat})
			if !finite(away) || away > OpenRoadReach || away >= nearest {
				continue
			}
			// A road for its own visitors only ("destination") is not open: a route may use it at its ends alone.
			if access, known := l.pool.sourcePolicy(ctx, strconv.FormatUint(edge.Way, 10), opt.Profile); !known || access != "" {
				continue
			}
			nearest, out[i] = away, Point{Lon: *edge.Lon, Lat: *edge.Lat}
		}
		if math.IsInf(nearest, 1) {
			return nil, ErrNoNearbyRoad
		}
		if i > 0 && nearMetres([2]float64{out[i].Lon, out[i].Lat}, out[i-1], 5) {
			return nil, ErrLocationsTooClose
		}
	}
	return out, nil
}
