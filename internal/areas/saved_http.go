package areas

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mime"
	"net/http"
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
		ctx, cancel := context.WithTimeout(r.Context(), 3*time.Second)
		defer cancel()
		r = r.WithContext(ctx)
		httpapi.Observe(r, httpapi.AreaRead)
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		if r.Body == nil {
			r.Body = http.NoBody
		}
		defer r.Body.Close()
		stop := context.AfterFunc(r.Context(), func() { _ = r.Body.Close() })
		defer stop()
		started := time.Now()
		stage := httpapi.AreaRevisionRead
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
			httpapi.Fail(w, r, status, code, "The saved area request could not be completed.")
		}
		const base = "/api/v1/areas"
		if r.URL.Path != base && !strings.HasPrefix(r.URL.Path, base+"/") {
			httpapi.NotFound(w, r)
			return
		}
		if r.URL.RawPath != "" || strings.Contains(r.URL.EscapedPath(), "%") {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		path := strings.TrimPrefix(r.URL.Path, base)
		id, action := "", "collection"
		if path == "/repair" || path == "/at-point" {
			action = strings.TrimPrefix(path, "/")
		} else if path != "" {
			parts := strings.Split(strings.TrimPrefix(path, "/"), "/")
			if len(parts) > 2 || !coverageUUID.MatchString(parts[0]) {
				httpapi.NotFound(w, r)
				return
			}
			id, action = parts[0], "item"
			if len(parts) == 2 {
				action = parts[1]
				switch action {
				case "history", "export", "archive", "restore", "repair":
				default:
					httpapi.NotFound(w, r)
					return
				}
			}
		}
		methods := "GET"
		allowed := []string(nil)
		switch action {
		case "collection":
			methods = "GET, POST"
			if r.Method == "GET" {
				allowed = []string{"after", "limit"}
			}
		case "item":
			methods = "GET, PUT"
		case "history":
			allowed = []string{"before", "limit"}
		case "at-point":
			allowed = []string{"lon", "lat", "after", "limit"}
		case "archive", "restore", "repair":
			methods = "POST"
		}
		accepted := false
		for _, method := range strings.Split(methods, ", ") {
			accepted = accepted || r.Method == method
		}
		if !accepted {
			w.Header().Set("Allow", methods)
			httpapi.Fail(w, r, 405, "METHOD_NOT_ALLOWED", "Use a declared saved area method.")
			return
		}

		if httpapi.RejectQuery(w, r, allowed...) {
			return
		}
		if r.Method == "GET" && (r.ContentLength > 0 || len(r.TransferEncoding) > 0) {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		limit := 20
		if raw := r.URL.Query().Get("limit"); r.URL.Query().Has("limit") {
			n, err := strconv.Atoi(raw)
			if err != nil || n < 1 || n > 20 || strconv.Itoa(n) != raw {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
			limit = n
		}
		after := r.URL.Query().Get("after")
		if r.URL.Query().Has("after") && !coverageUUID.MatchString(after) {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		var before int64
		if raw := r.URL.Query().Get("before"); r.URL.Query().Has("before") {
			n, err := strconv.ParseInt(raw, 10, 64)
			if err != nil || n < 1 || strconv.FormatInt(n, 10) != raw {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
			before = n
		}
		var principal access.Identity
		if resolve != nil {
			principal = resolve(r)
		}
		if principal == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		issuer, subject, _, expires := principal.Authority()
		if issuer == "" || subject == "" || !time.Now().Before(expires) {
			fail(access.ErrUnauthenticated)
			return
		}
		if repo == nil {
			fail(access.ErrUnavailable)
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
			var value any
			var err error
			switch action {
			case "collection":
				value, err = repo.List(r.Context(), principal, after, limit)
			case "at-point":
				lon, e1 := strconv.ParseFloat(r.URL.Query().Get("lon"), 64)
				lat, e2 := strconv.ParseFloat(r.URL.Query().Get("lat"), 64)
				coordinate := httpapi.Coordinate{Longitude: &lon, Latitude: &lat}
				if e1 != nil || e2 != nil || !coordinate.Valid() {
					fail(issue(400, "MALFORMED_REQUEST"))
					return
				}
				value, err = repo.AtPoint(r.Context(), principal, lon, lat, after, limit)
			case "history":
				value, err = repo.History(r.Context(), principal, id, before, limit)
			case "export":
				var raw []byte
				var etag string
				raw, etag, err = repo.ExportDocument(r.Context(), principal, id)
				if err == nil {
					if len(raw) > RequestBytes+1024 || !json.Valid(raw) {
						fail(access.ErrUnavailable)
						return
					}
					w.Header().Set("Content-Type", "application/json")
					w.Header().Set("Content-Disposition", `attachment; filename="area-`+id+`.json"`)
					w.Header().Set("ETag", etag)
					if _, writeErr := w.Write(raw); writeErr != nil {
						httpapi.DependencyFailure(r.Context(), httpapi.AreaRevisionRead, started, writeErr)
					}
					return
				}
			default:
				var view SavedView
				view, err = repo.GetSavedView(r.Context(), principal, id)
				view.Publication = ""
				value = view
				if err == nil {
					w.Header().Set("ETag", view.ETag)
				}
			}
			if err != nil {
				fail(err)
				return
			}
			httpapi.JSON(w, 200, value)
			return
		}
		stage = httpapi.AreaRevisionWrite
		httpapi.Observe(r, httpapi.AreaMutation)
		media, parameters, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
		if err != nil || media != "application/json" || parameters["charset"] != "" && !strings.EqualFold(parameters["charset"], "utf-8") || r.Header.Get("Content-Encoding") != "" {
			fail(issue(415, "UNSUPPORTED_MEDIA_TYPE"))
			return
		}
		if r.ContentLength > RequestBytes {
			fail(issue(413, "PAYLOAD_TOO_LARGE"))
			return
		}
		if len(r.Header.Values("If-Match")) > 1 || len(r.Header.Values("Idempotency-Key")) > 1 {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		key := r.Header.Get("Idempotency-Key")
		if !keyPattern.MatchString(key) {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		var preview string
		if action == "repair" {
			if len(r.Header.Values("If-Repair-Match")) > 1 || id == "" && r.Header.Get("If-Match") != "" {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
			preview, err = parseRepairMatch(r.Header.Get("If-Repair-Match"))
			if err != nil {
				fail(err)
				return
			}
		} else if r.Header.Get("If-Repair-Match") != "" {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		var expected int64
		if id != "" {
			expected, err = ParseETag(id, r.Header.Get("If-Match"))
			if err != nil {
				fail(err)
				return
			}
		}
		raw, err := io.ReadAll(http.MaxBytesReader(w, r.Body, RequestBytes))
		if err != nil {
			stage = httpapi.AreaRequestBodyRead
			var large *http.MaxBytesError
			if errors.As(err, &large) {
				fail(issue(413, "PAYLOAD_TOO_LARGE"))
			} else if r.Context().Err() != nil {
				fail(r.Context().Err())
			} else {
				fail(issue(400, "MALFORMED_REQUEST"))
			}
			return
		}
		var document Document
		if action == "archive" || action == "restore" {
			var empty struct{}
			if httpapi.StrictObject(raw, &empty) != nil {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
		} else if document, err = Decode(strings.NewReader(string(raw))); err != nil {
			fail(err)
			return
		}
		// The decision resolved before the upload covers the headers only, and a
		// client-paced upload and its decode can outlast it. The write and its
		// read-back use the current decision taken once the document is ready.
		if principal = resolve(r); principal == nil {
			fail(access.ErrUnauthenticated)
			return
		}
		var receipt access.Receipt
		switch {
		case action == "archive":
			receipt, err = repo.Archive(r.Context(), principal, id, expected, key)
		case action == "restore":
			receipt, err = repo.Restore(r.Context(), principal, id, expected, key)
		case action == "repair":
			receipt, err = repo.AcceptRepair(r.Context(), principal, id, expected, key, document, preview)
		case id == "":
			receipt, err = repo.Create(r.Context(), principal, key, document)
		default:
			receipt, err = repo.Replace(r.Context(), principal, id, expected, key, document)
		}
		if err != nil {
			fail(err)
			return
		}
		// The receipt proves a commit, not continued access. Re-read the current
		// authorised view before returning any private document, including a replay.
		stage = httpapi.AreaRevisionRead
		view, err := repo.GetSavedView(r.Context(), principal, receipt.ResourceID)
		if err != nil {
			fail(err)
			return
		}
		// This private composition does not mount publication.
		view.Publication = ""
		w.Header().Set("ETag", view.ETag)
		httpapi.JSON(w, 200, struct {
			SavedView
			CommittedRevision int64  `json:"committed_revision"`
			OperationKey      string `json:"operation_key"`
		}{view, receipt.Revision, key})
	})

}
