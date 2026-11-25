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

type countedBody struct {
	r    io.Reader
	read *int64
}

func (c countedBody) Read(p []byte) (int, error) {
	n, err := c.r.Read(p)
	*c.read += int64(n)
	return n, err
}
func (countedBody) Close() error { return nil }

func gzipBytes(t *testing.T, payload []byte) []byte {
	t.Helper()
	var compressed bytes.Buffer
	zw := gzip.NewWriter(&compressed)
	if _, err := zw.Write(payload); err != nil {
		t.Fatal(err)
	}
	if err := zw.Close(); err != nil {
		t.Fatal(err)
	}
	return compressed.Bytes()
}

// areaBodyRequest builds a browser-shaped area mutation whose body records the
// bytes the edge consumes. knownLength=false sends it without Content-Length.
func areaBodyRequest(f *javaFixture, a *JavaAdapter, method, path, cookie, csrf, encoding string, wire []byte, knownLength bool, read *int64) *http.Request {
	r := peerRequest(f, a, method, path, cookie)
	r.Body = countedBody{bytes.NewReader(wire), read}
	r.ContentLength = -1
	if knownLength {
		r.ContentLength = int64(len(wire))
	}
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("Origin", a.config.PublicOrigin)
	r.Header.Set("X-CSRF-Token", csrf)
	if encoding != "" {
		r.Header.Set("Content-Encoding", encoding)
	}
	return r
}

