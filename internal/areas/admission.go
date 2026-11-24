package areas

import (
	"net/http"

	"mapsservice.local/maps/internal/platform/httpapi"
)

// Pre-authority admission inspects request headers only. It never reads the
// body: an unauthenticated client must not make the edge buffer or decompress
// bytes before identity resolution. The domain handlers bound and read the
// body after authority, inside their concurrency slots and before parsing.

// AdmitSavedBody preserves the saved-area mutation contract: no content
// encoding, and a declared length above the limit is refused.
func AdmitSavedBody(w http.ResponseWriter, r *http.Request) bool {
	if r.Method != http.MethodPost && r.Method != http.MethodPut {
		return true
	}
	httpapi.Observe(r, httpapi.AreaMutation)
	if r.Header.Get("Content-Encoding") != "" {
		httpapi.Fail(w, r, http.StatusUnsupportedMediaType, "UNSUPPORTED_MEDIA_TYPE", "The request body is unavailable.")
		return false
	}
	return admitDeclaredLength(w, r)
}

// AdmitEditorBody refuses a declared wire length above the limit. Streamed
// and decoded-size overflow are refused by EditorHandler before parsing.
func AdmitEditorBody(w http.ResponseWriter, r *http.Request) bool {
	if r.Method != http.MethodPost {
		return true
	}
	httpapi.Observe(r, httpapi.AreaMutation)
	return admitDeclaredLength(w, r)
}

func admitDeclaredLength(w http.ResponseWriter, r *http.Request) bool {
	if r.ContentLength > RequestBytes {
		httpapi.Fail(w, r, http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE", "The request body is unavailable.")
		return false
	}
	return true
}
