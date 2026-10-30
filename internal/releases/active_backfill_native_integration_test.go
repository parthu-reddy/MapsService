//go:build integration

package releases

import (
	"context"
	"embed"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
)

// These are explicit integration-only schema/worker contracts, not an installed
// migration or historical application. The editor below is the real area store.
//
//go:embed backfill_fixture/*.sql
var activeBackfillFiles embed.FS

const activeBackfillBarrier int64 = 556681678925
const activeBackfillRows = 65536
const activeBackfillBatch = 256

func activeBackfillCode(err error) string {
	var p *pgconn.PgError
	if errors.As(err, &p) {
		return p.Code
	}
	return "unknown"
}

// A stable key cursor and the data effects commit together. Do not SKIP LOCKED:
// advancing over an unprocessed row would permanently omit it on resume.
func activeBackfill(ctx context.Context, c *pgx.Conn, barrier bool) (int, error) {
	tx, err := c.Begin(ctx)
	if err != nil {
		return 0, err
	}
	defer tx.Rollback(context.Background())
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='250ms'; SET LOCAL statement_timeout='1s'`); err != nil {
		return 0, err
	}
	var last string
	if err = tx.QueryRow(ctx, `SELECT last_id::text FROM platform.active_backfill_checkpoint WHERE singleton FOR UPDATE`).Scan(&last); err != nil {
		return 0, err
	}
	rows, err := tx.Query(ctx, `SELECT id::text FROM spatial.area_records WHERE id>$1::uuid ORDER BY id LIMIT $2 FOR UPDATE`, last, activeBackfillBatch)
	if err != nil {
		return 0, err
	}
	ids := []string{}
	for rows.Next() {
		var id string
		if err = rows.Scan(&id); err != nil {
			rows.Close()
			return 0, err
		}
		ids = append(ids, id)
	}
	rows.Close()
	if err = rows.Err(); err != nil {
		return 0, err
	}
	if len(ids) == 0 {
		return 0, tx.Commit(ctx)
	}
	if _, err = tx.Exec(ctx, `UPDATE spatial.area_records SET current_revision_v2=current_revision WHERE id=ANY($1::uuid[]) AND current_revision_v2 IS NULL`, ids); err != nil {
		return 0, err
	}
	if barrier {
		if _, err = tx.Exec(ctx, `SELECT pg_advisory_xact_lock($1)`, activeBackfillBarrier); err != nil {
			return 0, err
		}
	}
	if _, err = tx.Exec(ctx, `UPDATE platform.active_backfill_checkpoint SET last_id=$1::uuid,batches=batches+1,rows_done=rows_done+$2 WHERE singleton`, ids[len(ids)-1], len(ids)); err != nil {
		return 0, err
	}
	return len(ids), tx.Commit(ctx)
}

func TestActiveBackfillHelper(t *testing.T) {
	mode := os.Getenv("MAPS_ACTIVE_BACKFILL")
	if mode == "" {
		t.Skip("owned worker only")
	}
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	defer cancel()
	c, err := pgx.Connect(ctx, dsn(t, "migrator"))
	if err != nil {
		os.Exit(3)
	}
	defer c.Close(context.Background())
	started := time.Now()
	batches := 0
	total := 0
	for {
		n, err := activeBackfill(ctx, c, mode == "barrier")
		if err != nil {
			cause := "database_unavailable"
			if activeBackfillCode(err) == "55P03" {
				cause = "lock_timeout"
			}
			_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"operation": "area_schema_backfill", "stage": "batch", "run_id": os.Getenv("MAPS_BACKFILL_RUN_ID"), "elapsed_ms": time.Since(started).Milliseconds(), "error_kind": cause})
			os.Exit(3)
		}
		if n == 0 {
			break
		}
		batches++
		total += n
	}
	_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"operation": "area_schema_backfill", "stage": "complete", "run_id": os.Getenv("MAPS_BACKFILL_RUN_ID"), "elapsed_ms": time.Since(started).Milliseconds(), "error_kind": "none", "batches": batches, "rows": total})
	os.Exit(0)
}

func TestNativeActiveBackfill(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 110*time.Second)
	defer cancel()
	admin, err := pgx.Connect(ctx, dsn(t, "operator"))
	if err != nil {
		t.Fatal(err)
	}
	defer admin.Close(context.Background())
	mig, err := pgx.Connect(ctx, dsn(t, "migrator"))
	if err != nil {
		t.Fatal(err)
	}
	defer mig.Close(context.Background())
	must := func(err error) {
		t.Helper()
		if err != nil {
			t.Fatal("owned backfill operation", activeBackfillCode(err))
		}
	}
	execute := func(sql string, args ...any) { t.Helper(); _, err := admin.Exec(ctx, sql, args...); must(err) }
	scalar := func(sql string, args ...any) int {
		t.Helper()
		var n int
		must(admin.QueryRow(ctx, sql, args...).Scan(&n))
		return n
	}
	hash := func(sql string, args ...any) string {
		t.Helper()
		var s string
		must(admin.QueryRow(ctx, sql, args...).Scan(&s))
		return s
	}
	spatial, err := pgxpool.New(ctx, dsn(t, "spatial"))
	must(err)
	defer spatial.Close()
	author := principal{"backfill-author", time.Now().Add(time.Hour), true}
	viewer := principal{"backfill-viewer", author.expires, true}
	issuer, subject, _, _ := author.Authority()
	vi, vs, _, _ := viewer.Authority()
	execute(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'editor',true),($3,$4,'viewer',true)`, issuer, subject, vi, vs)
	authority := access.Store{DB: spatial}
	drafts := areas.Store{Authority: authority}
	repo := areas.Repository{Authority: authority}
	doc, err := areas.Decode(strings.NewReader(`{"name":"Owned scale backfill","attributes":{"future":[false,0,null,"ಕನ್ನಡ"]},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`))
	must(err)
	seed, err := drafts.CreateDraft(ctx, author, "active-backfill-seed", doc)
	must(err)
	id := func(n int) string { return fmt.Sprintf("10000000-0000-4000-8000-%012x", n) }
	seedBatch := func(lo, hi int) {
		t.Helper()
		tx, err := admin.Begin(ctx)
		must(err)
		defer tx.Rollback(context.Background())
		_, err = tx.Exec(ctx, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject)
   SELECT ('10000000-0000-4000-8000-'||lpad(to_hex(n),12,'0'))::uuid,'area',$3,$4 FROM generate_series($1::int,$2::int) n`, lo, hi, issuer, subject)
		must(err)
		_, err = tx.Exec(ctx, `INSERT INTO spatial.area_records(id) SELECT id FROM spatial.resource_authorities WHERE id BETWEEN $1::uuid AND $2::uuid`, id(lo), id(hi))
		must(err)
		_, err = tx.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,author_issuer,author_subject)
   SELECT a.id,1,v.document,v.document_sha256,v.author_issuer,v.author_subject FROM spatial.area_records a CROSS JOIN spatial.area_revisions v
   WHERE a.id BETWEEN $1::uuid AND $2::uuid AND v.area_id=$3 AND v.revision=1`, id(lo), id(hi), seed.ResourceID)
		must(err)
		must(tx.Commit(ctx))
	}
	// Tiny first, then the measured scale fixture through the same actual tables.
	seedBatch(1, 8)
	if scalar(`SELECT count(*)::int FROM spatial.area_records WHERE id BETWEEN $1::uuid AND $2::uuid`, id(1), id(8)) != 8 {
		t.Fatal("tiny seed")
	}
	seedBatch(9, activeBackfillRows)
	if scalar(`SELECT count(*)::int FROM spatial.area_records WHERE id BETWEEN $1::uuid AND $2::uuid`, id(1), id(activeBackfillRows)) != activeBackfillRows {
		t.Fatal("scale seed")
	}
	revisionHashSQL := `SELECT encode(sha256(convert_to(string_agg(to_jsonb(v)::text,E'\n' ORDER BY area_id,revision),'UTF8')),'hex') FROM spatial.area_revisions v WHERE revision=1`
	originalRevisions := hash(revisionHashSQL)
	must(authority.Grant(ctx, author, id(activeBackfillRows), 1, vi, vs, []string{"read"}))
	must(authority.Revoke(ctx, author, id(activeBackfillRows), 1, vi, vs))
	aclHashSQL := `SELECT encode(sha256(convert_to(COALESCE(jsonb_agg(to_jsonb(g) ORDER BY to_jsonb(g)::text),'[]'::jsonb)::text,'UTF8')),'hex') FROM spatial.resource_grants g`
	originalACL := hash(aclHashSQL)
	expansion, err := activeBackfillFiles.ReadFile("backfill_fixture/expand.sql")
	must(err)
	expand := func() error {
		tx, err := mig.Begin(ctx)
		if err != nil {
			return err
		}
		defer tx.Rollback(context.Background())
		if _, err = tx.Exec(ctx, string(expansion)); err != nil {
			return err
		}
		return tx.Commit(ctx)
	}
	measurements := map[string]any{}
	t.Run("AtomicExpansionLockRefusalAndServingCompatibility", func(t *testing.T) {
		blocker, err := admin.Begin(ctx)
		must(err)
		defer blocker.Rollback(context.Background())
		_, err = blocker.Exec(ctx, `SELECT id FROM spatial.area_records LIMIT 1`)
		must(err)
		start := time.Now()
		err = expand()
		elapsed := time.Since(start)
		if activeBackfillCode(err) != "55P03" || elapsed > 2*time.Second {
			t.Fatal("expansion lock budget", activeBackfillCode(err), elapsed)
		}
		if scalar(`SELECT count(*)::int FROM information_schema.columns WHERE table_schema='spatial' AND table_name='area_records' AND column_name='current_revision_v2'`) != 0 || scalar(`SELECT count(*)::int FROM pg_class WHERE relname IN('active_backfill_checkpoint','active_backfill_revision_v2')`) != 0 {
			t.Fatal("aborted expansion leaked")
		}
		_, err = repo.Get(ctx, author, id(activeBackfillRows))
		must(err)
		must(blocker.Rollback(ctx))
		must(expand())
		measurements["expansion_lock_refusal_ms"] = elapsed.Milliseconds()
	})
	if t.Failed() {
		return
	}
	t.Run("KilledBatchRollbackActualEditorAndLockBudget", func(t *testing.T) {
		n, err := activeBackfill(ctx, mig, false)
		must(err)
		if n != activeBackfillBatch {
			t.Fatal("batch size")
		}
		barrier, err := admin.Begin(ctx)
		must(err)
		defer barrier.Rollback(context.Background())
		_, err = barrier.Exec(ctx, `SELECT pg_advisory_xact_lock($1)`, activeBackfillBarrier)
		must(err)
		child := exec.CommandContext(ctx, os.Args[0], "-test.run=^TestActiveBackfillHelper$", "-test.timeout=50s")
		child.Env = append(os.Environ(), "MAPS_ACTIVE_BACKFILL=barrier", "MAPS_BACKFILL_RUN_ID=kill-first")
		child.Stdout = os.Stdout
		child.Stderr = os.Stderr
		must(child.Start())
		defer func() { _ = child.Process.Kill(); _ = child.Wait() }()
		until := time.Now().Add(3 * time.Second)
		for scalar(`SELECT count(*)::int FROM pg_locks WHERE locktype='advisory' AND NOT granted AND objid=$1`, activeBackfillBarrier&0xffffffff) != 1 {
			if time.Now().After(until) {
				t.Fatal("worker never reached batch barrier")
			}
			time.Sleep(5 * time.Millisecond)
		}
		// Actual area-store write on another row, while the worker holds 256 rows.
		start := time.Now()
		receipt, err := repo.Archive(ctx, author, id(activeBackfillRows), 1, "backfill-concurrent-edit")
		must(err)
		latency := time.Since(start)
		if latency > 1500*time.Millisecond || receipt.Revision != 2 {
			t.Fatal("editor latency/revision", latency)
		}
		must(child.Process.Kill())
		_ = child.Wait()
		must(barrier.Rollback(ctx))
		if scalar(`SELECT rows_done FROM platform.active_backfill_checkpoint`) != 256 || scalar(`SELECT count(*)::int FROM spatial.area_records WHERE id BETWEEN $1::uuid AND $2::uuid AND current_revision_v2 IS NOT NULL`, id(257), id(512)) != 0 {
			t.Fatal("killed batch leaked data or checkpoint")
		}
		blocker, err := admin.Begin(ctx)
		must(err)
		defer blocker.Rollback(context.Background())
		_, err = blocker.Exec(ctx, `SELECT id FROM spatial.area_records WHERE id=$1 FOR UPDATE`, id(257))
		must(err)
		start = time.Now()
		_, err = activeBackfill(ctx, mig, false)
		elapsed := time.Since(start)
		if activeBackfillCode(err) != "55P03" || elapsed > 2*time.Second {
			t.Fatal("backfill lock bound", activeBackfillCode(err), elapsed)
		}
		if scalar(`SELECT rows_done FROM platform.active_backfill_checkpoint`) != 256 {
			t.Fatal("lock refusal advanced checkpoint")
		}
		// A real store write still succeeds after the aborted worker transaction.
		_, err = repo.Restore(ctx, author, id(activeBackfillRows), 2, "backfill-after-abort")
		must(err)
		must(blocker.Rollback(ctx))
		measurements["editor_write_ms"] = latency.Milliseconds()
		measurements["backfill_lock_refusal_ms"] = elapsed.Milliseconds()
	})
	if t.Failed() {
		return
	}
	t.Run("FreshProcessResumeFullOracleAndIdempotentReplay", func(t *testing.T) {
		child := exec.CommandContext(ctx, os.Args[0], "-test.run=^TestActiveBackfillHelper$", "-test.timeout=50s")
		child.Env = append(os.Environ(), "MAPS_ACTIVE_BACKFILL=resume", "MAPS_BACKFILL_RUN_ID=resume-second")
		output, err := child.CombinedOutput()
		if err != nil {
			t.Fatalf("resume failed: %s", output)
		}
		t.Log(string(output))
		if scalar(`SELECT count(*)::int FROM spatial.area_records WHERE current_revision_v2 IS NULL OR current_revision_v2<>current_revision`) != 0 {
			t.Fatal("missing/partial logical value")
		}
		if scalar(`SELECT count(*)::int FROM spatial.area_records a JOIN spatial.resource_authorities r ON r.id=a.id WHERE a.current_revision_v2<>r.revision`) != 0 {
			t.Fatal("revision oracle")
		}
		if scalar(`SELECT rows_done FROM platform.active_backfill_checkpoint`) != activeBackfillRows+1 || scalar(`SELECT batches FROM platform.active_backfill_checkpoint`) != 257 {
			t.Fatal("checkpoint coverage")
		}
		before := rollbackUserTables(t, ctx, admin)
		n, err := activeBackfill(ctx, mig, false)
		must(err)
		a, _ := json.Marshal(before)
		b, _ := json.Marshal(rollbackUserTables(t, ctx, admin))
		if n != 0 || string(a) != string(b) {
			t.Fatal("replay changed user rows")
		}
		if hash(revisionHashSQL) != originalRevisions || hash(aclHashSQL) != originalACL {
			t.Fatal("backfill changed immutable values/ACLs")
		}
		if _, err = repo.Get(ctx, viewer, id(activeBackfillRows)); !errors.Is(err, access.ErrNotFound) && !errors.Is(err, access.ErrDenied) {
			t.Fatal("revoked ACL reopened")
		}
		retry, err := repo.Archive(ctx, author, id(activeBackfillRows), 1, "backfill-concurrent-edit")
		must(err)
		if retry.Revision != 2 {
			t.Fatal("lost acknowledged receipt")
		}
		if scalar(`SELECT count(*)::int FROM spatial.area_revisions WHERE area_id=$1`, id(activeBackfillRows)) != 3 {
			t.Fatal("duplicate/missing editor history")
		}
		// Future inserts and old-store head updates get the new representation
		// atomically, including UUIDs behind the completed cursor.
		added, err := drafts.CreateDraft(ctx, author, "active-backfill-after", doc)
		must(err)
		if scalar(`SELECT count(*)::int FROM spatial.area_records WHERE id=$1 AND current_revision_v2=1`, added.ResourceID) != 1 {
			t.Fatal("post-backfill insert")
		}
		service, err := pgx.Connect(ctx, dsn(t, "spatial"))
		must(err)
		defer service.Close(context.Background())
		for _, sql := range []string{`UPDATE platform.active_backfill_checkpoint SET rows_done=0`, `UPDATE spatial.area_records SET current_revision_v2=0`} {
			if _, err = service.Exec(ctx, sql); activeBackfillCode(err) != "42501" {
				t.Fatal("backfill privilege leak", activeBackfillCode(err))
			}
		}
		measurements["rows_backfilled"] = activeBackfillRows + 1
		measurements["committed_batches"] = 257
	})
	if t.Failed() {
		return
	}
	bytes := scalar(`SELECT pg_total_relation_size('spatial.area_records')::int+pg_total_relation_size('spatial.area_revisions')::int`)
	proof := map[string]any{"status": "passed", "scenario_id": "P13-T021", "workload_rows": activeBackfillRows, "batch_rows": activeBackfillBatch, "lock_timeout_ms": 250, "statement_timeout_ms": 1000, "measurements": measurements, "area_tables_bytes": bytes, "original_revision_rows_sha256": originalRevisions, "original_acl_sha256": originalACL, "worker_killed_before_commit": true, "checkpoint_and_rows_atomic": true, "fresh_process_resume": true, "full_independent_value_oracle": true, "replay_no_effect": true, "actual_area_store_edits": true, "no_installed_migration_change": true, "scope": "Owned actual area-schema scale backfill; test-only additive representation and worker. No prior/new application overlap, Java/UI, deployed rated capacity or source admission claim."}
	raw, _ := json.MarshalIndent(proof, "", "  ")
	must(os.WriteFile("/proof/active-backfill.json", raw, 0600))
}

