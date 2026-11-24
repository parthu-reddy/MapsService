package identity

import (
	"bytes"
	"compress/gzip"
	"context"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestJavaGuardAreaBodyAdmissionPrecedesAuthority(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	const limit = 10_000_000 // config/contracts/limits.v1.json
	testCases := []struct {
		name, method, path, encoding string
		admit                        func(http.ResponseWriter, *http.Request) bool
		size, status                 int
		knownLength, anonymous       bool
		wantAuthority                int32
	}{
		{"editor/raw/under", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, limit - 1, 204, false, false, 1},
		{"editor/raw/limit", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, limit, 204, true, false, 1},
		{"editor/raw/known-overflow", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, limit + 1, 413, true, false, 0},
		{"editor/raw/streamed-overflow", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, limit + 1, 413, false, false, 0},
		{"editor/gzip/under", "POST", "/api/v1/area-editor/import", "gzip", areas.AdmitEditorBody, limit - 1, 204, true, false, 1},
		{"editor/gzip/limit", "POST", "/api/v1/area-editor/import", "gzip", areas.AdmitEditorBody, limit, 204, true, false, 1},
		{"editor/gzip/expanded-overflow", "POST", "/api/v1/area-editor/repair", "gzip", areas.AdmitEditorBody, limit + 1, 413, true, false, 0},
		{"editor/gzip/no-session", "POST", "/api/v1/area-editor/import", "gzip", areas.AdmitEditorBody, 64, 401, true, true, 0},
		{"saved/create/overflow", "POST", "/api/v1/areas", "", areas.AdmitSavedBody, limit + 1, 413, true, false, 0},
		{"saved/replace/overflow", "PUT", "/api/v1/areas/11111111-1111-4111-8111-111111111111", "", areas.AdmitSavedBody, limit + 1, 413, false, false, 0},
		{"saved/gzip/still-unsupported", "POST", "/api/v1/areas", "gzip", areas.AdmitSavedBody, 64, 415, true, false, 0},
	}
	for _, tc := range testCases {
		t.Run(tc.name, func(t *testing.T) {
			payload := strings.Repeat(" ", tc.size-1) + "x"
			var wire io.Reader = strings.NewReader(payload)
			wireSize := tc.size
			if tc.encoding == "gzip" {
				var compressed bytes.Buffer
				zw := gzip.NewWriter(&compressed)
				if _, err := io.WriteString(zw, payload); err != nil {
					t.Fatal(err)
				}
				if err := zw.Close(); err != nil {
					t.Fatal(err)
				}
				wireSize, wire = compressed.Len(), &compressed
			}
			relayCookie := cookie
			if tc.anonymous {
				relayCookie = ""
			}
			r := peerRequest(f, a, tc.method, tc.path, relayCookie)
			r.Body = io.NopCloser(wire)
			r.ContentLength = -1
			if tc.knownLength {
				r.ContentLength = int64(wireSize)
			}
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("Origin", a.config.PublicOrigin)
			r.Header.Set("X-CSRF-Token", state.CSRF)
			if tc.encoding != "" {
				r.Header.Set("Content-Encoding", tc.encoding)
			}
			calls := 0
			downstream := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				calls++
				defer r.Body.Close()
				got, err := io.ReadAll(r.Body)
				if err != nil || string(got) != payload || r.Header.Get("Content-Encoding") != "" || r.ContentLength != int64(tc.size) {
					t.Error("admitted body did not reach the handler intact and decoded")
				}
				w.WriteHeader(http.StatusNoContent)
			})
			before := f.calls.Load()
			w := httptest.NewRecorder()
			a.GuardWithBodyAdmission(downstream, tc.admit).ServeHTTP(w, r)
			wantCalls := 0
			if tc.status == http.StatusNoContent {
				wantCalls = 1
			}
			if delta := f.calls.Load() - before; w.Code != tc.status || calls != wantCalls || delta != tc.wantAuthority {
				t.Fatalf("status=%d domain=%d authority=%d; want %d/%d/%d", w.Code, calls, delta, tc.status, wantCalls, tc.wantAuthority)
			}
			if tc.status == http.StatusRequestEntityTooLarge && (!strings.Contains(w.Body.String(), `"code":"PAYLOAD_TOO_LARGE"`) || w.Header().Get("Cache-Control") != "private, no-store" || w.Header().Get("X-Request-ID") == "") {
				t.Fatal("overflow response lost its code, privacy policy or request correlation")
			}
		})
	}
}

// The Java authority is the existing protocol fixture over actual mTLS;
// the repository is mocked. The production Go Guard and area transport run.
type javaAreaRepository struct {
	areas.Repository
	calls                           int
	expectedIssuer, expectedSubject string
}

