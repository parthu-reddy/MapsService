package areapublication

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
)

type guardIdentity struct{}

func (guardIdentity) Authority() (string, string, bool, time.Time) {
	return "fixture", "publisher", true, time.Now().Add(time.Hour)
}
func TestPublicationTransportRejectsUntrustedMalformedCommandsBeforeStorage(t *testing.T) {
	const id = "12345678-1234-4123-8123-123456789abc"
	h := Handler(Service{}, func(*http.Request) access.Identity { return guardIdentity{} })
	for _, c := range []struct {
		method, path, body, tag, media string
		want                           int
	}{
		{"POST", "/api/v1/areas/" + id + "/publish", "{}", "", "application/json", 428},
		{"POST", "/api/v1/areas/" + id + "/publish", "{}", "*", "application/json", 400},
		{"POST", "/api/v1/areas/" + id + "/publish", "null", `"area:` + id + `:1"`, "application/json", 400},
		{"POST", "/api/v1/areas/" + id + "/publish", `{"visibility":"public"}`, `"area:` + id + `:1"`, "application/json", 400},
		{"POST", "/api/v1/areas/" + id + "/withdraw", strings.Repeat(" ", 257), `"area:` + id + `:1"`, "application/json", 413},
		{"POST", "/api/v1/areas/" + id + "/withdraw", "{}", `"area:` + id + `:1"`, "text/plain", 415},
		{"GET", "/api/v1/areas/" + id + "/publication?after=forged", "", "", "", 400},
		{"GET", "/api/v1/areas/" + id + "/publication?after=x&after=y", "", "", "", 400},
		{"GET", "/api/v1/areas/" + id + "/publication?owner=me", "", "", "", 400},
		{"PUT", "/api/v1/areas/" + id + "/publication", "", "", "", 405},
	} {
		r := httptest.NewRequest(c.method, c.path, strings.NewReader(c.body))
		r.Header.Set("If-Match", c.tag)
		r.Header.Set("Content-Type", c.media)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != c.want || w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("X-Content-Type-Options") != "nosniff" {
			t.Fatal(c.path, w.Code, w.Body.String())
		}
	}
	unauth := Handler(Service{}, nil)
	r := httptest.NewRequest("POST", "/api/v1/areas/"+id+"/publish", strings.NewReader("{}"))
	r.Header.Set("X-User-Role", "publisher")
	r.Header.Set("Authorization", "forged")
	w := httptest.NewRecorder()
	unauth.ServeHTTP(w, r)
	if w.Code != 401 {
		t.Fatal("caller headers created identity", w.Code)
	}
}

// droppedBody yields a prefix, then fails as a dropped connection does: the server
// cancels the request context and the body read returns ErrUnexpectedEOF.
type droppedBody struct {
	prefix []byte
	cancel context.CancelFunc
}

func (b *droppedBody) Read(p []byte) (int, error) {
	if len(b.prefix) > 0 {
		n := copy(p, b.prefix)
		b.prefix = b.prefix[n:]
		return n, nil
	}
	b.cancel()
	return 0, io.ErrUnexpectedEOF
}
func (b *droppedBody) Close() error { return nil }

// A command body that never arrived is labelled request_body_read, not area_publication_write.
// Separate from the status table because it asserts the diagnostic stage contract.
func TestPublicationBodyReadFailureIsNotLabelledAsTheWrite(t *testing.T) {
	const id = "12345678-1234-4123-8123-123456789abc"
	for _, action := range []string{"publish", "withdraw"} {
		ctx, cancel := context.WithCancel(context.Background())
		r := httptest.NewRequest("POST", "/api/v1/areas/"+id+"/"+action, nil).WithContext(ctx)
		r.Body, r.ContentLength = &droppedBody{prefix: []byte(`{"vis`), cancel: cancel}, -1
		r.Header.Set("If-Match", `"area:`+id+`:1"`)
		r.Header.Set("Content-Type", "application/json")
		var logs bytes.Buffer
		w := httptest.NewRecorder()
		h := Handler(Service{}, func(*http.Request) access.Identity { return guardIdentity{} })
		server.HandlerWithTelemetry("spatial", h, nil, httpapi.NewTelemetry("spatial", &logs)).ServeHTTP(w, r)
		cancel()
		var stages []string
		for _, line := range strings.Split(strings.TrimSpace(logs.String()), "\n") {
			var record map[string]any
			if json.Unmarshal([]byte(line), &record) == nil && record["msg"] == "dependency_failed" {
				stages = append(stages, record["operation"].(string)+"/"+record["stage"].(string)+"/"+record["error_kind"].(string))
			}
		}
		if w.Code != 499 || len(stages) != 1 || stages[0] != "area_mutation/request_body_read/context_canceled" {
			t.Fatalf("%s: status %d diagnostics %v, want 499 and one area_mutation/request_body_read/context_canceled", action, w.Code, stages)
		}
	}
}
