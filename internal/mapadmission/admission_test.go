package mapadmission

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type principal struct {
	issuer, subject string
	expires         time.Time
}

func (p principal) Authority() (string, string, bool, time.Time) {
	return p.issuer, p.subject, false, p.expires
}

// socketClient stands in for the gateway's trusted client key in unit tests.
func socketClient(r *http.Request) (string, error) {
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	return host, err
}
func policyWith(buckets int) Policy {
	limiter, err := NewMemoryLimiter(time.Minute, buckets)
	if err != nil {
		panic(err)
	}
	p := Policy{ResolveConcurrency: 2, ResolveTimeout: time.Second, Budgets: map[Operation]Budget{}, Limiter: limiter, Client: socketClient}
	for _, op := range operations {
		p.Budgets[op] = Budget{Network: 100, Anonymous: 2, Scoped: 2}
	}
	return p
}
func policy() Policy { return policyWith(64) }
func ready() access.Identity {
	return principal{"urn:owned-maps", "private-actor-A", time.Now().Add(time.Hour)}
}
func serve(t *testing.T, h http.Handler, target, ip string) *httptest.ResponseRecorder {
	t.Helper()
	r := httptest.NewRequest("POST", target, strings.NewReader(`{"private":"COORDINATE_CANARY"}`))
	r.RemoteAddr = ip
	r.Header.Set("X-Actor", "forged-B")
	r.Header.Set("X-Forwarded-For", "198.51.100.2")
	r.Header.Set("Authorization", "Bearer TOKEN_CANARY")
	if strings.HasSuffix(r.URL.Path, "/export") {
		r.Method = "GET"
	}
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	return w
}
func TestOperationBudgetsAndCanonicalAliases(t *testing.T) {
	var entered atomic.Int64
	next := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { entered.Add(1); w.WriteHeader(204) })
	h, e := New(next, policy(), func(context.Context, *http.Request, Operation) (access.Identity, error) { return ready(), nil })
	if e != nil {
		t.Fatal(e)
	}
	paths := []string{"/api/v1/routes/directions", "/api/v1/routes/matrix", "/api/v1/routes/match", "/api/v1/routes/isochrones", "/api/v1/routes/optimise", "/api/v1/routes/elevation", "/api/v1/resources/00000000-0000-4000-8000-000000000001/export"}
	for _, target := range paths {
		for i := 0; i < 3; i++ {
			w := serve(t, h, target, "192.0.2.1:1111")
			want := 204
			if i == 2 {
				want = 429
			}
			if w.Code != want {
				t.Fatalf("%s %d: %d", target, i, w.Code)
			}
			if i == 2 && w.Header().Get("Retry-After") == "" {
				t.Fatal("missing recovery interval")
			}
		}
	}
	if w := serve(t, h, "/api/v1/routes/calculate", "192.0.2.9:9999"); w.Code != 429 {
		t.Fatal("route alias/IP reset scoped budget", w.Code)
	}
	if w := serve(t, h, "/api/v1/areas/00000000-0000-4000-8000-000000000002/export", "192.0.2.9:9999"); w.Code != 429 {
		t.Fatal("export path/resource reset operation budget", w.Code)
	}
	if entered.Load() != 14 {
		t.Fatal("refused operations reached work", entered.Load())
	}
}
func TestAnonymousAndVerifiedNamespaceIsolation(t *testing.T) {
	var identity access.Identity
	h, e := New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }), policy(), func(context.Context, *http.Request, Operation) (access.Identity, error) { return identity, nil })
	if e != nil {
		t.Fatal(e)
	}
	for i := 0; i < 3; i++ {
		w := serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:1234")
		want := 204
		if i == 2 {
			want = 429
		}
		if w.Code != want {
			t.Fatal("anonymous budget", i, w.Code)
		}
	}
	for _, p := range []principal{{"urn:owned-maps", "A", time.Now().Add(time.Hour)}, {"urn:owned-maps", "B", time.Now().Add(time.Hour)}, {"urn:other-maps", "A", time.Now().Add(time.Hour)}} {
		identity = p
		for i := 0; i < 3; i++ {
			w := serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:5678")
			want := 204
			if i == 2 {
				want = 429
			}
			if w.Code != want {
				t.Fatal("scoped namespace budget", i, w.Code)
			}
		}
	}
}
func TestMalformedPathsQueriesAndMethodsRefuseBeforeResolver(t *testing.T) {
	var resolved atomic.Int64
	h, e := New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }), policy(), func(context.Context, *http.Request, Operation) (access.Identity, error) {
		resolved.Add(1)
		return ready(), nil
	})
	if e != nil {
		t.Fatal(e)
	}
	for _, target := range []string{"/api/v1/routes/%6datrix", "/api/v1/routes//matrix", "/api/v1/routes/matrix/", "/api/v1/routes/unused/../matrix", "/api/v1/routes/matrix?role=admin", "/api/v1/routes/matrix?b=2&a=1", "/api/v1/routes/matrix?"} {
		w := serve(t, h, target, "192.0.2.1:1")
		if w.Code != 400 {
			t.Fatal("noncanonical heavy work accepted", target, w.Code)
		}
	}
	r := httptest.NewRequest("GET", "/api/v1/routes/matrix", nil)
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 405 || resolved.Load() != 0 {
		t.Fatal("invalid request reached principal lookup", w.Code, resolved.Load())
	}
}
type limitedAfter int

