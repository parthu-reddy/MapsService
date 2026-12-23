package releasepool

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/releases"
)

// Independent registry fixture: three complete known sets and a controllable
// publication/admission clock. It does not assert native artifact compatibility.
type registry struct {
	mu      sync.Mutex
	current releases.Snapshot
	all     map[string]releases.Snapshot
	denied  map[string]bool
}

func (r *registry) Current(ctx context.Context) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	return copySnapshot(r.current), ctx.Err()
}
func (r *registry) Lookup(ctx context.Context, h string) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	s, ok := r.all[h]
	if !ok || r.denied[h] {
		return releases.Snapshot{}, releases.ErrGate
	}
	return copySnapshot(s), ctx.Err()
}
func (r *registry) publish(h string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	s := copySnapshot(r.all[h])
	s.Revision = r.current.Revision + 1
	r.current = s
}
func hash(s string) string { h := sha256.Sum256([]byte(s)); return hex.EncodeToString(h[:]) }
func set(name string) releases.Snapshot {
	m := releases.Manifest{Version: 1, Name: name, Components: map[string]releases.Ref{}, SkewEvidenceSHA256: hash("review")}
	for _, k := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
		m.Components[k] = releases.Ref{Release: name + "_" + k, SHA256: hash(name + "_" + k)}
	}
	b, _ := json.Marshal(m)
	return releases.Snapshot{Revision: 2, SHA256: hash(string(b)), Manifest: &m, Synthetic: true}
}
func adapters(s releases.Snapshot, closeCount *atomic.Int32) map[string]Backend {
	out := map[string]Backend{}
	for service, ks := range serviceKinds {
		refs := map[string]releases.Ref{}
		for _, k := range ks {
			refs[k] = s.Manifest.Components[k]
		}
		out[service] = Backend{Components: refs, Probe: func(ctx context.Context) error { return ctx.Err() }, Close: func() {
			if closeCount != nil {
				closeCount.Add(1)
			}
		}, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(map[string]string{"set": s.Manifest.Name, "service": service, "path": r.URL.Path})
		})}
	}
	return out
}
func setup(t *testing.T) (*Manager, *registry, []releases.Snapshot) {
	t.Helper()
	ss := []releases.Snapshot{set("blue"), set("green"), set("third")}
	r := &registry{all: map[string]releases.Snapshot{}, denied: map[string]bool{}}
	for _, s := range ss {
		r.all[s.SHA256] = s
	}
	r.publish(ss[0].SHA256)
	m, e := New(r, time.Minute, time.Second)
	if e != nil {
		t.Fatal(e)
	}
	return m, r, ss
}
func warm(t *testing.T, m *Manager, s releases.Snapshot) {
	t.Helper()
	if e := m.Warm(context.Background(), s.SHA256, adapters(s, nil)); e != nil {
		t.Fatal(e)
	}
}
func get(t *testing.T, h http.Handler, path string) *httptest.ResponseRecorder {
	t.Helper()
	w := httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
	return w
}

func TestWholeSetSwitchRetainsInflightAndOldClient(t *testing.T) {
	m, r, ss := setup(t)
	for _, s := range ss[:2] {
		warm(t, m, s)
	}
	l, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	defer l.Close()
	r.publish(ss[1].SHA256)
	h, _ := m.Handler("/maps-service/")
	ctx := get(t, h, "/maps-service/v1/context")
	if ctx.Code != 200 || !strings.Contains(ctx.Body.String(), ss[1].SHA256) {
		t.Fatal(ctx.Body.String())
	}
	for _, service := range []string{"graph", "tiles", "search"} {
		w := httptest.NewRecorder()
		l.Serve(w, httptest.NewRequest("GET", "/uncached", nil), service)
		if w.Code != 200 || !strings.Contains(w.Body.String(), `"set":"blue"`) || w.Header().Get("X-Maps-Release") != ss[0].SHA256 {
			t.Fatal(service, w.Body.String())
		}
		old := get(t, h, "/maps-service/v1/sets/"+ss[0].SHA256+"/"+service+"/uncached")
		if old.Code != 200 || !strings.Contains(old.Body.String(), `"set":"blue"`) {
			t.Fatal(old.Code, old.Body.String())
		}
	}
	if e = m.Retire(context.Background(), ss[0].SHA256); e != ErrBusy {
		t.Fatal(e)
	}
	// Caller mutations cannot change an existing chain or a future request.
	snap := l.Snapshot()
	snap.Manifest.Components["graph"] = releases.Ref{}
	if l.Snapshot().Manifest.Components["graph"] != ss[0].Manifest.Components["graph"] {
		t.Fatal("mutable snapshot")
	}
}

