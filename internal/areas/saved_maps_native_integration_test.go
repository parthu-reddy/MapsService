//go:build integration

package areas

// This transport exists only in the owned test binary. Product private routes
// remain unmounted. Fixed A/B identities exercise the repository, not sessions.
import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/inspection"
	md "mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/savedroutes"
	"strconv"
)

func runNativeSavedMaps(t *testing.T, v *Validator) {
	ctx := context.Background()
	cfg, e := pgxpool.ParseConfig(revisionDSN(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	cfg.MaxConns = 4
	pool, e := pgxpool.NewWithConfig(ctx, cfg)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	repo := Repository{Authority: access.Store{DB: pool}, Validator: v}
	a := fixtureIdentity{"A", time.Now().Add(time.Hour)}
	var writes, editorCredentialLeaks atomic.Int64
	snapshot := func(w http.ResponseWriter, r *http.Request, id string, committed int64) {
		x, e := repo.Get(r.Context(), a, id)
		if e != nil {
			http.Error(w, `{"code":"NOT_FOUND"}`, 404)
			return
		}
		value := map[string]any{"id": x.ID, "revision": x.Revision, "lifecycle": x.Lifecycle, "etag": x.ETag(), "document_json": string(x.Document), "document_sha256": x.DocumentSHA256, "metadata_json": metadataFields(x.Document), "summary": x.Summary}
		if committed > 0 {
			value["committed_revision"] = committed
			value["operation_key"] = r.Header.Get("Idempotency-Key")
		}
		_ = json.NewEncoder(w).Encode(value)
	}
	h := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer r.Body.Close()
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		fail := func(e error) {
			status, code := 503, "AREA_UNAVAILABLE"
			var i *Issue
			var g *GeometryIssue
			if errors.As(e, &i) {
				status, code = i.Status, i.Code
			}
			if errors.As(e, &g) {
				status, code = g.Status, g.Code
			}
			if errors.Is(e, access.ErrNotFound) || errors.Is(e, access.ErrDenied) {
				status, code = 404, "NOT_FOUND"
			}
			w.WriteHeader(status)
			_ = json.NewEncoder(w).Encode(map[string]string{"code": code})
		}
		path := strings.TrimPrefix(r.URL.Path, "/api/v1/areas")
		parts := strings.Split(strings.Trim(path, "/"), "/")
		if path == "" && r.Method == "GET" {
			if len(r.URL.Query()) > 1 || r.URL.Query().Get("after") == "" && r.URL.RawQuery != "" {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
			page, e := repo.List(r.Context(), a, r.URL.Query().Get("after"), 20)
			if e != nil {
				fail(e)
				return
			}
			_ = json.NewEncoder(w).Encode(page)
			return
		}
		if r.URL.RawQuery != "" {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		if len(parts) == 1 && parts[0] != "" && r.Method == "GET" {
			snapshot(w, r, parts[0], 0)
			return
		}
		if r.Header.Get("Content-Type") != "application/json" || r.Header.Get("Content-Encoding") != "" {
			fail(issue(415, "UNSUPPORTED_MEDIA_TYPE"))
			return
		}
		var receipt access.Receipt
		if path == "" && r.Method == "POST" || len(parts) == 1 && parts[0] != "" && r.Method == "PUT" {
			d, e := Decode(http.MaxBytesReader(w, r.Body, RequestBytes))
			if e != nil {
				fail(e)
				return
			}
			if path == "" {
				receipt, e = repo.Create(r.Context(), a, r.Header.Get("Idempotency-Key"), d)
			} else {
				expected, err := ParseETag(parts[0], r.Header.Get("If-Match"))
				if err != nil {
					fail(err)
					return
				}
				receipt, e = repo.Replace(r.Context(), a, parts[0], expected, r.Header.Get("Idempotency-Key"), d)
			}
			if e != nil {
				fail(e)
				return
			}
		} else if len(parts) == 2 && r.Method == "POST" && (parts[1] == "archive" || parts[1] == "restore") {
			expected, e := ParseETag(parts[0], r.Header.Get("If-Match"))
			if e != nil {
				fail(e)
				return
			}
			if parts[1] == "archive" {
				receipt, e = repo.Archive(r.Context(), a, parts[0], expected, r.Header.Get("Idempotency-Key"))
			} else {
				receipt, e = repo.Restore(r.Context(), a, parts[0], expected, r.Header.Get("Idempotency-Key"))
			}
			if e != nil {
				fail(e)
				return
			}
		} else {
			fail(issue(404, "NOT_FOUND"))
			return
		}
		writes.Add(1)
		snapshot(w, r, receipt.ResourceID, receipt.Revision)
	})
	t.Run("SavedMapsTransportCanonicalAckAndNonOwnerDenial", func(t *testing.T) {
		body := `{"name":"Wire oracle","attributes":{"decimal":0.12345678901234567890123456789},"geometry":{"type":"Polygon","coordinates":[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}}`
		request := httptest.NewRequest("POST", "/api/v1/areas", strings.NewReader(body))
		request.Header.Set("Content-Type", "application/json")
		request.Header.Set("Idempotency-Key", "saved-wire-oracle-0001")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, request)
		if w.Code != 200 || !strings.Contains(w.Body.String(), "0.12345678901234567890123456789") || !strings.Contains(w.Body.String(), `"committed_revision":1`) {
			t.Fatal(w.Code, w.Body.String())
		}
		var value struct {
			ID string `json:"id"`
		}
		_ = json.Unmarshal(w.Body.Bytes(), &value)
		if _, e := repo.Get(ctx, fixtureIdentity{"B", a.expires}, value.ID); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("non-owner disclosure", e)
		}
		if _, e := repo.Get(ctx, nil, value.ID); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("anonymous disclosure", e)
		}
		// Keep browser discovery empty initially without destroying history.
		if _, e := repo.Archive(ctx, a, value.ID, 1, "saved-wire-archive-0001"); e != nil {
			t.Fatal(e)
		}
	})
	if t.Failed() {
		return
	}
	if os.Getenv("MAPS_METADATA_FIXTURE") == "owned" {
		// Owned test binary only: fixed publisher A is not a product session.
		issuer, subject, _, _ := a.Authority()
		operator, e := pgx.Connect(ctx, revisionDSN(t, "operator"))
		if e != nil {
			t.Fatal(e)
		}
		if _, e := operator.Exec(ctx, `UPDATE spatial.actor_authorities SET role='publisher' WHERE issuer=$1 AND subject=$2`, issuer, subject); e != nil {
			t.Fatal(e)
		}
		_ = operator.Close(ctx)
	}
	var workflowHandler http.Handler
	var workflowInfo map[string]string
	var workflowStore savedroutes.Store
	if os.Getenv("MAPS_WORKFLOW_FIXTURE") == "owned" {
		var cleanup func()
		workflowHandler, workflowInfo, workflowStore, cleanup = workflowRoutes(t, a)
		defer cleanup()
	}
	server := &http.Server{Addr: ":8080", ReadHeaderTimeout: 2 * time.Second, ReadTimeout: 5 * time.Second, WriteTimeout: 8 * time.Second, MaxHeaderBytes: 8192}
	editor := EditorHandler(v)
	metadataHandler := md.Handler(md.SpatialStore{Authority: repo.Authority}, func(r *http.Request) access.Identity { return a })
	inspectHandler, err := inspection.Handler([]byte("owned-fixture-key-with-at-least-32-bytes"), func(r *http.Request) access.Identity { return a }, map[string]inspection.Reader{
		"saved-routes": func(ctx context.Context, p access.Identity, parts []string, at time.Time, after string) (md.Enrichment, error) {
			if os.Getenv("MAPS_WORKFLOW_FIXTURE") != "owned" || len(parts) != 2 {
				return md.Enrichment{}, md.ErrEnrichment
			}
			rev, e := strconv.ParseInt(parts[1], 10, 64)
			if e != nil {
				return md.Enrichment{}, md.ErrEnrichment
			}
			return workflowStore.Enrich(ctx, p, parts[0], rev, at, after)
		},
		"areas": func(ctx context.Context, p access.Identity, parts []string, at time.Time, after string) (md.Enrichment, error) {
			if len(parts) != 2 {
				return md.Enrichment{}, md.ErrEnrichment
			}
			rev, e := strconv.ParseInt(parts[1], 10, 64)
			if e != nil {
				return md.Enrichment{}, md.ErrEnrichment
			}
			return (md.SpatialStore{Authority: repo.Authority}).EnrichArea(ctx, p, parts[0], rev, at, after)
		},
	})
	if err != nil {
		t.Fatal(err)
	}
	server.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if workflowHandler != nil && r.URL.Path == "/api/fixture-workflow" {
			w.Header().Set("Cache-Control", "no-store")
			_ = json.NewEncoder(w).Encode(workflowInfo)
			return
		}
		if workflowHandler != nil && strings.HasPrefix(r.URL.Path, "/api/v1/saved-routes/") {
			workflowHandler.ServeHTTP(w, r)
			return
		}
		if strings.HasPrefix(r.URL.Path, "/api/v1/inspection/") && os.Getenv("MAPS_METADATA_FIXTURE") == "owned" {
			inspectHandler.ServeHTTP(w, r)
			return
		}

		if r.URL.Path == "/fixture-status" {
			_ = json.NewEncoder(w).Encode(map[string]int64{"writes": writes.Load(), "credential_leaks": editorCredentialLeaks.Load()})
			return
		}
		if strings.HasPrefix(r.URL.Path, "/api/v1/metadata/") && os.Getenv("MAPS_METADATA_FIXTURE") == "owned" {
			metadataHandler.ServeHTTP(w, r)
			return
		}
		if strings.HasPrefix(r.URL.Path, "/api/v1/area-editor/") {
			if r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "" {
				editorCredentialLeaks.Add(1)
			}
			editor.ServeHTTP(w, r)
			return
		}
		if strings.HasPrefix(r.URL.Path, "/api/v1/areas") {
			h.ServeHTTP(w, r)
			return
		}
		http.NotFound(w, r)
	})
	done := make(chan error, 1)
	go func() { done <- server.ListenAndServe() }()
	defer server.Close()
	deadline := time.Now().Add(35 * time.Minute)
	for time.Now().Before(deadline) {
		if _, e := os.Stat("/results/browser.done"); e == nil {
			return
		}
		select {
		case e := <-done:
			t.Fatal(e)
		default:
		}
		time.Sleep(100 * time.Millisecond)
	}
	t.Fatal("bounded saved maps fixture deadline")
}
