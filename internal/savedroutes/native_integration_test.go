//go:build integration

package savedroutes

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/delivery"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/routinggraph"
)

type principal struct {
	subject string
	expires time.Time
}

func (p principal) Authority() (string, string, bool, time.Time) {
	return "urn:owned-saved-route", p.subject, true, p.expires
}
func dsn(t *testing.T, name string) string {
	t.Helper()
	b, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal("DSN missing")
	}
	return strings.TrimSpace(string(b))
}
func owned(t *testing.T) {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use make saved-routes-test")
	}
}
func record(t *testing.T, id string, revision int64, attrs string) metadata.Document {
	t.Helper()
	raw, _ := json.Marshal(map[string]any{"schema_version": 1, "subject_kind": "saved_route", "subject_id": id, "subject_revision": intString(revision), "attributes": json.RawMessage(attrs)})
	d, e := metadata.DecodeRecord(bytes.NewReader(raw))
	if e != nil {
		t.Fatal(e)
	}
	return d
}
func intString(v int64) string { b, _ := json.Marshal(v); return string(b) }

// The composed HTTP check below uses real least-privilege stores for both
// domains. Its tiny spatial label oracle needs no area geometry.
type searchFixtureArea struct{ delivery.Domain }

func (searchFixtureArea) Summary(_ context.Context, _ pgx.Tx, resource access.Resource, _ string) (json.RawMessage, error) {
	return delivery.SearchSummary(resource, "Spatial search control")
}

