package publicmaps

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

const gatewayRequestID = "0f8fad5b-d9cb-469f-a165-70867728950e"

// TestTileAdmissionShedsOverloadFastAndByName drives the production bounds through ServeHTTP against a Martin that holds
// every tile. ActiveTiles reads must all reach Martin at once (the pool may not be smaller), QueuedTiles more wait, the
// next tile is refused at once with 503 TILE_BUSY, and a queued tile is refused once it has waited TileQueueWait.
func TestTileAdmissionShedsOverloadFastAndByName(t *testing.T) {
	sampled := bytes.Join([][]byte{roadLayer, poiLayer}, nil)
	sampledGzip := stored(t, sampled)
	var arrived atomic.Int64
	release := make(chan struct{})
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/basemap/0/0/0" {
			arrived.Add(1)
			select {
			case <-release:
			case <-r.Context().Done():
				return
			}
		}
		martinServes(w, r, sampled, sampledGzip)
	}))
	defer up.Close()
	h, err := New(context.Background(), Config{Directory: nationalDir(t, nil, Tile{0, 0, 0, hash(sampled)}), PublicURL: "https://maps.example/", MartinURL: up.URL})
	if err != nil {
		t.Fatal(err)
	}
	defer close(release)
	tile := func(i int) *http.Request {
		r := httptest.NewRequest("GET", fmt.Sprintf("/public/%s/tiles/14/%d/7000.mvt", h.Revision(), 11000+i), nil)
		r.Header.Set("Accept-Encoding", "gzip")
		r.Header.Set("X-Request-ID", gatewayRequestID)
		return r
	}
	waitFor := func(what string, ok func() bool) {
		t.Helper()
		for deadline := time.Now().Add(3 * time.Second); !ok(); time.Sleep(time.Millisecond) {
			if time.Now().After(deadline) {
				t.Fatalf("%s: arrived=%d pending=%d", what, arrived.Load(), len(h.tiles.pending))
			}
		}
	}
	var active, queued sync.WaitGroup
	activeCodes := make([]int, ActiveTiles)
	for i := range ActiveTiles {
		active.Add(1)
		go func() {
			defer active.Done()
			w := httptest.NewRecorder()
			h.ServeHTTP(w, tile(i))
			activeCodes[i] = w.Code
		}()
	}
	waitFor("every active tile reaches Martin at once", func() bool { return arrived.Load() == ActiveTiles })
	queuedCodes, queuedElapsed := make([]int, QueuedTiles), make([]time.Duration, QueuedTiles)
	for i := range QueuedTiles {
		queued.Add(1)
		go func() {
			defer queued.Done()
			w, started := httptest.NewRecorder(), time.Now()
			h.ServeHTTP(w, tile(ActiveTiles+i))
			queuedCodes[i], queuedElapsed[i] = w.Code, time.Since(started)
		}()
	}
	waitFor("the queue fills", func() bool { return len(h.tiles.pending) == ActiveTiles+QueuedTiles })

	t.Run("BeyondTheQueueIsRefusedAtOnce", func(t *testing.T) {
		w, started := httptest.NewRecorder(), time.Now()
		h.ServeHTTP(w, tile(999))
		elapsed := time.Since(started)
		var body struct {
			Error struct{ Code, Message, RequestID string } `json:"error"`
		}
		_ = json.Unmarshal(w.Body.Bytes(), &body)
		if w.Code != 503 || body.Error.Code != "TILE_BUSY" || w.Header().Get("Retry-After") != "1" || w.Header().Get("Cache-Control") != "no-store" {
			t.Fatalf("refusal: %d %q %q %q", w.Code, w.Body.String(), w.Header().Get("Retry-After"), w.Header().Get("Cache-Control"))
		}
		if !strings.Contains(w.Body.String(), `"request_id":"`+gatewayRequestID+`"`) {
			t.Fatalf("request id not echoed: %s", w.Body.String())
		}
		if elapsed > 100*time.Millisecond {
			t.Fatalf("refusal took %v", elapsed)
		}
		if arrived.Load() != ActiveTiles {
			t.Fatalf("a refused or queued tile read Martin: %d", arrived.Load())
		}
	})
	t.Run("AnUntrustedRequestIDIsNotEchoed", func(t *testing.T) {
		r := tile(998)
		r.Header.Set("X-Request-ID", "attacker\ncontrolled")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 503 || !strings.Contains(w.Body.String(), `"request_id":""`) {
			t.Fatalf("%d %s", w.Code, w.Body.String())
		}
	})
	t.Run("AQueuedTileIsRefusedAfterItsWait", func(t *testing.T) {
		done := make(chan struct{})
		go func() { queued.Wait(); close(done) }()
		select {
		case <-done:
		case <-time.After(TileQueueWait + 2*time.Second):
			t.Fatal("queued tiles still waiting")
		}
		for i := range QueuedTiles {
			if queuedCodes[i] != 503 || queuedElapsed[i] < TileQueueWait {
				t.Fatalf("queued %d: %d after %v", i, queuedCodes[i], queuedElapsed[i])
			}
		}
	})
	t.Run("ReleasedSlotsAdmitAgain", func(t *testing.T) {
		release <- struct{}{}
		waitFor("one slot frees", func() bool { return len(h.tiles.pending) < ActiveTiles })
		var next sync.WaitGroup
		next.Add(1)
		code := 0
		go func() {
			defer next.Done()
			w := httptest.NewRecorder()
			h.ServeHTTP(w, tile(997))
			code = w.Code
		}()
		waitFor("the next tile is admitted", func() bool { return arrived.Load() == ActiveTiles+1 })
		for range ActiveTiles {
			release <- struct{}{}
		}
		next.Wait()
		active.Wait()
		if code != 200 {
			t.Fatalf("after release: %d", code)
		}
		for i, c := range activeCodes {
			if c != 200 {
				t.Fatalf("active %d: %d", i, c)
			}
		}
		if len(h.tiles.pending) != 0 || len(h.tiles.active) != 0 {
			t.Fatalf("slots leaked: pending %d active %d", len(h.tiles.pending), len(h.tiles.active))
		}
	})
}

