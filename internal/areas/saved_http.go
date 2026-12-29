package areas

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mime"
	"net/http"
	"slices"
	"strconv"
	"strings"
	"time"
)

// SavedRepository keeps HTTP mapping separate from the existing locked domain
// authorization and immutable revision operations. Repository implements it.
type SavedRepository interface {
	Create(context.Context, access.Identity, string, Document) (access.Receipt, error)
	Replace(context.Context, access.Identity, string, int64, string, Document) (access.Receipt, error)
	AcceptRepair(context.Context, access.Identity, string, int64, string, Document, string) (access.Receipt, error)
	Archive(context.Context, access.Identity, string, int64, string) (access.Receipt, error)
	Restore(context.Context, access.Identity, string, int64, string) (access.Receipt, error)
	GetSavedView(context.Context, access.Identity, string) (SavedView, error)
	List(context.Context, access.Identity, string, int) (AreaPage, error)
	AtPoint(context.Context, access.Identity, float64, float64, string, int) (AreaPage, error)
	History(context.Context, access.Identity, string, int64, int) (HistoryPage, error)
	ExportDocument(context.Context, access.Identity, string) ([]byte, string, error)
}

// SavedHandler is the product constructor for a saved-area Repository.
func (repo Repository) SavedHandler(resolve func(*http.Request) access.Identity) http.Handler {
	// Every successful saved-area mutation returns a readable document.
	// Require private read and edit under the same lock before side effects.
	repo.requireReadableMutation = true
	return SavedHandler(repo, resolve)
}

// SavedHandler maps the saved repository to HTTP. The owning edge uses the
// Repository method and wraps the result in Java Guard for current identity,
// Origin, CSRF and admission.
func SavedHandler(repo SavedRepository, resolve func(*http.Request) access.Identity) http.Handler {
	slots := make(chan struct{}, 2)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		// The budget runs from the end of the body: the upload is the client's time.
		r, cancel := httpapi.ProcessingBudget(r, 3*time.Second)
		defer cancel()
		httpapi.Observe(r, httpapi.AreaRead)
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		if r.Body == nil {
			r.Body = http.NoBody
		}
		defer r.Body.Close()
		stop := context.AfterFunc(r.Context(), func() { _ = r.Body.Close() })
		defer stop()
		q := &savedRequest{w: w, r: r, repo: repo, started: time.Now(), stage: httpapi.AreaRevisionRead}
		if !q.route() {
			return
		}
		err := q.readPage()
		if err == nil {
			err = q.identify(resolve)
		}
		if err == nil && repo == nil {
			err = access.ErrUnavailable
		}
		if err != nil {
			q.fail(err)
			return
		}
		select {
		case slots <- struct{}{}:
			defer func() { <-slots }()
		default:
			w.Header().Set("Retry-After", "1")
			httpapi.Fail(w, r, 429, "AREA_BUSY", "The saved area worker is busy. Retry later.")
			return
		}
		if r.Method == "GET" {
			err = q.read()
		} else {
			err = q.mutate()
		}
		if err != nil {
			q.fail(err)
		}
	})
}

// savedRequest is one request for the saved areas of one person.
type savedRequest struct {
	w         http.ResponseWriter
	r         *http.Request
	repo      SavedRepository
	principal access.Identity
	started   time.Time
	stage     httpapi.DiagnosticStage // named by the log line of a failure

	id, action string
	limit      int
	after      string
	before     int64
}

func malformed() error { return issue(400, "MALFORMED_REQUEST") }

func (q *savedRequest) fail(err error) {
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
		httpapi.DependencyFailure(q.r.Context(), q.stage, q.started, err)
	}
	httpapi.Fail(q.w, q.r, status, code, "The saved area request could not be completed.")
}

const savedBase = "/api/v1/areas"

// savedActions says which methods an action takes, and which query names its GET reads.
var savedActions = map[string]struct {
	methods []string
	query   []string
}{
	"collection": {[]string{"GET", "POST"}, []string{"after", "limit"}},
	"item":       {[]string{"GET", "PUT"}, nil},
	"history":    {[]string{"GET"}, []string{"before", "limit"}},
	"export":     {[]string{"GET"}, nil},
	"at-point":   {[]string{"GET"}, []string{"lon", "lat", "after", "limit"}},
	"archive":    {[]string{"POST"}, nil},
	"restore":    {[]string{"POST"}, nil},
	"repair":     {[]string{"POST"}, nil},
}

