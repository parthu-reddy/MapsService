package routing

import (
	"context"
	"errors"

	"mapsservice.local/maps/internal/routinganalysis"
	"mapsservice.local/maps/internal/routinggraph"
)

type analysisRoute func(context.Context, []routinggraph.Point) (routinggraph.Route, error)
type analysisCell struct {
	Source   int      `json:"source_index"`
	Target   int      `json:"target_index"`
	Distance *float64 `json:"distance_m"`
	Duration *float64 `json:"duration_s"`
	Status   string   `json:"status"`
	Path     string   `json:"path_id,omitempty"`
}
type analysisMatrix struct {
	Sources   []routinggraph.Point          `json:"sources"`
	Targets   []routinggraph.Point          `json:"targets"`
	Cells     [][]analysisCell              `json:"cells"`
	Paths     map[string]routinggraph.Route `json:"paths"`
	Semantics string                        `json:"semantics"`
}

func buildAnalysisMatrix(ctx context.Context, sources, targets []routinggraph.Point, route analysisRoute) (analysisMatrix, error) {
	if len(sources) < 1 || len(targets) < 1 || len(sources) > 25 || len(targets) > 25 {
		return analysisMatrix{}, routinganalysis.ErrInput
	}
	out := analysisMatrix{Sources: append([]routinggraph.Point(nil), sources...), Targets: append([]routinggraph.Point(nil), targets...), Cells: make([][]analysisCell, len(sources)), Paths: map[string]routinggraph.Route{}, Semantics: "directed_static_guarded_route_costs; identity cells request zero travel and do not assert road connectivity"}
	cache := map[[2]routinggraph.Point]analysisCell{}
	vertices := 0
	for i, a := range sources {
		out.Cells[i] = make([]analysisCell, len(targets))
		for j, b := range targets {
			if e := ctx.Err(); e != nil {
				return analysisMatrix{}, e
			}
			key := [2]routinggraph.Point{a, b}
			cell, found := cache[key]
			if !found {
				if a == b {
					zero := 0.0
					cell = analysisCell{Distance: &zero, Duration: &zero, Status: "IDENTITY_NO_TRAVEL"}
				} else {
					v, e := route(ctx, []routinggraph.Point{a, b})
					if errors.Is(e, routinggraph.ErrNoRoute) {
						cell.Status = "UNREACHABLE"
					} else if errors.Is(e, ErrOutsideCoverage) {
						cell.Status = "OUT_OF_COVERAGE_PATH"
					} else if errors.Is(e, routinggraph.ErrRouteAccess) {
						cell.Status = "ACCESS_REJECTED"
					} else if e != nil {
						return analysisMatrix{}, e
					} else {
						for _, leg := range v.Legs {
							vertices += len(leg.Geometry)
						}
						if vertices > 25000 {
							return analysisMatrix{}, routinggraph.ErrAnalysisProof
						}
						cell = analysisCell{Distance: &v.Distance, Duration: &v.Duration, Status: "OK", Path: v.ID}
						out.Paths[v.ID] = v
					}
				}
				cache[key] = cell
			}
			cell.Source, cell.Target = i, j
			out.Cells[i][j] = cell
		}
	}
	return out, nil
}
func optimiseAnalysis(ctx context.Context, stops []routinggraph.Point, policy string, route analysisRoute) (any, error) {
	matrix, e := buildAnalysisMatrix(ctx, stops, stops, route)
	if e != nil {
		return nil, e
	}
	costs := make([][]*float64, len(stops))
	for i, row := range matrix.Cells {
		costs[i] = make([]*float64, len(stops))
		for j, c := range row {
			costs[i][j] = c.Duration
		}
	}
	order, e := routinganalysis.Order(ctx, costs, policy)
	if e != nil {
		return nil, e
	}
	legs := make([]analysisCell, 0, len(order)-1)
	distance, duration := 0.0, 0.0
	paths := map[string]routinggraph.Route{}
	for i := 1; i < len(order); i++ {
		cell := matrix.Cells[order[i-1]][order[i]]
		legs = append(legs, cell)
		distance += *cell.Distance
		duration += *cell.Duration
		if cell.Path != "" {
			paths[cell.Path] = matrix.Paths[cell.Path]
		}
	}
	return map[string]any{"order": order, "stops": stops, "endpoint_policy": policy, "algorithm": "exact_held_karp_directed_additive_static_duration_s", "distance_m": distance, "duration_s": duration, "legs": legs, "paths": paths, "fleet_optimisation": false, "elapsed_time_eta": false}, nil
}
