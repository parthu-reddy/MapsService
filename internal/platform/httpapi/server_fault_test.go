package httpapi_test

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/catalogue"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/savedroutes"
)

const faultID = "10000000-0000-4000-8000-000000000001"

var errStorage = errors.New("private storage detail")

type downDatabase struct{}

func (downDatabase) Begin(context.Context) (pgx.Tx, error) { return nil, errStorage }

type faultPerson struct{}
type expiredPerson struct{}

func (expiredPerson) Authority() (string, string, bool, time.Time) {
	return "fixture", "A", true, time.Now().Add(-time.Hour)
}

func (faultPerson) Authority() (string, string, bool, time.Time) {
	return "fixture", "A", true, time.Now().Add(time.Hour)
}

type downRoutes struct{}

func (downRoutes) Read(context.Context, access.Identity, string, int64) (savedroutes.Snapshot, error) {
	return savedroutes.Snapshot{}, errStorage
}

type downRecords struct{ metadata.RecordEditor }

func (downRecords) ListRecords(context.Context, access.Identity, string, string) (metadata.Page, error) {
	return metadata.Page{}, errStorage
}

// When storage is down, each of these answers with its usual public code, and the log holds the cause, once and without its text.
func TestAFailureOfOurOwnIsLoggedWithItsCause(t *testing.T) {
	person := func(*http.Request) access.Identity { return faultPerson{} }
	inspect, err := inspection.Handler([]byte(strings.Repeat("x", 32)), person, map[string]inspection.Reader{"areas": func(context.Context, access.Identity, []string, time.Time, string) (metadata.Enrichment, error) {
		return metadata.Enrichment{}, errStorage
	}})
	if err != nil {
		t.Fatal(err)
	}
	for _, c := range []struct {
		name, method, path string
		handler            http.Handler
		status             int
		code, operation    string
	}{
		{"catalogue", "GET", "/api/v1/catalogue", catalogue.Handler{Store: catalogue.Store{DB: downDatabase{}}}, 503, "UNAVAILABLE", "catalogue"},
		{"inspection", "GET", "/api/v1/inspection/areas/" + faultID + "/1", inspect, 503, "METADATA_UNAVAILABLE", "inspection"},
		{"metadata", "GET", "/m/subjects/" + faultID, metadata.EditorHandler(downRecords{}, nil, "/m/", "subjects", person), 503, "METADATA_UNAVAILABLE", "road_metadata"},
		{"roads", "GET", "/api/v1/roads/catalog", roads.Handler(roads.NewStore(downDatabase{}, nil), person), 503, "ROAD_SELECTION_UNAVAILABLE", "road_selection"},
		{"saved route read", "GET", "/api/v1/saved-routes/" + faultID, savedroutes.ReadHandler(downRoutes{}, person), 503, "SAVED_ROUTE_UNAVAILABLE", "saved_route"},
		{"saved route write", "POST", "/api/v1/saved-routes", savedroutes.Handler(savedroutes.NewStore(downDatabase{}), nil, person), 404, "NOT_FOUND", "saved_route"},
		{"an expired sign-in", "POST", "/api/v1/saved-routes", savedroutes.Handler(savedroutes.NewStore(downDatabase{}), nil, func(*http.Request) access.Identity { return expiredPerson{} }), 404, "NOT_FOUND", ""},
		{"a refusal", "GET", "/api/v1/saved-routes/other", savedroutes.ReadHandler(downRoutes{}, person), 404, "NOT_FOUND", ""},
	} {
		t.Run(c.name, func(t *testing.T) {
			var output bytes.Buffer
			w := httptest.NewRecorder()
			httpapi.NewTelemetry("test", &output).Wrap(c.handler).ServeHTTP(w, httptest.NewRequest(c.method, c.path, nil))
			if w.Code != c.status || !strings.Contains(w.Body.String(), `"`+c.code+`"`) {
				t.Fatal("public answer", w.Code, w.Body.String())
			}
			if strings.Contains(output.String()+w.Body.String(), "private storage") {
				t.Fatal("the cause's own text left the server")
			}
			var found []string
			for _, line := range strings.Split(strings.TrimSpace(output.String()), "\n") {
				var record struct {
					Event, Operation string
					Kind             string `json:"error_kind"`
					ID               string `json:"request_id"`
				}
				if json.Unmarshal([]byte(line), &record) == nil && record.Event == "dependency_failure" && (record.Operation == c.operation || c.operation == "") {
					if record.Kind != "dependency_error" || record.ID != w.Header().Get("X-Request-ID") {
						t.Fatal("cause or request number", line)
					}
					found = append(found, line)
				}
			}
			if want := map[bool]int{true: 1}[c.operation != ""]; len(found) != want {
				t.Fatal("records", len(found), "wanted", want, output.String())
			}
		})
	}
}

// One line per stage: a stage without a name would be logged as an unnamed failure.
func TestEveryStageHasAName(t *testing.T) {
	for stage := httpapi.ValidationConfiguration; stage <= httpapi.SavedRouteWrite; stage++ {
		var output bytes.Buffer
		httpapi.NewTelemetry("test", &output).Wrap(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) {
			httpapi.DependencyFailure(r.Context(), stage, time.Now(), errStorage)
		})).ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "/", nil))
		if strings.Contains(output.String(), `"operation":""`) || strings.Contains(output.String(), `"stage":""`) {
			t.Fatal("stage without a name", stage)
		}
	}
}
