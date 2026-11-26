//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
)

type fixtureIdentity struct {
	subject string
	expires time.Time
}

func (p fixtureIdentity) Authority() (string, string, bool, time.Time) {
	return "urn:owned-road-fixture", p.subject, true, p.expires
}
func fixtureDSN(t *testing.T, name string) string {
	t.Helper()
	b, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal("private DSN missing")
	}
	return strings.TrimSpace(string(b))
}
func requireOwned(t *testing.T) {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/implementation/probe_roads.py")
	}
}

func TestNativeRoads(t *testing.T) {
	requireOwned(t)
	budget := 110 * time.Second
	if os.Getenv("MAPS_NINE_PERFORMANCE") == "owned" {
		budget += 90 * time.Second
	}
	if os.Getenv("MAPS_ROAD_SELECTION_HOLD") == "owned" {
		budget = 1200 * time.Second
	}
	ctx, cancel := context.WithTimeout(context.Background(), budget)
	defer cancel()
	admin, e := pgx.Connect(ctx, fixtureDSN(t, "operator"))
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
		var out string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&out); e != nil {
			t.Fatal(e)
		}
		return out
	}
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	for _, name := range []string{"spatial", "routing", "martin"} {
		c, e := pgx.ParseConfig(fixtureDSN(t, name))
		if e != nil {
			t.Fatal(e)
		}
		var sql string
		if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password).Scan(&sql); e != nil {
			t.Fatal("provision")
		}
		exec(sql)
		exec(`GRANT maps_` + name + ` TO ` + pgx.Identifier{c.User}.Sanitize())
	}
	pc, e := pgxpool.ParseConfig(fixtureDSN(t, "routing"))
	if e != nil {
		t.Fatal(e)
	}
	pc.MaxConns = 4
	pool, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	a, b := fixtureIdentity{"A", time.Now().Add(time.Hour)}, fixtureIdentity{"B", time.Now().Add(time.Hour)}
	for _, p := range []fixtureIdentity{a, b} {
		exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-road-fixture',$1,'editor',true)`, p.subject)
	}
	s := NewStore(pool, nil)
	ra, e := s.CreateRoad(ctx, a, "road-asset-create-01", "Market Road")
	if e != nil {
		t.Fatal(e)
	}
	rb, e := s.CreateRoad(ctx, a, "road-asset-create-02", "Market Road")
	if e != nil {
		t.Fatal(e)
	}
	c := mustCatalog(t, catalogFixture(ra.ResourceID, rb.ResourceID))
	s = NewStore(pool, c)
	install := func(c *Catalog) {
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, c.doc.Graph, c.doc.Profile, c.hash, c.raw)
	}
	install(c)
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM routing.road_sections)||'|'||(SELECT count(*) FROM routing.road_section_revisions)||'|'||(SELECT count(*) FROM routing.resource_authorities)||'|'||(SELECT count(*) FROM routing.permission_events)||'|'||(SELECT count(*) FROM routing.mutation_receipts)||'|'||(SELECT count(*) FROM routing.mutation_outbox)`)
	}
	sel := resolve(t, c, request(c, Span{bigEdge, 250000, 750000}))
	var first access.Receipt
	t.Run("CanonicalSelectionIdentityAndAtomicAudit", func(t *testing.T) {
		first, e = s.CreateSection(ctx, a, "road-section-create-01", sel)
		if e != nil {
			t.Fatal(e)
		}
		x, e := s.ReadSection(ctx, a, first.ResourceID, 0)
		if e != nil || !bytes.Equal(x.Selection.JSON(), sel.JSON()) || x.Revision != 1 || x.AuthorSubject != "A" || x.RecordedAt == "" {
			t.Fatal("snapshot", e)
		}
		if scalar(`SELECT owner_subject||'|'||visibility||'|'||publication FROM routing.resource_authorities WHERE id=$1`, first.ResourceID) != "A|private|draft" {
			t.Fatal("private head")
		}
		if scalar(`SELECT count(*)::text FROM routing.permission_events e JOIN routing.mutation_outbox o ON o.event_id=e.id JOIN routing.mutation_receipts r ON r.event_id=e.id WHERE e.resource_id=$1`, first.ResourceID) != "1" {
			t.Fatal("atomic audit missing")
		}
		if scalar(`SELECT document->'bindings'->0->>'edge_id' FROM routing.road_section_revisions WHERE section_id=$1`, first.ResourceID) != bigEdge {
			t.Fatal("ID precision lost")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("ConcurrentRetriesBodyActorAndOperationScopes", func(t *testing.T) {
		before := counts()
		var wg sync.WaitGroup
		results := make(chan access.Receipt, 4)
		errs := make(chan error, 4)
		for range 4 {
			wg.Add(1)
			go func() {
				defer wg.Done()
				r, e := s.CreateSection(ctx, a, "road-section-create-01", sel)
				results <- r
				errs <- e
			}()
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
				t.Fatal("retry changed")
			}
		}
		if counts() != before {
			t.Fatal("duplicate effects")
		}
		changed := resolve(t, c, request(c, Span{bigEdge, 0, 750000}))
		if _, e = s.CreateSection(ctx, a, "road-section-create-01", changed); !errors.Is(e, access.ErrIdempotencyConflict) {
			t.Fatal(e)
		}
		if _, e = s.CreateSection(ctx, b, "road-section-create-01", sel); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("other actor inherited group", e)
		}
		// Same human key across operations has separate command identity.
		if _, e = s.CreateRoad(ctx, a, "road-section-create-01", "Other"); e != nil {
			t.Fatal(e)
		}
	})
	t.Run("ScopeMatchingDirectionPointAndRepeatedPaths", func(t *testing.T) {
		r := request(c, Span{bigEdge, 250000, 750000})
		r.Direction = "both"
		x := resolve(t, c, r)
		receipt, e := s.CreateSection(ctx, a, "road-direction-both-01", x)
		if e != nil {
			t.Fatal(e)
		}
		saved, e := s.ReadSection(ctx, a, receipt.ResourceID, 1)
		if e != nil {
			t.Fatal(e)
		}
		matches, e := c.Match(saved.Selection, path(c, Span{bigEdge, 500000, 1000000}, Span{"9007199254740994", 1000000, 0}, Span{bigEdge, 0, 1000000}))
		if e != nil || len(matches) != 3 || matches[0].From != 500000 || matches[0].To != 750000 || matches[1].From != 750000 || matches[1].To != 250000 || matches[2].Sequence != 2 {
			t.Fatal(matches, e)
		}
		for _, span := range []Span{{"5", 0, 1000000}, {"6", 1000000, 0}, {"7", 0, 1000000}} {
			matches, e = c.Match(saved.Selection, path(c, span))
			if e != nil || len(matches) != 0 {
				t.Fatal("identity leakage", matches, e)
			}
		}
		r = request(c, Span{bigEdge, 500000, 500000})
		r.Scope = "point"
		point := resolve(t, c, r)
		receipt, e = s.CreateSection(ctx, a, "road-point-scope-01", point)
		if e != nil {
			t.Fatal(e)
		}
		saved, e = s.ReadSection(ctx, a, receipt.ResourceID, 1)
		if e != nil {
			t.Fatal(e)
		}
		matches, e = c.Match(saved.Selection, path(c, Span{bigEdge, 0, 400000}))
		if e != nil || len(matches) != 0 {
			t.Fatal("point expanded")
		}
	})
	t.Run("CurrentAuthorityGrantsRevocationAndReplay", func(t *testing.T) {
		before := counts()
		if _, e = s.ReadSection(ctx, nil, first.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal(e)
		}
		if _, e = s.ReadSection(ctx, b, first.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal(e)
		}
		if counts() != before {
			t.Fatal("denied reads changed ledger")
		}
		if e = s.authority.Grant(ctx, a, first.ResourceID, 1, "urn:owned-road-fixture", "B", []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
		if _, e = s.ReadSection(ctx, b, first.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("missing group grant leaked")
		}
		if e = s.authority.Grant(ctx, a, ra.ResourceID, 1, "urn:owned-road-fixture", "B", []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
		if _, e = s.ReadSection(ctx, b, first.ResourceID, 1); e != nil {
			t.Fatal(e)
		}
		if e = s.authority.Revoke(ctx, a, ra.ResourceID, 1, "urn:owned-road-fixture", "B"); e != nil {
			t.Fatal(e)
		}
		if _, e = s.ReadSection(ctx, b, first.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("revoked group leaked")
		}
		exec(`UPDATE routing.actor_authorities SET active=false WHERE subject='A'`)
		if _, e = s.CreateSection(ctx, a, "road-section-create-01", sel); !errors.Is(e, access.ErrDenied) {
			t.Fatal("inactive retry", e)
		}
		if _, e = s.ReadSection(ctx, a, first.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal(e)
		}
		exec(`UPDATE routing.actor_authorities SET active=true WHERE subject='A'`)
		stale := a
		stale.expires = time.Now().Add(-time.Second)
		if _, e = s.ReadSection(ctx, stale, first.ResourceID, 1); !errors.Is(e, access.ErrUnauthenticated) {
			t.Fatal(e)
		}
	})
	t.Run("PreconditionsConcurrentEditsAndImmutableHistory", func(t *testing.T) {
		if _, e = s.ReviseSection(ctx, a, first.ResourceID, "road-missing-precondition", 0, sel); !errors.Is(e, access.ErrPreconditionRequired) {
			t.Fatal(e)
		}
		if _, e = s.ReviseSection(ctx, a, first.ResourceID, "road-stale-precondition", 2, sel); !errors.Is(e, access.ErrStale) {
			t.Fatal(e)
		}
		var wg sync.WaitGroup
		errs := make(chan error, 2)
		for _, key := range []string{"road-concurrent-edit-01", "road-concurrent-edit-02"} {
			wg.Add(1)
			go func(k string) {
				defer wg.Done()
				_, e := s.ReviseSection(ctx, a, first.ResourceID, k, 1, sel)
				errs <- e
			}(key)
		}
		wg.Wait()
		close(errs)
		ok, stale := 0, 0
		for e := range errs {
			if e == nil {
				ok++
			} else if errors.Is(e, access.ErrStale) {
				stale++
			} else {
				t.Fatal(e)
			}
		}
		if ok != 1 || stale != 1 {
			t.Fatal(ok, stale)
		}
		old, e := s.ReadSection(ctx, a, first.ResourceID, 1)
		if e != nil || !bytes.Equal(old.Selection.JSON(), sel.JSON()) {
			t.Fatal("history changed", e)
		}
		other := resolve(t, c, request(c, Span{"5", 0, 1000000}))
		if _, e = s.ReviseSection(ctx, a, first.ResourceID, "road-change-group-01", 2, other); e != ErrInput {
			t.Fatal("durable group changed", e)
		}
	})
	t.Run("GraphSwitchAndReviewRequiredHistoricalSelection", func(t *testing.T) {
		d := catalogFixture(ra.ResourceID, rb.ResourceID)
		d.Graph = "G2-split-merge-realign"
		c2 := mustCatalog(t, d)
		install(c2)
		s2 := NewStore(pool, c2)
		old, e := s2.ReadSection(ctx, a, first.ResourceID, 1)
		if e != nil || old.Selection.Graph() != c.doc.Graph {
			t.Fatal(e)
		}
		if _, e = c2.Match(old.Selection, path(c2, Span{bigEdge, 0, 1000000})); e != ErrGraph {
			t.Fatal("implicit rebind", e)
		}
		r := request(c2, Span{bigEdge, 250000, 750000})
		r.Method = "noisy_trace"
		if _, e = s2.ReviewRebinding(ctx, a, first.ResourceID, "road-review-graph-02", 2, "quarantine", "Unreviewed graph switch", &r); e != nil {
			t.Fatal(e)
		}
		current, e := s2.ReadSection(ctx, a, first.ResourceID, 0)
		if e != nil || current.Revision != 3 || current.Selection.State() != "review_required" {
			t.Fatal(e)
		}
		if _, e = c.Match(current.Selection, path(c, Span{bigEdge, 0, 1000000})); e != ErrReview {
			t.Fatal(e)
		}
		old, e = s2.ReadSection(ctx, a, first.ResourceID, 1)
		if e != nil || !bytes.Equal(old.Selection.JSON(), sel.JSON()) {
			t.Fatal("old binding moved", e)
		}
		d.Graph = "uninstalled-G3"
		missing := mustCatalog(t, d)
		before := counts()
		if _, e = NewStore(pool, missing).CreateSection(ctx, a, "road-missing-catalog-01", resolve(t, missing, request(missing, Span{bigEdge, 0, 1000000}))); e != ErrGraph || counts() != before {
			t.Fatal("missing catalog committed", e)
		}
	})
	t.Run("ImmutableSQLDomainAndPublicationIsolation", func(t *testing.T) {
		for _, query := range []string{`UPDATE routing.road_section_revisions SET revision=9`, `DELETE FROM routing.road_section_revisions`, `UPDATE routing.road_graph_catalogs SET catalog_sha256=repeat('b',64)`, `UPDATE routing.actor_authorities SET approved=true`, `SELECT * FROM spatial.resource_authorities`, `SELECT * FROM spatial.metadata_record_revisions`} {
			if _, e = pool.Exec(ctx, query); e == nil {
				t.Fatal("privilege allowed", query)
			}
		}
		for _, domain := range []string{"spatial", "martin"} {
			p, e := pgx.Connect(ctx, fixtureDSN(t, domain))
			if e != nil {
				t.Fatal(e)
			}
			for _, table := range []string{"road_assets", "road_section_revisions", "actor_authorities", "mutation_outbox"} {
				if _, e = p.Exec(ctx, `SELECT * FROM routing.`+table); e == nil {
					t.Fatal("cross-domain leak", domain, table)
				}
			}
			p.Close(ctx)
		}
		for _, query := range []string{`UPDATE routing.road_sections SET current_revision=99`, `UPDATE routing.resource_authorities SET visibility='public',publication='published' WHERE kind='road_section'`, `UPDATE routing.resource_authorities SET revision=99 WHERE kind='road'`} {
			if _, e = pool.Exec(ctx, query); e == nil {
				t.Fatal("head bypass", query)
			}
		}
	})
	t.Run("RollbackCancellationOutboxAndRecovery", func(t *testing.T) {
		before := counts()
		exec(`CREATE FUNCTION routing.fixture_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'owned fault'; END $$; CREATE TRIGGER fixture_fail BEFORE INSERT ON routing.permission_events FOR EACH ROW EXECUTE FUNCTION routing.fixture_fail()`)
		if _, e = s.CreateSection(ctx, a, "road-injected-failure-01", sel); e == nil {
			t.Fatal("fault accepted")
		}
		exec(`DROP TRIGGER fixture_fail ON routing.permission_events; DROP FUNCTION routing.fixture_fail()`)
		if counts() != before {
			t.Fatal("partial commit")
		}
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = lock.Exec(ctx, `LOCK TABLE routing.road_section_revisions IN ACCESS EXCLUSIVE MODE`); e != nil {
			t.Fatal(e)
		}
		short, stop := context.WithTimeout(ctx, 100*time.Millisecond)
		_, e = s.CreateSection(short, a, "road-cancelled-insert-01", sel)
		stop()
		if e == nil {
			t.Fatal("cancel ignored")
		}
		lock.Rollback(ctx)
		if counts() != before {
			t.Fatal("cancel partial effects")
		}
		if _, e = s.CreateSection(ctx, a, "road-cancelled-insert-01", sel); e != nil {
			t.Fatal("recovery", e)
		}
		policy := access.DispatchPolicy{MaxAttempts: 2, BaseDelay: time.Hour, MaxDelay: time.Hour}
		if out, e := s.authority.Dispatch(ctx, policy, 1, func(context.Context, pgx.Tx, access.Receipt) error { return errors.New("owned unavailable sink") }); e != nil || out != (access.Dispatched{Failed: 1}) {
			t.Fatal(out, e)
		}
		if _, e = s.ReadSection(ctx, a, first.ResourceID, 1); e != nil {
			t.Fatal("outbox erased record")
		}
	})
	runEnrichment(t, ctx, s, admin, pool, a, b)
	if os.Getenv("MAPS_NINE_PERFORMANCE") == "owned" {
		runNinePerformance(t, ctx, admin, pool, s, a, b)
	}

	runCorrections(t, ctx, admin, pool, a, b)
	runNativeBridgePersistence(t, ctx, admin, pool, a)
	runSelectionHTTP(t, ctx, admin, pool, a, b, c)
	t.Run("DurableSeedAndPoolRelease", func(t *testing.T) {
		seed, _ := json.Marshal(map[string]any{"section": first.ResourceID, "selection": json.RawMessage(sel.JSON())})
		exec(`INSERT INTO routing.engineering_fixtures(id,source_kind,label,revision,geom,private_value) VALUES('00000000-0000-4000-8000-000000000121','synthetic','owned-road-restart',1,public.ST_GeomFromText('LINESTRING(77 12,77.001 12)',4326),$1::jsonb)`, string(seed))
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("leaked leases")
		}
	})
}

func TestNativeRoadsRecovery(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	pool, e := pgxpool.New(ctx, fixtureDSN(t, "routing"))
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	var raw []byte
	if e = pool.QueryRow(ctx, `SELECT private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000121'`).Scan(&raw); e != nil {
		t.Fatal(e)
	}
	var seed struct {
		Section   string          `json:"section"`
		Selection json.RawMessage `json:"selection"`
	}
	if json.Unmarshal(raw, &seed) != nil {
		t.Fatal("seed")
	}
	s := NewStore(pool, nil)
	a := fixtureIdentity{"A", time.Now().Add(time.Hour)}
	old, e := s.ReadSection(ctx, a, seed.Section, 1)
	if e != nil {
		t.Fatal(e)
	}
	// JSONB test seed is semantic; the real canonical bytea snapshot must still
	// retain the exact original canonical serialized integer/string values.
	var v1, v2 any
	json.Unmarshal(seed.Selection, &v1)
	json.Unmarshal(old.Selection.JSON(), &v2)
	b1, _ := json.Marshal(v1)
	b2, _ := json.Marshal(v2)
	if !bytes.Equal(b1, b2) || !bytes.Contains(old.Selection.JSON(), []byte(`"edge_id":"9007199254740993"`)) {
		t.Fatal("restart changed binding")
	}
	runCorrectionRecovery(t, ctx, pool, a)
	runNativeBridgeRecovery(t, ctx, pool, a)
	runSelectionRecovery(t, ctx, pool, a)
	runNativeCrossingRecovery(t, ctx, pool)
	runRoadTemplateRecovery(t, ctx, pool, a)
	current, e := s.ReadSection(ctx, a, seed.Section, 0)
	if e != nil || current.Revision != 3 || current.Selection.State() != "review_required" {
		t.Fatal("head lost", e)
	}
	if pool.Stat().AcquiredConns() != 0 {
		t.Fatal("leaked lease")
	}
}
