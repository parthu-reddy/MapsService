package metadata

import (
	"encoding/json"
	"errors"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Handler requires a trusted in-process identity resolver and is deliberately
// unmounted in product binaries until identity/private integration. It accepts
// no actor/role fields, cookies, or credentials as independent authority.
func Handler(s SpatialStore, resolve func(*http.Request) access.Identity) http.Handler {
	return EditorHandler(areaEditor{s}, s, "/api/v1/metadata/", "areas", resolve)
}

// EditorHandler shares bounded wire, retry and lifecycle transport across domain
// owners. A nil template backend refuses templates without crossing DB ownership.
func EditorHandler(s RecordEditor, templates TemplateEditor, prefix, subjects string, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer r.Body.Close()
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		fail := func(e error) {
			status, code := 503, "METADATA_UNAVAILABLE"
			var i *Issue
			if errors.As(e, &i) {
				status, code = i.Status, i.Code
			}
			switch {
			case errors.Is(e, access.ErrUnauthenticated):
				status, code = 401, "AUTHENTICATION_REQUIRED"
			case errors.Is(e, access.ErrNotFound), errors.Is(e, access.ErrDenied):
				status, code = 404, "NOT_FOUND"
			case errors.Is(e, access.ErrPreconditionRequired):
				status, code = 428, "PRECONDITION_REQUIRED"
			case errors.Is(e, access.ErrStale):
				status, code = 412, "STALE_REVISION"
			case errors.Is(e, access.ErrIdempotencyConflict):
				status, code = 409, "IDEMPOTENCY_CONFLICT"
			}
			w.WriteHeader(status)
			_ = json.NewEncoder(w).Encode(map[string]string{"code": code})
		}
		if !strings.HasPrefix(r.URL.Path, prefix) {
			fail(access.ErrNotFound)
			return
		}
		path := strings.TrimPrefix(r.URL.Path, prefix)
		parts := strings.Split(path, "/")
		q, queryErr := url.ParseQuery(r.URL.RawQuery)
		if queryErr != nil {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		// Only explicit bounded pagination/effective-time query keys exist.
		for k, values := range q {
			if len(values) != 1 || !(k == "after" || k == "before" || k == "at") {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
		}
		// Reads resolve here. A mutation resolves once, after its body arrived: a
		// decision taken before a client-paced upload can expire during it.
		var p access.Identity
		if r.Method == "GET" {
			p = resolve(r)
		}
		if len(parts) > 0 && parts[0] == "templates" && templates == nil {
			fail(issue(422, "TEMPLATES_UNAVAILABLE"))
			return
		}
		if r.Method == "GET" {
			switch {
			case len(parts) == 1 && parts[0] == "templates" && len(q) <= 1 && q.Get("before") == "" && q.Get("at") == "":
				v, e := templates.ListTemplates(r.Context(), p, q.Get("after"))
				if e != nil {
					fail(e)
					return
				}
				_ = json.NewEncoder(w).Encode(v)
				return
			case len(parts) == 2 && parts[0] == subjects && len(q) <= 1 && q.Get("before") == "" && q.Get("at") == "":
				v, e := s.ListRecords(r.Context(), p, parts[1], q.Get("after"))
				if e != nil {
					fail(e)
					return
				}
				_ = json.NewEncoder(w).Encode(v)
				return
			case len(parts) == 3 && parts[0] == "templates" && len(q) == 0:
				rev, e := strconv.ParseInt(parts[2], 10, 64)
				if e != nil {
					fail(issue(400, "MALFORMED_REQUEST"))
					return
				}
				v, e := templates.ReadTemplate(r.Context(), p, parts[1], rev)
				if e != nil {
					fail(e)
					return
				}
				w.Header().Set("ETag", ETag(parts[1], rev))
				_ = json.NewEncoder(w).Encode(map[string]any{"id": parts[1], "revision": rev, "document_json": string(v.JSON()), "etag": ETag(parts[1], rev)})
				return
			case len(parts) == 3 && parts[0] == "records" && parts[2] == "history" && len(q) <= 1 && q.Get("after") == "" && q.Get("at") == "":
				before := int64(0)
				if q.Get("before") != "" {
					v, e := strconv.ParseInt(q.Get("before"), 10, 64)
					if e != nil {
						fail(issue(400, "MALFORMED_REQUEST"))
						return
					}
					before = v
				}
				v, e := s.History(r.Context(), p, parts[1], before, 20)
				if e != nil {
					fail(e)
					return
				}
				_ = json.NewEncoder(w).Encode(v)
				return
			case len(parts) == 2 && parts[0] == "public" && len(q) <= 1 && q.Get("after") == "" && q.Get("before") == "":
				at := time.Now().UTC()
				if q.Get("at") != "" {
					v, e := time.Parse(time.RFC3339Nano, q.Get("at"))
					if e != nil || !utcPattern.MatchString(q.Get("at")) {
						fail(issue(400, "MALFORMED_REQUEST"))
						return
					}
					at = v
				}
				v, e := s.PublicRecord(r.Context(), parts[1], at)
				if e != nil {
					fail(e)
					return
				}
				_ = json.NewEncoder(w).Encode(snapshotWire(parts[1], v, false))
				return
			case len(parts) >= 2 && len(parts) <= 3 && parts[0] == "records" && len(q) == 0:
				rev := int64(0)
				if len(parts) == 3 {
					v, e := strconv.ParseInt(parts[2], 10, 64)
					if e != nil || v < 1 {
						fail(issue(400, "MALFORMED_REQUEST"))
						return
					}
					rev = v
				}
				v, e := s.GetRevision(r.Context(), p, parts[1], rev)
				if e != nil {
					fail(e)
					return
				}
				w.Header().Set("ETag", ETag(parts[1], v.Revision))
				_ = json.NewEncoder(w).Encode(snapshotWire(parts[1], v, true))
				return
			}
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		if len(q) != 0 || r.Method != "POST" && r.Method != "PUT" {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		if r.Header.Get("Content-Type") != "application/json" {
			fail(issue(415, "UNSUPPORTED_MEDIA_TYPE"))
			return
		}
		if !httpapi.BoundBody(w, r, RecordBytes, RecordBytes) {
			return
		}
		p = resolve(r)
		key := r.Header.Get("Idempotency-Key")
		reason := r.Header.Get("X-Change-Reason")
		if len(r.Header.Values("X-Change-Reason")) > 1 || len(r.Header.Values("If-Match")) > 1 || len(r.Header.Values("Idempotency-Key")) > 1 {
			fail(issue(400, "MALFORMED_REQUEST"))
			return
		}
		if reason != "" {
			var err error
			reason, err = url.PathUnescape(reason)
			if err != nil {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
		}
		var receipt access.Receipt
		var e error
		switch {
		case path == "records" && r.Method == "POST":
			var d Document
			d, e = DecodeRecord(r.Body)
			if e == nil {
				receipt, e = s.CreateRecord(r.Context(), p, key, d)
			}
		case path == "templates" && r.Method == "POST":
			var t Template
			t, e = DecodeTemplate(r.Body)
			if e == nil {
				receipt, e = templates.CreateTemplate(r.Context(), p, key, t)
			}
		case len(parts) == 2 && (parts[0] == "records" || parts[0] == "templates") && r.Method == "PUT":
			var expected int64
			expected, e = ParseETag(parts[1], r.Header.Get("If-Match"))
			if e != nil {
				break
			}
			if parts[0] == "records" {
				var d Document
				d, e = DecodeRecord(r.Body)
				if e == nil {
					receipt, e = s.ReplaceRecord(r.Context(), p, parts[1], key, expected, d, reason)
				}
			} else {
				var t Template
				t, e = DecodeTemplate(r.Body)
				if e == nil {
					receipt, e = templates.ReviseTemplate(r.Context(), p, parts[1], key, expected, t, false)
				}
			}
		case len(parts) == 3 && r.Method == "POST":
			var expected int64
			expected, e = ParseETag(parts[1], r.Header.Get("If-Match"))
			if e != nil {
				break
			}
			if parts[0] == "templates" && parts[2] == "retire" {
				var t Template
				t, e = DecodeTemplate(r.Body)
				if e == nil {
					receipt, e = templates.ReviseTemplate(r.Context(), p, parts[1], key, expected, t, true)
				}
			} else if parts[0] == "records" && (parts[2] == "publish" || parts[2] == "withdraw") {
				m, err := decode(r.Body)
				e = err
				if e == nil && (len(m) != 0) {
					e = issue(400, "MALFORMED_REQUEST")
				}
				if e == nil {
					if parts[2] == "publish" {
						receipt, e = s.Publish(r.Context(), p, parts[1], key, expected, reason)
					} else {
						receipt, e = s.Withdraw(r.Context(), p, parts[1], key, expected, reason)
					}
				}
			} else {
				e = access.ErrNotFound
			}
		default:
			e = access.ErrNotFound
		}
		if e != nil {
			fail(e)
			return
		}
		w.Header().Set("ETag", ETag(receipt.ResourceID, receipt.Revision))
		_ = json.NewEncoder(w).Encode(receipt)
	})
}
func snapshotWire(id string, s Snapshot, private bool) map[string]any {
	out := map[string]any{"id": id, "revision": s.Revision, "etag": ETag(id, s.Revision), "lifecycle": s.Lifecycle, "document_json": string(s.Document.JSON()), "document_sha256": hash(s.Document.JSON())}
	if s.Template != nil {
		out["template_json"] = string(s.Template.JSON())
	}
	if private {
		out["recorded_at"] = s.RecordedAt
		out["author"] = s.AuthorSubject
		out["reason"] = s.Reason
	}
	return out
}
