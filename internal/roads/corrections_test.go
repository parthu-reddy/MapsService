package roads

import (
	"strings"
	"testing"
)

func TestReviewReasonsAndTraceCompatibility(t *testing.T) {
	for _, n := range []int{1023, 1024, 1025} {
		if reviewReason(strings.Repeat("a", n)) != (n <= 1024) {
			t.Fatal(n)
		}
	}
	for _, s := range []string{"", " \n", string([]byte{0xff}), "reason\x00"} {
		if reviewReason(s) {
			t.Fatal("invalid reason")
		}
	}
	c := mustCatalog(t, catalogFixture(roadA, roadB))
	old := resolve(t, c, request(c, Span{bigEdge, 0, FractionScale}))
	if !reviewedMapping(old, old) {
		t.Fatal("identical trace")
	}
	for _, variant := range []string{"road", "direction", "scope", "level", "carriageway", "anchor", "noisy"} {
		d := catalogFixture(roadA, roadB)
		d.Graph = "G2"
		r := request(c, Span{bigEdge, 0, FractionScale})
		switch variant {
		case "road":
			d.Edges = d.Edges[:1]
			d.Edges[0].RoadID = roadB
			r.RoadID = roadB
		case "direction":
			r.Direction = "both"
		case "scope":
			r.Scope = "section"
		case "level":
			d.Edges = d.Edges[:1]
			d.Edges[0].Level = 1
		case "carriageway":
			d.Edges = d.Edges[:1]
			d.Edges[0].Carriageway = "west"
		case "anchor":
			d.Edges = d.Edges[:1]
			d.Edges[0].Geometry = [2]Point{{77, 12.001}, {77.001, 12.001}}
			r.Anchors = d.Edges[0].Geometry
		case "noisy":
			r.Method = "noisy_trace"
		}
		x := resolve(t, mustCatalog(t, d), r)
		if reviewedMapping(old, x) {
			t.Fatal("accepted", variant)
		}
	}
}

// Curves share their endpoint chord even when their selected interiors differ.
// These coordinates and fraction anchors are authored independently of the guard.
func TestReviewedCurvedTraceInterior(t *testing.T) {
	selectTrace := func(shape []Point, from, to int, forward bool, scope string) Selection {
		t.Helper()
		d := catalogFixture(roadA, roadB)
		d.Edges = d.Edges[:1]
		d.Edges[0].Shape = shape
		d.Edges[0].Geometry = [2]Point{shape[0], shape[len(shape)-1]}
		d.Edges[0].Forward = forward
		if shape[0] == shape[len(shape)-1] {
			d.Edges[0].Nodes = [2]string{"loop", "loop"}
		}
		c := mustCatalog(t, d)
		r := request(c, Span{bigEdge, from, to})
		r.Scope = scope
		s := resolve(t, c, r)
		if s.State() != "matched" {
			t.Fatal("invalid trace fixture")
		}
		return s
	}
	bent := []Point{{0, 0}, {.001, 0}, {.001, .001}}
	chord := []Point{{0, 0}, {.001, .001}}
	for _, forward := range []bool{true, false} {
		from, to := 0, FractionScale
		if !forward {
			from, to = to, from
		}
		old := selectTrace(bent, from, to, forward, "interval")
		if !reviewedMapping(old, old) {
			t.Fatal("identical curved trace refused")
		}
		shortcut := selectTrace(chord, from, to, forward, "interval")
		if reviewedMapping(old, shortcut) || reviewedMapping(shortcut, old) {
			t.Fatal("same-endpoint shortcut accepted")
		}
		densified := selectTrace([]Point{{0, 0}, {.0005, 0}, {.001, 0}, {.001, .0005}, {.001, .001}}, from, to, forward, "interval")
		if !reviewedMapping(old, densified) || !reviewedMapping(densified, old) {
			t.Fatal("equivalent densified trace refused")
		}
	}
	partial := selectTrace(bent, 250000, 750000, true, "interval")
	clipped := selectTrace([]Point{{.0005, 0}, {.001, 0}, {.001, .0005}}, 0, FractionScale, true, "interval")
	if !reviewedMapping(partial, clipped) || !reviewedMapping(clipped, partial) {
		t.Fatal("clipped interior changed")
	}
	// A bend outside the selected first leg must not affect its compatibility.
	first := selectTrace(bent, 0, 250000, true, "interval")
	straight := selectTrace([]Point{{0, 0}, {.0005, 0}}, 0, FractionScale, true, "interval")
	if !reviewedMapping(first, straight) {
		t.Fatal("unselected shape affected review")
	}
	square := selectTrace([]Point{{0, 0}, {.001, 0}, {.001, .001}, {0, .001}, {0, 0}}, 0, FractionScale, true, "whole_road")
	triangle := selectTrace([]Point{{0, 0}, {.001, 0}, {.001, .001}, {0, 0}}, 0, FractionScale, true, "whole_road")
	if !reviewedMapping(square, square) || reviewedMapping(square, triangle) {
		t.Fatal("closed interior not checked")
	}
	// Coverage must not bridge a missing interior between two target edges.
	for _, gap := range []float64{0, .0001} {
		d := catalogFixture(roadA, roadB)
		d.Edges = d.Edges[:1]
		d.Edges[0].Geometry = [2]Point{{0, 0}, {.001, 0}}
		c := mustCatalog(t, d)
		r := request(c, Span{bigEdge, 0, FractionScale})
		r.Scope = "whole_road"
		old := resolve(t, c, r)
		left, right := d.Edges[0], d.Edges[0]
		left.Geometry[1] = Point{.0005 - gap/2, 0}
		left.Nodes[1] = "split-left"
		right.ID = "10"
		right.Segment = "right"
		right.Geometry[0] = Point{.0005 + gap/2, 0}
		right.Nodes[0] = "split-right"
		d.Edges = []Edge{left, right}
		target := mustCatalog(t, d)
		r = request(target, Span{bigEdge, 0, FractionScale}, Span{"10", 0, FractionScale})
		r.Scope = "whole_road"
		if reviewedMapping(old, resolve(t, target, r)) != (gap == 0) {
			t.Fatal("interior gap coverage", gap)
		}
	}
	for _, offset := range []float64{.000017, .000019} {
		old := selectTrace([]Point{{0, 0}, {.001, 0}}, 0, FractionScale, true, "interval")
		next := selectTrace([]Point{{0, offset}, {.001, offset}}, 0, FractionScale, true, "interval")
		if reviewedMapping(old, next) != (offset == .000017) {
			t.Fatal("two-metre tolerance", offset)
		}
	}
	point := selectTrace(bent, 500000, 500000, true, "point")
	samePoint := selectTrace([]Point{{.001, 0}, {.002, 0}}, 0, 0, true, "point")
	if !reviewedMapping(point, samePoint) {
		t.Fatal("point scope changed")
	}
	// Matching vertices alone is insufficient: the interior crossing changes.
	perimeter := []Point{{0, 0}, {.001, 0}, {.001, .001}, {0, .001}, {0, 0}}
	crossed := []Point{{0, 0}, {.001, .001}, {.001, 0}, {0, .001}, {0, 0}}
	if reviewedMapping(selectTrace(perimeter, 0, FractionScale, true, "whole_road"), selectTrace(crossed, 0, FractionScale, true, "whole_road")) {
		t.Fatal("changed traversal accepted")
	}
}
