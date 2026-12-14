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
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/delivery"
	"mapsservice.local/maps/internal/inspection"
	md "mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/server"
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
	var repairMu sync.Mutex
	var repairHTTP []map[string]any
	defer func() {
		repairMu.Lock()
		defer repairMu.Unlock()
		raw, _ := json.Marshal(repairHTTP)
		if err := os.WriteFile("/results/repair-http.json", raw, 0600); err != nil {
			t.Error(err)
		}
	}()
	repairHandler := server.Handler("spatial", RepairHandler(repo, func(*http.Request) access.Identity { return a }))
	areaDelivery, err := delivery.New(repo.Authority, PrivateDelivery{}, func(*http.Request) (access.Identity, error) { return a, nil }, "https://owned.test")
	if err != nil {
		t.Fatal(err)
	}

	snapshot := func(w http.ResponseWriter, r *http.Request, id string, committed int64) {
		x, e := repo.Get(r.Context(), a, id)
		if e != nil {
			http.Error(w, `{"code":"NOT_FOUND"}`, 404)
			return
		}
		value := map[string]any{"id": x.ID, "revision": x.Revision, "lifecycle": x.Lifecycle, "etag": x.ETag(), "document_json": string(x.Document), "document_sha256": x.DocumentSHA256, "metadata_json": metadataFields(x.Document), "summary": x.Summary}
		if x.Repair != nil {
			value["repair"] = x.Repair
		}
		if committed > 0 {
			value["committed_revision"] = committed
			value["operation_key"] = r.Header.Get("Idempotency-Key")
		}
		_ = json.NewEncoder(w).Encode(value)
	}
	h := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer r.Body.Close()
		if r.URL.Path == "/api/v1/resources" || r.URL.Path == "/api/v1/search/resources" || strings.HasPrefix(r.URL.Path, "/api/v1/resources/") {
			areaDelivery.ServeHTTP(w, r)
			return
		}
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
		if r.URL.Path == "/api/v1/areas/repair" || strings.HasSuffix(r.URL.Path, "/repair") {
			recorder := httptest.NewRecorder()
			repairHandler.ServeHTTP(recorder, r)
			repairMu.Lock()
			repairHTTP = append(repairHTTP, map[string]any{"path": r.URL.Path, "method": r.Method, "request_id": recorder.Header().Get("X-Request-ID"), "status": recorder.Code, "headers": recorder.Header(), "body": json.RawMessage(recorder.Body.Bytes())})
			repairMu.Unlock()
			for name, values := range recorder.Header() {
				w.Header()[name] = values
			}
			if recorder.Code != 200 {
				w.WriteHeader(recorder.Code)
				_, _ = w.Write(recorder.Body.Bytes())
				return
			}
			var receipt access.Receipt
			if json.Unmarshal(recorder.Body.Bytes(), &receipt) != nil {
				fail(access.ErrUnavailable)
				return
			}
			writes.Add(1)
			snapshot(w, r, receipt.ResourceID, receipt.Revision)
			return
		}
		path := strings.TrimPrefix(r.URL.Path, "/api/v1/areas")
		parts := strings.Split(strings.Trim(path, "/"), "/")
		if len(parts) == 2 && parts[1] == "export" {
			ReadHandler(repo, func(*http.Request) access.Identity { return a }).ServeHTTP(w, r)
			return
		}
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
	if os.Getenv("MAPS_SAVED_RESTART") != "owned" {
		t.Run("SavedMapsAcceptedRepairConsentAndAtomicProvenance", func(t *testing.T) { runRepairConsentNative(t, ctx, repo, v, a) })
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
			canonical, err := repo.Get(ctx, a, value.ID)
			if err != nil {
				t.Fatal(err)
			}
			checkExport := func(actor access.Identity, status int) {
				t.Helper()
				req := httptest.NewRequest("GET", "/api/v1/areas/"+value.ID+"/export", nil)
				req.Header.Set("If-None-Match", canonical.ETag())
				req.Header.Set("X-User-ID", "A")
				out := httptest.NewRecorder()
				ReadHandler(repo, func(*http.Request) access.Identity { return actor }).ServeHTTP(out, req)
				if out.Code != status || out.Header().Get("Cache-Control") != "private, no-store" || out.Header().Get("X-Content-Type-Options") != "nosniff" {
					t.Fatal("export transport status/headers", out.Code)
				}
				if status == 200 {
					want := `{"format":"maps-area-v1","crs":"EPSG:4326","document":` + string(canonical.Document) + `}`
					if out.Body.String() != want || out.Header().Get("ETag") != canonical.ETag() || out.Header().Get("Content-Type") != "application/json" || out.Header().Get("Content-Disposition") != `attachment; filename="area-`+value.ID+`.json"` {
						t.Fatal("export changed canonical bytes or identity")
					}
				} else if strings.Contains(out.Body.String(), "Wire oracle") || out.Header().Get("ETag") != "" || out.Header().Get("Content-Disposition") != "" {
					t.Fatal("export refusal disclosed private fields")
				}
			}
			singleConfig := pool.Config()
			singleConfig.MaxConns = 1
			singlePool, err := pgxpool.NewWithConfig(ctx, singleConfig)
			if err != nil {
				t.Fatal(err)
			}
			defer singlePool.Close()
			var discoveryActor access.Identity = a
			discover, err := delivery.New(access.Store{DB: singlePool}, PrivateDelivery{}, func(*http.Request) (access.Identity, error) { return discoveryActor, nil }, "https://owned.test")
			if err != nil {
				t.Fatal(err)
			}
			checkDiscovery := func(actor access.Identity, visible bool) {
				t.Helper()
				discoveryActor = actor
				out := httptest.NewRecorder()
				discover.ServeHTTP(out, httptest.NewRequest("GET", "/api/v1/search/resources?q=Wire&limit=1", nil))
				if out.Code != 200 || out.Header().Get("Cache-Control") != "private, no-store" {
					t.Fatal("current one-connection discovery failed", out.Code)
				}
				var result struct {
					Items []struct {
						ID, Kind, Label string
						Revision        int64
					}
				}
				if json.Unmarshal(out.Body.Bytes(), &result) != nil || (len(result.Items) == 1) != visible || len(result.Items) > 1 {
					t.Fatal("discovery disclosed an unauthorized candidate")
				}
				if visible && (result.Items[0].ID != value.ID || result.Items[0].Kind != "area" || result.Items[0].Revision != 1 || result.Items[0].Label != "Wire oracle") {
					t.Fatal("discovery summary identity changed")
				}
				if strings.Contains(out.Body.String(), "decimal") || strings.Contains(out.Body.String(), "geometry") || strings.Contains(out.Body.String(), "document_json") {
					t.Fatal("discovery summary leaked document fields")
				}
			}
			checkDiscovery(a, true)
			checkDiscovery(nil, false)
			checkDiscovery(fixtureIdentity{"B", a.expires}, false)
			// Both projections use the same one-connection authority transaction.
			discoveryActor = a
			for _, suffix := range []string{"", "/export"} {
				out := httptest.NewRecorder()
				discover.ServeHTTP(out, httptest.NewRequest("GET", "/api/v1/resources/"+value.ID+suffix, nil))
				if out.Code != 200 || !strings.Contains(out.Body.String(), "0.12345678901234567890123456789") {
					t.Fatal("one-connection canonical projection failed", out.Code)
				}
			}
			checkExport(a, 200)
			checkExport(nil, 404)
			b := fixtureIdentity{"B", a.expires}
			checkExport(b, 404)
			if err := repo.Authority.Grant(ctx, a, value.ID, 1, "urn:owned-area-fixture", "B", []string{"read"}); err != nil {
				t.Fatal(err)
			}
			checkExport(b, 404) // Read permission never implies export permission.
			checkDiscovery(b, true)
			if err := repo.Authority.Grant(ctx, a, value.ID, 1, "urn:owned-area-fixture", "B", []string{"read", "export"}); err != nil {
				t.Fatal(err)
			}
			checkExport(b, 200)
			if err := repo.Authority.Revoke(ctx, a, value.ID, 1, "urn:owned-area-fixture", "B"); err != nil {
				t.Fatal(err)
			}
			checkExport(b, 404)
			checkDiscovery(b, false)
			t.Run("RecoveryFenceStaleGrantAndUnknownHistory", func(t *testing.T) {
				runRecoveryFenceNative(t, ctx, repo, a, b, value.ID)
			})
			// Keep browser discovery empty initially without destroying history.
			if _, e := repo.Archive(ctx, a, value.ID, 1, "saved-wire-archive-0001"); e != nil {
				t.Fatal(e)
			}
		})
	}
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
	var overlayHook func(http.ResponseWriter, *http.Request) bool
	if os.Getenv("MAPS_PRIVATE_OVERLAYS") == "owned" {
		overlayHook = overlayFixture(t, repo, a)
	}
	server.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if overlayHook != nil && overlayHook(w, r) {
			return
		}
		if r.URL.Path == "/api/v1/areas/_fixture-restart" && r.Method == "POST" {
			if err := os.WriteFile("/results/restart.request", []byte("owned application process restart"), 0600); err != nil {
				w.WriteHeader(503)
				return
			}
			w.WriteHeader(204)
			go func() { time.Sleep(50 * time.Millisecond); _ = server.Close() }()
			return
		}
		// Fixed-principal saved-area fixture session, not Java authentication.
		// The browser's real SessionController must not see an unrelated edge
		// outage while the private native fixture is deliberately available.
		if r.URL.Path == "/api/v1/auth/session" {
			w.Header().Set("Cache-Control", "no-store")
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(map[string]any{"available": true, "authenticated": true, "mfa": true, "subject": a.subject, "csrf": strings.Repeat("a", 43), "expires_at": a.expires.UTC().Format(time.RFC3339)})
			return
		}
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
			var consents int64
			if err := pool.QueryRow(r.Context(), `SELECT count(*) FROM spatial.area_repair_consents`).Scan(&consents); err != nil {
				w.WriteHeader(503)
				return
			}
			_ = json.NewEncoder(w).Encode(map[string]int64{"writes": writes.Load(), "credential_leaks": editorCredentialLeaks.Load(), "process_id": int64(os.Getpid()), "repair_consents": consents})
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
		if r.URL.Path == "/api/v1/resources" || r.URL.Path == "/api/v1/search/resources" || strings.HasPrefix(r.URL.Path, "/api/v1/resources/") {
			areaDelivery.ServeHTTP(w, r)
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
			if errors.Is(e, http.ErrServerClosed) {
				if _, err := os.Stat("/results/restart.request"); err == nil {
					return
				}
			}
			t.Fatal(e)
		default:
		}
		time.Sleep(100 * time.Millisecond)
	}
	t.Fatal("bounded saved maps fixture deadline")
}

func TestNativeSavedMapsRestart(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" || os.Getenv("MAPS_SAVED_HOLD") != "owned" {
		t.Skip("owned restart process only")
	}
	t.Setenv("MAPS_SAVED_RESTART", "owned")
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	pool, err := pgxpool.New(ctx, revisionDSN(t, "spatial"))
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	validator, err := NewCandidateValidator(ctx, pool, "81000000-0000-4000-8000-000000000001", "synthetic")
	if err != nil {
		t.Fatal(err)
	}
	runNativeSavedMaps(t, validator)
}
