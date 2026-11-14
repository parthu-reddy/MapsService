package terrain

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"image/color"
	"image/png"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func httpFixture(t *testing.T, src Source, check func(context.Context) error) (*HTTPServer, *bytes.Buffer) {
	t.Helper()
	log := new(bytes.Buffer)
	h, err := NewHTTP(src, HTTPConfig{PublicURL: "https://maps.example/maps-service/api/v1/terrain/", Bounds: [4]float64{77, 12, 78, 14}, MinZoom: 12, Check: check, Logger: slog.New(slog.NewJSONHandler(log, nil))})
	if err != nil {
		t.Fatal(err)
	}
	return h, log
}

func httpRead(h http.Handler, method, path, etag string) *httptest.ResponseRecorder {
	w := httptest.NewRecorder()
	r := httptest.NewRequest(method, path, nil)
	r.Header.Set("If-None-Match", etag)
	h.ServeHTTP(w, r)
	return w
}

func TestHTTPActualPNGMetadataAndConditionalAdmission(t *testing.T) {
	admitted := true
	h, _ := httpFixture(t, fixture(100), func(context.Context) error {
		if !admitted {
			return ErrUnavailable
		}
		return nil
	})
	w := httpRead(h, "GET", h.prefix+"capabilities.json", "")
	var c Capabilities
	if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &c) != nil || c.Metadata != h.meta || c.Release != h.meta.Release || c.SourceAccuracy != "unverified" || c.EncodingStepM != .1 || c.Encoding != "mapbox" || c.TileSize != 256 || c.Bounds != h.cfg.Bounds || c.MinZoom != 12 || c.MaxZoom != 14 || c.DEM != h.cfg.PublicURL+h.root+"dem/{z}/{x}/{y}.png" || c.Hillshade != h.cfg.PublicURL+h.root+"hillshade/{z}/{x}/{y}.png" {
		t.Fatal("capability provenance/encoding contract", w.Code, w.Body.String())
	}
	path := h.prefix + h.root + "dem/12/2928/1899.png"
	w = httpRead(h, "GET", path, "")
	img, err := png.Decode(bytes.NewReader(w.Body.Bytes()))
	if err != nil || w.Code != 200 || w.Header().Get("Content-Type") != "image/png" || color.NRGBAModel.Convert(img.At(127, 127)) != (color.NRGBA{R: 1, G: 138, B: 136, A: 255}) {
		t.Fatal("HTTP did not serve independently known100metre PNG", w.Code, err)
	}
	if w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("Access-Control-Allow-Origin") != "*" || w.Header().Get("Access-Control-Allow-Credentials") != "" || w.Header().Get("X-Request-ID") == "" {
		t.Fatal("public transport", w.Header())
	}
	etag := w.Header().Get("ETag")
	for _, method := range []string{"GET", "HEAD"} {
		w = httpRead(h, method, path, etag)
		if w.Code != 304 || w.Body.Len() != 0 {
			t.Fatal("conditional", method, w.Code)
		}
	}
	admitted = false
	for _, p := range []string{path, h.prefix + "capabilities.json"} {
		for _, method := range []string{"GET", "HEAD"} {
			w = httpRead(h, method, p, etag)
			if w.Code != 503 || w.Header().Get("ETag") != "" || w.Header().Get("Cache-Control") != "no-store" || method == "HEAD" && w.Body.Len() != 0 {
				t.Fatal("withdrawal must precede cached/HEAD success", method, w.Code)
			}
		}
	}
}

