package routinggraph

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"strings"
	"testing"

	"google.golang.org/protobuf/proto"
	enginepb "mapsservice.local/maps/internal/nativevalhalla/enginepb"
)

func degrees(n int) *int { return &n }

// sentHeadings reads the heading of every stop of one search, in either of the engine's formats. -1 is a stop without one.
func sentHeadings(t *testing.T, sent []byte) []int {
	t.Helper()
	media, body, _ := bytes.Cut(sent, []byte("\n"))
	out := []int{}
	if string(media) == "application/x-protobuf" {
		var api enginepb.Api
		if e := proto.Unmarshal(body, &api); e != nil {
			t.Fatal(e)
		}
		for _, l := range api.Options.Locations {
			if l.HasHeading == nil {
				out = append(out, -1)
			} else {
				out = append(out, int(l.GetHeading()))
			}
		}
		return out
	}
	var q struct {
		Locations []struct{ Heading *int }
	}
	if e := json.Unmarshal(body, &q); e != nil {
		t.Fatal(e)
	}
	for _, l := range q.Locations {
		if l.Heading == nil {
			out = append(out, -1)
		} else {
			out = append(out, *l.Heading)
		}
	}
	return out
}

func onlyFirst(headings []int, want int) bool {
	return len(headings) == 2 && headings[0] == want && headings[1] == -1
}

func TestEverySearchHasTheHeadingAtTheFirstStopOnly(t *testing.T) {
	// The first path uses private ways, so the second search avoids them, in the engine's other format.
	f := &countryEngine{traceWays: []int{1, 3}}
	r := countryPool(t, f, func(context.Context) error { return nil })
	out, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car", Heading: degrees(90)})
	if e != nil || len(f.routeBodies) != 2 {
		t.Fatal(e, len(f.routeBodies))
	}
	for i, media := range []string{"application/json", "application/x-protobuf"} {
		if !bytes.HasPrefix(f.routeBodies[i], []byte(media)) || !onlyFirst(sentHeadings(t, f.routeBodies[i]), 90) {
			t.Fatal(media, sentHeadings(t, f.routeBodies[i]))
		}
	}
	if raw, _ := json.Marshal(out); bytes.Contains(raw, []byte("heading")) {
		t.Fatal("the answer repeats the heading")
	}
	// North is 0, not "no heading"; and without one nothing is sent.
	if _, e = r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car", Heading: degrees(0)}); e != nil || !onlyFirst(sentHeadings(t, f.routeBodies[2]), 0) {
		t.Fatal(e)
	}
	if _, e = r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"}); e != nil || !onlyFirst(sentHeadings(t, f.routeBodies[len(f.routeBodies)-1]), -1) {
		t.Fatal(e)
	}
}

func TestASearchFromTheNearestOpenRoadKeepsTheHeading(t *testing.T) {
	f, r := openRoadPool(t, 1, nearbyRoads)
	if _, e := r.Directions(context.Background(), parkStops, ProfileOptions{Profile: "car", Heading: degrees(270)}); e != nil || len(f.routeBodies) != 2 || !onlyFirst(sentHeadings(t, f.routeBodies[1]), 270) {
		t.Fatal(e, len(f.routeBodies))
	}
}

// Requests with accepted controls use engineStops too; an accepted policy cannot be made outside its compiler.
func TestTheEngineFormatOfStops(t *testing.T) {
	stops := engineStops(routePoints, degrees(359))
	if len(stops) != 2 || stops[0].GetHeading() != 359 || stops[1].HasHeading != nil || engineStops(routePoints, nil)[0].HasHeading != nil {
		t.Fatal(stops)
	}
}

func TestTwoHeadingsDoNotShareAvoidedRoads(t *testing.T) {
	seen := map[string]bool{}
	for _, h := range []*int{nil, degrees(0), degrees(90), degrees(270)} {
		seen[avoidKey("g", routePoints, ProfileOptions{Profile: "car", Heading: h}, false)] = true
	}
	if len(seen) != 4 {
		t.Fatal(len(seen))
	}
}

func TestAHeadingIsWholeDegreesAtTheFirstStop(t *testing.T) {
	const two = `[{"lon":77.592,"lat":12.97%s},{"lon":77.608,"lat":12.97%s}]`
	stops := func(first, second string) string {
		return strings.Replace(strings.Replace(two, "%s", first, 1), "%s", second, 1)
	}
	parse := func(raw string) (*int, error) {
		var q []RouteStop
		if e := json.Unmarshal([]byte(raw), &q); e != nil {
			return nil, e
		}
		_, heading, e := RouteStops(q)
		return heading, e
	}
	for _, bad := range []string{stops(`,"heading":-1`, ""), stops(`,"heading":360`, ""), stops(`,"heading":12.5`, ""), stops(`,"heading":"90"`, ""), stops("", `,"heading":90`)} {
		if _, e := parse(bad); e == nil {
			t.Fatal("accepted", bad)
		}
		rest, heading, e := TakeHeading(json.RawMessage(bad))
		if e == nil && (heading != nil || !strings.Contains(string(rest), "heading")) {
			t.Fatal("taken", bad)
		}
	}
	for _, h := range []string{"0", "359"} {
		raw := stops(`,"heading":`+h, "")
		if heading, e := parse(raw); e != nil || heading == nil {
			t.Fatal(raw, e)
		}
		if rest, heading, e := TakeHeading(json.RawMessage(raw)); e != nil || heading == nil || strings.Contains(string(rest), "heading") {
			t.Fatal(string(rest), e)
		}
	}
	f := &countryEngine{traceWays: []int{3}}
	r := countryPool(t, f, func(context.Context) error { return nil })
	for _, h := range []int{-1, 360} {
		if _, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car", Heading: &h}); !errors.Is(e, ErrInput) || len(f.routeBodies) != 0 {
			t.Fatal(h, e)
		}
	}
}

func TestTheDirectionsLogHasNoHeadingAndNoPlace(t *testing.T) {
	var logs bytes.Buffer
	old := slog.Default()
	slog.SetDefault(slog.New(slog.NewJSONHandler(&logs, nil)))
	defer slog.SetDefault(old)
	f := &countryEngine{traceWays: []int{1, 3}}
	r := countryPool(t, f, func(context.Context) error { return nil })
	if _, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car", Heading: degrees(123)}); e != nil {
		t.Fatal(e)
	}
	if !strings.Contains(logs.String(), "country_directions") {
		t.Fatal("nothing logged")
	}
	for _, private := range []string{"heading", "123", "77.592", "12.97"} {
		if strings.Contains(logs.String(), private) {
			t.Fatal(private, logs.String())
		}
	}
}
