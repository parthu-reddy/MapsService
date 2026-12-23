package main

import (
	"context"
	"net/http"
	"net/http/httptest"
	"testing"

	"mapsservice.local/maps/internal/recoveryfence"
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
