package catalogue

import (
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
)

// Handler is an unmounted read/preview adapter. Mutating publisher/session
// endpoints wait for the identity integration stage. Identity is server-owned.
type Handler struct {
	Store    Store
	Identity func(*http.Request) access.Identity
}

func (h Handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "private, no-store")
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	started := time.Now()
	fail := func(e error) {
		status, code := 503, "UNAVAILABLE"
		switch {
		case errors.Is(e, ErrInput):
			status, code = 400, "INVALID_REQUEST"
		case errors.Is(e, access.ErrUnauthenticated):
			status, code = 401, "AUTH_REQUIRED"
		case errors.Is(e, access.ErrDenied):
			status, code = 403, "DENIED"
		case errors.Is(e, access.ErrNotFound):
			status, code = 404, "NOT_FOUND"
		case errors.Is(e, ErrQuota):
			status, code = 429, "QUOTA_EXCEEDED"
		}
		httpapi.ServerFault(r.Context(), httpapi.CatalogueRequest, started, status, e)
		w.WriteHeader(status)
		_ = json.NewEncoder(w).Encode(map[string]string{"code": code})
	}
	if r.Method != "GET" {
		w.Header().Set("Allow", "GET")
		w.WriteHeader(405)
		return
	}
	if r.ContentLength != 0 || r.Header.Get("Transfer-Encoding") != "" || len(r.TransferEncoding) > 0 {
		fail(ErrInput)
		return
	}
	var out any
	var e error
	if r.URL.Path == "/api/v1/catalogue" {
		if r.URL.RawQuery != "" {
			fail(ErrInput)
			return
		}
		out, e = h.Store.Public(r.Context())
	} else {
		var p access.Identity
		if h.Identity != nil {
			p = h.Identity(r)
		}
		if p == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		switch {
		case r.URL.Path == "/api/v1/catalogue/candidates" || r.URL.Path == "/api/v1/catalogue/reviews":
			q, err := parseQuery(r)
			if err != nil {
				fail(err)
				return
			}
			limit := 20
			if q.Get("limit") != "" {
				limit, e = strconv.Atoi(q.Get("limit"))
				if e != nil {
					fail(ErrInput)
					return
				}
			}
			if r.URL.Path == "/api/v1/catalogue/reviews" {
				out, e = h.Store.ReviewQueue(r.Context(), p, q.Get("after"), limit)
			} else {
				out, e = h.Store.Candidates(r.Context(), p, q.Get("after"), limit)
			}
		case strings.HasPrefix(r.URL.Path, "/api/v1/catalogue/candidates/"):
			if r.URL.RawQuery != "" {
				fail(ErrInput)
				return
			}
			parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/api/v1/catalogue/candidates/"), "/")
			if len(parts) == 1 {
				out, e = h.Store.Preview(r.Context(), p, parts[0])
			} else if len(parts) == 2 && parts[1] == "jobs" {
				out, e = h.Store.Jobs(r.Context(), p, parts[0])
			} else {
				e = access.ErrNotFound
			}
		default:
			e = access.ErrNotFound
		}
	}
	if e != nil {
		fail(e)
		return
	}
	_ = json.NewEncoder(w).Encode(out)
}

func parseQuery(r *http.Request) (url.Values, error) {
	q, e := url.ParseQuery(r.URL.RawQuery)
	if e != nil {
		return nil, ErrInput
	}
	for k, v := range q {
		if (k != "after" && k != "limit") || len(v) != 1 {
			return nil, ErrInput
		}
	}
	return q, nil
}
