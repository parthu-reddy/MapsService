package savedroutes

import (
	"bytes"
	"encoding/json"
	"errors"
	"math"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/routinggraph"
)

func signed(d routinggraph.Direction) routinggraph.Direction {
	d.ID = ""
	d.ComputedAt = ""
	d.CoverageValidated = false
	raw, _ := json.Marshal(d)
	d.ID = "sha256:" + digest.Hex(raw)
	d.ComputedAt = "2026-10-21T00:00:00Z"
	d.CoverageValidated = true
	return d
}
func fixtureDirection(offset float64, stops int) (routinggraph.Direction, routinggraph.ProfileOptions, Context) {
	o := routinggraph.ProfileOptions{Profile: "car"}
	release, _ := o.Release("fixture-graph-1")
	d := routinggraph.Direction{ProfileRoute: routinggraph.ProfileRoute{Route: routinggraph.Route{GraphRelease: "fixture-graph-1", ProfileRelease: release, Profile: "car", ETAModel: "static_model", Summary: routinggraph.RouteSummary{Via: []string{"Kept Road"}}}, NativeMode: "drive", NativeType: "car"}}
	for i := 0; i < stops; i++ {
		d.Requested = append(d.Requested, routinggraph.Point{Lon: 77.5 + float64(i%3)*.01, Lat: 12.9})
	}
	for i := 0; i < stops-1; i++ {
		a, b := d.Requested[i], d.Requested[i+1]
		g := [][2]float64{{a.Lon, a.Lat}, {(a.Lon + b.Lon) / 2, 12.901 + offset}, {b.Lon, b.Lat}}
		m := []routinggraph.Maneuver{{Type: "continue", StreetNames: []string{"Kept Road"}, Instruction: "Keep the selected path", Begin: 0, End: 2, Distance: 100, Duration: 10}}
		d.Legs = append(d.Legs, routinggraph.Leg{Index: i, Geometry: g, Distance: 100, Duration: 10, Maneuvers: m})
		d.ManeuverModes = append(d.ManeuverModes, []routinggraph.NativeManeuverMode{{Mode: "drive", Type: "car"}})
		d.EdgeWalks = append(d.EdgeWalks, []routinggraph.ProfileEdge{{ID: "18446744073709551615", Way: "9007199254740993", Forward: true, Begin: 0, End: 2}})
		d.Distance += 100
		d.Duration += 10
	}
	return signed(d), o, Context{SetID: "fixture-set", Alternative: 0, ProfileGate: "fixture-gate", Coverage: "fixture-coverage", CoverageSource: "fixture-source"}
}
func fixturePath(t *testing.T, offset float64, stops int) Path {
	t.Helper()
	d, o, c := fixtureDirection(offset, stops)
	p, e := Select(d, o, c)
	if e != nil {
		t.Fatal(e)
	}
	return p
}

