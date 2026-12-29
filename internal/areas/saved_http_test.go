package areas

import (
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/access"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"
)

const savedHTTPID = "11111111-1111-4111-8111-111111111111"
const savedHTTPDocument = `{"name":"Transport contract","attributes":{"decimal":0.12345678901234567890123456789},"geometry":{"type":"Polygon","coordinates":[[[77,12],[77.1,12],[77.1,12.1],[77,12.1],[77,12]]]}}`

type savedHTTPRepository struct {
	calls               int
	identity            access.Identity
	key, raw, operation string
	after               string
	limit               int
	fail                error
	readFail            error
}

func (s *savedHTTPRepository) mutate(p access.Identity, op, key string, raw []byte) (access.Receipt, error) {
	s.calls++
	s.identity = p
	s.operation = op
	s.key = key
	s.raw = string(raw)
	return access.Receipt{ResourceID: savedHTTPID, Revision: 1}, s.fail
}
func (s *savedHTTPRepository) Create(_ context.Context, p access.Identity, k string, d Document) (access.Receipt, error) {
	return s.mutate(p, "create", k, d.raw)
}
func (s *savedHTTPRepository) Replace(_ context.Context, p access.Identity, id string, n int64, k string, d Document) (access.Receipt, error) {
	return s.mutate(p, "replace", k, d.raw)
}
func (s *savedHTTPRepository) Archive(_ context.Context, p access.Identity, id string, n int64, k string) (access.Receipt, error) {
	return s.mutate(p, "archive", k, nil)
}
func (s *savedHTTPRepository) Restore(_ context.Context, p access.Identity, id string, n int64, k string) (access.Receipt, error) {
	return s.mutate(p, "restore", k, nil)
}
func (s *savedHTTPRepository) AcceptRepair(_ context.Context, p access.Identity, id string, expected int64, key string, d Document, preview string) (access.Receipt, error) {
	if preview != strings.Repeat("a", 64) || id != "" && expected != 1 {
		return access.Receipt{}, errors.New("unexpected repair binding")
	}
	return s.mutate(p, "repair", key, d.raw)
}
func (s *savedHTTPRepository) GetSavedView(_ context.Context, p access.Identity, id string) (SavedView, error) {
	s.calls++
	s.identity = p
	return SavedView{ID: id, Revision: 2, Lifecycle: "active", Publication: "draft", ETag: `"area:` + id + `:2"`, DocumentJSON: savedHTTPDocument, MetadataJSON: `{"decimal":0.12345678901234567890123456789}`, DocumentSHA256: strings.Repeat("a", 64)}, s.readFail
}
func (s *savedHTTPRepository) List(_ context.Context, p access.Identity, after string, limit int) (AreaPage, error) {
	s.calls++
	s.identity = p
	s.after = after
	s.limit = limit
	return AreaPage{Items: []RevisionInfo{}}, s.fail
}
func (s *savedHTTPRepository) AtPoint(_ context.Context, p access.Identity, lon, lat float64, after string, limit int) (AreaPage, error) {
	s.calls++
	s.identity = p
	s.after, s.limit = after, limit
	if lon != 77 || lat != 12 {
		return AreaPage{}, errors.New("unexpected coordinate")
	}
	return AreaPage{Items: []RevisionInfo{}}, s.fail
}
func (s *savedHTTPRepository) History(_ context.Context, p access.Identity, id string, before int64, limit int) (HistoryPage, error) {
	s.calls++
	s.identity = p
	s.limit = limit
	return HistoryPage{Items: []RevisionInfo{}}, s.fail
}
func (s *savedHTTPRepository) ExportDocument(_ context.Context, p access.Identity, id string) ([]byte, string, error) {
	s.calls++
	s.identity = p
	return []byte(`{"format":"maps-area-v1","crs":"EPSG:4326","document":` + savedHTTPDocument + `}`), `"area:` + id + `:1"`, s.fail
}
func savedHTTPRequest(method, path, body string) *http.Request {
	r := httptest.NewRequest(method, path, strings.NewReader(body))
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("Idempotency-Key", "saved-http-contract-0001")
	r.Header.Set("If-Match", `"area:`+savedHTTPID+`:1"`)
	return r
}
func TestSavedTransportMatchesBrowserProjectionAndReauthorizesAcknowledgement(t *testing.T) {
	for _, tc := range []struct{ method, path, body, operation string }{
		{"GET", "/api/v1/areas/" + savedHTTPID, "", ""},
		{"POST", "/api/v1/areas", savedHTTPDocument, "create"},
		{"POST", "/api/v1/areas/repair", savedHTTPDocument, "repair"},
		{"POST", "/api/v1/areas/" + savedHTTPID + "/repair", savedHTTPDocument, "repair"},
		{"PUT", "/api/v1/areas/" + savedHTTPID, savedHTTPDocument, "replace"},
		{"POST", "/api/v1/areas/" + savedHTTPID + "/archive", `{}`, "archive"},
		{"POST", "/api/v1/areas/" + savedHTTPID + "/restore", `{}`, "restore"},
	} {
		t.Run(tc.method+tc.path, func(t *testing.T) {
			repo := &savedHTTPRepository{}
			principal := replacementPrincipal{}
			h := SavedHandler(repo, func(*http.Request) access.Identity { return principal })
			w := httptest.NewRecorder()
			r := savedHTTPRequest(tc.method, tc.path, tc.body)
			if tc.operation == "repair" {
				r.Header.Set("If-Repair-Match", `"area-repair:`+strings.Repeat("a", 64)+`"`)
				if tc.path == "/api/v1/areas/repair" {
					r.Header.Del("If-Match")
				}
			}
			h.ServeHTTP(w, r)
			var value struct {
				SavedView
				CommittedRevision int64  `json:"committed_revision"`
				OperationKey      string `json:"operation_key"`
			}
			if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &value) != nil {
				t.Fatalf("status %d", w.Code)
			}
			if value.DocumentJSON != savedHTTPDocument || value.Revision != 2 || value.ETag != `"area:`+savedHTTPID+`:2"` || w.Header().Get("ETag") != value.ETag || w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatal("browser projection or private transport mismatch")
			}
			if value.Publication != "" {
				t.Fatal("private area projection advertised a closed publication workflow")
			}
			if repo.identity != principal {
				t.Fatal("trusted identity not passed through")
			}
			if tc.operation != "" && (repo.calls != 2 || repo.operation != tc.operation || value.CommittedRevision != 1 || value.OperationKey != "saved-http-contract-0001") {
				t.Fatal("mutation acknowledgement must re-read current authorised head")
			}
		})
	}
}

