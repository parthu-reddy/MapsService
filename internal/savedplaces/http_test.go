package savedplaces

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"reflect"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
)

const (
	placeID  = "10000000-0000-4000-8000-000000000001"
	otherID  = "10000000-0000-4000-8000-000000000002"
	base     = "/api/v1/places"
	goodBody = `{"label":"Grandmother's flat","kind":"home","feature_ref":"osm:node:101","point":[77.594612,12.971623]}`
)

type person struct {
	subject string
	expires time.Time
}

func (p person) Authority() (string, string, bool, time.Time) {
	return "urn:fixture", p.subject, true, p.expires
}

// fakeRepo records calls and answers one scripted error.
type fakeRepo struct {
	calls []string
	who   []string
	err   error
	in    Input
	rev   int64
	key   string
	after string
	limit int
	bound bool
}

func (f *fakeRepo) note(ctx context.Context, p access.Identity, call string) {
	_, subject, _, _ := p.Authority()
	f.calls, f.who = append(f.calls, call), append(f.who, subject)
	_, f.bound = ctx.Deadline()
}
func (f *fakeRepo) receipt(id string, revision int64) (access.Receipt, error) {
	if f.err != nil {
		return access.Receipt{}, f.err
	}
	return access.Receipt{EventID: otherID, ResourceID: id, Revision: revision, Epoch: revision}, nil
}
func (f *fakeRepo) Create(ctx context.Context, p access.Identity, key string, in Input) (access.Receipt, error) {
	f.note(ctx, p, "create")
	f.key, f.in = key, in
	return f.receipt(placeID, 1)
}
func (f *fakeRepo) Replace(ctx context.Context, p access.Identity, id, key string, expected int64, in Input) (access.Receipt, error) {
	f.note(ctx, p, "replace "+id)
	f.key, f.rev, f.in = key, expected, in
	return f.receipt(id, expected+1)
}
func (f *fakeRepo) Archive(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error) {
	f.note(ctx, p, "archive "+id)
	f.key, f.rev = key, expected
	return f.receipt(id, expected+1)
}
func (f *fakeRepo) Restore(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error) {
	f.note(ctx, p, "restore "+id)
	f.key, f.rev = key, expected
	return f.receipt(id, expected+1)
}
func (f *fakeRepo) place() Place {
	return Place{ID: placeID, Revision: 7, Label: "Flat", Kind: "home", Point: [2]float64{77.594612, 12.971623}, CreatedAt: "2026-12-23T00:00:00.000000Z", UpdatedAt: "2026-12-23T00:00:00.000000Z"}
}
func (f *fakeRepo) Read(ctx context.Context, p access.Identity, id string) (Place, string, error) {
	f.note(ctx, p, "read "+id)
	if f.err != nil {
		return Place{}, "", f.err
	}
	return f.place(), strings.Repeat("a", 64), nil
}
func (f *fakeRepo) List(ctx context.Context, p access.Identity, after string, limit int) (Page, string, error) {
	f.note(ctx, p, "list")
	f.after, f.limit = after, limit
	if f.err != nil {
		return Page{}, "", f.err
	}
	return Page{Items: []Place{f.place()}, NextAfter: placeID}, strings.Repeat("b", 64), nil
}

func signedIn(*http.Request) access.Identity { return person{"A", time.Now().Add(time.Hour)} }

type exchange struct{ method, path, match, body string }

// itemExchanges is every ID-addressed operation, valid in every other respect.
func itemExchanges(id string) []exchange {
	match := `"place:` + id + `:3"`
	return []exchange{
		{"GET", base + "/" + id, "", ""},
		{"PUT", base + "/" + id, match, goodBody},
		{"POST", base + "/" + id + "/archive", match, "{}"},
		{"POST", base + "/" + id + "/restore", match, "{}"},
	}
}
func collectionExchanges() []exchange {
	return []exchange{{"GET", base, "", ""}, {"POST", base, "", goodBody}}
}
func (x exchange) request() *http.Request {
	r := httptest.NewRequest(x.method, x.path, strings.NewReader(x.body))
	if x.method == "GET" {
		r = httptest.NewRequest(x.method, x.path, nil)
		return r
	}
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("Idempotency-Key", "saved-place-fixture-01")
	if x.match != "" {
		r.Header.Set("If-Match", x.match)
	}
	return r
}
func serve(h http.Handler, r *http.Request) *httptest.ResponseRecorder {
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	return w
}
func code(t *testing.T, w *httptest.ResponseRecorder) string {
	t.Helper()
	var body struct {
		Error struct {
			Code string `json:"code"`
		} `json:"error"`
	}
	if json.Unmarshal(w.Body.Bytes(), &body) != nil {
		t.Fatalf("not an error envelope: %d %s", w.Code, w.Body)
	}
	return body.Error.Code
}
func private(t *testing.T, w *httptest.ResponseRecorder) {
	t.Helper()
	h := w.Header()
	vary := strings.Join(h.Values("Vary"), ", ")
	if h.Get("Cache-Control") != "private, no-store" || !strings.Contains(vary, "Cookie") || !strings.Contains(vary, "Authorization") ||
		h.Get("X-Content-Type-Options") != "nosniff" || h.Get("Content-Type") != "application/json" {
		t.Fatalf("answer is not private: %d %v", w.Code, h)
	}
}