func reversedPath(t *testing.T) Path {
	t.Helper()
	d, o, c := fixtureDirection(0, 2)
	d.Requested[0], d.Requested[1] = d.Requested[1], d.Requested[0]
	d.Legs[0].Geometry[0], d.Legs[0].Geometry[2] = d.Legs[0].Geometry[2], d.Legs[0].Geometry[0]
	d.EdgeWalks[0][0].Forward = false
	d.EdgeWalks[0][0].ID = "9007199254740994"
	p, e := Select(signed(d), o, c)
	if e != nil {
		t.Fatal(e)
	}
	return p
}
func graphChangedPath(t *testing.T) Path {
	t.Helper()
	d, o, c := fixtureDirection(0, 2)
	d.GraphRelease = "fixture-graph-2"
	d.ProfileRelease, _ = o.Release(d.GraphRelease)
	c.ProfileGate = "fixture-gate-2"
	c.Coverage = "fixture-coverage-2"
	p, e := Select(signed(d), o, c)
	if e != nil {
		t.Fatal(e)
	}
	return p
}
func TestSelectedPathIdentityAndIsolation(t *testing.T) {
	a, b := fixturePath(t, 0, 2), fixturePath(t, -.002, 2)
	if a.SHA256() == b.SHA256() || a.doc.Direction.Requested[0] != b.doc.Direction.Requested[0] {
		t.Fatal("alternative identity")
	}
	if a.SHA256() == reversedPath(t).SHA256() || a.SHA256() == graphChangedPath(t).SHA256() {
		t.Fatal("reversal/graph lost")
	}
	d, o, c := fixtureDirection(0, 2)
	p, e := Select(d, o, c)
	if e != nil {
		t.Fatal(e)
	}
	d.Legs[0].Geometry[0][0] = 0
	raw := p.JSON()
	raw[0] = 'x'
	if !bytes.Equal(p.JSON(), a.JSON()) {
		t.Fatal("caller mutation")
	}
	q, e := restore(a.JSON())
	if e != nil || !bytes.Equal(q.JSON(), a.JSON()) {
		t.Fatal("roundtrip", e)
	}
	if !bytes.Contains(q.JSON(), []byte(`"18446744073709551615"`)) {
		t.Fatal("string edge IDs")
	}
}
func TestPathPinsIntegrityAndMalformedInputs(t *testing.T) {
	t.Run("computed_at_utc_offsets", func(t *testing.T) {
		// This package runs serially. Control the host zone because Go may use
		// time.Local for a parsed numeric offset matching the host's offset.
		previousLocal := time.Local
		t.Cleanup(func() { time.Local = previousLocal })
		for _, host := range []struct {
			name string
			zone *time.Location
		}{
			{"utc_host", time.FixedZone("fixture UTC host", 0)},
			{"india_host", time.FixedZone("fixture India host", 19800)},
		} {
			t.Run(host.name, func(t *testing.T) {
				time.Local = host.zone
				for _, tc := range []struct {
					name  string
					value string
					valid bool
				}{
					{"zulu", "2026-10-21T00:00:00Z", true},
					{"explicit_zero", "2026-10-21T00:00:00+00:00", true},
					{"negative_zero", "2026-10-21T00:00:00-00:00", true},
					{"fractional_zero", "2026-10-21T00:00:00.123456789+00:00", true},
					{"positive_offset", "2026-10-21T01:00:00+01:00", false},
					{"negative_offset", "2026-10-20T23:00:00-01:00", false},
					{"host_offset", "2026-10-21T05:30:00+05:30", false},
					{"empty", "", false},
					{"missing_offset", "2026-10-21T00:00:00", false},
					{"invalid_date", "2026-02-30T00:00:00Z", false},
				} {
					t.Run(tc.name, func(t *testing.T) {
						d, o, c := fixtureDirection(0, 2)
						d.ComputedAt = tc.value
						p, err := Select(d, o, c)
						if !tc.valid {
							if !errors.Is(err, ErrInput) {
								t.Fatalf("invalid timestamp accepted: %q: %v", tc.value, err)
							}
							return
						}
						if err != nil {
							t.Fatalf("valid UTC timestamp refused: %q: %v", tc.value, err)
						}
						if p.doc.Direction.ComputedAt != tc.value {
							t.Fatal("timestamp pin changed during selection")
						}
						q, err := restore(p.JSON())
						if err != nil || q.doc.Direction.ComputedAt != tc.value || !bytes.Equal(q.JSON(), p.JSON()) {
							t.Fatalf("timestamp pin or path bytes changed during restoration: %v", err)
						}
					})
				}
			})
		}
	})
	for _, mutate := range []func(*routinggraph.Direction, *routinggraph.ProfileOptions, *Context){
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) { d.ID = "wrong" },
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.CoverageValidated = false
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.ProductionAdmitted = true
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.ComputedAt = "2026-10-21T01:00:00+01:00"
		},
		func(_ *routinggraph.Direction, o *routinggraph.ProfileOptions, _ *Context) { o.Profile = "truck" },
		func(_ *routinggraph.Direction, _ *routinggraph.ProfileOptions, c *Context) { c.Alternative = 3 },
		func(_ *routinggraph.Direction, _ *routinggraph.ProfileOptions, c *Context) { c.Coverage = "" },
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.Legs[0].Geometry[0][0] = math.NaN()
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.EdgeWalks[0][0].ID = "18446744073709551616"
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.EdgeWalks[0][0].Begin = 1
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.Legs[0].Index = 2
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.Legs[0].Maneuvers[0].Instruction = "Changed after the calculation"
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.EdgeWalks[0][0].End = 1
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, o *routinggraph.ProfileOptions, _ *Context) {
			o.ExcludeFerries, d.UsesFerry = true, true
			d.ProfileRelease, _ = o.Release(d.GraphRelease)
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.Distance += 100
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.Legs[0].Maneuvers[0].Type = "hover"
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.Legs[0].Maneuvers[0].StreetNames = []string{"Kept Road", strings.Repeat("x", 257)}
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.Legs[0].Maneuvers[0].RoundaboutExitCount = 100
			*d = signed(*d)
		},
		func(d *routinggraph.Direction, _ *routinggraph.ProfileOptions, _ *Context) {
			d.Summary.Via = []string{"Another Road"}
			*d = signed(*d)
		},
	} {
		d, o, c := fixtureDirection(0, 2)
		mutate(&d, &o, &c)
		if _, e := Select(d, o, c); e == nil {
			t.Fatal("invalid selection accepted")
		}
	}
	if _, e := restore(append(fixturePath(t, 0, 2).JSON(), ' ')); e == nil {
		t.Fatal("noncanonical")
	}
	if _, e := restore([]byte(strings.Repeat("x", MaxPathBytes+1))); !errors.Is(e, ErrComplex) {
		t.Fatal(e)
	}
}