type durableRegistry struct {
	*registry
	remaining time.Duration
	failure   error
}

func (r *durableRegistry) Retention(ctx context.Context, hash string, window time.Duration) (time.Duration, error) {
	if ctx.Err() != nil {
		return 0, ctx.Err()
	}
	if r.failure != nil {
		return 0, r.failure
	}
	return r.remaining, nil
}

func (r *durableRegistry) WhileRetirable(ctx context.Context, h string, w time.Duration, fn func() error) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if r.failure != nil {
		return r.failure
	}
	if r.remaining < 0 || r.remaining > w {
		return ErrUnavailable
	}
	if r.remaining > 0 {
		return releases.ErrGate
	}
	return fn()
}

func (r *durableRegistry) WhileRetirableGuard(ctx context.Context, h string, w time.Duration, fn func(context.Context, func() error) error) error {
	return r.WhileRetirable(ctx, h, w, func() error { return fn(ctx, ctx.Err) })
}

func TestWarmNamesTheServiceThatRefused(t *testing.T) {
	_, r, ss := setup(t)
	for want, probe := range map[string]func(context.Context) error{
		"RELEASE_UNAVAILABLE: search probe refused":         func(context.Context) error { return errors.New("private backend text") },
		"RELEASE_UNAVAILABLE: search probe ran out of time": func(ctx context.Context) error { <-ctx.Done(); return ctx.Err() },
	} {
		m, err := New(r, time.Minute, 50*time.Millisecond)
		if err != nil {
			t.Fatal(err)
		}
		parts := adapters(ss[0], nil)
		search := parts["search"]
		search.Probe = probe
		parts["search"] = search
		if err = m.Warm(context.Background(), ss[0].SHA256, parts); err == nil || err.Error() != want || !errors.Is(err, ErrUnavailable) {
			t.Fatalf("warm failure %v, want %s", err, want)
		}
	}
}

func TestDurableRetentionReconstructsPinAndNeverExtendsExpiry(t *testing.T) {
	_, r, ss := setup(t)
	r.publish(ss[1].SHA256)
	durable := &durableRegistry{registry: r, remaining: 250 * time.Millisecond}
	m, err := New(durable, time.Minute, time.Second)
	if err != nil {
		t.Fatal(err)
	}
	warm(t, m, ss[0])
	warm(t, m, ss[1])
	if _, err := m.Acquire(context.Background(), hash("unknown-durable-pin")); err != ErrReload {
		t.Fatal("unknown pin changed reload contract", err)
	}
	// This process has never seen blue active. A durable publication, rather
	// than a warm or local observation, allows the still-valid old client.
	old, err := m.Acquire(context.Background(), ss[0].SHA256)
	if err != nil {
		t.Fatal("old pin not reconstructed", err)
	}
	if err = m.Retire(context.Background(), ss[0].SHA256); err != ErrBusy {
		t.Fatal("retained bundle retired", err)
	}
	durable.remaining = 0
	if _, err = m.Acquire(context.Background(), ss[0].SHA256); err != ErrReload {
		t.Fatal("expired old pin served", err)
	}
	if err = m.Retire(context.Background(), ss[0].SHA256); err != ErrBusy {
		t.Fatal("in-flight bundle retired", err)
	}
	old.Close()
	if err = m.Retire(context.Background(), ss[0].SHA256); err != nil {
		t.Fatal("durable expiry extended by local switch clock", err)
	}
	for _, remaining := range []time.Duration{0, -time.Second, time.Minute + time.Nanosecond} {
		durable.remaining = remaining
		if _, err = m.Acquire(context.Background(), ss[1].SHA256); err != ErrReload {
			t.Fatal("invalid durable window served", err)
		}
		if remaining != 0 {
			if err = m.Retire(context.Background(), ss[1].SHA256); err != ErrUnavailable {
				t.Fatal("invalid journal duration permitted retirement", err)
			}
		}
	}
	durable.remaining = time.Minute
	var sink bytes.Buffer
	previousLog := transportLog
	transportLog = slog.New(slog.NewJSONHandler(&sink, nil))
	defer func() { transportLog = previousLog }()
	durable.failure = fmt.Errorf("PRIVATE-JOURNAL-ERROR-do-not-log")
	trusted := context.WithValue(context.Background(), transportCorrelationKey{}, "trusted-retention-correlation")
	if _, err = m.Acquire(trusted, ""); err != ErrUnavailable {
		t.Fatal("journal outage fell back to local clock", err)
	}
	var event map[string]any
	if json.Unmarshal(sink.Bytes(), &event) != nil || event["operation"] != "release_retention" || event["stage"] != "acquire" || event["request_id"] != "trusted-retention-correlation" || event["duration_seconds"] == nil || event["error_kind"] != "journal_unavailable" || strings.Contains(sink.String(), "PRIVATE") || strings.Contains(sink.String(), ss[0].SHA256) {
		t.Fatal("unsafe or unactionable retention diagnostic", sink.String())
	}
	durable.failure = nil
	current, err := m.Acquire(context.Background(), "")
	if err != nil {
		t.Fatal("journal recovery", err)
	}
	current.Close()
}

