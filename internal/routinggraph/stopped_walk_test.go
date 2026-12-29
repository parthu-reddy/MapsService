package routinggraph

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"os"
	"slices"
	"strings"
	"testing"
)

const walkStopped = `{"error_code":443,"error":"Exact route match algorithm failed to find path","status_code":400,"status":"Bad Request"}`

// stoppedWalk is a route of the national graph whose path the engine cannot walk in one piece: until 29 December 2026
// it answered 503. walks holds the engine's own answers for the whole path and for its two pieces, by vertices.
type stoppedWalk struct {
	Points []Point         `json:"points"`
	Route  json.RawMessage `json:"route"`
	Walks  []struct {
		First  int             `json:"first"`
		Last   int             `json:"last"`
		Status int             `json:"status"`
		Body   json.RawMessage `json:"body"`
	} `json:"walks"`
}

func walkedShape(raw []byte) (out [][2]float64) {
	var q struct {
		Shape []Point `json:"shape"`
	}
	_ = json.Unmarshal(raw, &q)
	for _, p := range q.Shape {
		out = append(out, [2]float64{p.Lon, p.Lat})
	}
	return out
}

// stoppedWalkPool answers the search with the retained route and each walk with walk(first, last, retained answer).
func stoppedWalkPool(t *testing.T, walk func(first, last, status int, body []byte) (int, []byte)) (*RegionalDevelopment, []Point, *[][2]int) {
	t.Helper()
	raw, e := os.ReadFile("testdata/stopped-walk.json")
	var kept stoppedWalk
	if e != nil || json.Unmarshal(raw, &kept) != nil {
		t.Fatal("fixture", e)
	}
	route, e := parseRouteLimit(context.Background(), kept.Route, kept.Points, CountryRouteVertexLimit)
	if e != nil {
		t.Fatal(e)
	}
	path := route.Legs[0].Geometry
	asked := &[][2]int{}
	f := &countryEngine{traceWays: []int{3}, answer: func(name string, raw []byte) (int, []byte) {
		if name == "/route" {
			return 200, kept.Route
		}
		shape := walkedShape(raw)
		first := slices.Index(path, shape[0])
		last := first + len(shape) - 1
		if first < 0 || last >= len(path) || !slices.Equal(path[first:last+1], shape) {
			t.Errorf("a walk of %d vertices is not a piece of the path", len(shape))
			return 500, nil
		}
		*asked = append(*asked, [2]int{first, last})
		for _, w := range kept.Walks {
			if w.First == first && w.Last == last {
				return walk(first, last, w.Status, w.Body)
			}
		}
		return walk(first, last, 400, []byte(walkStopped))
	}}
	return countryPool(t, f, func(context.Context) error { return nil }), kept.Points, asked
}

func TestAPathTheEngineCannotWalkInOnePieceIsWalkedInTwo(t *testing.T) {
	r, points, asked := stoppedWalkPool(t, func(_, _, status int, body []byte) (int, []byte) { return status, body })
	out, e := r.Directions(context.Background(), points, ProfileOptions{Profile: "car", ExcludeFerries: true})
	if e != nil || len(out) != 1 {
		t.Fatalf("%d routes, %v", len(out), e)
	}
	if want := [][2]int{{0, 261}, {0, 2}, {2, 261}}; !slices.Equal(*asked, want) {
		t.Fatalf("walks %v, want %v", *asked, want)
	}
	edges := out[0].EdgeWalks[0]
	if edges[0] != (ProfileEdge{"3482317895418", "932295389", true, 0, 2}) || edges[1].Way != "932282521" {
		t.Fatalf("first edges %v", edges[:2])
	}
	at := 0
	for i, edge := range edges {
		if edge.Begin != at || edge.End <= edge.Begin {
			t.Fatalf("edge %d covers %d-%d after %d", i, edge.Begin, edge.End, at)
		}
		at = edge.End
	}
	if at != len(out[0].Legs[0].Geometry)-1 {
		t.Fatalf("the edges end at vertex %d of %d", at, len(out[0].Legs[0].Geometry)-1)
	}
}

