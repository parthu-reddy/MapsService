package routingcontrols

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/roads"
)

func base() Rule {
	return Rule{Schema: 1, Graph: "graph-G1", ProfileRelease: "profile-car-1", Profile: "car", Kind: "polygon_exclusion", From: "2026-10-22T00:00:00Z", Until: "2026-10-23T00:00:00Z", Polygon: []Point{{77, 12}, {77.001, 12}, {77.001, 12.001}, {77, 12.001}, {77, 12}}}
}
func compiler(t *testing.T, s Support) *Compiler {
	t.Helper()
	c, e := roads.NewCatalog(roads.CatalogDocument{Schema: 1, Graph: "graph-G1", Profile: "profile-car-1", SourceSHA256: strings.Repeat("a", 64), Edges: []roads.Edge{{ID: "9007199254740993", Segment: "s1", RoadID: "10000000-0000-4000-8000-000000000001", Forward: true, Carriageway: "east", Geometry: [2]roads.Point{{77, 12}, {77.001, 12}}, Nodes: [2]string{"a", "b"}}}})
	if e != nil {
		t.Fatal(e)
	}
	out, e := NewCompiler(c, s, map[string]Legality{"car:9007199254740993": {true, 2.5}, "truck:9007199254740993": {true, 2.5}})
	if e != nil {
		t.Fatal(e)
	}
	return out
}
func TestTypedRuleDecodingAndIndependentBounds(t *testing.T) {
	r := base()
	b, _ := json.Marshal(r)
	for _, n := range []int{MaxBytes - 1, MaxBytes, MaxBytes + 1} {
		padded := append(bytes.Clone(b), bytes.Repeat([]byte(" "), n-len(b))...)
		_, e := DecodeRule(bytes.NewReader(padded))
		if (e == nil) != (n <= MaxBytes) {
			t.Fatal("wire byte bound", n, e)
		}
	}
	if _, e := DecodeRule(bytes.NewReader(b)); e != nil {
		t.Fatal(e)
	}
	for _, bad := range []string{`{"schema_version":1,"schema_version":1}`, string(b[:len(b)-1]) + `,"approved":true}`, string(b) + ` {}`, strings.Replace(string(b), `"schema_version":1`, `"schema_version":NaN`, 1), strings.Repeat(" ", MaxBytes+1)} {
		if _, e := DecodeRule(strings.NewReader(bad)); e == nil {
			t.Fatal("malformed admitted")
		}
	}
	for _, n := range []int{64, 65, 66} {
		r = base()
		r.Polygon = nil
		for i := 0; i < n-1; i++ {
			a := float64(i) * 2 * math.Pi / float64(n-1)
			r.Polygon = append(r.Polygon, Point{77 + .001*math.Cos(a), 12 + .001*math.Sin(a)})
		}
		r.Polygon = append(r.Polygon, r.Polygon[0])
		_, _, e := r.canonical()
		if (e == nil) != (n <= 65) {
			t.Fatal("vertex boundary", n, e)
		}
	}
	for _, raw := range []string{`100.00000000000000001`, `0.099999999999999999999`, `1e2147483647`, `1e-2147483647`} {
		bad := `{"schema_version":1,"graph_release":"g","profile_release":"p","profile":"car","kind":"road_preference","valid_from":"2026-10-22T00:00:00Z","valid_until":"2026-10-23T00:00:00Z","section_id":"10000000-0000-4000-8000-000000000001","section_revision":1,"factor":` + raw + `}`
		if _, e := DecodeRule(strings.NewReader(bad)); e == nil {
			t.Fatal("rounded factor admitted")
		}
	}
	for _, x := range []float64{.099999, .1, 100, 100.000001, math.NaN(), math.Inf(1)} {
		r = base()
		r.Kind = "road_preference"
		r.Polygon = nil
		r.Section = "10000000-0000-4000-8000-000000000001"
		r.SectionRevision = 1
		r.Factor = x
		_, _, e := r.canonical()
		if (e == nil) != (finite(x) && x >= .1 && x <= 100) {
			t.Fatal("factor", x, e)
		}
	}
	r = base()
	r.Polygon = []Point{{77, 12}, {77.001, 12.001}, {77, 12.001}, {77.001, 12}, {77, 12}}
	if _, _, e := r.canonical(); e == nil {
		t.Fatal("bowtie")
	}
	for _, s := range []string{"2026-10-22T00:00:00", "2026-10-22T00:00:00.000000001Z"} {
		if _, e := instant(s); e == nil {
			t.Fatal("precision/timezone")
		}
	}
	r = base()
	r.From = "2026-10-22T05:30:00+05:30"
	x, _, e := r.canonical()
	if e != nil || x.From != "2026-10-22T00:00:00Z" {
		t.Fatal(x, e)
	}
}
func TestCompilerScopesConflictsLegalityAndUnsupported(t *testing.T) {
	c := compiler(t, Support{true, true, true, true})
	r := base()
	r.Kind = "road_preference"
	r.Polygon = nil
	r.Section = "10000000-0000-4000-8000-000000000001"
	r.SectionRevision = 1
	r.Factor = 100
	span := roads.Span{EdgeID: "9007199254740993", From: 250000, To: 750000}
	row := selected{r, Revision{"id", 1}, []roads.Span{span}}
	got, e := c.combine(context.Background(), []selected{row}, "car")
	if e != nil || len(got.Factors) != 1 || got.Factors[0].From != 250000 || got.Factors[0].Edge != "9007199254740993" {
		t.Fatal(got, e)
	}
	if _, e = c.combine(context.Background(), []selected{row, row}, "car"); !errors.Is(e, ErrConflict) {
		t.Fatal(e)
	}
	r2 := r
	r2.Profile = "truck"
	row2 := selected{r2, Revision{"other", 1}, []roads.Span{span}}
	if _, e = c.combine(context.Background(), []selected{row2}, "truck"); !errors.Is(e, ErrConflict) {
		t.Fatal("hard height", e)
	}
	c.legal["car:"+span.EdgeID] = Legality{false, 0}
	if _, e = c.combine(context.Background(), []selected{row}, "car"); !errors.Is(e, ErrConflict) {
		t.Fatal("hard access", e)
	}
	c = compiler(t, Support{true, true, true, false})
	if _, e = c.combine(context.Background(), []selected{row}, "car"); !errors.Is(e, ErrUnsupported) {
		t.Fatal("partial", e)
	}
	c = compiler(t, Support{})
	if _, e = c.combine(context.Background(), []selected{{rule: base()}}, "car"); !errors.Is(e, ErrUnsupported) {
		t.Fatal("capability", e)
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e = c.combine(ctx, []selected{{rule: base()}}, "car"); !errors.Is(e, context.Canceled) {
		t.Fatal(e)
	}
}
func TestPolicyImmutabilityAndCacheContext(t *testing.T) {
	c := compiler(t, Support{true, true, true, true})
	at, _ := instant(base().From)
	a := pin(c, nil, "car", 7, at, Payload{})
	b := a.JSON()
	b[0] = 'x'
	if !json.Valid(a.JSON()) {
		t.Fatal("mutable snapshot")
	}
	p := a.Policy()
	p.Departure = "changed"
	if a.Policy().Departure == "changed" {
		t.Fatal("mutable view")
	}
	keys := map[string]bool{}
	for i := 0; i < 3; i++ {
		x := pin(c, nil, "car", 7+int64(i), at.Add(time.Duration(i)*time.Microsecond), Payload{})
		k := x.RouteCacheKey([]byte(fmt.Sprint(i)))
		if keys[k] {
			t.Fatal("cache alias")
		}
		keys[k] = true
	}
}

func TestDecoderRejectsIrrelevantFieldsAndCompilerCacheEvidence(t *testing.T) {
	b, _ := json.Marshal(base())
	bad := string(b[:len(b)-1]) + `,"factor":0}`
	if _, e := DecodeRule(strings.NewReader(bad)); e == nil {
		t.Fatal("irrelevant key")
	}
	c := compiler(t, Support{true, true, true, true})
	at, _ := instant(base().From)
	a := pin(c, nil, "car", 1, at, Payload{})
	d := compiler(t, Support{true, true, true, false})
	bpin := pin(d, nil, "car", 1, at, Payload{})
	if a.CacheKey() == bpin.CacheKey() {
		t.Fatal("compiler evidence cache alias")
	}
}

// P10-T043: the compiler refuses a rule approved on another graph on its own,
// even when every edge it names also exists in this graph's catalogue (a bare
// G1 edge ID reused on G2), and refuses a rule for another profile release.
// The store's section check is a second, independent gate.
func TestCompilerRefusesARuleFromAnotherGraphOrProfileRelease(t *testing.T) {
	c := compiler(t, Support{true, true, true, true})
	r := base()
	r.Kind = "road_preference"
	r.Polygon = nil
	r.Section = "10000000-0000-4000-8000-000000000001"
	r.SectionRevision = 1
	r.Factor = 100
	span := roads.Span{EdgeID: "9007199254740993", From: 0, To: roads.FractionScale}
	if _, e := c.combine(context.Background(), []selected{{r, Revision{"id", 1}, []roads.Span{span}}}, "car"); e != nil {
		t.Fatal("same-graph rule", e)
	}
	other := r
	other.Graph = "graph-G2"
	if _, e := c.combine(context.Background(), []selected{{other, Revision{"id", 1}, []roads.Span{span}}}, "car"); !errors.Is(e, ErrGraph) {
		t.Fatal("a rule from another graph compiled with a reused edge ID", e)
	}
	polygon := base()
	polygon.Graph = "graph-G2"
	if _, e := c.combine(context.Background(), []selected{{rule: polygon}}, "car"); !errors.Is(e, ErrGraph) {
		t.Fatal("a polygon rule from another graph compiled", e)
	}
	release := r
	release.ProfileRelease = "profile-car-2"
	if _, e := c.combine(context.Background(), []selected{{release, Revision{"id", 1}, []roads.Span{span}}}, "car"); !errors.Is(e, ErrGraph) {
		t.Fatal("a rule from another profile release compiled", e)
	}
}
