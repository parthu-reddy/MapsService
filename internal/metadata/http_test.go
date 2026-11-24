package metadata

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
)

type handlerActor string

func (p handlerActor) Authority() (string, string, bool, time.Time) {
	return "https://identity.test", string(p), false, time.Now().Add(time.Hour)
}

type handlerEditorFake struct {
	RecordEditor
	TemplateEditor
	deny     error
	document Document
	template Template
}

func (f *handlerEditorFake) admit(p access.Identity) error {
	if f.deny != nil {
		return f.deny
	}
	if p == nil {
		return errors.New("missing resolver identity")
	}
	issuer, subject, _, _ := p.Authority()
	if issuer != "https://identity.test" || subject != "current-actor" {
		return errors.New("wrong resolver identity")
	}
	return nil
}

func (f *handlerEditorFake) CreateRecord(_ context.Context, p access.Identity, _ string, _ Document) (access.Receipt, error) {
	return access.Receipt{ResourceID: "10000000-0000-4000-8000-000000000001", Revision: 1}, f.admit(p)
}
func (f *handlerEditorFake) ReplaceRecord(_ context.Context, p access.Identity, id, _ string, _ int64, _ Document, _ string) (access.Receipt, error) {
	return access.Receipt{ResourceID: id, Revision: 2}, f.admit(p)
}
func (f *handlerEditorFake) GetRevision(_ context.Context, p access.Identity, _ string, revision int64) (Snapshot, error) {
	if revision == 0 {
		revision = 2
	}
	return Snapshot{Document: f.document, Revision: revision, AuthorSubject: "private-author-canary", Reason: "private-reason-canary"}, f.admit(p)
}
func (f *handlerEditorFake) ListRecords(_ context.Context, p access.Identity, _, _ string) (Page, error) {
	return Page{Items: []Item{}}, f.admit(p)
}
func (f *handlerEditorFake) History(_ context.Context, p access.Identity, _ string, _ int64, _ int) (History, error) {
	return History{Items: []Revision{}}, f.admit(p)
}
func (f *handlerEditorFake) Publish(_ context.Context, p access.Identity, id, _ string, _ int64, _ string) (access.Receipt, error) {
	return access.Receipt{ResourceID: id, Revision: 3}, f.admit(p)
}
func (f *handlerEditorFake) Withdraw(_ context.Context, p access.Identity, id, _ string, _ int64, _ string) (access.Receipt, error) {
	return access.Receipt{ResourceID: id, Revision: 4}, f.admit(p)
}
func (f *handlerEditorFake) PublicRecord(_ context.Context, _ string, _ time.Time) (Snapshot, error) {
	return Snapshot{Document: f.document, Revision: 2, Lifecycle: "published", AuthorSubject: "private-author-canary", Reason: "private-reason-canary"}, f.deny
}
func (f *handlerEditorFake) ListTemplates(_ context.Context, p access.Identity, _ string) (Page, error) {
	return Page{Items: []Item{}}, f.admit(p)
}
func (f *handlerEditorFake) ReadTemplate(_ context.Context, p access.Identity, _ string, _ int64) (Template, error) {
	return f.template, f.admit(p)
}
func (f *handlerEditorFake) CreateTemplate(_ context.Context, p access.Identity, _ string, _ Template) (access.Receipt, error) {
	return access.Receipt{ResourceID: "10000000-0000-4000-8000-000000000001", Revision: 1}, f.admit(p)
}
func (f *handlerEditorFake) ReviseTemplate(_ context.Context, p access.Identity, id, _ string, _ int64, _ Template, _ bool) (access.Receipt, error) {
	return access.Receipt{ResourceID: id, Revision: 2}, f.admit(p)
}

func TestMetadataHandlerActorRepresentationMatrix(t *testing.T) {
	const id = "10000000-0000-4000-8000-000000000001"
	recordJSON := record(`{"permitted":"one"}`)
	templateJSON := `{"schema_version":1,"name":"Owned template","fields":{}}`
	for _, tc := range []struct {
		name, method, path, body string
		ifMatch                  bool
	}{
		{"record-current", "GET", "records/" + id, "", false},
		{"record-revision", "GET", "records/" + id + "/1", "", false},
		{"record-list", "GET", "areas/" + id, "", false},
		{"record-history", "GET", "records/" + id + "/history", "", false},
		{"record-create", "POST", "records", recordJSON, false},
		{"record-replace", "PUT", "records/" + id, recordJSON, true},
		{"record-publish", "POST", "records/" + id + "/publish", `{}`, true},
		{"record-withdraw", "POST", "records/" + id + "/withdraw", `{}`, true},
		{"template-list", "GET", "templates", "", false},
		{"template-read", "GET", "templates/" + id + "/1", "", false},
		{"template-create", "POST", "templates", templateJSON, false},
		{"template-revise", "PUT", "templates/" + id, templateJSON, true},
		{"template-retire", "POST", "templates/" + id + "/retire", templateJSON, true},
		{"public-projection", "GET", "public/" + id, "", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			for _, denial := range []error{nil, access.ErrDenied, access.ErrNotFound} {
				name := "allowed"
				if denial != nil {
					name = denial.Error()
				}
				t.Run(name, func(t *testing.T) {
					fake := &handlerEditorFake{deny: denial, document: mustRecord(t, recordJSON), template: mustTemplate(t, templateJSON)}
					resolverCalls := 0
					h := EditorHandler(fake, fake, "/api/v1/metadata/", "areas", func(*http.Request) access.Identity {
						resolverCalls++
						return handlerActor("current-actor")
					})
					r := httptest.NewRequest(tc.method, "/api/v1/metadata/"+tc.path, strings.NewReader(tc.body))
					if tc.body != "" {
						r.Header.Set("Content-Type", "application/json")
						r.Header.Set("Idempotency-Key", "metadata-http-test-key-0001")
					}
					if tc.ifMatch {
						r.Header.Set("If-Match", ETag(id, 1))
					}
					w := httptest.NewRecorder()
					h.ServeHTTP(w, r)
					if resolverCalls != 1 {
						t.Fatalf("resolver calls=%d, want one current identity", resolverCalls)
					}
					if denial == nil {
						if w.Code != http.StatusOK {
							t.Fatalf("allowed route returned %d %s", w.Code, w.Body.String())
						}
						if tc.name == "public-projection" && (strings.Contains(w.Body.String(), "private-author-canary") || strings.Contains(w.Body.String(), "private-reason-canary") || strings.Contains(w.Body.String(), "recorded_at")) {
							t.Fatal("public projection merged private revision fields")
						}
						return
					}
					if w.Code != http.StatusNotFound || w.Body.String() != "{\"code\":\"NOT_FOUND\"}\n" {
						t.Fatalf("denial=%v returned %d %s", denial, w.Code, w.Body.String())
					}
					if strings.Contains(w.Body.String(), "canary") || w.Header().Get("Cache-Control") != "private, no-store" {
						t.Fatal("denied representation disclosed private data or became cacheable")
					}
				})
			}
		})
	}
}