func TestDrainBoundaryQuotaAndNoEarlyClose(t *testing.T) {
	m, r, ss := setup(t)
	var count atomic.Int32
	if e := m.Warm(context.Background(), ss[0].SHA256, adapters(ss[0], &count)); e != nil {
		t.Fatal(e)
	}
	warm(t, m, ss[1])
	now := time.Date(2026, 10, 22, 0, 0, 0, 0, time.UTC)
	m.clock = func() time.Time { return now }
	l, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	r.publish(ss[1].SHA256)
	n, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	n.Close()
	now = now.Add(time.Minute - time.Nanosecond)
	old, e := m.Acquire(context.Background(), ss[0].SHA256)
	if e != nil {
		t.Fatal(e)
	}
	old.Close()
	now = now.Add(time.Nanosecond)
	if _, e = m.Acquire(context.Background(), ss[0].SHA256); e != ErrReload {
		t.Fatal(e)
	}
	if e = m.Retire(context.Background(), ss[0].SHA256); e != ErrBusy || count.Load() != 0 {
		t.Fatal("inflight close", e)
	}
	l.Close()
	l.Close()
	if e = m.Retire(context.Background(), ss[0].SHA256); e != nil || count.Load() != 3 {
		t.Fatal(e, count.Load())
	}
	if e = m.Retire(context.Background(), ss[1].SHA256); e != ErrBusy {
		t.Fatal("active retired")
	}
	var leases []*Lease
	for i := 0; i < MaxInflight; i++ {
		v, e := m.Acquire(context.Background(), "")
		if e != nil {
			t.Fatal(i, e)
		}
		leases = append(leases, v)
	}
	if _, e = m.Acquire(context.Background(), ""); e != ErrBusy {
		t.Fatal("quota", e)
	}
	for _, v := range leases {
		v.Close()
	}
	v, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal("capacity recovery", e)
	}
	v.Close()
}

