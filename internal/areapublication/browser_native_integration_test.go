//go:build integration

package areapublication

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/server"
)

// Fixed publisher is an isolated local transport fixture, not authentication.
func runPublicationBrowser(t *testing.T, repo areas.Repository, v *areas.Validator, a, p identity, md metadata.SpatialStore) {
	t.Helper()
	ctx := context.Background()
	const shape = `{"type":"Polygon","coordinates":[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]],[[77.602,12.976],[77.602,12.978],[77.604,12.978],[77.604,12.976],[77.602,12.976]]]}`
	candidate, e := repo.Create(ctx, a, "publication-browser-create-01", document(t, "Browser complete approved area", shape))
	if e != nil {
		t.Fatal(e)
	}
	if e = repo.Authority.Grant(ctx, a, candidate.ResourceID, 1, issuer, p.subject, []string{"read", "publish"}); e != nil {
		t.Fatal(e)
	}
	var publicRecord, privateRecord string
	for i, attrs := range []string{`{"value":"BROWSER_PUBLIC_ORACLE","decimal":0.12345678901234567890123456789}`, `{"value":"BROWSER_PRIVATE_CANARY"}`} {
		raw := `{"schema_version":1,"subject_kind":"custom_area","subject_id":"` + candidate.ResourceID + `","subject_revision":"1","attributes":` + attrs + `}`
		d, e := metadata.DecodeRecord(strings.NewReader(raw))
		if e != nil {
			t.Fatal(e)
		}
		key := "publication-browser-record-private"
		if i == 0 {
			key = "publication-browser-record-public"
		}
		r, e := md.CreateAreaRecord(ctx, a, key, d)
		if e != nil {
			t.Fatal(e)
		}
		if i == 0 {
			publicRecord = r.ResourceID
			if e = repo.Authority.Grant(ctx, a, r.ResourceID, 1, issuer, p.subject, []string{"read", "publish"}); e != nil {
				t.Fatal(e)
			}
			if _, e = md.Publish(ctx, p, r.ResourceID, "publication-browser-record-publish", 1, "Reviewed public browser record"); e != nil {
				t.Fatal(e)
			}
		} else {
			privateRecord = r.ResourceID
		}
	}
	handler := server.Handler("spatial", Handler(Service{Areas: repo}, func(*http.Request) access.Identity { return p }))
	editor := areas.EditorHandler(v)
	srv := &http.Server{Addr: ":8080", ReadHeaderTimeout: 2 * time.Second, ReadTimeout: 5 * time.Second, WriteTimeout: 8 * time.Second, MaxHeaderBytes: 8192}
	srv.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		if r.URL.Path == "/fixture-status" {
			_ = json.NewEncoder(w).Encode(map[string]string{"status": "owned-publication-ready"})
			return
		}
		// Studio opens for a signed-in account only, so the page is given the fixture's one. This is not Java
		// authentication: publishing is decided by the owned grants above.
		if r.URL.Path == "/api/v1/auth/session" {
			_ = json.NewEncoder(w).Encode(map[string]any{"available": true, "authenticated": true, "mfa": true, "subject": "owned-fixture", "csrf": strings.Repeat("a", 43), "expires_at": time.Now().Add(time.Hour).UTC().Format(time.RFC3339)})
			return
		}
		if r.URL.Path == "/api/v1/areas/_publication-fixture" {
			_ = json.NewEncoder(w).Encode(map[string]string{"area_id": candidate.ResourceID, "public_record_id": publicRecord, "private_record_id": privateRecord})
			return
		}
		if strings.HasPrefix(r.URL.Path, "/api/v1/area-editor/") {
			editor.ServeHTTP(w, r)
			return
		}
		if strings.HasSuffix(r.URL.Path, "/publication") {
			handler.ServeHTTP(w, r)
			return
		}
		if strings.HasSuffix(r.URL.Path, "/publish") || strings.HasSuffix(r.URL.Path, "/withdraw") {
			result := httptest.NewRecorder()
			handler.ServeHTTP(result, r)
			for name, values := range result.Header() {
				w.Header()[name] = values
			}
			if result.Code != 200 {
				w.WriteHeader(result.Code)
				_, _ = w.Write(result.Body.Bytes())
				return
			}
			var receipt access.Receipt
			if json.Unmarshal(result.Body.Bytes(), &receipt) != nil {
				http.Error(w, `{"code":"AREA_UNAVAILABLE"}`, 503)
				return
			}
			x, e := repo.GetSavedView(r.Context(), p, receipt.ResourceID)
			if e != nil {
				http.Error(w, `{"code":"NOT_FOUND"}`, 404)
				return
			}
			_ = json.NewEncoder(w).Encode(struct {
				areas.SavedView
				Committed int64  `json:"committed_revision"`
				Key       string `json:"operation_key"`
			}{x, receipt.Revision, r.Header.Get("Idempotency-Key")})
			return
		}
		if r.URL.Path == "/api/v1/areas" && r.Method == "GET" {
			page, e := repo.List(r.Context(), p, r.URL.Query().Get("after"), 20)
			if e != nil {
				http.Error(w, `{"code":"AREA_UNAVAILABLE"}`, 503)
				return
			}
			_ = json.NewEncoder(w).Encode(page)
			return
		}
		id := strings.TrimPrefix(r.URL.Path, "/api/v1/areas/")
		if r.Method == "GET" && resourceID.MatchString(id) {
			x, e := repo.GetSavedView(r.Context(), p, id)
			if e != nil {
				http.Error(w, `{"code":"NOT_FOUND"}`, 404)
				return
			}
			_ = json.NewEncoder(w).Encode(x)
			return
		}
		http.NotFound(w, r)
	})
	done := make(chan error, 1)
	go func() { done <- srv.ListenAndServe() }()
	defer srv.Close()
	deadline := time.Now().Add(12 * time.Minute)
	for time.Now().Before(deadline) {
		if _, e := os.Stat("/results/browser.done"); e == nil {
			return
		}
		select {
		case e := <-done:
			if !errors.Is(e, http.ErrServerClosed) {
				t.Fatal(e)
			}
			return
		default:
		}
		time.Sleep(100 * time.Millisecond)
	}
	t.Fatal("bounded publication browser fixture deadline")
}
