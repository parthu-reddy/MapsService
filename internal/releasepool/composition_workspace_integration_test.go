//go:build integration

package releasepool_test

import (
	"encoding/json"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

// This listener exists only inside the explicitly owned native fixture. All
// /v1 operations use the actual warmed adapters built by the native inventory.
func serveCompositionWorkspace(t *testing.T, public http.Handler, registry *compositionRegistry, release, base string, admission func(bool)) {
	t.Helper()
	registry.mu.Lock()
	registry.denied[release] = false
	registry.mu.Unlock()
	assets := os.Getenv("MAPS_RELEASE_WORKSPACE_ASSETS")
	uiBase := base
	if os.Getenv("MAPS_RELEASE_STARTUP") == "owned-disposable" {
		uiBase = os.Getenv("MAPS_POOL_UI_BASE")
	}
	mux := http.NewServeMux()
	if os.Getenv("MAPS_SEARCH_SKEW") == "owned-disposable" {
		mux.HandleFunc("/_fixture/skew", public.ServeHTTP)
		mux.HandleFunc("/_fixture/skew-review", public.ServeHTTP)
	}
	if os.Getenv("MAPS_SEARCH_RECOVERY") == "owned-disposable" {
		mux.HandleFunc("GET /_fixture/user-state", func(w http.ResponseWriter, r *http.Request) {
			if compositionRecoveryState == nil {
				w.WriteHeader(503)
				return
			}
			w.Header().Set("Cache-Control", "no-store")
			_ = json.NewEncoder(w).Encode(compositionRecoveryState())
		})
	}
	mux.HandleFunc("POST /_fixture/admission", func(w http.ResponseWriter, r *http.Request) {
		registry.mu.Lock()
		registry.denied[release] = r.URL.Query().Get("deny") == "1"
		registry.mu.Unlock()
		if admission != nil {
			admission(r.URL.Query().Get("deny") == "1")
		}
		w.WriteHeader(http.StatusNoContent)
	})
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if admission != nil {
			if r.URL.Path == uiBase {
				http.SetCookie(w, &http.Cookie{Name: "release_canary", Value: "owned", Path: "/", HttpOnly: true, SameSite: http.SameSiteLaxMode})
			}
			public.ServeHTTP(w, r)
			return
		}
		if strings.HasPrefix(r.URL.Path, base+"v1/") {
			public.ServeHTTP(w, r)
			return
		}
		name := strings.TrimPrefix(r.URL.Path, base)
		if r.URL.Path == base {
			name = "index.html"
			http.SetCookie(w, &http.Cookie{Name: "release_canary", Value: "owned", Path: "/", HttpOnly: true, SameSite: http.SameSiteLaxMode})
		}
		if name == "index.html" || strings.HasPrefix(name, "assets/") {
			http.ServeFile(w, r, filepath.Join(assets, name))
			return
		}
		http.NotFound(w, r)
	})
	var mu sync.Mutex
	requests := 0
	observed := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		requests++
		// Only booleans; no query text, geometry, headers or response payloads.
		_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"event": "workspace_ingress", "public": strings.HasPrefix(r.URL.Path, base+"v1/") || admission != nil && r.URL.Path == base+"bootstrap", "script": strings.HasSuffix(r.URL.Path, ".js"), "cookie_present": r.Header.Get("Cookie") != "", "authorization_present": r.Header.Get("Authorization") != ""})
		over := requests > 4096
		mu.Unlock()
		if over {
			w.WriteHeader(http.StatusTooManyRequests)
			return
		}
		mux.ServeHTTP(w, r)
	})
	listener, err := net.Listen("tcp", "0.0.0.0:8781")
	if err != nil {
		t.Fatal(err)
	}
	server := &http.Server{Handler: observed, ReadHeaderTimeout: 3 * time.Second, ReadTimeout: 10 * time.Second, WriteTimeout: 20 * time.Second, IdleTimeout: 15 * time.Second}
	mux.HandleFunc("POST /_fixture/stop", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusNoContent)
		go func() { time.Sleep(50 * time.Millisecond); _ = server.Close() }()
	})
	timer := time.AfterFunc(8*time.Minute, func() { _ = server.Close() })
	defer timer.Stop()
	t.Log("live workspace ready")
	if err := server.Serve(listener); err != nil && err != http.ErrServerClosed {
		t.Fatal(err)
	}
}
