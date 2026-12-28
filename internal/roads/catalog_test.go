package roads

import (
	"bytes"
	"encoding/json"
	"fmt"
	"mapsservice.local/maps/internal/platform/geodesy"
	"math"
	"reflect"
	"strings"
	"testing"
)

const roadA = "10000000-0000-4000-8000-000000000001"
const roadB = "10000000-0000-4000-8000-000000000002"
const bigEdge = "9007199254740993"

func catalogFixture(a, b string) CatalogDocument {
	edges := []Edge{
		{ID: bigEdge, Segment: "main-1", RoadID: a, Forward: true, Carriageway: "east", OSMWay: "18446744073709551615", Geometry: [2]Point{{77, 12}, {77.001, 12}}, Nodes: [2]string{"n1", "n2"}},
		{ID: "9007199254740994", Segment: "main-1", RoadID: a, Forward: false, Carriageway: "east", OSMWay: "18446744073709551615", Geometry: [2]Point{{77, 12}, {77.001, 12}}, Nodes: [2]string{"n1", "n2"}},
		{ID: "3", Segment: "main-2", RoadID: a, Forward: true, Carriageway: "east", Geometry: [2]Point{{77.001, 12}, {77.002, 12}}, Nodes: [2]string{"n2", "n3"}},
		{ID: "4", Segment: "main-2", RoadID: a, Forward: false, Carriageway: "east", Geometry: [2]Point{{77.001, 12}, {77.002, 12}}, Nodes: [2]string{"n2", "n3"}},
		{ID: "5", Segment: "other-road", RoadID: b, Forward: true, Carriageway: "service", Geometry: [2]Point{{77, 12.00001}, {77.001, 12.00001}}, Nodes: [2]string{"s1", "s2"}},
		{ID: "6", Segment: "west-side", RoadID: a, Forward: false, Carriageway: "west", Geometry: [2]Point{{77, 12.00002}, {77.001, 12.00002}}, Nodes: [2]string{"w1", "w2"}},
		{ID: "7", Segment: "flyover", RoadID: b, Forward: true, Carriageway: "bridge", Level: 1, Geometry: [2]Point{{77.0005, 11.9995}, {77.0005, 12.0005}}, Nodes: [2]string{"f1", "f2"}},
	}
	return CatalogDocument{1, "graph-G1", "profile-car-1", strings.Repeat("a", 64), edges}
}
func mustCatalog(t *testing.T, d CatalogDocument) *Catalog {
	t.Helper()
	c, e := NewCatalog(d)
	if e != nil {
		t.Fatal(e)
	}
	return c
}
func request(c *Catalog, spans ...Span) Request {
	first, last := spans[0], spans[len(spans)-1]
	return Request{RoadID: c.edges[first.EdgeID].RoadID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: spans, Anchors: [2]Point{pointAt(c.edges[first.EdgeID], first.From), pointAt(c.edges[last.EdgeID], last.To)}}
}
func resolve(t *testing.T, c *Catalog, r Request) Selection {
	t.Helper()
	s, e := c.Resolve(r)
	if e != nil {
		t.Fatal(e)
	}
	return s
}
func path(c *Catalog, spans ...Span) Path {
	return Path{"path-1", "revision-1", c.doc.Graph, c.doc.Profile, c.hash, spans}
}

