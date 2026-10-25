package releasepool

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/releases"
)

type readinessRegistry struct {
	Registry
	fault string
	late  atomic.Bool
}

func (r *readinessRegistry) Lookup(ctx context.Context, hash string) (releases.Snapshot, error) {
	if r.late.Load() && r.fault == "lookup_outage" {
		return releases.Snapshot{}, errors.New("private-readiness-canary")
	}
	return r.Registry.Lookup(ctx, hash)
}

func (r *readinessRegistry) Current(ctx context.Context) (releases.Snapshot, error) {
	if r.late.Load() && r.fault == "publication_outage" {
		return releases.Snapshot{}, errors.New("private-readiness-canary")
	}
	return r.Registry.Current(ctx)
}

// Reuses the existing whole-set authority/backend fixture. These faults occur
// after Warm; a successful initial probe cannot prove current readiness.
func TestContextReadinessChecksEveryBackendAndAdmission(t *testing.T) {
	for _, fault := range []string{"none", "graph", "tiles", "search", "revoked", "readmitted", "switched", "invalid_current", "lookup_outage", "publication_outage"} {
		t.Run(fault, func(t *testing.T) {
			m, reg, ss := setup(t)
			authority := &readinessRegistry{Registry: reg, fault: fault}
			m.registry = authority
			var logs bytes.Buffer
			previous := transportLog
			transportLog = slog.New(slog.NewJSONHandler(&logs, nil))
			defer func() { transportLog = previous }()
			var serving atomic.Bool
			var calls []string
			var correlations []string
			b := adapters(ss[0], nil)
			for _, service := range []string{"graph", "tiles", "search"} {
				backend := b[service]
				backend.Probe = func(ctx context.Context) error {
					if !serving.Load() {
						return ctx.Err()
					}
					calls = append(calls, service)
					correlations = append(correlations, RequestCorrelation(ctx))
					if fault == service {
						return errors.New("private-readiness-canary")
					}
					if service == "search" {
						authority.late.Store(true)
						switch fault {
						case "revoked", "readmitted", "invalid_current":
							reg.mu.Lock()
							if fault == "revoked" {
								reg.denied[ss[0].SHA256] = true
							} else if fault == "readmitted" {
								s := reg.all[ss[0].SHA256]
								s.Revision++
								reg.all[ss[0].SHA256] = s
							} else {
								reg.current.Manifest.Name = "private-readiness-canary"
							}
							reg.mu.Unlock()
						case "switched":
							reg.publish(ss[1].SHA256)
						}
					}
					return ctx.Err()
				}
				b[service] = backend
			}
			if err := m.Warm(context.Background(), ss[0].SHA256, b); err != nil {
				t.Fatal(err)
			}
			warm(t, m, ss[1])
			serving.Store(true)
			h, _ := m.Handler("/maps-service/")
			req := httptest.NewRequest("GET", "/maps-service/v1/context", nil)
			req.Header.Set("X-Request-ID", "private-readiness-canary")
			w := httptest.NewRecorder()
			h.ServeHTTP(w, req)
			for _, id := range correlations {
				if len(id) != 32 || id != w.Header().Get("X-Request-ID") || id == "private-readiness-canary" {
					t.Fatal("backend probe correlation lost", id)
				}
			}
			wantCalls := "graph,tiles,search"
			if fault == "graph" {
				wantCalls = "graph"
			} else if fault == "tiles" {
				wantCalls = "graph,tiles"
			}
			if strings.Join(calls, ",") != wantCalls {
				t.Fatalf("readiness probes = %v, want %s", calls, wantCalls)
			}
			if w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("Content-Type") != "application/json" {
				t.Fatal("context transport changed", w.Header())
			}
			if fault == "none" {
				var body struct {
					Contract int
					Release  string
					Services map[string]string
				}
				if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &body) != nil || body.Contract != 1 || body.Release != ss[0].SHA256 || len(body.Services) != 3 || logs.Len() != 0 {
					t.Fatal("ready context", w.Code, w.Body.String(), logs.String())
				}
				for _, service := range []string{"graph", "tiles", "search"} {
					if body.Services[service] != "/maps-service/v1/sets/"+ss[0].SHA256+"/"+service+"/" {
						t.Fatal("mixed context", body)
					}
				}
			} else {
				var body map[string]string
				if w.Code != 503 || json.Unmarshal(w.Body.Bytes(), &body) != nil || body["code"] != "RELEASE_UNAVAILABLE" || strings.Contains(w.Body.String(), ss[0].SHA256) || strings.Contains(w.Body.String(), ss[1].SHA256) {
					t.Fatal("unready context escaped or fell back", w.Code, w.Body.String())
				}
				var row map[string]any
				if json.Unmarshal(bytes.TrimSpace(logs.Bytes()), &row) != nil || row["operation"] != "release_transport" || row["request_id"] != w.Header().Get("X-Request-ID") || len(w.Header().Get("X-Request-ID")) != 32 || row["duration_seconds"].(float64) < 0 {
					t.Fatal("missing safe correlated readiness diagnostic", logs.String())
				}
				stage, cause := "readiness_admission", "admission_unavailable"
				switch fault {
				case "graph", "tiles", "search":
					stage, cause = "readiness_"+fault, "backend_unavailable"
				case "switched", "invalid_current":
					stage, cause = "readiness_publication", "publication_changed"
				case "publication_outage":
					stage, cause = "readiness_publication", "publication_unavailable"
				}
				if row["stage"] != stage || row["error_kind"] != cause || strings.Contains(logs.String(), "private-readiness-canary") || strings.Contains(logs.String(), ss[0].SHA256) {
					t.Fatal("unsafe or incorrect readiness diagnostic", logs.String())
				}
			}
			m.mu.Lock()
			inflight := m.sets[ss[0].SHA256].inflight
			m.mu.Unlock()
			if inflight != 0 {
				t.Fatal("context chain leaked", inflight)
			}
		})
	}
}

