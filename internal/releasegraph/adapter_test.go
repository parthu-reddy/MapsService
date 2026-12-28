package releasegraph

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"log/slog"
	"math"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/routinggraph"
)

func hash(value string) string {
	sum := sha256.Sum256([]byte(value))
	return hex.EncodeToString(sum[:])
}

func release(value string) string { return "sha256:" + hash(value) }

func fixture(t *testing.T) (Config, *atomic.Int32) {
	t.Helper()
	c := Context{GraphRelease: release("graph"), ProfileRelease: release("profile"), CoverageSnapshot: release("coverage"), ProfileGate: release("gate")}
	payloads, err := DescriptorPayloads(c)
	if err != nil {
		t.Fatal(err)
	}
	m := releases.Manifest{Version: 1, Name: "graph_fixture", Components: map[string]releases.Ref{}, SkewEvidenceSHA256: hash("skew")}
	for _, kind := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
		m.Components[kind] = releases.Ref{Release: "fixture_" + kind, SHA256: hash(kind)}
	}
	requires := map[string][]string{"profiles": {}, "graph": {"map_source", "profiles", "coverage"}, "bindings": {"graph", "profiles", "metadata"}, "controls": {"graph", "profiles", "bindings"}}
	descriptors := map[string][]byte{}
	for _, kind := range []string{"profiles", "graph", "bindings", "controls"} {
		a := releases.Artifact{Version: 1, Kind: kind, Release: m.Components[kind].Release, PayloadSHA256: digest.Hex(payloads[kind]), Requires: map[string]releases.Ref{}}
		for _, dependency := range requires[kind] {
			a.Requires[dependency] = m.Components[dependency]
		}
		raw, err := json.Marshal(a)
		if err != nil {
			t.Fatal(err)
		}
		descriptors[kind] = raw
		ref := m.Components[kind]
		ref.SHA256 = digest.Hex(raw)
		m.Components[kind] = ref
	}
	var probes atomic.Int32
	handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/routes/capabilities" {
			_ = json.NewEncoder(w).Encode(map[string]any{"scope": "inactive_synthetic_validated_profiles", "graph_release": c.GraphRelease, "coverage_snapshot": c.CoverageSnapshot, "profile_gate": c.ProfileGate, "production_admitted": false, "access_policy": "source_guarded_private_denial_destination_endpoints_only", "eta_model": "static_model", "live_traffic": false, "departure_time": false, "ferry_exclusion": true, "truck_dimensions": []string{"height_m", "width_m", "length_m", "weight_kg"}, "modes": []map[string]any{{"profile": "car", "available": true}, {"profile": "truck", "available": true}, {"profile": "bicycle", "available": true}, {"profile": "pedestrian", "available": true}, {"profile": "motorcycle", "available": false}, {"profile": "transit", "available": false}}})
			return
		}
		if r.URL.Path == "/api/v1/routes/directions" && r.Method == http.MethodPost {
			_, _ = w.Write([]byte(`{"route":"fixture"}`))
			return
		}
		http.NotFound(w, r)
	})
	return Config{Manifest: m, Descriptors: descriptors, Context: c, Handler: handler, Probe: func(context.Context) (routinggraph.Proof, error) {
		probes.Add(1)
		return routinggraph.Proof{GraphRelease: c.GraphRelease, ProfileRelease: c.ProfileRelease, Status: "candidate_ready", CanaryMetres: 500}, nil
	}}, &probes
}

func TestDescriptorPayloadsRejectsUnpinnedContextAndReturnsCopies(t *testing.T) {
	if payloads, err := DescriptorPayloads(Context{}); err == nil || payloads != nil {
		t.Fatal("unbound context produced artifact payloads")
	}
	c, _ := fixture(t)
	first, err := DescriptorPayloads(c.Context)
	if err != nil {
		t.Fatal(err)
	}
	second, err := DescriptorPayloads(c.Context)
	if err != nil || len(first) != len(kinds) || len(second) != len(kinds) {
		t.Fatal(err)
	}
	first["graph"][0] ^= 1
	if string(first["graph"]) == string(second["graph"]) {
		t.Fatal("caller mutation changed a later artifact payload")
	}
}

