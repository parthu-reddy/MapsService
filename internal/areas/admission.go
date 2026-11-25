package areas

import (
	"net/http"

	"mapsservice.local/maps/internal/platform/httpapi"
)

// Pre-authority admission inspects request headers only. It never reads the
// body: an unauthenticated client must not make the edge buffer bytes before
// identity resolution. Compressed request bodies are unsupported, so a declared
// content coding is refused here from headers alone. The domain handlers bound and read the
// body after authority, inside their concurrency slots and before parsing.

// AdmitSavedBody refuses a declared content coding and a declared length
// above the limit for saved-area mutations.
func AdmitSavedBody(w http.ResponseWriter, r *http.Request) bool {
	if r.Method != http.MethodPost && r.Method != http.MethodPut {
		return true
	}
	return admitDeclared(w, r)
}

// AdmitEditorBody applies the same header-only refusals to editor requests.
// Streamed overflow is refused by EditorHandler before parsing.
func AdmitEditorBody(w http.ResponseWriter, r *http.Request) bool {
	if r.Method != http.MethodPost {
		return true
	}
	return admitDeclared(w, r)
}

func admitDeclared(w http.ResponseWriter, r *http.Request) bool {
	httpapi.Observe(r, httpapi.AreaMutation)
	if httpapi.HasContentEncoding(r) {
		httpapi.Fail(w, r, http.StatusUnsupportedMediaType, "UNSUPPORTED_MEDIA_TYPE", "The request body is unavailable.")
		return false
	}
	if r.ContentLength > RequestBytes {
		httpapi.Fail(w, r, http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE", "The request body is unavailable.")
		return false
	}
	return true
}