func TestWarmRejectsPartialWrongOutageAndAdmissionRace(t *testing.T) {
	m, r, ss := setup(t)
	s := ss[0]
	for _, kind := range []string{"partial", "wrong", "outage", "revoked"} {
		t.Run(kind, func(t *testing.T) {
			b := adapters(s, nil)
			switch kind {
			case "partial":
				delete(b, "search")
			case "wrong":
				b["graph"].Components["graph"] = ss[1].Manifest.Components["graph"]
			case "outage":
				v := b["tiles"]
				v.Probe = func(context.Context) error { return fmt.Errorf("not ready") }
				b["tiles"] = v
			case "revoked":
				v := b["search"]
				v.Probe = func(context.Context) error { r.mu.Lock(); r.denied[s.SHA256] = true; r.mu.Unlock(); return nil }
				b["search"] = v
			}
			if e := m.Warm(context.Background(), s.SHA256, b); e == nil {
				t.Fatal("accepted invalid warm")
			}
			if len(m.sets) != 0 {
				t.Fatal("partial registration")
			}
			r.mu.Lock()
			r.denied[s.SHA256] = false
			r.mu.Unlock()
		})
	}
	warm(t, m, s)
	b := adapters(ss[1], nil)
	if e := m.Warm(context.Background(), ss[1].SHA256, b); e != nil {
		t.Fatal(e)
	}
	b["graph"].Components["graph"] = releases.Ref{} // frozen copies
	r.publish(ss[1].SHA256)
	l, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	l.Close()
	r.publish(ss[2].SHA256)
	if _, e = m.Acquire(context.Background(), ""); e != ErrUnavailable {
		t.Fatal("unwarmed fallback", e)
	}
}

func TestRevocationBeforeProjectionAndReadmissionFence(t *testing.T) {
	m, r, ss := setup(t)
	s := ss[0]
	b := adapters(s, nil)
	started := make(chan struct{})
	finish := make(chan struct{})
	v := b["graph"]
	v.Handler = http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		close(started)
		<-finish
		_, _ = w.Write([]byte("must never escape"))
	})
	b["graph"] = v
	if e := m.Warm(context.Background(), s.SHA256, b); e != nil {
		t.Fatal(e)
	}
	l, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	defer l.Close()
	w := httptest.NewRecorder()
	done := make(chan struct{})
	go func() { defer close(done); l.Serve(w, httptest.NewRequest("GET", "/route", nil), "graph") }()
	<-started
	r.mu.Lock()
	r.denied[s.SHA256] = true
	r.mu.Unlock()
	close(finish)
	<-done
	if w.Code != 503 || strings.Contains(w.Body.String(), "must never escape") {
		t.Fatal(w.Code, w.Body.String())
	}
	r.mu.Lock()
	r.denied[s.SHA256] = false
	x := r.all[s.SHA256]
	x.Revision++
	r.all[s.SHA256] = x
	r.mu.Unlock()
	if _, e = m.Acquire(context.Background(), s.SHA256); e != ErrUnavailable {
		t.Fatal("readmission revived lease", e)
	}
}

