package routing

import (
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestProductAnalysisMountIsExactAndRetainsDirections(t *testing.T) {
	ordinary := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(410) })
	analysis := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) })
	handler := HandlerWithAnalyses(ordinary, analysis)
	for _, path := range []string{"analyses/capabilities", "matrix", "isochrones", "match", "optimise", "elevation"} {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest("POST", "/api/v1/routes/"+path, nil))
		if w.Code != 204 {
			t.Fatal("Core analysis missing from product mount", path, w.Code)
		}
	}
	for _, path := range []string{"/api/v1/routes/directions", "/api/v1/routes/matrix/extra", "/route", "/status"} {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest("POST", path, nil))
		if w.Code != 410 {
			t.Fatal("Analysis mount swallowed ordinary or native path", path, w.Code)
		}
	}
}
