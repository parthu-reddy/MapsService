//go:build integration

package areas

// Read-only saved-route integration belongs solely to this owned fixture.
// Paths replay retained native directions; this does not call a fresh engine.
import (
	"bytes"
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	md "mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/savedroutes"
	"net/http"
	"net/http/httptest"
	"os"
	"testing"
)

func workflowRoutes(t *testing.T, a fixtureIdentity) (http.Handler, map[string]string, savedroutes.Store, func()) {
	t.Helper()
	ctx := context.Background()
	cfg, e := pgxpool.ParseConfig(revisionDSN(t, "routing"))
	if e != nil {
		t.Fatal(e)
	}
	cfg.MaxConns = 2
	pool, e := pgxpool.NewWithConfig(ctx, cfg)
	if e != nil {
		t.Fatal(e)
	}
	admin, e := pgx.Connect(ctx, revisionDSN(t, "operator"))
	if e != nil {
		t.Fatal(e)
	}
	issuer, subject, _, _ := a.Authority()
	_, e = admin.Exec(ctx, `INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'editor',true)`, issuer, subject)
	_ = admin.Close(ctx)
	if e != nil {
		t.Fatal(e)
	}
	raw, e := os.ReadFile("/savedroute-fixtures/native-directions.json")
	if e != nil {
		t.Fatal(e)
	}
	var rows []struct {
		Status  int                         `json:"status"`
		Request routinggraph.ProfileOptions `json:"request"`
		Body    struct {
			ID       string                   `json:"id"`
			Routes   []routinggraph.Direction `json:"routes"`
			Gate     string                   `json:"profile_gate"`
			Coverage string                   `json:"coverage_snapshot"`
			Source   string                   `json:"coverage_source_release_id"`
		} `json:"body"`
	}
	if e = json.Unmarshal(raw, &rows); e != nil || len(rows) == 0 {
		t.Fatal("native replay fixture", e)
	}
	row := rows[0]
	path, e := savedroutes.Select(row.Body.Routes[0], row.Request, savedroutes.Context{SetID: row.Body.ID, Alternative: 0, ProfileGate: row.Body.Gate, Coverage: row.Body.Coverage, CoverageSource: row.Body.Source})
	if e != nil {
		t.Fatal(e)
	}
	store := savedroutes.NewStore(pool)
	receipt, e := store.Create(ctx, a, "workflow-seeded-route-0001", "Retained native path", path)
	if e != nil {
		t.Fatal(e)
	}
	document, e := md.DecodeRecord(bytes.NewReader([]byte(`{"schema_version":1,"subject_kind":"saved_route","subject_id":"` + receipt.ResourceID + `","subject_revision":"1","attributes":{"note":"PERMITTED-WORKFLOW-NOTE","literal":"<script>inert</script>","precise":0.12345678901234567890123456789}}`)))
	if e != nil {
		t.Fatal(e)
	}
	if _, e = store.PutAnnotation(ctx, a, receipt.ResourceID, "", "workflow-note-seed-0001", 1, 1, savedroutes.Scope{Kind: "whole_route"}, document); e != nil {
		t.Fatal(e)
	}
	archived, e := store.Create(ctx, a, "workflow-archived-seed-0001", "Archived native path", path)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = store.Archive(ctx, a, archived.ResourceID, "workflow-archived-step-0001", 1, true); e != nil {
		t.Fatal(e)
	}
	// Reuse the existing trusted Maps write/read handler for explicit saved-path
	// edit journeys. This remains an isolated fixed-principal fixture, not Java login.
	handler := savedroutes.Handler(store, savedroutes.NewSelections(), func(*http.Request) access.Identity { return a })
	t.Run("WorkflowReadReauthorizesAndPreservesPath", func(t *testing.T) {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/saved-routes/"+receipt.ResourceID, nil))
		if w.Code != 200 || !bytes.Contains(w.Body.Bytes(), []byte(path.SHA256())) {
			t.Fatal(w.Code)
		}
		denied := savedroutes.ReadHandler(store, func(*http.Request) access.Identity { return fixtureIdentity{"B", a.expires} })
		w = httptest.NewRecorder()
		denied.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/saved-routes/"+receipt.ResourceID, nil))
		if w.Code != 404 {
			t.Fatal("current non-owner denial", w.Code)
		}
	})
	t.Run("WorkflowArchivedPathReadAndAnonymousDenial", func(t *testing.T) {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/saved-routes/"+archived.ResourceID, nil))
		if w.Code != 200 || !bytes.Contains(w.Body.Bytes(), []byte(`"state":"archived"`)) {
			t.Fatal(w.Code)
		}
		h := savedroutes.ReadHandler(store, func(*http.Request) access.Identity { return nil })
		w = httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/saved-routes/"+receipt.ResourceID, nil))
		if w.Code != 404 {
			t.Fatal(w.Code)
		}
	})
	return handler, map[string]string{"route_id": receipt.ResourceID, "archived_route_id": archived.ResourceID}, store, pool.Close
}
