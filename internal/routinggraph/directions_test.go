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
)

func TestDirectionsNativeProtocolAndGuards(t *testing.T) {
	var mode atomic.Int32
	body := strings.ReplaceAll(routeJSON, `"summary":{`, `"summary":{"has_ferry":false,`)
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		if r.URL.Path == "/status" {
			_, _ = w.Write([]byte(`{"version":"3.9.1","has_tiles":true}`))
			return
		}
		if r.URL.Path == "/trace_attributes" {
			_, _ = w.Write([]byte("{\"shape\":\"_`svW_{y~rC?_sN?_sN\",\"edges\":[{\"id\":9007199254740993,\"way_id\":1,\"forward\":true,\"begin_shape_index\":0,\"end_shape_index\":2,\"travel_mode\":\"drive\"}]}"))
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
