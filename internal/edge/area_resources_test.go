package edge

import (
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/identity"
)

func TestAreaResourceRepresentationsRequireJavaAndExplicitRepository(t *testing.T) {
	const id = "11111111-1111-4111-8111-111111111111"
	repo := &areas.Repository{Authority: access.Store{DB: &pgxpool.Pool{}}}
	for _, tc := range []struct {
		name string
		auth *identity.JavaAdapter
		repo *areas.Repository
		want int
	}{
		{"unconfigured", &identity.JavaAdapter{}, nil, 404},
		{"without-java", nil, repo, 404},
		{"requires-mtls", &identity.JavaAdapter{}, repo, 403},
	} {
		t.Run(tc.name, func(t *testing.T) {
			handler := HandlerWithAreas(tc.auth, tc.repo, "https://maps.test")
			for _, route := range []string{
				"/api/v1/resources", "/api/v1/search/resources", "/api/v1/resources/" + id,
				"/api/v1/resources/" + id + "/history", "/api/v1/resources/" + id + "/export",
				"/api/v1/resources/" + id + "/tiles/0/0/0.mvt",
			} {
				res := httptest.NewRecorder()
				handler.ServeHTTP(res, httptest.NewRequest(http.MethodGet, route, nil))
				if res.Code != tc.want {
					t.Errorf("%s returned %d, want %d", route, res.Code, tc.want)
				}
			}
			for _, route := range []struct{ method, path string }{
				{"POST", "/api/v1/resources/" + id + "/export-jobs"}, {"GET", "/api/v1/resource-jobs/" + id}, {"GET", "/api/v1/resource-jobs/" + id + "/download"}, {"POST", "/api/v1/resource-jobs/" + id + "/execute"},
			} {
				res := httptest.NewRecorder()
				handler.ServeHTTP(res, httptest.NewRequest(route.method, route.path, nil))
				if res.Code != tc.want {
					t.Errorf("%s returned %d, want %d", route.path, res.Code, tc.want)
				}
			}
			for _, route := range []string{
				"/api/v1/resources-extra",
				"/api/v1/machine/resource-jobs/" + id + "/execute",
			} {
				res := httptest.NewRecorder()
				handler.ServeHTTP(res, httptest.NewRequest(http.MethodPost, route, nil))
				if res.Code != http.StatusNotFound {
					t.Errorf("unavailable route %s returned %d", route, res.Code)
				}
			}
		})
	}
}
