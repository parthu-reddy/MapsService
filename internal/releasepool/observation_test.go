package releasepool

import (
	"bytes"
	"context"
	"encoding/json"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/releases"
)

type observedRegistry struct {
	*atomicRegistry
	initialDelay, finalDelay time.Duration
	correlations             []string
}

func observeDelay(ctx context.Context, duration time.Duration) {
	if duration == 0 {
		return
	}
	timer := time.NewTimer(duration)
	defer timer.Stop()
	select {
	case <-timer.C:
	case <-ctx.Done():
	}
}

func (r *observedRegistry) AcquireSnapshot(ctx context.Context, hash string, window time.Duration) (releases.ReadContext, error) {
	r.correlations = append(r.correlations, RequestCorrelation(ctx))
	observeDelay(ctx, r.initialDelay)
	return r.atomicRegistry.AcquireSnapshot(ctx, hash, window)
}

func (r *observedRegistry) Lookup(ctx context.Context, hash string) (releases.Snapshot, error) {
	r.correlations = append(r.correlations, RequestCorrelation(ctx))
	observeDelay(ctx, r.finalDelay)
	return r.atomicRegistry.Lookup(ctx, hash)
}

// Actual synchronous HTTP stages with distinct delays identify where a request
// waited. Existing transport tests own response/conditional/range/ACL behavior.
func TestSlowFlowSeparatesInitialBackendAndFinalCheckWithTrustedCorrelation(t *testing.T) {
	var logs bytes.Buffer
	previous := flowLog
	flowLog = slog.New(slog.NewJSONHandler(&logs, nil))
	defer func() { flowLog = previous }()
	for _, phase := range []string{"initial", "backend", "final", "fast"} {
		t.Run(phase, func(t *testing.T) {
			_, base, sets := setup(t)
			registry := &observedRegistry{atomicRegistry: &atomicRegistry{registry: base}}
			manager, err := New(registry, time.Minute, time.Second)
			if err != nil {
				t.Fatal(err)
			}
			backends := adapters(sets[0], nil)
			tile := backends["tiles"]
			tile.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if phase == "backend" {
					observeDelay(r.Context(), 125*time.Millisecond)
				}
				_, _ = w.Write([]byte("PRIVATE-body-geometry"))
			})
			backends["tiles"] = tile
			if err = manager.Warm(context.Background(), sets[0].SHA256, backends); err != nil {
				t.Fatal(err)
			}
			registry.correlations = nil
			if phase == "initial" {
				registry.initialDelay = 125 * time.Millisecond
			}
			if phase == "final" {
				registry.finalDelay = 125 * time.Millisecond
			}
			logs.Reset()
			handler, _ := manager.Handler("/")
			request := httptest.NewRequest("GET", "/v1/sets/"+sets[0].SHA256+"/tiles/PRIVATE-path?PRIVATE-query=1", nil)
			request.Header.Set("X-Request-ID", "PRIVATE-caller-correlation")
			request.Header.Set("Authorization", "PRIVATE-credential")
			response := httptest.NewRecorder()
			handler.ServeHTTP(response, request)
			id := response.Header().Get("X-Request-ID")
			if response.Code != 200 || response.Body.String() != "PRIVATE-body-geometry" || len(id) != 32 {
				t.Fatal("response contract changed", response)
			}
			if len(registry.correlations) != 2 || registry.correlations[0] != id || registry.correlations[1] != id {
				t.Fatal("initial/final correlation disconnected", registry.correlations, id)
			}
			if phase == "fast" {
				if logs.Len() != 0 {
					t.Fatal("fast success emitted detailed records", logs.String())
				}
				return
			}
			allowed := map[string]bool{}
			for _, key := range []string{"time", "level", "msg", "operation", "stage", "request_id", "duration_seconds", "error_kind", "context_state", "preflight_queue_seconds", "initial_snapshot_seconds", "eligibility_seconds", "lease_queue_seconds", "selected_check_seconds", "complete_seconds", "lease_lock_seconds", "validation_seconds", "backend_seconds", "final_admission_seconds", "projection_seconds", "response_seconds"} {
				allowed[key] = true
			}
			found := false
			for _, line := range strings.Split(strings.TrimSpace(logs.String()), "\n") {
				var row map[string]any
				if json.Unmarshal([]byte(line), &row) != nil {
					t.Fatal(line)
				}
				for key := range row {
					if !allowed[key] {
						t.Fatal("unreviewed field", key)
					}
				}
				if row["request_id"] != id || row["error_kind"] != "slow_operation" || row["context_state"] != "active" {
					t.Fatal("uncorrelated diagnosis", row)
				}
				field := map[string]string{"initial": "initial_snapshot_seconds", "backend": "backend_seconds", "final": "final_admission_seconds"}[phase]
				if value, ok := row[field].(float64); ok && value >= .125 {
					found = true
				}
			}
			if !found || strings.Contains(logs.String(), "PRIVATE") || strings.Contains(logs.String(), sets[0].SHA256) {
				t.Fatal("missing phase or private data", logs.String())
			}
		})
	}
}

func TestFlowFailureKeepsFiniteCauseAndNoRawError(t *testing.T) {
	var logs bytes.Buffer
	previous := flowLog
	flowLog = slog.New(slog.NewJSONHandler(&logs, nil))
	defer func() { flowLog = previous }()
	for _, cause := range []error{ErrBusy, ErrReload, ErrUnavailable} {
		logs.Reset()
		observation := newFlowObservation("release_acquire")
		observation.next(3)
		observation.finish(context.Background(), cause)
		var row map[string]any
		if json.Unmarshal(logs.Bytes(), &row) != nil || row["stage"] != "lease_queue" || len(row["request_id"].(string)) != 32 {
			t.Fatal(logs.String())
		}
		want := "admission_unavailable"
		if cause == ErrBusy {
			want = "bounded_capacity_unavailable"
		}
		if cause == ErrReload {
			want = "release_reload_required"
		}
		if row["error_kind"] != want {
			t.Fatal("incorrect finite cause", row)
		}
	}
}
