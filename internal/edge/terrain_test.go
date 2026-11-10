package edge

import (
	"mapsservice.local/maps/internal/identity"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestTerrainCompositionRequiresConfiguredGatewayAndExactPrefix(t *testing.T) {
	public := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(200) })
	for _, tc := range []struct {
		auth   *identity.JavaAdapter
		domain http.Handler
		want   int
	}{{nil, public, 404}, {&identity.JavaAdapter{}, nil, 404}, {&identity.JavaAdapter{}, public, 403}} {
		h := HandlerWithTerrain(tc.auth, tc.domain, nil)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/terrain/capabilities.json", nil))
		if w.Code != tc.want {
			t.Fatal("terrain bypassed explicit gateway composition", w.Code, tc.want)
		}
		w = httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/terrain-extra", nil))
		if w.Code != 404 {
			t.Fatal("terrain prefix widened", w.Code)
		}
	}
}