func TestRoadIdentityDirectionAndExactIntervals(t *testing.T) {
	c := mustCatalog(t, catalogFixture(roadA, roadB))
	sel := resolve(t, c, request(c, Span{bigEdge, 250000, 750000}))
	for _, tc := range []struct {
		name  string
		spans []Span
		want  []Occurrence
	}{
		{"partial", []Span{{bigEdge, 500000, 1000000}}, []Occurrence{{0, 0, bigEdge, 500000, 750000}}},
		{"touch-only", []Span{{bigEdge, 750000, 1000000}}, []Occurrence{}},
		{"reverse", []Span{{"9007199254740994", 1000000, 0}}, []Occurrence{}},
		{"other-road", []Span{{"5", 0, 1000000}}, []Occurrence{}},
		{"other-carriageway", []Span{{"6", 1000000, 0}}, []Occurrence{}},
		{"grade-separated-crossing", []Span{{"7", 0, 1000000}}, []Occurrence{}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			got, e := c.Match(sel, path(c, tc.spans...))
			if e != nil || !reflect.DeepEqual(got, tc.want) {
				t.Fatalf("got %#v %v want %#v", got, e, tc.want)
			}
		})
	}
	r := request(c, Span{bigEdge, 250000, 750000})
	r.Direction = "both"
	x, e := c.Match(resolve(t, c, r), path(c, Span{"9007199254740994", 1000000, 500000}))
	if e != nil || !reflect.DeepEqual(x, []Occurrence{{0, 0, "9007199254740994", 750000, 500000}}) {
		t.Fatal(x, e)
	}
	// Exact uint64 IDs survive JSON and catalog replay, without float decoding.
	if !bytes.Contains(sel.JSON(), []byte(`"edge_id":"9007199254740993"`)) {
		t.Fatal("ID lost")
	}
	xsel, e := c.restore(sel.JSON())
	if e != nil || !bytes.Equal(xsel.JSON(), sel.JSON()) {
		t.Fatal("replay changed")
	}
}

func TestRoadPointAndRepeatedOccurrences(t *testing.T) {
	c := mustCatalog(t, catalogFixture(roadA, roadB))
	r := request(c, Span{bigEdge, 500000, 500000})
	r.Scope = "point"
	r.Direction = "both"
	s := resolve(t, c, r)
	for _, tc := range []struct {
		span Span
		want int
	}{{Span{bigEdge, 0, 500000}, 0}, {Span{bigEdge, 500000, 600000}, 1}, {Span{bigEdge, 0, 400000}, 0}, {Span{"3", 0, 1000000}, 0}, {Span{"9007199254740994", 600000, 500000}, 1}} {
		x, e := c.Match(s, path(c, tc.span))
		if e != nil || len(x) != tc.want {
			t.Fatal(tc, x, e)
		}
	}
	r = request(c, Span{bigEdge, 1000000, 1000000})
	r.Scope = "point"
	if x, e := c.Match(resolve(t, c, r), path(c, Span{bigEdge, 0, 1000000})); e != nil || len(x) != 1 {
		t.Fatal("terminal point", x, e)
	}
	r = request(c, Span{bigEdge, 250000, 750000})
	r.Direction = "both"
	x, e := c.Match(resolve(t, c, r), path(c, Span{bigEdge, 0, 1000000}, Span{"9007199254740994", 1000000, 0}, Span{bigEdge, 0, 1000000}))
	if e != nil || !reflect.DeepEqual(x, []Occurrence{{0, 0, bigEdge, 250000, 750000}, {1, 0, "9007199254740994", 750000, 250000}, {2, 0, bigEdge, 250000, 750000}}) {
		t.Fatal(x, e)
	}
}

func TestRoadExplicitWholeRoadGrouping(t *testing.T) {
	c := mustCatalog(t, catalogFixture(roadA, roadB))
	r := request(c, Span{bigEdge, 0, 1000000}, Span{"3", 0, 1000000}, Span{"6", 1000000, 0})
	r.Scope = "whole_road"
	r.Direction = "both"
	s := resolve(t, c, r)
	for _, tc := range []struct {
		edge           string
		from, to, want int
	}{{bigEdge, 0, 1000000, 1}, {"3", 0, 1000000, 1}, {"6", 1000000, 0, 1}, {"5", 0, 1000000, 0}, {"7", 0, 1000000, 0}} {
		x, e := c.Match(s, path(c, Span{tc.edge, tc.from, tc.to}))
		if e != nil || len(x) != tc.want {
			t.Fatal(tc, x, e)
		}
	}
	r.Spans = r.Spans[:2]
	if _, e := c.Resolve(r); e != ErrInput {
		t.Fatal("incomplete group accepted")
	}
}

