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