// Pre-authority admission is header-only: refusals before identity read zero
// body bytes, and admitted bodies reach the domain handler unread and unchanged.
func TestJavaGuardAreaAdmissionIsHeaderOnlyBeforeAuthority(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	const limit = areas.RequestBytes // config/contracts/limits.v1.json
	raw := func(n int) []byte { return []byte(strings.Repeat(" ", n-1) + "x") }
	testCases := []struct {
		name, method, path, encoding string
		admit                        func(http.ResponseWriter, *http.Request) bool
		wire                         []byte
		knownLength, anonymous       bool
		status                       int
		wantAuthority                int32
	}{
		{"editor/raw/under", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, raw(limit - 1), true, false, 204, 1},
		{"editor/raw/limit", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, raw(limit), true, false, 204, 1},
		{"editor/raw/declared-overflow", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, raw(limit + 1), true, false, 413, 0},
		{"editor/gzip/refused-before-authority", "POST", "/api/v1/area-editor/import", "gzip", areas.AdmitEditorBody, gzipBytes(t, raw(limit)), true, false, 415, 0},
		{"editor/identity/refused-before-authority", "POST", "/api/v1/area-editor/validate", "identity", areas.AdmitEditorBody, raw(64), true, false, 415, 0},
		{"editor/anonymous/gzip-refused", "POST", "/api/v1/area-editor/validate", "gzip", areas.AdmitEditorBody, gzipBytes(t, raw(limit)), true, true, 415, 0},
		{"editor/anonymous/within-limit", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, raw(limit), true, true, 401, 0},
		{"editor/anonymous/streamed-overflow", "POST", "/api/v1/area-editor/validate", "", areas.AdmitEditorBody, raw(limit + 1), false, true, 401, 0},
		{"editor/anonymous/declared-overflow", "POST", "/api/v1/area-editor/repair", "", areas.AdmitEditorBody, raw(limit + 1), true, true, 413, 0},
		{"saved/create/declared-overflow", "POST", "/api/v1/areas", "", areas.AdmitSavedBody, raw(limit + 1), true, false, 413, 0},
		{"saved/replace/declared-overflow", "PUT", "/api/v1/areas/11111111-1111-4111-8111-111111111111", "", areas.AdmitSavedBody, raw(limit + 1), true, false, 413, 0},
		{"saved/gzip/still-unsupported", "POST", "/api/v1/areas", "gzip", areas.AdmitSavedBody, gzipBytes(t, raw(64)), true, false, 415, 0},
		{"saved/anonymous/within-limit", "POST", "/api/v1/areas", "", areas.AdmitSavedBody, raw(limit), true, true, 401, 0},
	}
	for _, tc := range testCases {
		t.Run(tc.name, func(t *testing.T) {
			relayCookie := cookie
			if tc.anonymous {
				relayCookie = ""
			}
			var read int64
			r := areaBodyRequest(f, a, tc.method, tc.path, relayCookie, state.CSRF, tc.encoding, tc.wire, tc.knownLength, &read)
			calls, readBeforeDomain := 0, int64(-1)
			downstream := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				calls++
				readBeforeDomain = read
				got, err := io.ReadAll(r.Body)
				if err != nil || !bytes.Equal(got, tc.wire) || r.Header.Get("Content-Encoding") != tc.encoding {
					t.Error("admitted body did not reach the handler unchanged")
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
			if calls == 1 && readBeforeDomain != 0 {
				t.Fatalf("guard consumed %d body bytes before the domain handler", readBeforeDomain)
			}
			if calls == 0 && read != 0 {
				t.Fatalf("refusal before the domain handler consumed %d body bytes", read)
			}
			if tc.status == http.StatusRequestEntityTooLarge && (!strings.Contains(w.Body.String(), `"code":"PAYLOAD_TOO_LARGE"`) || w.Header().Get("Cache-Control") != "private, no-store" || w.Header().Get("X-Request-ID") == "") {
				t.Fatal("overflow response lost its code, privacy policy or request correlation")
			}
		})
	}
}

func TestJavaGuardBodyAdmissionIsHeaderOnlyAcrossDomains(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	for _, tc := range []struct {
		name, path string
		limit      int64
	}{
		{"metadata", "/api/v1/metadata/records", 65536},
		{"spatial-relation", "/api/v1/spatial/relations", 1048576},
		{"resource-grant", "/api/v1/resource-grants/area/11111111-1111-4111-8111-111111111111", 4096},
		{"export-job", "/api/v1/resources/11111111-1111-4111-8111-111111111111/export-jobs", 0},
		{"saved-route", "/api/v1/saved-routes", 4096},
		{"saved-route-annotation", "/api/v1/saved-routes/11111111-1111-4111-8111-111111111111/annotations", 400000},
		{"road-selection", "/api/v1/roads/preview", 65536},
		{"road-metadata", "/api/v1/road-metadata/records", 65536},
	} {
		t.Run(tc.name, func(t *testing.T) {
			for _, overflow := range []bool{false, true} {
				name, size, wantStatus, wantAuthority, wantDomain := "exact-limit", tc.limit, 204, int32(1), 1
				if overflow {
					name, size, wantStatus, wantAuthority, wantDomain = "declared-overflow", tc.limit+(1<<20), 413, 0, 0
				}
				t.Run(name, func(t *testing.T) {
					wire := bytes.Repeat([]byte(" "), int(size))
					var read int64
					r := areaBodyRequest(f, a, "POST", tc.path, cookie, state.CSRF, "", wire, true, &read)
					domainCalls, readBeforeDomain := 0, int64(-1)
					downstream := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
						domainCalls++
						readBeforeDomain = read
						got, err := io.ReadAll(r.Body)
						if err != nil || !bytes.Equal(got, wire) {
							t.Error("admitted body changed before the domain handler")
						}
						w.WriteHeader(http.StatusNoContent)
					})
					before := f.calls.Load()
					w := httptest.NewRecorder()
					a.GuardBody(downstream, tc.limit).ServeHTTP(w, r)
					if delta := f.calls.Load() - before; w.Code != wantStatus || domainCalls != wantDomain || delta != wantAuthority {
						t.Fatalf("status=%d domain=%d authority=%d; want %d/%d/%d", w.Code, domainCalls, delta, wantStatus, wantDomain, wantAuthority)
					}
					if domainCalls == 1 && readBeforeDomain != 0 {
						t.Fatalf("guard consumed %d bytes before domain admission", readBeforeDomain)
					}
					if domainCalls == 0 {
						if read != 0 {
							t.Fatalf("declared overflow consumed %d bytes before refusal", read)
						}
						if !strings.Contains(w.Body.String(), `"code":"PAYLOAD_TOO_LARGE"`) || w.Header().Get("Cache-Control") != "private, no-store" || w.Header().Get("X-Request-ID") == "" {
							t.Fatal("overflow response lost its code, privacy policy or request correlation")
						}
					}
				})
			}
		})
	}

	t.Run("streamed-overflow-remains-domain-owned", func(t *testing.T) {
		const limit = int64(65536)
		wire := bytes.Repeat([]byte(" "), int(limit)+(1<<20))
		var read int64
		r := areaBodyRequest(f, a, "POST", "/api/v1/metadata/records", cookie, state.CSRF, "", wire, false, &read)
		before := f.calls.Load()
		w := httptest.NewRecorder()
		a.GuardBody(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if read != 0 {
				t.Error("guard read a streamed body before authority")
			}
			_, _ = io.CopyN(io.Discard, r.Body, limit+1)
			http.Error(w, "domain refusal", http.StatusRequestEntityTooLarge)
		}), limit).ServeHTTP(w, r)
		if w.Code != 413 || f.calls.Load() != before+1 || read != limit+1 {
			t.Fatalf("status=%d authority=%d read=%d; streamed overflow must reach the bounded domain after one decision", w.Code, f.calls.Load()-before, read)
		}
	})
}

