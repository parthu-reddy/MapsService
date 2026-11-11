package edge

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestPublicOnlyEdgeReportsUnavailableIdentityWithoutDependencies(t *testing.T) {
	w := httptest.NewRecorder()
	Handler().ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/maps-session/session", nil))
	var value struct{ Available, Authenticated, MFA bool }
	if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &value) != nil || value.Available || value.Authenticated || value.MFA || w.Header().Get("Cache-Control") != "no-store" {
		t.Fatal("public-only identity projection")
	}
}

func TestResourcesRequireExplicitTrustedComposition(t *testing.T) {
	paths := []string{"/api/v1/resources", "/api/v1/resources/05030000-0000-4000-8000-000000000002/export", "/api/v1/search/resources", "/api/v1/resource-jobs/05030000-0000-4000-8000-000000000002", "/api/v1/machine/resource-jobs/05030000-0000-4000-8000-000000000002/execute"}
	for _, path := range paths {
		r := httptest.NewRequest("GET", path, nil)
		w := httptest.NewRecorder()
		Handler().ServeHTTP(w, r)
		if w.Code != 404 {
			t.Fatal("default exposed resource adapter", path)
		}
		seen := false
		h := HandlerWithResources(nil, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			seen = true
			if r.URL.Path != path {
				t.Fatal("path rewritten")
			}
			w.WriteHeader(401)
		}))
		w = httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if !seen || w.Code != 401 {
			t.Fatal("guard bypassed", path)
		}
	}
}