// queuedBehind waits, bounded (CP-120), until a second tile holds the gate's only queue place.
func queuedBehind(t *testing.T, g *tileGate) {
	t.Helper()
	for deadline := time.Now().Add(2 * time.Second); len(g.pending) != 2; time.Sleep(time.Millisecond) {
		if time.Now().After(deadline) {
			t.Fatalf("no tile queued: pending %d", len(g.pending))
		}
	}
}

func TestTileGateQueueCancellationAndSummary(t *testing.T) {
	var logs bytes.Buffer
	now := time.Unix(1_800_000_000, 0)
	var clock sync.Mutex
	tick := func() time.Time { clock.Lock(); defer clock.Unlock(); return now }
	advance := func(d time.Duration) { clock.Lock(); now = now.Add(d); clock.Unlock() }
	g := newTileGate(1, 1, time.Second, tick, slog.New(slog.NewJSONHandler(&logs, nil)))

	first, cause := g.enter(context.Background(), gatewayRequestID)
	if first == nil || cause != "" {
		t.Fatal("an idle gate refused", cause)
	}
	t.Run("AQueuedTileIsAdmittedWhenASlotFrees", func(t *testing.T) {
		got := make(chan func())
		go func() { r, _ := g.enter(context.Background(), ""); got <- r }()
		queuedBehind(t, g)
		first()
		select {
		case r := <-got:
			if r == nil {
				t.Fatal("queued tile refused although a slot freed")
			}
			first = r
		case <-time.After(time.Second):
			t.Fatal("queued tile never admitted")
		}
	})
	t.Run("AClientThatLeavesIsNotARefusal", func(t *testing.T) {
		ctx, cancel := context.WithCancel(context.Background())
		got := make(chan string)
		go func() { _, c := g.enter(ctx, gatewayRequestID); got <- c }()
		queuedBehind(t, g)
		cancel()
		if c := <-got; c != causeCancelled || g.queueDeadline.Load() != 0 || len(g.pending) != 1 {
			t.Fatalf("cancel: %q deadline=%d pending=%d", c, g.queueDeadline.Load(), len(g.pending))
		}
	})
	t.Run("OneSummaryPerWindowWithRefusals", func(t *testing.T) {
		queued := make(chan func())
		go func() { r, _ := g.enter(context.Background(), ""); queued <- r }() // holds the only queue place
		queuedBehind(t, g)
		if r, c := g.enter(context.Background(), "not-a-uuid"); r != nil || c != causeQueueFull {
			t.Fatalf("full gate admitted: %q", c)
		}
		if r, c := g.enter(context.Background(), gatewayRequestID); r != nil || c != causeQueueFull {
			t.Fatalf("full gate admitted: %q", c)
		}
		if logs.Len() != 0 {
			t.Fatalf("logged inside the window: %s", logs.String())
		}
		first()
		if r := <-queued; r != nil {
			r()
		}
		advance(shedLogInterval)
		if r, _ := g.enter(context.Background(), ""); r != nil {
			r()
		}
		var record map[string]any
		if err := json.Unmarshal(logs.Bytes(), &record); err != nil {
			t.Fatalf("one JSON record expected: %q", logs.String())
		}
		want := map[string]any{"operation": "public_tile", "stage": "admission", "error_kind": "tile_busy", "refused_queue_full": 2.0,
			"refused_queue_deadline": 0.0, "in_flight_limit": 2.0, "active_limit": 1.0, "window_ms": 10000.0, "first_refused_request_id": gatewayRequestID}
		for k, v := range want {
			if record[k] != v {
				t.Errorf("%s = %v, want %v", k, record[k], v)
			}
		}
		for k := range record {
			if _, known := want[k]; !known && k != "time" && k != "level" && k != "msg" && k != "in_flight_peak" && k != "queued_wait_peak_ms" {
				t.Errorf("unexpected field %s", k)
			}
		}
		logs.Reset()
		advance(shedLogInterval)
		if r, _ := g.enter(context.Background(), ""); r != nil {
			r()
		}
		if logs.Len() != 0 {
			t.Fatalf("a window without refusals logged: %s", logs.String())
		}
	})
}
