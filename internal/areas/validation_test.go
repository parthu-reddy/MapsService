package areas

import (
	"math"
	"slices"
	"testing"
)

// The cell filter must keep every cell whose bounds meet the geometry's bounds,
// touching included, and nothing else (the database re-checks the kept cells).
func TestCoverageCellCandidates(t *testing.T) {
	v := &Validator{cells: []coverageCell{
		{id: "a", hash: []byte{1}, minX: 10, minY: 10, maxX: 11, maxY: 11},
		{id: "b", hash: []byte{2}, minX: 11, minY: 10, maxX: 12, maxY: 11},
		{id: "c", hash: []byte{3}, minX: 10, minY: 11, maxX: 12, maxY: 11.6},
	}}
	for _, c := range []struct {
		box  [4]float64
		want []string
	}{
		{[4]float64{10.2, 10.2, 10.8, 10.8}, []string{"a"}},
		{[4]float64{10.5, 10.2, 11.5, 10.8}, []string{"a", "b"}},
		{[4]float64{10.2, 10.2, 11, 10.8}, []string{"a", "b"}}, // touches the seam
		{[4]float64{10.5, 10.5, 11.5, 11.1}, []string{"a", "b", "c"}},
		{[4]float64{20, 20, 21, 21}, []string{}},
	} {
		ids, hashes := v.candidates(c.box[0], c.box[1], c.box[2], c.box[3])
		if !slices.Equal(ids, c.want) || len(hashes) != len(ids) {
			t.Fatalf("%v: got %v want %v", c.box, ids, c.want)
		}
	}
}

// preflight records the exact bounds of every submitted position, holes and
// every part included: a narrower box would drop a cell the geometry needs.
func TestPreflightBounds(t *testing.T) {
	g, err := preflight(geometryDocument(t, `{"type":"MultiPolygon","coordinates":[[[[10,10],[11,10],[11,11],[10,10]]],[[[-5.5,2],[-5,2],[-5,30.25],[-5.5,2]]]]}`))
	if err != nil || g.minX != -5.5 || g.minY != 2 || g.maxX != 11 || g.maxY != 30.25 || math.IsInf(g.minX, 0) {
		t.Fatal("bounds", g.minX, g.minY, g.maxX, g.maxY, err)
	}
}