func (limitedAfter) Error() string            { return "TOKEN_CANARY admission exceeded" }
func (limitedAfter) Unwrap() error            { return access.ErrOverloaded }
func (l limitedAfter) RetryAfterSeconds() int { return int(l) }

// An actor whose identity admission is spent is refused like a spent budget (429 with the identity layer's
// Retry-After), never as an unavailable authority, and is not logged as a dependency failure.
func TestUnavailableExpiredAndDeniedPrincipalsNeverFallBack(t *testing.T) {
	for _, tc := range []struct {
		p      access.Identity
		err    error
		status int
		retry  string
	}{{nil, errors.New("TOKEN_CANARY private metadata"), 503, ""}, {nil, access.ErrDenied, 403, ""}, {nil, access.ErrUnauthenticated, 401, ""}, {principal{"issuer", "A", time.Now().Add(-time.Second)}, nil, 401, ""}, {principal{"", "A", time.Now().Add(time.Hour)}, nil, 401, ""}, {principal{"issuer\x00collision", "A", time.Now().Add(time.Hour)}, nil, 401, ""},
		{nil, access.ErrOverloaded, 429, "1"}, {nil, limitedAfter(37), 429, "37"}} {
		var entered int
		var logs bytes.Buffer
		h, e := New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { entered++ }), policy(), func(context.Context, *http.Request, Operation) (access.Identity, error) { return tc.p, tc.err })
		if e != nil {
			t.Fatal(e)
		}
		telemetry := httpapi.NewTelemetry("routing", &logs)
		w := serve(t, telemetry.Wrap(h), "/api/v1/routes/matrix", "192.0.2.1:1")
		if w.Code != tc.status || entered != 0 {
			t.Fatal("authority failure reached work", w.Code, entered)
		}
		if tc.retry != "" && (w.Header().Get("Retry-After") != tc.retry || !strings.Contains(w.Body.String(), `"code":"RATE_LIMITED"`)) {
			t.Fatal("spent identity admission not answered as a spent budget", w.Header().Get("Retry-After"), w.Body.String())
		}
		all := logs.String() + w.Body.String() + telemetry.MetricsText()
		for _, private := range []string{"TOKEN_CANARY", "COORDINATE_CANARY", "private-actor-A", "private metadata", "issuer\x00collision"} {
			if strings.Contains(all, private) {
				t.Fatal("private diagnostic content escaped")
			}
		}
		found := false
		for _, line := range strings.Split(strings.TrimSpace(logs.String()), "\n") {
			var row map[string]any
			if json.Unmarshal([]byte(line), &row) != nil {
				t.Fatal("unstructured log")
			}
			if row["event"] == "dependency_failure" {
				found = true
				if row["operation"] != "heavy_admission" || row["stage"] != "principal_resolve" || row["request_id"] != w.Header().Get("X-Request-ID") || row["duration_seconds"].(float64) < 0 {
					t.Fatal("missing safe diagnostic context")
				}
			}
		}
		if found != (tc.retry == "") {
			t.Fatal("dependency_failure diagnostic must accompany exactly the dependency failures", found, tc.status)
		}
	}
}
func TestResolverDeadlineAndCapacityRecoveryWithActualHTTP(t *testing.T) {
	p := policy()
	p.ResolveConcurrency = 1
	p.ResolveTimeout = 40 * time.Millisecond
	started := make(chan struct{}, 1)
	finishCleanup := make(chan struct{})
	var cleanup sync.Once
	var slow atomic.Bool
	slow.Store(true)
	h, e := New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }), p, func(ctx context.Context, r *http.Request, op Operation) (access.Identity, error) {
		if slow.Load() {
			select {
			case started <- struct{}{}:
			default:
			}
			<-ctx.Done()
			<-finishCleanup // Cancellation cannot release a still-running resolver.
			return nil, ctx.Err()
		}
		return ready(), nil
	})
	if e != nil {
		t.Fatal(e)
	}
	server := httptest.NewServer(h)
	defer func() { cleanup.Do(func() { close(finishCleanup) }); server.Close() }()
	client := server.Client()
	client.Timeout = time.Second
	status := make(chan int, 1)
	go func() {
		res, err := client.Post(server.URL+"/api/v1/routes/matrix", "application/json", strings.NewReader("{}"))
		if err != nil {
			status <- 0
			return
		}
		defer res.Body.Close()
		status <- res.StatusCode
	}()
	select {
	case <-started:
	case <-time.After(time.Second):
		t.Fatal("resolver did not start")
	}
	res, e := client.Post(server.URL+"/api/v1/routes/match", "application/json", strings.NewReader("{}"))
	if e != nil {
		t.Fatal(e)
	}
	_, _ = io.Copy(io.Discard, res.Body)
	res.Body.Close()
	if res.StatusCode != 429 {
		t.Fatal("resolver queue was not bounded", res.StatusCode)
	}
	cleanup.Do(func() { close(finishCleanup) })
	if code := <-status; code != 503 {
		t.Fatal("deadline fallback", code)
	}
	slow.Store(false)
	res, e = client.Post(server.URL+"/api/v1/routes/match", "application/json", strings.NewReader("{}"))
	if e != nil {
		t.Fatal(e)
	}
	res.Body.Close()
	if res.StatusCode != 204 {
		t.Fatal("resolver did not recover", res.StatusCode)
	}
}

