package routinggraph

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"math"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
)

func TestProfileNativeModesSIAndBoundaries(t *testing.T) {
	v := &Vehicle{3, 2.5, 8, 10000}
	costing, mode, kind, controls, e := (ProfileOptions{Profile: "truck", Vehicle: v}).native()
	if e != nil || costing != "truck" || mode != "drive" || kind != "truck" || controls["height"] != 3. || controls["width"] != 2.5 || controls["length"] != 8. || controls["weight"] != 10. || controls["ignore_access"] != false || controls["exclude_ferries"] != false {
		t.Fatal(costing, mode, kind, controls, e)
	}
	for _, c := range []struct{ profile, mode, kind string }{{"car", "drive", "car"}, {"bicycle", "bicycle", "hybrid"}, {"pedestrian", "pedestrian", "foot"}} {
		_, mode, kind, _, e := (ProfileOptions{Profile: c.profile}).native()
		if e != nil || mode != c.mode || kind != c.kind {
			t.Fatal(c, mode, kind, e)
		}
	}
	for _, bounds := range []struct {
		field    string
		min, max float64
	}{{"height", .1, 10}, {"width", .1, 5}, {"length", .1, 30}, {"weight", 100, 100000}} {
		for _, point := range []struct {
			n     float64
			valid bool
		}{{math.Nextafter(bounds.min, math.Inf(-1)), false}, {bounds.min, true}, {bounds.max, true}, {math.Nextafter(bounds.max, math.Inf(1)), false}, {math.NaN(), false}, {math.Inf(1), false}} {
			x := *v
			switch bounds.field {
			case "height":
				x.Height = point.n
			case "width":
				x.Width = point.n
			case "length":
				x.Length = point.n
			case "weight":
				x.Weight = point.n
			}
			_, _, _, _, e := (ProfileOptions{Profile: "truck", Vehicle: &x}).native()
			if (e == nil) != point.valid {
				t.Fatal(bounds.field, point, e)
			}
		}
	}
	for _, o := range []ProfileOptions{{Profile: "auto"}, {Profile: "motorcycle"}, {Profile: "transit"}, {Profile: "truck"}, {Profile: "bicycle", Vehicle: v}} {
		if _, e := o.Release("sha256:" + strings.Repeat("a", 64)); e != ErrInput {
			t.Fatal(o, e)
		}
	}
	a, _ := (ProfileOptions{Profile: "truck", Vehicle: v}).Release("sha256:" + strings.Repeat("a", 64))
	b, _ := (ProfileOptions{Profile: "truck", Vehicle: &Vehicle{3.01, 2.5, 8, 10000}}).Release("sha256:" + strings.Repeat("a", 64))
	c, _ := (ProfileOptions{Profile: "truck", Vehicle: v, ExcludeFerries: true}).Release("sha256:" + strings.Repeat("a", 64))
	if a == b || a == c || b == c {
		t.Fatal("profile controls absent from identity")
	}
}
func TestProfileModeNormalizationRetainsDismountAndRejectsWrongCosting(t *testing.T) {
	raw := strings.ReplaceAll(strings.ReplaceAll(strings.ReplaceAll(routeJSON, `"summary":{`, `"summary":{"has_ferry":false,`), `"drive"`, `"bicycle"`), `"car"`, `"hybrid"`)
	route, _, modes, e := parseProfileCandidate(context.Background(), []byte(raw), routePoints, "bicycle", "hybrid")
	if e != nil || route.Distance != 1735 || modes[0][0] != (NativeManeuverMode{"bicycle", "hybrid"}) {
		t.Fatal(route, modes, e)
	}
	walk := strings.ReplaceAll(strings.ReplaceAll(raw, `"bicycle"`, `"pedestrian"`), `"hybrid"`, `"foot"`)
	_, _, modes, e = parseProfileCandidate(context.Background(), []byte(walk), routePoints, "bicycle", "hybrid")
	if e != nil || modes[0][0].Mode != "pedestrian" {
		t.Fatal(modes, e)
	}
	for _, mode := range []string{"drive", "truck", "motorcycle", "transit"} {
		bad := strings.ReplaceAll(raw, `"bicycle"`, `"`+mode+`"`)
		if _, _, _, e = parseProfileCandidate(context.Background(), []byte(bad), routePoints, "bicycle", "hybrid"); e == nil {
			t.Fatal("wrong native mode", mode)
		}
	}
	if _, _, _, e = parseProfileCandidate(context.Background(), []byte(raw), routePoints, "drive", "car"); e == nil {
		t.Fatal("bicycle silently mapped to car")
	}
}
func TestProfileGateRequiresCompleteOperatorCorpus(t *testing.T) {
	var l Lease
	for _, raw := range []string{`{}`, `{"version":"profile-corpus-v1","synthetic":false,"cases":[]}`, `{"version":"profile-corpus-v1","synthetic":true,"cases":[]}`} {
		if g, _, e := l.ValidateProfileCorpus(context.Background(), []byte(raw)); g != nil || e != ErrInput {
			t.Fatal(g, e)
		}
	}
	var g *ProfileGate
	if g.Allows("car") || g.Release() != "" || g.Graph() != "" {
		t.Fatal("nil certificate advertised")
	}
	a := []ProfileObservation{{Case: "owned", Route: &ProfileRoute{Route: Route{ID: "path", ComputedAt: "yesterday"}}}}
	b := []ProfileObservation{{Case: "owned", Route: &ProfileRoute{Route: Route{ID: "path", ComputedAt: "today"}}}}
	x, _ := json.Marshal(profileGatePaths(a))
	y, _ := json.Marshal(profileGatePaths(b))
	if string(x) != string(y) {
		t.Fatal("time changed certificate content")
	}
}

