//go:build integration

package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strconv"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/routeinspection"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/savedroutes"
)

type savedSelectionActor struct{ subject string }

func (p savedSelectionActor) Authority() (string, string, bool, time.Time) {
	return "urn:owned-live-selection", p.subject, true, time.Now().Add(time.Hour)
}

type savedEditCommand struct{ Path, Key, ETag, Body string }
type savedHistory struct {
	Revision, PathRevision int64
	PathJSON, Notes        string
}
type savedSelectionSeed struct {
	PathRevision, PathCount, AnnotationCount int64
	Commands                                 []savedEditCommand
	History                                  []savedHistory
	ID, Name, Key                            string
	Reference                                savedroutes.SelectionReference
	PathJSON                                 string
	SHA256                                   string
	Revision                                 int64
}

type liveSavedFixture struct {
	store    savedroutes.Store
	pool     *pgxpool.Pool
	staged   *savedroutes.Selections
	actor    savedSelectionActor
	mu       sync.Mutex
	seeds    map[string]savedSelectionSeed
	commands map[string][]savedEditCommand
}

func newLiveSavedFixture(t *testing.T, ctx context.Context, admin *pgx.Conn) *liveSavedFixture {
	t.Helper()
	raw, err := os.ReadFile("/secrets/routing_dsn")
	if err != nil {
		t.Fatal(err)
	}
	cfg, err := pgxpool.ParseConfig(strings.TrimSpace(string(raw)))
	if err != nil {
		t.Fatal("routing config")
	}
	var sql string
	if err = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.ConnConfig.User, cfg.ConnConfig.Password).Scan(&sql); err != nil {
		t.Fatal(err)
	}
	if _, err = admin.Exec(ctx, sql); err != nil {
		t.Fatal(err)
	}
	if _, err = admin.Exec(ctx, `GRANT maps_routing TO `+pgx.Identifier{cfg.ConnConfig.User}.Sanitize()); err != nil {
		t.Fatal(err)
	}
	if _, err = admin.Exec(ctx, `INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-live-selection','A','editor',true),('urn:owned-live-selection','B','editor',true)`); err != nil {
		t.Fatal(err)
	}
	cfg.MaxConns = 4
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	return &liveSavedFixture{store: savedroutes.NewStore(pool), pool: pool, staged: savedroutes.NewSelections(), actor: savedSelectionActor{"A"}, seeds: map[string]savedSelectionSeed{}, commands: map[string][]savedEditCommand{}}
}

func (f *liveSavedFixture) publish(_ context.Context, set DirectionSet, options routinggraph.ProfileOptions) SelectionPublication {
	token, _ := f.staged.Publish(set.Routes, options, savedroutes.Context{SetID: set.ID, ProfileGate: set.ProfileGate, Coverage: set.CoverageSnapshot, CoverageSource: set.CoverageSourceRelease})
	return SelectionPublication{Token: token}
}