// Overflow that headers cannot reveal (a streamed size) is refused by
// the real domain handlers after one authority decision and before parsing.
// Bodies at exactly the limit parse without truncation.
func TestJavaGuardAreaBodyOverflowRefusedByHandlerBeforeParsing(t *testing.T) {
	f, a, _, cookie, state := adapterFixture(t)
	const limit = areas.RequestBytes
	document := `{"name":"contract","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[77,12],[77.1,12],[77.1,12.1],[77,12.1],[77,12]]]}}`
	padded := func(n int) []byte { return []byte(strings.Repeat(" ", n-len(document)) + document) }
	editor := a.GuardWithBodyAdmission(areas.EditorHandler(nil), areas.AdmitEditorBody)
	testCases := []struct {
		name, encoding string
		wire           []byte
		knownLength    bool
		status         int
		code           string
	}{
		// A nil validator answers 503 only after the whole document decoded.
		{"raw/limit/parsed-untruncated", "", padded(limit), true, 503, "VALIDATION_UNAVAILABLE"},
		{"raw/streamed-limit/parsed-untruncated", "", padded(limit), false, 503, "VALIDATION_UNAVAILABLE"},
		{"raw/streamed-overflow", "", padded(limit + 1<<20), false, 413, "PAYLOAD_TOO_LARGE"},
	}
	for _, tc := range testCases {
		t.Run("editor/"+tc.name, func(t *testing.T) {
			var read int64
			r := areaBodyRequest(f, a, "POST", "/api/v1/area-editor/validate", cookie, state.CSRF, tc.encoding, tc.wire, tc.knownLength, &read)
			before := f.calls.Load()
			w := httptest.NewRecorder()
			editor.ServeHTTP(w, r)
			if delta := f.calls.Load() - before; w.Code != tc.status || !strings.Contains(w.Body.String(), `"code":"`+tc.code+`"`) || delta != 1 {
				t.Fatalf("status=%d authority=%d body=%.200s; want %d %s after one decision", w.Code, delta, w.Body.String(), tc.status, tc.code)
			}
			if read > limit+1 {
				t.Fatalf("handler consumed %d wire bytes; the bound is %d", read, limit+1)
			}
		})
	}
	t.Run("saved/create/streamed-overflow", func(t *testing.T) {
		repo := &javaAreaRepository{expectedIssuer: a.config.Identity.Authority, expectedSubject: state.Subject}
		saved := a.GuardWithBodyAdmission(areas.SavedHandler(repo, func(r *http.Request) access.Identity {
			p, err := a.Resolve(r)
			if err != nil {
				return nil
			}
			return p
		}), areas.AdmitSavedBody)
		var read int64
		r := areaBodyRequest(f, a, "POST", "/api/v1/areas", cookie, state.CSRF, "", padded(limit+1<<20), false, &read)
		r.Header.Set("Idempotency-Key", "java-area-overflow-key-0001")
		before := f.calls.Load()
		w := httptest.NewRecorder()
		saved.ServeHTTP(w, r)
		if delta := f.calls.Load() - before; w.Code != 413 || !strings.Contains(w.Body.String(), `"code":"PAYLOAD_TOO_LARGE"`) || repo.calls != 0 || delta != 1 || read > limit+1 {
			t.Fatalf("status=%d repo=%d authority=%d read=%d", w.Code, repo.calls, delta, read)
		}
	})
}

