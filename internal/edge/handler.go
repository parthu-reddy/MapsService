package edge

import (
	"context"
	"net/http"
	"strings"
	"time"

	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/releases"
)

type Feature struct {
	Available bool   `json:"available"`
	Reason    string `json:"reason"`
}

// MapURLs are the immutable public URLs of the active release's map. A switch
// or rollback advertises the other release's URLs; it never rewrites one.
type MapURLs struct {
	TileJSON string            `json:"tilejson"`
	Styles   map[string]string `json:"styles"`
}
type Capabilities struct {
	APIVersion      string             `json:"api_version"`
	CountryISO      string             `json:"country_iso"`
	Release         *string            `json:"release"`
	ReleaseRevision int64              `json:"release_revision"`
	Features        map[string]Feature `json:"features"`
	Map             *MapURLs           `json:"map"`
}

// Fixed capability reasons. Only the map follows the active release today.
const (
	ReasonUnavailable   = "DATA_RELEASE_UNAVAILABLE"
	ReasonActive        = "RELEASE_ACTIVE"
	ReasonPublicUnbound = "PUBLIC_MAP_UNBOUND"
)

// CurrentRelease is releases.Store.Current; nil means no release administration
// is composed, so no release is active.
type CurrentRelease func(context.Context) (releases.Snapshot, error)

// capabilities answers from one Current snapshot per request. It is no-store,
// so a switch, rollback or withdrawal is seen by the next request.
func capabilities(current CurrentRelease, publicURL string) http.HandlerFunc {
	base := strings.TrimSuffix(publicURL, "/")
	return func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.CapabilitiesOperation)
		w.Header().Set("Cache-Control", "no-store")
		if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
			return
		}
		out := Capabilities{APIVersion: "v1", CountryISO: "IN", Features: map[string]Feature{}}
		for _, name := range []string{"map", "postal", "routing", "editing", "search", "terrain"} {
			out.Features[name] = Feature{false, ReasonUnavailable}
		}
		if current != nil {
			started := time.Now()
			s, err := current(r.Context())
			if err != nil {
				logger, request := httpapi.RequestDiagnostics(r.Context())
				logger.WarnContext(r.Context(), "capabilities_release_unavailable", "operation", "capabilities", "stage", "current_release", "request_id", request, "duration_seconds", time.Since(started).Seconds(), "error_kind", "release_unavailable")
				httpapi.Fail(w, r, http.StatusServiceUnavailable, "RELEASE_UNAVAILABLE", "The current release could not be read.")
				return
			}
			out.ReleaseRevision = s.Revision
			if s.SHA256 != "" {
				sha := s.SHA256
				out.Release = &sha
				out.Features["map"] = Feature{false, ReasonPublicUnbound}
				if s.Public != nil {
					assets := base + "/assets/" + s.Public.AssetsRevision + "/styles/"
					out.Features["map"] = Feature{true, ReasonActive}
					out.Map = &MapURLs{TileJSON: base + "/public/" + s.Public.TilesRevision + "/basemap.json", Styles: map[string]string{"streets": assets + "streets.json", "dark": assets + "dark.json"}}
				}
			}
		}
		httpapi.JSON(w, 200, out)
	}
}

func Handler() http.Handler {
	return HandlerWithIdentity(nil)
}

func HandlerWithIdentity(auth http.Handler) http.Handler {
	return HandlerWithResources(auth, nil)
}

// HandlerWithResources composes a trusted in-process resource adapter. No user
// identity header is forwarded to an unauthenticated internal network service.
func HandlerWithResources(auth, resources http.Handler) http.Handler {
	mux := http.NewServeMux()
	if resources != nil {
		for _, path := range []string{"/api/v1/resources", "/api/v1/resources/", "/api/v1/search/resources", "/api/v1/resource-jobs/", "/api/v1/machine/resource-jobs/"} {
			mux.Handle(path, resources)
		}
	}
	if auth != nil {
		mux.Handle("/api/v1/auth/", auth)
		if _, ok := auth.(*identity.JavaAdapter); ok {
			mux.Handle("/api/v1/maps-session/", auth)
		}
	} else {
		unavailable := func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Cache-Control", "no-store")
			if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
				return
			}
			httpapi.JSON(w, 200, identity.SessionView{})
		}
		mux.HandleFunc("/api/v1/auth/session", unavailable)
		mux.HandleFunc("/api/v1/maps-session/session", unavailable)
	}
	mux.HandleFunc("/api/v1/capabilities", capabilities(nil, ""))
	mux.HandleFunc("/", httpapi.NotFound)
	return mux
}