func TestProfileNativeFaultsCannotBecomeRoutes(t *testing.T) {
	var mode atomic.Int32
	body := strings.ReplaceAll(routeJSON, `"summary":{`, `"summary":{"has_ferry":false,`)
	native := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		if r.URL.Path == "/status" {
			_, _ = w.Write([]byte(`{"version":"`+EngineVersion+`","has_tiles":true}`))
			return
		}
		if !bytes.Contains(raw, []byte(`"type":"break"`)) {
			_, _ = w.Write([]byte(body))
			return
		}
		switch mode.Load() {
		case 1:
			w.WriteHeader(400)
			_, _ = w.Write([]byte(`{"error_code":442}`))
			return
		case 2:
			w.WriteHeader(503)
			_, _ = w.Write([]byte(`{"error_code":442}`))
			return
		case 3:
			http.Redirect(w, r, "http://127.0.0.1:1", 302)
			return
		case 4:
			_, _ = w.Write([]byte(strings.Repeat("x", MetadataLimit+1)))
			return
		case 5:
			_, _ = w.Write([]byte(strings.ReplaceAll(body, `"drive"`, `"pedestrian"`)))
			return
		case 6:
			_, _ = w.Write([]byte(strings.Replace(body, `"status":0`, `"warnings":[{"code":500}],"status":0`, 1)))
			return
		case 7:
			w.WriteHeader(400)
			_, _ = w.Write([]byte(`{"error_code":171}`))
			return
		}
		_, _ = w.Write([]byte(body))
	}))
	defer native.Close()
	root := structural(t)
	if _, e := Seal(context.Background(), root); e != nil {
		t.Fatal(e)
	}
	pool, e := New(context.Background(), root, native.URL)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	lease, _ := pool.Pin("")
	for _, m := range []int32{0, 1, 2, 3, 4, 5, 6, 7, 0} {
		mode.Store(m)
		_, e := lease.RouteProfileCandidate(context.Background(), routePoints, ProfileOptions{Profile: "car"})
		if (e == nil) != (m == 0) {
			t.Fatal(m, e)
		}
		if m == 1 && e != ErrNoRoute {
			t.Fatal(m, e)
		}
		if m == 2 && e != ErrUnavailable {
			t.Fatal(m, e)
		}
		if m == 7 && e != ErrNoNearbyRoad {
			t.Fatal("a stop with no edge in reach is the caller's input, not an outage", e)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e = lease.RouteProfileCandidate(ctx, routePoints, ProfileOptions{Profile: "car"}); e == nil {
		t.Fatal("cancelled profile route succeeded")
	}
}

func TestVehiclePrecisionCannotRoundAwayRestrictionExcess(t *testing.T) {
	for _, v := range []Vehicle{{3.001, 2, 6, 1000}, {3, 2.001, 6, 1000}, {3, 2, 6.001, 1000}, {3, 2, 6, 1001}, {math.Nextafter(3, math.Inf(1)), 2, 6, 1000}, {math.Nextafter(3, math.Inf(-1)), 2, 6, 1000}} {
		if _, e := (ProfileOptions{Profile: "truck", Vehicle: &v}).Release("sha256:" + strings.Repeat("a", 64)); e != ErrInput {
			t.Fatal("accepted unrepresentable precision", v, e)
		}
	}
	for _, v := range []Vehicle{{3.29, 2.51, 8.01, 10010}, {3.28, 2.49, 7.99, 9990}, {.1, .1, .1, 100}} {
		if _, e := (ProfileOptions{Profile: "truck", Vehicle: &v}).Release("sha256:" + strings.Repeat("a", 64)); e != nil {
			t.Fatal("valid precision", v, e)
		}
	}
}