func TestResolverSlotIsReleasedBeforeEngineWork(t *testing.T) {
	p := policy()
	p.ResolveConcurrency = 1
	engineStarted, releaseEngine := make(chan struct{}), make(chan struct{})
	h, e := New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if strings.HasSuffix(r.URL.Path, "/matrix") {
			close(engineStarted)
			<-releaseEngine
		}
		w.WriteHeader(204)
	}), p, func(context.Context, *http.Request, Operation) (access.Identity, error) { return ready(), nil })
	if e != nil {
		t.Fatal(e)
	}
	server := httptest.NewServer(h)
	defer func() { close(releaseEngine); server.Close() }()
	client := server.Client()
	client.Timeout = 2 * time.Second
	done := make(chan int, 1)
	go func() {
		r, e := client.Post(server.URL+"/api/v1/routes/matrix", "application/json", strings.NewReader("{}"))
		if e != nil {
			done <- 0
			return
		}
		r.Body.Close()
		done <- r.StatusCode
	}()
	select {
	case <-engineStarted:
	case <-time.After(time.Second):
		t.Fatal("engine did not start")
	}
	r, e := client.Post(server.URL+"/api/v1/routes/match", "application/json", strings.NewReader("{}"))
	if e != nil {
		t.Fatal(e)
	}
	r.Body.Close()
	if r.StatusCode != 204 {
		t.Fatal("engine work retained resolver capacity", r.StatusCode)
	}
}

func TestNetworkAndClientCardinalityBoundsPrecedeWork(t *testing.T) {
	p := policyWith(2)
	p.Budgets[Matrix] = Budget{Network: 1, Anonymous: 1, Scoped: 1}
	var resolved atomic.Int64
	h, e := New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }), p, func(context.Context, *http.Request, Operation) (access.Identity, error) {
		resolved.Add(1)
		return ready(), nil
	})
	if e != nil {
		t.Fatal(e)
	}
	if serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:1").Code != 204 || serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:2").Code != 429 || resolved.Load() != 1 {
		t.Fatal("network quota reached identity lookup")
	}
	var actor access.Identity = ready()
	p = policyWith(2)
	h, e = New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }), p, func(context.Context, *http.Request, Operation) (access.Identity, error) { return actor, nil })
	if e != nil {
		t.Fatal(e)
	}
	p.Budgets[Matrix] = Budget{Network: 1000, Anonymous: 1000, Scoped: 1000}
	if serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:1").Code != 204 {
		t.Fatal("first actor refused")
	}
	actor = principal{"urn:owned-maps", "B", time.Now().Add(time.Hour)}
	if serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:1").Code != 429 {
		t.Fatal("principal map exceeded cardinality cap")
	}
	actor = ready()
	if serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:1").Code != 204 || serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:1").Code != 429 {
		t.Fatal("capacity eviction or caller policy mutation reset the actor budget")
	}
}
func TestInvalidConfigurationAndPublicIndependence(t *testing.T) {
	for _, mutate := range []func(*Policy){func(p *Policy) { delete(p.Budgets, Route) }, func(p *Policy) { p.ResolveConcurrency = 0 }, func(p *Policy) { p.ResolveTimeout = 4 * time.Second }, func(p *Policy) { p.Limiter = nil }, func(p *Policy) { p.Client = nil }, func(p *Policy) { p.Budgets[Matrix] = Budget{Network: 1, Anonymous: 2, Scoped: 1} }} {
		p := policy()
		mutate(&p)
		if _, e := New(http.NotFoundHandler(), p, func(context.Context, *http.Request, Operation) (access.Identity, error) { return nil, nil }); e == nil {
			t.Fatal("invalid policy accepted")
		}
	}
	if _, e := New(http.NotFoundHandler(), policy(), nil); e == nil {
		t.Fatal("missing actual resolver accepted")
	}
	h, e := New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }), policy(), func(context.Context, *http.Request, Operation) (access.Identity, error) {
		t.Fatal("public path consulted identity")
		return nil, nil
	})
	if e != nil {
		t.Fatal(e)
	}
	for _, target := range []string{"/healthz", "/api/v1/routes/capabilities", "/tiles/0/0/0.mvt"} {
		w := serve(t, h, target, "192.0.2.1:1")
		if w.Code != 204 {
			t.Fatal("public availability coupled to heavy admission")
		}
	}
}