func (f *liveSavedFixture) handler() http.Handler {
	h := savedroutes.Handler(f.store, f.staged, func(*http.Request) access.Identity { return f.actor })
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		// Capture exact committed browser commands before deliberately dropping a
		// fixture reply. No command supplies its actor or native path geometry.
		body, err := io.ReadAll(io.LimitReader(r.Body, 400001))
		if err != nil {
			w.WriteHeader(400)
			return
		}
		r.Body.Close()
		r.Body = io.NopCloser(bytes.NewReader(body))
		recorder := httptest.NewRecorder()
		contextState := "absent"
		if strings.Contains(r.Header.Get("Cookie"), "maps_directions_private_canary=owned-cookie") {
			contextState = "present"
		}
		recorder.Header().Set("X-Owned-Private-Context", contextState)
		h.ServeHTTP(recorder, r)
		if r.Method == "POST" && r.URL.Path == "/api/v1/saved-routes" && recorder.Code == 200 {
			var input struct {
				Name      string                         `json:"name"`
				Reference savedroutes.SelectionReference `json:"selection"`
			}
			var receipt access.Receipt
			if json.Unmarshal(body, &input) == nil && json.Unmarshal(recorder.Body.Bytes(), &receipt) == nil {
				f.mu.Lock()
				f.seeds[receipt.ResourceID] = savedSelectionSeed{ID: receipt.ResourceID, Name: input.Name, Key: r.Header.Get("Idempotency-Key"), Reference: input.Reference}
				f.mu.Unlock()
			}
		}
		if r.Method == "POST" && strings.HasPrefix(r.URL.Path, "/api/v1/saved-routes/") && recorder.Code == 200 {
			var receipt access.Receipt
			if json.Unmarshal(recorder.Body.Bytes(), &receipt) == nil {
				f.mu.Lock()
				f.commands[receipt.ResourceID] = append(f.commands[receipt.ResourceID], savedEditCommand{r.URL.Path, r.Header.Get("Idempotency-Key"), r.Header.Get("If-Match"), string(body)})
				f.mu.Unlock()
			}
		}
		if r.Header.Get("X-Owned-Commit-Drop") == "yes" && recorder.Code == 200 {
			if hijack, ok := w.(http.Hijacker); ok {
				conn, _, e := hijack.Hijack()
				if e == nil {
					conn.Close()
					return
				}
			}
		}
		for k, vs := range recorder.Header() {
			for _, v := range vs {
				w.Header().Add(k, v)
			}
		}
		w.WriteHeader(recorder.Code)
		_, _ = w.Write(recorder.Body.Bytes())
	})
}

func (f *liveSavedFixture) capture(t *testing.T, ctx context.Context) {
	t.Helper()
	f.mu.Lock()
	defer f.mu.Unlock()
	rows := []savedSelectionSeed{}
	for _, seed := range f.seeds {
		v, e := f.store.Read(ctx, f.actor, seed.ID, 0)
		if e != nil {
			t.Fatal(e)
		}
		seed.PathJSON = string(v.Path.JSON())
		seed.SHA256 = v.Path.SHA256()
		seed.Revision = v.Revision
		seed.PathRevision = v.PathRevision
		seed.Commands = f.commands[seed.ID]
		if e = f.pool.QueryRow(ctx, `SELECT (SELECT count(*) FROM routing.path_revisions WHERE route_id=$1),(SELECT count(*) FROM routing.annotations WHERE route_id=$1)`, seed.ID).Scan(&seed.PathCount, &seed.AnnotationCount); e != nil {
			t.Fatal(e)
		}
		for revision := int64(1); revision <= v.Revision; revision++ {
			old, e := f.store.Read(ctx, f.actor, seed.ID, revision)
			if e != nil {
				t.Fatal(e)
			}
			notes, _ := json.Marshal(old.Annotations)
			seed.History = append(seed.History, savedHistory{revision, old.PathRevision, string(old.Path.JSON()), string(notes)})
		}
		rows = append(rows, seed)
	}
	if len(rows) < 2 {
		t.Fatal("missing native selected alternatives")
	}
	raw, _ := json.MarshalIndent(rows, "", "  ")
	if e := os.WriteFile("/results/saved-selection-seeds.json", raw, 0600); e != nil {
		t.Fatal(e)
	}
}

