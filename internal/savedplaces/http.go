package savedplaces

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"mime"
	"net/http"
	"slices"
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
		if read {
			httpapi.Observe(r, httpapi.PlaceReadOperation)
		} else {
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

		id, action, ok := route(r)
		if !ok {
			httpapi.NotFound(w, r)
			return
		}
		if methods := allowedMethods(action); !slices.Contains(methods, r.Method) {
			w.Header().Set("Allow", strings.Join(methods, ", "))
			httpapi.Fail(w, r, 405, "METHOD_NOT_ALLOWED", "Use a declared saved places method.")
			return
		}
		x := exchanged{w: w, r: r, repo: repo, id: id, action: action, started: time.Now()}
		var paging []string
		if action == "collection" && read {
			paging = []string{"after", "limit"}
		}
		if httpapi.RejectQuery(w, r, paging...) {
			return
		}
		after, limit, err := page(r, read)
		if err == nil {
			x.caller, err = currentCaller(r, resolve)
		}
		if err == nil && repo == nil {
			err = access.ErrUnavailable
		}
		if err == nil && read {
			err = x.read(after, limit)
		} else if err == nil {
			err = x.write()
		}
		if err != nil {
			x.fail(err)
		}
	})
}

// route names the place and what is asked of it: the collection, one item, or one of its two transitions.
func route(r *http.Request) (id, action string, ok bool) {
	path, ok := strings.CutPrefix(r.URL.Path, collection)
	if !ok || path != "" && path[0] != '/' || r.URL.RawPath != "" || strings.Contains(r.URL.EscapedPath(), "%") {
		return "", "", false
	}
	if path == "" {
		return "", "collection", true
	}
	id, action, more := strings.Cut(path[1:], "/")
	if !more {
		action = "item"
	}
	return id, action, idPattern.MatchString(id) && (!more || action == "archive" || action == "restore")
}

func allowedMethods(action string) []string {
	switch action {
	case "collection":
		return []string{"GET", "POST"}
	case "item":
		return []string{"GET", "PUT"}
	}
	return []string{"POST"}
}

// page reads the bounded list position. A read carries no body.
func page(r *http.Request, read bool) (after string, limit int, err error) {
	if read && (r.ContentLength > 0 || len(r.TransferEncoding) > 0) {
		return "", 0, ErrInput
	}
	query := r.URL.Query()
	limit, after = MaxPage, query.Get("after")
	if raw := query.Get("limit"); query.Has("limit") {
		limit, err = strconv.Atoi(raw)
		if err != nil || limit < 1 || limit > MaxPage || strconv.Itoa(limit) != raw {
			return "", 0, ErrInput
		}
	}
	if query.Has("after") && !idPattern.MatchString(after) {
		return "", 0, ErrInput
	}
	return after, limit, nil
}

// currentCaller is the current identity, rechecked, with a subject.
func currentCaller(r *http.Request, resolve func(*http.Request) access.Identity) (access.Identity, error) {
	var principal access.Identity
	if resolve != nil {
		principal = resolve(r)
	}
	if principal == nil {
		return nil, access.ErrUnauthenticated
	}
	principal, err := access.Current(r.Context(), principal)
	if err != nil {
		return nil, err
	}
	if issuer, subject, _, _ := principal.Authority(); issuer == "" || subject == "" {
		return nil, access.ErrUnauthenticated
	}
	return principal, nil
}

// exchanged is one admitted request and where its answer goes.
type exchanged struct {
	w          http.ResponseWriter
	r          *http.Request
	repo       Repository
	caller     access.Identity
	id, action string
	started    time.Time
}

func (x exchanged) refuse(status int, code string) {
	httpapi.Fail(x.w, x.r, status, code, "The saved places request could not be completed.")
}

func (x exchanged) fail(err error) {
	status, code := x.refusal(err)
	if status >= 500 || status == 499 {
		stage := httpapi.PlaceWrite
		if x.r.Method == http.MethodGet {
			stage = httpapi.PlaceRead
		}
		httpapi.DependencyFailure(x.r.Context(), stage, x.started, err)
	}
	x.refuse(status, code)
}