func TestHTTPPathFootprintAndSafeFailuresBeforeNativeWork(t *testing.T) {
	s := fixture(100)
	h, log := httpFixture(t, s, func(context.Context) error { return nil })
	base := h.prefix + h.root
	for _, tail := range []string{"dem/15/0/0.png", "dem/11/0/0.png", "dem/12/4096/0.png", "dem/12/-1/0.png", "dem/012/2928/1899.png", "dem/12/+2928/1899.png", "dem/12/2928/1899.png?token=PRIVATE-CANARY", "dem/%31%32/2928/1899.png", "dem/12/2928/1899.png/extra", "other/12/2928/1899.png"} {
		if w := httpRead(h, "GET", base+tail, ""); w.Code != 404 || strings.Contains(w.Body.String(), "PRIVATE-CANARY") {
			t.Fatal("invalid path", tail, w.Code)
		}
	}
	if s.calls != 0 {
		t.Fatal("invalid input reached source")
	}
	if w := httpRead(h, "POST", h.prefix+"capabilities.json", ""); w.Code != 405 {
		t.Fatal("write accepted")
	}
	// This otherwise valid world tile lies outside the separately declared cell.
	if w := httpRead(h, "GET", base+"dem/12/0/0.png", ""); w.Code != 503 || s.calls != 0 || bytes.Contains(w.Body.Bytes(), []byte("PNG")) {
		t.Fatal("outside tile became a height", w.Code)
	}
	r := httptest.NewRequest("OPTIONS", h.prefix+"capabilities.json", nil)
	r.Header.Set("Access-Control-Request-Method", "GET")
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 204 {
		t.Fatal("public preflight", w.Code)
	}
	r.Header.Set("Access-Control-Request-Headers", "Authorization")
	w = httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 403 {
		t.Fatal("credentialed preflight", w.Code)
	}
	for _, line := range strings.Split(strings.TrimSpace(log.String()), "\n") {
		var fields map[string]json.RawMessage
		if err := json.Unmarshal([]byte(line), &fields); err != nil {
			t.Fatal("invalid diagnostic", err)
		}
		// A random correlation ID or timestamp can contain a tile digit sequence.
		delete(fields, "request_id")
		delete(fields, "time")
		delete(fields, "duration_seconds")
		raw, err := json.Marshal(fields)
		if err != nil || bytes.Contains(raw, []byte("PRIVATE-CANARY")) || bytes.Contains(raw, []byte("2928")) || bytes.Contains(raw, []byte("maps.example")) {
			t.Fatal("raw path/location/credential entered log")
		}
	}
	for _, key := range []string{"operation", "stage", "request_id", "duration_seconds", "error_kind"} {
		if !strings.Contains(log.String(), `"`+key+`"`) {
			t.Fatal("missing actionable safe context", key)
		}
	}
}

func TestHTTPResponseFenceRefusesRevocationDriftAndVoid(t *testing.T) {
	for _, variant := range []string{"revoked", "drift", "void", "cancelled"} {
		t.Run(variant, func(t *testing.T) {
			s := fixture(100)
			admitted := true
			s.read = func(float64, float64) (float64, bool, error) {
				admitted = variant != "revoked"
				return 100, variant != "void", nil
			}
			s.drift = variant == "drift"
			h, _ := httpFixture(t, s, func(context.Context) error {
				if !admitted {
					return errors.New("SECRET-PRIVATE-EXCEPTION")
				}
				return nil
			})
			r := httptest.NewRequest("GET", h.prefix+h.root+"dem/12/2928/1899.png", nil)
			if variant == "cancelled" {
				ctx, cancel := context.WithCancel(r.Context())
				cancel()
				r = r.WithContext(ctx)
			}
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if w.Code != 503 || w.Header().Get("Content-Type") != "application/json" || strings.Contains(w.Body.String(), "PNG") || strings.Contains(w.Body.String(), "SECRET") {
				t.Fatal("partial/stale source escaped", w.Code, w.Body.String())
			}
		})
	}
}

type blockingHTTPSource struct {
	meta    Metadata
	entered chan struct{}
	release chan struct{}
	reads   atomic.Int32
}

