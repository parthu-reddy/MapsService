//go:build integration

package releasepool

import (
	"context"
	"encoding/json"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

// An owned public MapLibre/client fixture. Publisher transitions are explicit
// test controls on this isolated listener, not product authentication journeys.
func TestBrowserReleaseFixture(t *testing.T) {
	if os.Getenv("MAPS_POOL_BROWSER_FIXTURE") != "owned-disposable" {
		t.Skip("owned browser fixture required")
	}
	m, r, ss := setup(t)
	m.requestLimit = 10 * time.Second
	var offset atomic.Int64
	m.clock = func() time.Time { return time.Now().Add(time.Duration(offset.Load())) }
	base := os.Getenv("MAPS_POOL_BASE")
	for _, s := range ss[:2] {
		b := adapters(s, nil)
		v := b["tiles"]
		v.Handler = http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			if req.URL.Path == "/style.json" {
				color := "#007b8d"
				if s.Manifest.Name == "green" {
					color = "#b84a22"
				}
				_ = json.NewEncoder(w).Encode(map[string]any{"version": 8, "name": s.Manifest.Name, "sources": map[string]any{"owned": map[string]any{"type": "geojson", "data": base + "v1/sets/" + s.SHA256 + "/tiles/area1"}}, "layers": []any{map[string]any{"id": "background", "type": "background", "paint": map[string]any{"background-color": "#eef4f2"}}, map[string]any{"id": "road", "type": "line", "source": "owned", "paint": map[string]any{"line-color": color, "line-width": 8}}}})
				return
			}
			if strings.HasPrefix(req.URL.Path, "/area") {
				w.Header().Set("Content-Type", "application/geo+json")
				_ = json.NewEncoder(w).Encode(map[string]any{"type": "FeatureCollection", "features": []any{map[string]any{"type": "Feature", "properties": map[string]string{"release": s.Manifest.Name}, "geometry": map[string]any{"type": "LineString", "coordinates": [][2]float64{{77.59, 12.97}, {77.61, 12.97}}}}}})
				return
			}
			http.NotFound(w, req)
		})
		b["tiles"] = v
		for _, service := range []string{"graph", "search"} {
			v := b[service]
			v.Handler = http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
				w.Header().Set("Content-Type", "application/json")
				_ = json.NewEncoder(w).Encode(map[string]string{"release": s.Manifest.Name})
			})
			b[service] = v
		}
		if err := m.Warm(context.Background(), s.SHA256, b); err != nil {
			t.Fatal(err)
		}
	}
	h, err := m.Handler(base)
	if err != nil {
		t.Fatal(err)
	}
	assets := os.Getenv("MAPS_POOL_BROWSER_ASSETS")
	lib := os.Getenv("MAPS_POOL_MAPLIBRE")
	log, err := os.OpenFile(os.Getenv("MAPS_POOL_REQUEST_LOG"), os.O_CREATE|os.O_WRONLY|os.O_EXCL, 0600)
	if err != nil {
		t.Fatal(err)
	}
	defer log.Close()
	var logMu sync.Mutex
	requests := 0
	mux := http.NewServeMux()
	mux.HandleFunc("POST /_fixture/publish", func(w http.ResponseWriter, req *http.Request) {
		name := req.URL.Query().Get("set")
		index := 0
		if name == "green" {
			index = 1
		} else if name != "blue" {
			w.WriteHeader(400)
			return
		}
		r.publish(ss[index].SHA256)
		w.WriteHeader(204)
	})
	mux.HandleFunc("POST /_fixture/expire", func(w http.ResponseWriter, req *http.Request) { offset.Add(int64(2 * time.Minute)); w.WriteHeader(204) })
	mux.HandleFunc("/", func(w http.ResponseWriter, req *http.Request) {
		if strings.HasPrefix(req.URL.Path, base+"v") {
			h.ServeHTTP(w, req)
			return
		}
		name := strings.TrimPrefix(req.URL.Path, base)
		if req.URL.Path == base {
			name = "index.html"
		}
		if name == "maplibre-gl.mjs" || name == "maplibre-gl-shared.mjs" || name == "maplibre-gl-worker.mjs" || name == "maplibre-gl.css" {
			http.ServeFile(w, req, filepath.Join(lib, name))
			return
		}
		if name == "index.html" || name == "client.js" || name == "demo.js" {
			if name == "index.html" {
				http.SetCookie(w, &http.Cookie{Name: "release_canary", Value: "owned", Path: "/", HttpOnly: true, SameSite: http.SameSiteLaxMode})
			}
			http.ServeFile(w, req, filepath.Join(assets, name))
			return
		}
		http.NotFound(w, req)
	})
	listener, err := net.Listen("tcp", os.Getenv("MAPS_POOL_BROWSER_LISTEN"))
	if err != nil {
		t.Fatal(err)
	}
	observed := http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		logMu.Lock()
		requests++
		if requests > 4096 {
			logMu.Unlock()
			w.WriteHeader(429)
			return
		}
		_ = json.NewEncoder(log).Encode(map[string]any{"path": req.URL.Path, "cookie_present": req.Header.Get("Cookie") != "", "authorization_present": req.Header.Get("Authorization") != ""})
		logMu.Unlock()
		mux.ServeHTTP(w, req)
	})
	server := &http.Server{Handler: observed, ReadHeaderTimeout: 3 * time.Second, ReadTimeout: 10 * time.Second, WriteTimeout: 15 * time.Second, IdleTimeout: 15 * time.Second}
	time.AfterFunc(10*time.Minute, func() { _ = server.Close() })
	if err = server.Serve(listener); err != nil && err != http.ErrServerClosed {
		t.Fatal(err)
	}
}