func (f *liveSavedFixture) verify(t *testing.T, ctx context.Context, set DirectionSet) {
	t.Helper()
	if len(set.Routes) < 2 || len(set.SaveSelection) != 64 {
		t.Fatal("missing staged native alternatives")
	}
	h := f.handler()
	call := func(method, path, body, key, etag string, want int) []byte {
		t.Helper()
		req := httptest.NewRequest(method, path, strings.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("Idempotency-Key", key)
		if etag != "" {
			req.Header.Set("If-Match", etag)
		}
		w := httptest.NewRecorder()
		h.ServeHTTP(w, req)
		if w.Code != want {
			t.Fatalf("saved HTTP %s %d want %d: %s", path, w.Code, want, w.Body.String())
		}
		return w.Body.Bytes()
	}
	var chosen access.Receipt
	for i, d := range set.Routes {
		ref := savedroutes.SelectionReference{Token: set.SaveSelection, SetID: set.ID, DirectionID: d.ID, Alternative: i, ComputedAt: d.ComputedAt}
		input, _ := json.Marshal(map[string]any{"name": "Live native choice", "selection": ref})
		key := "live-native-choice-000" + string(rune('0'+i))
		raw := call("POST", "/api/v1/saved-routes", string(input), key, "", 200)
		var receipt access.Receipt
		json.Unmarshal(raw, &receipt)
		if !bytes.Equal(raw, call("POST", "/api/v1/saved-routes", string(input), key, "", 200)) {
			t.Fatal("retry changed receipt")
		}
		v, e := f.store.Read(ctx, f.actor, receipt.ResourceID, 0)
		if e != nil {
			t.Fatal(e)
		}
		var document struct {
			Direction routinggraph.Direction `json:"direction"`
			Selection savedroutes.Context    `json:"selection"`
		}
		json.Unmarshal(v.Path.JSON(), &document)
		actual, _ := json.Marshal(document.Direction)
		expected, _ := json.Marshal(d)
		if !bytes.Equal(actual, expected) || document.Selection.Alternative != i {
			t.Fatal("live native selected path changed")
		}
		if i == 1 {
			chosen = receipt
		}
	}
	before, e := f.store.Read(ctx, f.actor, chosen.ResourceID, 0)
	if e != nil {
		t.Fatal(e)
	}
	etag := `"saved-route:` + chosen.ResourceID + `:1"`
	call("POST", "/api/v1/saved-routes/"+chosen.ResourceID+"/name", `{"name":"Name only edit"}`, "live-native-rename-001", "", 428)
	call("POST", "/api/v1/saved-routes/"+chosen.ResourceID+"/name", `{"name":"Name only edit"}`, "live-native-rename-001", etag, 200)
	call("POST", "/api/v1/saved-routes/"+chosen.ResourceID+"/name", `{"name":"Name only edit"}`, "live-native-rename-001", etag, 200)
	call("POST", "/api/v1/saved-routes/"+chosen.ResourceID+"/name", `{"name":"Stale edit"}`, "live-native-rename-002", etag, 412)
	after, e := f.store.Read(ctx, f.actor, chosen.ResourceID, 0)
	if e != nil || after.Revision != 2 || !bytes.Equal(after.Path.JSON(), before.Path.JSON()) {
		t.Fatal("name replaced path", e)
	}
	// Extend this existing live HTTP inventory: exact note scopes and fields,
	// immutable history, explicit replacement, strict faults and current ACL.
	route := chosen.ResourceID
	revision := int64(2)
	tag := func(n int64) string { return fmt.Sprintf(`"saved-route:%s:%d"`, route, n) }
	post := func(suffix string, body any, key string, want int) []byte {
		raw, _ := json.Marshal(body)
		out := call("POST", "/api/v1/saved-routes/"+route+suffix, string(raw), key, tag(revision), want)
		if want == 200 {
			var receipt access.Receipt
			json.Unmarshal(out, &receipt)
			revision = receipt.Revision
		}
		return out
	}
	note := func(id, kind, attrs string, extra map[string]any) map[string]any {
		scope := map[string]any{"kind": kind}
		for k, v := range extra {
			scope[k] = v
		}
		return map[string]any{"id": id, "path_revision": 1, "scope": scope, "record_json": `{"schema_version":1,"subject_kind":"saved_route","subject_id":"` + route + `","subject_revision":"1","attributes":` + attrs + `}`}
	}
	start := map[string]int{"leg": 0, "segment": 0, "fraction_ppm": 100000}
	end := map[string]int{"leg": 0, "segment": 0, "fraction_ppm": 800000}
	whole := note("", "whole_route", `{"note":"<script>inert</script>","exact":0.12345678901234567890123456789,"none":null,"flag":false}`, nil)
	post("/annotations", whole, "live-native-whole-001", 200)
	v, e := f.store.Read(ctx, f.actor, route, 0)
	if e != nil || len(v.Annotations) != 1 {
		t.Fatal("whole annotation", e)
	}
	wholeID := v.Annotations[0].ID
	point := note("", "point", `{"note":"point"}`, map[string]any{"start": start})
	post("/annotations", point, "live-native-point-001", 200)
	v, _ = f.store.Read(ctx, f.actor, route, 0)
	var pointID string
	for _, a := range v.Annotations {
		if a.Scope.Kind == "point" {
			pointID = a.ID
		}
	}
	post("/annotations", note("", "segment", `{"note":"segment"}`, map[string]any{"start": start, "end": end}), "live-native-segment-01", 200)
	whole["id"] = wholeID
	whole["record_json"] = strings.Replace(whole["record_json"].(string), "inert", "edited", 1)
	post("/annotations", whole, "live-native-note-edit-1", 200)
	post("/annotations/"+pointID+"/remove", map[string]any{}, "live-native-note-remove", 200)
	annotatedRevision := revision
	before, _ = f.store.Read(ctx, f.actor, route, 0)
	if len(before.Annotations) != 2 || !bytes.Equal(before.Path.JSON(), after.Path.JSON()) {
		t.Fatal("note edits changed path")
	}
	inspect, err := inspection.Handler(bytes.Repeat([]byte{58}, 32), func(*http.Request) access.Identity { return f.actor }, map[string]inspection.Reader{"saved-routes": routeinspection.Saved(f.store)})
	if err != nil {
		t.Fatal(err)
	}
	inspectPath := fmt.Sprintf("/api/v1/inspection/saved-routes/%s/1", route)
	checkInspection := func(h http.Handler, want int, notes int) {
		t.Helper()
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", inspectPath, nil))
		var page metadata.Enrichment
		if w.Code != want || want == 200 && (json.Unmarshal(w.Body.Bytes(), &page) != nil || len(page.Items) != notes) {
			t.Fatal("saved path inspection", w.Code, w.Body.String())
		}
	}
	checkInspection(inspect, 200, 2)
	deniedInspection, _ := inspection.Handler(bytes.Repeat([]byte{58}, 32), func(*http.Request) access.Identity { return savedSelectionActor{"B"} }, map[string]inspection.Reader{"saved-routes": routeinspection.Saved(f.store)})
	checkInspection(deniedInspection, 404, 0)
	second := map[string]any{"selection": savedroutes.SelectionReference{Token: set.SaveSelection, SetID: set.ID, DirectionID: set.Routes[0].ID, Alternative: 0, ComputedAt: set.Routes[0].ComputedAt}}
	raw, _ := json.Marshal(second)
	call("POST", "/api/v1/saved-routes/"+route+"/path", string(raw), "live-native-path-001", "", 428)
	call("POST", "/api/v1/saved-routes/"+route+"/path", `{"selection":{},"actor":"A"}`, "live-native-path-bad", tag(revision), 400)
	call("POST", "/api/v1/saved-routes/"+route+"/path", `{"selection":{"token":"`+set.SaveSelection+`","set_id":"`+set.ID+`","direction_id":"`+set.Routes[0].ID+`","computed_at_utc":"`+set.Routes[0].ComputedAt+`"}}`, "live-native-path-missing", tag(revision), 400)
	post("/path", second, "live-native-path-001", 200)
	call("POST", "/api/v1/saved-routes/"+route+"/path", string(raw), "live-native-path-stale", tag(annotatedRevision), 412)
	post("/annotations", whole, "live-native-note-old-path", 409)
	post("/annotations/"+wholeID+"/remove", map[string]any{}, "live-native-old-remove", 409)
	current, _ := f.store.Read(ctx, f.actor, route, 0)
	if len(current.Annotations) != 0 || current.PathRevision != revision || bytes.Equal(current.Path.JSON(), before.Path.JSON()) {
		t.Fatal("replacement inherited notes or wrong native path")
	}
	checkInspection(inspect, 404, 0)
	var historical map[string]any
	json.Unmarshal(call("GET", fmt.Sprintf("/api/v1/saved-routes/%s/revisions/%d", route, annotatedRevision), "", "", "", 200), &historical)
	if historical["path_json"] != string(before.Path.JSON()) || len(historical["annotations"].([]any)) != 2 {
		t.Fatal("history lost exact old path/notes")
	}
	// Identical recalculation is still a distinct path revision with no notes.
	post("/path", second, "live-native-identical-1", 200)
	current, _ = f.store.Read(ctx, f.actor, route, 0)
	if current.PathRevision != revision || len(current.Annotations) != 0 {
		t.Fatal("identical selection reused old path revision")
	}
	// A large but valid exact record uses the shared strict bounded envelope.
	large := note("", "whole_route", `{"note":"`+strings.Repeat("a", 5000)+`"}`, nil)
	large["path_revision"] = revision
	large["record_json"] = strings.Replace(large["record_json"].(string), `"subject_revision":"1"`, `"subject_revision":"`+strconv.FormatInt(revision, 10)+`"`, 1)
	post("/annotations", large, "live-native-large-note", 200)
	for _, bad := range []string{`{"id":"","path_revision":1,"scope":{"kind":"whole_route"},"record_json":"{}","record_json":"{}"}`, `{"id":"","path_revision":1,"scope":{"kind":"whole_route","unknown":true},"record_json":"{}"}`} {
		call("POST", "/api/v1/saved-routes/"+route+"/annotations", bad, "live-native-note-bad", tag(revision), 400)
	}

	for _, body := range []string{`{"name":"x","selection":{"token":"` + set.SaveSelection + `","set_id":"` + set.ID + `","direction_id":"` + set.Routes[0].ID + `"}}`, `{"name":"x","selection":{},"direction":{}}`, `{"name":"x","name":"y","selection":{}}`, `{"name":"x","selection":{"token":"` + strings.Repeat("a", 64) + `","set_id":"x","direction_id":"x","selected_alternative":0,"computed_at_utc":"2026-10-23T00:00:00Z"}}`} {
		want := 400
		if strings.Contains(body, strings.Repeat("a", 64)) {
			want = 409
		}
		call("POST", "/api/v1/saved-routes", body, "live-native-invalid-01", "", want)
	}
	denied := savedroutes.Handler(f.store, f.staged, func(*http.Request) access.Identity { return savedSelectionActor{"B"} })
	w := httptest.NewRecorder()
	denied.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/saved-routes/"+chosen.ResourceID, nil))
	if w.Code != 404 {
		t.Fatal("nonowner read")
	}
	for _, suffix := range []string{"/path", "/annotations", "/revisions/1"} {
		method := "POST"
		if strings.Contains(suffix, "revisions") {
			method = "GET"
		}
		req := httptest.NewRequest(method, "/api/v1/saved-routes/"+route+suffix, strings.NewReader(string(raw)))
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("If-Match", tag(revision))
		req.Header.Set("Idempotency-Key", "denied-live-native-01")
		if suffix == "/annotations" {
			body, _ := json.Marshal(large)
			req.Body = io.NopCloser(bytes.NewReader(body))
		}
		w = httptest.NewRecorder()
		denied.ServeHTTP(w, req)
		if w.Code != 404 {
			t.Fatal("nonowner edit/history", suffix, w.Code, w.Body.String())
		}
	}

}

// Extend the live inventory with separate subjects so its existing edit/remove
// journey and every historical snapshot remain independently exercised.
func (f *liveSavedFixture) verifyScope(t *testing.T, ctx context.Context, alternatives, partial, changed DirectionSet) {
	t.Helper()
	h := f.handler()
	call := func(path string, body any, key, etag string) access.Receipt {
		t.Helper()
		raw, _ := json.Marshal(body)
		r := httptest.NewRequest("POST", path, bytes.NewReader(raw))
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("Idempotency-Key", key)
		r.Header.Set("If-Match", etag)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		var out access.Receipt
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &out) != nil {
			t.Fatal("native subject scope HTTP", path, w.Code, w.Body.String())
		}
		return out
	}
	ref := func(set DirectionSet, i int) savedroutes.SelectionReference {
		return savedroutes.SelectionReference{Token: set.SaveSelection, SetID: set.ID, DirectionID: set.Routes[i].ID, Alternative: i, ComputedAt: set.Routes[i].ComputedAt}
	}
	create := func(set DirectionSet, i int, key string) access.Receipt {
		return call("/api/v1/saved-routes", map[string]any{"name": key, "selection": ref(set, i)}, key, "")
	}
	add := func(r access.Receipt, kind, key string, end bool) access.Receipt {
		scope := map[string]any{"kind": kind}
		if kind != "whole_route" {
			scope["start"] = savedroutes.Position{Leg: 0, Segment: 0, Fraction: 250000}
		}
		if end {
			scope["end"] = savedroutes.Position{Leg: 0, Segment: 0, Fraction: 750000}
		}
		body := map[string]any{"id": "", "path_revision": 1, "scope": scope, "record_json": fmt.Sprintf(`{"schema_version":1,"subject_kind":"saved_route","subject_id":%q,"subject_revision":"1","attributes":{"note":%q,"exact":0.123456789012345678901}}`, r.ResourceID, key)}
		return call("/api/v1/saved-routes/"+r.ResourceID+"/annotations", body, key, fmt.Sprintf(`"saved-route:%s:%d"`, r.ResourceID, r.Revision))
	}
	a := create(alternatives, 1, "native-scope-whole-A")
	b := create(alternatives, 0, "native-scope-other-B")
	c := create(partial, 0, "native-scope-partial-C")
	a = add(a, "whole_route", "native-scope-whole-note", false)
	read := func(id string, revision int64) savedroutes.Snapshot {
		t.Helper()
		v, err := f.store.Read(ctx, f.actor, id, revision)
		if err != nil {
			t.Fatal(err)
		}
		return v
	}
	av, bv, cv := read(a.ResourceID, 0), read(b.ResourceID, 0), read(c.ResourceID, 0)
	left, _ := json.Marshal(alternatives.Routes[0].Requested)
	right, _ := json.Marshal(alternatives.Routes[1].Requested)
	if !bytes.Equal(left, right) || bytes.Equal(av.Path.JSON(), bv.Path.JSON()) || len(av.Annotations) != 1 || len(bv.Annotations) != 0 || len(cv.Annotations) != 0 {
		t.Fatal("whole note crossed saved subject")
	}
	shared := false
	for _, walk := range alternatives.Routes[1].EdgeWalks {
		for _, edge := range walk {
			for _, short := range partial.Routes[0].EdgeWalks {
				for _, other := range short {
					shared = shared || edge.ID == other.ID && edge.Way == other.Way
				}
			}
		}
	}
	if !shared || partial.Routes[0].Distance >= alternatives.Routes[1].Distance {
		t.Fatal("incidental route is not a native shared-road subset")
	}
	p := create(alternatives, 1, "native-scope-path-notes")
	p = add(p, "point", "native-scope-point-note", false)
	p = add(p, "segment", "native-scope-segment-note", true)
	old := read(p.ResourceID, 0)
	oldNotes, _ := json.Marshal(old.Annotations)
	p = call("/api/v1/saved-routes/"+p.ResourceID+"/path", map[string]any{"selection": ref(changed, 0)}, "native-scope-changed-path", fmt.Sprintf(`"saved-route:%s:%d"`, p.ResourceID, p.Revision))
	current, historical := read(p.ResourceID, 0), read(p.ResourceID, old.Revision)
	historyNotes, _ := json.Marshal(historical.Annotations)
	if len(old.Annotations) != 2 || old.PathRevision != 1 || len(current.Annotations) != 0 || current.PathRevision != p.Revision || !bytes.Equal(historical.Path.JSON(), old.Path.JSON()) || !bytes.Equal(oldNotes, historyNotes) || bytes.Equal(current.Path.JSON(), old.Path.JSON()) {
		t.Fatal("point/segment silently relocated or history changed")
	}
	for _, n := range historical.Annotations {
		if n.Scope.Start == nil || n.Scope.Start.Fraction != 250000 || n.Scope.Kind == "segment" && (n.Scope.End == nil || n.Scope.End.Fraction != 750000) {
			t.Fatal("historical fractions changed")
		}
	}
	t.Log("Actual native alternatives/shared-edge subset retain subject-only whole notes; changed repeated stops+bicycle replacement preserves exact point/segment history, with all HTTP commands captured for database/process restart")
}

