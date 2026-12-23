package savedplaces

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"mime"
	"net/http"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const collection = "/api/v1/places"

// privateWriter keeps the media type exact on every answer, refusals included.
type privateWriter struct{ http.ResponseWriter }

func (w privateWriter) WriteHeader(status int) {
	w.Header().Set("Content-Type", "application/json")
	w.ResponseWriter.WriteHeader(status)
}
func (w privateWriter) Unwrap() http.ResponseWriter { return w.ResponseWriter }

// Handler maps a Repository to HTTP. The owning edge wraps it in the Java guard
// for current identity, Origin, CSRF and body admission.
func Handler(repo Repository, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(writer http.ResponseWriter, r *http.Request) {
		w := privateWriter{writer}
		// The budget runs from the end of the body: the upload is the client's time.
		r, cancel := httpapi.ProcessingBudget(r, 3*time.Second)
		defer cancel()
		read := r.Method == http.MethodGet
		stage := httpapi.PlaceRead
		if read {
			httpapi.Observe(r, httpapi.PlaceReadOperation)
		} else {
			stage = httpapi.PlaceWrite
			httpapi.Observe(r, httpapi.PlaceMutation)
		}
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Add("Vary", "Cookie")
		w.Header().Add("Vary", "Authorization")
		if r.Body == nil {
			r.Body = http.NoBody
		}
		defer r.Body.Close()
		stop := context.AfterFunc(r.Context(), func() { _ = r.Body.Close() })
		defer stop()
		started := time.Now()

		if r.URL.Path != collection && !strings.HasPrefix(r.URL.Path, collection+"/") || r.URL.RawPath != "" || strings.Contains(r.URL.EscapedPath(), "%") {
			httpapi.NotFound(w, r)
			return
		}
		id, action := "", "collection"
		if path := strings.TrimPrefix(r.URL.Path, collection); path != "" {
			parts := strings.Split(strings.TrimPrefix(path, "/"), "/")
			if len(parts) > 2 || !idPattern.MatchString(parts[0]) {
				httpapi.NotFound(w, r)
				return
			}
			id, action = parts[0], "item"
			if len(parts) == 2 {
				if parts[1] != "archive" && parts[1] != "restore" {
					httpapi.NotFound(w, r)
					return
				}
				action = parts[1]
			}
		}
		methods := []string{"POST"}
		switch action {
		case "collection":
			methods = []string{"GET", "POST"}
		case "item":
			methods = []string{"GET", "PUT"}
		}
		accepted := false
		for _, method := range methods {
			accepted = accepted || r.Method == method
		}
		if !accepted {
			w.Header().Set("Allow", strings.Join(methods, ", "))
			httpapi.Fail(w, r, 405, "METHOD_NOT_ALLOWED", "Use a declared saved places method.")
			return
		}

		refuse := func(status int, code string) {
			httpapi.Fail(w, r, status, code, "The saved places request could not be completed.")
		}
		fail := func(err error) {
			status, code := 503, "PLACES_UNAVAILABLE"
			switch {
			case errors.Is(err, ErrInput):
				status, code = 400, "MALFORMED_REQUEST"
			case errors.Is(err, ErrKindTaken):
				status, code = 409, "PLACE_KIND_TAKEN"
			case errors.Is(err, ErrLimit):
				status, code = 409, "PLACE_LIMIT"
			case errors.Is(err, ErrActive):
				status, code = 409, "PLACE_ACTIVE"
			case errors.Is(err, access.ErrIdempotencyConflict):
				status, code = 409, "IDEMPOTENCY_CONFLICT"
			case errors.Is(err, access.ErrStale):
				status, code = 412, "STALE_REVISION"
			case errors.Is(err, access.ErrPreconditionRequired):
				status, code = 428, "PRECONDITION_REQUIRED"
			case errors.Is(err, access.ErrUnauthenticated):
				status, code = 401, "AUTHENTICATION_REQUIRED"
			// An ID never says whether it was refused or does not exist.
			case errors.Is(err, access.ErrNotFound), errors.Is(err, access.ErrDenied) && id != "":
				status, code = 404, "NOT_FOUND"
			case errors.Is(err, access.ErrDenied):
				status, code = 403, "DENIED"
			// The contract's code list is closed; the status tells these apart.
			case errors.Is(err, context.DeadlineExceeded), errors.Is(r.Context().Err(), context.DeadlineExceeded):
				status = 504
			case errors.Is(err, context.Canceled), errors.Is(r.Context().Err(), context.Canceled):
				status = 499
			}
			if status >= 500 || status == 499 {
				httpapi.DependencyFailure(r.Context(), stage, started, err)
			}
			refuse(status, code)
		}

		var allowed []string
		if action == "collection" && read {
			allowed = []string{"after", "limit"}
		}
		if httpapi.RejectQuery(w, r, allowed...) {
			return
		}
		if read && (r.ContentLength > 0 || len(r.TransferEncoding) > 0) {
			fail(ErrInput)
			return
		}
		limit, after := MaxPage, r.URL.Query().Get("after")
		if raw := r.URL.Query().Get("limit"); r.URL.Query().Has("limit") {
			n, err := strconv.Atoi(raw)
			if err != nil || n < 1 || n > MaxPage || strconv.Itoa(n) != raw {
				fail(ErrInput)
				return
			}
			limit = n
		}
		if r.URL.Query().Has("after") && !idPattern.MatchString(after) {
			fail(ErrInput)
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
		principal, err := access.Current(r.Context(), principal)
		if err != nil {
			fail(err)
			return
		}
		if issuer, subject, _, _ := principal.Authority(); issuer == "" || subject == "" {
			fail(access.ErrUnauthenticated)
			return
		}
		if repo == nil {
			fail(access.ErrUnavailable)
			return
		}

		if read {
			var value any
			var cache string
			if id == "" {
				value, cache, err = repo.List(r.Context(), principal, after, limit)
			} else {
				var place Place
				place, cache, err = repo.Read(r.Context(), principal, id)
				if err == nil {
					w.Header().Set("ETag", `"place:`+id+`:`+strconv.FormatInt(place.Revision, 10)+`"`)
				}
				value = place
			}
			if err != nil {
				fail(err)
				return
			}
			w.Header().Set("X-Maps-Cache-Key", cache)
			httpapi.JSON(w, 200, value)
			return
		}

		media, parameters, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
		if err != nil || media != "application/json" || parameters["charset"] != "" && !strings.EqualFold(parameters["charset"], "utf-8") || !httpapi.ContentCodingSupported(r) {
			refuse(415, "UNSUPPORTED_MEDIA_TYPE")
			return
		}
		if r.ContentLength > httpapi.ObjectBytes {
			refuse(413, "PAYLOAD_TOO_LARGE")
			return
		}
		key := r.Header.Get("Idempotency-Key")
		if len(r.Header.Values("If-Match")) > 1 || len(r.Header.Values("Idempotency-Key")) != 1 || !keyPattern.MatchString(key) {
			fail(ErrInput)
			return
		}
		var expected int64
		if id != "" {
			tag := r.Header.Get("If-Match")
			if tag == "" {
				fail(access.ErrPreconditionRequired)
				return
			}
			if expected, err = parseTag(id, tag); err != nil {
				fail(err)
				return
			}
		}
		raw, err := httpapi.ReadBounded(w, r, httpapi.ObjectBytes)
		if err != nil {
			var large *http.MaxBytesError
			switch {
			case errors.As(err, &large):
				refuse(413, "PAYLOAD_TOO_LARGE")
			case r.Context().Err() != nil:
				fail(r.Context().Err())
			default:
				fail(ErrInput)
			}
			return
		}
		var receipt access.Receipt
		if action == "archive" || action == "restore" {
			var empty struct{}
			if !object(raw) || httpapi.StrictObject(raw, &empty) != nil {
				fail(ErrInput)
				return
			}
			if action == "archive" {
				receipt, err = repo.Archive(r.Context(), principal, id, key, expected)
			} else {
				receipt, err = repo.Restore(r.Context(), principal, id, key, expected)
			}
		} else {
			var in Input
			if in, err = decode(raw); err == nil {
				if id == "" {
					receipt, err = repo.Create(r.Context(), principal, key, in)
				} else {
					receipt, err = repo.Replace(r.Context(), principal, id, key, expected, in)
				}
			}
		}
		if err != nil {
			fail(err)
			return
		}
		httpapi.JSON(w, 200, receipt)
	})
}

