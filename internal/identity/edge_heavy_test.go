package identity_test

import (
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"strings"
	"sync"
	"sync/atomic"
	"testing"

	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/identity"
)

type upstreamSeen struct {
	mu       sync.Mutex
	calls    int
	path     string
	headers  http.Header
	bodySize int
}

func heavyFixture(t *testing.T) (identity.EdgeFixture, http.Handler, *upstreamSeen) {
	t.Helper()
	fx := identity.NewEdgeFixture(t)
	seen := &upstreamSeen{}
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		body, _ := io.ReadAll(r.Body)
		seen.mu.Lock()
		seen.calls++
		seen.path, seen.headers, seen.bodySize = r.URL.Path, r.Header.Clone(), len(body)
		seen.mu.Unlock()
		http.SetCookie(w, &http.Cookie{Name: "leak", Value: "x"})
		w.Header().Set("Cache-Control", "public, max-age=60")
		w.Header().Set("X-Request-ID", upstreamRequestID)
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte(`{"ok":true}`))
	}))
	t.Cleanup(up.Close)
	u, _ := url.Parse(up.URL)
	h, err := edge.HandlerWithHeavyAdmission(fx.Adapter, u, http.NotFoundHandler())
	if err != nil {
		t.Fatal(err)
	}
	return fx, h, seen
}

func heavyRequest(fx identity.EdgeFixture, method, path, cookie, client string, size int64, read *atomic.Int64) *http.Request {
	r := fx.Request(method, path, cookie)
	if size >= 0 {
		r.Body = &countedZeros{remaining: size, read: read}
		r.ContentLength = size
	}
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("Origin", "https://maps.test")
	r.Header.Set("X-CSRF-Token", fx.CSRF)
	r.Header.Set("Referer", "https://maps.test/")
	if client != "" {
		r.Header.Set(edge.ClientHeader, client)
	}
	return r
}

var clientA, clientB = strings.Repeat("a", 64), strings.Repeat("b", 64)

const upstreamRequestID = "0123456789abcdef0123456789abcdef"

// Each heavy route refuses a declared oversize body before the identity slot,
// the shared limiter or any authority lookup; at exactly its limit it reaches
// the routing upstream on the public path with no credential or pseudonym.
func TestEdgeHeavyRoutesBoundBodiesAndStripCredentials(t *testing.T) {
	for _, route := range heavyRouteOracle {
		t.Run(route.pattern, func(t *testing.T) {
			fx, h, seen := heavyFixture(t)
			method, p := concrete(route.pattern)
			var read atomic.Int64
			before := fx.AuthorityCalls()
			w := httptest.NewRecorder()
			h.ServeHTTP(w, heavyRequest(fx, method, p, fx.Cookie, clientA, route.limit+1, &read))
			if w.Code != http.StatusRequestEntityTooLarge || !strings.Contains(w.Body.String(), `"code":"PAYLOAD_TOO_LARGE"`) || w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatalf("declared overflow: %d %q %s", w.Code, w.Header().Get("Cache-Control"), w.Body)
			}
			if fx.AuthorityCalls() != before || read.Load() != 0 || seen.calls != 0 {
				t.Fatalf("overflow consulted authority %d, read %d, upstream %d", fx.AuthorityCalls()-before, read.Load(), seen.calls)
			}
			cookie := ""
			if route.editor {
				// The editor family refuses an anonymous caller without authority work.
				w = httptest.NewRecorder()
				h.ServeHTTP(w, heavyRequest(fx, method, p, "", clientA, route.limit, &read))
				if w.Code != http.StatusUnauthorized || seen.calls != 0 || fx.AuthorityCalls() != before {
					t.Fatalf("anonymous editor: %d, upstream %d, authority %d", w.Code, seen.calls, fx.AuthorityCalls()-before)
				}
				cookie = fx.Cookie
			}
			w = httptest.NewRecorder()
			h.ServeHTTP(w, heavyRequest(fx, method, p, cookie, clientA, route.limit, &read))
			if w.Code != http.StatusOK || seen.calls != 1 {
				t.Fatalf("exact limit: %d, upstream %d: %s", w.Code, seen.calls, w.Body)
			}
			if want := "/api/v1/routes/" + p[strings.LastIndex(p, "/")+1:]; seen.path != want || int64(seen.bodySize) != route.limit {
				t.Fatalf("upstream got %s with %d bytes; want %s with %d", seen.path, seen.bodySize, want, route.limit)
			}
			for _, name := range []string{"Cookie", "Authorization", "X-Csrf-Token", edge.ClientHeader, "Origin", "Referer"} {
				if v := seen.headers.Values(name); len(v) != 0 {
					t.Fatalf("upstream received %s", name)
				}
			}
			// One request id per response (CP-057/CP-058): the edge's, never the upstream's copied beside it.
			if ids := w.Header().Values("X-Request-ID"); len(ids) != 1 || ids[0] == upstreamRequestID {
				t.Fatalf("response request ids %q; want exactly the edge's", ids)
			}
			if w.Header().Get("Set-Cookie") != "" || w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatalf("response headers leaked or lost: %v", w.Header())
			}
		})
	}
}

// The client pseudonym is required before any work, and each client has its
// own anonymous budget: exhausting one client leaves another admitted.
func TestEdgeHeavyAdmissionIsPerTrustedClient(t *testing.T) {
	fx, h, seen := heavyFixture(t)
	var read atomic.Int64
	for _, client := range []string{"", "not-hex", strings.Repeat("A", 64)} {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, heavyRequest(fx, "POST", "/api/v1/routes/calculate", "", client, 2, &read))
		if w.Code != http.StatusServiceUnavailable || !strings.Contains(w.Body.String(), `"code":"ADMISSION_UNAVAILABLE"`) || seen.calls != 0 {
			t.Fatalf("client %q: %d upstream %d %s", client, w.Code, seen.calls, w.Body)
		}
	}
	r := heavyRequest(fx, "POST", "/api/v1/routes/calculate", "", clientA, 2, &read)
	r.Header.Add(edge.ClientHeader, clientB)
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != http.StatusServiceUnavailable || seen.calls != 0 {
		t.Fatalf("duplicate client header admitted: %d", w.Code)
	}
	for i := 1; i <= 61; i++ {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, heavyRequest(fx, "POST", "/api/v1/routes/calculate", "", clientA, 2, &read))
		if i <= 60 && w.Code != http.StatusOK || i == 61 && (w.Code != http.StatusTooManyRequests || w.Header().Get("Retry-After") == "") {
			t.Fatalf("request %d: %d %s", i, w.Code, w.Body)
		}
	}
	if seen.calls != 60 {
		t.Fatalf("upstream saw %d calls, want 60", seen.calls)
	}
	w = httptest.NewRecorder()
	h.ServeHTTP(w, heavyRequest(fx, "POST", "/api/v1/routes/matrix", "", clientA, 2, &read))
	if w.Code != http.StatusOK {
		t.Fatalf("another operation shares the route budget: %d", w.Code)
	}
	w = httptest.NewRecorder()
	h.ServeHTTP(w, heavyRequest(fx, "POST", "/api/v1/routes/calculate", "", clientB, 2, &read))
	if w.Code != http.StatusOK {
		t.Fatalf("second client refused by first client's budget: %d", w.Code)
	}
	for _, pattern := range heavyReadOracle {
		method, p := concrete(pattern)
		w = httptest.NewRecorder()
		h.ServeHTTP(w, heavyRequest(fx, method, p, "", "", -1, &read))
		if w.Code != http.StatusOK {
			t.Fatalf("%s: %d", pattern, w.Code)
		}
	}
}
