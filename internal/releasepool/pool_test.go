package releasepool

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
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
	m, _, ss := setup(t)
	s := ss[0]
	b := adapters(s, nil)
	v := b["tiles"]
	v.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "" || r.Header.Get("Forwarded") != "" {
			t.Error("credentials forwarded")
		}
		w.Header().Set("Set-Cookie", "bad=value")
		w.Header().Set("Content-Type", "application/octet-stream")
		if r.URL.Path == "/large" {
			_, _ = w.Write(make([]byte, MaxResponseBytes+1))
			return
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
	if w.Code != 200 || w.Body.String() != "blue-tile" || w.Header().Get("Set-Cookie") != "" {
		t.Fatal(w)
	}
	req := httptest.NewRequest("GET", path, nil)
	req.Header.Set("Cookie", "fixture=1")
	req.Header.Set("Authorization", "Bearer fixture")
	req.Header.Set("Forwarded", "for=fixture")
	req.Header.Set("If-None-Match", w.Header().Get("ETag"))
	cached := httptest.NewRecorder()
	h.ServeHTTP(cached, req)
	if cached.Code != 304 || cached.Body.Len() != 0 {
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
	m.requestLimit = 10 * time.Millisecond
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
	l, err := m.Acquire(context.Background(), "")
	if err != nil {
		t.Fatal(err)
	}
	w := httptest.NewRecorder()
	done := make(chan struct{})
	go func() { defer close(done); l.Serve(w, httptest.NewRequest("GET", "/route", nil), "graph") }()
	<-started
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