// A gzip body reaches the same domain call as the identical plain body, and its
// decompressed size is bounded before any repository work.
func TestSavedMutationsAcceptGzipBoundedByDecompressedSize(t *testing.T) {
	for _, tc := range []struct{ method, path, body, operation string }{
		{"POST", "/api/v1/areas", savedHTTPDocument, "create"},
		{"POST", "/api/v1/areas/repair", savedHTTPDocument, "repair"},
		{"PUT", "/api/v1/areas/" + savedHTTPID, savedHTTPDocument, "replace"},
		{"POST", "/api/v1/areas/" + savedHTTPID + "/archive", `{}`, "archive"},
	} {
		t.Run(tc.method+tc.path, func(t *testing.T) {
			send := func(body, encoding string) (int, *savedHTTPRepository) {
				repo := &savedHTTPRepository{}
				r := savedHTTPRequest(tc.method, tc.path, body)
				if tc.operation == "repair" {
					r.Header.Set("If-Repair-Match", `"area-repair:`+strings.Repeat("a", 64)+`"`)
					r.Header.Del("If-Match")
				}
				if encoding != "" {
					r.Header.Set("Content-Encoding", encoding)
				}
				w := httptest.NewRecorder()
				SavedHandler(repo, func(*http.Request) access.Identity { return replacementPrincipal{} }).ServeHTTP(w, r)
				return w.Code, repo
			}
			if code, repo := send(gzipString(t, tc.body), "gzip"); code != 200 || repo.operation != tc.operation {
				t.Fatalf("gzip body: status %d operation %q", code, repo.operation)
			}
			for name, body := range map[string]string{
				"expansion-past-limit": gzipString(t, strings.Repeat(" ", RequestBytes+1)),
			} {
				if code, repo := send(body, "gzip"); code != 413 || repo.calls != 0 {
					t.Fatalf("%s: status %d, %d repository calls", name, code, repo.calls)
				}
			}
			if code, repo := send(tc.body, "gzip"); code != 400 || repo.calls != 0 {
				t.Fatalf("plain body under a gzip header: status %d, %d repository calls", code, repo.calls)
			}
			if code, repo := send(tc.body, "br"); code != 415 || repo.calls != 0 {
				t.Fatalf("unknown coding: status %d, %d repository calls", code, repo.calls)
			}
		})
	}
}
func TestSavedTransportExportBindsBytesAndRevisionToOneAuthorizedRead(t *testing.T) {
	principal := replacementPrincipal{}
	for _, tc := range []struct {
		refused error
		status  int
	}{{nil, 200}, {access.ErrNotFound, 404}} {
		repo := &savedHTTPRepository{fail: tc.refused}
		handler := SavedHandler(repo, func(*http.Request) access.Identity { return principal })
		out := httptest.NewRecorder()
		handler.ServeHTTP(out, httptest.NewRequest("GET", "/api/v1/areas/"+savedHTTPID+"/export", nil))
		if out.Code != tc.status || repo.calls != 1 || repo.identity != principal || out.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatalf("unexpected export transport: status=%d calls=%d", out.Code, repo.calls)
		}
		if tc.refused != nil {
			if out.Header().Get("ETag") != "" || out.Header().Get("Content-Disposition") != "" || strings.Contains(out.Body.String(), savedHTTPDocument) {
				t.Fatal("export refusal exposed a private representation")
			}
			continue
		}
		if out.Body.String() != `{"format":"maps-area-v1","crs":"EPSG:4326","document":`+savedHTTPDocument+`}` ||
			out.Header().Get("ETag") != `"area:`+savedHTTPID+`:1"` ||
			out.Header().Get("Content-Disposition") != `attachment; filename="area-`+savedHTTPID+`.json"` {
			t.Fatal("export bytes or headers do not identify the committed revision")
		}
	}
}

