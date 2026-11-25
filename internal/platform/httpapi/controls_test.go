package httpapi

import (
	"bytes"
	"io"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"testing"
	"time"
)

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
	// The wire limit is inclusive and enforced for declared and streamed
	// lengths; an accepted body is passed on whole and unchanged.
	for _, declared := range []bool{true, false} {
		for _, n := range []int{63, 64, 65} {
			t.Run("plain-"+strconv.FormatBool(declared)+"-"+strconv.Itoa(n), func(t *testing.T) {
				data := []byte(strings.Repeat("a", n))
				r := httptest.NewRequest("POST", "https://maps.test/", bytes.NewReader(data))
				if !declared {
					r.ContentLength = -1
				}
				w := httptest.NewRecorder()
				ok := BoundBody(w, r, 64)
				if n > 64 {
					if ok || w.Code != 413 || !strings.Contains(w.Body.String(), "PAYLOAD_TOO_LARGE") {
						t.Fatal("excess accepted", w.Code)
					}
					return
				}
				got, _ := io.ReadAll(r.Body)
				if !ok || !bytes.Equal(data, got) {
					t.Fatal("inclusive body rejected, truncated or changed")
				}
			})
		}
	}
	// Compressed request bodies are unsupported: any declared content coding,
	// including identity or an empty value, is refused 415 before a byte is read.
	for _, encoding := range []string{"gzip", "br", "deflate", "identity", ""} {
		t.Run("encoded-"+encoding, func(t *testing.T) {
			body := &countingReader{Reader: strings.NewReader("{}")}
			r := httptest.NewRequest("POST", "https://maps.test/", body)
			r.Header["Content-Encoding"] = []string{encoding}
			w := httptest.NewRecorder()
			if BoundBody(w, r, 64) || w.Code != 415 || !strings.Contains(w.Body.String(), "UNSUPPORTED_MEDIA_TYPE") || body.reads != 0 {
				t.Fatal("encoded body admitted or read", w.Code, body.reads)
			}
		})
	}
	// A declared oversize length is refused 413 from headers alone.
	r := httptest.NewRequest("POST", "https://maps.test/", strings.NewReader("{}"))
	r.ContentLength = 65
	r.Header.Set("Content-Encoding", "gzip")
	w := httptest.NewRecorder()
	if BoundBody(w, r, 64) || w.Code != 413 {
		t.Fatal("declared oversize admitted", w.Code)
	}
}

type countingReader struct {
	io.Reader
	reads int
}

func (c *countingReader) Read(p []byte) (int, error) {
	c.reads++
	return c.Reader.Read(p)
}

func TestControlsCorsAndPreauthRejection(t *testing.T) {
	p := DefaultControlPolicy("https://maps.test")
	p.ReadOrigins = []string{"https://viewer.test"}
	p.BodyBytes = 64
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