func TestNativeSavedRoutes(t *testing.T) {
	owned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 110*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal("connection")
	}
	defer admin.Close(context.Background())
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var s string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&s); e != nil {
			t.Fatal(e)
		}
		return s
	}
	if e := database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e := database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	for _, name := range []string{"routing", "spatial", "martin"} {
		c, e := pgx.ParseConfig(dsn(t, name))
		if e != nil {
			t.Fatal(e)
		}
		var sql string
		if e := admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password).Scan(&sql); e != nil {
			t.Fatal("provision")
		}
		exec(sql)
		exec(`GRANT maps_` + name + ` TO ` + pgx.Identifier{c.User}.Sanitize())
	}
	pc, e := pgxpool.ParseConfig(dsn(t, "routing"))
	if e != nil {
		t.Fatal(e)
	}
	pc.MaxConns = 4
	pool, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	s := NewStore(pool)
	a, b := principal{"A", time.Now().Add(time.Hour)}, principal{"B", time.Now().Add(time.Hour)}
	for _, p := range []principal{a, b} {
		exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-saved-route',$1,'editor',true)`, p.subject)
	}
	auth := access.NewRouting(pool)
	create := func(key string, path Path) access.Receipt {
		t.Helper()
		r, e := s.Create(ctx, a, key, "Chosen route", path)
		if e != nil {
			t.Fatal(e)
		}
		return r
	}
	read := func(id string, rev int64) Snapshot {
		t.Helper()
		x, e := s.Read(ctx, a, id, rev)
		if e != nil {
			t.Fatal(e)
		}
		return x
	}
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM routing.saved_routes)||'|'||(SELECT count(*) FROM routing.path_revisions)||'|'||(SELECT count(*) FROM routing.saved_route_revisions)||'|'||(SELECT count(*) FROM routing.annotations)||'|'||(SELECT count(*) FROM routing.permission_events)||'|'||(SELECT count(*) FROM routing.mutation_receipts)||'|'||(SELECT count(*) FROM routing.mutation_outbox)`)
	}
	t.Run("SharedNativeCalculationHandoffIsolationCapacityAndExpiry", func(t *testing.T) { sharedSelectionContract(t, ctx, admin, pool) })
	t.Run("ExactSelectedAlternativesAndPrivateAtomicIdentity", func(t *testing.T) {
		pa, pb := fixturePath(t, 0, 2), fixturePath(t, -.002, 2)
		ra, rb := create("saved-alternative-01", pa), create("saved-alternative-02", pb)
		if ra.ResourceID == rb.ResourceID || !bytes.Equal(read(ra.ResourceID, 0).Path.JSON(), pa.JSON()) || !bytes.Equal(read(rb.ResourceID, 0).Path.JSON(), pb.JSON()) {
			t.Fatal("path replaced")
		}
		if scalar(`SELECT owner_subject||'|'||visibility||'|'||publication FROM routing.resource_authorities WHERE id=$1`, ra.ResourceID) != "A|private|draft" {
			t.Fatal("private ownership")
		}
		if scalar(`SELECT count(*)::text FROM routing.permission_events e JOIN routing.mutation_outbox o ON o.event_id=e.id JOIN routing.mutation_receipts r ON r.event_id=e.id WHERE e.resource_id=$1`, ra.ResourceID) != "1" {
			t.Fatal("atomic event")
		}
	})
	t.Run("LostReceiptConcurrentRetryAndKeyScopes", func(t *testing.T) {
		path := fixturePath(t, 0, 2)
		first := create("saved-lost-response-01", path)
		before := counts()
		var wg sync.WaitGroup
		results := make(chan access.Receipt, 4)
		errs := make(chan error, 4)
		for range 4 {
			wg.Go(func() {
				r, e := s.Create(ctx, a, "saved-lost-response-01", "Chosen route", path)
				results <- r
				errs <- e
			})
		}
		wg.Wait()
		close(results)
		close(errs)
		for e := range errs {
			if e != nil {
				t.Fatal(e)
			}
		}
		for r := range results {
			if r != first {
				t.Fatal("identity changed")
			}
		}
		if counts() != before {
			t.Fatal("duplicate writes")
		}
		if _, e := s.Create(ctx, a, "saved-lost-response-01", "changed", path); !errors.Is(e, access.ErrIdempotencyConflict) {
			t.Fatal(e)
		}
		other, e := s.Create(ctx, b, "saved-lost-response-01", "Chosen route", path)
		if e != nil || other.ResourceID == first.ResourceID {
			t.Fatal("actor scope", e)
		}
		// Drop an actual TLS response after Rename commits, then revoke the
		// actor before either identical- or changed-body idempotency replay.
		wire := Handler(s, NewSelections(), func(*http.Request) access.Identity { return a })
		var drop atomic.Bool
		drop.Store(true)
		committedReplies := make(chan access.Receipt, 1)
		srv := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
			recorded := httptest.NewRecorder()
			wire.ServeHTTP(recorded, req)
			if recorded.Code == 200 && drop.CompareAndSwap(true, false) {
				var committed access.Receipt
				if json.Unmarshal(recorded.Body.Bytes(), &committed) != nil {
					t.Error("commit receipt")
				}
				committedReplies <- committed
				conn, _, err := w.(http.Hijacker).Hijack()
				if err != nil {
					t.Error(err)
					return
				}
				_ = conn.Close()
				return
			}
			for name, values := range recorded.Header() {
				for _, value := range values {
					w.Header().Add(name, value)
				}
			}
			w.WriteHeader(recorded.Code)
			_, _ = w.Write(recorded.Body.Bytes())
		}))
		defer srv.Close()
		client := srv.Client()
		client.Timeout = 3 * time.Second
		client.Transport.(*http.Transport).DisableKeepAlives = true
		call := func(body string) (*http.Response, error) {
			req, _ := http.NewRequestWithContext(ctx, "POST", srv.URL+"/api/v1/saved-routes/"+first.ResourceID+"/name", strings.NewReader(body))
			req.Header.Set("Content-Type", "application/json")
			req.Header.Set("If-Match", `"saved-route:`+first.ResourceID+`:1"`)
			req.Header.Set("Idempotency-Key", "lost-wire-revoked-rename-01")
			return client.Do(req)
		}
		response, err := call(`{"name":"Committed before lost response"}`)
		committed := <-committedReplies
		if err == nil || response != nil || committed.ResourceID != first.ResourceID || committed.Revision != 2 {
			t.Fatal("actual response loss not observed", err)
		}
		afterCommit := counts()
		defer exec(`UPDATE routing.actor_authorities SET active=true WHERE subject='A'`)
		exec(`UPDATE routing.actor_authorities SET active=false WHERE subject='A'`)
		for _, body := range []string{`{"name":"Committed before lost response"}`, `{"name":"Changed replay body"}`} {
			response, err = call(body)
			if err != nil {
				t.Fatal(err)
			}
			raw, _ := io.ReadAll(response.Body)
			response.Body.Close()
			if response.StatusCode != 404 || bytes.Contains(raw, []byte(first.ResourceID)) || counts() != afterCommit {
				t.Fatal("revoked replay leaked or mutated", response.StatusCode)
			}
		}
		exec(`UPDATE routing.actor_authorities SET active=true WHERE subject='A'`)
		response, err = call(`{"name":"Changed replay body"}`)
		if err != nil {
			t.Fatal(err)
		}
		response.Body.Close()
		if response.StatusCode != 409 || counts() != afterCommit {
			t.Fatal("authorized changed replay not conflict")
		}
		response, err = call(`{"name":"Committed before lost response"}`)
		if err != nil {
			t.Fatal(err)
		}
		var replay access.Receipt
		err = json.NewDecoder(response.Body).Decode(&replay)
		response.Body.Close()
		if err != nil || response.StatusCode != 200 || replay != committed || counts() != afterCommit {
			t.Fatal("durable replay duplicated committed write", err)
		}
		t.Log("actual TLS response dropped after commit; inactive same/changed replay404 without disclosure; restored changed replay409; identical receipt200; revision/audit/outbox counts unchanged")
	})
	checkSearch := func(t *testing.T, who access.Identity, id, query, label string) {
		t.Helper()
		found := false
		err := auth.PageWhere(ctx, who, "", 1, "r.kind='saved_route' AND r.id=$6", []any{id}, func(ctx context.Context, tx pgx.Tx, resources []access.Resource) error {
			for _, resource := range resources {
				raw, err := SearchSummary(ctx, tx, resource, query)
				if err != nil {
					return err
				}
				if raw != nil {
					var result struct{ ID, Kind, Label string }
					if json.Unmarshal(raw, &result) != nil || result.ID != id || result.Kind != "saved_route" || result.Label != label {
						t.Fatalf("unexpected bounded search projection: %s", raw)
					}
					found = true
				}
			}
			return nil
		})
		if err != nil || found != (label != "") {
			t.Fatalf("routing-role search found=%t want=%t error=%v", found, label != "", err)
		}
	}
	t.Run("WholePointSegmentAnnotationsAndMetadataOnlyEdits", func(t *testing.T) {
		path := fixturePath(t, 0, 2)
		r := create("saved-annotations-01", path)
		other := create("saved-annotations-02", fixturePath(t, -.002, 2))
		attrs := `{"exact":0.123456789012345,"null":null,"empty":"","notes":"ಬೆಂಗಳೂರು <script> inert","height":true}`
		pos, end := Position{0, 0, 250000}, Position{0, 1, 750000}
		scopes := []Scope{{Kind: "whole_route"}, {Kind: "point", Start: &pos}, {Kind: "segment", Start: &pos, End: &end}}
		for i, scope := range scopes {
			var e error
			r, e = s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-note-000000"+intString(int64(i)), r.Revision, 1, scope, record(t, r.ResourceID, 1, attrs))
			if e != nil {
				t.Fatal(e)
			}
		}
		x := read(r.ResourceID, 0)
		if len(x.Annotations) != 3 || !bytes.Equal(x.Path.JSON(), path.JSON()) || len(read(other.ResourceID, 0).Annotations) != 0 {
			t.Fatal("note leak or recalculation")
		}
		for _, note := range x.Annotations {
			if !bytes.Contains(note.Record, []byte(`0.123456789012345`)) {
				t.Fatal("decimal loss")
			}
		}
		r, e = s.Rename(ctx, a, r.ResourceID, "saved-name-only-001", r.Revision, "Updated label")
		if e != nil {
			t.Fatal(e)
		}
		note := read(r.ResourceID, 0).Annotations[0]
		r, e = s.PutAnnotation(ctx, a, r.ResourceID, note.ID, "saved-note-replace-01", r.Revision, 1, note.Scope, record(t, r.ResourceID, 1, `{"null":null,"new":false}`))
		if e != nil {
			t.Fatal(e)
		}
		if x := read(r.ResourceID, 0); x.PathRevision != 1 || !bytes.Equal(x.Path.JSON(), path.JSON()) || x.Name != "Updated label" || len(x.Annotations) != 3 {
			t.Fatal("metadata replaced path")
		}
		checkSearch(t, a, r.ResourceID, note.ID, "Updated label")
		checkSearch(t, a, r.ResourceID, "0.123456789012345", "Updated label")
		r, e = s.RemoveAnnotation(ctx, a, r.ResourceID, note.ID, "saved-note-remove-01", r.Revision)
		if e != nil || len(read(r.ResourceID, 0).Annotations) != 2 {
			t.Fatal("explicit remove", e)
		}
		checkSearch(t, a, r.ResourceID, note.ID, "")
		checkSearch(t, a, r.ResourceID, r.ResourceID, "Updated label")
		if len(read(r.ResourceID, 4).Annotations) != 3 {
			t.Fatal("history lost")
		}
	})
	t.Run("ChangedReversedAndIdenticalRecalculationNeverCarryNotes", func(t *testing.T) {
		path := fixturePath(t, 0, 2)
		r := create("saved-recalculate-01", path)
		pos := Position{0, 0, 250000}
		r, e = s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-old-path-note-1", r.Revision, 1, Scope{Kind: "point", Start: &pos}, record(t, r.ResourceID, 1, `{"note":"old path"}`))
		if e != nil {
			t.Fatal(e)
		}
		old := read(r.ResourceID, 0)
		checkSearch(t, a, r.ResourceID, "old path", old.Name)
		for i, next := range []Path{reversedPath(t), fixturePath(t, -.002, 2), fixturePath(t, 0, 5), graphChangedPath(t), path, path} {
			r, e = s.ReplacePath(ctx, a, r.ResourceID, "saved-new-path-000"+intString(int64(i)), r.Revision, next)
			if e != nil {
				t.Fatal(e)
			}
			x := read(r.ResourceID, 0)
			if x.PathRevision != r.Revision || len(x.Annotations) != 0 {
				t.Fatal("silent carry-forward")
			}
		}
		checkSearch(t, a, r.ResourceID, "old path", "")
		if _, err := s.RemoveAnnotation(ctx, a, r.ResourceID, old.Annotations[0].ID, "saved-remove-old-path", r.Revision); !errors.Is(err, ErrPath) {
			t.Fatal("historical note removed through current path", err)
		}
		if x := read(r.ResourceID, old.Revision); x.PathRevision != 1 || len(x.Annotations) != 1 || !bytes.Equal(x.Path.JSON(), path.JSON()) {
			t.Fatal("old path lost")
		}
		if _, e = s.PutAnnotation(ctx, a, r.ResourceID, old.Annotations[0].ID, "saved-invalid-rebind-1", r.Revision, read(r.ResourceID, 0).PathRevision, Scope{Kind: "point", Start: &pos}, record(t, r.ResourceID, read(r.ResourceID, 0).PathRevision, `{}`)); !errors.Is(e, ErrPath) {
			t.Fatal("old ID relocated", e)
		}
	})
	t.Run("CurrentAuthorityGrantRevocationAndRetry", func(t *testing.T) {
		r := create("saved-authority-0001", fixturePath(t, 0, 2))
		before := counts()
		if _, e := s.Read(ctx, b, r.ResourceID, 0); !errors.Is(e, access.ErrNotFound) {
			t.Fatal(e)
		}
		if _, e := s.Read(ctx, nil, r.ResourceID, 0); !errors.Is(e, access.ErrNotFound) {
			t.Fatal(e)
		}
		if e := auth.Grant(ctx, a, r.ResourceID, r.Revision, "urn:owned-saved-route", "B", []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
		checkSearch(t, b, r.ResourceID, r.ResourceID, "Chosen route")
		checkSearch(t, nil, r.ResourceID, r.ResourceID, "")
		written, e := s.Rename(ctx, b, r.ResourceID, "saved-grantee-write-1", r.Revision, "B edit")
		if e != nil {
			t.Fatal(e)
		}
		if e := auth.Revoke(ctx, a, r.ResourceID, written.Revision, "urn:owned-saved-route", "B"); e != nil {
			t.Fatal(e)
		}
		checkSearch(t, b, r.ResourceID, r.ResourceID, "")
		if _, e := s.Rename(ctx, b, r.ResourceID, "saved-grantee-write-1", r.Revision, "B edit"); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("replay after revoke", e)
		}
		if _, e := s.Read(ctx, b, r.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("history after revoke", e)
		}
		exec(`UPDATE routing.actor_authorities SET active=false WHERE subject='A'`)
		if _, e := s.Create(ctx, a, "saved-authority-0001", "Chosen route", fixturePath(t, 0, 2)); !errors.Is(e, access.ErrDenied) {
			t.Fatal("inactive replay", e)
		}
		exec(`UPDATE routing.actor_authorities SET active=true WHERE subject='A'`)
		if before == counts() {
			t.Fatal("fixture did not exercise mutations")
		}
	})
	t.Run("ComposedSearchUsesSeparateRolesAndActorBoundContinuation", func(t *testing.T) {
		spatialPool, err := pgxpool.New(ctx, dsn(t, "spatial"))
		if err != nil {
			t.Fatal(err)
		}
		defer spatialPool.Close()
		spatial := access.Store{DB: spatialPool}
		issuer, subject, _, _ := a.Authority()
		exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'editor',true)`, issuer, subject)
		const areaID = "50505050-5555-4555-8555-555555555555"
		if err := spatial.Create(ctx, a, areaID, "area", nil); err != nil {
			t.Fatal(err)
		}
		route := create("saved-search-http-001", fixturePath(t, 0, 2))
		var actor access.Identity = a
		handler, err := delivery.New(spatial, searchFixtureArea{}, func(*http.Request) (access.Identity, error) { return actor, nil }, "https://owned.test")
		if err != nil {
			t.Fatal(err)
		}
		handler.RoutingSearch = &delivery.RoutingSearch{Store: auth, SavedRoute: SearchSummary}
		type result struct {
			Items []struct{ ID, Kind, Label string }
			Next  string `json:"next_cursor"`
		}
		search := func(who access.Identity, q url.Values, status int) result {
			t.Helper()
			actor = who
			out := httptest.NewRecorder()
			handler.ServeHTTP(out, httptest.NewRequest("GET", "/api/v1/search/resources?"+q.Encode(), nil))
			if out.Code != status || out.Header().Get("Cache-Control") != "private, no-store" || out.Header().Get("ETag") != "" {
				t.Fatal("search transport policy", out.Code, out.Header())
			}
			var page result
			if status == 200 && json.Unmarshal(out.Body.Bytes(), &page) != nil {
				t.Fatal("invalid search result")
			}
			return page
		}
		query := url.Values{"limit": {"1"}}
		first := search(a, query, 200)
		if len(first.Items) != 1 || first.Items[0].ID != areaID || first.Items[0].Kind != "area" || first.Next == "" {
			t.Fatal("spatial search page or continuation")
		}
		query.Set("cursor", first.Next)
		next := search(a, query, 200)
		if len(next.Items) != 1 || next.Items[0].Kind != "saved_route" || next.Next == "" {
			t.Fatal("routing continuation failed under its own credential")
		}
		search(b, query, 400)
		search(nil, query, 400)
		query = url.Values{"kind": {"saved_route"}, "q": {route.ResourceID}, "limit": {"1"}}
		owner := search(a, query, 200)
		if len(owner.Items) != 1 || owner.Items[0].ID != route.ResourceID || owner.Items[0].Label != "Chosen route" || owner.Next == "" {
			t.Fatal("direct ID search identity or label")
		}
		for _, who := range []access.Identity{b, nil} {
			if page := search(who, query, 200); len(page.Items) != 0 || page.Next != "" {
				t.Fatal("hidden route changed search output")
			}
		}
		query.Set("kind", "area")
		query.Set("cursor", owner.Next)
		search(a, query, 400)
	})
	t.Run("EnrichmentChecksCurrentGrantAfterPinnedGeometry", func(t *testing.T) {
		r := create("enrichment-saved-01", fixturePath(t, 0, 2))
		r, e := s.PutAnnotation(ctx, a, r.ResourceID, "", "enrichment-note-01", r.Revision, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{"closed":true,"private":"shared-note"}`))
		if e != nil {
			t.Fatal(e)
		}
		if e := auth.Grant(ctx, a, r.ResourceID, r.Revision, "urn:owned-saved-route", "B", []string{"read"}); e != nil {
			t.Fatal(e)
		}
		geometry, e := s.Read(ctx, b, r.ResourceID, 0)
		if e != nil {
			t.Fatal(e)
		}
		v, e := s.Enrich(ctx, b, r.ResourceID, 1, time.Now(), "")
		if e != nil || len(v.Items) != 1 || !bytes.Contains([]byte(v.Items[0].DocumentJSON), []byte("shared-note")) {
			t.Fatal("allowed enrichment", e)
		}
		if e := auth.Revoke(ctx, a, r.ResourceID, r.Revision, "urn:owned-saved-route", "B"); e != nil {
			t.Fatal(e)
		}
		if _, e = s.Enrich(ctx, b, r.ResourceID, geometry.PathRevision, time.Now(), ""); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("pinned geometry retained revoked note", e)
		}
		if _, e = s.Enrich(ctx, nil, r.ResourceID, 1, time.Now(), ""); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("public private note", e)
		}
		if _, e = s.Enrich(ctx, a, r.ResourceID, 2, time.Now(), ""); !errors.Is(e, ErrPath) {
			t.Fatal("cross path", e)
		}
		after := read(r.ResourceID, 0)
		if !bytes.Equal(geometry.Path.JSON(), after.Path.JSON()) {
			t.Fatal("descriptive policy changed path")
		}
	})
	t.Run("RequiredPreconditionsConcurrentEditsAndHistory", func(t *testing.T) {
		r := create("saved-concurrency-01", fixturePath(t, 0, 2))
		before := counts()
		if _, e := s.Rename(ctx, a, r.ResourceID, "saved-missing-precond", 0, "x"); !errors.Is(e, access.ErrPreconditionRequired) {
			t.Fatal(e)
		}
		if _, e := s.Rename(ctx, a, r.ResourceID, "saved-stale-precond-1", 2, "x"); !errors.Is(e, access.ErrStale) {
			t.Fatal(e)
		}
		if counts() != before {
			t.Fatal("precondition effects")
		}
		start := make(chan struct{})
		errs := make(chan error, 2)
		var wg sync.WaitGroup
		for _, key := range []string{"saved-concurrent-A01", "saved-concurrent-B01"} {
			wg.Go(func() { <-start; _, e := s.Rename(ctx, a, r.ResourceID, key, 1, key); errs <- e })
		}
		close(start)
		wg.Wait()
		close(errs)
		success, stale := 0, 0
		for e := range errs {
			if e == nil {
				success++
			} else if errors.Is(e, access.ErrStale) {
				stale++
			} else {
				t.Fatal(e)
			}
		}
		if success != 1 || stale != 1 || read(r.ResourceID, 1).Name != "Chosen route" {
			t.Fatal("concurrent result")
		}
	})
	t.Run("ArchiveRestoreRevokedVisibilityAndIndependentRoadIdentity", func(t *testing.T) {
		r := create("saved-archive-00001", fixturePath(t, 0, 2))
		road := "00000000-0000-4000-8000-000000000900"
		exec(`INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES($1,'road','urn:owned-saved-route','A')`, road)
		exec(`INSERT INTO routing.road_assets(id,label) VALUES($1,'Independent shared road')`, road)
		if e := auth.Grant(ctx, a, r.ResourceID, 1, "urn:owned-saved-route", "B", []string{"read"}); e != nil {
			t.Fatal(e)
		}
		r, e = s.Archive(ctx, a, r.ResourceID, "saved-archive-do-01", 1, true)
		if e != nil || read(r.ResourceID, 0).State != "archived" {
			t.Fatal(e)
		}
		if _, e = s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-archive-note-1", r.Revision, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{}`)); !errors.Is(e, ErrArchived) {
			t.Fatal(e)
		}
		if e := auth.Revoke(ctx, a, r.ResourceID, r.Revision, "urn:owned-saved-route", "B"); e != nil {
			t.Fatal(e)
		}
		r, e = s.Archive(ctx, a, r.ResourceID, "saved-restore-do-01", r.Revision, false)
		if e != nil || read(r.ResourceID, 0).State != "active" {
			t.Fatal(e)
		}
		if _, e = s.Read(ctx, b, r.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("restore restored sharing", e)
		}
		if scalar(`SELECT label FROM routing.road_assets WHERE id=$1`, road) != "Independent shared road" {
			t.Fatal("road deleted")
		}
	})
	t.Run("RollbackCancellationAndOutboxRecovery", func(t *testing.T) {
		r := create("saved-rollback-0001", fixturePath(t, 0, 2))
		before := counts()
		exec(`CREATE FUNCTION routing.fail_saved_test() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'owned injection'; END $$; CREATE TRIGGER fail_saved_test BEFORE INSERT ON routing.annotations FOR EACH ROW EXECUTE FUNCTION routing.fail_saved_test()`)
		if _, e := s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-sql-failure-01", 1, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{}`)); e == nil {
			t.Fatal("failure accepted")
		}
		exec(`DROP TRIGGER fail_saved_test ON routing.annotations; DROP FUNCTION routing.fail_saved_test()`)
		if counts() != before || read(r.ResourceID, 0).Revision != 1 {
			t.Fatal("failed transaction effects")
		}
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e := lock.Exec(ctx, `SELECT FROM routing.resource_authorities WHERE id=$1 FOR UPDATE`, r.ResourceID); e != nil {
			t.Fatal(e)
		}
		cancelCtx, stop := context.WithTimeout(ctx, 100*time.Millisecond)
		_, e = s.Rename(cancelCtx, a, r.ResourceID, "saved-cancel-lock-01", 1, "cancelled")
		stop()
		_ = lock.Rollback(ctx)
		if e == nil || counts() != before {
			t.Fatal("cancelled write persisted", e)
		}
		r, e = s.Rename(ctx, a, r.ResourceID, "saved-cancel-lock-01", 1, "cancelled")
		if e != nil {
			t.Fatal(e)
		}
		if _, e := pool.Exec(ctx, `UPDATE routing.mutation_outbox SET attempts=attempts+1 WHERE event_id=$1`, r.EventID); e != nil {
			t.Fatal(e)
		}
		before = counts()
		again, e := s.Rename(ctx, a, r.ResourceID, "saved-cancel-lock-01", 1, "cancelled")
		if e != nil || again != r || counts() != before {
			t.Fatal("outbox retry", e)
		}
	})
	t.Run("ImmutableSQLHeadAndCrossDomainIsolation", func(t *testing.T) {
		r := create("saved-sql-isolation1", fixturePath(t, 0, 2))
		for _, sql := range []string{`UPDATE routing.path_revisions SET graph_release='wrong'`, `DELETE FROM routing.saved_routes`, `UPDATE routing.annotations SET revision=999`, `UPDATE routing.saved_route_revisions SET name='wrong'`, `SELECT * FROM spatial.metadata_objects`, `UPDATE routing.actor_authorities SET approved=true`} {
			if _, e := pool.Exec(ctx, sql); e == nil {
				t.Fatal("SQL privilege escaped", sql)
			}
		}
		if _, e := pool.Exec(ctx, `UPDATE routing.resource_authorities SET visibility='public',publication='published' WHERE id=$1`, r.ResourceID); e == nil {
			t.Fatal("publication bypass")
		}
		if _, e := pool.Exec(ctx, `UPDATE routing.saved_routes SET current_revision=99 WHERE id=$1`, r.ResourceID); e == nil {
			t.Fatal("head bypass")
		}
		for _, role := range []string{"spatial", "martin"} {
			c, e := pgx.Connect(ctx, dsn(t, role))
			if e != nil {
				t.Fatal(e)
			}
			_, e = c.Exec(ctx, `SELECT * FROM routing.path_revisions`)
			_ = c.Close(ctx)
			if e == nil {
				t.Fatal("domain data leak")
			}
		}
	})
	t.Run("AnnotationLimitAndInvalidBindingRollback", func(t *testing.T) {
		r := create("saved-limit-route-01", fixturePath(t, 0, 2))
		for i := 0; i < MaxAnnotations; i++ {
			var e error
			r, e = s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-limit-note-000"+intString(int64(i)), r.Revision, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{}`))
			if e != nil {
				t.Fatal(i, e)
			}
			if i == 98 || i == 99 {
				if len(read(r.ResourceID, 0).Annotations) != i+1 {
					t.Fatal("inclusive note boundary")
				}
			}
		}
		before := counts()
		if _, e := s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-limit-note-over", r.Revision, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{}`)); !errors.Is(e, ErrComplex) {
			t.Fatal(e)
		}
		if counts() != before {
			t.Fatal("over-limit effects")
		}
		fresh := create("saved-invalid-route1", fixturePath(t, 0, 2))
		before = counts()
		pos := Position{0, 0, -1}
		if _, e := s.PutAnnotation(ctx, a, fresh.ResourceID, "", "saved-invalid-scope1", 1, 1, Scope{Kind: "point", Start: &pos}, record(t, fresh.ResourceID, 1, `{}`)); !errors.Is(e, ErrInput) {
			t.Fatal(e)
		}
		if _, e := s.PutAnnotation(ctx, a, fresh.ResourceID, "", "saved-invalid-subj01", 1, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{}`)); !errors.Is(e, ErrPath) {
			t.Fatal(e)
		}
		if _, e := s.PutAnnotation(ctx, a, fresh.ResourceID, "", "saved-invalid-path01", 1, 2, Scope{Kind: "whole_route"}, record(t, fresh.ResourceID, 2, `{}`)); !errors.Is(e, ErrPath) {
			t.Fatal(e)
		}
		if counts() != before {
			t.Fatal("invalid binding effects")
		}
	})
	t.Run("CapturedNativeDirectionsRoundtrip", func(t *testing.T) {
		raw, e := os.ReadFile("/fixtures/native-directions.json")
		if e != nil {
			t.Fatal(e)
		}
		var rows []struct {
			Status  int `json:"status"`
			Request struct {
				Profile string                `json:"profile"`
				Vehicle *routinggraph.Vehicle `json:"vehicle"`
			} `json:"request"`
			Body struct {
				ID       string                   `json:"id"`
				Routes   []routinggraph.Direction `json:"routes"`
				Gate     string                   `json:"profile_gate"`
				Coverage string                   `json:"coverage_snapshot"`
				Source   string                   `json:"coverage_source_release_id"`
			} `json:"body"`
		}
		if json.Unmarshal(raw, &rows) != nil {
			t.Fatal("captured fixture")
		}
		count := 0
		for _, row := range rows {
			if row.Status != 200 {
				continue
			}
			for i, d := range row.Body.Routes {
				path, e := Select(d, routinggraph.ProfileOptions{Profile: row.Request.Profile, Vehicle: row.Request.Vehicle}, Context{row.Body.ID, i, row.Body.Gate, row.Body.Coverage, row.Body.Source})
				if e != nil {
					t.Fatal("captured native selection", count, e)
				}
				r := create("saved-captured-0000"+intString(int64(count)), path)
				if !bytes.Equal(read(r.ResourceID, 0).Path.JSON(), path.JSON()) {
					t.Fatal("captured roundtrip")
				}
				count++
			}
		}
		if count < 6 {
			t.Fatal("missing alternatives/modes/repeated-waypoints")
		}
		t.Log("captured native alternatives/profile paths persisted:", count)
	})
	runProjectionRevocation(t, ctx, s, pool, a, b)
	runTransfers(t, ctx, s, pool, a, b)
	t.Run("DurableSeedAndPoolRelease", func(t *testing.T) {
		r := create("saved-restart-seed01", fixturePath(t, 0, 5))
		r, e = s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-restart-note01", 1, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{"exact":0.123456789012345,"null":null,"note":"ಬೆಂಗಳೂರು"}`))
		if e != nil {
			t.Fatal(e)
		}
		t.Log("seed stable route", r.ResourceID, "revision", r.Revision)
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("connection leaked")
		}
	})
}
func TestNativeSavedRoutesRecovery(t *testing.T) {
	owned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	pool, e := pgxpool.New(ctx, dsn(t, "routing"))
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	s := NewStore(pool)
	a := principal{"A", time.Now().Add(time.Hour)}
	path := fixturePath(t, 0, 5)
	r, e := s.Create(ctx, a, "saved-restart-seed01", "Chosen route", path)
	if e != nil {
		t.Fatal(e)
	}
	x, e := s.Read(ctx, a, r.ResourceID, 0)
	if e != nil || x.Revision != 2 || x.PathRevision != 1 || !bytes.Equal(x.Path.JSON(), path.JSON()) || len(x.Annotations) != 1 || !bytes.Contains(x.Annotations[0].Record, []byte(`0.123456789012345`)) {
		t.Fatal("durable path/note", e)
	}
	again, e := s.PutAnnotation(ctx, a, r.ResourceID, "", "saved-restart-note01", 1, 1, Scope{Kind: "whole_route"}, record(t, r.ResourceID, 1, `{"exact":0.123456789012345,"null":null,"note":"ಬೆಂಗಳೂರು"}`))
	if e != nil || again.Revision != 2 {
		t.Fatal("durable note receipt", e)
	}
	var counts string
	if e := pool.QueryRow(ctx, `SELECT (SELECT count(*) FROM routing.path_revisions WHERE route_id=$1)||'|'||(SELECT count(*) FROM routing.annotations WHERE route_id=$1)||'|'||(SELECT count(*) FROM routing.permission_events WHERE resource_id=$1)`, r.ResourceID).Scan(&counts); e != nil || counts != "1|1|2" {
		t.Fatal("restart duplicate", counts, e)
	}
}