// savedAction names what a path below the base asks for; "" when nothing is there.
func savedAction(path string) (id, action string) {
	switch path {
	case "":
		return "", "collection"
	case "/repair", "/at-point":
		return "", path[1:]
	}
	id, action, more := strings.Cut(strings.TrimPrefix(path, "/"), "/")
	if !coverageUUID.MatchString(id) {
		return "", ""
	}
	if !more {
		return id, "item"
	}
	switch action {
	case "history", "export", "archive", "restore", "repair":
		return id, action
	}
	return "", ""
}

// route answers a path, method or query that no action takes, and says whether to go on.
func (q *savedRequest) route() bool {
	path, below := strings.CutPrefix(q.r.URL.Path, savedBase)
	if !below || path != "" && path[0] != '/' {
		httpapi.NotFound(q.w, q.r)
		return false
	}
	if q.r.URL.RawPath != "" || strings.Contains(q.r.URL.EscapedPath(), "%") {
		q.fail(malformed())
		return false
	}
	q.id, q.action = savedAction(path)
	if q.action == "" {
		httpapi.NotFound(q.w, q.r)
		return false
	}
	action := savedActions[q.action]
	if !slices.Contains(action.methods, q.r.Method) {
		q.w.Header().Set("Allow", strings.Join(action.methods, ", "))
		httpapi.Fail(q.w, q.r, 405, "METHOD_NOT_ALLOWED", "Use a declared saved area method.")
		return false
	}
	if q.r.Method != "GET" {
		action.query = nil
	}
	return !httpapi.RejectQuery(q.w, q.r, action.query...)
}

// readPage reads which part of a list is asked for. A GET carries no body.
func (q *savedRequest) readPage() error {
	if q.r.Method == "GET" && (q.r.ContentLength > 0 || len(q.r.TransferEncoding) > 0) {
		return malformed()
	}
	query := q.r.URL.Query()
	q.limit = 20
	if raw := query.Get("limit"); query.Has("limit") {
		n, err := strconv.Atoi(raw)
		if err != nil || n < 1 || n > 20 || strconv.Itoa(n) != raw {
			return malformed()
		}
		q.limit = n
	}
	q.after = query.Get("after")
	if query.Has("after") && !coverageUUID.MatchString(q.after) {
		return malformed()
	}
	if raw := query.Get("before"); query.Has("before") {
		n, err := strconv.ParseInt(raw, 10, 64)
		if err != nil || n < 1 || strconv.FormatInt(n, 10) != raw {
			return malformed()
		}
		q.before = n
	}
	return nil
}

func (q *savedRequest) identify(resolve func(*http.Request) access.Identity) (err error) {
	if resolve != nil {
		q.principal = resolve(q.r)
	}
	if q.principal == nil {
		return access.ErrUnauthenticated
	}
	if q.principal, err = access.Current(q.r.Context(), q.principal); err != nil {
		return err
	}
	if issuer, subject, _, _ := q.principal.Authority(); issuer == "" || subject == "" {
		return access.ErrUnauthenticated
	}
	return nil
}

func (q *savedRequest) read() error {
	ctx := q.r.Context()
	var value any
	var err error
	switch q.action {
	case "collection":
		value, err = q.repo.List(ctx, q.principal, q.after, q.limit)
	case "at-point":
		value, err = q.atPoint()
	case "history":
		value, err = q.repo.History(ctx, q.principal, q.id, q.before, q.limit)
	case "export":
		return q.export()
	default:
		var view SavedView
		view, err = q.repo.GetSavedView(ctx, q.principal, q.id)
		view.Publication = ""
		value = view
		if err == nil {
			q.w.Header().Set("ETag", view.ETag)
		}
	}
	if err != nil {
		return err
	}
	httpapi.JSON(q.w, 200, value)
	return nil
}

func (q *savedRequest) atPoint() (any, error) {
	query := q.r.URL.Query()
	lon, e1 := strconv.ParseFloat(query.Get("lon"), 64)
	lat, e2 := strconv.ParseFloat(query.Get("lat"), 64)
	coordinate := httpapi.Coordinate{Longitude: &lon, Latitude: &lat}
	if e1 != nil || e2 != nil || !coordinate.Valid() {
		return nil, malformed()
	}
	return q.repo.AtPoint(q.r.Context(), q.principal, lon, lat, q.after, q.limit)
}