func TestHTTPConditionalCredentialsVersionsAndBoundedResponses(t *testing.T) {
	m, reg, ss := setup(t)
	s := ss[0]
	b := adapters(s, nil)
	v := b["tiles"]
	var backendCorrelation string
	v.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		backendCorrelation = RequestCorrelation(r.Context())
		if r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "" || r.Header.Get("Forwarded") != "" {
			t.Error("credentials forwarded")
		}
		w.Header().Set("Set-Cookie", "bad=value")
		w.Header().Set("Access-Control-Allow-Credentials", "true")
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Access-Control-Expose-Headers", "ETag, Content-Encoding")
		w.Header().Set("Content-Type", "application/octet-stream")
		if r.Method == "OPTIONS" {
			if r.Header.Get("Access-Control-Request-Method") != "GET" || r.Header.Get("Access-Control-Request-Headers") != "If-None-Match" {
				t.Error("public preflight headers lost")
			}
			w.Header().Set("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
			w.Header().Set("Access-Control-Allow-Headers", "If-None-Match")
			w.WriteHeader(204)
			return
		}
		if r.URL.Path == "/empty-unavailable" {
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		if r.URL.Path == "/large" {
			_, _ = w.Write(make([]byte, MaxResponseBytes+1))
			return
		}
		if strings.HasPrefix(r.URL.Path, "/public/tile-hash/filtered/") {
			w.Header().Set("X-Maps-Cache-Key", "tile-hash:0/0/0:"+r.URL.Query().Get("layers"))
		}
		if r.URL.Path == "/encoding" {
			w.Header().Set("Content-Encoding", "unsupported-private-canary")
		}
		if r.URL.Path == "/archive" {
			w.Header().Set("Accept-Ranges", "bytes")
		} else {
			w.Header().Set("Vary", "Accept-Encoding")
			if r.Header.Get("Accept-Encoding") == "gzip" {
				w.Header().Set("Content-Encoding", "gzip")
				z := gzip.NewWriter(w)
				_, _ = z.Write([]byte("blue-tile"))
				_ = z.Close()
				return
			}
		}
		_, _ = w.Write([]byte("blue-tile"))
	})
	b["tiles"] = v
	if e := m.Warm(context.Background(), s.SHA256, b); e != nil {
		t.Fatal(e)
	}
	h, _ := m.Handler("/")
	path := "/v1/sets/" + s.SHA256 + "/tiles/tile"
	w := get(t, h, path)
	if w.Code != 200 || w.Body.String() != "blue-tile" || w.Header().Get("Set-Cookie") != "" || len(backendCorrelation) != 32 || backendCorrelation != w.Header().Get("X-Request-ID") {
		t.Fatal(w)
	}
	unavailable := get(t, h, "/v1/sets/"+s.SHA256+"/tiles/empty-unavailable")
	var typed map[string]string
	if json.Unmarshal(unavailable.Body.Bytes(), &typed) != nil || unavailable.Code != 503 || typed["code"] != "RELEASE_UNAVAILABLE" || unavailable.Header().Get("Content-Type") != "application/json" || unavailable.Header().Get("Cache-Control") != "no-store" || unavailable.Header().Get("X-Maps-Release") != s.SHA256 || unavailable.Header().Get("X-Request-ID") != backendCorrelation || unavailable.Header().Get("Set-Cookie") != "" || unavailable.Header().Get("Access-Control-Allow-Credentials") != "" {
		t.Fatal("empty native refusal lost public typed/correlation/privacy contract", unavailable)
	}
	req := httptest.NewRequest("GET", path, nil)
	req.Header.Set("Cookie", "fixture=1")
	req.Header.Set("Authorization", "Bearer fixture")
	req.Header.Set("Forwarded", "for=fixture")
	req.Header.Set("X-Request-ID", "untrusted-fixture")
	req.Header.Set("If-None-Match", w.Header().Get("ETag"))
	cached := httptest.NewRecorder()
	h.ServeHTTP(cached, req)
	if cached.Code != 304 || cached.Body.Len() != 0 || backendCorrelation != cached.Header().Get("X-Request-ID") || backendCorrelation == "untrusted-fixture" {
		t.Fatal(cached)
	}
	if get(t, h, "/v0/context").Code != 426 || get(t, h, "/v1/sets/"+s.SHA256+"/private/row").Code != 404 || get(t, h, "/v1/sets/"+s.SHA256+"/tiles/large").Code != 503 {
		t.Fatal("boundary response")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := m.Acquire(ctx, ""); e == nil {
		t.Fatal("cancelled accepted")
	}
	t.Run("PublicTileTransport", func(t *testing.T) {
		var logs bytes.Buffer
		previousLog := transportLog
		transportLog = slog.New(slog.NewJSONHandler(&logs, nil))
		defer func() { transportLog = previousLog }()
		correlations := map[string]bool{}
		request := func(method, target string, headers map[string]string) *httptest.ResponseRecorder {
			t.Helper()
			r := httptest.NewRequest(method, target, nil)
			r.Header.Set("Cookie", "private-canary")
			r.Header.Set("Authorization", "Bearer private-canary")
			r.Header.Set("X-Request-ID", "private-canary")
			for k, value := range headers {
				r.Header.Set(k, value)
			}
			out := httptest.NewRecorder()
			h.ServeHTTP(out, r)
			id := out.Header().Get("X-Request-ID")
			if len(id) != 32 || id == "private-canary" {
				t.Fatal("untrusted request correlation")
			}
			correlations[id] = true
			if out.Header().Get("Set-Cookie") != "" || out.Header().Get("Access-Control-Allow-Credentials") != "" {
				t.Fatal("private response headers projected")
			}
			return out
		}
		encoded := request("GET", path, map[string]string{"Accept-Encoding": "gzip"})
		if encoded.Code != 200 || encoded.Header().Get("Content-Encoding") != "gzip" || encoded.Header().Get("Vary") != "Accept-Encoding" || encoded.Header().Get("Access-Control-Allow-Origin") != "*" {
			t.Fatal("encoded public representation lost", encoded)
		}
		z, err := gzip.NewReader(bytes.NewReader(encoded.Body.Bytes()))
		if err != nil {
			t.Fatal(err)
		}
		plain, err := io.ReadAll(z)
		_ = z.Close()
		if err != nil || string(plain) != "blue-tile" || encoded.Header().Get("ETag") == w.Header().Get("ETag") {
			t.Fatal("encoding identity collision", err)
		}
		for _, method := range []string{"GET", "HEAD"} {
			conditional := request(method, path, map[string]string{"Accept-Encoding": "gzip", "If-None-Match": encoded.Header().Get("ETag")})
			if conditional.Code != 304 || conditional.Body.Len() != 0 || conditional.Header().Get("Content-Encoding") != "gzip" || conditional.Header().Get("Vary") != "Accept-Encoding" {
				t.Fatal("encoded conditional", conditional)
			}
		}
		head := request("HEAD", path, map[string]string{"Accept-Encoding": "gzip"})
		if head.Code != 200 || head.Body.Len() != 0 || head.Header().Get("Content-Length") != fmt.Sprint(encoded.Body.Len()) {
			t.Fatal("encoded HEAD", head)
		}
		filtered := strings.TrimSuffix(path, "tile") + "public/tile-hash/filtered/0/0/0.mvt?layers="
		roads := request("GET", filtered+"roads", nil)
		water := request("GET", filtered+"water", map[string]string{"If-None-Match": roads.Header().Get("ETag")})
		revalidated := request("GET", filtered+"roads", map[string]string{"If-None-Match": roads.Header().Get("ETag")})
		if roads.Code != 200 || water.Code != 200 || revalidated.Code != 304 || roads.Body.String() != water.Body.String() ||
			roads.Header().Get("ETag") == water.Header().Get("ETag") ||
			roads.Header().Get("X-Maps-Cache-Key") != s.SHA256+":tile-hash:0/0/0:roads" ||
			!strings.Contains(roads.Header().Get("Access-Control-Expose-Headers"), "X-Maps-Cache-Key") {
			t.Fatal("release pool collapsed filtered representations", roads, water, revalidated)
		}
		archive := strings.TrimSuffix(path, "tile") + "archive"
		full := request("GET", archive, nil)
		rangeHead := request("HEAD", archive, map[string]string{"Range": "bytes=1-3"})
		if rangeHead.Code != 206 || rangeHead.Body.Len() != 0 || rangeHead.Header().Get("Content-Range") != "bytes 1-3/9" || rangeHead.Header().Get("Content-Length") != "3" {
			t.Fatal("range HEAD changed", rangeHead)
		}
		for _, row := range []struct {
			value, ifRange, body string
			status               int
		}{
			{"bytes=1-3", "", "lue", 206}, {"bytes=-4", "", "tile", 206}, {"bytes=5-", full.Header().Get("ETag"), "tile", 206},
			{"bytes=1-3", `"different-release"`, "blue-tile", 200}, {"bytes=1-3", "W/" + full.Header().Get("ETag"), "blue-tile", 200},
			{"bytes=9-", "", "", 416}, {"bytes=1-0", "", "", 416}, {"bytes=-0", "", "", 416}, {"bytes=0-1,3-4", "", "", 416},
			{"bytes=9223372036854775808-", "", "", 416}, {"bytes=1-9223372036854775808", "", "", 416}, {"bytes=-9223372036854775808", "", "", 416},
		} {
			out := request("GET", archive, map[string]string{"Range": row.value, "If-Range": row.ifRange})
			if out.Code != row.status || row.status != 416 && out.Body.String() != row.body || out.Header().Get("ETag") != full.Header().Get("ETag") {
				t.Fatal("range representation", row, out)
			}
			if row.status == 416 && out.Header().Get("Content-Range") != "bytes */9" {
				t.Fatal("range size absent")
			}
		}
		duplicate := httptest.NewRequest("GET", archive, nil)
		duplicate.Header.Add("Range", "bytes=0-1")
		duplicate.Header.Add("Range", "bytes=3-4")
		duplicateOut := httptest.NewRecorder()
		h.ServeHTTP(duplicateOut, duplicate)
		if duplicateOut.Code != 416 || duplicateOut.Header().Get("Content-Range") != "bytes */9" {
			t.Fatal("duplicate range admitted", duplicateOut)
		}
		correlations[duplicateOut.Header().Get("X-Request-ID")] = true
		preflight := request("OPTIONS", path, map[string]string{"Origin": "https://public.invalid", "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "If-None-Match"})
		if preflight.Code != 204 || preflight.Body.Len() != 0 || preflight.Header().Get("Access-Control-Allow-Origin") != "*" || preflight.Header().Get("Access-Control-Allow-Headers") != "If-None-Match" || preflight.Header().Get("Cache-Control") != "no-store" {
			t.Fatal("public preflight", preflight)
		}
		if request("OPTIONS", strings.Replace(path, "/tiles/", "/graph/", 1), nil).Code != 405 {
			t.Fatal("graph preflight admitted")
		}
		if request("GET", strings.TrimSuffix(path, "tile")+"encoding", nil).Code != 503 {
			t.Fatal("unsupported encoding projected")
		}
		reg.mu.Lock()
		reg.denied[s.SHA256] = true
		reg.mu.Unlock()
		for _, method := range []string{"GET", "OPTIONS"} {
			out := request(method, archive, map[string]string{"Range": "bytes=1-3", "If-None-Match": full.Header().Get("ETag")})
			if out.Code != 503 || out.Header().Get("Cache-Control") != "no-store" || strings.Contains(out.Body.String(), "blue-tile") {
				t.Fatal("revoked range/preflight escaped", out)
			}
		}
		stages := map[string]bool{}
		for _, line := range strings.Split(strings.TrimSpace(logs.String()), "\n") {
			var row map[string]any
			if json.Unmarshal([]byte(line), &row) != nil || row["operation"] != "release_transport" || !correlations[row["request_id"].(string)] || row["duration_seconds"].(float64) < 0 {
				t.Fatal("unsafe or uncorrelated diagnostic", line)
			}
			stages[row["stage"].(string)] = true
		}
		if !stages["range"] || !stages["admission"] || !stages["representation"] {
			t.Fatal("missing transport failure diagnosis", stages)
		}
		for _, secret := range []string{"private-canary", "blue-tile", "different-release", "bytes=", "unsupported-private-canary"} {
			if strings.Contains(logs.String(), secret) {
				t.Fatal("private diagnostic content", secret)
			}
		}
	})
}

func TestConcurrentSwitchChainsNeverMix(t *testing.T) {
	m, r, ss := setup(t)
	for _, s := range ss[:2] {
		warm(t, m, s)
	}
	var wg sync.WaitGroup
	for i := 0; i < 8; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for n := 0; n < 25; n++ {
				l, e := m.Acquire(context.Background(), "")
				if e != nil {
					if e != ErrUnavailable {
						t.Error(e)
					}
					continue
				}
				name := l.Snapshot().Manifest.Name
				for _, service := range []string{"graph", "tiles", "search"} {
					w := httptest.NewRecorder()
					l.Serve(w, httptest.NewRequest("GET", "/item", nil), service)
					if w.Code != 200 || !strings.Contains(w.Body.String(), `"set":"`+name+`"`) {
						t.Errorf("mixed chain %s %s", name, w.Body.String())
					}
				}
				l.Close()
			}
		}()
	}
	for n := 0; n < 50; n++ {
		r.publish(ss[n%2].SHA256)
	}
	wg.Wait()
}

func TestCloseWaitsForHandlerAndDeadlineCannotProject(t *testing.T) {
	m, r, ss := setup(t)
	b := adapters(ss[0], nil)
	v := b["graph"]
	started := make(chan struct{})
	release := make(chan struct{})
	v.Handler = http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		close(started)
		<-req.Context().Done()
		<-release
		_, _ = w.Write([]byte("late bytes"))
	})
	b["graph"] = v
	if err := m.Warm(context.Background(), ss[0].SHA256, b); err != nil {
		t.Fatal(err)
	}
	warm(t, m, ss[1])
	// Warming is a prerequisite, not the deadline boundary. Keep a generous
	// fixture request budget under -race, then observe its actual expiry before
	// checking close/projection; no product timeout is changed by this fixture.
	m.requestLimit = 250 * time.Millisecond
	l, err := m.Acquire(context.Background(), "")
	if err != nil {
		t.Fatal(err)
	}
	w := httptest.NewRecorder()
	done := make(chan struct{})
	go func() { defer close(done); l.Serve(w, httptest.NewRequest("GET", "/route", nil), "graph") }()
	<-started
	<-l.Context().Done()
	if l.Context().Err() != context.DeadlineExceeded {
		t.Fatal("fixture did not reach its request deadline", l.Context().Err())
	}
	r.publish(ss[1].SHA256)
	n, err := m.Acquire(context.Background(), "")
	if err != nil {
		t.Fatal(err)
	}
	n.Close()
	closed := make(chan struct{})
	go func() { defer close(closed); l.Close() }()
	select {
	case <-closed:
		t.Fatal("closed with executing adapter")
	case <-time.After(15 * time.Millisecond):
	}
	close(release)
	<-done
	<-closed
	if w.Code != 503 || strings.Contains(w.Body.String(), "late bytes") {
		t.Fatal(w.Code, w.Body.String())
	}
}

