package edge

import (
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
)

type Feature struct {
	Available bool   `json:"available"`
	Reason    string `json:"reason"`
}
type Capabilities struct {
	APIVersion string             `json:"api_version"`
	CountryISO string             `json:"country_iso"`
	Release    *string            `json:"release"`
	Features   map[string]Feature `json:"features"`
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
	mux.HandleFunc("/api/v1/capabilities", func(w http.ResponseWriter, r *http.Request) {
		httpapi.Observe(r, httpapi.CapabilitiesOperation)
		if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
			return
		}
		features := map[string]Feature{}
		for _, name := range []string{"map", "postal", "routing", "editing", "search", "terrain"} {
			features[name] = Feature{false, "DATA_RELEASE_UNAVAILABLE"}
		}
		httpapi.JSON(w, 200, Capabilities{"v1", "IN", nil, features})
	})
	mux.HandleFunc("/", httpapi.NotFound)
	return mux
}