// A path saved before maneuver details existed is refused whole, not shown with holes.
func TestSavedPathKeepsManeuverDetailsAndRefusesOnesWithoutThem(t *testing.T) {
	d, o, c := fixtureDirection(0, 2)
	d.Legs[0].Maneuvers[0].Type, d.Legs[0].Maneuvers[0].RoundaboutExitCount = "roundabout_enter", 3
	p, e := Select(signed(d), o, c)
	if e != nil {
		t.Fatal(e)
	}
	q, e := restore(p.JSON())
	if e != nil {
		t.Fatal(e)
	}
	got, _ := q.Native()
	if m := got.Legs[0].Maneuvers[0]; m.Type != "roundabout_enter" || m.RoundaboutExitCount != 3 || len(m.StreetNames) != 1 || m.StreetNames[0] != "Kept Road" || len(got.Summary.Via) != 1 {
		t.Fatalf("%+v", got)
	}
	for _, field := range []string{`"type":"roundabout_enter",`, `"street_names":["Kept Road"],`, `"summary":{"via":["Kept Road"]},`} {
		if strings.Count(string(p.JSON()), field) != 1 {
			t.Fatal("saved path does not carry ", field)
		}
		if _, e := restore([]byte(strings.Replace(string(p.JSON()), field, "", 1))); e == nil {
			t.Fatal("restored without ", field)
		}
	}
}

func TestSavedPathKeepsTheTextsForSpeechAndOpensWithoutThem(t *testing.T) {
	d, o, c := fixtureDirection(0, 2)
	m := &d.Legs[0].Maneuvers[0]
	m.SayAhead, m.SayNow, m.SayAfter = "Keep left.", "Keep left. Then turn right.", "Continue for 2 kilometers."
	spoken, e := Select(signed(d), o, c)
	if e != nil {
		t.Fatal(e)
	}
	q, e := restore(spoken.JSON())
	if e != nil {
		t.Fatal(e)
	}
	got, _ := q.Native()
	if g := got.Legs[0].Maneuvers[0]; g.SayAhead != m.SayAhead || g.SayNow != m.SayNow || g.SayAfter != m.SayAfter {
		t.Fatalf("%+v", g)
	}
	if _, e := restore([]byte(strings.Replace(string(spoken.JSON()), `"say_now":"Keep left. Then turn right.",`, "", 1))); e == nil {
		t.Fatal("restored after a text was taken out")
	}
	// The engine may leave every text out. Such a path has no trace of them.
	silent := fixturePath(t, 0, 2)
	if bytes.Contains(silent.JSON(), []byte(`"say_`)) {
		t.Fatal("an absent text is written")
	}
	if _, e := restore(silent.JSON()); e != nil {
		t.Fatal(e)
	}
}