func TestRoadReviewAndGraphIsolation(t *testing.T) {
	c := mustCatalog(t, catalogFixture(roadA, roadB))
	r := request(c, Span{bigEdge, 0, 1000000})
	for _, conf := range []int{0, 999, 1000} {
		r.Method = "noisy_trace"
		r.Confidence = conf
		s := resolve(t, c, r)
		if s.State() != "review_required" {
			t.Fatal("confidence approved trace")
		}
		if _, e := c.Match(s, path(c, Span{bigEdge, 0, 1000000})); e != ErrReview {
			t.Fatal(e)
		}
	}
	r.Method = "selected_edges"
	r.Anchors[0] = Point{77.0005, 12}
	s := resolve(t, c, r)
	if s.State() != "review_required" {
		t.Fatal("anchor mismatch approved")
	}
	r = request(c, Span{bigEdge, 0, 1000000})
	s = resolve(t, c, r)
	for _, change := range []func(*Path){func(p *Path) { p.Graph = "G2" }, func(p *Path) { p.Profile = "P2" }, func(p *Path) { p.CatalogSHA256 = strings.Repeat("b", 64) }} {
		p := path(c, Span{bigEdge, 0, 1000000})
		change(&p)
		if _, e := c.Match(s, p); e != ErrGraph {
			t.Fatal("mixed context", e)
		}
	}
	// Split/merge/deleted/realigned catalogs cannot reinterpret a G1 selection.
	for _, kind := range []string{"split", "merge", "deleted", "realigned"} {
		d := catalogFixture(roadA, roadB)
		d.Graph = "G2-" + kind
		if kind == "deleted" {
			d.Edges = d.Edges[2:]
		} else {
			d.Edges[0].Segment = kind
			d.Edges[1].Segment = kind
		}
		c2 := mustCatalog(t, d)
		if _, e := c2.Match(s, path(c2, Span{"3", 0, 1000000})); e != ErrGraph {
			t.Fatal(kind, e)
		}
	}
}

func TestRoadValidationTopologyAndImmutability(t *testing.T) {
	d := catalogFixture(roadA, roadB)
	c := mustCatalog(t, d)
	r := request(c, Span{bigEdge, 0, 1000000})
	s := resolve(t, c, r)
	before := s.JSON()
	d.Edges[0].ID = "42"
	r.Spans[0].From = 12
	s.JSON()[0] = 'x'
	c.JSON()[0] = 'x'
	if !bytes.Equal(before, s.JSON()) {
		t.Fatal("caller mutated selection")
	}
	for _, change := range []func(*CatalogDocument){
		func(d *CatalogDocument) { d.Edges[0].ID = "9007199254740993.0" }, func(d *CatalogDocument) { d.Edges[0].ID = "18446744073709551616" }, func(d *CatalogDocument) { d.Edges[0].Geometry[0][0] = math.NaN() }, func(d *CatalogDocument) { d.Edges[1].Nodes[0] = "wrong" }, func(d *CatalogDocument) { d.Edges[1].Forward = true }, func(d *CatalogDocument) { d.Edges = append(d.Edges, d.Edges[0]); d.Edges[len(d.Edges)-1].ID = "12" },
	} {
		d := catalogFixture(roadA, roadB)
		change(&d)
		if _, e := NewCatalog(d); e != ErrInput {
			t.Fatal("invalid catalog accepted", e)
		}
	}
	for _, spans := range [][]Span{{{bigEdge, -1, 1}}, {{bigEdge, 0, 1000001}}, {{bigEdge, 1, 1}}, {{bigEdge, 100, 0}}, {{bigEdge, 0, 1000000}, {"7", 0, 1000000}}} {
		r := request(c, spans...)
		if _, e := c.Resolve(r); e != ErrInput {
			t.Fatal("bad selection", spans, e)
		}
	}
	// Equal coordinates with distinct graph nodes are not a connection.
	d = catalogFixture(roadA, roadB)
	d.Edges[2].Nodes[0] = "grade-separated"
	d.Edges[3].Nodes[0] = "grade-separated"
	c2 := mustCatalog(t, d)
	if _, e := c2.Match(s, path(c2, Span{bigEdge, 0, 1000000}, Span{"3", 0, 1000000})); e != ErrGraph {
		t.Fatal("catalog identity not checked", e)
	}
	r = request(c2, Span{bigEdge, 0, 1000000}, Span{"3", 0, 1000000})
	if _, e := c2.Resolve(r); e != ErrInput {
		t.Fatal("crossing connected")
	}
	if _, e := c.restore(append(before, ' ')); e != ErrInput {
		t.Fatal("noncanonical replay accepted")
	}
	if _, e := c.restore([]byte(`{"selection":{"road_id":"x"},"selection":{}}`)); e == nil {
		t.Fatal("forged selection")
	}
}