func TestAdapterBindsCurrentGraphCapabilitiesAndExactDescriptors(t *testing.T) {
	c, probes := fixture(t)
	a, err := New(context.Background(), c)
	if err != nil || probes.Load() != 1 || a.Release() == "" {
		t.Fatal(err, probes.Load())
	}
	b := a.Backend()
	if err := b.Probe(context.Background()); err != nil || probes.Load() != 2 {
		t.Fatal(err, probes.Load())
	}
	w := httptest.NewRecorder()
	directions := httptest.NewRequest(http.MethodPost, "/directions", strings.NewReader(`{}`))
	directions.Header.Set("Content-Type", "application/json")
	b.Handler.ServeHTTP(w, directions)
	if w.Code != http.StatusOK || w.Body.String() != `{"route":"fixture"}` || probes.Load() != 3 {
		t.Fatal(w.Code, w.Body.String())
	}
	for _, path := range []string{"/api/v1/routes/directions", "/directions?private=1", "/unknown"} {
		w = httptest.NewRecorder()
		b.Handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		if w.Code != http.StatusNotFound {
			t.Fatal(path, w.Code)
		}
	}
	b.Close()
	if err := b.Probe(context.Background()); err == nil {
		t.Fatal("closed adapter remained ready")
	}
}

func TestAdapterRejectsDescriptorAndLiveCapabilityMismatches(t *testing.T) {
	for _, mutate := range []func(*Config){
		func(c *Config) { c.Descriptors["graph"] = append(c.Descriptors["graph"], ' ') },
		func(c *Config) { c.Context.ProfileGate = release("other-gate") },
		func(c *Config) {
			c.Probe = func(context.Context) (routinggraph.Proof, error) {
				return routinggraph.Proof{}, context.DeadlineExceeded
			}
		},
		func(c *Config) { c.Handler = http.NotFoundHandler() },
	} {
		c, _ := fixture(t)
		mutate(&c)
		if a, err := New(context.Background(), c); a != nil || err == nil {
			t.Fatal("invalid graph adapter admitted", err)
		}
	}
}

// A consistently re-authored descriptor must not substitute for the pool's
// typed live identity. The fixture proof deliberately retains its original pin.
func TestAdapterRejectsReauthoredProfileAndLaterNativeProofDrift(t *testing.T) {
	c, _ := fixture(t)
	c.Context.ProfileRelease = release("unrelated-live-profile")
	payloads, err := DescriptorPayloads(c.Context)
	if err != nil {
		t.Fatal(err)
	}
	for _, kind := range []string{"profiles", "graph", "bindings", "controls"} {
		artifact, err := releases.DecodeArtifact(c.Descriptors[kind])
		if err != nil {
			t.Fatal(err)
		}
		artifact.PayloadSHA256 = digest.Hex(payloads[kind])
		for dependency := range artifact.Requires {
			artifact.Requires[dependency] = c.Manifest.Components[dependency]
		}
		raw, _ := json.Marshal(artifact)
		c.Descriptors[kind] = raw
		ref := c.Manifest.Components[kind]
		ref.SHA256 = digest.Hex(raw)
		c.Manifest.Components[kind] = ref
	}
	if a, err := New(context.Background(), c); err == nil || a != nil {
		t.Fatal("re-authored unrelated profile admitted")
	}
	for _, row := range []struct {
		name   string
		mutate func(*routinggraph.Proof)
	}{
		{"graph", func(p *routinggraph.Proof) { p.GraphRelease = release("other-graph") }},
		{"smoke-profile", func(p *routinggraph.Proof) { p.ProfileRelease = release("other-profile") }},
		{"status", func(p *routinggraph.Proof) { p.Status = "unavailable" }},
		{"admission", func(p *routinggraph.Proof) { p.ProductionAdmitted = true }},
		{"zero-canary", func(p *routinggraph.Proof) { p.CanaryMetres = 0 }},
		{"nan-canary", func(p *routinggraph.Proof) { p.CanaryMetres = math.NaN() }},
		{"infinite-canary", func(p *routinggraph.Proof) { p.CanaryMetres = math.Inf(1) }},
	} {
		t.Run(row.name, func(t *testing.T) {
			c, _ := fixture(t)
			original := c.Probe
			drift := false
			c.Probe = func(ctx context.Context) (routinggraph.Proof, error) {
				p, err := original(ctx)
				if drift {
					row.mutate(&p)
				}
				return p, err
			}
			a, err := New(context.Background(), c)
			if err != nil {
				t.Fatal(err)
			}
			drift = true
			if err := a.Backend().Probe(context.Background()); err == nil {
				t.Fatal("live proof drift remained ready")
			}
			for _, target := range []string{"/capabilities", "/directions"} {
				req := httptest.NewRequest(http.MethodPost, target, strings.NewReader(`{}`))
				w := httptest.NewRecorder()
				a.Backend().Handler.ServeHTTP(w, req)
				if w.Code != 503 || w.Body.Len() != 0 || w.Header().Get("Cache-Control") != "no-store" {
					t.Fatalf("drift projected %s: %d %s", target, w.Code, w.Body.String())
				}
			}
		})
	}
}