func (q *savedRequest) export() error {
	raw, etag, err := q.repo.ExportDocument(q.r.Context(), q.principal, q.id)
	if err != nil {
		return err
	}
	if len(raw) > RequestBytes+1024 || !json.Valid(raw) {
		return access.ErrUnavailable
	}
	header := q.w.Header()
	header.Set("Content-Type", "application/json")
	header.Set("Content-Disposition", `attachment; filename="area-`+q.id+`.json"`)
	header.Set("ETag", etag)
	if _, err = q.w.Write(raw); err != nil {
		httpapi.DependencyFailure(q.r.Context(), httpapi.AreaRevisionRead, q.started, err)
	}
	return nil
}

// savedConditions are the headers that bind a mutation to its replay and to the revision it changes.
type savedConditions struct {
	key, preview string
	expected     int64
}

func (q *savedRequest) mutate() error {
	q.stage = httpapi.AreaRevisionWrite
	httpapi.Observe(q.r, httpapi.AreaMutation)
	media, parameters, err := mime.ParseMediaType(q.r.Header.Get("Content-Type"))
	if err != nil || media != "application/json" || parameters["charset"] != "" && !strings.EqualFold(parameters["charset"], "utf-8") || !httpapi.ContentCodingSupported(q.r) {
		return issue(415, "UNSUPPORTED_MEDIA_TYPE")
	}
	if q.r.ContentLength > RequestBytes {
		return issue(413, "PAYLOAD_TOO_LARGE")
	}
	c, err := q.conditions()
	if err != nil {
		return err
	}
	raw, err := q.readBody()
	if err != nil {
		q.stage = httpapi.AreaRequestBodyRead
		return err
	}
	receipt, err := q.apply(c, raw)
	if err != nil {
		return err
	}
	// The receipt proves a commit, not continued access. Re-read the current
	// authorised view before returning any private document, including a replay.
	q.stage = httpapi.AreaRevisionRead
	view, err := q.repo.GetSavedView(q.r.Context(), q.principal, receipt.ResourceID)
	if err != nil {
		return err
	}
	// This private composition does not mount publication.
	view.Publication = ""
	q.w.Header().Set("ETag", view.ETag)
	httpapi.JSON(q.w, 200, struct {
		SavedView
		CommittedRevision int64  `json:"committed_revision"`
		OperationKey      string `json:"operation_key"`
	}{view, receipt.Revision, c.key})
	return nil
}

func (q *savedRequest) conditions() (c savedConditions, err error) {
	header := q.r.Header
	c.key = header.Get("Idempotency-Key")
	if len(header.Values("If-Match")) > 1 || len(header.Values("Idempotency-Key")) > 1 || !keyPattern.MatchString(c.key) {
		return c, malformed()
	}
	if q.action == "repair" {
		if len(header.Values("If-Repair-Match")) > 1 || q.id == "" && header.Get("If-Match") != "" {
			return c, malformed()
		}
		if c.preview, err = parseRepairMatch(header.Get("If-Repair-Match")); err != nil {
			return c, err
		}
	} else if header.Get("If-Repair-Match") != "" {
		return c, malformed()
	}
	if q.id != "" {
		c.expected, err = ParseETag(q.id, header.Get("If-Match"))
	}
	return c, err
}

func (q *savedRequest) readBody() ([]byte, error) {
	raw, err := httpapi.ReadBounded(q.w, q.r, RequestBytes)
	var large *http.MaxBytesError
	switch {
	case err == nil:
		return raw, nil
	case errors.As(err, &large):
		return nil, issue(413, "PAYLOAD_TOO_LARGE")
	case q.r.Context().Err() != nil:
		return nil, q.r.Context().Err()
	}
	return nil, malformed()
}

func (q *savedRequest) apply(c savedConditions, raw []byte) (access.Receipt, error) {
	ctx := q.r.Context()
	if q.action == "archive" || q.action == "restore" {
		var empty struct{}
		if httpapi.StrictObject(raw, &empty) != nil {
			return access.Receipt{}, malformed()
		}
		if q.action == "archive" {
			return q.repo.Archive(ctx, q.principal, q.id, c.expected, c.key)
		}
		return q.repo.Restore(ctx, q.principal, q.id, c.expected, c.key)
	}
	document, err := Decode(bytes.NewReader(raw))
	switch {
	case err != nil:
		return access.Receipt{}, err
	case q.action == "repair":
		return q.repo.AcceptRepair(ctx, q.principal, q.id, c.expected, c.key, document, c.preview)
	case q.id == "":
		return q.repo.Create(ctx, q.principal, c.key, document)
	}
	return q.repo.Replace(ctx, q.principal, q.id, c.expected, c.key, document)
}