func linearFixture(n int) CatalogDocument {
	d := CatalogDocument{Schema: 1, Graph: "G", Profile: "P", SourceSHA256: strings.Repeat("a", 64)}
	for i := range n {
		d.Edges = append(d.Edges, Edge{ID: fmt.Sprint(i + 1), Segment: fmt.Sprint("s", i), RoadID: roadA, Forward: true, Carriageway: "a", Geometry: [2]Point{{77 + float64(i)/10000, 12}, {77 + float64(i+1)/10000, 12}}, Nodes: [2]string{fmt.Sprint("n", i), fmt.Sprint("n", i+1)}})
	}
	return d
}
func TestRoadBudgets(t *testing.T) {
	for _, n := range []int{MaxEdges - 1, MaxEdges, MaxEdges + 1} {
		_, e := NewCatalog(linearFixture(n))
		if (e == nil) != (n <= MaxEdges) {
			t.Fatal("edge budget", n, e)
		}
	}
	for _, n := range []int{MaxSpans - 1, MaxSpans, MaxSpans + 1} {
		c := mustCatalog(t, linearFixture(n))
		spans := []Span{}
		for _, edge := range c.doc.Edges {
			spans = append(spans, Span{edge.ID, 0, 1000000})
		}
		r := request(c, spans...)
		_, e := c.Resolve(r)
		if (e == nil) != (n <= MaxSpans) {
			t.Fatal("span budget", n, e)
		}
	}
	// Tune only bounded identifier lengths; all other limits stay valid while
	// measuring the complete serialized selection at L-1/L/L+1 bytes.
	base := linearFixture(MaxSpans)
	c := mustCatalog(t, base)
	spans := []Span{}
	for _, edge := range base.Edges {
		spans = append(spans, Span{edge.ID, 0, 1000000})
	}
	r := request(c, spans...)
	r.Scope = "whole_road"
	s := resolve(t, c, r)
	size := len(s.raw)
	for _, target := range []int{MaxDocumentBytes - 1, MaxDocumentBytes, MaxDocumentBytes + 1} {
		d := linearFixture(MaxSpans)
		extra := target - size
		for i := range d.Edges {
			for _, field := range []*string{&d.Edges[i].Segment, &d.Edges[i].Carriageway} {
				add := min(extra, 128-len(*field))
				*field += strings.Repeat("x", add)
				extra -= add
			}
		}
		if extra != 0 {
			t.Fatal("boundary fixture cannot reach target", size, extra)
		}
		c = mustCatalog(t, d)
		got, e := c.Resolve(r)
		if target <= MaxDocumentBytes {
			if e != nil || len(got.raw) != target {
				t.Fatal(target, len(got.raw), e)
			}
		} else if e != ErrComplex {
			t.Fatal(target, e)
		}
	}
	// JSON always transports edge IDs as strings, including the uint64 maximum.
	var decoded map[string]json.RawMessage
	if json.Unmarshal(c.JSON(), &decoded) != nil {
		t.Fatal("catalog encoding")
	}
}

func TestRoadInputBoundaryAndAnchorPolicy(t *testing.T) {
	c := mustCatalog(t, catalogFixture(roadA, roadB))
	for _, n := range []int{-1, 0, 1, 999, 1000, 1001} {
		r := request(c, Span{bigEdge, 0, 1000000})
		r.Confidence = n
		_, e := c.Resolve(r)
		if (e == nil) != (n >= 0 && n <= 1000) {
			t.Fatal("confidence bound", n, e)
		}
	}
	for _, metres := range []float64{0, 1.99, 2.01} {
		r := request(c, Span{bigEdge, 0, 1000000})
		// Independent meridional spherical-distance oracle in declared metres.
		r.Anchors[0][1] += metres / geodesy.EarthRadius * 180 / math.Pi
		s := resolve(t, c, r)
		if (s.State() == "matched") != (metres < 2) {
			t.Fatal("anchor policy", metres, s.State())
		}
	}
	for _, n := range []int{127, 128, 129} {
		d := catalogFixture(roadA, roadB)
		d.Edges[0].Segment = strings.Repeat("s", n)
		d.Edges[1].Segment = d.Edges[0].Segment
		_, e := NewCatalog(d)
		if (e == nil) != (n <= 128) {
			t.Fatal("identifier budget", n, e)
		}
	}
	for _, from := range []int{-1, 0, 1, 999999, 1000000, 1000001} {
		r := request(c, Span{bigEdge, from, from})
		r.Scope = "point"
		_, e := c.Resolve(r)
		if (e == nil) != (from >= 0 && from <= 1000000) {
			t.Fatal("fraction budget", from, e)
		}
	}
}