func TestAdapterPreservesOwningValidationDuringOutageWithoutExtraProbe(t *testing.T) {
	c, probes := fixture(t)
	capabilities := c.Handler
	owner := routing.DirectionsCandidateHandler(nil, nil, nil)
	c.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/routes/capabilities" && r.Method == http.MethodGet {
			capabilities.ServeHTTP(w, r)
			return
		}
		owner.ServeHTTP(w, r)
	})
	healthy := true
	original := c.Probe
	c.Probe = func(ctx context.Context) (routinggraph.Proof, error) {
		p, err := original(ctx)
		if !healthy {
			return routinggraph.Proof{}, releasepool.ErrUnavailable
		}
		return p, err
	}
	a, err := New(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	healthy = false
	for _, row := range []struct {
		name, method, target, body, media string
		want                              int
		code                              string
	}{
		{"method", http.MethodGet, "/directions", "", "", 405, "METHOD_NOT_ALLOWED"},
		{"json", http.MethodPost, "/directions", "{", "application/json", 400, "MALFORMED_REQUEST"},
		{"media", http.MethodPost, "/directions", "{}", "text/plain", 415, "UNSUPPORTED_MEDIA_TYPE"},
		{"locations", http.MethodPost, "/directions", `{"locations":[]}`, "application/json", 400, "MALFORMED_REQUEST"},
		{"profile", http.MethodPost, "/directions", `{"locations":[{"lon":77,"lat":12},{"lon":77.1,"lat":12}],"profile":"motorcycle"}`, "application/json", 422, "CAPABILITY_UNAVAILABLE"},
		{"capabilities-method", http.MethodPost, "/capabilities", "", "", 405, "METHOD_NOT_ALLOWED"},
	} {
		t.Run(row.name, func(t *testing.T) {
			request := func(target string) *http.Request {
				r := httptest.NewRequest(row.method, target, strings.NewReader(row.body))
				r.Header.Set("Content-Type", row.media)
				return r
			}
			direct, w := httptest.NewRecorder(), httptest.NewRecorder()
			owner.ServeHTTP(direct, request("/api/v1/routes"+row.target))
			before := probes.Load()
			a.Backend().Handler.ServeHTTP(w, request(row.target))
			if w.Code != row.want || !strings.Contains(w.Body.String(), `"code":"`+row.code+`"`) || w.Code != direct.Code || w.Body.String() != direct.Body.String() || w.Header().Get("Allow") != direct.Header().Get("Allow") || w.Header().Get("Content-Type") != direct.Header().Get("Content-Type") || probes.Load() != before {
				t.Fatalf("owner response changed: got=%d %s direct=%d %s probes=%d->%d", w.Code, w.Body.String(), direct.Code, direct.Body.String(), before, probes.Load())
			}
		})
	}
}