func TestSuccessfulExchanges(t *testing.T) {
	repo := &fakeRepo{}
	h := Handler(repo, signedIn)
	want := []string{"read " + placeID, "replace " + placeID, "archive " + placeID, "restore " + placeID, "list", "create"}
	for i, x := range append(itemExchanges(placeID), collectionExchanges()...) {
		r := x.request()
		// Nothing a browser sends chooses the actor.
		r.Header.Set("X-User-Id", "B")
		r.Header.Set("X-User-Role", "publisher")
		w := serve(h, r)
		private(t, w)
		if w.Code != 200 || len(repo.calls) != i+1 || repo.calls[i] != want[i] || repo.who[i] != "A" || !repo.bound {
			t.Fatal(x, w.Code, w.Body, repo.calls, repo.who, repo.bound)
		}
		if x.match != "" && repo.rev != 3 || x.method != "GET" && repo.key != "saved-place-fixture-01" {
			t.Fatal(x, repo.rev, repo.key)
		}
		if x.body == goodBody && repo.in != (Input{"Grandmother's flat", "home", "osm:node:101", [2]float64{77.594612, 12.971623}}) {
			t.Fatal(repo.in)
		}
		if x.method != "GET" {
			var receipt access.Receipt
			if json.Unmarshal(w.Body.Bytes(), &receipt) != nil || receipt.ResourceID != placeID || receipt.Revision < 1 {
				t.Fatal(x, w.Body)
			}
		}
	}
	w := serve(h, itemExchanges(placeID)[0].request())
	if w.Header().Get("ETag") != `"place:`+placeID+`:7"` || w.Header().Get("X-Maps-Cache-Key") != strings.Repeat("a", 64) {
		t.Fatal(w.Header())
	}
	if w = serve(h, collectionExchanges()[0].request()); w.Header().Get("X-Maps-Cache-Key") != strings.Repeat("b", 64) || w.Header().Get("ETag") != "" || repo.limit != MaxPage || repo.after != "" {
		t.Fatal(w.Header(), repo.limit)
	}
	if w = serve(h, httptest.NewRequest("GET", base+"?after="+otherID+"&limit=2", nil)); w.Code != 200 || repo.after != otherID || repo.limit != 2 {
		t.Fatal(w.Code, repo.after, repo.limit)
	}
	// A conditional read is answered in full: authority is rechecked, nothing is 304.
	r := itemExchanges(placeID)[0].request()
	r.Header.Set("If-None-Match", `"place:`+placeID+`:7"`)
	if w = serve(h, r); w.Code != 200 {
		t.Fatal(w.Code)
	}
}

// Every cause of lost authority on an ID gives the bytes an unknown ID gives.
func TestLostAuthorityOnAnIDIsUnknown(t *testing.T) {
	repo := &fakeRepo{}
	h := Handler(repo, signedIn)
	for i := range itemExchanges(placeID) {
		repo.err = access.ErrNotFound
		unknown := serve(h, itemExchanges(otherID)[i].request())
		private(t, unknown)
		if unknown.Code != 404 || code(t, unknown) != "NOT_FOUND" {
			t.Fatal(unknown.Code, unknown.Body)
		}
		for _, cause := range []error{access.ErrNotFound, access.ErrDenied} {
			repo.err = cause
			got := serve(h, itemExchanges(placeID)[i].request())
			if got.Code != unknown.Code || got.Body.String() != unknown.Body.String() || !reflect.DeepEqual(got.Header(), unknown.Header()) {
				t.Fatal(itemExchanges(placeID)[i], cause, got.Code, got.Body, got.Header())
			}
		}
	}
	repo.err = access.ErrDenied
	for _, x := range collectionExchanges() {
		w := serve(h, x.request())
		private(t, w)
		if w.Code != 403 || code(t, w) != "DENIED" {
			t.Fatal(x, w.Code, w.Body)
		}
	}
}

