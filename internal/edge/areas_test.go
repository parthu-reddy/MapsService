package edge

import (
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/identity"
	"net/http/httptest"
	"testing"
)

func TestAreaCompositionRequiresExplicitRepositoryAndJavaBoundary(t *testing.T) {
	for _, tc := range []struct {
		auth   *identity.JavaAdapter
		repo   *areas.Repository
		status int
	}{
		{nil, nil, 404}, {nil, &areas.Repository{}, 404}, {&identity.JavaAdapter{}, nil, 404}, {&identity.JavaAdapter{}, &areas.Repository{Authority: access.Store{DB: &pgxpool.Pool{}}}, 403},
	} {
		h := HandlerWithAreas(tc.auth, tc.repo, "https://maps.test")
		for _, target := range []struct{ method, path string }{
			{"GET", "/api/v1/areas"},
			{"POST", "/api/v1/area-editor/import"},
			{"POST", "/api/v1/area-editor/validate"},
			{"POST", "/api/v1/area-editor/repair"},
			{"POST", "/api/v1/spatial/relations"},
			{"POST", "/api/v1/metadata/records"},
			{"GET", "/api/v1/metadata/public/11111111-1111-4111-8111-111111111111"},
			{"GET", "/api/v1/metadata/records/11111111-1111-4111-8111-111111111111/history"},
			{"POST", "/api/v1/metadata/records/11111111-1111-4111-8111-111111111111/publish"},
			{"POST", "/api/v1/metadata/records/11111111-1111-4111-8111-111111111111/withdraw"},
			{"GET", "/api/v1/inspection/areas/11111111-1111-4111-8111-111111111111/1"},
		} {
			w := httptest.NewRecorder()
			h.ServeHTTP(w, httptest.NewRequest(target.method, target.path, nil))
			if w.Code != tc.status {
				t.Fatalf("%s composition status %d want %d", target.path, w.Code, tc.status)
			}
		}
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/areas-neighbor", nil))
		if w.Code != 404 {
			t.Fatal("area prefix widened")
		}
		w = httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("POST", "/api/v1/area-editor/import-extra", nil))
		if w.Code != 404 {
			t.Fatal("editor prefix widened")
		}
	}
}
