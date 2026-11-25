package areapublication

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"mime"
	"net/http"
	"regexp"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/platform/httpapi"
)

var resourceID = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

// Handler stays unmounted in product binaries until the trusted Java adapter is
// reviewed. GET always authorizes anonymously, even with an editor cookie.
// The owner must supply verified principals and origin/CSRF controls for POST.
func Handler(s Service, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
		defer cancel()
		r = r.WithContext(ctx)
		started := time.Now()
		parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/api/v1/areas/"), "/")
		if !strings.HasPrefix(r.URL.Path, "/api/v1/areas/") || len(parts) != 2 || !resourceID.MatchString(parts[0]) || !(parts[1] == "publication" || parts[1] == "publish" || parts[1] == "withdraw") {
			httpapi.NotFound(w, r)
			return
		}
		read := parts[1] == "publication"
		stage := httpapi.AreaPublicationWrite
		if read {
			httpapi.Observe(r, httpapi.AreaRead)
			stage = httpapi.AreaPublicationProjectionRead
		} else {
			httpapi.Observe(r, httpapi.AreaMutation)
		}
		fail := func(err error) {
			status, code := 503, "AREA_PUBLICATION_UNAVAILABLE"
			var input *areas.Issue
			if ctx.Err() != nil {
				err = ctx.Err()
			}
			switch {
			case errors.As(err, &input):
				status, code = input.Status, input.Code
			case errors.Is(err, access.ErrUnauthenticated):
				status, code = 401, "AUTHENTICATION_REQUIRED"
			case errors.Is(err, access.ErrNotFound), errors.Is(err, access.ErrDenied):
				status, code = 404, "NOT_FOUND"
			case errors.Is(err, access.ErrPreconditionRequired):
				status, code = 428, "PRECONDITION_REQUIRED"
			case errors.Is(err, access.ErrStale):
				status, code = 409, "STALE_REVISION"
			case errors.Is(err, access.ErrIdempotencyConflict):
				status, code = 409, "IDEMPOTENCY_CONFLICT"
			case errors.Is(err, context.DeadlineExceeded):
				status, code = 504, "AREA_TIMEOUT"
			case errors.Is(err, context.Canceled):
				status, code = 499, "REQUEST_CANCELLED"
			case errors.Is(err, ErrProjectionSize):
				status, code = 413, "AREA_PUBLICATION_TOO_LARGE"
			}
			if status >= 500 || status == 499 {
				httpapi.DependencyFailure(ctx, stage, started, err)
			}
			httpapi.Fail(w, r, status, code, "The area publication request could not be completed.")
		}
		if read {
			if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r, "after") {
				return
			}
			if !resourceID.MatchString(r.URL.Query().Get("after")) && r.URL.Query().Has("after") {
				httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Invalid continuation.")
				return
			}
			out, err := s.Public(ctx, parts[0], r.URL.Query().Get("after"))
			if err != nil {
				fail(err)
				return
			}
			httpapi.JSON(w, 200, out)
			return
		}
		if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
			return
		}
		if r.Body == nil {
			r.Body = http.NoBody
		}
		defer r.Body.Close()
		stopClose := context.AfterFunc(ctx, func() { _ = r.Body.Close() })
		defer stopClose()
		var p access.Identity
		if resolve != nil {
			p = resolve(r)
		}
		if p == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		revision, err := areas.ParseETag(parts[0], r.Header.Get("If-Match"))
		if err != nil {
			fail(err)
			return
		}
		media, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
		if err != nil || media != "application/json" || r.Header.Get("Content-Encoding") != "" {
			httpapi.Fail(w, r, 415, "UNSUPPORTED_MEDIA_TYPE", "Use JSON.")
			return
		}
		raw, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 256))
		if err != nil {
			if ctx.Err() != nil {
				stage = httpapi.AreaRequestBodyRead
				fail(ctx.Err())
			} else {
				var limit *http.MaxBytesError
				code, status := "MALFORMED_REQUEST", 400
				if errors.As(err, &limit) {
					code, status = "PAYLOAD_TOO_LARGE", 413
				}
				httpapi.Fail(w, r, status, code, "Use an empty JSON object.")
			}
			return
		}
		var object map[string]json.RawMessage
		if json.Unmarshal(raw, &object) != nil || object == nil || len(object) != 0 || !bytes.Equal(bytes.TrimSpace(raw), []byte("{}")) {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Use an empty JSON object.")
			return
		}
		// The decision resolved before the upload covers the headers only; the
		// write uses the current decision taken once the body is validated.
		if p = resolve(r); p == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		var receipt access.Receipt
		if parts[1] == "publish" {
			receipt, err = s.Areas.Publish(ctx, p, parts[0], revision, r.Header.Get("Idempotency-Key"))
		} else {
			receipt, err = s.Areas.Withdraw(ctx, p, parts[0], revision, r.Header.Get("Idempotency-Key"))
		}
		if err != nil {
			fail(err)
			return
		}
		httpapi.JSON(w, 200, receipt)
	})
}
