package edge

import (
	"net/http"

	"mapsservice.local/maps/internal/businessplaces"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/marketplace"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// HandlerWithServices mounts the relay to the services door and our own places. Without a door the services paths say that
// services are not available now, and there is no list of places.
func HandlerWithServices(auth *identity.JavaAdapter, door *marketplace.Door, places *businessplaces.Keeper, next http.Handler) http.Handler {
	mux := http.NewServeMux()
	relay := marketplace.Handler(auth, door)
	mux.Handle("/api/v1/marketplace/", relay)
	mux.Handle("/api/v1/chat/", relay)
	mux.HandleFunc("/api/v1/marketplace/map-places", httpapi.NotFound)
	if places != nil {
		mux.Handle("GET /api/v1/marketplace/map-places", auth.Wrap(places))
	}
	mux.Handle("/", next)
	return mux
}
