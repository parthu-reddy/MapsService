//go:build integration

package roadnative

import (
	"context"
	"encoding/json"
	"math"
	"os"
	"testing"
	"time"

	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
)

func TestNativeCompleteRoadInventory(t *testing.T) {
	if os.Getenv("MAPS_ROAD_NATIVE_FIXTURE") != "owned-disposable" {
		t.Fatal("use the owned native inventory runner")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	root, err := os.OpenRoot("/fixtures/g1")
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	pool, err := routinggraph.New(ctx, root, os.Getenv("MAPS_ENGINE_URL"))
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	lease, err := pool.Pin("")
	if err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile("/inventory/inventory.json")
	if err != nil {
		t.Fatal(err)
	}
	sealRaw, err := os.ReadFile("/inventory/seal.json")
	if err != nil {
		t.Fatal(err)
	}
	var seal routinggraph.RoadInventorySeal
	if json.Unmarshal(sealRaw, &seal) != nil {
		t.Fatal("seal")
	}
	evidence, err := lease.InspectRoadInventory(ctx, raw, seal)
	if err != nil {
		t.Fatal("complete inventory", err)
	}
	_, _, _, edges := evidence.Values()
	legality := evidence.PreferenceLegality()
	if len(legality) == 0 {
		t.Fatal("static source eligibility missing")
	}
	copyLegality := evidence.PreferenceLegality()
	for key := range copyLegality {
		delete(copyLegality, key)
	}
	if len(evidence.PreferenceLegality()) == 0 {
		t.Fatal("mutable compiler evidence")
	}
	// Independent fixed tiny source/engine inventory; not a national claim.
	if len(edges) != 24 {
		t.Fatal("complete directed edge count", len(edges))
	}
	ways := map[string]bool{}
	group := Group{RoadID: "10000000-0000-4000-8000-000000000001", Carriageway: "curve", Level: 0}
	for _, edge := range edges {
		ways[edge.Way] = true
		if edge.Way == "9001" {
			if edge.Forward {
				group.ForwardID = edge.ID
			} else {
				group.ReverseID = edge.ID
			}
			want := [][2]float64{{77.63, 12.99}, {77.634, 12.99}, {77.634, 12.994}}
			if len(edge.Shape) != len(want) {
				t.Fatal("native curve truncated")
			}
			for i, p := range want {
				if math.Abs(p[0]-edge.Shape[i][0]) > 1e-10 || math.Abs(p[1]-edge.Shape[i][1]) > 1e-10 {
					t.Fatal("source curve differs")
				}
			}
		}
	}
	for _, way := range []string{"101", "102", "105", "9001", "9002", "9003", "9004", "9005", "9006"} {
		if !ways[way] {
			t.Fatal("source way absent", way)
		}
	}
	if len(ways) != 9 {
		t.Fatal("unexpected source way")
	}
	for _, edge := range edges {
		if edge.Way == "9003" || edge.Way == "9004" {
			if v, ok := legality["car:"+edge.ID]; ok && v.Allowed && !edge.Forward && edge.Way == "9003" {
				t.Fatal("native one-way reverse preference allowed")
			}
		}
	}
	opt := routinggraph.ProfileOptions{Profile: "car"}
	bridge, err := ImportInventory(ctx, lease, opt, raw, seal, []Group{group})
	if err != nil {
		t.Fatal("explicit group import", err)
	}
	compiledBridge, compiler, err := InventoryCompiler(ctx, lease, opt, raw, seal, []Group{group}, routingcontrols.Support{Preference: true})
	if err != nil || compiler.Fingerprint() == "" || compiledBridge.Catalog().Hash() != bridge.Catalog().Hash() {
		t.Fatal("native/source compiler adapter", err)
	}
	for i, points := range [][]routinggraph.Point{{{Lon: 77.631, Lat: 12.99}, {Lon: 77.634, Lat: 12.993}}, {{Lon: 77.634, Lat: 12.993}, {Lon: 77.631, Lat: 12.99}}} {
		route, err := lease.RouteProfileCandidate(ctx, points, opt)
		if err != nil {
			t.Fatal(err)
		}
		proof, err := lease.InspectRoadPath(ctx, route.Legs[0], opt)
		if err != nil {
			t.Fatal(err)
		}
		path, err := bridge.Path(proof, "inventory-path", "revision-1")
		if err != nil || len(path.Spans) != 1 {
			t.Fatal("enumerated path", err, path)
		}
		span := path.Spans[0]
		if i == 0 && (span.From != 123403 || span.To != 873543) || i == 1 && (span.From != 873543 || span.To != 123403) {
			t.Fatal("retained protobuf curved source fractions", span)
		}
	}
	bad := seal
	bad.Graph = "sha256:" + string(make([]byte, 64))
	if _, err = lease.InspectRoadInventory(ctx, raw, bad); err == nil {
		t.Fatal("wrong graph seal accepted")
	}
	stopped, stop := context.WithCancel(ctx)
	stop()
	if _, err = lease.InspectRoadInventory(stopped, raw, seal); err == nil {
		t.Fatal("cancelled inventory accepted")
	}
	if _, err = ImportInventory(ctx, lease, opt, raw, seal, []Group{{ForwardID: "1", ReverseID: "2", RoadID: group.RoadID, Carriageway: "curve"}}); err != roads.ErrReview {
		t.Fatal("invented edge group accepted", err)
	}
	t.Log("complete 24-edge/9-way SDK inventory; explicit curved group and both native fraction orientations passed")
}
