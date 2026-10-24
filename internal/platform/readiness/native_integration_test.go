//go:build integration

package readiness_test

import (
	"context"
	"encoding/json"
	"io"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/readiness"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/spatial"
)

// TestNativeDependencyRecovery is an infrastructure/HTTP adapter integration,
// not a ready product, actual data/identity stack, or rendered user journey.
// Its controller stops/restores only this run's real PostGIS/Valkey containers.
func TestNativeDependencyRecovery(t *testing.T) {
	control := os.Getenv("MAPS_PROBE_CONTROL")
	if control == "" {
		t.Fatal("run through scripts/implementation/probe_readiness.py")
	}
	read := func(path string) string {
		raw, err := os.ReadFile(path)
		if err != nil {
			t.Fatal("required private fixture configuration missing")
		}
		return strings.TrimSuffix(string(raw), "\n")
	}
	dsn := read("/secrets/database_dsn")
	password := read("/secrets/cache_password")
	database, closeDB, err := readiness.Database(dsn, true)
	if err != nil {
		t.Fatal("database fixture configuration rejected")
	}
	defer closeDB()
	cache, err := readiness.Cache("cache:6379", "", password, nil, true)
	if err != nil {
		t.Fatal("cache fixture configuration rejected")
	}
	wrongDB, closeWrong, err := readiness.Database(strings.Replace(dsn, "foundation_probe:", "foundation_probe:wrong", 1), true)
	if err != nil {
		t.Fatal("negative database fixture configuration rejected")
	}
	defer closeWrong()
	wrongCache, _ := readiness.Cache("cache:6379", "", "wrong"+password, nil, true)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	m, err := readiness.New([]readiness.Check{{Name: "database", Run: database}, {Name: "cache", Run: cache}}, 100*time.Millisecond, 800*time.Millisecond, 2*time.Second)
	if err != nil {
		t.Fatal(err)
	}
	done := make(chan struct{})
	go func() { defer close(done); m.Run(ctx) }()
	defer func() { cancel(); <-done }()
	// The test adapter injects infrastructure checks. The application uses
	// Configured, which separately requires unavailable domain/identity checks.
	api := httptest.NewServer(server.HandlerWithReadiness("spatial", spatial.Handler(), m))
	defer api.Close()
	request := func(path string, want int) {
		response, err := api.Client().Get(api.URL + path)
		if err != nil {
			t.Fatal("HTTP fixture request failed")
		}
		raw, _ := io.ReadAll(response.Body)
		response.Body.Close()
		if response.StatusCode != want || !json.Valid(raw) || response.Header.Get("Cache-Control") != "no-store" {
			t.Fatalf("unexpected adapter response %s %d", path, response.StatusCode)
		}
		if strings.Contains(string(raw), password) || strings.Contains(string(raw), "postgres://") {
			t.Fatal("private configuration leaked")
		}
	}
	await := func(predicate func() bool) {
		deadline := time.Now().Add(35 * time.Second)
		for !predicate() {
			if time.Now().After(deadline) {
				t.Fatal("controller/probe deadline exceeded")
			}
			time.Sleep(10 * time.Millisecond)
		}
	}
	ack := func(phase string, wantReady bool) {
		states, ready := m.Snapshot()
		if ready != wantReady {
			t.Fatal("snapshot disagrees with phase")
		}
		request("/healthz", 200)
		status := 503
		if ready {
			status = 200
		}
		request("/readyz", status)
		// Native infrastructure success cannot manufacture geographic results.
		request("/api/v1/postal-codes/at-point?lon=77&lat=13", 503)
		value := map[string]any{"phase": phase, "infrastructure_ready": ready, "checks": states, "liveness_http": 200, "adapter_readiness_http": status, "product_postal_http": 503}
		raw, _ := json.Marshal(value)
		if os.WriteFile(filepath.Join(control, "ack.tmp"), raw, 0600) != nil || os.Rename(filepath.Join(control, "ack.tmp"), filepath.Join(control, "ack.json")) != nil {
			t.Fatal("cannot retain phase observation")
		}
		t.Log(string(raw))
	}
	await(m.Ready)
	negative, stop := context.WithTimeout(ctx, 2*time.Second)
	if wrongDB(negative) == nil || wrongCache(negative) == nil {
		stop()
		t.Fatal("bad credentials admitted")
	}
	stop()
	ack("initial", true)
	for _, phase := range []struct {
		name, dependency string
		ready            bool
	}{
		{"database-down", "database", false}, {"database-up", "database", true},
		{"cache-down", "cache", false}, {"cache-up", "cache", true},
	} {
		await(func() bool {
			raw, _ := os.ReadFile(filepath.Join(control, "request"))
			return string(raw) == phase.name
		})
		await(func() bool {
			states, ready := m.Snapshot()
			if ready != phase.ready {
				return false
			}
			for _, state := range states {
				if state.Name == phase.dependency {
					return state.Available == phase.ready
				}
			}
			return false
		})
		ack(phase.name, phase.ready)
	}
	await(func() bool { raw, _ := os.ReadFile(filepath.Join(control, "request")); return string(raw) == "cancel" })
	cancel()
	select {
	case <-done:
	case <-time.After(time.Second):
		t.Fatal("poller cancellation timed out")
	}
	ack("cancelled", false)
}
