package areas

import (
	"bytes"
	"compress/gzip"
	"context"
	"encoding/json"
	"io"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

type editorOwnedBody struct {
	io.Reader
	closed atomic.Int64
}

func (b *editorOwnedBody) Close() error { b.closed.Add(1); return nil }

type editorBlockedBody struct {
	started chan struct{}
	closed  chan struct{}
	once    sync.Once
	reads   sync.Once
}

func (b *editorBlockedBody) Read(_ []byte) (int, error) {
	b.reads.Do(func() { close(b.started) })
	<-b.closed
	return 0, io.EOF
}
func (b *editorBlockedBody) Close() error { b.once.Do(func() { close(b.closed) }); return nil }

func TestEditorClosesBodiesAndCancelledReadersReleaseSlots(t *testing.T) {
	h := EditorHandler(nil)
	for _, tc := range []struct{ path, method, encoding, raw string }{
		{"import", "POST", "", `{}`}, {"import", "GET", "", `{}`}, {"missing", "POST", "", `{}`}, {"import", "POST", "br", `{}`}, {"import", "POST", "gzip", `broken`},
	} {
		body := &editorOwnedBody{Reader: strings.NewReader(tc.raw)}
		r := httptest.NewRequest(tc.method, "/api/v1/area-editor/"+tc.path, nil)
		r.Body = body
		r.Header.Set("Content-Type", "application/json")
		if tc.encoding != "" {
			r.Header.Set("Content-Encoding", tc.encoding)
		}
		h.ServeHTTP(httptest.NewRecorder(), r)
		if body.closed.Load() != 1 {
			t.Fatal("body not closed exactly once", tc.path, body.closed.Load())
		}
	}
	for attempt := 0; attempt < 10; attempt++ {
		var cancel []context.CancelFunc
		var done []chan struct{}
		for i := 0; i < 2; i++ {
			body := &editorBlockedBody{started: make(chan struct{}), closed: make(chan struct{})}
			ctx, stop := context.WithCancel(context.Background())
			cancel = append(cancel, stop)
			finished := make(chan struct{})
			done = append(done, finished)
			r := httptest.NewRequest("POST", "/api/v1/area-editor/import", nil).WithContext(ctx)
			r.Body = body
			r.Header.Set("Content-Type", "application/json")
			go func() { defer close(finished); h.ServeHTTP(httptest.NewRecorder(), r) }()
			select {
			case <-body.started:
			case <-time.After(time.Second):
				t.Fatal("body read did not start")
			}
		}
		r := httptest.NewRequest("POST", "/api/v1/area-editor/import", strings.NewReader(`{}`))
		r.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 429 {
			t.Fatal("slots not held", w.Code)
		}
		for _, stop := range cancel {
			stop()
		}
		for _, finished := range done {
			select {
			case <-finished:
			case <-time.After(time.Second):
				t.Fatal("cancelled reader/slot leaked")
			}
		}
		r = httptest.NewRequest("POST", "/api/v1/area-editor/import", strings.NewReader(`{}`))
		r.Header.Set("Content-Type", "application/json")
		w = httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code == 429 {
			t.Fatal("cancelled slots did not recover")
		}
	}
}

func TestEditorExplicitImportAndInertAuthority(t *testing.T) {
	document := `{"name":"ಕನ್ನಡ é","address":{"formatted":"<script>literal</script>"},"attributes":{"__proto__":{"admin":true},"zero":0,"decimal":0.12345678901234567890123456789,"false":false,"null":null},"geometry":{"type":"Polygon","coordinates":[[[77.6,12.97],[77.61,12.97],[77.61,12.98],[77.6,12.97]]]}}`
	good := `{"format":"maps-area-v1","crs":"EPSG:4326","document":` + document + `}`
	d, err := DecodeImport(strings.NewReader(good))
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(metadataFields(d.JSON()), `0.12345678901234567890123456789`) {
		t.Fatal("decimal spelling lost")
	}
	if !strings.Contains(string(d.JSON()), `"__proto__"`) {
		t.Fatal("inert field lost")
	}
	for _, raw := range []string{strings.Replace(good, `"EPSG:4326"`, `"EPSG:3857"`, 1), strings.Replace(good, `"format":"maps-area-v1"`, `"format":"maps-area-v1","format":"maps-area-v1"`, 1), strings.Replace(good, `"document":`, `"owner":"admin","document":`, 1), strings.Replace(good, `"name":`, `"visibility":"public","name":`, 1), strings.Replace(good, `"coordinates":`, `"crs":"EPSG:4326","coordinates":`, 1), `{"type":"FeatureCollection","features":[]}`} {
		if _, err = DecodeImport(strings.NewReader(raw)); err == nil {
			t.Fatal("accepted unsupported envelope")
		}
	}
}

func TestEditorHTTPBudgetsEncodingRefusalAndReadOnlyRoutes(t *testing.T) {
	h := EditorHandler(nil)
	invoke := func(path, method, encoding string, b []byte, known bool) *httptest.ResponseRecorder {
		r := httptest.NewRequest(method, path, bytes.NewReader(b))
		r.Header.Set("Content-Type", "application/json")
		if encoding != "" {
			r.Header.Set("Content-Encoding", encoding)
		}
		if !known {
			r.ContentLength = -1
		}
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w
	}
	for _, known := range []bool{true, false} {
		w := invoke("/api/v1/area-editor/import", "POST", "", bytes.Repeat([]byte(" "), RequestBytes+1), known)
		if w.Code != 413 {
			t.Fatal("raw cap", known, w.Code)
		}
	}
	var zipped bytes.Buffer
	gz := gzip.NewWriter(&zipped)
	_, _ = gz.Write(bytes.Repeat([]byte(" "), RequestBytes+1))
	_ = gz.Close()
	// Compressed request bodies are unsupported: a small body that would
	// expand past the limit is refused 415 without being decoded.
	w := invoke("/api/v1/area-editor/import", "POST", "gzip", zipped.Bytes(), true)
	if w.Code != 415 || !strings.Contains(w.Body.String(), "UNSUPPORTED_MEDIA_TYPE") {
		t.Fatal("compressed body admitted", w.Code, w.Body.String())
	}
	for _, c := range []struct {
		path, method, encoding string
		status                 int
	}{{"/api/v1/area-editor/import", "GET", "", 405}, {"/api/v1/areas", "POST", "", 404}, {"/api/v1/area-editor/repair?url=https://invalid", "POST", "", 404}, {"/api/v1/area-editor/import", "POST", "br", 415}, {"/api/v1/area-editor/import", "POST", "identity", 415}} {
		w = invoke(c.path, c.method, c.encoding, []byte("{}"), true)
		if w.Code != c.status {
			t.Fatal(c, w.Code)
		}
		if w.Header().Get("Cache-Control") != "no-store" {
			t.Fatal("private input caching")
		}
	}
	raw := `{"format":"maps-area-v1","crs":"EPSG:4326","document":{"name":"draft","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[77.6,12.97],[77.61,12.97],[77.61,12.98],[77.6,12.97]]]}}}`
	w = invoke("/api/v1/area-editor/import", "POST", "", []byte(raw), true)
	if w.Code != 200 {
		t.Fatal(w.Code, w.Body.String())
	}
	var result EditorResult
	if json.Unmarshal(w.Body.Bytes(), &result) != nil || result.Summary != nil {
		t.Fatal("import pretended validation")
	}
}
