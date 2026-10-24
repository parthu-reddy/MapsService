package roadnative

import (
	"bytes"
	"encoding/json"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
	"strings"
	"testing"
)

func nativeFixture() []routinggraph.NativeRoadEdge {
	shape := [][2]float64{{0, 0}, {.001, 0}, {.001, .001}}
	return []routinggraph.NativeRoadEdge{{ID: "9007199254740993", Way: "18446744073709551615", EndNode: "22", Forward: true, Shape: shape}, {ID: "9007199254740994", Way: "18446744073709551615", EndNode: "11", Forward: false, Shape: shape}}
}
func TestNativePairRequiresExactTopologyAndExplicitGrouping(t *testing.T) {
	group := Group{"9007199254740993", "9007199254740994", "10000000-0000-4000-8000-000000000001", "east", 0}
	for _, kind := range []string{"valid", "closed-loop", "forward-only", "reverse-only", "missing", "missing-single", "ambiguous-single", "empty", "same-direction", "other-way", "other-shape", "same-node", "duplicate-use"} {
		edges := nativeFixture()
		groups := []Group{group}
		switch kind {
		case "closed-loop":
			for i := range edges {
				edges[i].Shape = [][2]float64{{0, 0}, {.001, 0}, {.001, .001}, {0, 0}}
				edges[i].EndNode = "11"
			}
		case "forward-only":
			groups[0].ReverseID = ""
		case "reverse-only":
			groups[0].ForwardID = ""
		case "missing":
			edges = edges[:1]
		case "missing-single":
			edges = edges[:1]
			groups[0].ReverseID = ""
		case "ambiguous-single":
			groups[0].ReverseID = ""
			edges = append(edges, edges[1])
			edges[2].ID = "9007199254740995"
		case "empty":
			groups[0].ForwardID, groups[0].ReverseID = "", ""
		case "same-direction":
			edges[1].Forward = true
		case "other-way":
			edges[1].Way = "8"
		case "other-shape":
			edges[1].Shape = [][2]float64{{0, 0}, {.001, .001}}
		case "same-node":
			edges[1].EndNode = "22"
		case "duplicate-use":
			groups = append(groups, group)
		}
		b, e := build("sha256:"+strings.Repeat("a", 64), "sha256:"+strings.Repeat("b", 64), strings.Repeat("c", 64), edges, groups)
		if (e == nil) != (kind == "valid" || kind == "closed-loop" || kind == "forward-only" || kind == "reverse-only") {
			t.Fatal(kind, e)
		}
		if e == nil {
			raw := b.Catalog().JSON()
			edges[0].Shape[1] = [2]float64{8, 8}
			if !bytes.Equal(raw, b.Catalog().JSON()) {
				t.Fatal("mutable")
			}
			wantID := group.ForwardID
			if kind == "reverse-only" {
				wantID = group.ReverseID
			}
			if !bytes.Contains(raw, []byte(`"edge_id":"`+wantID+`"`)) {
				t.Fatal("precision")
			}
			var doc roads.CatalogDocument
			if json.Unmarshal(raw, &doc) != nil || ((kind == "forward-only" || kind == "reverse-only") && len(doc.Edges) != 1) {
				t.Fatal("omitted opposite fabricated", string(raw))
			}
		}
	}
	var b *Bridge
	if b.Catalog() != nil {
		t.Fatal("nil catalog")
	}
	if _, e := b.Path(routinggraph.RoadPathEvidence{}, "p", "r"); e != roads.ErrGraph {
		t.Fatal(e)
	}
}