// The Java authority is the existing protocol fixture over actual mTLS;
// the repository is mocked. The production Go Guard and area transport run.
type javaAreaRepository struct {
	areas.Repository
	calls                           int
	expectedIssuer, expectedSubject string
}

// The fake checks decisions as access.Store does: through access.Current.
func (s *javaAreaRepository) GetSavedView(ctx context.Context, p access.Identity, id string) (areas.SavedView, error) {
	s.calls++
	p, err := access.Current(ctx, p)
	if err != nil {
		return areas.SavedView{}, err
	}
	issuer, subject, mfa, _ := p.Authority()
	if issuer != s.expectedIssuer || subject != s.expectedSubject || mfa {
		return areas.SavedView{}, access.ErrUnauthenticated
	}
	return areas.SavedView{ID: id, Revision: 1, Lifecycle: "active", ETag: `"area:` + id + `:1"`, DocumentJSON: `{"name":"permitted-native-wire"}`, DocumentSHA256: strings.Repeat("a", 64)}, nil
}
func (s *javaAreaRepository) Create(ctx context.Context, p access.Identity, key string, d areas.Document) (access.Receipt, error) {
	s.calls++
	p, err := access.Current(ctx, p)
	if err != nil {
		return access.Receipt{}, err
	}
	issuer, subject, _, _ := p.Authority()
	if issuer != s.expectedIssuer || subject != s.expectedSubject {
		return access.Receipt{}, access.ErrUnauthenticated
	}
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
	// A fast mutation reuses its one current decision.
	if w.Code != 200 || repo.calls != 3 || f.calls.Load() != before+1 {
		t.Fatal("saved mutation did not reuse one current decision or skipped reauthorised acknowledgement", w.Code, repo.calls, f.calls.Load()-before)
	}
	slowRequest := func(key string, after func()) *http.Request {
		slow := request(a.config.PublicOrigin, state.CSRF)
		slow.Header.Set("Idempotency-Key", key)
		slept := false
		slow.Body, slow.ContentLength = &stepBody{chunks: []string{document}, during: func() {
			if !slept {
				slept = true
				time.Sleep(1100 * time.Millisecond)
				after()
			}
		}}, -1
		return slow
	}
	// A valid create whose upload outlasts the one-second Java decision is not
	// told to sign in again: the write renews the decision once.
	w = httptest.NewRecorder()
	before = f.calls.Load()
	handler.ServeHTTP(w, slowRequest("java-area-contract-key-0002", func() {}))
	if w.Code != 200 || repo.calls != 5 || f.calls.Load() != before+2 {
		t.Fatal("slow valid upload was refused or used a stale decision", w.Code, w.Body.String(), repo.calls, f.calls.Load()-before)
	}
	// Java failing between the two decisions is a dependency failure, not a sign-in.
	w = httptest.NewRecorder()
	handler.ServeHTTP(w, slowRequest("java-area-contract-key-0003", func() { f.unavailable.Store(true) }))
	f.unavailable.Store(false)
	if w.Code != 503 || repo.calls != 6 {
		t.Fatal("an unreachable Java during the write was not 503", w.Code, w.Body.String(), repo.calls)
	}
	w = httptest.NewRecorder()
	r = peerRequest(f, a, "GET", path, "")
	handler.ServeHTTP(w, r)
	if w.Code != 401 || repo.calls != 6 {
		t.Fatal("anonymous request created area authority", w.Code, repo.calls)
	}
	f.unavailable.Store(true)
	w = httptest.NewRecorder()
	handler.ServeHTTP(w, peerRequest(f, a, "GET", path, cookie))
	if w.Code != 503 || repo.calls != 6 {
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