// A cancellation cannot detach an executing readiness callback from retirement.
// The barrier also proves probes do not hold the manager lock across native I/O.
func TestContextReadinessCancellationAndDrain(t *testing.T) {
	m, reg, ss := setup(t)
	var serving atomic.Bool
	var offset atomic.Int64
	m.clock = func() time.Time { return time.Now().Add(time.Duration(offset.Load())) }
	started, finish, done := make(chan struct{}), make(chan struct{}), make(chan struct{})
	b := adapters(ss[0], nil)
	v := b["graph"]
	v.Probe = func(ctx context.Context) error {
		if serving.Load() {
			close(started)
			<-finish
		}
		return ctx.Err()
	}
	b["graph"] = v
	if err := m.Warm(context.Background(), ss[0].SHA256, b); err != nil {
		t.Fatal(err)
	}
	warm(t, m, ss[1])
	serving.Store(true)
	h, _ := m.Handler("/")
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	w := httptest.NewRecorder()
	go func() {
		defer close(done)
		h.ServeHTTP(w, httptest.NewRequest("GET", "/v1/context", nil).WithContext(ctx))
	}()
	select {
	case <-started:
	case <-time.After(time.Second):
		close(finish)
		<-done
		t.Fatal("readiness probe was never invoked")
	}
	cancel()
	reg.publish(ss[1].SHA256)
	fresh := get(t, h, "/v1/context")
	if fresh.Code != 200 || !strings.Contains(fresh.Body.String(), ss[1].SHA256) {
		t.Error("blocked readiness held manager lock or mixed current context", fresh)
	}
	offset.Store(int64(2 * time.Minute))
	if err := m.Retire(context.Background(), ss[0].SHA256); err != ErrBusy {
		t.Error("executing readiness no longer counted during drain", err)
	}
	close(finish)
	<-done
	if w.Code != http.StatusServiceUnavailable || strings.Contains(w.Body.String(), ss[0].SHA256) {
		t.Fatal("cancelled context projected", w)
	}
	if err := m.Retire(context.Background(), ss[0].SHA256); err != nil {
		t.Fatal("finished readiness still blocks retirement", err)
	}
}

func TestContextReadinessUsesChainDeadline(t *testing.T) {
	m, _, ss := setup(t)
	var serving atomic.Bool
	b := adapters(ss[0], nil)
	v := b["search"]
	v.Probe = func(ctx context.Context) error {
		if serving.Load() {
			<-ctx.Done()
		}
		return nil // Even a faulty successful callback cannot override cancellation.
	}
	b["search"] = v
	if err := m.Warm(context.Background(), ss[0].SHA256, b); err != nil {
		t.Fatal(err)
	}
	m.requestLimit = 25 * time.Millisecond
	serving.Store(true)
	h, _ := m.Handler("/")
	at := time.Now()
	w := get(t, h, "/v1/context")
	if w.Code != 503 || time.Since(at) > time.Second || strings.Contains(w.Body.String(), ss[0].SHA256) {
		t.Fatal("readiness exceeded chain deadline or projected cancelled success", w)
	}
}