func TestNativeSummaryRoundingPreservesOriginalValues(t *testing.T) {
	for _, delta := range []float64{1, 4, 5, 6} {
		d, o, c := fixtureDirection(0, 5)
		d.Distance += delta
		d = signed(d)
		p, e := Select(d, o, c)
		if (e == nil) != (delta <= 5) {
			t.Fatalf("rounded distance %v: %v", delta, e)
		}
		if e == nil && (p.doc.Direction.Distance != 400+delta || p.doc.Direction.Legs[0].Distance != 100) {
			t.Fatal("rounded summaries rewritten")
		}
	}
}
func TestOrderedRepeatedWaypointsAndLimits(t *testing.T) {
	for _, n := range []int{2, 15, 16} {
		p := fixturePath(t, 0, n)
		if len(p.doc.Direction.Requested) != n || n > 3 && p.doc.Direction.Requested[0] != p.doc.Direction.Requested[3] {
			t.Fatal("ordered repeated stop")
		}
	}
	d, o, c := fixtureDirection(0, 17)
	if _, e := Select(d, o, c); e == nil {
		t.Fatal("17 stops")
	}
	d, o, c = fixtureDirection(0, 4)
	d.Legs[1].Geometry[0][1] += .001
	if _, e := Select(signed(d), o, c); !errors.Is(e, ErrInput) {
		t.Fatal("a leg starts away from where the one before it ended", e)
	}
	d, o, c = fixtureDirection(0, 4)
	c.Alternative = 1
	if _, e := Select(d, o, c); e == nil {
		t.Fatal("unsupported multi-stop alternative")
	}
	for _, n := range []int{999, 1000, 1001} {
		d, o, c = fixtureDirection(0, 2)
		g := make([][2]float64, n)
		for i := range g {
			g[i] = [2]float64{77.5 + float64(i)*.00001, 12.9}
		}
		d.Legs[0].Geometry = g
		d.Legs[0].Maneuvers[0].End = n - 1
		d.EdgeWalks[0][0].End = n - 1
		d = signed(d)
		_, e := Select(d, o, c)
		if (e == nil) != (n <= 1000) {
			t.Fatalf("vertices %d: %v", n, e)
		}
	}
}
func TestPathSpecificScopesAndBoundaries(t *testing.T) {
	p := fixturePath(t, 0, 4)
	for _, f := range []int{0, 1, 999999, 1000000} {
		x := Position{Leg: 0, Segment: 1, Fraction: f}
		if _, e := p.anchors(Scope{Kind: "point", Start: &x}); e != nil {
			t.Fatal(e)
		}
	}
	for _, x := range []Position{{Leg: -1}, {Leg: 3}, {Segment: -1}, {Segment: 2}, {Fraction: -1}, {Fraction: 1000001}, {Fraction: 1000000}} {
		if _, e := p.anchors(Scope{Kind: "point", Start: &x}); e == nil {
			t.Fatal("invalid position", x)
		}
	}
	a, b := Position{0, 0, 250000}, Position{0, 1, 750000}
	anchors, e := p.anchors(Scope{"segment", &a, &b})
	if e != nil || len(anchors) != 2 || math.Abs(anchors[0][0]-77.50125) > 1e-9 {
		t.Fatal(anchors, e)
	}
	for _, scope := range []Scope{{"whole_route", &a, nil}, {"point", &a, &b}, {"segment", &b, &a}, {"segment", &a, &a}, {"segment", &a, nil}, {"road", nil, nil}} {
		if _, e := p.anchors(scope); e == nil {
			t.Fatal("invalid scope")
		}
	}
	if a, e := p.anchors(Scope{Kind: "whole_route"}); e != nil || len(a) != 0 {
		t.Fatal("whole route scope")
	}
	left, right := Position{0, 1, FractionScale}, Position{1, 0, 0}
	if _, e := p.anchors(Scope{"segment", &left, &right}); e == nil {
		t.Fatal("zero length leg-boundary interval")
	}
}

func TestSelectLimitsTheWholePath(t *testing.T) {
	// Each leg alone is within the vertex limit; the sum of the two is at it, then one over.
	for _, extra := range []int{0, 1} {
		d, o, c := fixtureDirection(0, 3)
		for i := range d.Legs {
			points := routinggraph.RouteVertexLimit / 2
			if i == 1 {
				points += extra
			}
			l := &d.Legs[i]
			middle := make([][2]float64, points-2)
			for j := range middle {
				middle[j] = l.Geometry[1]
			}
			l.Geometry = append(append([][2]float64{l.Geometry[0]}, middle...), l.Geometry[2])
			l.Maneuvers[0].End, d.EdgeWalks[i][0].End = points-1, points-1
		}
		_, err := Select(signed(d), o, c)
		if extra == 0 && err != nil || extra == 1 && !errors.Is(err, ErrComplex) {
			t.Fatalf("%d vertices over the limit: %v", extra, err)
		}
	}
	// The fixture's own size decides how much text is left: exactly the limit passes, one byte more does not.
	for _, over := range []int{0, 1} {
		d, o, c := fixtureDirection(0, 2)
		left := MaxPathBytes - len(fixturePath(t, 0, 2).JSON()) + over
		one := d.Legs[0].Maneuvers[0]
		empty := one
		empty.Instruction = ""
		size, _ := json.Marshal(empty)
		mode, _ := json.Marshal(d.ManeuverModes[0][0])
		each := len(size) + len(mode) + 2 // one more manoeuvre without text, its mode, and a comma before each
		for left > 0 {
			next, text := one, min(800, left-each)
			if rest := left - each - text; rest > 0 && rest < each+1 { // too little is left for another one with text, so this one leaves more
				text -= each + 1
			}
			next.Instruction = strings.Repeat("x", text)
			d.Legs[0].Maneuvers = append(d.Legs[0].Maneuvers, next)
			d.ManeuverModes[0] = append(d.ManeuverModes[0], d.ManeuverModes[0][0])
			left -= each + text
		}
		p, err := Select(signed(d), o, c)
		if over == 0 && (err != nil || len(p.JSON()) != MaxPathBytes) || over == 1 && !errors.Is(err, ErrComplex) {
			t.Fatalf("%d bytes over the limit: %d %v", over, len(p.JSON()), err)
		}
	}
}

func TestSelectChecksTheDurationSum(t *testing.T) {
	for difference, valid := range map[float64]bool{.015: true, .025: false, -.025: false} {
		d, o, c := fixtureDirection(0, 2)
		d.Duration += difference
		if _, err := Select(signed(d), o, c); (err == nil) != valid {
			t.Fatalf("duration differs by %g: %v", difference, err)
		}
	}
}
