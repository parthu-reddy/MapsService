package edge

import (
	"mapsservice.local/maps/internal/identity"
	"net/http"
)

// Terrain is public data, with source admission owned by its pinned handler.
// The direct hop still needs the configured gateway peer and bounded wrapper;
// there is no current human resolution and no generic filesystem proxy.
func HandlerWithTerrain(auth *identity.JavaAdapter, terrain, next http.Handler) http.Handler {
	if next == nil {
		next = HandlerWithIdentity(auth)
	}
	if auth == nil || terrain == nil {
		return next
	}
	mux := http.NewServeMux()
	mux.Handle("/terrain/", auth.Wrap(terrain))
	mux.Handle("/", next)
	return mux
}
