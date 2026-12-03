package areas

import (
	"bytes"
	"compress/gzip"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type replacementPrincipal struct{}

func (replacementPrincipal) Authority() (string, string, bool, time.Time) {
	return "urn:owned-replacement-test", "a", true, time.Now().Add(time.Hour)
}

func TestReplacementTransportRejectsBeforeRepositoryWork(t *testing.T) {
	const id = "11111111-1111-4111-8111-111111111111"
	const base = "/api/v1/areas/" + id
	for _, tc := range []struct {
		name, method, path, tag, body, encoding string
		status                                  int
	}{
		{"missing-patch-precondition", "PATCH", base, "", `{}`, "", 428},
		{"missing-put-precondition", "PUT", base, "", `{}`, "", 428},
		{"cross-resource-tag", "PATCH", base, `"area:22222222-2222-4222-8222-222222222222:1"`, `{}`, "", 400},
		{"unknown-query", "PATCH", base + "?role=admin", "", `{}`, "", 400},
		{"wrong-method", "POST", base, "", `{}`, "", 405},
		{"wrong-path", "PATCH", base + "/history", "", `{}`, "", 404},
		{"incomplete-document", "PATCH", base, `"area:` + id + `:1"`, `{}`, "", 400},
		{"malformed-gzip-document", "PATCH", base, `"area:` + id + `:1"`, `{}`, "gzip", 400},
		{"compressed-expands-past-limit", "PATCH", base, `"area:` + id + `:1"`, gzipString(t, strings.Repeat(" ", RequestBytes+1)), "gzip", 413},
		{"unknown-coding", "PATCH", base, `"area:` + id + `:1"`, `{}`, "br", 415},
		{"oversized-document", "PATCH", base, `"area:` + id + `:1"`, strings.Repeat(" ", RequestBytes+1), "", 413},
	} {
		t.Run(tc.name, func(t *testing.T) {
			// A nil repository has no DB: every listed refusal must precede
			// authority, geometry or SQL work, rather than panic or mutate.
			calls := 0
			h := ReplacementHandler(Repository{}, func(*http.Request) access.Identity { calls++; return replacementPrincipal{} })
			r := httptest.NewRequest(tc.method, tc.path, strings.NewReader(tc.body))
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("If-Match", tc.tag)
			r.Header.Set("Content-Encoding", tc.encoding)
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			var envelope httpapi.ErrorEnvelope
			if w.Code != tc.status || json.Unmarshal(w.Body.Bytes(), &envelope) != nil || envelope.Error.Code == "" || calls > 1 || w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatal(w.Code, w.Body.String(), calls)
			}
		})
	}
	r := httptest.NewRequest("PATCH", base, strings.NewReader(`{}`))
	r.Header.Set("X-User-ID", "a")
	r.Header.Set("Authorization", "must-not-create-principal")
	w := httptest.NewRecorder()
	ReplacementHandler(Repository{}, nil).ServeHTTP(w, r)
	if w.Code != 401 {
		t.Fatal("untrusted headers created authority", w.Code)
	}
}

func gzipString(t *testing.T, payload string) string {
	t.Helper()
	var out bytes.Buffer
	z := gzip.NewWriter(&out)
	if _, err := z.Write([]byte(payload)); err != nil || z.Close() != nil {
		t.Fatal("gzip fixture", err)
	}
	return out.String()
}
