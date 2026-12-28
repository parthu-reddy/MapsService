package savedplaces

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
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/recorded"
)

// recordedRepo notes each call with its arguments, on top of the scripted answers of fakeRepo.
type recordedRepo struct {
	fakeRepo
	seen []string
}

func (f *recordedRepo) saw(p access.Identity, name string, args ...any) {
	_, subject, _, _ := p.Authority()
	f.seen = append(f.seen, name+" "+subject+" "+fmt.Sprintf("%v", args))
}
func (f *recordedRepo) Create(ctx context.Context, p access.Identity, key string, in Input) (access.Receipt, error) {
	f.saw(p, "Create", key, in)
	return f.fakeRepo.Create(ctx, p, key, in)
}
func (f *recordedRepo) Replace(ctx context.Context, p access.Identity, id, key string, expected int64, in Input) (access.Receipt, error) {
	f.saw(p, "Replace", id, key, expected, in)
	return f.fakeRepo.Replace(ctx, p, id, key, expected, in)
}
func (f *recordedRepo) Archive(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error) {
	f.saw(p, "Archive", id, key, expected)
	return f.fakeRepo.Archive(ctx, p, id, key, expected)
}
func (f *recordedRepo) Restore(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error) {
	f.saw(p, "Restore", id, key, expected)
	return f.fakeRepo.Restore(ctx, p, id, key, expected)
}
func (f *recordedRepo) Read(ctx context.Context, p access.Identity, id string) (Place, string, error) {
	f.saw(p, "Read", id)
	return f.fakeRepo.Read(ctx, p, id)
}
func (f *recordedRepo) List(ctx context.Context, p access.Identity, after string, limit int) (Page, string, error) {
	f.saw(p, "List", after, limit)
	return f.fakeRepo.List(ctx, p, after, limit)
}

