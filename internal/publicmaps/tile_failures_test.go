package publicmaps

import (
	"bytes"
	"context"
	"encoding/json"
	"log/slog"
	"mapsservice.local/maps/internal/platform/digest"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

// TestTileFailureRecordsItsCause drives each cause through ServeHTTP against a Martin that fails that way, on a test
// clock, and reads the one record each interval may write.
func TestTileFailureRecordsItsCause(t *testing.T) {
	sampled := bytes.Join([][]byte{roadLayer, poiLayer}, nil)
	sampledGzip := stored(t, sampled)
	var fault atomic.Pointer[http.HandlerFunc]
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if f := fault.Load(); f != nil {
			(*f)(w, r)
			return
		}
		martinServes(w, r, sampled, sampledGzip)
	}))
	defer up.Close()
	h, err := New(context.Background(), Config{Directory: nationalDir(t, nil, Tile{0, 0, 0, digest.Hex(sampled)}), PublicURL: "https://maps.example/", MartinURL: up.URL})
	if err != nil {
		t.Fatal(err)
	}
	now := time.Unix(1_800_000_000, 0)
	var logs bytes.Buffer
	reset := func() {
		logs.Reset()
		h.failures = newTileFailures(func() time.Time { return now }, slog.New(slog.NewJSONHandler(&logs, nil)))
		fault.Store(nil)
		h.martin, h.client.Timeout = up.URL, 4*time.Second
	}
	get := func(ctx context.Context, id string) int {
		r := httptest.NewRequest("GET", "/public/"+h.Revision()+"/tiles/14/11000/7000.mvt", nil).WithContext(ctx)
		r.Header.Set("X-Request-ID", id)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w.Code
	}
	// written returns the only record since the last call, checking that it holds exactly these counts and no address.
	written := func(t *testing.T, id string, windowMs, slowestMs float64, counts map[string]float64) {
		t.Helper()
		var record map[string]any
		if err := json.Unmarshal(logs.Bytes(), &record); err != nil {
			t.Fatalf("one JSON record expected: %q", logs.String())
		}
		for _, secret := range []string{"11000", "7000", "basemap", "127.0.0.1", "http"} {
			if text := strings.ReplaceAll(logs.String(), record["time"].(string), ""); strings.Contains(text, secret) {
				t.Errorf("the record holds %q: %s", secret, text)
			}
		}
		logs.Reset()
		want := map[string]any{"level": "WARN", "msg": "public tile read failed", "operation": "public_tile", "stage": "read",
			"error_kind": "tile_unavailable", "window_ms": windowMs, "slowest_elapsed_ms": slowestMs, "first_failed_request_id": id}
		for _, name := range []string{"martin_unreachable", "martin_status", "unexpected_encoding", "too_large", "read_failed", "not_gzip", "empty_answer", "deadline"} {
			want["failed_"+name] = counts[name]
		}
		for k, v := range want {
			if record[k] != v {
				t.Errorf("%s = %v, want %v", k, record[k], v)
			}
		}
		if len(record) != len(want)+1 { // and the time
			t.Errorf("unexpected fields: %v", record)
		}
	}
	gzipped := func(body []byte) http.HandlerFunc {
		return func(w http.ResponseWriter, _ *http.Request) {
			w.Header().Set("Content-Encoding", "gzip")
			_, _ = w.Write(body)
		}
	}
	for name, martin := range map[string]http.HandlerFunc{
		"martin_unreachable":  nil,
		"martin_status":       func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(500) },
		"unexpected_encoding": func(w http.ResponseWriter, _ *http.Request) { _, _ = w.Write(sampled) },
		"too_large":           gzipped(make([]byte, maxNationalTile+1)),
		"read_failed": func(w http.ResponseWriter, _ *http.Request) {
			w.Header().Set("Content-Encoding", "gzip")
			w.Header().Set("Content-Length", "100")
			_, _ = w.Write(sampledGzip[:10])
		},
		"not_gzip":     gzipped(sampled),
		"empty_answer": gzipped(nil),
		"deadline":     func(_ http.ResponseWriter, r *http.Request) { <-r.Context().Done() },
	} {
		t.Run(name, func(t *testing.T) {
			reset()
			switch name {
			case "martin_unreachable":
				gone := httptest.NewServer(nil)
				gone.Close()
				h.martin = gone.URL
			case "deadline":
				h.client.Timeout = 50 * time.Millisecond
				fault.Store(&martin)
			default:
				fault.Store(&martin)
			}
			if code := get(context.Background(), gatewayRequestID); code != 503 {
				t.Fatal(code)
			}
			written(t, gatewayRequestID, 0, 0, map[string]float64{name: 1})
		})
	}
	status := func(code int, takes time.Duration) {
		f := http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { now = now.Add(takes); w.WriteHeader(code) })
		fault.Store(&f)
	}
	t.Run("OneRecordPerInterval", func(t *testing.T) {
		reset()
		status(500, 7*time.Millisecond)
		get(context.Background(), "not-a-uuid")
		written(t, "", 0, 7, map[string]float64{"martin_status": 1})
		status(500, 40*time.Millisecond)
		get(context.Background(), "not-a-uuid")
		status(500, 5*time.Millisecond)
		get(context.Background(), gatewayRequestID)
		fault.Store(nil)
		get(context.Background(), "")
		if logs.Len() != 0 {
			t.Fatalf("a second record inside the interval: %s", logs.String())
		}
		now = now.Add(shedLogInterval)
		if code := get(context.Background(), ""); code != 200 {
			t.Fatal(code)
		}
		// The window runs from the first summed failure: its 5 ms and the interval.
		written(t, gatewayRequestID, 10005, 40, map[string]float64{"martin_status": 2})
		now = now.Add(shedLogInterval)
		get(context.Background(), "")
		if logs.Len() != 0 {
			t.Fatalf("a record without failures: %s", logs.String())
		}
		status(500, 0)
		get(context.Background(), gatewayRequestID)
		written(t, gatewayRequestID, 0, 0, map[string]float64{"martin_status": 1})
	})
	t.Run("AClientThatLeftIsNotAFailure", func(t *testing.T) {
		reset()
		ctx, cancel := context.WithCancel(context.Background())
		f := http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) { cancel(); <-r.Context().Done() })
		fault.Store(&f)
		get(ctx, gatewayRequestID)
		if logs.Len() != 0 || h.failures.pending != 0 {
			t.Fatalf("a client that left was counted: %s", logs.String())
		}
	})
	t.Run("ALiveTileIsRecordedToo", func(t *testing.T) {
		reset()
		h.live = true
		status(500, 0)
		r := httptest.NewRequest("GET", "/public/live/fixtures/1/14/11000/7000.mvt", nil)
		h.ServeHTTP(httptest.NewRecorder(), r)
		written(t, "", 0, 0, map[string]float64{"martin_status": 1})
	})
}

