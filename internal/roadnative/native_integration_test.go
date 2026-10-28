//go:build integration

package roadnative

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
	"os"
	"sort"
	"testing"
	"time"
)

func TestNativeRoadBridge(t *testing.T) {
	if os.Getenv("MAPS_ROAD_NATIVE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/roadnative/probe.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 40*time.Second)
	defer cancel()
	root, e := os.OpenRoot("/fixtures/g1")
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	pool, e := routinggraph.New(ctx, root, os.Getenv("MAPS_ENGINE_URL"))
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	lease, e := pool.Pin("")
	if e != nil {
		t.Fatal(e)
	}
	opt := routinggraph.ProfileOptions{Profile: "car"}
	samples := []routinggraph.Point{{Lon: 77.632, Lat: 12.99}, {Lon: 77.632, Lat: 12.992}}
	evidence, e := lease.InspectRoadCatalog(ctx, samples, opt)
	if e != nil {
		t.Fatal(e)
	}
	_, _, _, edges := evidence.Values()
	group := Group{RoadID: "10000000-0000-4000-8000-000000000001", Carriageway: "curve", Level: 0}
	for _, v := range edges {
		if v.Way == "9001" {
			if v.Forward {
				group.ForwardID = v.ID
			} else {
				group.ReverseID = v.ID
			}
		}
	}
	b, e := Import(ctx, lease, opt, samples, []Group{group})
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile("/results/catalog.json", b.Catalog().JSON(), 0600); e != nil {
		t.Fatal(e)
	}
	points := []routinggraph.Point{{Lon: 77.631, Lat: 12.99}, {Lon: 77.634, Lat: 12.993}}
	paths := []roads.Path{}
	for i := 0; i < 2; i++ {
		route, e := lease.RouteProfileCandidate(ctx, points, opt)
		if e != nil {
			t.Fatal(e)
		}
		if len(route.Legs) != 1 || len(route.Legs[0].Geometry) < 3 {
			t.Fatal("native curve absent")
		}
		proof, e := lease.InspectRoadPath(ctx, route.Legs[0], opt)
		if e != nil {
			t.Fatal(e)
		}
		p, e := b.Path(proof, "native-path", "revision-1")
		if e != nil {
			t.Fatal(e)
		}
		if len(p.Spans) != 1 {
			t.Fatal(p)
		}
		paths = append(paths, p)
		// A different profile cannot consume the same fraction context.
		other := opt
		other.Profile = "bicycle"
		b2, e := Import(ctx, lease, other, samples, []Group{group})
		if e != nil {
			t.Fatal(e)
		}
		if _, e = b2.Path(proof, "path", "revision"); e != roads.ErrGraph {
			t.Fatal("wrong profile accepted", e)
		}
		points[0], points[1] = points[1], points[0]
	}
	// Independent frozen source/oracle: quarter of the east arm to three quarters
	// of the north arm. At this latitude the east arm is slightly shorter.
	a, z := paths[0].Spans[0], paths[1].Spans[0]
	if a.From > a.To {
		a.From, a.To = roads.FractionScale-a.From, roads.FractionScale-a.To
		z.From, z.To = roads.FractionScale-z.From, roads.FractionScale-z.To
	}
	if a.From < 122000 || a.From > 125000 || a.To < 872000 || a.To > 875000 || z.From < a.To-2 || z.From > a.To+2 || z.To < a.From-2 || z.To > a.From+2 {
		t.Fatal("independent fraction oracle", a, z)
	}
	// Persistable catalogue replay retains curved anchors and both directions.
	var doc roads.CatalogDocument
	if json.Unmarshal(b.Catalog().JSON(), &doc) != nil {
		t.Fatal("catalog")
	}
	restored, e := roads.NewCatalog(doc)
	if e != nil || restored.Hash() != b.Catalog().Hash() {
		t.Fatal("replay", e)
	}
	if len(doc.Edges) != 2 || len(doc.Edges[0].Shape) < 3 {
		t.Fatal("curve lost")
	}
	raw, _ := json.MarshalIndent(paths, "", "  ")
	if e = os.WriteFile("/results/paths.json", raw, 0600); e != nil {
		t.Fatal(e)
	}
	t.Run("LevelSeparatedNativeCrossingRoutes", func(t *testing.T) { nativeCrossing(t, ctx, lease, opt) })
	t.Run("OneWaySingleDirectionsAndClosedLoop", func(t *testing.T) {
		runNativeBreadth(t, ctx, lease, opt)
	})
}

type breadthFixture struct {
	Name    string                `json:"name"`
	Catalog roads.CatalogDocument `json:"catalog"`
	Paths   []roads.Path          `json:"paths"`
}

func runNativeBreadth(t *testing.T, ctx context.Context, lease routinggraph.Lease, opt routinggraph.ProfileOptions) {
	t.Helper()
	samples := []routinggraph.Point{{Lon: 77.642, Lat: 12.98}, {Lon: 77.642, Lat: 12.982}, {Lon: 77.642, Lat: 13}, {Lon: 77.644, Lat: 13.002}, {Lon: 77.642, Lat: 13.004}, {Lon: 77.64, Lat: 13.002}}
	evidence, err := lease.InspectRoadCatalog(ctx, samples, opt)
	if err != nil {
		t.Fatal(err)
	}
	_, _, _, native := evidence.Values()
	raw, _ := json.MarshalIndent(native, "", "  ")
	if err := os.WriteFile("/results/breadth-topology.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
	fixtures := []breadthFixture{}
	for _, tc := range []struct {
		name, way string
		forward   bool
		points    []routinggraph.Point
	}{
		{"oneway-forward", "9003", true, []routinggraph.Point{{Lon: 77.641, Lat: 12.98}, {Lon: 77.643, Lat: 12.98}}},
		{"oneway-reverse", "9004", false, []routinggraph.Point{{Lon: 77.643, Lat: 12.982}, {Lon: 77.641, Lat: 12.982}}},
		{"closed-loop", "9005", true, []routinggraph.Point{{Lon: 77.641, Lat: 13}, {Lon: 77.64, Lat: 13.001}}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			groups := []Group{}
			for _, edge := range native {
				if edge.Way != tc.way || edge.Forward != tc.forward {
					continue
				}
				g := Group{RoadID: "10000000-0000-4000-8000-000000000003", Carriageway: tc.name}
				if edge.Forward {
					g.ForwardID = edge.ID
				} else {
					g.ReverseID = edge.ID
				}
				groups = append(groups, g)
			}
			if len(groups) == 0 {
				t.Fatal("missing owned way", tc.way)
			}
			sort.Slice(groups, func(i, j int) bool {
				return groups[i].ForwardID+groups[i].ReverseID < groups[j].ForwardID+groups[j].ReverseID
			})
			b, err := Import(ctx, lease, opt, samples, groups)
			if err != nil {
				t.Fatal(err)
			}
			var doc roads.CatalogDocument
			if json.Unmarshal(b.Catalog().JSON(), &doc) != nil || len(doc.Edges) != len(groups) {
				t.Fatal("fabricated opposite")
			}
			for _, e := range doc.Edges {
				if e.Forward != tc.forward || e.OSMWay != tc.way {
					t.Fatal("direction/way changed")
				}
			}
			route, err := lease.RouteProfileCandidate(ctx, tc.points, opt)
			if err != nil || len(route.Legs) != 1 {
				t.Fatal(route, err)
			}
			proof, err := lease.InspectRoadPath(ctx, route.Legs[0], opt)
			if err != nil {
				t.Fatal(err)
			}
			path, err := b.Path(proof, tc.name, "revision-1")
			if err != nil || len(path.Spans) == 0 {
				t.Fatal(path, err)
			}
			if tc.way != "9005" {
				span := path.Spans[0]
				lo, hi := min(span.From, span.To), max(span.From, span.To)
				if len(path.Spans) != 1 || lo < 249000 || lo > 251000 || hi < 749000 || hi > 751000 || (span.From < span.To) != tc.forward {
					t.Fatal("quarter/three-quarter oracle", path)
				}
				// A legal native forward route never licenses the opposite direction.
				reversed := []routinggraph.Point{tc.points[1], tc.points[0]}
				if _, err := lease.RouteProfileCandidate(ctx, reversed, opt); err != routinggraph.ErrNoRoute {
					t.Fatal("one-way refusal must be native NO_ROUTE", err)
				}
			} else {
				// The pinned engine splits this source loop into two curved edges.
				// Check their actual graph nodes close the directed cycle.
				if len(doc.Edges) != 2 || doc.Edges[0].Nodes[1] != doc.Edges[1].Nodes[0] || doc.Edges[1].Nodes[1] != doc.Edges[0].Nodes[0] {
					t.Fatal("native loop topology absent", doc.Edges)
				}
				// Authored square: this path crosses three corners, unlike a chord.
				if len(route.Legs[0].Geometry) < 5 {
					t.Fatal("loop geometry lost")
				}
			}
			fixtures = append(fixtures, breadthFixture{tc.name, doc, []roads.Path{path}})
		})
	}
	raw, _ = json.MarshalIndent(fixtures, "", "  ")
	if err := os.WriteFile("/results/breadth.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
}