func (s *blockingHTTPSource) Metadata() Metadata { return s.meta }
func (s *blockingHTTPSource) Sample(ctx context.Context, _, _ float64) (float64, bool, error) {
	if s.reads.Add(1) <= 2 {
		s.entered <- struct{}{}
		select {
		case <-s.release:
		case <-ctx.Done():
			return 0, false, ctx.Err()
		}
	}
	return 100, true, nil
}

func TestHTTPBoundedActiveRenderingAndRecovery(t *testing.T) {
	s := &blockingHTTPSource{meta: fixture(100).meta, entered: make(chan struct{}, 2), release: make(chan struct{})}
	h, err := NewHTTP(s, HTTPConfig{PublicURL: "https://maps.example/terrain/", Bounds: [4]float64{77, 12, 78, 14}, MinZoom: 12, Check: func(context.Context) error { return nil }, Logger: slog.New(slog.NewJSONHandler(io.Discard, nil))})
	if err != nil {
		t.Fatal(err)
	}
	// Actual PNG/pixel/render behavior is covered above and in tiles_test.go.
	// This test owns scheduling/admission: do not require 16 full race-instrumented
	// PNG renders to fit into the real two-second request budget on a shared CPU.
	pngTile, err := Render(context.Background(), fixture(100), h.meta.Release, "dem", 12, 2928, 1899)
	if err != nil {
		t.Fatal(err)
	}
	var active, peak atomic.Int32
	h.render = func(ctx context.Context, source Source, _, _ string, _, _, _ int) (Tile, error) {
		n := active.Add(1)
		defer active.Add(-1)
		for observed := peak.Load(); n > observed; observed = peak.Load() {
			if peak.CompareAndSwap(observed, n) {
				break
			}
		}
		if _, _, err := source.Sample(ctx, 77.6, 13); err != nil {
			return Tile{}, err
		}
		return pngTile, nil
	}
	path := h.prefix + h.root + "dem/12/2928/1899.png"
	done := make(chan int, 16)
	for i := 0; i < 16; i++ {
		go func() { done <- httpRead(h, "GET", path, "").Code }()
	}
	defer close(s.release)
	for i := 0; i < 2; i++ {
		<-s.entered
	}
	deadline := time.Now().Add(time.Second)
	for len(h.pending) != 16 && time.Now().Before(deadline) {
		time.Sleep(time.Millisecond)
	}
	if len(h.pending) != 16 {
		t.Fatal("pending fixture did not reach boundary")
	}
	if w := httpRead(h, "GET", path, ""); w.Code != 429 || w.Header().Get("Retry-After") != "1" {
		t.Fatal("capacity boundary", w.Code)
	}
	s.release <- struct{}{}
	s.release <- struct{}{}
	for i := 0; i < 16; i++ {
		if got := <-done; got != 200 {
			t.Fatal("active render", got)
		}
	}
	if w := httpRead(h, "GET", path, ""); w.Code != 200 {
		t.Fatal("capacity did not recover", w.Code)
	}
	if peak.Load() != 2 || active.Load() != 0 {
		t.Fatal("executing renderer bound", peak.Load(), active.Load())
	}
}

func TestHTTPConstructionCannotInventAdmissionOrPaths(t *testing.T) {
	for _, raw := range []string{"https://maps.example/terrain/?x=1", "https://user@maps.example/terrain/", "https://maps.example/a/../terrain/", "https://maps.example/a//terrain/", "http://remote.example/terrain/", "https://maps.example/terrain", "https://maps.example/%61/"} {
		if _, err := NewHTTP(fixture(100), HTTPConfig{PublicURL: raw, Bounds: [4]float64{77, 12, 78, 14}, Check: func(context.Context) error { return nil }}); err == nil {
			t.Fatal("invalid operator URL accepted", raw)
		}
	}
	if _, err := NewHTTP(fixture(100), HTTPConfig{PublicURL: "https://maps.example/terrain/", Bounds: [4]float64{77, 12, 78, 14}}); err == nil {
		t.Fatal("metadata alone established source authority")
	}
}