func TestAdapterRejectsCancellationAndCloseDuringCapabilitiesAndProjection(t *testing.T) {
	for _, action := range []string{"cancel", "close"} {
		for _, stage := range []string{"constructor", "probe", "capabilities-response", "directions-response", "error-response"} {
			if action == "close" && stage == "constructor" {
				continue
			}
			t.Run(action+"/"+stage, func(t *testing.T) {
				c, _ := fixture(t)
				prior := c.Handler
				var during func()
				c.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
					if stage == "error-response" && r.URL.Path == "/api/v1/routes/directions" {
						w.WriteHeader(400)
						_, _ = w.Write([]byte("buffered-error"))
					} else {
						prior.ServeHTTP(w, r)
					}
					if during != nil {
						during()
					}
				})
				ctx, cancel := context.WithCancel(context.Background())
				defer cancel()
				if stage == "constructor" {
					during = cancel
					if a, err := New(ctx, c); a != nil || err == nil {
						t.Fatal("canceled constructor succeeded")
					}
					return
				}
				a, err := New(ctx, c)
				if err != nil {
					t.Fatal(err)
				}
				during = cancel
				if action == "close" {
					during = a.Backend().Close
				}
				if stage == "probe" {
					if err := a.Backend().Probe(ctx); err == nil {
						t.Fatal("invalidated probe succeeded")
					}
					return
				}
				target := "/directions"
				if stage == "capabilities-response" {
					target = "/capabilities"
				}
				w := httptest.NewRecorder()
				a.Backend().Handler.ServeHTTP(w, httptest.NewRequest(http.MethodPost, target, strings.NewReader(`{}`)).WithContext(ctx))
				if w.Code != 503 || w.Body.Len() != 0 {
					t.Fatalf("invalidated response leaked: %d %s", w.Code, w.Body.String())
				}
			})
		}
	}
}

func TestAdapterBoundsBufferedDataAndReadinessBeforeProjection(t *testing.T) {
	for _, row := range []struct {
		name         string
		size, status int
		want         int
	}{
		{"at-limit", releasepool.MaxResponseBytes, 200, 200},
		{"oversized", releasepool.MaxResponseBytes + 1, 200, 503},
		{"oversized-error", releasepool.MaxResponseBytes + 1, 400, 503},
		{"redirect", 1, 302, 503},
	} {
		t.Run(row.name, func(t *testing.T) {
			c, probes := fixture(t)
			prior := c.Handler
			c.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if r.URL.Path != "/api/v1/routes/directions" {
					prior.ServeHTTP(w, r)
					return
				}
				w.WriteHeader(row.status)
				_, _ = w.Write(bytes.Repeat([]byte("x"), row.size))
			})
			a, err := New(context.Background(), c)
			if err != nil {
				t.Fatal(err)
			}
			before := probes.Load()
			w := httptest.NewRecorder()
			a.Backend().Handler.ServeHTTP(w, httptest.NewRequest(http.MethodPost, "/directions", nil))
			wantBytes := 0
			if row.want == 200 {
				wantBytes = row.size
			}
			if w.Code != row.want || w.Body.Len() != wantBytes {
				t.Fatalf("got=%d bytes=%d", w.Code, w.Body.Len())
			}
			wantProbes := before
			if row.want == 200 {
				wantProbes++
			}
			if probes.Load() != wantProbes {
				t.Fatal("unexpected native work", probes.Load(), wantProbes)
			}
		})
	}
	for _, size := range []int{64 << 10, (64 << 10) + 1} {
		t.Run("capability-limit-"+strconv.Itoa(size), func(t *testing.T) {
			c, _ := fixture(t)
			prior := c.Handler
			c.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				out := httptest.NewRecorder()
				prior.ServeHTTP(out, r)
				_, _ = w.Write(out.Body.Bytes())
				_, _ = w.Write(bytes.Repeat([]byte(" "), size-out.Body.Len()))
			})
			a, err := New(context.Background(), c)
			if size == 64<<10 {
				if err != nil || a == nil {
					t.Fatal("exact readiness budget refused", err)
				}
			} else if err == nil || a != nil {
				t.Fatal("oversized readiness admitted")
			}
		})
	}
}