// A path that stays unproven is the honest 422, never an outage; an outage during a piece is still one.
func TestAPathThatCannotBeProvenIsNotAnOutage(t *testing.T) {
	for name, c := range map[string]struct {
		walk func(first, last, status int, body []byte) (int, []byte)
		want error
		kind string
	}{
		"every walk stops": {func(int, int, int, []byte) (int, []byte) { return 400, []byte(walkStopped) }, ErrDirectionPath, "path_unverified"},
		"a piece differs from the path": {func(first, last, status int, body []byte) (int, []byte) {
			if first == 0 && last == 2 {
				return 200, bytes.Replace(body, []byte(`"shape":"g`), []byte(`"shape":"o`), 1)
			}
			return status, body
		}, ErrDirectionPath, "path_unverified"},
		"the engine fails on a piece": {func(first, _, status int, body []byte) (int, []byte) {
			if first == 2 {
				return 500, nil
			}
			return status, body
		}, ErrUnavailable, "unavailable"},
	} {
		t.Run(name, func(t *testing.T) {
			var logs bytes.Buffer
			previous := slog.Default()
			slog.SetDefault(slog.New(slog.NewTextHandler(&logs, nil)))
			defer slog.SetDefault(previous)
			r, points, asked := stoppedWalkPool(t, c.walk)
			logs.Reset()
			if _, e := r.Directions(context.Background(), points, ProfileOptions{Profile: "car"}); !errors.Is(e, c.want) {
				t.Fatalf("got %v, want %v", e, c.want)
			}
			if len(*asked) < 2 || len(*asked) > 1+2*walkSplits {
				t.Fatalf("%d walks", len(*asked))
			}
			split, response := false, false
			for _, line := range strings.Split(logs.String(), "\n") {
				split = split || strings.Contains(line, "stage=path_walk_split") && strings.Contains(line, "splits=")
				response = response || strings.Contains(line, "stage=response") && strings.Contains(line, "error_kind="+c.kind)
			}
			if !split || !response || strings.Contains(logs.String(), "75.77") {
				t.Fatalf("log %s", logs.String())
			}
		})
	}
}

// Vertices as close as the engine's tolerance all along a path do not make the number of walks grow.
func TestStoppedWalksAreBounded(t *testing.T) {
	walks := 0
	f := &countryEngine{traceWays: []int{3}, answer: func(string, []byte) (int, []byte) {
		walks++
		return 400, []byte(walkStopped)
	}}
	r := countryPool(t, f, func(context.Context) error { return nil })
	leg := Leg{}
	for i := 0; i < 500; i++ {
		leg.Geometry = append(leg.Geometry, [2]float64{77.59 + float64(i)*1e-5, 12.97})
	}
	if _, e := r.lease.inspectCountryChunks(context.Background(), leg, ProfileOptions{Profile: "car"}, false); !errors.Is(e, ErrResponse) || walks != 1+walkSplits {
		t.Fatalf("%d walks, %v", walks, e)
	}
}

func TestAnEdgeCutAtAJoinIsOneEdgeAgain(t *testing.T) {
	whole := ProfileEdge{"7", "3", true, 0, 4}
	back := ProfileEdge{"7", "3", false, 0, 2}
	if got := joinWalks([]ProfileEdge{whole}, []ProfileEdge{{"7", "3", true, 0, 2}, {"8", "3", true, 2, 3}}, 4); !slices.Equal(got, []ProfileEdge{{"7", "3", true, 0, 6}, {"8", "3", true, 6, 7}}) {
		t.Fatal(got)
	}
	if got := joinWalks([]ProfileEdge{whole}, []ProfileEdge{back}, 4); len(got) != 2 {
		t.Fatal("two directions of one road became one edge", got)
	}
}