func TestWarmSetCapAndCandidateDoesNotServe(t *testing.T) {
	m, r, ss := setup(t)
	warm(t, m, ss[0])
	l, e := m.Acquire(context.Background(), "")
	if e != nil {
		t.Fatal(e)
	}
	l.Close()
	for i := 1; i <= MaxSets; i++ {
		s := set(fmt.Sprintf("candidate%d", i))
		r.mu.Lock()
		r.all[s.SHA256] = s
		r.mu.Unlock()
		err := m.Warm(context.Background(), s.SHA256, adapters(s, nil))
		if i == MaxSets {
			if err != ErrBusy {
				t.Fatal("set cap", err)
			}
			break
		}
		if err != nil {
			t.Fatal(err)
		}
		if _, e = m.Acquire(context.Background(), s.SHA256); e != ErrReload {
			t.Fatal("candidate served before publication", e)
		}
	}
	if len(m.sets) != MaxSets {
		t.Fatal("cap changed active inventory")
	}
}

// Optional-capability negotiation has a distinct failure surface from the
// retained mandatory three-service contract. Reuse its exact registry helpers.
func TestPostalCapabilityIsWholeSetBoundAndDrained(t *testing.T) {
	m, r, ss := setup(t)
	s := ss[0]
	b := adapters(s, nil)
	refs := map[string]releases.Ref{}
	for _, k := range []string{"coverage", "postal", "adjacency"} {
		refs[k] = s.Manifest.Components[k]
	}
	var closed atomic.Int32
	postal := Backend{Components: refs, Probe: func(ctx context.Context) error { return ctx.Err() }, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write([]byte(`{"postal":true}`)) }), Close: func() { closed.Add(1) }}
	b["unknown"] = postal
	if m.Warm(context.Background(), s.SHA256, b) == nil {
		t.Fatal("unknown optional adapter admitted")
	}
	delete(b, "unknown")
	b["postal"] = postal
	if err := m.Warm(context.Background(), s.SHA256, b); err != nil {
		t.Fatal(err)
	}
	h, _ := m.Handler("/")
	get := func(path string) int {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		return w.Code
	}
	if get("/v1/context") != 200 || get("/v1/sets/"+s.SHA256+"/postal/123456") != 200 {
		t.Fatal("optional postal capability missing")
	}
	r.mu.Lock()
	r.denied[s.SHA256] = true
	r.mu.Unlock()
	if get("/v1/sets/"+s.SHA256+"/postal/123456") != 503 {
		t.Fatal("postal escaped current admission")
	}
	r.mu.Lock()
	r.denied[s.SHA256] = false
	r.mu.Unlock()
	warm(t, m, ss[1])
	r.publish(ss[1].SHA256)
	if err := m.sync(context.Background()); err != nil {
		t.Fatal(err)
	}
	m.clock = func() time.Time { return time.Now().Add(2 * time.Minute) }
	if err := m.Retire(context.Background(), s.SHA256); err != nil || closed.Load() != 1 {
		t.Fatal("postal retention close", err, closed.Load())
	}
}
