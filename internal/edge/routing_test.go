package edge

import (
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/privaterouting"
	"mapsservice.local/maps/internal/roads"
	"net/http/httptest"
	"testing"
)

func TestRoutingCompositionRequiresJavaAndExplicitDomains(t *testing.T) {
	for _, tc := range []struct {
		auth        *identity.JavaAdapter
		runtime     *privaterouting.Runtime
		saved, road int
	}{
		{nil, nil, 404, 404}, {nil, &privaterouting.Runtime{Roads: &roads.Store{}}, 404, 404}, {&identity.JavaAdapter{}, nil, 404, 404}, {&identity.JavaAdapter{}, &privaterouting.Runtime{}, 403, 404}, {&identity.JavaAdapter{}, &privaterouting.Runtime{Roads: &roads.Store{}}, 403, 403},
	} {
		h := HandlerWithRouting(tc.auth, tc.runtime, nil)
		for _, target := range []struct {
			method, path string
			status       int
		}{
			{"POST", "/api/v1/saved-routes", tc.saved}, {"GET", "/api/v1/saved-routes/11111111-1111-4111-8111-111111111111", tc.saved},
			{"POST", "/api/v1/saved-routes/11111111-1111-4111-8111-111111111111/annotations", tc.saved},
			{"GET", "/api/v1/inspection/saved-routes/11111111-1111-4111-8111-111111111111/1", tc.saved},
			{"GET", "/api/v1/roads/catalog", tc.road}, {"POST", "/api/v1/roads/preview", tc.road}, {"POST", "/api/v1/road-metadata/records", tc.road},
			{"GET", "/api/v1/inspection/road-sections/11111111-1111-4111-8111-111111111111/1", tc.road},
			{"POST", "/api/v1/road-metadata/records/11111111-1111-4111-8111-111111111111/publish", 404},
			{"POST", "/api/v1/saved-routes-extra", 404}, {"POST", "/api/v1/roads/preview-extra", 404},
		} {
			w := httptest.NewRecorder()
			h.ServeHTTP(w, httptest.NewRequest(target.method, target.path, nil))
			if w.Code != target.status {
				t.Fatalf("%s composition status %d want %d", target.path, w.Code, target.status)
			}
		}
	}
}
