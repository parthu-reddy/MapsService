//go:build integration

package areas

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/server"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

// Fixture actor selection below is isolated setup, never a login or Java proof.
func overlayFixture(t *testing.T, repo Repository, a fixtureIdentity) func(http.ResponseWriter, *http.Request) bool {
	t.Helper()
	ctx := context.Background()
	b := fixtureIdentity{"B", a.expires}
	create := func(p fixtureIdentity, name, key string, lon string) string {
		d := revisionDoc(t, `{"name":"`+name+`","attributes":{"canary":"PRIVATE_`+p.subject+`"},"geometry":{"type":"Polygon","coordinates":[[[`+lon+`,12.974],[77.606,12.974],[77.606,12.98],[`+lon+`,12.98],[`+lon+`,12.974]]]}}`)
		r, e := repo.Create(ctx, p, key, d)
		if e != nil {
			t.Fatal("overlay seed", e)
		}
		return r.ResourceID
	}
	idA := create(a, "Private A", "overlay-owned-create-alpha", "77.600")
	idB := create(b, "Private B", "overlay-owned-create-bravo", "77.608")
	var selected atomic.Bool
	resolve := func(*http.Request) access.Identity {
		if selected.Load() {
			return b
		}
		return a
	}
	handler := server.Handler("spatial", OverlayHandler(repo, resolve))
	if os.Getenv("MAPS_SAVED_RESTART") != "owned" {
		t.Run("PrivateOverlayCurrentActorGrantAndNoStoreProjection", func(t *testing.T) {
			read := func(p access.Identity) string {
				t.Helper()
				raw, e := repo.Overlay(ctx, p, 0, 0, 0)
				if e != nil {
					t.Fatal(e)
				}
				return string(raw)
			}
			if raw := read(a); !strings.Contains(raw, idA) || strings.Contains(raw, idB) || strings.Contains(raw, "PRIVATE_A") {
				t.Fatal("A projection leaked other actor or attributes")
			}
			if raw := read(b); !strings.Contains(raw, idB) || strings.Contains(raw, idA) {
				t.Fatal("B projection leaked A")
			}
			if _, e := repo.Overlay(ctx, nil, 0, 0, 0); e != access.ErrUnauthenticated {
				t.Fatal("anonymous private overlay", e)
			}
			head, e := repo.Get(ctx, a, idA)
			if e != nil {
				t.Fatal(e)
			}
			if e = repo.Authority.Grant(ctx, a, idA, head.Revision, "urn:owned-area-fixture", "B", []string{"read"}); e != nil {
				t.Fatal(e)
			}
			if !strings.Contains(read(b), idA) {
				t.Fatal("explicit grant missing")
			}
			if e = repo.Authority.Revoke(ctx, a, idA, head.Revision, "urn:owned-area-fixture", "B"); e != nil {
				t.Fatal(e)
			}
			if strings.Contains(read(b), idA) {
				t.Fatal("revoked overlay survived current read")
			}
			w := httptest.NewRecorder()
			handler.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/areas/overlay/0/0/0", nil))
			if w.Code != 200 || w.Header().Get("Cache-Control") != "private, no-store" || !strings.HasPrefix(w.Header().Get("Content-Type"), "application/geo+json") {
				t.Fatal("private HTTP contract", w.Code, w.Header())
			}
		})
	}
	return func(w http.ResponseWriter, r *http.Request) bool {
		if strings.HasPrefix(r.URL.Path, "/api/v1/areas/overlay/") {
			handler.ServeHTTP(w, r)
			return true
		}
		if r.URL.Path == "/api/v1/auth/session" {
			w.Header().Set("Cache-Control", "no-store")
			w.Header().Set("Content-Type", "application/json")
			subject := "A"
			if selected.Load() {
				subject = "B"
			}
			_ = json.NewEncoder(w).Encode(map[string]any{"available": true, "authenticated": true, "mfa": true, "subject": subject, "csrf": strings.Repeat("a", 43), "expires_at": time.Now().Add(time.Hour).UTC().Format(time.RFC3339)})
			return true
		}
		if r.URL.Path != "/api/v1/areas/_overlay-fixture" {
			return false
		}
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Type", "application/json")
		if actor := r.URL.Query().Get("actor"); actor != "" {
			if actor != "A" && actor != "B" {
				w.WriteHeader(400)
				return true
			}
			selected.Store(actor == "B")
		}
		if grant := r.URL.Query().Get("grant"); grant != "" {
			head, e := repo.Get(r.Context(), a, idA)
			if e != nil {
				t.Fatal(e)
			}
			if grant == "1" {
				e = repo.Authority.Grant(r.Context(), a, idA, head.Revision, "urn:owned-area-fixture", "B", []string{"read"})
			} else {
				e = repo.Authority.Revoke(r.Context(), a, idA, head.Revision, "urn:owned-area-fixture", "B")
			}
			if e != nil {
				t.Error(e)
				w.WriteHeader(503)
				return true
			}
		}
		x, e := repo.Get(r.Context(), a, idA)
		if e != nil {
			w.WriteHeader(503)
			return true
		}
		_ = json.NewEncoder(w).Encode(map[string]any{"a": idA, "b": idB, "a_revision": x.Revision, "a_document_sha256": x.DocumentSHA256})
		return true
	}
}