func TestNativeActiveBackfillRecovery(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	c, err := pgx.Connect(ctx, dsn(t, "operator"))
	if err != nil {
		t.Fatal("restart connection")
	}
	defer c.Close(context.Background())
	var n int
	for _, sql := range []string{`SELECT count(*)::int FROM spatial.area_records WHERE current_revision_v2 IS NULL OR current_revision_v2<>current_revision`, `SELECT count(*)::int FROM spatial.area_records a JOIN spatial.resource_authorities r ON r.id=a.id WHERE current_revision_v2<>r.revision`} {
		if err = c.QueryRow(ctx, sql).Scan(&n); err != nil || n != 0 {
			t.Fatal("restart full value oracle")
		}
	}
	if err = c.QueryRow(ctx, `SELECT rows_done FROM platform.active_backfill_checkpoint`).Scan(&n); err != nil || n != activeBackfillRows+1 {
		t.Fatal("restart checkpoint")
	}
	raw, err := os.ReadFile("/proof/active-backfill.json")
	if err != nil {
		t.Fatal(err)
	}
	var proof map[string]any
	if json.Unmarshal(raw, &proof) != nil {
		t.Fatal("proof")
	}
	proof["database_process_restart_passed"] = true
	raw, _ = json.MarshalIndent(proof, "", "  ")
	if os.WriteFile("/proof/active-backfill-restart.json", raw, 0600) != nil {
		t.Fatal("restart receipt")
	}
}
