package areas

import (
	"bytes"
	"context"
	"errors"
	"io"
	"mime"
	"net/http"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// ReplacementHandler accepts a complete area document for PUT or PATCH. PATCH
// does not imply JSON Merge Patch or grant authority to fields in the body.
// The owner supplies a verified principal and shared CSRF/origin/quota controls;
// product binaries keep this adapter unmounted until Java integration passes.
func ReplacementHandler(repo Repository, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
		defer cancel()
		r = r.WithContext(ctx)
		if r.Body == nil {
			r.Body = http.NoBody
		}
		defer r.Body.Close()
		stopClose := context.AfterFunc(ctx, func() { _ = r.Body.Close() })
		defer stopClose()
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		httpapi.Observe(r, httpapi.AreaMutation)
		started := time.Now()
		stage := httpapi.AreaRevisionWrite
		fail := func(err error) {
			status, code := 503, "AREA_UNAVAILABLE"
			var input *Issue
			var geometry *GeometryIssue
			switch {
			case errors.As(err, &input):
				status, code = input.Status, input.Code
			case errors.As(err, &geometry):
				status, code = geometry.Status, geometry.Code
			case errors.Is(err, access.ErrUnauthenticated):
				status, code = 401, "AUTHENTICATION_REQUIRED"
			case errors.Is(err, access.ErrNotFound), errors.Is(err, access.ErrDenied):
				status, code = 404, "NOT_FOUND"
			case errors.Is(err, context.DeadlineExceeded):
				status, code = 504, "AREA_TIMEOUT"
			case errors.Is(err, context.Canceled):
				status, code = 499, "REQUEST_CANCELLED"
			}
			if status >= 500 || status == 499 {
				httpapi.DependencyFailure(r.Context(), stage, started, err)
			}
			httpapi.Fail(w, r, status, code, "The area update could not be completed.")
		}
		id := strings.TrimPrefix(r.URL.Path, "/api/v1/areas/")
		if !strings.HasPrefix(r.URL.Path, "/api/v1/areas/") || !coverageUUID.MatchString(id) {
			httpapi.NotFound(w, r)
			return
		}
		if r.Method != http.MethodPut && r.Method != http.MethodPatch {
			w.Header().Set("Allow", "PUT, PATCH")
			httpapi.Fail(w, r, 405, "METHOD_NOT_ALLOWED", "Use PUT or PATCH with a complete area document.")
			return
		}
		if httpapi.RejectQuery(w, r) {
			return
		}
		var principal access.Identity
		if resolve != nil {
			principal = resolve(r)
		}
		if principal == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		revision, err := ParseETag(id, r.Header.Get("If-Match"))
		if err != nil {
			fail(err)
			return
		}
		media, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
		if err != nil || media != "application/json" || r.Header.Get("Content-Encoding") != "" {
			fail(issue(415, "UNSUPPORTED_MEDIA_TYPE"))
			return
		}
		if r.ContentLength > RequestBytes {
			fail(issue(413, "PAYLOAD_TOO_LARGE"))
			return
		}
		raw, err := io.ReadAll(http.MaxBytesReader(w, r.Body, RequestBytes))
		if err != nil {
			stage = httpapi.AreaRequestBodyRead
			var limit *http.MaxBytesError
			if errors.As(err, &limit) {
				fail(issue(413, "PAYLOAD_TOO_LARGE"))
			} else if ctx.Err() != nil {
				fail(ctx.Err())
			} else {
				fail(issue(400, "MALFORMED_REQUEST"))
			}
			return
		}
		document, err := Decode(bytes.NewReader(raw))
		if err != nil {
			fail(err)
			return
		}
		// The decision resolved before the upload covers the headers only; the
		// write uses the current decision taken once the document is ready.
		if principal = resolve(r); principal == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		receipt, err := repo.Replace(r.Context(), principal, id, revision, r.Header.Get("Idempotency-Key"), document)
		if err != nil {
			if ctx.Err() != nil {
				err = ctx.Err()
			}
			fail(err)
			return
		}
		httpapi.JSON(w, 200, receipt)
	})
}