func TestAdapterFailureDiagnosticsAreCorrelatedAndPrivate(t *testing.T) {
	const canary = "private-native-error-token-coordinate"
	var logs bytes.Buffer
	priorLog := graphLog
	graphLog = slog.New(slog.NewJSONHandler(&logs, nil))
	defer func() { graphLog = priorLog }()
	c, _ := fixture(t)
	original := c.Probe
	down := false
	c.Probe = func(ctx context.Context) (routinggraph.Proof, error) {
		if down {
			return routinggraph.Proof{}, errors.New(canary)
		}
		return original(ctx)
	}
	a, err := New(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	down = true
	req := httptest.NewRequest(http.MethodPost, "/directions", strings.NewReader(canary))
	req.Header.Set("X-Request-ID", canary)
	req.Header.Set("Authorization", canary)
	w := httptest.NewRecorder()
	a.Backend().Handler.ServeHTTP(w, req)
	var record map[string]any
	if json.Unmarshal(bytes.TrimSpace(logs.Bytes()), &record) != nil || len(record) != 8 {
		t.Fatal("missing structured failure", logs.String())
	}
	if strings.Contains(logs.String(), canary) || record["operation"] != "release_graph" || record["stage"] != "native_proof" || record["error_kind"] != "native_unavailable" || record["request_id"] != w.Header().Get("X-Request-ID") || len(w.Header().Get("X-Request-ID")) != 32 || record["duration_seconds"].(float64) < 0 || w.Code != 503 || w.Body.Len() != 0 {
		t.Fatal("unsafe or uncorrelated failure", record, w.Code)
	}
	// The same diagnostic must retain the externally returned coordinator ID,
	// both for new-context probes and for an existing pinned service request.
	down = false
	registry := diagnosticRegistry{Revision: 1, SHA256: a.Release(), Manifest: &c.Manifest, Synthetic: true}
	manager, err := releasepool.New(registry, time.Minute, time.Second)
	if err != nil {
		t.Fatal(err)
	}
	backends := map[string]releasepool.Backend{"graph": a.Backend()}
	for service, kinds := range map[string][]string{"tiles": {"tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"}, "search": {"search", "poi"}} {
		refs := map[string]releases.Ref{}
		for _, kind := range kinds {
			refs[kind] = c.Manifest.Components[kind]
		}
		backends[service] = releasepool.Backend{Components: refs, Probe: func(ctx context.Context) error { return ctx.Err() }, Handler: http.NotFoundHandler()}
	}
	if err := manager.Warm(context.Background(), a.Release(), backends); err != nil {
		t.Fatal(err)
	}
	down = true
	public, err := manager.Handler("/")
	if err != nil {
		t.Fatal(err)
	}
	for _, target := range []string{"/v1/context", "/v1/sets/" + a.Release() + "/graph/directions"} {
		logs.Reset()
		req := httptest.NewRequest(http.MethodPost, target, nil)
		if target == "/v1/context" {
			req.Method = http.MethodGet
		}
		req.Header.Set("X-Request-ID", canary)
		w := httptest.NewRecorder()
		public.ServeHTTP(w, req)
		var got map[string]any
		if json.Unmarshal(bytes.TrimSpace(logs.Bytes()), &got) != nil || w.Code != 503 || got["request_id"] != w.Header().Get("X-Request-ID") || strings.Contains(logs.String(), canary) {
			t.Fatalf("coordinator correlation lost: %d %s id=%s", w.Code, logs.String(), w.Header().Get("X-Request-ID"))
		}
	}
}

type diagnosticRegistry releases.Snapshot

func (r diagnosticRegistry) Current(ctx context.Context) (releases.Snapshot, error) {
	return releases.Snapshot(r), ctx.Err()
}
func (r diagnosticRegistry) Lookup(ctx context.Context, hash string) (releases.Snapshot, error) {
	if hash != r.SHA256 {
		return releases.Snapshot{}, releases.ErrGate
	}
	return releases.Snapshot(r), ctx.Err()
}

// Keep a queued request behind the full public calculation plus final proof.
// Cancellation/close must prevent its handler from running or publishing bytes.
func TestQueuedOrdinaryRequestCannotOutliveCancellationOrClose(t *testing.T) {
	for _, variant := range []string{"cancel", "close"} {
		t.Run(variant, func(t *testing.T) {
			cfg, _ := fixture(t)
			owner := cfg.Handler
			entered, release := make(chan struct{}), make(chan struct{})
			var calls atomic.Int32
			cfg.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if r.URL.Path == "/api/v1/routes/directions" {
					if calls.Add(1) == 1 {
						close(entered)
						<-release
					}
				}
				owner.ServeHTTP(w, r)
			})
			a, e := New(context.Background(), cfg)
			if e != nil {
				t.Fatal(e)
			}
			backend := a.Backend()
			first := httptest.NewRecorder()
			firstDone := make(chan struct{})
			go func() {
				defer close(firstDone)
				backend.Handler.ServeHTTP(first, httptest.NewRequest("POST", "/directions", nil))
			}()
			<-entered
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			second := httptest.NewRecorder()
			secondDone := make(chan struct{})
			go func() {
				defer close(secondDone)
				backend.Handler.ServeHTTP(second, httptest.NewRequest("POST", "/directions", nil).WithContext(ctx))
			}()
			until := time.Now().Add(time.Second)
			for len(a.ordinary.admitted) != 2 && time.Now().Before(until) {
				time.Sleep(time.Millisecond)
			}
			if len(a.ordinary.admitted) != 2 {
				t.Fatal("request did not wait at ordinary boundary")
			}
			if variant == "cancel" {
				cancel()
				<-secondDone
				close(release)
			} else {
				backend.Close()
				close(release)
				<-secondDone
			}
			<-firstDone
			if second.Code != 503 || second.Body.Len() != 0 || calls.Load() != 1 {
				t.Fatal("queued stale/extra execution", second.Code, second.Body.String(), calls.Load())
			}
			if variant == "cancel" && first.Code != 200 {
				t.Fatal("independent first request changed", first.Code)
			}
			if variant == "close" && (first.Code != 503 || first.Body.Len() != 0) {
				t.Fatal("closed active response escaped", first.Code)
			}
		})
	}
}