// Every route with every method, query, header, body, caller and store error: the answers, store calls and logs of 29 December 2026.
func TestHandlerAnswersAsRecorded(t *testing.T) {
	const jsonType, key, tag = "Content-Type: application/json", "Idempotency-Key: saved-place-fixture-01", `If-Match: "place:` + placeID + `:3"`
	repo, lines := &recordedRepo{}, []string{}
	add := func(note string, h http.Handler, r *http.Request) {
		target := r.URL.Path
		if r.URL.RawQuery != "" {
			target += "?" + r.URL.RawQuery
		}
		lines = append(lines, r.Method+" "+target+" "+note+" -> "+recorded.Answer(h, r, &repo.seen))
	}
	request := func(method, target, body string, headers ...string) *http.Request {
		r := httptest.NewRequest(method, base, strings.NewReader(body))
		if body == "" {
			r = httptest.NewRequest(method, base, nil)
		}
		path, query, _ := strings.Cut(target, "?")
		r.URL.Path, r.URL.RawQuery = path, query
		for _, header := range headers {
			name, value, _ := strings.Cut(header, ": ")
			r.Header.Add(name, value)
		}
		return r
	}
	h := Handler(repo, signedIn)
	item := base + "/" + placeID
	for _, path := range []string{base, base + "/", item, item + "/", item + "/archive", item + "/restore", item + "/other", item + "/archive/x", base + "/not-an-id", base + "x", "/elsewhere"} {
		for _, method := range []string{"GET", "POST", "PUT", "DELETE", "HEAD"} {
			for _, body := range []string{"", "{}", goodBody} {
				add(body, h, request(method, path, body, jsonType, key, tag))
			}
			add("signed out", Handler(repo, nil), request(method, path, "", jsonType, key, tag))
			add("no store", Handler(nil, signedIn), request(method, path, "", jsonType, key, tag))
		}
		for _, query := range []string{"after=" + otherID, "after=x", "after=", "limit=1", "limit=0", "limit=01", "limit=999", "limit=", "limit=5&after=" + otherID, "limit=1&limit=2", "other=1", "a=%zz"} {
			add("", h, request("GET", path+"?"+query, ""))
			add("", h, request("POST", path+"?"+query, "{}", jsonType, key, tag))
		}
	}
	encoded := request("GET", item, "")
	encoded.URL.RawPath = strings.Replace(item, "1", "%31", 1)
	add("encoded path", h, encoded)
	chunked := request("GET", base, "")
	chunked.TransferEncoding = []string{"chunked"}
	add("chunked", h, chunked)

	routes := append(collectionExchanges(), itemExchanges(placeID)...)
	for _, at := range routes {
		headers := []string{jsonType, key}
		if at.match != "" {
			headers = append(headers, "If-Match: "+at.match)
		}
		for _, err := range []error{ErrInput, ErrKindTaken, ErrLimit, ErrActive, access.ErrIdempotencyConflict, access.ErrStale, access.ErrPreconditionRequired, access.ErrUnauthenticated,
			access.ErrNotFound, access.ErrDenied, access.ErrUnavailable, context.DeadlineExceeded, context.Canceled, errors.New("private text")} {
			repo.err = err
			add(err.Error(), h, request(at.method, at.path, at.body, headers...))
		}
		repo.err = nil
		gone, cancel := context.WithCancel(context.Background())
		cancel()
		add("caller gone", h, request(at.method, at.path, at.body, headers...).WithContext(gone))
		repo.err = errors.New("private text")
		add("caller gone, store fails", h, request(at.method, at.path, at.body, headers...).WithContext(gone))
		repo.err = nil
		add("no subject", Handler(repo, func(*http.Request) access.Identity { return person{"", time.Now().Add(time.Hour)} }), request(at.method, at.path, at.body, headers...))
		add("expired", Handler(repo, func(*http.Request) access.Identity { return person{"A", time.Now().Add(-time.Hour)} }), request(at.method, at.path, at.body, headers...))
		add("no identity", Handler(repo, func(*http.Request) access.Identity { return nil }), request(at.method, at.path, at.body, headers...))
		if at.method == "GET" {
			continue
		}
		for _, set := range [][]string{{key, tag}, {"Content-Type: text/plain", key, tag}, {"Content-Type: application/json; charset=UTF-8", key, tag}, {"Content-Type: application/json; charset=latin1", key, tag},
			{jsonType, "Content-Encoding: br", key, tag}, {jsonType, "Content-Encoding: gzip", key, tag}, {jsonType, tag}, {jsonType, key, key, tag}, {jsonType, "Idempotency-Key: x", tag}, {jsonType, key}, {jsonType, key, tag, tag},
			{jsonType, key, `If-Match: "place:` + otherID + `:3"`}, {jsonType, key, `If-Match: "place:` + placeID + `:03"`}, {jsonType, key, `If-Match: "place:` + placeID + `:0"`}, {jsonType, key, "If-Match: *"}} {
			add(strings.Join(set, ", "), h, request(at.method, at.path, at.body, set...))
		}
		for _, body := range []string{"[]", "null", " {} ", `{"a":1}`, "{", "{}{}", `{"label":"x","label":"y"}`, strings.Replace(goodBody, "home", "x", 1), strings.Replace(goodBody, "77.594612", "null", 1), strings.Replace(goodBody, `"osm:node:101"`, `""`, 1), strings.Replace(goodBody, `"osm:node:101"`, "null", 1), "\xff{}"} {
			add(fmt.Sprintf("%q", body), h, request(at.method, at.path, body, headers...))
		}
		large := at.body + strings.Repeat(" ", httpapi.ObjectBytes)
		add("too large", h, request(at.method, at.path, large, headers...))
		unknown := request(at.method, at.path, large, headers...)
		unknown.ContentLength = -1
		add("too large, no length", h, unknown)
		both := request(at.method, at.path, large, jsonType, key)
		both.ContentLength = -1
		add("too large, no length, no revision", h, both)
	}
	recorded.Compare(t, "handler.txt", lines)
}
