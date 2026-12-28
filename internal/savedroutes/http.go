package savedroutes

import (
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
)

// SnapshotReader must perform a current authority check. Store implements it;
// the HTTP adapter never accepts an identity or a path from request data.
type SnapshotReader interface {
	Read(context.Context, access.Identity, string, int64) (Snapshot, error)
}

// ReadHandler is deliberately unmounted by default, pending product identity
// integration. Every current or explicitly requested historical snapshot
// reacquires current route authority, including its path-bound annotations.
func ReadHandler(store SnapshotReader, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer r.Body.Close()
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("Vary", "Cookie, Authorization")
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		started := time.Now()
		fail := func(status int, code string) {
			w.WriteHeader(status)
			_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": code}})
		}
		unavailable := func(cause error) {
			httpapi.ServerFault(r.Context(), httpapi.SavedRouteRead, started, 503, cause)
			fail(503, "SAVED_ROUTE_UNAVAILABLE")
		}
		const prefix = "/api/v1/saved-routes/"
		if !strings.HasPrefix(r.URL.Path, prefix) || r.URL.RawQuery != "" || r.URL.ForceQuery {
			fail(404, "NOT_FOUND")
			return
		}
		parts := strings.Split(strings.TrimPrefix(r.URL.Path, prefix), "/")
		id := parts[0]
		var revision int64
		if len(parts) != 1 {
			if len(parts) != 3 || parts[1] != "revisions" {
				fail(404, "NOT_FOUND")
				return
			}
			var err error
			revision, err = strconv.ParseInt(parts[2], 10, 64)
			if err != nil || revision < 1 || strconv.FormatInt(revision, 10) != parts[2] {
				fail(404, "NOT_FOUND")
				return
			}
		}
		if !uuid.MatchString(id) {
			fail(404, "NOT_FOUND")
			return
		}
		if r.Method != "GET" {
			w.Header().Set("Allow", "GET")
			fail(405, "METHOD_NOT_ALLOWED")
			return
		}
		if resolve == nil || store == nil {
			unavailable(errors.New("no store"))
			return
		}
		identity := resolve(r)
		if identity == nil {
			fail(404, "NOT_FOUND")
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
		defer cancel()
		value, err := store.Read(ctx, identity, id, revision)
		if err != nil {
			if errors.Is(err, access.ErrNotFound) || errors.Is(err, access.ErrDenied) || errors.Is(err, access.ErrUnauthenticated) {
				fail(404, "NOT_FOUND")
			} else {
				unavailable(err)
			}
			return
		}
		// An archived selection is retained in the domain but must not appear active.
		if value.ID != id || !label(value.Name) || value.Revision < 1 || revision != 0 && value.Revision != revision || value.PathRevision < 1 || value.PathRevision > value.Revision || len(value.Annotations) > MaxAnnotations || (value.State != "active" && value.State != "archived") {
			unavailable(errors.New("stored route is not consistent"))
			return
		}
		path, err := restore(value.Path.JSON())
		if err != nil {
			unavailable(err)
			return
		}
		notes := make([]map[string]any, 0, len(value.Annotations))
		for _, a := range value.Annotations {
			notes = append(notes, map[string]any{"id": a.ID, "revision": a.Revision, "path_revision": a.PathRevision, "scope": a.Scope, "anchors": a.Anchors, "record_json": string(a.Record)})
		}
		_ = json.NewEncoder(w).Encode(map[string]any{"id": id, "revision": value.Revision, "name": value.Name, "state": value.State, "path_revision": value.PathRevision, "path_json": string(path.JSON()), "path_sha256": path.SHA256(), "annotations": notes})
	})
}