// parseTag accepts only the canonical strong tag of this place.
func parseTag(id, tag string) (int64, error) {
	prefix := `"place:` + id + ":"
	if !strings.HasPrefix(tag, prefix) || !strings.HasSuffix(tag, `"`) {
		return 0, ErrInput
	}
	n := strings.TrimSuffix(strings.TrimPrefix(tag, prefix), `"`)
	v, err := strconv.ParseInt(n, 10, 64)
	if err != nil || v < 1 || strconv.FormatInt(v, 10) != n {
		return 0, ErrInput
	}
	return v, nil
}

func object(raw []byte) bool {
	trimmed := bytes.TrimSpace(raw)
	return len(trimmed) > 0 && trimmed[0] == '{'
}

// decode tells an absent or null field apart from a zero value.
func decode(raw []byte) (Input, error) {
	var wire struct {
		Label      *string         `json:"label"`
		Kind       *string         `json:"kind"`
		FeatureRef json.RawMessage `json:"feature_ref"`
		Point      []*float64      `json:"point"`
	}
	if !utf8.Valid(raw) || !object(raw) || httpapi.StrictObject(raw, &wire) != nil {
		return Input{}, ErrInput
	}
	if wire.Label == nil || wire.Kind == nil || len(wire.Point) != 2 || wire.Point[0] == nil || wire.Point[1] == nil {
		return Input{}, ErrInput
	}
	in := Input{Label: *wire.Label, Kind: *wire.Kind, Point: [2]float64{*wire.Point[0], *wire.Point[1]}}
	if wire.FeatureRef != nil {
		var ref *string
		if json.Unmarshal(wire.FeatureRef, &ref) != nil || ref == nil || *ref == "" {
			return Input{}, ErrInput
		}
		in.FeatureRef = *ref
	}
	return in, validate(in)
}