// No session, an ended one and one without a subject are refused before the
// repository, with one answer for every ID.
func TestSessionIsRequiredBeforeAnyLookup(t *testing.T) {
	for name, resolve := range map[string]func(*http.Request) access.Identity{
		"none": func(*http.Request) access.Identity { return nil }, "unwired": nil,
		"ended":     func(*http.Request) access.Identity { return person{"A", time.Now().Add(-time.Second)} },
		"anonymous": func(*http.Request) access.Identity { return person{"", time.Now().Add(time.Hour)} },
	} {
		repo := &fakeRepo{}
		h := Handler(repo, resolve)
		for i := range itemExchanges(placeID) {
			a, b := serve(h, itemExchanges(placeID)[i].request()), serve(h, itemExchanges(otherID)[i].request())
			private(t, a)
			if a.Code != 401 || code(t, a) != "AUTHENTICATION_REQUIRED" || a.Body.String() != b.Body.String() || !reflect.DeepEqual(a.Header(), b.Header()) {
				t.Fatal(name, a.Code, a.Body)
			}
		}
		for _, x := range collectionExchanges() {
			if w := serve(h, x.request()); w.Code != 401 {
				t.Fatal(name, x, w.Code)
			}
		}
		if len(repo.calls) != 0 {
			t.Fatal(name, repo.calls)
		}
	}
}

func TestErrorsAreFiniteAndCarryNoPrivateValue(t *testing.T) {
	repo := &fakeRepo{}
	h := Handler(repo, signedIn)
	for _, tc := range []struct {
		err    error
		status int
		code   string
	}{
		{ErrInput, 400, "MALFORMED_REQUEST"},
		{ErrKindTaken, 409, "PLACE_KIND_TAKEN"},
		{ErrLimit, 409, "PLACE_LIMIT"},
		{ErrActive, 409, "PLACE_ACTIVE"},
		{access.ErrIdempotencyConflict, 409, "IDEMPOTENCY_CONFLICT"},
		{access.ErrStale, 412, "STALE_REVISION"},
		{access.ErrPreconditionRequired, 428, "PRECONDITION_REQUIRED"},
		{access.ErrUnauthenticated, 401, "AUTHENTICATION_REQUIRED"},
		{access.ErrUnavailable, 503, "PLACES_UNAVAILABLE"},
		{errors.New("Grandmother's flat 77.594612"), 503, "PLACES_UNAVAILABLE"},
	} {
		repo.err = tc.err
		w := serve(h, itemExchanges(placeID)[1].request())
		private(t, w)
		if w.Code != tc.status || code(t, w) != tc.code {
			t.Fatal(tc.err, w.Code, w.Body)
		}
		if strings.Contains(w.Body.String(), "Grandmother") || strings.Contains(w.Body.String(), "77.59") || strings.Contains(w.Body.String(), placeID) {
			t.Fatal("private value in an error", w.Body)
		}
	}
}