// Distinct normal-arrival contract: a sole waiter must survive short scheduler
// jitter, while a third request is still shed without executing the handler.
func TestOrdinaryWaitersSurviveBoundedArrivalJitter(t *testing.T) {
	cfg, _ := fixture(t)
	owner := cfg.Handler
	entered, release := make(chan struct{}), make(chan struct{})
	var calls atomic.Int32
	cfg.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/routes/directions" && calls.Add(1) == 1 {
			close(entered)
			<-release
		}
		owner.ServeHTTP(w, r)
	})
	a, err := New(context.Background(), cfg)
	if err != nil {
		t.Fatal(err)
	}
	backend := a.Backend()
	outputs := make([]*httptest.ResponseRecorder, 5)
	done := make([]chan struct{}, 5)
	released := false
	for i := range outputs {
		outputs[i] = httptest.NewRecorder()
		done[i] = make(chan struct{})
	}
	defer func() {
		if !released {
			close(release)
		}
		for _, d := range done {
			<-d
		}
	}()
	for i := range outputs {
		go func(i int) {
			defer close(done[i])
			backend.Handler.ServeHTTP(outputs[i], httptest.NewRequest("POST", "/directions", nil))
		}(i)
		if i == 0 {
			<-entered
		}
	}
	until := time.Now().Add(time.Second)
	for len(a.ordinary.admitted) != 5 && time.Now().Before(until) {
		time.Sleep(time.Millisecond)
	}
	if len(a.ordinary.admitted) != 5 {
		t.Fatal("bounded four waiters missing")
	}
	sixth := httptest.NewRecorder()
	backend.Handler.ServeHTTP(sixth, httptest.NewRequest("POST", "/directions", nil))
	if sixth.Code != 429 || calls.Load() != 1 {
		t.Fatal("overflow expanded native execution", sixth.Code, calls.Load())
	}
	select {
	case <-done[1]:
		t.Fatal("sub-deadline jitter refused waiter", outputs[1].Code)
	case <-time.After(300 * time.Millisecond):
	}
	close(release)
	released = true
	for i, d := range done {
		<-d
		if outputs[i].Code != 200 {
			t.Fatal("bounded queued request lost", i, outputs[i].Code)
		}
	}
	if calls.Load() != 5 {
		t.Fatal("native operations missing or duplicated", calls.Load())
	}
}