func TestSavedTransportPaginationMatchesBrowserBound(t *testing.T) {
	for _, path := range []string{"/api/v1/areas", "/api/v1/areas?after=" + savedHTTPID, "/api/v1/areas/" + savedHTTPID + "/history", "/api/v1/areas/at-point?lon=77&lat=12"} {
		repo := &savedHTTPRepository{}
		h := SavedHandler(repo, func(*http.Request) access.Identity { return replacementPrincipal{} })
		w := httptest.NewRecorder()
		h.ServeHTTP(w, savedHTTPRequest("GET", path, ""))
		if w.Code != 200 || repo.limit != 20 || repo.calls != 1 {
			t.Fatal("browser page must be bounded at 20", w.Code, repo.limit)
		}
	}
}
func TestSavedTransportRefusesBeforeRepositoryWork(t *testing.T) {
	for _, tc := range []struct {
		method, path, body, tag, key string
		status                       int
	}{
		{"GET", "/api/v1/areas/not-an-id", "", "", "", 404},
		{"GET", "/api/v1/areas/" + savedHTTPID + "/publication", "", "", "", 404},
		{"POST", "/api/v1/areas/repair", savedHTTPDocument, "", "saved-http-contract-0001", 428},
		{"POST", "/api/v1/areas/" + savedHTTPID + "/repair", savedHTTPDocument, "", "saved-http-contract-0001", 428},
		{"GET", "/api/v1/areas?after=bad", "", "", "", 400},
		{"GET", "/api/v1/areas?after=" + savedHTTPID + "&after=" + savedHTTPID, "", "", "", 400},
		{"GET", "/api/v1/areas?limit=21", "", "", "", 400},
		{"GET", "/api/v1/areas/at-point?lon=77&lat=12&limit=21", "", "", "", 400},
		{"GET", "/api/v1/areas/at-point?lon=77&lat=NaN", "", "", "", 400},
		{"GET", "/api/v1/areas/at-point?lon=77", "", "", "", 400},
		{"GET", "/api/v1/areas/at-point?lon=77&lon=78&lat=12", "", "", "", 400},
		{"GET", "/api/v1/areas?token=private-canary", "", "", "", 400},
		{"GET", "/api/v1/areas", `{}`, "", "", 400},
		{"POST", "/api/v1/areas", `{}`, "", "saved-http-contract-0001", 400},
		{"POST", "/api/v1/areas", savedHTTPDocument, "", "short", 400},
		{"POST", "/api/v1/areas?limit=5", savedHTTPDocument, "", "saved-http-contract-0001", 400},
		{"PUT", "/api/v1/areas/" + savedHTTPID, savedHTTPDocument, "", "saved-http-contract-0001", 428},
		{"POST", "/api/v1/areas/" + savedHTTPID + "/archive", `{"unknown":true}`, `"area:` + savedHTTPID + `:1"`, "saved-http-contract-0001", 400},
		{"DELETE", "/api/v1/areas/" + savedHTTPID, "", "", "", 405},
	} {
		t.Run(tc.method+tc.path, func(t *testing.T) {
			repo := &savedHTTPRepository{}
			h := SavedHandler(repo, func(*http.Request) access.Identity { return replacementPrincipal{} })
			r := savedHTTPRequest(tc.method, tc.path, tc.body)
			r.Header.Set("If-Match", tc.tag)
			r.Header.Set("Idempotency-Key", tc.key)
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if w.Code != tc.status || repo.calls != 0 {
				t.Fatalf("status %d want %d repository calls %d", w.Code, tc.status, repo.calls)
			}
		})
	}
	for _, tc := range []struct{ method, path, body, header, duplicate string }{
		{"POST", "/api/v1/areas", savedHTTPDocument, "Idempotency-Key", "other-http-contract-0002"},
		{"PUT", "/api/v1/areas/" + savedHTTPID, savedHTTPDocument, "If-Match", `"area:` + savedHTTPID + `:2"`},
		{"POST", "/api/v1/areas/" + savedHTTPID + "/archive", `{}`, "If-Match", `"area:` + savedHTTPID + `:2"`},
		{"POST", "/api/v1/areas/" + savedHTTPID + "/restore", `{}`, "Idempotency-Key", "other-http-contract-0002"},
	} {
		t.Run("duplicate "+tc.header+" on "+tc.method+" "+tc.path, func(t *testing.T) {
			repo := &savedHTTPRepository{}
			r := savedHTTPRequest(tc.method, tc.path, tc.body)
			r.Header.Add(tc.header, tc.duplicate)
			w := httptest.NewRecorder()
			SavedHandler(repo, func(*http.Request) access.Identity { return replacementPrincipal{} }).ServeHTTP(w, r)
			if w.Code != 400 || repo.calls != 0 || !strings.Contains(w.Body.String(), `"code":"MALFORMED_REQUEST"`) {
				t.Fatalf("ambiguous command reached repository: status=%d calls=%d", w.Code, repo.calls)
			}
		})
	}

	repo := &savedHTTPRepository{}
	r := savedHTTPRequest("GET", "/api/v1/areas/"+savedHTTPID, "")
	r.Header.Set("X-User-ID", "forged")
	r.Header.Set("Authorization", "forged")
	w := httptest.NewRecorder()
	SavedHandler(repo, nil).ServeHTTP(w, r)
	if w.Code != 401 || repo.calls != 0 {
		t.Fatal("headers created a private principal")
	}
}
func TestSavedTransportRechecksAccessAfterCommittedMutation(t *testing.T) {
	repo := &savedHTTPRepository{readFail: access.ErrDenied}
	w := httptest.NewRecorder()
	SavedHandler(repo, func(*http.Request) access.Identity { return replacementPrincipal{} }).ServeHTTP(w, savedHTTPRequest("POST", "/api/v1/areas", savedHTTPDocument))
	if w.Code != 404 || repo.calls != 2 || strings.Contains(w.Body.String(), "Transport contract") {
		t.Fatal("lost access must refuse the post-commit representation", w.Code, repo.calls)
	}
	repo = &savedHTTPRepository{fail: errors.New("private-dependency-canary")}
	w = httptest.NewRecorder()
	SavedHandler(repo, func(*http.Request) access.Identity { return replacementPrincipal{} }).ServeHTTP(w, savedHTTPRequest("GET", "/api/v1/areas", ""))
	if w.Code != 503 || strings.Contains(w.Body.String(), "private-dependency-canary") {
		t.Fatal("private dependency escaped", w.Code)
	}
}

