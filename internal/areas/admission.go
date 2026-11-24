package areas

import (
	"net/http"

	"mapsservice.local/maps/internal/platform/httpapi"
)

// AdmitSavedBody preserves the saved-area mutation contract: no content encoding.
func AdmitSavedBody(w http.ResponseWriter, r *http.Request) bool {
	if r.Method != http.MethodPost && r.Method != http.MethodPut {
		return true
	}
	httpapi.Observe(r, httpapi.AreaMutation)
	if r.Header.Get("Content-Encoding") != "" {
		httpapi.Fail(w, r, http.StatusUnsupportedMediaType, "UNSUPPORTED_MEDIA_TYPE", "The request body is unavailable.")
		return false
	}
	return httpapi.BoundBody(w, r, RequestBytes, RequestBytes)
}

// AdmitEditorBody bounds both the wire body and its decoded representation.
func AdmitEditorBody(w http.ResponseWriter, r *http.Request) bool {
	if r.Method != http.MethodPost {
		return true
	}
	httpapi.Observe(r, httpapi.AreaMutation)
	return httpapi.BoundBody(w, r, RequestBytes, RequestBytes)
}
