package roads

import (
	"bytes"
	"math"
	"reflect"
	"testing"
)

func TestCurvedCatalogIndependentArcAnchorAndClone(t *testing.T) {
	d := catalogFixture(roadA, roadB)
	// Two equal equatorial/meridional arcs: half is the bend, not the chord midpoint.
	shape := []Point{{0, 0}, {.001, 0}, {.001, .001}}
	for i := 0; i < 2; i++ {
		d.Edges[i].Geometry = [2]Point{shape[0], shape[2]}
		d.Edges[i].Shape = shape
	}
	c := mustCatalog(t, d)
	original := c.JSON()
	if p := pointAt(c.edges[bigEdge], 500000); math.Abs(p[0]-.001) > 1e-12 || math.Abs(p[1]) > 1e-12 {
		t.Fatal(p)
	}
	shape[1] = Point{99, 88}
	if !bytes.Equal(c.JSON(), original) || pointAt(c.edges[bigEdge], 500000)[0] > .002 {
		t.Fatal("caller mutation")
	}
	r := request(c, Span{bigEdge, 250000, 750000})
	r.Anchors = [2]Point{{.0005, 0}, {.001, .0005}}
	if s := resolve(t, c, r); s.State() != "matched" {
		t.Fatal(s.State())
	}
	r.Anchors = [2]Point{{.00025, .00025}, {.00075, .00075}}
	if s := resolve(t, c, r); s.State() != "review_required" {
		t.Fatal("chord accepted")
	}
}

func TestCurvedCatalogBoundsAndPairGeometry(t *testing.T) {
	for _, n := range []int{255, 256, 257} {
		d := catalogFixture(roadA, roadB)
		shape := make([]Point, n)
		for i := range shape {
			shape[i] = Point{77 + float64(i)*.000001, 12}
		}
		for i := 0; i < 2; i++ {
			d.Edges[i].Shape = shape
			d.Edges[i].Geometry = [2]Point{shape[0], shape[n-1]}
		}
		_, e := NewCatalog(d)
		if (e == nil) != (n <= 256) {
			t.Fatal(n, e)
		}
	}
	for _, shape := range [][]Point{{{77, 12}}, {{77, 12}, {77, 12}, {77.001, 12}}, {{77, 12}, {math.NaN(), 12}, {77.001, 12}}, {{77, 12}, {77.001, 13}}} {
		d := catalogFixture(roadA, roadB)
		d.Edges[0].Shape = shape
		if _, e := NewCatalog(d); e == nil {
			t.Fatal("bad shape accepted")
		}
	}
	d := catalogFixture(roadA, roadB)
	d.Edges[0].Shape = []Point{{77, 12}, {77.0005, 12.001}, {77.001, 12}}
	if _, e := NewCatalog(d); e == nil {
		t.Fatal("opposites disagree")
	}
	for _, kind := range []string{"no-shape", "two-vertices", "two-distinct", "different-nodes", "open-same-node"} {
		d := catalogFixture(roadA, roadB)
		d.Edges = d.Edges[:1]
		e := &d.Edges[0]
		e.Geometry = [2]Point{{0, 0}, {0, 0}}
		e.Nodes = [2]string{"loop", "loop"}
		switch kind {
		case "two-vertices":
			e.Shape = []Point{{0, 0}, {0, 0}}
		case "two-distinct":
			e.Shape = []Point{{0, 0}, {.001, 0}, {0, 0}, {.001, 0}, {0, 0}}
		case "different-nodes":
			e.Shape = []Point{{0, 0}, {.001, 0}, {.001, .001}, {0, 0}}
			e.Nodes[1] = "other"
		case "open-same-node":
			e.Geometry[1] = Point{.001, 0}
		}
		if _, err := NewCatalog(d); err != ErrInput {
			t.Fatal(kind, err)
		}
	}
}

func TestClosedCurveSeamFullTraversalAndOccurrences(t *testing.T) {
	d := catalogFixture(roadA, roadB)
	d.Edges = d.Edges[:2]
	// Quarter points are independently authored square vertices. The short north
	// parallel differs in length from the equator by less than 1 mm.
	shape := []Point{{0, 0}, {.001, 0}, {.001, .001}, {0, .001}, {0, 0}}
	for i := range d.Edges {
		d.Edges[i].Shape = shape
		d.Edges[i].Geometry = [2]Point{{0, 0}, {0, 0}}
		d.Edges[i].Nodes = [2]string{"loop", "loop"}
	}
	c := mustCatalog(t, d)
	r := Request{RoadID: roadA, Scope: "interval", Direction: "both", Method: "selected_edges", Confidence: 1000, Spans: []Span{{bigEdge, 250000, 750000}}, Anchors: [2]Point{{.001, 0}, {0, .001}}}
	s := resolve(t, c, r)
	if s.State() != "matched" {
		t.Fatal(s.State())
	}
	p := path(c, Span{bigEdge, 0, 1000000}, Span{bigEdge, 0, 1000000}, Span{"9007199254740994", 1000000, 0})
	got, err := c.Match(s, p)
	want := []Occurrence{{0, 0, bigEdge, 250000, 750000}, {1, 0, bigEdge, 250000, 750000}, {2, 0, "9007199254740994", 750000, 250000}}
	if err != nil || !reflect.DeepEqual(got, want) {
		t.Fatal(got, err)
	}
	r.Spans = []Span{{bigEdge, 0, 1000000}}
	r.Anchors = [2]Point{{0, 0}, {0, 0}}
	r.Scope = "whole_road"
	whole := resolve(t, c, r)
	if whole.State() != "matched" || whole.doc.Bindings[0].From == whole.doc.Bindings[0].To {
		t.Fatal("full loop collapsed")
	}
	// Coincident coordinates do not make the seam's fraction identities equal.
	r.Scope = "point"
	r.Spans[0] = Span{bigEdge, 0, 0}
	start := resolve(t, c, r)
	r.Spans[0] = Span{bigEdge, 1000000, 1000000}
	end := resolve(t, c, r)
	if bytes.Equal(start.JSON(), end.JSON()) {
		t.Fatal("seam point identity collapsed")
	}
	if _, err := c.Resolve(request(c, Span{bigEdge, 500000, 500000})); err != ErrInput {
		t.Fatal("zero interval", err)
	}
}