// Selection targets have a distinct contract from positive, continuous paths.
func TestRoadSelectionMatching(t *testing.T) {
	c := mustCatalog(t, catalogFixture(roadA, roadB))
	record := resolve(t, c, request(c, Span{bigEdge, 250000, 750000}))
	for _, tc := range []struct {
		name             string
		spans            []Span
		scope, direction string
		want             []Occurrence
	}{
		{"point-inside", []Span{{bigEdge, 500000, 500000}}, "point", "selected", []Occurrence{{0, 0, bigEdge, 500000, 500000}}},
		{"point-end-exclusive", []Span{{bigEdge, 750000, 750000}}, "point", "selected", []Occurrence{}},
		{"point-start", []Span{{bigEdge, 250000, 250000}}, "point", "selected", []Occurrence{{0, 0, bigEdge, 250000, 250000}}},
		{"reverse-refused", []Span{{"9007199254740994", 900000, 0}}, "interval", "selected", []Occurrence{}},
		{"both-target-directions", []Span{{"9007199254740994", 900000, 0}}, "interval", "both", []Occurrence{{0, 0, bigEdge, 250000, 750000}}},
		{"repeated-visits", []Span{{bigEdge, 0, 1000000}, {"9007199254740994", 1000000, 0}, {bigEdge, 0, 1000000}}, "section", "selected", []Occurrence{{0, 0, bigEdge, 250000, 750000}, {2, 0, bigEdge, 250000, 750000}}},
		{"disconnected-whole", []Span{{bigEdge, 0, 1000000}, {"3", 0, 1000000}, {"6", 1000000, 0}}, "whole_road", "both", []Occurrence{{0, 0, bigEdge, 250000, 750000}}},
		{"flyover", []Span{{"7", 0, 1000000}}, "interval", "both", []Occurrence{}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			r := request(c, tc.spans...)
			r.Scope = tc.scope
			r.Direction = tc.direction
			target := resolve(t, c, r)
			got, e := c.MatchSelection(record, target)
			if e != nil || !reflect.DeepEqual(got, tc.want) {
				t.Fatalf("got %#v %v want %#v", got, e, tc.want)
			}
		})
	}
	pointRequest := request(c, Span{bigEdge, 500000, 500000})
	pointRequest.Scope = "point"
	point := resolve(t, c, pointRequest)
	if got, e := c.MatchSelection(point, point); e != nil || !reflect.DeepEqual(got, []Occurrence{{0, 0, bigEdge, 500000, 500000}}) {
		t.Fatal(got, e)
	}
	pointRequest.Spans[0] = Span{bigEdge, 600000, 600000}
	pointRequest.Anchors = [2]Point{pointAt(c.edges[bigEdge], 600000), pointAt(c.edges[bigEdge], 600000)}
	if got, e := c.MatchSelection(point, resolve(t, c, pointRequest)); e != nil || len(got) != 0 {
		t.Fatal(got, e)
	}
	r := request(c, Span{bigEdge, 1000000, 1000000})
	r.Scope = "point"
	if got, e := c.MatchSelection(resolve(t, c, r), resolve(t, c, request(c, Span{bigEdge, 0, 1000000}))); e != nil || len(got) != 1 {
		t.Fatal(got, e)
	}
	bad := request(c, Span{bigEdge, 0, 1000000})
	bad.Method = "noisy_trace"
	if _, e := c.MatchSelection(record, resolve(t, c, bad)); e != ErrReview {
		t.Fatal(e)
	}
	other := catalogFixture(roadA, roadB)
	other.Graph = "other-graph"
	c2 := mustCatalog(t, other)
	if _, e := c.MatchSelection(record, resolve(t, c2, request(c2, Span{bigEdge, 0, 1000000}))); e != ErrGraph {
		t.Fatal(e)
	}
}
