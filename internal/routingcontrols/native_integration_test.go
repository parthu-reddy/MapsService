//go:build integration

package routingcontrols

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/roads"
)

type principal string

func (p principal) Authority() (string, string, bool, time.Time) {
	return "urn:owned-control-fixture", string(p), true, time.Now().Add(time.Hour)
}
func dsn(t *testing.T, name string) string {
	t.Helper()
	b, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		t.Fatal("private fixture DSN")
	}
	return strings.TrimSpace(string(b))
}
func owned(t *testing.T) {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/implementation/probe_typed_controls.py")
	}
}
func TestNativeTypedControls(t *testing.T) {
	owned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 110*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal(e)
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
		var x string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&x); e != nil {
			t.Fatal(e)
		}
		return x
	}
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	for _, name := range []string{"spatial", "routing", "martin"} {
		cfg, e := pgx.ParseConfig(dsn(t, name))
		if e != nil {
			t.Fatal(e)
		}
		var sql string
		if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.User, cfg.Password).Scan(&sql); e != nil {
			t.Fatal(e)
		}
		exec(sql)
		exec(`GRANT maps_` + name + ` TO ` + pgx.Identifier{cfg.User}.Sanitize())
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
	a, p := principal("editor"), principal("publisher")
	exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-control-fixture','editor','editor',true),('urn:owned-control-fixture','publisher','publisher',true)`)
	c := compiler(t, Support{true, true, true, true})
	exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, c.doc.Graph, c.doc.Profile, c.catalog.Hash(), c.catalog.JSON())
	s, s2 := NewStore(pool, c), NewStore(pool, c)
	authority := access.NewRouting(pool)
	approve := func(key string, r Rule) access.Receipt {
		t.Helper()
		x, e := s.Propose(ctx, a, key, r)
		if e != nil {
			t.Fatal(e)
		}
		if e = authority.Grant(ctx, a, x.ResourceID, 1, "urn:owned-control-fixture", "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		x, e = s.Approve(ctx, p, x.ResourceID, key+"-approve", 1)
		if e != nil {
			t.Fatal(e)
		}
		return x
	}
	var active access.Receipt
	var pinned Accepted
	t.Run("SeparateApprovalAtomicAuditAndRetry", func(t *testing.T) {
		active = approve("control-polygon-01", base())
		x, e := s.Approve(ctx, p, active.ResourceID, "control-polygon-01-approve", 1)
		if e != nil || x != active {
			t.Fatal("lost-response retry", e)
		}
		if scalar(`SELECT count(*)::text FROM routing.permission_events e JOIN routing.mutation_outbox o ON o.event_id=e.id JOIN routing.mutation_receipts m ON m.event_id=e.id WHERE e.resource_id=$1 AND e.operation='publish'`, active.ResourceID) != "1" {
			t.Fatal("duplicate audit")
		}
		if scalar(`SELECT count(*)::text FROM routing.control_revisions WHERE control_id=$1`, active.ResourceID) != "2" {
			t.Fatal("immutable revisions")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("TimeOffsetsExpiryFutureAndProfileIsolation", func(t *testing.T) {
		for _, tc := range []struct {
			at    string
			count int
		}{{"2026-10-21T23:59:59.999999Z", 0}, {"2026-10-22T00:00:00Z", 1}, {"2026-10-22T05:30:00+05:30", 1}, {"2026-10-22T23:59:59.999999Z", 1}, {"2026-10-23T00:00:00Z", 0}, {"2026-10-23T00:00:00.000001Z", 0}} {
			x, e := s.Compile(ctx, "car", tc.at)
			if e != nil || len(x.Policy().Revisions) != tc.count {
				t.Fatal(tc, x.Policy(), e)
			}
		}
		for _, profile := range []string{"truck", "bicycle", "pedestrian"} {
			x, e := s.Compile(ctx, profile, base().From)
			if e != nil || len(x.Policy().Revisions) != 0 {
				t.Fatal(profile, e)
			}
		}
		pinned, e = s.Compile(ctx, "car", base().From)
		if e != nil {
			t.Fatal(e)
		}
	})
	t.Run("WithdrawalAcrossInstancesAndPinnedInflightContext", func(t *testing.T) {
		accepted := make(chan Accepted)
		resume := make(chan struct{})
		done := make(chan Accepted)
		go func() {
			x, e := s2.Compile(ctx, "car", base().From)
			if e != nil {
				done <- Accepted{}
				return
			}
			accepted <- x
			<-resume
			done <- x
		}()
		x := <-accepted
		before := x.JSON()
		receipt, e := s.Withdraw(ctx, p, active.ResourceID, "control-withdraw-01", active.Revision)
		if e != nil {
			t.Fatal(e)
		}
		active = receipt
		for _, instance := range []Store{s, s2} {
			fresh, e := instance.Compile(ctx, "car", base().From)
			if e != nil || len(fresh.Policy().Revisions) != 0 || fresh.CacheKey() == x.CacheKey() {
				t.Fatal("stale new acceptance", e)
			}
		}
		close(resume)
		after := <-done
		if !bytes.Equal(before, after.JSON()) || len(after.Policy().Revisions) != 1 {
			t.Fatal("mixed in-flight state")
		}
	})
	t.Run("SelfForgedStaleAndRevokedApproval", func(t *testing.T) {
		self, e := s.Propose(ctx, p, "control-self-propose", base())
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.Approve(ctx, p, self.ResourceID, "control-self-approve", 1); !errors.Is(e, ErrAuthority) {
			t.Fatal("self approval", e)
		}
		x, e := s.Propose(ctx, a, "control-race-propose", base())
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.Approve(ctx, a, x.ResourceID, "control-editor-approve", 1); e == nil {
			t.Fatal("editor approved")
		}
		if e = authority.Grant(ctx, a, x.ResourceID, 1, "urn:owned-control-fixture", "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		r := base()
		r.Until = "2026-10-24T00:00:00Z"
		if _, e = s.Revise(ctx, a, x.ResourceID, "control-race-revise", 1, r); e != nil {
			t.Fatal(e)
		}
		if _, e = s.Approve(ctx, p, x.ResourceID, "control-stale-approve", 1); !errors.Is(e, access.ErrStale) {
			t.Fatal("stale", e)
		}
		exec(`UPDATE routing.actor_authorities SET active=false WHERE subject='publisher'`)
		if _, e = s.Approve(ctx, p, x.ResourceID, "control-revoked-approve", 2); e == nil {
			t.Fatal("disabled publisher")
		}
		exec(`UPDATE routing.actor_authorities SET active=true WHERE subject='publisher'`)
	})
	t.Run("ConcurrentApprovalEditAndIdempotentRace", func(t *testing.T) {
		x, e := s.Propose(ctx, a, "control-concur-propose", base())
		if e != nil {
			t.Fatal(e)
		}
		if e = authority.Grant(ctx, a, x.ResourceID, 1, "urn:owned-control-fixture", "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		var wg sync.WaitGroup
		results := make(chan error, 2)
		wg.Add(2)
		go func() {
			defer wg.Done()
			_, e := s.Approve(ctx, p, x.ResourceID, "control-concur-approve", 1)
			results <- e
		}()
		go func() {
			defer wg.Done()
			_, e := s.Revise(ctx, a, x.ResourceID, "control-concur-edit", 1, base())
			results <- e
		}()
		wg.Wait()
		close(results)
		success, stale := 0, 0
		for e := range results {
			if e == nil {
				success++
			} else if errors.Is(e, access.ErrStale) {
				stale++
			} else {
				t.Fatal(e)
			}
		}
		if success != 1 || stale != 1 {
			t.Fatal(success, stale)
		}
		// Withdraw only if approval won, keeping later cases independent.
		if scalar(`SELECT (approved_revision IS NOT NULL)::text FROM routing.controls WHERE id=$1`, x.ResourceID) == "true" {
			if _, e = s.Withdraw(ctx, p, x.ResourceID, "control-concur-clean", 2); e != nil {
				t.Fatal(e)
			}
		}
	})
	t.Run("CurrentPublisherGrantAndGraphMismatchFailClosed", func(t *testing.T) {
		x := approve("control-authority-01", base())
		exec(`DELETE FROM routing.resource_grants WHERE resource_id=$1 AND subject='publisher'`, x.ResourceID)
		if _, e = s2.Compile(ctx, "car", base().From); !errors.Is(e, ErrAuthority) {
			t.Fatal("revoked current publisher", e)
		}
		exec(`INSERT INTO routing.resource_grants VALUES($1,'urn:owned-control-fixture','publisher',ARRAY['read','publish'])`, x.ResourceID)
		gd := c.doc
		gd.Graph = "graph-G2"
		gc, e := roads.NewCatalog(gd)
		if e != nil {
			t.Fatal(e)
		}
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, gd.Graph, gd.Profile, gc.Hash(), gc.JSON())
		g2, _ := NewCompiler(gc, Support{true, true, true, true}, nil)
		if _, e = NewStore(pool, g2).Compile(ctx, "car", base().From); !errors.Is(e, ErrGraph) {
			t.Fatal("dropped G1 required policy", e)
		}
		if _, e = s.Withdraw(ctx, p, x.ResourceID, "control-authority-withdraw", 2); e != nil {
			t.Fatal(e)
		}
	})
	t.Run("RoadDirectionFractionConflictAndHardLegality", func(t *testing.T) {
		rs := roads.NewStore(pool, c.catalog)
		ra, e := rs.CreateRoad(ctx, a, "control-road-create", "Native scope")
		if e != nil {
			t.Fatal(e)
		}
		gd := c.doc
		gd.Graph = "graph-scope"
		gd.Edges[0].RoadID = ra.ResourceID
		gc, e := roads.NewCatalog(gd)
		if e != nil {
			t.Fatal(e)
		}
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, gd.Graph, gd.Profile, gc.Hash(), gc.JSON())
		rs = roads.NewStore(pool, gc)
		sel, e := gc.Resolve(roads.Request{RoadID: ra.ResourceID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []roads.Span{{EdgeID: "9007199254740993", From: 250000, To: 750000}}, Anchors: [2]roads.Point{{77.00025, 12}, {77.00075, 12}}})
		if e != nil {
			t.Fatal(e)
		}
		section, e := rs.CreateSection(ctx, a, "control-section-create", sel)
		if e != nil {
			t.Fatal(e)
		}
		cc, _ := NewCompiler(gc, Support{true, true, true, true}, map[string]Legality{"car:9007199254740993": {true, 2.5}, "truck:9007199254740993": {true, 2.5}})
		ss := NewStore(pool, cc)
		r := base()
		r.Graph = gd.Graph
		r.Kind = "road_preference"
		r.Polygon = nil
		r.Section = section.ResourceID
		r.SectionRevision = 1
		r.Factor = 100
		x, e := ss.Propose(ctx, a, "control-scope-propose", r)
		if e != nil {
			t.Fatal(e)
		}
		if e = authority.Grant(ctx, a, x.ResourceID, 1, "urn:owned-control-fixture", "publisher", []string{"read", "publish"}); e != nil {
			t.Fatal(e)
		}
		x, e = ss.Approve(ctx, p, x.ResourceID, "control-scope-approve", 1)
		if e != nil {
			t.Fatal(e)
		}
		pin, e := ss.Compile(ctx, "car", r.From)
		if e != nil || len(pin.Policy().Payload.Factors) != 1 || pin.Policy().Payload.Factors[0].From != 250000 {
			t.Fatal("directed exact fractions", pin.Policy(), e)
		}
		second, e := ss.Propose(ctx, a, "control-conflict-propose", r)
		if e != nil {
			t.Fatal(e)
		}
		_ = authority.Grant(ctx, a, second.ResourceID, 1, "urn:owned-control-fixture", "publisher", []string{"read", "publish"})
		if _, e = ss.Approve(ctx, p, second.ResourceID, "control-conflict-approve", 1); !errors.Is(e, ErrConflict) {
			t.Fatal("overlap", e)
		}
		request := httptest.NewRequest("POST", "/api/v1/routing-controls/"+second.ResourceID+"/approve", strings.NewReader(`{}`))
		request.Header.Set("Content-Type", "application/json")
		request.Header.Set("Idempotency-Key", "control-conflict-http-approve")
		request.Header.Set("If-Match", ControlETag(second.ResourceID, 1))
		response := httptest.NewRecorder()
		CandidateHandler(ss, func(*http.Request) access.Identity { return p }).ServeHTTP(response, request)
		if response.Code != 409 || !strings.Contains(response.Body.String(), `"CONTROL_CONFLICT"`) {
			t.Fatal("HTTP conflict", response.Code, response.Body.String())
		}
		var revision int64
		if e := pool.QueryRow(ctx, `SELECT current_revision FROM routing.controls WHERE id=$1`, second.ResourceID).Scan(&revision); e != nil || revision != 1 {
			t.Fatal("conflict changed draft", revision, e)
		}
		r.Profile = "truck"
		r.Factor = .1
		truck, e := ss.Propose(ctx, a, "control-illegal-propose", r)
		if e != nil {
			t.Fatal(e)
		}
		_ = authority.Grant(ctx, a, truck.ResourceID, 1, "urn:owned-control-fixture", "publisher", []string{"read", "publish"})
		if _, e = ss.Approve(ctx, p, truck.ResourceID, "control-illegal-approve", 1); !errors.Is(e, ErrConflict) {
			t.Fatal("hard legal restriction", e)
		}
		if _, e = ss.Withdraw(ctx, p, x.ResourceID, "control-scope-withdraw", 2); e != nil {
			t.Fatal(e)
		}
	})
	t.Run("ApplicationCompiledPoliciesForNativeEngine", func(t *testing.T) { nativeEnginePolicies(t, ctx, admin, pool, a, p) })
	t.Run("RuleCountLimitCancellationAndSQLIsolation", func(t *testing.T) {
		for i := 0; i < MaxRules; i++ {
			r := base()
			r.Profile = "bicycle"
			approve("control-limit-"+string(rune('A'+i))+"-propose", r)
		}
		x, e := s.Compile(ctx, "bicycle", base().From)
		if e != nil || len(x.Policy().Revisions) != 16 {
			t.Fatal("L", e)
		}
		r := base()
		r.Profile = "bicycle"
		extra, e := s.Propose(ctx, a, "control-limit-extra", r)
		if e != nil {
			t.Fatal(e)
		}
		_ = authority.Grant(ctx, a, extra.ResourceID, 1, "urn:owned-control-fixture", "publisher", []string{"read", "publish"})
		if _, e = s.Approve(ctx, p, extra.ResourceID, "control-limit-extra-approve", 1); !errors.Is(e, ErrLimit) {
			t.Fatal("L+1", e)
		}
		cancelled, cancel := context.WithCancel(ctx)
		cancel()
		if _, e = s.Compile(cancelled, "car", base().From); e == nil {
			t.Fatal("cancelled compile")
		}
		conn, e := pgx.Connect(ctx, dsn(t, "routing"))
		if e != nil {
			t.Fatal(e)
		}
		defer conn.Close(context.Background())
		if _, e = conn.Exec(ctx, `UPDATE routing.control_revisions SET state='approved'`); e == nil {
			t.Fatal("mutable revisions")
		}
		other, e := pgx.Connect(ctx, dsn(t, "spatial"))
		if e != nil {
			t.Fatal(e)
		}
		defer other.Close(context.Background())
		if _, e = other.Exec(ctx, `SELECT * FROM routing.control_revisions`); e == nil {
			t.Fatal("cross-domain access")
		}
		tx, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = tx.Exec(ctx, `SELECT epoch FROM routing.control_epoch FOR UPDATE`); e != nil {
			t.Fatal(e)
		}
		start := time.Now()
		if _, e = s.Compile(ctx, "car", base().From); e == nil || time.Since(start) > 2500*time.Millisecond {
			t.Fatal("bounded compile lock", e)
		}
		_ = tx.Rollback(ctx)
	})
	t.Run("DurableRecoverySeedAndIndependentContexts", func(t *testing.T) {
		current, e := s.Compile(ctx, "bicycle", base().From)
		if e != nil {
			t.Fatal(e)
		}
		if current.CacheKey() == pinned.CacheKey() {
			t.Fatal("context alias")
		}
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("leaked DB lease")
		}
		if out := os.Getenv("MAPS_PROBE_OUTPUT"); out != "" {
			if e = os.WriteFile(out+"/accepted-policy.json", current.JSON(), 0600); e != nil {
				t.Fatal(e)
			}
		}
	})
}
func TestNativeTypedControlsRecovery(t *testing.T) {
	owned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	pool, e := pgxpool.New(ctx, dsn(t, "routing"))
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	s := NewStore(pool, compiler(t, Support{true, true, true, true}))
	x, e := s.Compile(ctx, "bicycle", base().From)
	if e != nil || len(x.Policy().Revisions) != 16 {
		t.Fatal("restart policy", e)
	}
	b, e := os.ReadFile(os.Getenv("MAPS_PROBE_OUTPUT") + "/accepted-policy.json")
	if e != nil || !bytes.Equal(b, x.JSON()) {
		t.Fatal("restart lost exact context", e)
	}
	var p Policy
	if json.Unmarshal(b, &p) != nil || p.Epoch != x.Policy().Epoch {
		t.Fatal("epoch lost")
	}
}