func (x exchanged) refusal(err error) (int, string) {
	const unavailable = "PLACES_UNAVAILABLE"
	switch {
	case errors.Is(err, errMedia):
		return 415, "UNSUPPORTED_MEDIA_TYPE"
	case errors.Is(err, errLarge):
		return 413, "PAYLOAD_TOO_LARGE"
	case errors.Is(err, ErrInput):
		return 400, "MALFORMED_REQUEST"
	case errors.Is(err, ErrKindTaken):
		return 409, "PLACE_KIND_TAKEN"
	case errors.Is(err, ErrLimit):
		return 409, "PLACE_LIMIT"
	case errors.Is(err, ErrActive):
		return 409, "PLACE_ACTIVE"
	case errors.Is(err, access.ErrIdempotencyConflict):
		return 409, "IDEMPOTENCY_CONFLICT"
	case errors.Is(err, access.ErrStale):
		return 412, "STALE_REVISION"
	case errors.Is(err, access.ErrPreconditionRequired):
		return 428, "PRECONDITION_REQUIRED"
	case errors.Is(err, access.ErrUnauthenticated):
		return 401, "AUTHENTICATION_REQUIRED"
	// An ID never says whether it was refused or does not exist.
	case errors.Is(err, access.ErrNotFound), errors.Is(err, access.ErrDenied) && x.id != "":
		return 404, "NOT_FOUND"
	case errors.Is(err, access.ErrDenied):
		return 403, "DENIED"
	// The contract's code list is closed; the status tells these apart.
	case errors.Is(err, context.DeadlineExceeded), errors.Is(x.r.Context().Err(), context.DeadlineExceeded):
		return 504, unavailable
	case errors.Is(err, context.Canceled), errors.Is(x.r.Context().Err(), context.Canceled):
		return 499, unavailable
	}
	return 503, unavailable
}

func (x exchanged) read(after string, limit int) error {
	if x.id == "" {
		places, cache, err := x.repo.List(x.r.Context(), x.caller, after, limit)
		if err != nil {
			return err
		}
		x.found(cache, places)
		return nil
	}
	place, cache, err := x.repo.Read(x.r.Context(), x.caller, x.id)
	if err != nil {
		return err
	}
	x.w.Header().Set("ETag", `"place:`+x.id+`:`+strconv.FormatInt(place.Revision, 10)+`"`)
	x.found(cache, place)
	return nil
}

func (x exchanged) found(cache string, value any) {
	x.w.Header().Set("X-Maps-Cache-Key", cache)
	httpapi.JSON(x.w, 200, value)
}

var (
	errMedia = errors.New("saved places: media type")
	errLarge = errors.New("saved places: body size")
)

func (x exchanged) write() error {
	key, expected, err := x.conditions()
	if err != nil {
		return err
	}
	raw, err := x.body()
	if err != nil {
		return err
	}
	receipt, err := x.command(raw, key, expected)
	if err != nil {
		return err
	}
	httpapi.JSON(x.w, 200, receipt)
	return nil
}

// conditions checks all that the headers say, before the body is read: its type and size, the retry key, the revision.
func (x exchanged) conditions() (key string, expected int64, err error) {
	header := x.r.Header
	media, parameters, err := mime.ParseMediaType(header.Get("Content-Type"))
	if err != nil || media != "application/json" || parameters["charset"] != "" && !strings.EqualFold(parameters["charset"], "utf-8") || !httpapi.ContentCodingSupported(x.r) {
		return "", 0, errMedia
	}
	if x.r.ContentLength > httpapi.ObjectBytes {
		return "", 0, errLarge
	}
	key = header.Get("Idempotency-Key")
	if len(header.Values("If-Match")) > 1 || len(header.Values("Idempotency-Key")) != 1 || !keyPattern.MatchString(key) {
		return "", 0, ErrInput
	}
	if x.id == "" {
		return key, 0, nil
	}
	tag := header.Get("If-Match")
	if tag == "" {
		return "", 0, access.ErrPreconditionRequired
	}
	expected, err = parseTag(x.id, tag)
	return key, expected, err
}

func (x exchanged) body() ([]byte, error) {
	raw, err := httpapi.ReadBounded(x.w, x.r, httpapi.ObjectBytes)
	var large *http.MaxBytesError
	switch {
	case err == nil:
		return raw, nil
	case errors.As(err, &large):
		return nil, errLarge
	case x.r.Context().Err() != nil:
		return nil, x.r.Context().Err()
	}
	return nil, ErrInput
}

func (x exchanged) command(raw []byte, key string, expected int64) (access.Receipt, error) {
	ctx := x.r.Context()
	if x.action == "archive" || x.action == "restore" {
		var empty struct{}
		if !object(raw) || httpapi.StrictObject(raw, &empty) != nil {
			return access.Receipt{}, ErrInput
		}
		if x.action == "archive" {
			return x.repo.Archive(ctx, x.caller, x.id, key, expected)
		}
		return x.repo.Restore(ctx, x.caller, x.id, key, expected)
	}
	in, err := decode(raw)
	if err != nil {
		return access.Receipt{}, err
	}
	if x.id == "" {
		return x.repo.Create(ctx, x.caller, key, in)
	}
	return x.repo.Replace(ctx, x.caller, x.id, key, expected, in)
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
