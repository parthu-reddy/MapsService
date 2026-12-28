package metadata

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/recorded"
)

// recordedStore notes each call with its arguments and gives one scripted error.
type recordedStore struct {
	calls    []string
	err      error
	document Document
	template Template
}

func (s *recordedStore) note(name string, p access.Identity, args ...any) error {
	subject := "nobody"
	if p != nil {
		_, subject, _, _ = p.Authority()
	}
	s.calls = append(s.calls, fmt.Sprint(name, " ", subject, " ", fmt.Sprintf("%q", fmt.Sprint(args...))))
	return s.err
}
func (s *recordedStore) receipt(id string, revision int64, err error) (access.Receipt, error) {
	return access.Receipt{EventID: "event", ResourceID: id, Revision: revision, Epoch: 9}, err
}
func (s *recordedStore) snapshot(revision int64) Snapshot {
	return Snapshot{Document: s.document, Template: &s.template, Revision: revision, AuthorSubject: "author", RecordedAt: "then", Lifecycle: "draft", Reason: "why"}
}
func (s *recordedStore) CreateRecord(_ context.Context, p access.Identity, key string, d Document) (access.Receipt, error) {
	return s.receipt("made", 1, s.note("CreateRecord", p, key, string(d.JSON())))
}
func (s *recordedStore) ReplaceRecord(_ context.Context, p access.Identity, id, key string, rev int64, d Document, reason string) (access.Receipt, error) {
	return s.receipt(id, rev+1, s.note("ReplaceRecord", p, id, key, rev, string(d.JSON()), reason))
}
func (s *recordedStore) GetRevision(_ context.Context, p access.Identity, id string, rev int64) (Snapshot, error) {
	return s.snapshot(rev + 5), s.note("GetRevision", p, id, rev)
}
func (s *recordedStore) ListRecords(_ context.Context, p access.Identity, id, after string) (Page, error) {
	return Page{Items: []Item{{ID: id, Revision: 1}}, NextAfter: "n"}, s.note("ListRecords", p, id, "/", after)
}
func (s *recordedStore) History(_ context.Context, p access.Identity, id string, before int64, limit int) (History, error) {
	return History{Items: []Revision{{Revision: 1}}}, s.note("History", p, id, before, limit)
}
func (s *recordedStore) Publish(_ context.Context, p access.Identity, id, key string, rev int64, reason string) (access.Receipt, error) {
	return s.receipt(id, rev+1, s.note("Publish", p, id, key, rev, reason))
}
func (s *recordedStore) Withdraw(_ context.Context, p access.Identity, id, key string, rev int64, reason string) (access.Receipt, error) {
	return s.receipt(id, rev+1, s.note("Withdraw", p, id, key, rev, reason))
}
func (s *recordedStore) PublicRecord(_ context.Context, id string, at time.Time) (Snapshot, error) {
	when := at.Format(time.RFC3339Nano)
	if d := time.Since(at); d >= 0 && d < time.Minute {
		when = "now"
	}
	return s.snapshot(2), s.note("PublicRecord", nil, id, when)
}
func (s *recordedStore) ListTemplates(_ context.Context, p access.Identity, after string) (Page, error) {
	return Page{Items: []Item{{ID: "t", Revision: 1}}}, s.note("ListTemplates", p, after)
}
func (s *recordedStore) ReadTemplate(_ context.Context, p access.Identity, id string, rev int64) (Template, error) {
	return s.template, s.note("ReadTemplate", p, id, rev)
}
func (s *recordedStore) CreateTemplate(_ context.Context, p access.Identity, key string, d Template) (access.Receipt, error) {
	return s.receipt("made", 1, s.note("CreateTemplate", p, key, string(d.JSON())))
}
func (s *recordedStore) ReviseTemplate(_ context.Context, p access.Identity, id, key string, rev int64, d Template, retire bool) (access.Receipt, error) {
	return s.receipt(id, rev+1, s.note("ReviseTemplate", p, id, key, rev, string(d.JSON()), retire))
}

