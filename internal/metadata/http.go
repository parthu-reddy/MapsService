package metadata

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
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
	return editorHandler{s, templates, prefix, subjects, resolve}
}

type editorHandler struct {
	records          RecordEditor
	templates        TemplateEditor
	prefix, subjects string
	resolve          func(*http.Request) access.Identity
}

// editorCall is one request after its address and query were read. first is the collection, id the one record or template.
type editorCall struct {
	*http.Request
	caller    access.Identity
	parts     []string
	first, id string
	query     url.Values
}

// editorAnswer is what a route found: the body to send, and the revision tag when it has one.
type editorAnswer struct {
	body any
	etag string
}

// errAnswered says that a shared step has sent the refusal itself.
var errAnswered = errors.New("already answered")

func malformed() error { return issue(400, "MALFORMED_REQUEST") }

func (h editorHandler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	defer r.Body.Close()
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "private, no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	started := time.Now()
	answer, err := h.answer(w, r)
	if err == errAnswered {
		return
	}
	if err != nil {
		status, code := refusal(err)
		httpapi.ServerFault(r.Context(), httpapi.RoadMetadataRequest, started, status, err)
		w.WriteHeader(status)
		_ = json.NewEncoder(w).Encode(map[string]string{"code": code})
		return
	}
	if answer.etag != "" {
		w.Header().Set("ETag", answer.etag)
	}
	_ = json.NewEncoder(w).Encode(answer.body)
}

// refusal is the public status and code of a failure. Denied and absent look the same.
func refusal(err error) (int, string) {
	status, code := 503, "METADATA_UNAVAILABLE"
	var i *Issue
	if errors.As(err, &i) {
		status, code = i.Status, i.Code
	}
	switch {
	case errors.Is(err, access.ErrUnauthenticated):
		status, code = 401, "AUTHENTICATION_REQUIRED"
	case errors.Is(err, access.ErrNotFound), errors.Is(err, access.ErrDenied):
		status, code = 404, "NOT_FOUND"
	case errors.Is(err, access.ErrPreconditionRequired):
		status, code = 428, "PRECONDITION_REQUIRED"
	case errors.Is(err, access.ErrStale):
		status, code = 412, "STALE_REVISION"
	case errors.Is(err, access.ErrIdempotencyConflict):
		status, code = 409, "IDEMPOTENCY_CONFLICT"
	}
	return status, code
}

func (h editorHandler) answer(w http.ResponseWriter, r *http.Request) (editorAnswer, error) {
	path, ok := strings.CutPrefix(r.URL.Path, h.prefix)
	if !ok {
		return editorAnswer{}, access.ErrNotFound
	}
	query, err := editorQuery(r.URL.RawQuery)
	if err != nil {
		return editorAnswer{}, err
	}
	c := editorCall{Request: r, caller: h.resolve(r), parts: strings.Split(path, "/"), query: query}
	c.first = c.parts[0]
	if len(c.parts) > 1 {
		c.id = c.parts[1]
	}
	if c.first == "templates" && h.templates == nil {
		return editorAnswer{}, issue(422, "TEMPLATES_UNAVAILABLE")
	}
	if r.Method == http.MethodGet {
		return h.read(c)
	}
	return h.write(w, c)
}

// editorQuery admits only the bounded page and effective-time keys, each once.
func editorQuery(raw string) (url.Values, error) {
	query, err := url.ParseQuery(raw)
	if err != nil {
		return nil, malformed()
	}
	for key, values := range query {
		if len(values) != 1 || !(key == "after" || key == "before" || key == "at") {
			return nil, malformed()
		}
	}
	return query, nil
}

// asksOnly holds when the query gives no value but the named one's.
func (c editorCall) asksOnly(name string) bool {
	if len(c.query) > 1 {
		return false
	}
	for key := range c.query {
		if key != name && c.query.Get(key) != "" {
			return false
		}
	}
	return true
}

func (h editorHandler) read(c editorCall) (editorAnswer, error) {
	n := len(c.parts)
	switch {
	case n == 1 && c.first == "templates" && c.asksOnly("after"):
		page, err := h.templates.ListTemplates(c.Context(), c.caller, c.query.Get("after"))
		return editorAnswer{body: page}, err
	case n == 2 && c.first == h.subjects && c.asksOnly("after"):
		page, err := h.records.ListRecords(c.Context(), c.caller, c.id, c.query.Get("after"))
		return editorAnswer{body: page}, err
	case n == 3 && c.first == "templates" && len(c.query) == 0:
		return h.readTemplate(c)
	case n == 3 && c.first == "records" && c.parts[2] == "history" && c.asksOnly("before"):
		return h.readHistory(c)
	case n == 2 && c.first == "public" && c.asksOnly("at"):
		return h.readPublic(c)
	case (n == 2 || n == 3) && c.first == "records" && len(c.query) == 0:
		return h.readRecord(c)
	}
	return editorAnswer{}, malformed()
}

func (h editorHandler) readTemplate(c editorCall) (editorAnswer, error) {
	revision, err := strconv.ParseInt(c.parts[2], 10, 64)
	if err != nil {
		return editorAnswer{}, malformed()
	}
	template, err := h.templates.ReadTemplate(c.Context(), c.caller, c.id, revision)
	if err != nil {
		return editorAnswer{}, err
	}
	tag := ETag(c.id, revision)
	return editorAnswer{map[string]any{"id": c.id, "revision": revision, "document_json": string(template.JSON()), "etag": tag}, tag}, nil
}

func (h editorHandler) readHistory(c editorCall) (editorAnswer, error) {
	before := int64(0)
	if raw := c.query.Get("before"); raw != "" {
		var err error
		if before, err = strconv.ParseInt(raw, 10, 64); err != nil {
			return editorAnswer{}, malformed()
		}
	}
	history, err := h.records.History(c.Context(), c.caller, c.id, before, 20)
	return editorAnswer{body: history}, err
}