// Martin answers 204 for every tile that holds nothing, so a 200 with no bytes is a fault and must not be cached as an
// empty tile.
func TestEmptyTileAnswerIsAFailure(t *testing.T) {
	sampled := bytes.Join([][]byte{roadLayer, poiLayer}, nil)
	sampledGzip := stored(t, sampled)
	var status atomic.Int64
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch {
		case r.URL.Path == "/basemap/0/0/0":
			martinServes(w, r, sampled, sampledGzip)
		case status.Load() == 204:
			w.WriteHeader(204)
		default:
			if r.Header.Get("Accept-Encoding") == "gzip" {
				w.Header().Set("Content-Encoding", "gzip")
			}
			w.WriteHeader(200)
		}
	}))
	defer up.Close()
	h, err := New(context.Background(), Config{Directory: nationalDir(t, nil, Tile{0, 0, 0, digest.Hex(sampled)}), PublicURL: "https://maps.example/", MartinURL: up.URL, LiveFixtures: true})
	if err != nil {
		t.Fatal(err)
	}
	national, live := "/public/"+h.Revision()+"/tiles/6/1/1.mvt", "/public/live/fixtures/1/6/1/1.mvt"
	get := func(path string) *httptest.ResponseRecorder {
		r := httptest.NewRequest("GET", path, nil)
		r.Header.Set("Accept-Encoding", "gzip")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w
	}
	status.Store(200)
	for _, path := range []string{national, live} {
		if w := get(path); w.Code != 503 || w.Header().Get("Cache-Control") != "no-store" {
			t.Fatalf("%s: an empty 200 gave %d %q", path, w.Code, w.Header().Get("Cache-Control"))
		}
	}
	status.Store(204)
	if w := get(national); w.Code != 204 || w.Body.Len() != 0 || !strings.Contains(w.Header().Get("Cache-Control"), "immutable") {
		t.Fatalf("Martin's empty tile: %d %v", w.Code, w.Header())
	}
	if w := get(live); w.Code != 200 || w.Body.Len() != 0 {
		t.Fatalf("Martin's empty fixture tile: %d %v", w.Code, w.Header())
	}
}
