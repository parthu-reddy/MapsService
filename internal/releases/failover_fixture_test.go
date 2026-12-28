//go:build integration

package releases

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/platform/digest"
)

// Separate from physical PITR: this fixture calls the existing repository while
// its real primary is killed. Only the runner's owned internal database is used.
func failoverRepository(t *testing.T, ctx context.Context, phase string) areas.Repository {
	t.Helper()
	c, e := pgxpool.ParseConfig(dsn(t, "spatial"))
	if e != nil {
		t.Fatal("owned spatial configuration")
	}
	c.MaxConns = 2
	c.ConnConfig.RuntimeParams["application_name"] = "maps-failover-" + phase
	c.ConnConfig.RuntimeParams["synchronous_commit"] = "remote_apply"
	p, e := pgxpool.NewWithConfig(ctx, c)
	if e != nil {
		t.Fatal("owned spatial connection")
	}
	t.Cleanup(p.Close)
	v, e := areas.NewCandidateValidator(ctx, p, "98000000-0000-4000-8000-000000000001", "synthetic")
	if e != nil {
		t.Fatal("owned coverage validation")
	}
	return areas.Repository{Authority: access.Store{DB: p}, Validator: v}
}

func failoverDocument(t *testing.T, phase string) areas.Document {
	t.Helper()
	d, e := areas.Decode(strings.NewReader(`{"name":"Failover ` + phase + `","attributes":{"zero":0,"literal":"<script>inert</script>"},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`))
	if e != nil {
		t.Fatal("independent failover document")
	}
	return d
}

func failoverRecord(t *testing.T, name string, value any) {
	t.Helper()
	raw, e := json.MarshalIndent(value, "", "  ")
	if e != nil || os.WriteFile(os.Getenv("MAPS_FAILOVER_OUTPUT")+"/"+name+".json", raw, 0600) != nil {
		t.Fatal("owned failover evidence")
	}
}

