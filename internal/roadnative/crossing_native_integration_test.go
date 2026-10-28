//go:build integration

package roadnative

import (
	"context"
	"encoding/json"
	"os"
	"testing"

	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
)

func nativeCrossing(t *testing.T, ctx context.Context, lease routinggraph.Lease, opt routinggraph.ProfileOptions) {
	t.Helper()
	samples := []routinggraph.Point{{Lon: 77.632, Lat: 12.99}, {Lon: 77.632, Lat: 12.992}}
	evidence, err := lease.InspectRoadCatalog(ctx, samples, opt)
	if err != nil {
		t.Fatal(err)
	}
	_, _, _, edges := evidence.Values()
	groups := []Group{{RoadID: "10000000-0000-4000-8000-000000000001", Carriageway: "ground", Level: 0}, {RoadID: "10000000-0000-4000-8000-000000000002", Carriageway: "flyover", Level: 1}}
	for _, edge := range edges {
		index := -1
		if edge.Way == "9001" {
			index = 0
		}
		if edge.Way == "9002" {
			index = 1
		}
		if index >= 0 {
			if edge.Forward {
				groups[index].ForwardID = edge.ID
			} else {
				groups[index].ReverseID = edge.ID
			}
		}
	}
	bridge, err := Import(ctx, lease, opt, samples, groups)
	if err != nil {
		t.Fatal(err)
	}
	var catalog roads.CatalogDocument
	if json.Unmarshal(bridge.Catalog().JSON(), &catalog) != nil || len(catalog.Edges) != 4 {
		t.Fatal("crossing catalogue incomplete")
	}
	for _, edge := range catalog.Edges {
		if edge.OSMWay == "9001" {
			if edge.Level != 0 || len(edge.Shape) != 3 || edge.Shape[1] != (roads.Point{77.634, 12.99}) {
				t.Fatal("independent ground source shape/level")
			}
		}
		if edge.OSMWay == "9002" {
			if edge.Level != 1 || len(edge.Shape) != 2 || edge.Shape[0] != (roads.Point{77.63, 12.992}) || edge.Shape[1] != (roads.Point{77.636, 12.992}) {
				t.Fatal("independent flyover source shape/level")
			}
		}
	}
	paths := map[string]roads.Path{}
	for _, tc := range []struct {
		name, way string
		points    []routinggraph.Point
	}{{"ground", "9001", []routinggraph.Point{{Lon: 77.631, Lat: 12.99}, {Lon: 77.634, Lat: 12.993}}}, {"flyover", "9002", []routinggraph.Point{{Lon: 77.631, Lat: 12.992}, {Lon: 77.635, Lat: 12.992}}}} {
		route, err := lease.RouteProfileCandidate(ctx, tc.points, opt)
		if err != nil || len(route.Legs) != 1 {
			t.Fatal("actual crossing route", tc.name, err)
		}
		proof, err := lease.InspectRoadPath(ctx, route.Legs[0], opt)
		if err != nil {
			t.Fatal(err)
		}
		_, _, spans, _ := proof.Values()
		for _, span := range spans {
			if span.Way != tc.way {
				t.Fatal("native route transferred level", tc.name, span.Way)
			}
		}
		p, err := bridge.Path(proof, "crossing-"+tc.name, "revision-1")
		if err != nil || len(p.Spans) != 1 {
			t.Fatal("native crossing binding", err)
		}
		paths[tc.name] = p
	}
	if paths["ground"].Spans[0].EdgeID == paths["flyover"].Spans[0].EdgeID {
		t.Fatal("crossing shares graph edge")
	}
	raw, _ := json.MarshalIndent(map[string]any{"catalog": json.RawMessage(bridge.Catalog().JSON()), "paths": paths, "source_oracle": map[string]any{"ground_way": "9001", "ground_level": 0, "flyover_way": "9002", "flyover_level": 1, "crossing": [2]float64{77.634, 12.992}, "connected": false}}, "", "  ")
	if err = os.WriteFile("/results/crossing.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
}
