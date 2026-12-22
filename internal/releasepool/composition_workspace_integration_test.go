//go:build integration

package releasepool_test

import (
	"context"
	"encoding/json"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/releasebootstrap"
)

// This listener exists only inside the explicitly owned native fixture. All
// /v1 operations use the actual warmed adapters built by the native inventory.
func serveCompositionWorkspace(t *testing.T, public http.Handler, registry *compositionRegistry, release, base string, admission func(bool)) {
	t.Helper()
	if registry != nil {
		registry.mu.Lock()
		registry.denied[release] = false
		registry.mu.Unlock()
	}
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
	if registry != nil {
		mux.HandleFunc("POST /_fixture/admission", func(w http.ResponseWriter, r *http.Request) {
			registry.mu.Lock()
			registry.denied[release] = r.URL.Query().Get("deny") == "1"
			registry.mu.Unlock()
			if admission != nil {
				admission(r.URL.Query().Get("deny") == "1")
			}
			w.WriteHeader(http.StatusNoContent)
		})
	}
	bootstrap, err := releasebootstrap.New(releasebootstrap.Config{Base: base, Public: public})
	if err != nil {
		t.Fatal(err)
	}
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if admission != nil {
			if r.URL.Path == uiBase {
				http.SetCookie(w, &http.Cookie{Name: "release_canary", Value: "owned", Path: "/", HttpOnly: true, SameSite: http.SameSiteLaxMode})
			}
			public.ServeHTTP(w, r)
			return
		}
		if r.URL.Path == base+"bootstrap" {
			bootstrap.ServeHTTP(w, r)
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
	ingress := newWorkspaceIngressLog(os.Stdout, 4096)
	defer func() {
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		started := time.Now()
		complete := ingress.finish(ctx)
		cause := "none"
		if !complete {
			cause = "ingress_evidence_incomplete"
			t.Error("workspace ingress recording incomplete")
		}
		_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"event": "workspace_ingress_summary", "operation": "fixture_ingress_recording", "stage": "drain", "run_id": os.Getenv("MAPS_RELEASE_COMPOSITION_RUN"), "duration_seconds": time.Since(started).Seconds(), "error_kind": cause, "observations": ingress.snapshot()})
	}()
	requestBudget := 4096
	fixtureLifetime := 8 * time.Minute
	if os.Getenv("MAPS_BUILD_ISOLATION_RATED") == "owned-disposable" {
		// Distinct prescribed205RPS load:30minute baseline plus bounded build/
		// recovery windows and setup. Keep ordinary browser fixture limits intact.
		requestBudget = 500000
		fixtureLifetime = 40 * time.Minute
	}
	observed := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "GET" && r.URL.Path == "/_fixture/traffic-observer" {
			w.Header().Set("Cache-Control", "no-store")
			_ = json.NewEncoder(w).Encode(ingress.sample())
			return
		}
		// Same per-request privacy witnesses; bounded recording never holds the
		// request counter mutex across host/Docker stdout IO.
		requests, recorded := ingress.record(workspaceIngressEvent{Event: "workspace_ingress", Public: strings.HasPrefix(r.URL.Path, base+"v1/") || r.URL.Path == base+"bootstrap", Script: strings.HasSuffix(r.URL.Path, ".js"), Cookie: r.Header.Get("Cookie") != "", Authorization: r.Header.Get("Authorization") != ""})
		if !recorded {
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		over := requests > uint64(requestBudget)
		if over {
			w.WriteHeader(http.StatusTooManyRequests)
			return
		}
		started := time.Now()
		mux.ServeHTTP(w, r)
		maxIngressTime(&ingress.maxBackendNS, time.Since(started))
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
	timer := time.AfterFunc(fixtureLifetime, func() { _ = server.Close() })
	defer timer.Stop()
	t.Log("live workspace ready")
	if err := server.Serve(listener); err != nil && err != http.ErrServerClosed {
		t.Fatal(err)
	}
}