func (h editorHandler) readPublic(c editorCall) (editorAnswer, error) {
	at := time.Now().UTC()
	if raw := c.query.Get("at"); raw != "" {
		var err error
		if at, err = time.Parse(time.RFC3339Nano, raw); err != nil || !utcPattern.MatchString(raw) {
			return editorAnswer{}, malformed()
		}
	}
	snapshot, err := h.records.PublicRecord(c.Context(), c.id, at)
	if err != nil {
		return editorAnswer{}, err
	}
	return editorAnswer{body: snapshotWire(c.id, snapshot, false)}, nil
}

func (h editorHandler) readRecord(c editorCall) (editorAnswer, error) {
	revision := int64(0)
	if len(c.parts) == 3 {
		var err error
		if revision, err = strconv.ParseInt(c.parts[2], 10, 64); err != nil || revision < 1 {
			return editorAnswer{}, malformed()
		}
	}
	snapshot, err := h.records.GetRevision(c.Context(), c.caller, c.id, revision)
	if err != nil {
		return editorAnswer{}, err
	}
	return editorAnswer{snapshotWire(c.id, snapshot, true), ETag(c.id, snapshot.Revision)}, nil
}

func (h editorHandler) write(w http.ResponseWriter, c editorCall) (editorAnswer, error) {
	if len(c.query) != 0 || c.Method != http.MethodPost && c.Method != http.MethodPut {
		return editorAnswer{}, malformed()
	}
	if c.Header.Get("Content-Type") != "application/json" {
		return editorAnswer{}, issue(415, "UNSUPPORTED_MEDIA_TYPE")
	}
	if !httpapi.BoundBody(w, c.Request, RecordBytes, RecordBytes) {
		return editorAnswer{}, errAnswered
	}
	for _, name := range []string{"X-Change-Reason", "If-Match", "Idempotency-Key"} {
		if len(c.Header.Values(name)) > 1 {
			return editorAnswer{}, malformed()
		}
	}
	reason, err := url.PathUnescape(c.Header.Get("X-Change-Reason"))
	if err != nil {
		return editorAnswer{}, malformed()
	}
	receipt, err := h.command(c, c.Header.Get("Idempotency-Key"), reason)
	if err != nil {
		return editorAnswer{}, err
	}
	return editorAnswer{receipt, ETag(receipt.ResourceID, receipt.Revision)}, nil
}

// command runs the one change that the method and address name. A change of an existing one needs its revision first.
func (h editorHandler) command(c editorCall, key, reason string) (access.Receipt, error) {
	kind := c.first == "records" || c.first == "templates"
	if len(c.parts) == 1 && kind && c.Method == http.MethodPost {
		return h.create(c, key)
	}
	replace := len(c.parts) == 2 && kind && c.Method == http.MethodPut
	if !replace && !(len(c.parts) == 3 && c.Method == http.MethodPost) {
		return access.Receipt{}, access.ErrNotFound
	}
	expected, err := ParseETag(c.id, c.Header.Get("If-Match"))
	if err != nil {
		return access.Receipt{}, err
	}
	if replace {
		return h.replace(c, key, expected, reason)
	}
	switch c.first + " " + c.parts[2] {
	case "templates retire":
		return h.revise(c, key, expected, true)
	case "records publish":
		return h.transition(c, h.records.Publish, key, expected, reason)
	case "records withdraw":
		return h.transition(c, h.records.Withdraw, key, expected, reason)
	}
	return access.Receipt{}, access.ErrNotFound
}

func (h editorHandler) create(c editorCall, key string) (access.Receipt, error) {
	if c.first == "templates" {
		template, err := DecodeTemplate(c.Body)
		if err != nil {
			return access.Receipt{}, err
		}
		return h.templates.CreateTemplate(c.Context(), c.caller, key, template)
	}
	document, err := DecodeRecord(c.Body)
	if err != nil {
		return access.Receipt{}, err
	}
	return h.records.CreateRecord(c.Context(), c.caller, key, document)
}

func (h editorHandler) replace(c editorCall, key string, expected int64, reason string) (access.Receipt, error) {
	if c.first == "templates" {
		return h.revise(c, key, expected, false)
	}
	document, err := DecodeRecord(c.Body)
	if err != nil {
		return access.Receipt{}, err
	}
	return h.records.ReplaceRecord(c.Context(), c.caller, c.id, key, expected, document, reason)
}

func (h editorHandler) revise(c editorCall, key string, expected int64, retire bool) (access.Receipt, error) {
	template, err := DecodeTemplate(c.Body)
	if err != nil {
		return access.Receipt{}, err
	}
	return h.templates.ReviseTemplate(c.Context(), c.caller, c.id, key, expected, template, retire)
}

// transition publishes or withdraws a record; its body is an empty object.
func (h editorHandler) transition(c editorCall, change func(context.Context, access.Identity, string, string, int64, string) (access.Receipt, error), key string, expected int64, reason string) (access.Receipt, error) {
	body, err := decode(c.Body)
	if err != nil {
		return access.Receipt{}, err
	}
	if len(body) != 0 {
		return access.Receipt{}, malformed()
	}
	return change(c.Context(), c.caller, c.id, key, expected, reason)
}

func snapshotWire(id string, s Snapshot, private bool) map[string]any {
	out := map[string]any{"id": id, "revision": s.Revision, "etag": ETag(id, s.Revision), "lifecycle": s.Lifecycle, "document_json": string(s.Document.JSON()), "document_sha256": digest.Hex(s.Document.JSON())}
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
