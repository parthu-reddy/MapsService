package areas

import (
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestOverlayInputAndAnonymousRefusal(t *testing.T) {
	for _, c := range []struct {
		method, path string
		status       int
	}{{"GET", "/api/v1/areas/overlay/0/0/0", 401}, {"GET", "/api/v1/areas/overlay/19/0/0", 400}, {"GET", "/api/v1/areas/overlay/1/2/0", 400}, {"GET", "/api/v1/areas/overlay/01/0/0", 400}, {"GET", "/api/v1/areas/overlay/0/0/0?role=admin", 400}, {"GET", "/api/v1/areas/overlay/0/0/0?filter=all", 400}, {"POST", "/api/v1/areas/overlay/0/0/0", 405}} {
		w := httptest.NewRecorder()
		OverlayHandler(Repository{}, nil).ServeHTTP(w, httptest.NewRequest(c.method, c.path, nil))
		if w.Code != c.status || w.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatal(c, w.Code, w.Header())
		}
		if w.Header().Get("ETag") != "" || w.Header().Get("Vary") != "Cookie, Authorization" {
			t.Fatal("private cache isolation headers")
		}
	}
	_ = http.MethodGet
}
