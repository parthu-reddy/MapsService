package routinggraph

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
)

func TestDirectionsNativeProtocolAndGuards(t *testing.T) {
	var mode atomic.Int32
	var replans atomic.Int32
	var traceCalls atomic.Int32
	body := strings.ReplaceAll(routeJSON, `"summary":{`, `"summary":{"has_ferry":false,`)
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		if r.URL.Path == "/status" {
			_, _ = w.Write([]byte(`{"version":"`+EngineVersion+`","has_tiles":true}`))
			return
		}
		if r.URL.Path == "/trace_attributes" {
			if mode.Load() == 9 && traceCalls.Add(1)%2 == 0 {
				_, _ = w.Write([]byte("{\"shape\":\"_`svW_{y~rC?_sN?_sN\",\"edges\":[{\"id\":9007199254740994,\"way_id\":2,\"forward\":true,\"begin_shape_index\":0,\"end_shape_index\":2,\"travel_mode\":\"drive\"}]}"))
				return
			}
			_, _ = w.Write([]byte("{\"shape\":\"_`svW_{y~rC?_sN?_sN\",\"edges\":[{\"id\":9007199254740993,\"way_id\":1,\"forward\":true,\"begin_shape_index\":0,\"end_shape_index\":2,\"travel_mode\":\"drive\"}]}"))
			return
		}
		if r.Header.Get("Content-Type") == "application/x-protobuf" {
			replans.Add(1)
			if mode.Load() == 8 {
				w.WriteHeader(503)
			} else {
				w.WriteHeader(400)
			}
			_, _ = w.Write([]byte(`{"error_code":442}`))
			return
		}
		if !strings.Contains(string(raw), `"alternates"`) {
			_, _ = w.Write([]byte(body))
			return
		}
		var doc map[string]json.RawMessage
		_ = json.Unmarshal([]byte(body), &doc)
		switch mode.Load() {
		case 1:
			doc["alternates"] = json.RawMessage(`[{},{},{}]`)
		case 2:
			doc["alternates"] = json.RawMessage(`[{"trip":{}}]`)
		case 3:
			doc["alternates"] = json.RawMessage("[" + body + "]")
		case 4:
			doc["trip"] = json.RawMessage(strings.ReplaceAll(string(doc["trip"]), `"drive"`, `"transit"`))
		case 5:
			w.WriteHeader(400)
			_, _ = w.Write([]byte(`{"error_code":442}`))
			return
		case 6:
			w.WriteHeader(503)
			_, _ = w.Write([]byte(`{"error_code":442}`))
			return
		}
		data, _ := json.Marshal(doc)
		_, _ = w.Write(data)
	}))
	defer engine.Close()
	root := structural(t)
	if _, e := Seal(context.Background(), root); e != nil {
		t.Fatal(e)
	}
	pool, e := New(context.Background(), root, engine.URL)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	lease, _ := pool.Pin("")
	gate := &ProfileGate{graph: lease.GraphRelease}
	a, e := gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"})
	if e != nil || len(a) != 1 || a[0].EdgeWalks[0][0].ID != "9007199254740993" {
		t.Fatal(a, e)
	}
	b, e := gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"})
	if e != nil || a[0].ID != b[0].ID {
		t.Fatal("time changed result identity", e)
	}
	for _, m := range []int32{1, 2, 3, 4, 5, 6} {
		mode.Store(m)
		_, e := gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"})
		if e == nil || m == 5 && e != ErrNoRoute || m == 6 && e != ErrUnavailable {
			t.Fatal(m, e)
		}
	}
	mode.Store(0)
	// The country disk policy must keep the exact same source guard as fixtures.
	pool.sourcePolicy = func(context.Context, string, string) (string, bool) { return "private", true }
	if _, e = gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"}); e != ErrRouteAccess {
		t.Fatal("country private access bypass", e)
	}
	// Country replan must preserve the source-access refusal when the native
	// engine cannot connect without denied edges; a native outage stays distinct.
	pool.countryBudget = true
	mode.Store(7)
	if paths, err := gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"}); err != ErrRouteAccess || len(paths) != 0 || replans.Load() != 1 {
		t.Fatal("denied source path misreported as disconnected coverage", err, replans.Load())
	}
	mode.Store(8)
	if paths, err := gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"}); err != ErrUnavailable || len(paths) != 0 || replans.Load() != 2 {
		t.Fatal("replan outage misreported as access refusal", err, replans.Load())
	}
	mode.Store(5)
	if paths, err := gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"}); err != ErrNoRoute || len(paths) != 0 || replans.Load() != 2 {
		t.Fatal("ordinary native no-route misreported as access refusal", err, replans.Load())
	}
	// All legs must contribute denials to the same bounded retry. Otherwise
	// a later leg's source restrictions are discovered only on a later attempt.
	mode.Store(9)
	traceCalls.Store(0)
	leg := Leg{Geometry: [][2]float64{{77.592, 12.97}, {77.6, 12.97}, {77.608, 12.97}}}
	paths, err := lease.directionAccess(context.Background(), Route{Legs: []Leg{leg, leg}}, ProfileOptions{Profile: "car"})
	var denied *sourceAccessError
	if !errors.As(err, &denied) || len(paths) != 0 || len(denied.edges) != 2 || denied.edges[0] != 9007199254740993 || denied.edges[1] != 9007199254740994 || traceCalls.Load() != 2 {
		t.Fatal("source denials were not collected across every leg", err, traceCalls.Load())
	}
	mode.Store(0)
	pool.countryBudget = false
	pool.sourcePolicy = func(context.Context, string, string) (string, bool) { return "", false }
	if _, e = gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"}); e == nil {
		t.Fatal("unknown original way accepted")
	}
	pool.sourcePolicy = func(context.Context, string, string) (string, bool) { return "", true }
	if _, e = gate.Directions(context.Background(), lease, routePoints, ProfileOptions{Profile: "car"}); e != nil {
		t.Fatal("original-source approved way refused", e)
	}
	pool.sourcePolicy = nil
	if _, e = gate.Directions(context.Background(), lease, []Point{routePoints[0], {Lon: 77.592001, Lat: 12.97}}, ProfileOptions{Profile: "car"}); e != ErrLocationsTooClose {
		t.Fatal(e)
	}
	stale := lease
	stale.GraphRelease = "different"
	if _, e = gate.Directions(context.Background(), stale, routePoints, ProfileOptions{Profile: "car"}); e != ErrStale {
		t.Fatal(e)
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e = gate.Directions(ctx, lease, routePoints, ProfileOptions{Profile: "car"}); e == nil {
		t.Fatal("cancelled route succeeded")
	}
}
