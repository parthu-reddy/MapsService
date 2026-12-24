package routinggraph

import (
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

// Frozen native response syntax; these are protocol-fault units, not native
// routing evidence. Independent numeric expectations below are literal SI.
const routeJSON = "{\"trip\":{\"status\":0,\"units\":\"kilometers\",\"locations\":[{\"lon\":77.592,\"lat\":12.97,\"original_index\":0,\"type\":\"break\"},{\"lon\":77.608,\"lat\":12.97,\"original_index\":1,\"type\":\"break\"}],\"summary\":{\"length\":1.735,\"time\":208.323},\"legs\":[{\"shape\":\"_`svW_{y~rC?_sN?_sN\",\"summary\":{\"length\":1.735,\"time\":208.323},\"maneuvers\":[{\"type\":1,\"street_names\":[\"Owned Road\"],\"instruction\":\"Drive east.\",\"begin_shape_index\":0,\"end_shape_index\":2,\"length\":1.735,\"time\":208.323,\"travel_mode\":\"drive\",\"travel_type\":\"car\"}]}]}}"

var routePoints = []Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}}

func TestRouteSIOrderAndProtocolDenial(t *testing.T) {
	v, e := parseRoute(context.Background(), []byte(routeJSON), routePoints)
	if e != nil || v.Distance != 1735 || v.Duration != 208.323 || v.Legs[0].Geometry[0] != [2]float64{77.592, 12.97} || v.Legs[0].Maneuvers[0].Distance != 1735 {
		t.Fatal(v, e)
	}
	for _, change := range [][2]string{{`"length":1.735`, `"length":null`}, {`"time":208.323`, `"time":-1`}, {`"time":208.323`, `"unknown":208.323`}, {`"status":0`, `"unknown":0`}, {`"kilometers"`, `"miles"`}, {`"original_index":1`, `"original_index":0`}, {`"end_shape_index":2`, `"end_shape_index":3`}, {`"drive"`, `"bicycle"`}, {`"car"`, `"truck"`}, {`"lat":12.97`, `"lat":77.592`}, {`?_sN?_sN`, `?`}, {`"time":208.323`, `"time":1e309`}} {
		raw := strings.ReplaceAll(routeJSON, change[0], change[1])
		if _, e := parseRoute(context.Background(), []byte(raw), routePoints); e == nil {
			t.Fatal("accepted malformed response", change)
		}
	}
	// Reject total/leg disagreement without deriving the expected value from code.
	raw := strings.Replace(routeJSON, `"length":1.735`, `"length":9`, 1)
	if _, e := parseRoute(context.Background(), []byte(raw), routePoints); e == nil {
		t.Fatal("inconsistent summaries")
	}
	for _, s := range []string{"", "?", "!", strings.Repeat("~", 20), "??", strings.Repeat("??", 1001)} {
		if _, e := routeShape(s); e == nil {
			t.Fatal("accepted malformed/over-budget shape")
		}
	}
	for _, n := range []int{999, 1000, 1001} {
		shape := strings.Repeat("??", n)
		_, e := routeShape(shape)
		if (e == nil) != (n <= 1000) {
			t.Fatal("vertex limit", n, e)
		}
	}
}

func TestRouteNativeFaultsPinningCancellationAndRecovery(t *testing.T) {
	var mode atomic.Int32
	entered := make(chan struct{}, 1)
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		if r.URL.Path == "/status" {
			_, _ = w.Write([]byte(`{"version":"`+EngineVersion+`","has_tiles":true}`))
			return
		}
		var body map[string]any
		_ = json.Unmarshal(raw, &body)
		locations, _ := body["locations"].([]any)
		location, _ := locations[0].(map[string]any)
		if location["type"] == nil {
			_, _ = w.Write([]byte(routeJSON))
			return
		} // also serves the real Check canary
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
			select {
			case entered <- struct{}{}:
			default:
			}
			select {
			case <-r.Context().Done():
			case <-time.After(time.Second):
			}
			return
		case 7:
			w.WriteHeader(400)
			_, _ = w.Write([]byte(`{"error_code":171}`))
			return
		}
		_, _ = w.Write([]byte(routeJSON))
	}))
	defer engine.Close()
	root := structural(t)
	if _, e := Seal(context.Background(), root); e != nil {
		t.Fatal(e)
	}
	p, e := New(context.Background(), root, engine.URL)
	if e != nil {
		t.Fatal(e)
	}
	defer p.Close()
	l, _ := p.Pin("")
	for _, m := range []int32{0, 1, 2, 3, 4, 5, 7, 0} {
		mode.Store(m)
		// Only the stalled engine (5) is about time; a short limit elsewhere lets a busy machine turn an answer into an outage.
		limit := 5 * time.Second
		if m == 5 {
			limit = 100 * time.Millisecond
		}
		ctx, cancel := context.WithTimeout(context.Background(), limit)
		v, e := l.RouteAuto(ctx, routePoints)
		cancel()
		if (e == nil) != (m == 0) {
			t.Fatal(m, v, e)
		}
		if m == 1 && e != ErrNoRoute {
			t.Fatal("genuine no-route classification", e)
		}
		if m == 2 && e != ErrUnavailable {
			t.Fatal("outage confused with no route", e)
		}
		if m == 7 && e != ErrNoNearbyRoad {
			t.Fatal("a stop with no edge in reach is the caller's input, not an outage", e)
		}
		if m == 0 && (v.Distance != 1735 || v.GraphRelease != l.GraphRelease || v.ProfileRelease != l.ProfileRelease || v.ProductionAdmitted || v.CoverageValidated) {
			t.Fatal(v)
		}
	}
	mode.Store(0)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e = l.RouteAuto(ctx, routePoints); e == nil {
		t.Fatal("cancelled accepted")
	}
	for _, points := range [][]Point{routePoints[:1], append(append([]Point{}, routePoints...), Point{Lon: 181}), {routePoints[0], routePoints[0]}} {
		if _, e = l.RouteAuto(context.Background(), points); e != ErrInput {
			t.Fatal(e)
		}
	}
	bad := l
	bad.GraphRelease = "forged"
	if _, e = bad.RouteAuto(context.Background(), routePoints); e != ErrStale {
		t.Fatal(e)
	}
	if _, e = l.RouteAuto(context.Background(), routePoints); e != nil {
		t.Fatal("capacity did not recover", e)
	}
}