// Every route with every method, query, header, body and store error: the answers, store calls and logs of 29 December 2026.
func TestEditorHandlerAnswersAsRecorded(t *testing.T) {
	const id = "10000000-0000-4000-8000-000000000001"
	recordJSON, templateJSON := record(`{"permitted":"one"}`), `{"schema_version":1,"name":"Owned template","fields":{}}`
	store := &recordedStore{document: mustRecord(t, recordJSON), template: mustTemplate(t, templateJSON)}
	lines := []string{}
	send := func(note string, templates TemplateEditor, method, target, body string, headers ...string) {
		r := httptest.NewRequest(method, "/api/v1/metadata/", strings.NewReader(body))
		path, query, _ := strings.Cut(target, "?")
		r.URL.Path, r.URL.RawQuery = path, query
		for _, header := range headers {
			name, value, _ := strings.Cut(header, ": ")
			r.Header.Add(name, value)
		}
		h := EditorHandler(store, templates, "/api/v1/metadata/", "areas", func(*http.Request) access.Identity { return handlerActor("someone") })
		lines = append(lines, method+" "+target+" "+note+" -> "+recorded.Answer(h, r, &store.calls))
	}
	const root, jsonType, key, tag = "/api/v1/metadata/", "Content-Type: application/json", "Idempotency-Key: key-1", `If-Match: "metadata:` + id + `:3"`
	paths := []string{"", "templates", "areas", "areas/" + id, "roads/" + id, "templates/" + id, "templates/" + id + "/2", "templates/" + id + "/x", "templates/" + id + "/retire",
		"records", "records/" + id, "records/" + id + "/4", "records/" + id + "/0", "records/" + id + "/x", "records/" + id + "/history", "records/" + id + "/publish", "records/" + id + "/withdraw",
		"records/" + id + "/4/5", "public/" + id, "public/" + id + "/1", "public"}
	for _, path := range paths {
		for _, query := range []string{"", "after=a", "before=3", "before=x", "at=2026-01-02T03:04:05Z", "at=2026-01-02T03:04:05%2B05:30", "at=x", "after=a&before=3", "after=&before=", "other=1", "after=1&after=2", "after=%zz"} {
			target := root + path
			if query != "" {
				target += "?" + query
			}
			send("", store, "GET", target, "")
		}
		for _, method := range []string{"POST", "PUT", "DELETE", "HEAD"} {
			for _, body := range []string{recordJSON, templateJSON, "{}"} {
				send(body[:min(len(body), 30)], store, method, root+path, body, jsonType, key, tag)
			}
			send("", store, method, root+path+"?after=a", "{}", jsonType, key, tag)
			send("no templates", nil, method, root+path, "{}", jsonType, key, tag)
		}
		send("no templates", nil, "GET", root+path, "")
	}
	send("", store, "GET", "/elsewhere", "")
	routes := []struct{ method, path, body string }{
		{"GET", "templates", ""}, {"GET", "areas/" + id, ""}, {"GET", "templates/" + id + "/2", ""}, {"GET", "records/" + id + "/history", ""}, {"GET", "public/" + id, ""}, {"GET", "records/" + id, ""},
		{"POST", "records", recordJSON}, {"POST", "templates", templateJSON}, {"PUT", "records/" + id, recordJSON}, {"PUT", "templates/" + id, templateJSON},
		{"POST", "templates/" + id + "/retire", templateJSON}, {"POST", "records/" + id + "/publish", "{}"}, {"POST", "records/" + id + "/withdraw", "{}"},
	}
	for _, at := range routes {
		for _, err := range []error{issue(422, "SPECIAL"), access.ErrUnauthenticated, access.ErrNotFound, access.ErrDenied, access.ErrPreconditionRequired, access.ErrStale,
			access.ErrIdempotencyConflict, access.ErrUnavailable, context.DeadlineExceeded, context.Canceled, errors.New("private text"), errors.Join(issue(422, "SPECIAL"), access.ErrStale)} {
			store.err = err
			send(strings.ReplaceAll(err.Error(), "\n", " and "), store, at.method, root+at.path, at.body, jsonType, key, tag)
		}
		store.err = nil
		if at.method == "GET" {
			continue
		}
		for _, headers := range [][]string{{key, tag}, {"Content-Type: text/plain", key, tag}, {"Content-Type: application/json; charset=utf-8", key, tag}, {jsonType, tag}, {jsonType, key},
			{jsonType, key, `If-Match: "metadata:other:3"`}, {jsonType, key, `If-Match: "metadata:` + id + `:03"`}, {jsonType, key, tag, tag}, {jsonType, key, key, tag},
			{jsonType, key, tag, "X-Change-Reason: a%20reason"}, {jsonType, key, tag, "X-Change-Reason: %zz"}, {jsonType, key, tag, "X-Change-Reason: a", "X-Change-Reason: b"}, {jsonType, key, tag, "Content-Encoding: br"}} {
			send(strings.Join(headers, ", "), store, at.method, root+at.path, at.body, headers...)
		}
		for _, body := range []string{"", "[]", "null", `{"a":1}`, "{", "{}{}", `{"schema_version":1,"schema_version":1}`} {
			send(body, store, at.method, root+at.path, body, jsonType, key, tag)
			send(body+" without a revision", store, at.method, root+at.path, body, jsonType, key)
		}
		large := strings.Repeat(" ", RecordBytes) + at.body
		send("too large", store, at.method, root+at.path, large, jsonType, key, tag)
	}
	recorded.Compare(t, "editor_handler.txt", lines)
}