func TestEditorFamilyRequiresVerifiedActorAndSharesScopedBudget(t *testing.T) {
	var identity access.Identity
	var entered atomic.Int64
	h, e := New(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { entered.Add(1); w.WriteHeader(204) }), policy(), func(context.Context, *http.Request, Operation) (access.Identity, error) { return identity, nil })
	if e != nil {
		t.Fatal(e)
	}
	for _, name := range []string{"calculate", "directions", "matrix", "match", "isochrones", "optimise", "elevation"} {
		if w := serve(t, h, EditorPrefix+name, "192.0.2.1:1"); w.Code != 401 {
			t.Fatal("anonymous editor operation admitted", name, w.Code)
		}
	}
	for _, target := range []string{EditorPrefix + "unknown", EditorPrefix + "../routes/matrix", "/api/v1/editor-routes", EditorPrefix} {
		if w := serve(t, h, target, "192.0.2.1:1"); w.Code != 204 && w.Code != 400 {
			t.Fatal("unexpected editor classification", target, w.Code)
		}
	}
	// Unknown operation, the bare prefix and the bare family pass through to the
	// mux (which 404s them); the dot-segment path is refused as noncanonical.
	if entered.Load() != 3 {
		t.Fatal("refused editor operations reached work", entered.Load())
	}
	identity = ready()
	entered.Store(0)
	for i, target := range []string{EditorPrefix + "matrix", "/api/v1/routes/matrix", EditorPrefix + "matrix"} {
		want := 204
		if i == 2 {
			want = 429
		}
		if w := serve(t, h, target, "192.0.2.2:1"); w.Code != want {
			t.Fatal("editor and route families must share one scoped budget", target, w.Code)
		}
	}
}

type failingLimiter struct{ calls atomic.Int64 }

func (f *failingLimiter) Admit(context.Context, string, int) (int, error) {
	f.calls.Add(1)
	return 0, errors.New("owned limiter unavailable")
}

type recordingLimiter struct {
	mu    sync.Mutex
	names []string
}

func (r *recordingLimiter) Admit(_ context.Context, name string, _ int) (int, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.names = append(r.names, name)
	return 0, nil
}

func TestClientAndLimiterFailuresRefuseWithoutWorkOrDisclosure(t *testing.T) {
	var entered atomic.Int64
	next := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { entered.Add(1); w.WriteHeader(204) })
	resolve := func(context.Context, *http.Request, Operation) (access.Identity, error) { return ready(), nil }
	p := policy()
	p.Client = func(*http.Request) (string, error) { return "", errors.New("no trusted client key") }
	h, e := New(next, p, resolve)
	if e != nil {
		t.Fatal(e)
	}
	if w := serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:1"); w.Code != 503 {
		t.Fatal("missing client key admitted", w.Code)
	}
	failing := &failingLimiter{}
	p = policy()
	p.Limiter = failing
	h, e = New(next, p, resolve)
	if e != nil {
		t.Fatal(e)
	}
	if w := serve(t, h, "/api/v1/routes/matrix", "192.0.2.1:1"); w.Code != 503 || failing.calls.Load() != 1 {
		t.Fatal("limiter failure admitted or retried", w.Code)
	}
	if entered.Load() != 0 {
		t.Fatal("refused request reached work")
	}
	recording := &recordingLimiter{}
	p = policy()
	p.Limiter = recording
	h, e = New(next, p, resolve)
	if e != nil {
		t.Fatal(e)
	}
	serve(t, h, "/api/v1/routes/matrix", "192.0.2.77:1")
	if len(recording.names) != 2 || !strings.HasPrefix(recording.names[0], "network:matrix:") || !strings.HasPrefix(recording.names[1], "scoped:matrix:") {
		t.Fatal("unexpected admission buckets", recording.names)
	}
	for _, name := range recording.names {
		if strings.Contains(name, "192.0.2.77") || strings.Contains(name, "private-actor-A") || strings.Contains(name, "urn:owned-maps") {
			t.Fatal("bucket name carries a raw client or actor value")
		}
	}
}