type waitingSavedRepository struct {
	savedHTTPRepository
	entered chan time.Duration
	release chan struct{}
}

func (s *waitingSavedRepository) GetSavedView(ctx context.Context, p access.Identity, id string) (SavedView, error) {
	remaining := time.Duration(-1)
	if deadline, ok := ctx.Deadline(); ok {
		remaining = time.Until(deadline)
	}
	s.entered <- remaining
	select {
	case <-s.release:
		return SavedView{}, nil
	case <-ctx.Done():
		return SavedView{}, ctx.Err()
	}
}
func TestSavedTransportBoundsConcurrentPrivateWorkAndRetainsParentDeadline(t *testing.T) {
	repo := &waitingSavedRepository{entered: make(chan time.Duration, 4), release: make(chan struct{})}
	release := sync.OnceFunc(func() { close(repo.release) })
	defer release()
	handler := SavedHandler(repo, func(*http.Request) access.Identity { return replacementPrincipal{} })
	done := make(chan int, 3)
	request := func() {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, savedHTTPRequest("GET", "/api/v1/areas/"+savedHTTPID, ""))
		done <- w.Code
	}
	go request()
	go request()
	for i := 0; i < 2; i++ {
		select {
		case remaining := <-repo.entered:
			if remaining <= 0 || remaining > 3*time.Second {
				t.Errorf("missing bounded operation deadline: %s", remaining)
			}
		case <-time.After(time.Second):
			t.Fatal("accepted work did not enter")
		}
	}
	go request()
	select {
	case code := <-done:
		if code != 429 {
			t.Errorf("over-capacity private work queued or entered: %d", code)
		}
	case <-time.After(100 * time.Millisecond):
		t.Error("over-capacity private work must refuse without queuing")
	}
	release()
	for i := 0; i < 2; i++ {
		select {
		case <-done:
		case <-time.After(time.Second):
			t.Fatal("private operation did not release")
		}
	}
	parent, cancel := context.WithTimeout(context.Background(), 50*time.Millisecond)
	defer cancel()
	w := httptest.NewRecorder()
	handler.ServeHTTP(w, savedHTTPRequest("GET", "/api/v1/areas/"+savedHTTPID, "").WithContext(parent))
	if remaining := <-repo.entered; remaining <= 0 || remaining > 50*time.Millisecond {
		t.Errorf("earlier caller deadline lost: %s", remaining)
	}
}
