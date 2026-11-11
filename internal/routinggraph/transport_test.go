package routinggraph

import (
	"bytes"
	"context"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
)

func TestPrivateWorkerTransportIsolationAndSourceFence(t *testing.T) {
	root := structural(t)
	manifest, err := Seal(context.Background(), root)
	if err != nil {
		t.Fatal(err)
	}
	var calls atomic.Int32
	var withdraw atomic.Bool
	engine := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls.Add(1)
		if r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "" || r.Header.Get("X-CSRF-Token") != "" || r.Header.Get("X-Forwarded-Host") != "" {
			t.Error("Worker forwarded account/proxy headers")
		}
		if r.Method != "POST" || r.Header.Get("Content-Type") != "application/x-protobuf" {
			t.Error("Native protocol changed")
		}
		raw, _ := io.ReadAll(r.Body)
		if !bytes.Equal(raw, []byte{0, 1, 2}) {
			t.Error("Native bytes changed")
		}
		if withdraw.Load() {
			if err := root.Chmod("source.osm", 0600); err != nil {
				t.Error(err)
			}
			if err := root.WriteFile("source.osm", []byte("changed"), 0600); err != nil {
				t.Error(err)
			}
		}
		w.Header().Set("Set-Cookie", "never=relay")
		w.Header().Set("Location", "https://untrusted.invalid/")
		w.WriteHeader(400)
		_, _ = w.Write([]byte(`{"error_code":171}`))
	}))
	defer engine.Close()
	pool, err := New(context.Background(), root, engine.URL)
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	transport := httptest.NewServer(NativeTransport(pool))
	defer transport.Close()
	request := func(path string, pin string, body []byte, media string) *httptest.ResponseRecorder {
		r := httptest.NewRequest("POST", path, bytes.NewReader(body))
		r.Header.Set("X-Maps-Graph-Release", pin)
		r.Header.Set("Content-Type", media)
		for _, name := range []string{"Cookie", "Authorization", "X-CSRF-Token", "X-Forwarded-Host"} {
			r.Header.Set(name, "private-canary")
		}
		w := httptest.NewRecorder()
		NativeTransport(pool).ServeHTTP(w, r)
		return w
	}
	for _, path := range []string{"/status", "/route", "/locate", "/trace_attributes", "/expansion", "/isochrone"} {
		w := request(path, manifest.Release, []byte{0, 1, 2}, "application/x-protobuf")
		if w.Code != 400 || w.Header().Get("X-Maps-Graph-Release") != manifest.Release || w.Header().Get("Set-Cookie") != "" || w.Header().Get("Location") != "" {
			t.Fatal("Fixed native transport protocol/header fence failed", w.Code)
		}
	}
	count := calls.Load()
	for _, path := range []string{"/route?url=http://elsewhere/", "//route", "/route/", "/admin", "/route%2fstatus"} {
		if w := request(path, manifest.Release, []byte{0, 1, 2}, "application/x-protobuf"); w.Code != 404 {
			t.Fatal("Arbitrary native path was forwarded", path, w.Code)
		}
	}
	if w := request("/route", "wrong", []byte{0, 1, 2}, "application/x-protobuf"); w.Code != 409 {
		t.Fatal("Wrong worker graph accepted")
	}
	if w := request("/route", manifest.Release, []byte{0, 1, 2}, "text/plain"); w.Code != 415 {
		t.Fatal("Unexpected native media accepted")
	}
	if w := request("/route", manifest.Release, []byte(strings.Repeat("x", (1<<20)+1)), "application/json"); w.Code != 413 {
		t.Fatal("Unbounded native request accepted")
	}
	pool.gate <- struct{}{}
	w := request("/route", manifest.Release, []byte{0, 1, 2}, "application/x-protobuf")
	<-pool.gate
	if w.Code != 429 || calls.Load() != count {
		t.Fatal("Isolated native worker queued or called on refused input")
	}
	remote, err := NewWorker(context.Background(), root, transport.URL)
	if err != nil {
		t.Fatal(err)
	}
	defer remote.Close()
	req, _ := http.NewRequest("POST", transport.URL+"/route", bytes.NewReader([]byte{0, 1, 2}))
	req.Header.Set("Content-Type", "application/x-protobuf")
	response, err := remote.client.Do(req)
	if err != nil {
		t.Fatal("Pinned native worker reply refused", err)
	}
	response.Body.Close()
	unrelated := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.Write([]byte(`{}`)) }))
	defer unrelated.Close()
	wrong, _ := NewWorker(context.Background(), root, unrelated.URL)
	defer wrong.Close()
	req, _ = http.NewRequest("POST", unrelated.URL+"/route", bytes.NewReader([]byte{0, 1, 2}))
	if response, err := wrong.client.Do(req); err == nil {
		response.Body.Close()
		t.Fatal("Worker reply without graph attestation accepted")
	}
	withdraw.Store(true)
	if w := request("/route", manifest.Release, []byte{0, 1, 2}, "application/x-protobuf"); w.Code != 503 {
		t.Fatal("Changed worker source escaped final fence")
	}
}
