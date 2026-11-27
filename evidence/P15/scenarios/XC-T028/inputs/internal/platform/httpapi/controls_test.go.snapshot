package httpapi

import (
	"bytes"
	"compress/gzip"
	"io"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"testing"
	"time"
)

func zipped(t *testing.T, b []byte) []byte {
	t.Helper()
	var out bytes.Buffer
	w := gzip.NewWriter(&out)
	_, _ = w.Write(b)
	if w.Close() != nil {
		t.Fatal("gzip fixture")
	}
	return out.Bytes()
}
func TestControlsStreamingBodyBoundaries(t *testing.T) {
	// The larger envelope reuses the same strict grammar and inclusive byte
	// bound; exact decimal tokens inside record strings are left untouched.
	for _, n := range []int{127, 128, 129} {
		body := `{"value":"` + strings.Repeat("a", n-12) + `"}`
		if len(body) != n {
			t.Fatal("object byte oracle")
		}
		r := httptest.NewRequest("POST", "/", strings.NewReader(body))
		r.Header.Set("Content-Type", "application/json")
		r.ContentLength = -1
		w := httptest.NewRecorder()
		var value struct {
			Value string `json:"value"`
		}
		if ok := DecodeObjectLimit(w, r, &value, 128); ok != (n <= 128) || n > 128 && w.Code != 413 {
			t.Fatal("object byte boundary", n, w.Code)
		}
	}
	// Hold expanded content constant while varying the complete valid compressed
	// representation, including its optional header, across its own byte limit.
	for _, n := range []int{63, 64, 65} {
		var b bytes.Buffer
		gz := gzip.NewWriter(&b)
		gz.Header.Extra = make([]byte, n-len(zipped(t, []byte("x")))-2)
		_, _ = gz.Write([]byte("x"))
		_ = gz.Close()
		if b.Len() != n {
			t.Fatal("compressed wire oracle")
		}
		r := httptest.NewRequest("POST", "https://maps.test/", bytes.NewReader(b.Bytes()))
		r.ContentLength = -1
		r.Header.Set("Content-Encoding", "gzip")
		w := httptest.NewRecorder()
		if ok := BoundBody(w, r, 64, 128); ok != (n <= 64) || n > 64 && w.Code != 413 {
			t.Fatal("compressed wire boundary")
		}
	}
	for _, compressed := range []bool{false, true} {
		for _, n := range []int{63, 64, 65} {
			t.Run(strconv.FormatBool(compressed)+"-"+strconv.Itoa(n), func(t *testing.T) {
				data := []byte(strings.Repeat("x", n))
				wire := data
				if compressed {
					wire = zipped(t, data)
				}
				r := httptest.NewRequest("POST", "https://maps.test/", bytes.NewReader(wire))
				r.ContentLength = -1
				if compressed {
					r.Header.Set("Content-Encoding", "gzip")
				}
				w := httptest.NewRecorder()
				ok := BoundBody(w, r, 128, 64)
				if n > 64 {
					if ok || w.Code != 413 {
						t.Fatal("expanded excess accepted")
					}
					return
				}
				if !ok {
					t.Fatal("inclusive body rejected")
				}
				got, _ := io.ReadAll(r.Body)
				if !bytes.Equal(data, got) {
					t.Fatal("body truncated or changed")
				}
			})
		}
	}
	for _, n := range []int{63, 64, 65} {
		r := httptest.NewRequest("POST", "https://maps.test/", strings.NewReader(strings.Repeat("a", n)))
		r.ContentLength = -1
		w := httptest.NewRecorder()
		if ok := BoundBody(w, r, 64, 128); ok != (n <= 64) || n > 64 && w.Code != 413 {
			t.Fatal("wire boundary")
		}
	}
	bad := zipped(t, []byte("sensitive"))
	bad[len(bad)-1] ^= 1
	r := httptest.NewRequest("POST", "https://maps.test/", bytes.NewReader(bad))
	r.Header.Set("Content-Encoding", "gzip")
	w := httptest.NewRecorder()
	if BoundBody(w, r, 128, 128) || w.Code != 400 {
		t.Fatal("corrupt gzip accepted")
	}
}
func TestControlsCorsAndPreauthRejection(t *testing.T) {
	p := DefaultControlPolicy("https://maps.test")
	p.ReadOrigins = []string{"https://viewer.test"}
	p.WireBytes = 64
	p.ExpandedBytes = 64
	c := NewControls(p)
	calls := 0
	h := c.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { calls++; w.WriteHeader(200) }))
	for _, v := range []struct {
		origin, method, preflight, headers string
		want                               int
	}{
		{"https://maps.test", "POST", "", "", 200}, {"https://viewer.test", "GET", "", "", 200},
		{"https://viewer.test", "OPTIONS", "GET", "Content-Type", 204}, {"https://maps.test", "OPTIONS", "POST", "X-CSRF-Token, Idempotency-Key", 204},
		{"https://maps.test.attacker.test", "GET", "", "", 403}, {"null", "GET", "", "", 403},
		{"https://viewer.test", "POST", "", "", 403}, {"https://viewer.test", "OPTIONS", "POST", "", 403},
		{"https://maps.test", "OPTIONS", "POST", "Authorization", 403},
	} {
		r := httptest.NewRequest(v.method, "https://maps.test/api/v1/resources", nil)
		r.Header.Set("Origin", v.origin)
		r.Header.Set("Access-Control-Request-Method", v.preflight)
		r.Header.Set("Access-Control-Request-Headers", v.headers)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != v.want || w.Header().Get("Access-Control-Allow-Origin") == "*" {
			t.Fatalf("CORS %s %s: %d", v.origin, v.method, w.Code)
		}
		if w.Code < 300 && w.Header().Get("Access-Control-Allow-Origin") != v.origin {
			t.Fatal("exact allow origin absent")
		}
	}
	before := calls
	r := httptest.NewRequest("POST", "https://maps.test/", strings.NewReader(strings.Repeat("x", 65)))
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 413 || calls != before {
		t.Fatal("oversize reached identity/parser")
	}
}
func TestControlsRealQuotaResetAndSpoofing(t *testing.T) {
	p := DefaultControlPolicy("https://maps.test")
	p.Network = 2
	p.Identity = 1
	p.Actor = 2
	p.Expensive = 1
	p.Window = 80 * time.Millisecond
	c := NewControls(p)
	h := c.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if c.AdmitActor(w, r, "issuer", "verified-actor") {
			w.WriteHeader(200)
		}
	}))
	call := func(ip, path string) int {
		r := httptest.NewRequest("POST", "https://maps.test"+path, nil)
		r.RemoteAddr = ip
		r.Header.Set("X-Forwarded-For", ip+"-spoof")
		r.Header.Set("X-Actor", "spoof")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code == 429 && w.Header().Get("Retry-After") == "" {
			t.Fatal("no retry hint")
		}
		return w.Code
	}
	if call("192.0.2.1:1", "/resources") != 200 || call("192.0.2.2:2", "/resources") != 429 {
		t.Fatal("actor expensive quota escaped across network")
	}
	time.Sleep(100 * time.Millisecond)
	if call("192.0.2.1:3", "/resources") != 200 {
		t.Fatal("real time reset failed")
	}
	// Network and identity keys ignore port/forwarded headers and route changes.
	c = NewControls(p)
	h = c.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(200) }))
	if call("192.0.2.3:1", "/api/v1/auth/login") != 200 || call("192.0.2.3:2", "/api/v1/auth/callback") != 429 || call("192.0.2.3:3", "/public") != 429 || call("192.0.2.4:1", "/public") != 200 {
		t.Fatal("network/identity quotas")
	}
	p.MaxBuckets = 1
	c = NewControls(p)
	if ok, _ := c.allow("one", 3); !ok {
		t.Fatal("first bucket")
	}
	if ok, _ := c.allow("two", 3); ok {
		t.Fatal("unbounded limiter state")
	}
}
