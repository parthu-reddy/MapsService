//go:build integration

package releasepool

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/mapassets"
	"mapsservice.local/maps/internal/releasebootstrap"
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
	var down atomic.Bool
	m.clock = func() time.Time { return time.Now().Add(time.Duration(offset.Load())) }
	base := os.Getenv("MAPS_POOL_BASE")
	for _, s := range ss[:2] {
		b := adapters(s, nil)
		v := b["tiles"]
		v.Handler = http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
			if os.Getenv("MAPS_POOL_WORKSPACE") == "1" {
				if down.Load() {
					w.WriteHeader(503)
					return
				}
				workspaceTiles(w, req, base, s.SHA256, s.Manifest.Name)
				return
			}
			w.Header().Set("Content-Type", "application/json")
			prefix := base + "v1/sets/" + s.SHA256 + "/tiles/"
			attribute := "label"
			if s.Manifest.Name == "green" {
				attribute = "new_label"
			}
			if req.URL.Path == "/schema.json" {
				_ = json.NewEncoder(w).Encode(map[string]any{"release": s.Manifest.Name, "label_attribute": attribute, "property_type": "string"})
				return
			}
			if strings.HasPrefix(req.URL.Path, "/glyphs/"+s.Manifest.Name+"/") {
				parts := strings.Split(req.URL.Path, "/")
				if len(parts) != 5 || parts[4] != "0-255.pbf" {
					http.NotFound(w, req)
					return
				}
				b, e := os.ReadFile(filepath.Join(os.Getenv("MAPS_POOL_NATIVE_ASSETS"), "glyphs/0-255.pbf"))
				if e != nil {
					w.WriteHeader(503)
					return
				}
				w.Header().Set("Content-Type", "application/x-protobuf")
				_, _ = w.Write(b)
				return
			}
			if req.URL.Path == "/sprites/"+s.Manifest.Name+".png" || req.URL.Path == "/sprites/"+s.Manifest.Name+"@2x.png" {
				name := "poi.png"
				if strings.Contains(req.URL.Path, "@2x") {
					name = "poi@2x.png"
				}
				b, e := os.ReadFile(filepath.Join(os.Getenv("MAPS_POOL_NATIVE_ASSETS"), "sprites", name))
				if e != nil {
					w.WriteHeader(503)
					return
				}
				w.Header().Set("Content-Type", "image/png")
				_, _ = w.Write(b)
				return
			}
			if req.URL.Path == "/sprites/"+s.Manifest.Name+".json" || req.URL.Path == "/sprites/"+s.Manifest.Name+"@2x.json" {
				name := "poi.json"
				if strings.Contains(req.URL.Path, "@2x") {
					name = "poi@2x.json"
				}
				b, e := os.ReadFile(filepath.Join(os.Getenv("MAPS_POOL_NATIVE_ASSETS"), "sprites", name))
				if e != nil {
					w.WriteHeader(503)
					return
				}
				var sprite map[string]any
				if json.Unmarshal(b, &sprite) != nil {
					w.WriteHeader(503)
					return
				}
				_ = json.NewEncoder(w).Encode(map[string]any{"pin_" + s.Manifest.Name: sprite["poi"]})
				return
			}
			if req.URL.Path == "/style.json" || req.URL.Path == "/dark.json" {
				color := "#007b8d"
				if s.Manifest.Name == "green" {
					color = "#b84a22"
				}
				background := "#eef4f2"
				if req.URL.Path == "/dark.json" {
					background = "#17252d"
				}
				_ = json.NewEncoder(w).Encode(map[string]any{"version": 8, "name": s.Manifest.Name, "glyphs": prefix + "glyphs/" + s.Manifest.Name + "/{fontstack}/{range}.pbf", "sprite": prefix + "sprites/" + s.Manifest.Name, "sources": map[string]any{"owned": map[string]any{"type": "geojson", "data": prefix + "area1"}}, "layers": []any{map[string]any{"id": "background", "type": "background", "paint": map[string]any{"background-color": background}}, map[string]any{"id": "road", "type": "line", "source": "owned", "paint": map[string]any{"line-color": color, "line-width": 8}}, map[string]any{"id": "label", "type": "symbol", "source": "owned", "layout": map[string]any{"symbol-placement": "line-center", "text-field": []string{"get", attribute}, "text-font": []string{"Noto Sans Regular"}, "text-size": 16, "icon-image": "pin_" + s.Manifest.Name, "text-offset": []float64{0, 1.5}}}}})
				return
			}
			if strings.HasPrefix(req.URL.Path, "/area") {
				w.Header().Set("Content-Type", "application/geo+json")
				_ = json.NewEncoder(w).Encode(map[string]any{"type": "FeatureCollection", "features": []any{map[string]any{"type": "Feature", "properties": map[string]string{"release": s.Manifest.Name, attribute: s.Manifest.Name + " road"}, "geometry": map[string]any{"type": "LineString", "coordinates": [][2]float64{{77.59, 12.97}, {77.61, 12.97}}}}}})
				return
			}
			http.NotFound(w, req)
		})
		b["tiles"] = v
		for _, service := range []string{"graph", "search"} {
			v := b[service]
			v.Handler = http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
				if os.Getenv("MAPS_POOL_WORKSPACE") == "1" {
					if down.Load() {
						w.WriteHeader(503)
						return
					}
					workspaceAPI(w, req, service, s.Manifest.Name)
					return
				}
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
	// The workspace client reads this one document; the pinning fixture's own client asks for the context itself.
	if os.Getenv("MAPS_POOL_WORKSPACE") == "1" {
		bootstrap, err := releasebootstrap.New(releasebootstrap.Config{Base: base, Public: h})
		if err != nil {
			t.Fatal(err)
		}
		mux.Handle(base+"bootstrap", bootstrap)
	}
	mux.HandleFunc("POST /_fixture/outage", func(w http.ResponseWriter, r *http.Request) {
		down.Store(r.URL.Query().Get("value") == "1")
		w.WriteHeader(204)
	})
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
		if name == "index.html" || name == "client.js" || name == "demo.js" || name == "apps/web/src/map/release.js" || name == "apps/web/src/online.js" || name == "apps/web/src/signals.js" || (os.Getenv("MAPS_POOL_WORKSPACE") == "1" && strings.HasPrefix(name, "assets/")) {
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

// Synthetic renderer resources exercise the real workspace asset verifier. Native
// assets/MVT and bootstrap are independently checked by releasetiles integration.
func workspaceTiles(w http.ResponseWriter, r *http.Request, base, hash, name string) {
	prefix := os.Getenv("MAPS_POOL_BROWSER_ORIGIN") + base + "v1/sets/" + hash + "/tiles/"
	revision := strings.Repeat("a", 64)
	assets := prefix + "assets/" + revision
	tilejson := prefix + "public/" + revision + "/basemap.json"
	color := "#007b8d"
	if name == "green" {
		color = "#b84a22"
	}
	style, _ := json.Marshal(map[string]any{"version": 8, "name": name, "sources": map[string]any{"owned": map[string]any{"type": "geojson", "data": prefix + "public/" + revision + "/area1"}}, "layers": []any{map[string]any{"id": "background", "type": "background", "paint": map[string]any{"background-color": "#eef4f2"}}, map[string]any{"id": "roads", "type": "line", "source": "owned", "paint": map[string]any{"line-color": color, "line-width": 8}}}})
	files := map[string][]byte{"styles/streets.json": style, "styles/dark.json": style}
	// The page refuses a release that does not list exactly these files. This style draws no text and no icons, so the
	// others are never read; a glyph range without bytes is a valid, empty one.
	for _, required := range mapassets.RequiredAssets() {
		if _, ok := files[required]; !ok {
			files[required] = nil
		}
	}
	w.Header().Set("Content-Type", "application/json")
	switch r.URL.Path {
	case "/map.json":
		_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "assets": assets + "/release.json", "tilejson": tilejson})
	case "/assets/" + revision + "/release.json":
		entries := map[string]any{}
		for n, b := range files {
			entries[n] = map[string]string{"sha256": fmt.Sprintf("%x", sha256.Sum256(b)), "content_type": "application/json"}
		}
		_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "revision": revision, "asset_url": assets, "tilejson": tilejson, "files": entries})
	case "/public/" + revision + "/area1":
		_ = json.NewEncoder(w).Encode(map[string]any{"type": "FeatureCollection", "features": []any{map[string]any{"type": "Feature", "properties": map[string]string{"release": name, "class": "primary"}, "geometry": map[string]any{"type": "LineString", "coordinates": [][2]float64{{77.59, 12.97}, {77.61, 12.97}}}}}})
	default:
		if b, ok := files[strings.TrimPrefix(r.URL.Path, "/assets/"+revision+"/")]; ok {
			_, _ = w.Write(b)
			return
		}
		http.NotFound(w, r)
	}
}

