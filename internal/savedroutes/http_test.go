package savedroutes

import (
	"context"
	"errors"
	"mapsservice.local/maps/internal/access"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

type readFunc func(context.Context, access.Identity, string, int64) (Snapshot, error)

func (f readFunc) Read(c context.Context, p access.Identity, id string, r int64) (Snapshot, error) {
	return f(c, p, id, r)
}

type httpPrincipal struct{}

func (httpPrincipal) Authority() (string, string, bool, time.Time) {
	return "fixture", "A", true, time.Now().Add(time.Hour)
}
func TestSavedRouteReadHTTP(t *testing.T) {
	const id = "10000000-0000-4000-8000-000000000001"
	calls := 0
	denied := false
	h := ReadHandler(readFunc(func(ctx context.Context, p access.Identity, got string, rev int64) (Snapshot, error) {
		calls++
		if p == nil || got != id || rev != 0 && rev != 1 {
			t.Fatal("untrusted identity/reference")
		}
		if _, ok := ctx.Deadline(); !ok {
			t.Fatal("unbounded read")
		}
		if denied {
			return Snapshot{}, access.ErrNotFound
		}
		return Snapshot{ID: id, Revision: 1, PathRevision: 1, State: "active", Name: "Selected path", Path: fixturePath(t, 0, 2)}, nil
	}), func(*http.Request) access.Identity { return httpPrincipal{} })
	for _, tc := range []struct {
		method, path string
		status       int
	}{{"GET", "/api/v1/saved-routes/" + id, 200}, {"GET", "/api/v1/saved-routes/" + id + "?role=admin", 404}, {"GET", "/api/v1/saved-routes/" + id + "/revisions/1", 200}, {"GET", "/api/v1/saved-routes/" + id + "/revisions/01", 404}, {"GET", "/api/v1/saved-routes/" + id + "/revisions/0", 404}, {"POST", "/api/v1/saved-routes/" + id, 405}, {"GET", "/api/v1/saved-routes/../other", 404}, {"GET", "/api/v1/saved-routes/" + id + "/1", 404}} {
		w := httptest.NewRecorder()
		r := httptest.NewRequest(tc.method, tc.path, nil)
		r.Header.Set("X-User-Role", "publisher")
		h.ServeHTTP(w, r)
		if w.Code != tc.status || !strings.Contains(w.Header().Get("Cache-Control"), "no-store") {
			t.Fatal(tc, w.Code)
		}
		if tc.status == 200 && (!strings.Contains(w.Body.String(), "path_sha256") || strings.Contains(w.Body.String(), "AuthorSubject")) {
			t.Fatal("projection")
		}
	}
	if calls != 2 {
		t.Fatal("invalid input reached repository", calls)
	}
	denied = true
	w := httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/saved-routes/"+id, nil))
	if w.Code != 404 || strings.Contains(w.Body.String(), "Selected path") {
		t.Fatal("revoked data leaked")
	}
	anonymous := ReadHandler(readFunc(func(context.Context, access.Identity, string, int64) (Snapshot, error) {
		t.Fatal("anonymous read")
		return Snapshot{}, errors.New("no")
	}), func(*http.Request) access.Identity { return nil })
	w = httptest.NewRecorder()
	anonymous.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/saved-routes/"+id, nil))
	if w.Code != 404 {
		t.Fatal(w.Code)
	}
}
