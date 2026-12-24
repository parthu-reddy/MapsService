package main

import (
	"bytes"
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/recoveryfence"
	"mapsservice.local/maps/internal/securityjournal"
)

func TestRecoveringFencesEveryProtectedPath(t *testing.T) {
	f, err := recoveryfence.New(recoveryScopes, 1<<16, 4, nil)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	reached := map[string]bool{}
	h := recovering(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { reached[r.URL.Path] = true; w.Write([]byte("{}")) }), f)
	status := func(path string) int {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		return w.Code
	}
	public := []string{"/api/v1/capabilities", "/api/v1/routes/capabilities", "/api/v1/routes/analyses/capabilities", "/api/v1/auth/session", "/api/v1/maps-session/session", "/terrain/1/2/3.png"}
	protected := map[string][]recoveryfence.Scope{
		"/api/v1/areas": {recoveryfence.Areas}, "/api/v1/places": {recoveryfence.Areas}, "/api/v1/places/x/archive": {recoveryfence.Areas}, "/api/v1/areas/x/export": {recoveryfence.Areas}, "/api/v1/area-editor/validate": {recoveryfence.Areas},
		"/api/v1/metadata/public/x": {recoveryfence.Areas}, "/api/v1/metadata/records/x/history": {recoveryfence.Areas}, "/api/v1/spatial/relations": {recoveryfence.Areas},
		"/api/v1/roads/sections/x": {recoveryfence.Roads}, "/api/v1/road-metadata/records/x": {recoveryfence.Roads}, "/api/v1/saved-routes/x": {recoveryfence.Roads},
		"/api/v1/inspection/public-routes/a/0": {recoveryfence.Roads}, "/api/v1/routes/directions": {recoveryfence.Controls}, "/api/v1/editor-routes/matrix": {recoveryfence.Controls},
		"/api/v1/search": all, "/api/v1/search/resources": all, "/api/v1/resources/x/export-jobs": all, "/api/v1/resource-jobs/x": all,
		"/api/v1/resource-grants/area/x": all, "/api/v1/machine/resource-jobs/x/execute": all, "/api/v1/not-yet-classified": all, "/": all,
	}
	for _, p := range public {
		if status(p) != 200 || !reached[p] {
			t.Fatal("public path fenced", p)
		}
	}
	for p := range protected {
		if status(p) != 503 || reached[p] {
			t.Fatal("protected path escaped the closed fence", p)
		}
	}
	if err := f.Reconcile(context.Background(), f.Ticket(), recoveryfence.Areas, recoveryfence.Review{
		ReconcileHistory: func(context.Context) error { return nil }, Invalidate: func(context.Context) error { return nil }, VerifyCurrent: func(context.Context) error { return nil },
	}); err != nil {
		t.Fatal(err)
	}
	for p, scopes := range protected {
		want := 503
		if len(scopes) == 1 && scopes[0] == recoveryfence.Areas {
			want = 200
		}
		if got := status(p); got != want {
			t.Fatal(p, got, want)
		}
	}
}

// An edge that cannot read its journal starts in every mode: it serves what needs no
// proof, keeps every protected scope closed and acknowledges no revoke. A setting that
// is wrong still stops the start.
func TestAnEdgeThatCannotReadItsJournalStartsClosed(t *testing.T) {
	defer access.UseSecurityJournal(nil)
	dir, keyFile := t.TempDir(), filepath.Join(t.TempDir(), "key")
	if err := os.WriteFile(keyFile, bytes.Repeat([]byte{7}, 32), 0o600); err != nil {
		t.Fatal(err)
	}
	t.Setenv("MAPS_SECURITY_JOURNAL_DIR", dir)
	t.Setenv("MAPS_SECURITY_JOURNAL_KEY_FILE", keyFile)
	t.Setenv("MAPS_INSTANCE", "edge-1")
	t.Setenv("MAPS_RECOVERY_MODE", "")
	if r, err := configureRecovery(nil, nil); err != nil || r.fence != nil {
		t.Fatal("a healthy normal start", err)
	}
	if err := os.WriteFile(filepath.Join(dir, "register.json"), []byte("{}"), 0o600); err != nil {
		t.Fatal(err)
	}
	for _, mode := range []string{"", "fenced"} {
		t.Setenv("MAPS_RECOVERY_MODE", mode)
		r, err := configureRecovery(nil, nil)
		if err != nil || r.fence == nil || r.reconciler == nil {
			t.Fatal(mode, "the edge did not start closed", err)
		}
		h := recovering(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.Write([]byte("{}")) }), r.fence)
		for path, want := range map[string]int{"/terrain/1/2/3.png": 200, "/api/v1/capabilities": 200, "/api/v1/areas": 503, "/api/v1/routes/directions": 503, "/api/v1/search": 503} {
			w := httptest.NewRecorder()
			h.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
			if w.Code != want {
				t.Fatal(mode, path, w.Code)
			}
		}
		if err := r.reconciler.Review(recoveryfence.Areas).ReconcileHistory(context.Background()); !errors.Is(err, securityjournal.ErrIntegrity) {
			t.Fatal(mode, "opened", err)
		}
		if err := r.writer.Record(context.Background(), access.Journaled{}); !errors.Is(err, securityjournal.ErrIntegrity) {
			t.Fatal(mode, "a change acknowledged", err)
		}
		r.close()
	}
	t.Setenv("MAPS_RECOVERY_MODE", "other")
	if _, err := configureRecovery(nil, nil); err == nil {
		t.Fatal("an unknown mode")
	}
	t.Setenv("MAPS_SECURITY_JOURNAL_DIR", filepath.Join(dir, "missing"))
	if _, err := configureRecovery(nil, nil); !errors.Is(err, securityjournal.ErrConfiguration) {
		t.Fatal("a missing folder", err)
	}
}