func workspaceAPI(w http.ResponseWriter, r *http.Request, service, name string) {
	// Use immutable native public response replay, never fabricate engine coverage.
	raw, err := os.ReadFile(os.Getenv("MAPS_POOL_REPLAY"))
	if err != nil {
		http.Error(w, "fixture unavailable", 503)
		return
	}
	var replay struct {
		Responses map[string]struct {
			Status int
			Body   json.RawMessage
		} `json:"responses"`
	}
	if json.Unmarshal(raw, &replay) != nil {
		w.WriteHeader(503)
		return
	}
	key := "/api/v1" + r.URL.Path
	if service == "graph" {
		key = "/api/v1/routes" + r.URL.Path
	}
	if r.URL.Path == "/search" {
		key += "?q=" + strings.ReplaceAll(r.URL.Query().Get("q"), " ", "%20")
	}
	w.Header().Set("Content-Type", "application/json")
	if service == "graph" && r.URL.Path == "/directions" {
		var rows []struct {
			Request json.RawMessage
			Body    json.RawMessage
			Status  int
		}
		raw, _ := os.ReadFile(os.Getenv("MAPS_POOL_DIRECTIONS"))
		_ = json.Unmarshal(raw, &rows)
		var q map[string]any
		_ = json.NewDecoder(http.MaxBytesReader(w, r.Body, 16384)).Decode(&q)
		for _, row := range rows {
			var old map[string]any
			_ = json.Unmarshal(row.Request, &old)
			a, _ := json.Marshal(q["locations"])
			b, _ := json.Marshal(old["locations"])
			if string(a) == string(b) && q["profile"] == old["profile"] {
				w.WriteHeader(row.Status)
				_, _ = w.Write(row.Body)
				return
			}
		}
		w.WriteHeader(422)
		_, _ = w.Write([]byte(`{"error":{"code":"MALFORMED_REQUEST"}}`))
		return
	}
	if row, ok := replay.Responses[key]; ok {
		if key == "/api/v1/routes/capabilities" {
			row.Body = capabilitiesOfRecordedRoutes(row.Body)
		}
		w.WriteHeader(row.Status)
		_, _ = w.Write(row.Body)
		return
	}
	http.NotFound(w, r)
}

// The page refuses a route from another graph, coverage or profile gate than the capabilities it read. The two recordings
// are renewed separately, so the capabilities take those three identities from the routes that are really served.
func capabilitiesOfRecordedRoutes(capabilities json.RawMessage) json.RawMessage {
	var rows []struct {
		Body struct {
			Coverage string `json:"coverage_snapshot"`
			Gate     string `json:"profile_gate"`
			Routes   []struct {
				Graph string `json:"graph_release"`
			}
		}
	}
	raw, _ := os.ReadFile(os.Getenv("MAPS_POOL_DIRECTIONS"))
	var out map[string]any
	if json.Unmarshal(raw, &rows) != nil || json.Unmarshal(capabilities, &out) != nil {
		return nil
	}
	for _, row := range rows {
		if len(row.Body.Routes) > 0 {
			out["graph_release"], out["coverage_snapshot"], out["profile_gate"] = row.Body.Routes[0].Graph, row.Body.Coverage, row.Body.Gate
			body, _ := json.Marshal(out)
			return body
		}
	}
	return nil
}
