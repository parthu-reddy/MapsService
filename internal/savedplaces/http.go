package savedplaces

import (
	"net/http"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Handler maps a Repository to HTTP. The owning edge wraps it in the Java guard
// for current identity, Origin, CSRF and body admission.
func Handler(repo Repository, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		httpapi.Fail(w, r, 501, "NOT_IMPLEMENTED", "Saved places are not implemented.")
	})
}