func TestNativeSavedSelectionRecovery(t *testing.T) {
	if os.Getenv("MAPS_DIRECTIONS_FIXTURE") != "owned-disposable" {
		t.Skip("owned directions fixture only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	dsn, e := os.ReadFile("/secrets/routing_dsn")
	if e != nil {
		t.Fatal(e)
	}
	pool, e := pgxpool.New(ctx, strings.TrimSpace(string(dsn)))
	if e != nil {
		t.Fatal("routing recovery")
	}
	defer pool.Close()
	verifyEnrichmentRecovery(t, ctx, pool)
	raw, e := os.ReadFile("/results/saved-selection-seeds.json")
	if e != nil {
		t.Fatal(e)
	}
	var seeds []savedSelectionSeed
	if json.Unmarshal(raw, &seeds) != nil || len(seeds) < 2 {
		t.Fatal("missing captured creations")
	}
	s := savedroutes.NewStore(pool)
	actor := savedSelectionActor{"A"}
	for _, seed := range seeds {
		receipt, e := s.CreateSelection(ctx, actor, seed.Key, seed.Name, seed.Reference, nil)
		if e != nil || receipt.ResourceID != seed.ID {
			t.Fatal("restart same-key recovery", e)
		}
		handler := savedroutes.Handler(s, nil, func(*http.Request) access.Identity { return actor })
		for _, cmd := range seed.Commands {
			req := httptest.NewRequest("POST", cmd.Path, strings.NewReader(cmd.Body))
			req.Header.Set("Content-Type", "application/json")
			req.Header.Set("If-Match", cmd.ETag)
			req.Header.Set("Idempotency-Key", cmd.Key)
			w := httptest.NewRecorder()
			handler.ServeHTTP(w, req)
			if w.Code != 200 {
				t.Fatal("restart edit replay", cmd.Path, w.Code, w.Body.String())
			}
		}
		for _, old := range seed.History {
			v, e := s.Read(ctx, actor, seed.ID, old.Revision)
			notes, _ := json.Marshal(v.Annotations)
			if e != nil || v.PathRevision != old.PathRevision || string(v.Path.JSON()) != old.PathJSON || string(notes) != old.Notes {
				t.Fatal("immutable history changed after restart", old.Revision, e)
			}
		}
		v, e := s.Read(ctx, actor, seed.ID, 0)
		if e != nil || v.Revision != seed.Revision || string(v.Path.JSON()) != seed.PathJSON || v.Path.SHA256() != seed.SHA256 || v.PathRevision != seed.PathRevision {
			t.Fatal("browser-created bytes changed after restart", e)
		}
		var count int
		if e = pool.QueryRow(ctx, `SELECT count(*) FROM routing.path_revisions WHERE route_id=$1`, seed.ID).Scan(&count); e != nil || int64(count) != seed.PathCount {
			t.Fatal("duplicate path", e)
		}
		var events, receipts, notes int64
		if e = pool.QueryRow(ctx, `SELECT (SELECT count(*) FROM routing.permission_events WHERE resource_id=$1),(SELECT count(*) FROM routing.mutation_receipts m JOIN routing.permission_events e ON e.id=m.event_id WHERE e.resource_id=$1),(SELECT count(*) FROM routing.annotations WHERE route_id=$1)`, seed.ID).Scan(&events, &receipts, &notes); e != nil || events != seed.Revision || receipts != seed.Revision || notes != seed.AnnotationCount {
			t.Fatal("duplicate event, receipt or annotation after restart/retry", events, receipts, notes, e)
		}
		wrongTime := seed.Reference
		wrongTime.ComputedAt = "2026-10-23T00:00:00Z"
		if _, err := s.CreateSelection(ctx, actor, seed.Key, seed.Name, wrongTime, nil); err != access.ErrIdempotencyConflict {
			t.Fatal("different calculation time after restart", err)
		}
		if _, e = s.CreateSelection(ctx, actor, seed.Key, seed.Name+" changed", seed.Reference, nil); e != access.ErrIdempotencyConflict {
			t.Fatal("changed retry body", e)
		}
	}
	t.Log("exact browser/native creations recovered after actual database and process restart:", len(seeds))
}