func TestNativeFailoverWrite(t *testing.T) {
	requireOwned(t)
	phase := os.Getenv("MAPS_FAILOVER_PHASE")
	if phase != "ack" && phase != "committed" && phase != "uncommitted" {
		t.Fatal("bounded failover phase")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	repo := failoverRepository(t, ctx, phase)
	started := time.Now().UTC()
	r, e := repo.Create(ctx, principal{"upgrade-author", time.Now().Add(time.Hour), true}, "failover-key-"+phase, failoverDocument(t, phase))
	wantError := phase != "ack"
	kind := "none"
	if e != nil {
		kind = "database_unavailable"
		if errors.Is(e, context.DeadlineExceeded) {
			kind = "deadline"
		}
	}
	failoverRecord(t, phase, map[string]any{"phase": phase, "started_at_utc": started.Format(time.RFC3339Nano), "finished_at_utc": time.Now().UTC().Format(time.RFC3339Nano), "elapsed_ms": time.Since(started).Milliseconds(), "acknowledged": e == nil, "receipt": r, "error_kind": kind})
	if (e != nil) != wantError {
		t.Fatal("unexpected failover acknowledgement outcome")
	}
}

func TestNativeFailoverObserve(t *testing.T) {
	ctx, admin := backupAdmin(t)
	var visible int
	if admin.QueryRow(ctx, `SELECT count(*) FROM spatial.area_revisions WHERE document->>'name'='Failover committed'`).Scan(&visible) != nil || visible != 0 {
		t.Fatal("synchronous wait visibility assumption changed")
	}
	failoverRecord(t, "committed-state", map[string]any{"tables_sha256": rollbackUserTables(t, ctx, admin), "observed_at_utc": time.Now().UTC().Format(time.RFC3339Nano)})
}

func TestNativeFailoverRetryAndVerify(t *testing.T) {
	ctx, admin := backupAdmin(t)
	var prior struct {
		Tables map[string]string `json:"tables_sha256"`
	}
	raw, e := os.ReadFile(os.Getenv("MAPS_FAILOVER_OUTPUT") + "/committed-state.json")
	if e != nil || json.Unmarshal(raw, &prior) != nil || len(prior.Tables) < 50 {
		t.Fatal("independent original committed checkpoint")
	}
	actual := rollbackUserTables(t, ctx, admin)
	// A transaction waiting for synchronous acknowledgement still retains its
	// locks and is invisible to other primary snapshots. Replay on promotion
	// legitimately exposes that committed-but-unacknowledged transaction. Remove
	// only that independently named new resource when comparing the original
	// primary's visible state; every prior row in all55tables must remain exact.
	var pendingID string
	if admin.QueryRow(ctx, `SELECT area_id::text FROM spatial.area_revisions WHERE document->>'name'='Failover committed'`).Scan(&pendingID) != nil {
		t.Fatal("committed WAL was not replayed")
	}
	predicates := map[string]string{"spatial.area_records": "t.id<>$1::uuid", "spatial.area_revisions": "t.area_id<>$1::uuid", "spatial.resource_authorities": "t.id<>$1::uuid", "spatial.permission_events": "t.resource_id<>$1::uuid", "spatial.mutation_outbox": "t.resource_id<>$1::uuid", "spatial.mutation_receipts": "t.event_id NOT IN(SELECT id FROM spatial.permission_events WHERE resource_id=$1::uuid)"}
	normalized := map[string]string{}
	for name, want := range prior.Tables {
		hash := actual[name]
		if predicate, ok := predicates[name]; ok {
			parts := strings.Split(name, ".")
			var content string
			if admin.QueryRow(ctx, `SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),'[]'::jsonb)::text FROM `+pgx.Identifier{parts[0], parts[1]}.Sanitize()+` t WHERE `+predicate, pendingID).Scan(&content) != nil {
				t.Fatal("prior visible state comparison")
			}
			hash = digest.Hex([]byte(content))
		}
		normalized[name] = hash
		if hash != want {
			failoverRecord(t, "state-mismatch", map[string]any{"table": name, "original_sha256": want, "promoted_sha256": actual[name], "without_new_ambiguous_resource_sha256": hash})
			t.Fatal("promoted standby changed original acknowledged state", name)
		}
	}
	var recovering bool
	if admin.QueryRow(ctx, `SELECT pg_is_in_recovery()`).Scan(&recovering) != nil || recovering {
		t.Fatal("standby was not promoted")
	}
	repo := failoverRepository(t, ctx, "verify")
	author := principal{"upgrade-author", time.Now().Add(time.Hour), true}
	viewer := principal{"upgrade-viewer", author.expires, true}
	results := map[string]any{}
	for _, phase := range []string{"ack", "committed", "uncommitted"} {
		key := "failover-key-" + phase
		doc := failoverDocument(t, phase)
		first, e := repo.Create(ctx, author, key, doc)
		if e != nil || first.ResourceID == "" {
			t.Fatal("keyed retry unavailable")
		}
		before := rollbackUserTables(t, ctx, admin)
		second, e := repo.Create(ctx, author, key, doc)
		if e != nil || first != second {
			t.Fatal("retry is not the same logical receipt")
		}
		a, _ := json.Marshal(before)
		b, _ := json.Marshal(rollbackUserTables(t, ctx, admin))
		if string(a) != string(b) {
			t.Fatal("retry changed a user table")
		}
		snapshot, e := repo.Get(ctx, author, first.ResourceID)
		var document map[string]any
		if e != nil || snapshot.Revision != 1 || json.Unmarshal(snapshot.Document, &document) != nil || document["name"] != "Failover "+phase {
			t.Fatal("retried document or revision changed")
		}
		if _, e = repo.Get(ctx, viewer, first.ResourceID); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("unauthorised fallback disclosed a private area")
		}
		var records, revisions, events, outbox, receipts int
		e = admin.QueryRow(ctx, `SELECT (SELECT count(*) FROM spatial.area_records WHERE id=$1),(SELECT count(*) FROM spatial.area_revisions WHERE area_id=$1),(SELECT count(*) FROM spatial.permission_events WHERE resource_id=$1),(SELECT count(*) FROM spatial.mutation_outbox WHERE resource_id=$1),(SELECT count(*) FROM spatial.mutation_receipts r JOIN spatial.permission_events e ON e.id=r.event_id WHERE e.resource_id=$1)`, first.ResourceID).Scan(&records, &revisions, &events, &outbox, &receipts)
		if e != nil || records != 1 || revisions != 1 || events != 1 || outbox != 1 || receipts != 1 {
			t.Fatal("duplicate or missing area/revision/audit/outbox/receipt")
		}
		results[phase] = map[string]any{"receipt": first, "records": records, "revisions": revisions, "events": events, "outbox": outbox, "receipts": receipts, "denied_other_actor": true, "retry_all_tables_unchanged": true}
	}
	failoverRecord(t, "verification", map[string]any{"pre_failure_committed_tables": len(prior.Tables), "all_pre_failure_acknowledged_state_preserved": true, "primary_visible_state_sha256": prior.Tables, "promoted_without_new_ambiguous_resource_sha256": normalized, "committed_unacknowledged_resource": pendingID, "results": results, "final_tables_sha256": rollbackUserTables(t, ctx, admin), "verified_at_utc": time.Now().UTC().Format(time.RFC3339Nano), "scope": "Real current Maps stores and authority with fixed fixture principals. Original primary visible rows remain exact; independently named committed-but-unacknowledged WAL adds one new area on promotion. No Java identity or deployed HA claim."})
}