func (s *javaAreaRepository) GetSavedView(_ context.Context, p access.Identity, id string) (areas.SavedView, error) {
	s.calls++
	issuer, subject, mfa, expires := p.Authority()
	if issuer != s.expectedIssuer || subject != s.expectedSubject || mfa || !time.Now().Before(expires) {
		return areas.SavedView{}, access.ErrUnauthenticated
	}
	return areas.SavedView{ID: id, Revision: 1, Lifecycle: "active", ETag: `"area:` + id + `:1"`, DocumentJSON: `{"name":"permitted-native-wire"}`, DocumentSHA256: strings.Repeat("a", 64)}, nil
}
func (s *javaAreaRepository) Create(_ context.Context, p access.Identity, key string, d areas.Document) (access.Receipt, error) {
	s.calls++
	return access.Receipt{ResourceID: "11111111-1111-4111-8111-111111111111", Revision: 1}, nil
}
func TestJavaGuardComposesSavedAreaTransportWithoutHeaderAuthority(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	repo := &javaAreaRepository{expectedIssuer: a.config.Identity.Authority, expectedSubject: state.Subject}
	domain := areas.SavedHandler(repo, func(r *http.Request) access.Identity {
		p, err := a.Resolve(r)
		if err != nil {
			return nil
		}
		return p
	})
	handler := a.GuardWithBodyAdmission(domain, areas.AdmitSavedBody)
	const path = "/api/v1/areas/11111111-1111-4111-8111-111111111111"
	before := f.calls.Load()
	w := httptest.NewRecorder()
	r := peerRequest(f, a, "GET", path, cookie)
	r.Header.Set("Origin", a.config.PublicOrigin)
	handler.ServeHTTP(w, r)
	if w.Code != 200 || repo.calls != 1 || f.calls.Load() != before+1 || !strings.Contains(w.Body.String(), "permitted-native-wire") {
		t.Fatal("saved representation did not reuse one current trusted decision", w.Code, repo.calls)
	}
	for _, origins := range [][]string{{"https://foreign.test"}, {"null"}, {a.config.PublicOrigin, a.config.PublicOrigin}} {
		w = httptest.NewRecorder()
		r = peerRequest(f, a, "GET", path, cookie)
		r.Header["Origin"] = origins
		before = f.calls.Load()
		handler.ServeHTTP(w, r)
		if w.Code != 403 || repo.calls != 1 || f.calls.Load() != before {
			t.Fatal("invalid origin reached current authority or the private area handler", w.Code)
		}
		if w.Header().Get("Cache-Control") != "private, no-store" || w.Header().Get("Access-Control-Allow-Origin") != "" {
			t.Fatal("origin refusal changed the private response contract")
		}
	}
	w = httptest.NewRecorder()
	r = peerRequest(f, a, "GET", path, cookie)
	r.Header.Set("X-User-Id", "forged")
	handler.ServeHTTP(w, r)
	if w.Code != 403 || repo.calls != 1 {
		t.Fatal("identity header was accepted", w.Code, repo.calls)
	}
	document := `{"name":"contract","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[77,12],[77.1,12],[77.1,12.1],[77,12.1],[77,12]]]}}`
	request := func(origin, csrf string) *http.Request {
		r := peerRequest(f, a, "POST", "/api/v1/areas", cookie)
		r.Body = io.NopCloser(strings.NewReader(document))
		r.ContentLength = int64(len(document))
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("Origin", origin)
		r.Header.Set("X-CSRF-Token", csrf)
		r.Header.Set("Idempotency-Key", "java-area-contract-key-0001")
		return r
	}
	for _, tc := range []struct{ origin, csrf string }{{"https://foreign.test", state.CSRF}, {a.config.PublicOrigin, ""}} {
		w = httptest.NewRecorder()
		handler.ServeHTTP(w, request(tc.origin, tc.csrf))
		if w.Code != 403 || repo.calls != 1 {
			t.Fatal("saved mutation bypassed Origin/CSRF", w.Code, repo.calls)
		}
	}
	w = httptest.NewRecorder()
	before = f.calls.Load()
	handler.ServeHTTP(w, request(a.config.PublicOrigin, state.CSRF))
	if w.Code != 200 || repo.calls != 3 || f.calls.Load() != before+1 {
		t.Fatal("saved mutation repeated authority or skipped reauthorised acknowledgement", w.Code, repo.calls)
	}
	w = httptest.NewRecorder()
	r = peerRequest(f, a, "GET", path, "")
	handler.ServeHTTP(w, r)
	if w.Code != 401 || repo.calls != 3 {
		t.Fatal("anonymous request created area authority", w.Code, repo.calls)
	}
	f.unavailable.Store(true)
	w = httptest.NewRecorder()
	handler.ServeHTTP(w, peerRequest(f, a, "GET", path, cookie))
	if w.Code != 503 || repo.calls != 3 {
		t.Fatal("authority failure reached saved area repository", w.Code, repo.calls)
	}
}

func TestJavaPublicWrapperDoesNotResolveHumanTerrainAuthority(t *testing.T) {
	f, a, _, cookie, _ := adapterFixture(t)
	before := f.calls.Load()
	calls := 0
	h := a.Wrap(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { calls++; w.WriteHeader(200) }))
	for _, value := range []string{"", cookie} {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, peerRequest(f, a, "GET", "/terrain/capabilities.json", value))
		if w.Code != 200 {
			t.Fatal("public terrain peer refused", w.Code)
		}
	}
	if calls != 2 || f.calls.Load() != before {
		t.Fatal("Public terrain resolved human authority")
	}
}
