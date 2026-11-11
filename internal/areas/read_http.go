package areas

import (
	"context"
	"errors"
	"net/http"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// ReadHandler exposes bounded repository reads to an owning trusted transport.
// Anonymous reads return only currently published resources. Caller headers
// never create a principal. Product mounting waits for Java integration.
func ReadHandler(repo Repository, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		httpapi.Observe(r, httpapi.AreaRead)
		ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
		defer cancel()
		r = r.WithContext(ctx)
		started := time.Now()
		fail := func(err error) {
			status, code := 503, "AREA_UNAVAILABLE"
			var input *Issue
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
			case errors.Is(err, context.DeadlineExceeded):
				status, code = 504, "AREA_TIMEOUT"
			case errors.Is(err, context.Canceled):
				status, code = 499, "REQUEST_CANCELLED"
			}
			if status >= 500 || status == 499 {
				httpapi.DependencyFailure(ctx, httpapi.AreaRevisionRead, started, err)
			}
			httpapi.Fail(w, r, status, code, "The area read could not be completed.")
		}
		base := "/api/v1/areas"
		if r.URL.Path != base && !strings.HasPrefix(r.URL.Path, base+"/") {
			httpapi.NotFound(w, r)
			return
		}
		if !httpapi.Method(w, r, "GET") {
			return
		}
		suffix := strings.TrimPrefix(r.URL.Path, base)
		allowed := []string{"after", "limit"}
		switch suffix {
		case "":
		case "/at-point":
			allowed = append(allowed, "lon", "lat")
		default:
			parts := strings.Split(strings.TrimPrefix(suffix, "/"), "/")
			if len(parts) > 2 || !coverageUUID.MatchString(parts[0]) || len(parts) == 2 && parts[1] != "history" && parts[1] != "export" {
				httpapi.NotFound(w, r)
				return
			}
			if len(parts) == 1 || parts[1] == "export" {
				allowed = nil
			} else {
				allowed = []string{"before", "limit"}
			}
		}
		if httpapi.RejectQuery(w, r, allowed...) {
			return
		}
		q := r.URL.Query()
		limit := 50
		if q.Has("limit") {
			n, err := strconv.Atoi(q.Get("limit"))
			if err != nil || n < 1 || n > 50 || strconv.Itoa(n) != q.Get("limit") {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
			limit = n
		}
		if q.Has("after") && !coverageUUID.MatchString(q.Get("after")) {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		var principal access.Identity
		if resolve != nil {
			principal = resolve(r)
		}
		var result any
		var err error
		switch suffix {
		case "":
			result, err = repo.List(ctx, principal, q.Get("after"), limit)
		case "/at-point":
			lon, e1 := strconv.ParseFloat(q.Get("lon"), 64)
			lat, e2 := strconv.ParseFloat(q.Get("lat"), 64)
			coordinate := httpapi.Coordinate{Longitude: &lon, Latitude: &lat}
			if e1 != nil || e2 != nil || !coordinate.Valid() {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
			result, err = repo.AtPoint(ctx, principal, lon, lat, q.Get("after"), limit)
		default:
			parts := strings.Split(strings.TrimPrefix(suffix, "/"), "/")
			if len(parts) == 2 && parts[1] == "export" {
				var raw []byte
				var etag string
				raw, etag, err = repo.ExportDocument(ctx, principal, parts[0])
				if err != nil {
					fail(err)
					return
				}
				w.Header().Set("ETag", etag)
				w.Header().Set("Content-Type", "application/json")
				w.Header().Set("Content-Disposition", `attachment; filename="area-`+parts[0]+`.json"`)
				if _, writeErr := w.Write(raw); writeErr != nil {
					httpapi.DependencyFailure(ctx, httpapi.AreaRevisionRead, started, writeErr)
				}
				return
			} else if len(parts) == 1 {
				var snapshot Snapshot
				snapshot, err = repo.Get(ctx, principal, parts[0])
				result = snapshot
				if err == nil {
					w.Header().Set("ETag", snapshot.ETag())
				}
			} else {
				var before int64
				if q.Has("before") {
					before, err = strconv.ParseInt(q.Get("before"), 10, 64)
					if err != nil || before < 1 || strconv.FormatInt(before, 10) != q.Get("before") {
						fail(issue(400, "MALFORMED_REQUEST"))
						return
					}
				}
				result, err = repo.History(ctx, principal, parts[0], before, limit)
			}
		}
		if err != nil {
			fail(err)
			return
		}
		httpapi.JSON(w, 200, result)
	})
}
