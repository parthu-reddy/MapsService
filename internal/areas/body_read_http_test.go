package areas

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
)

// cutBody yields a prefix and then fails as a dropped upstream connection does: Go's
// server cancels the request context and the chunked reader returns ErrUnexpectedEOF.
type cutBody struct {
	prefix []byte
	cancel context.CancelFunc
}

func (b *cutBody) Read(p []byte) (int, error) {
	if len(b.prefix) > 0 {
		n := copy(p, b.prefix)
		b.prefix = b.prefix[n:]
		return n, nil
	}
	if b.cancel != nil {
		b.cancel()
	}
	return 0, io.ErrUnexpectedEOF
}
func (b *cutBody) Close() error { return nil }

func dependencyStages(t *testing.T, logs string) []string {
	t.Helper()
	var stages []string
	for _, line := range strings.Split(strings.TrimSpace(logs), "\n") {
		var record map[string]any
		if json.Unmarshal([]byte(line), &record) == nil && record["msg"] == "dependency_failed" {
			if record["operation"] != "area_mutation" {
				t.Fatalf("body-read diagnostic has operation %v", record["operation"])
			}
			stages = append(stages, record["stage"].(string)+"/"+record["error_kind"].(string))
		}
	}
	return stages
}

// A failed body read is the client's transfer, not the revision write: it is labelled
// request_body_read when the connection went away and answered 400 when it did not.
// Separate from the status tables because it asserts the diagnostic stage contract.
func TestAreaBodyReadFailuresAreNotLabelledAsTheWrite(t *testing.T) {
	const id = savedHTTPID
	repairTag := `"area-repair:` + strings.Repeat("a", 64) + `"`
	identity := func(*http.Request) access.Identity { return replacementPrincipal{} }
	// Control: once the body has arrived, a failing write keeps the write's label.
	t.Run("saved create write failure", func(t *testing.T) {
		repo := &savedHTTPRepository{fail: context.DeadlineExceeded}
		var logs bytes.Buffer
		w := httptest.NewRecorder()
		server.HandlerWithTelemetry("spatial", SavedHandler(repo, identity), nil, httpapi.NewTelemetry("spatial", &logs)).
			ServeHTTP(w, savedHTTPRequest("POST", "/api/v1/areas", savedHTTPDocument))
		if stages := dependencyStages(t, logs.String()); w.Code != 504 || repo.calls != 1 || len(stages) != 1 || stages[0] != "area_revision_write/deadline_exceeded" {
			t.Fatalf("status %d calls %d diagnostics %v, want 504 and one area_revision_write/deadline_exceeded", w.Code, repo.calls, stages)
		}
	})
	for _, tc := range []struct {
		name, method, path string
		headers            map[string]string
		handler            http.Handler
		repository         *savedHTTPRepository
	}{
		{"saved create", "POST", "/api/v1/areas", nil, nil, &savedHTTPRepository{}},
		{"saved archive", "POST", "/api/v1/areas/" + id + "/archive", map[string]string{"If-Match": `"area:` + id + `:1"`}, nil, &savedHTTPRepository{}},
		{"replacement", "PUT", "/api/v1/areas/" + id, map[string]string{"If-Match": `"area:` + id + `:1"`}, ReplacementHandler(Repository{}, identity), nil},
		{"repair", "POST", "/api/v1/areas/repair", map[string]string{"If-Repair-Match": repairTag}, RepairHandler(Repository{}, func(*http.Request) access.Identity { return repairPrincipal{} }), nil},
	} {
		for _, dropped := range []bool{true, false} {
			name := tc.name + map[bool]string{true: " connection dropped", false: " stream cut"}[dropped]
			t.Run(name, func(t *testing.T) {
				handler := tc.handler
				if tc.repository != nil {
					handler = SavedHandler(tc.repository, identity)
				}
				ctx, cancel := context.WithCancel(context.Background())
				defer cancel()
				body := &cutBody{prefix: []byte(`{"name":"cut`)}
				if dropped {
					body.cancel = cancel
				}
				r := httptest.NewRequest(tc.method, tc.path, nil).WithContext(ctx)
				r.Body, r.ContentLength = body, -1
				r.Header.Set("Content-Type", "application/json")
				r.Header.Set("Idempotency-Key", "body-read-contract-0001")
				for k, v := range tc.headers {
					r.Header.Set(k, v)
				}
				var logs bytes.Buffer
				w := httptest.NewRecorder()
				server.HandlerWithTelemetry("spatial", handler, nil, httpapi.NewTelemetry("spatial", &logs)).ServeHTTP(w, r)
				stages := dependencyStages(t, logs.String())
				if tc.repository != nil && tc.repository.calls != 0 {
					t.Fatalf("a failed body read reached the repository %d times", tc.repository.calls)
				}
				if dropped {
					if w.Code != 499 || len(stages) != 1 || stages[0] != "request_body_read/context_canceled" {
						t.Fatalf("status %d diagnostics %v, want 499 and one request_body_read/context_canceled", w.Code, stages)
					}
					return
				}
				if w.Code != 400 || !strings.Contains(w.Body.String(), `"MALFORMED_REQUEST"`) || len(stages) != 0 {
					t.Fatalf("status %d diagnostics %v body %s, want the client's 400 MALFORMED_REQUEST without a dependency diagnostic", w.Code, stages, w.Body.String())
				}
			})
		}
	}
}
