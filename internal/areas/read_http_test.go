package areas

import (
	"net/http/httptest"
	"testing"
)

func TestReadTransportRejectsBeforeRepositoryWork(t *testing.T) {
	for _, tc := range []struct {
		method, path string
		status       int
	}{
		{"POST", "/api/v1/areas/at-point?lon=76&lat=11", 405},
		{"GET", "/api/v1/areas/at-point?lon=NaN&lat=11", 400},
		{"GET", "/api/v1/areas/at-point?lon=76&lat=91", 400},
		{"GET", "/api/v1/areas/at-point?lon=76", 400},
		{"GET", "/api/v1/areas/at-point?lon=76&lat=11&lon=77", 400},
		{"GET", "/api/v1/areas/at-point?lon=76&lat=11&role=admin", 400},
		{"GET", "/api/v1/areas?limit=51", 400},
		{"GET", "/api/v1/areas?limit=01", 400},
		{"GET", "/api/v1/areas?after=", 400},
		{"GET", "/api/v1/areas/not-a-resource", 404},
		{"GET", "/api/v1/areas/11111111-1111-4111-8111-111111111111/history?before=0", 400},
		{"POST", "/api/v1/areas/11111111-1111-4111-8111-111111111111/export", 405},
		{"GET", "/api/v1/areas/11111111-1111-4111-8111-111111111111/export?limit=1", 400},
		{"GET", "/api/v1/areas/11111111-1111-4111-8111-111111111111/export?role=admin", 400},
		{"GET", "/api/v1/areas/11111111-1111-4111-8111-111111111111/export/extra", 404},
	} {
		r := httptest.NewRequest(tc.method, tc.path, nil)
		r.Header.Set("X-User-ID", "must-not-create-authority")
		w := httptest.NewRecorder()
		ReadHandler(Repository{}, nil).ServeHTTP(w, r)
		if w.Code != tc.status || w.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatal(tc, w.Code, w.Body.String())
		}
	}
}