func TestMalformedRequestsNeverReachTheRepository(t *testing.T) {
	repo := &fakeRepo{}
	h := Handler(repo, signedIn)
	put := func(change func(*http.Request)) *http.Request {
		r := itemExchanges(placeID)[1].request()
		change(r)
		return r
	}
	body := func(raw string) *http.Request {
		return exchange{"POST", base, "", raw}.request()
	}
	point := func(raw string) *http.Request {
		return body(`{"label":"x","kind":"starred","point":` + raw + `}`)
	}
	label := func(value string) *http.Request {
		raw, _ := json.Marshal(value)
		return body(`{"label":` + string(raw) + `,"kind":"starred","point":[1,2]}`)
	}
	ref := func(value string) *http.Request {
		return body(`{"label":"x","kind":"starred","feature_ref":"` + value + `","point":[1,2]}`)
	}
	for name, tc := range map[string]struct {
		r      *http.Request
		status int
	}{
		"query on item":       {httptest.NewRequest("GET", base+"/"+placeID+"?role=admin", nil), 400},
		"unknown query":       {httptest.NewRequest("GET", base+"?owner=B", nil), 400},
		"repeated after":      {httptest.NewRequest("GET", base+"?after="+placeID+"&after="+otherID, nil), 400},
		"bad after":           {httptest.NewRequest("GET", base+"?after=1", nil), 400},
		"empty after":         {httptest.NewRequest("GET", base+"?after=", nil), 400},
		"limit 0":             {httptest.NewRequest("GET", base+"?limit=0", nil), 400},
		"limit 51":            {httptest.NewRequest("GET", base+"?limit=51", nil), 400},
		"limit 05":            {httptest.NewRequest("GET", base+"?limit=05", nil), 400},
		"id not a uuid":       {httptest.NewRequest("GET", base+"/7", nil), 404},
		"upper-case id":       {httptest.NewRequest("GET", base+"/"+strings.ToUpper("a0000000-0000-4000-8000-00000000000a"), nil), 404},
		"trailing slash":      {httptest.NewRequest("GET", base+"/", nil), 404},
		"unknown action":      {exchange{"POST", base + "/" + placeID + "/share", "", "{}"}.request(), 404},
		"nested":              {httptest.NewRequest("GET", base+"/"+placeID+"/archive/x", nil), 404},
		"other prefix":        {httptest.NewRequest("GET", base+"x", nil), 404},
		"escaped path":        {httptest.NewRequest("GET", base+"/%31"+placeID[1:], nil), 404},
		"delete":              {httptest.NewRequest("DELETE", base+"/"+placeID, nil), 405},
		"get archive":         {httptest.NewRequest("GET", base+"/"+placeID+"/archive", nil), 405},
		"put collection":      {httptest.NewRequest("PUT", base, nil), 405},
		"no media type":       {put(func(r *http.Request) { r.Header.Del("Content-Type") }), 415},
		"no key":              {put(func(r *http.Request) { r.Header.Del("Idempotency-Key") }), 400},
		"short key":           {put(func(r *http.Request) { r.Header.Set("Idempotency-Key", "short") }), 400},
		"two keys":            {put(func(r *http.Request) { r.Header.Add("Idempotency-Key", "saved-place-fixture-02") }), 400},
		"no precondition":     {put(func(r *http.Request) { r.Header.Del("If-Match") }), 428},
		"wildcard":            {put(func(r *http.Request) { r.Header.Set("If-Match", "*") }), 400},
		"weak":                {put(func(r *http.Request) { r.Header.Set("If-Match", `W/"place:`+placeID+`:3"`) }), 400},
		"other place's tag":   {put(func(r *http.Request) { r.Header.Set("If-Match", `"place:`+otherID+`:3"`) }), 400},
		"padded revision":     {put(func(r *http.Request) { r.Header.Set("If-Match", `"place:`+placeID+`:03"`) }), 400},
		"revision 0":          {put(func(r *http.Request) { r.Header.Set("If-Match", `"place:`+placeID+`:0"`) }), 400},
		"two tags":            {put(func(r *http.Request) { r.Header.Add("If-Match", `"place:`+placeID+`:4"`) }), 400},
		"archive with a body": {exchange{"POST", base + "/" + placeID + "/archive", `"place:` + placeID + `:3"`, `{"reason":"x"}`}.request(), 400},
		"not json":            {body(`home`), 400},
		"owner in body":       {body(`{"label":"x","kind":"home","point":[1,2],"owner":"B"}`), 400},
		"duplicate field":     {body(`{"label":"x","label":"y","kind":"home","point":[1,2]}`), 400},
		"no label":            {body(`{"kind":"home","point":[1,2]}`), 400},
		"no point":            {body(`{"label":"x","kind":"home"}`), 400},
		"null point":          {point(`null`), 400},
		"one number":          {point(`[1]`), 400},
		"three numbers":       {point(`[1,2,3]`), 400},
		"null latitude":       {point(`[1,null]`), 400},
		"longitude 181":       {point(`[181,2]`), 400},
		"latitude 91":         {point(`[1,91]`), 400},
		"unknown kind":        {body(`{"label":"x","kind":"school","point":[1,2]}`), 400},
		"blank label":         {label(" \u00a0"), 400},
		"control character":   {label("a\nb"), 400},
		"invalid UTF-8":       {body("{\"label\":\"\xff\",\"kind\":\"starred\",\"point\":[1,2]}"), 400},
		"65 bytes":            {label(strings.Repeat("ಬ", 21) + "ab"), 400},
		"ref without type":    {ref("osm:101"), 400},
		"ref zero":            {ref("osm:node:0"), 400},
		"ref of another kind": {ref("gers:node:1"), 400},
		"empty ref":           {ref(""), 400},
		"body over the limit": {body(`{"label":"` + strings.Repeat("x", 70000) + `"}`), 413},
	} {
		w := serve(h, tc.r)
		private(t, w)
		if w.Code != tc.status || len(repo.calls) != 0 {
			t.Errorf("%s: status %d, want %d; repository calls %v; %s", name, w.Code, tc.status, repo.calls, w.Body)
			repo.calls = nil
		}
	}
	// The bounds themselves are accepted.
	for name, r := range map[string]*http.Request{"64 bytes": label(strings.Repeat("ಬ", 21) + "a"), "corner": point(`[-180,90]`), "zero": point(`[0,0]`), "largest ref": ref("osm:relation:9223372036854775807")} {
		if w := serve(h, r); w.Code != 200 {
			t.Error(name, w.Code, w.Body)
		}
	}
}
