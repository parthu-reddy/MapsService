package savedroutes

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type selectionInput struct {
	Token       string `json:"token"`
	SetID       string `json:"set_id"`
	DirectionID string `json:"direction_id"`
	Alternative *int   `json:"selected_alternative"`
	ComputedAt  string `json:"computed_at_utc"`
}

func (v selectionInput) reference() SelectionReference {
	return SelectionReference{v.Token, v.SetID, v.DirectionID, *v.Alternative, v.ComputedAt}
}

type positionInput struct {
	Leg, Segment *int
	Fraction     *int `json:"fraction_ppm"`
}
type scopeInput struct {
	Kind       string `json:"kind"`
	Start, End *positionInput
}

func (v scopeInput) scope() (Scope, bool) {
	position := func(p *positionInput) (*Position, bool) {
		if p == nil {
			return nil, true
		}
		if p.Leg == nil || p.Segment == nil || p.Fraction == nil {
			return nil, false
		}
		return &Position{*p.Leg, *p.Segment, *p.Fraction}, true
	}
	start, a := position(v.Start)
	end, b := position(v.End)
	return Scope{v.Kind, start, end}, a && b
}

// Handler is opt-in trusted composition. Default product binaries do not mount
// it until identity/private integration. Authority never comes from request data.
func Handler(store Store, selections *Selections, resolve func(*http.Request) access.Identity) http.Handler {
	read := ReadHandler(store, resolve)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "GET" {
			read.ServeHTTP(w, r)
			return
		}
		defer r.Body.Close()
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("Vary", "Cookie, Authorization")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		fail := func(status int, code string) {
			w.WriteHeader(status)
			_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": code}})
		}
		failure := func(err error) {
			status, code := 503, "SAVED_ROUTE_UNAVAILABLE"
			var issue *metadata.Issue
			switch {
			case errors.As(err, &issue):
				status, code = issue.Status, issue.Code
			case errors.Is(err, ErrInput):
				status, code = 400, ErrInput.Error()
			case errors.Is(err, ErrPath):
				status, code = 409, ErrPath.Error()
			case errors.Is(err, ErrComplex):
				status, code = 422, ErrComplex.Error()
			case errors.Is(err, ErrSelection):
				status, code = 409, ErrSelection.Error()
			case errors.Is(err, access.ErrNotFound), errors.Is(err, access.ErrDenied), errors.Is(err, access.ErrUnauthenticated):
				status, code = 404, "NOT_FOUND"
			case errors.Is(err, access.ErrStale):
				status, code = 412, "STALE_REVISION"
			case errors.Is(err, access.ErrPreconditionRequired):
				status, code = 428, "PRECONDITION_REQUIRED"
			case errors.Is(err, access.ErrIdempotencyConflict):
				status, code = 409, "IDEMPOTENCY_CONFLICT"
			case errors.Is(err, ErrArchived):
				status, code = 409, ErrArchived.Error()
			}
			fail(status, code)
		}
		const prefix = "/api/v1/saved-routes"
		path := strings.TrimPrefix(r.URL.Path, prefix)
		parts := strings.Split(path, "/")
		create := r.URL.Path == prefix
		edit := strings.HasPrefix(r.URL.Path, prefix+"/") && len(parts) >= 3 && uuid.MatchString(parts[1])
		if edit {
			edit = len(parts) == 3 && (parts[2] == "name" || parts[2] == "path" || parts[2] == "annotations" || parts[2] == "archive" || parts[2] == "restore") || len(parts) == 5 && parts[2] == "annotations" && uuid.MatchString(parts[3]) && parts[4] == "remove"
		}
		if (!create && !edit) || r.URL.RawQuery != "" || r.URL.ForceQuery {
			fail(404, "NOT_FOUND")
			return
		}
		if r.Method != "POST" {
			w.Header().Set("Allow", "POST")
			fail(405, "METHOD_NOT_ALLOWED")
			return
		}
		if resolve == nil {
			fail(503, "SAVED_ROUTE_UNAVAILABLE")
			return
		}
		actor := resolve(r)
		ctx, cancel := context.WithTimeout(r.Context(), 5*time.Second)
		defer cancel()
		active, err := store.authority.Active(ctx, actor)
		if err != nil || !active {
			failure(access.ErrUnauthenticated)
			return
		}
		// The write uses the current decision taken after the body arrived: the one
		// resolved before the upload covers the headers only.
		decoded := func(ok bool) bool {
			if ok {
				actor = resolve(r)
			}
			return ok
		}
		var receipt access.Receipt
		var revision int64
		if !create {
			match := r.Header.Get("If-Match")
			etag := `"saved-route:` + parts[1] + `:`
			var e error
			revision, e = strconv.ParseInt(strings.TrimSuffix(strings.TrimPrefix(match, etag), `"`), 10, 64)
			if match == "" {
				failure(access.ErrPreconditionRequired)
				return
			}
			if e != nil || revision < 1 || match != etag+strconv.FormatInt(revision, 10)+`"` {
				failure(ErrInput)
				return
			}
		}
		if create {
			var body struct {
				Name      string         `json:"name"`
				Selection selectionInput `json:"selection"`
			}
			if !decoded(httpapi.DecodeObject(w, r, &body)) {
				return
			}
			if body.Selection.Alternative == nil {
				failure(ErrInput)
				return
			}
			ref := SelectionReference{body.Selection.Token, body.Selection.SetID, body.Selection.DirectionID, *body.Selection.Alternative, body.Selection.ComputedAt}
			receipt, err = store.CreateSelection(ctx, actor, r.Header.Get("Idempotency-Key"), body.Name, ref, selections)
		} else if parts[2] == "archive" || parts[2] == "restore" {
			var body struct{}
			if !decoded(httpapi.DecodeObject(w, r, &body)) {
				return
			}
			receipt, err = store.Archive(ctx, actor, parts[1], r.Header.Get("Idempotency-Key"), revision, parts[2] == "archive")
		} else if parts[2] == "name" {
			var body struct {
				Name string `json:"name"`
			}
			if !decoded(httpapi.DecodeObject(w, r, &body)) {
				return
			}
			receipt, err = store.Rename(ctx, actor, parts[1], r.Header.Get("Idempotency-Key"), revision, body.Name)
		} else if parts[2] == "path" {
			var body struct {
				Selection *selectionInput `json:"selection"`
			}
			if !decoded(httpapi.DecodeObject(w, r, &body)) {
				return
			}
			if body.Selection == nil || body.Selection.Alternative == nil {
				failure(ErrInput)
				return
			}
			receipt, err = store.ReplaceSelection(ctx, actor, parts[1], r.Header.Get("Idempotency-Key"), revision, body.Selection.reference(), selections)
		} else if len(parts) == 5 {
			var body struct{}
			if !decoded(httpapi.DecodeObject(w, r, &body)) {
				return
			}
			receipt, err = store.RemoveAnnotation(ctx, actor, parts[1], parts[3], r.Header.Get("Idempotency-Key"), revision)
		} else {
			var body struct {
				ID           string     `json:"id"`
				PathRevision int64      `json:"path_revision"`
				Scope        scopeInput `json:"scope"`
				Record       string     `json:"record_json"`
			}
			if !decoded(httpapi.DecodeObjectLimit(w, r, &body, AnnotationBytes)) {
				return
			}
			scope, valid := body.Scope.scope()
			if !valid {
				failure(ErrInput)
				return
			}
			doc, e := metadata.DecodeRecord(strings.NewReader(body.Record))
			if e != nil {
				failure(e)
				return
			}
			receipt, err = store.PutAnnotation(ctx, actor, parts[1], body.ID, r.Header.Get("Idempotency-Key"), revision, body.PathRevision, scope, doc)
		}
		if err != nil {
			failure(err)
			return
		}
		_ = json.NewEncoder(w).Encode(receipt)
	})
}
