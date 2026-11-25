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

// RepairHandler is an unmounted trusted-principal command adapter. A read-only
// preview never reaches it implicitly. The original document uses the existing
// body budget; the separate strong preview precondition carries explicit consent.
// Product mounting still requires the shared Java/CSRF/origin/quota boundary.
func RepairHandler(repo Repository, resolve func(*http.Request) access.Identity) http.Handler {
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
			if ctx.Err() != nil {
				err = ctx.Err()
			}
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
				httpapi.DependencyFailure(ctx, stage, started, err)
			}
			httpapi.Fail(w, r, status, code, "The accepted area repair could not be saved.")
		}
		id := ""
		if r.URL.Path != "/api/v1/areas/repair" {
			prefix, suffix := "/api/v1/areas/", "/repair"
			if !strings.HasPrefix(r.URL.Path, prefix) || !strings.HasSuffix(r.URL.Path, suffix) {
				httpapi.NotFound(w, r)
				return
			}
			id = strings.TrimSuffix(strings.TrimPrefix(r.URL.Path, prefix), suffix)
			if !coverageUUID.MatchString(id) {
				httpapi.NotFound(w, r)
				return
			}
		}
		if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
			return
		}
		if resolve == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		principal := resolve(r)
		if principal == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		for _, name := range []string{"If-Repair-Match", "If-Match", "Idempotency-Key"} {
			if len(r.Header.Values(name)) > 1 {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
		}
		preview, err := parseRepairMatch(r.Header.Get("If-Repair-Match"))
		if err != nil {
			fail(err)
			return
		}
		expected := int64(0)
		if id != "" {
			var err error
			expected, err = ParseETag(id, r.Header.Get("If-Match"))
			if err != nil {
				fail(err)
				return
			}
		} else if r.Header.Get("If-Match") != "" {
			fail(issue(400, "MALFORMED_REQUEST"))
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
				err = issue(413, "PAYLOAD_TOO_LARGE")
			} else if ctx.Err() == nil {
				// The stream ended without its terminator while the client was still
				// connected: a malformed request, not an unavailable dependency.
				err = issue(400, "MALFORMED_REQUEST")
			}
			fail(err)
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
		receipt, err := repo.AcceptRepair(ctx, principal, id, expected, r.Header.Get("Idempotency-Key"), document, preview)
		if err != nil {
			fail(err)
			return
		}
		httpapi.JSON(w, 200, receipt)
	})
}

func parseRepairMatch(tag string) (string, error) {
	if tag == "" {
		return "", issue(428, "REPAIR_PREVIEW_REQUIRED")
	}
	const prefix = `"area-repair:`
	preview := strings.TrimSuffix(strings.TrimPrefix(tag, prefix), `"`)
	if !strings.HasPrefix(tag, prefix) || !strings.HasSuffix(tag, `"`) || !repairHashPattern.MatchString(preview) {
		return "", issue(400, "MALFORMED_REQUEST")
	}
	return preview, nil
}
