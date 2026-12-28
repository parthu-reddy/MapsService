//go:build integration

package database

import (
	"bufio"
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
	"mapsservice.local/maps/internal/platform/digest"
)

// These consumers are frozen test-only SQL contracts, not past product builds.
//
//go:embed upgrade_fixture/*.sql
var upgradeFiles embed.FS

const oldConsumerLock int64 = 556681678923
const backfillBarrier int64 = 556681678924

func rollingDSN(name string) string {
	b, e := os.ReadFile("/secrets/" + name + "_dsn")
	if e != nil {
		panic("owned DSN missing")
	}
	return strings.TrimSpace(string(b))
}
func rollingConn(ctx context.Context, name string) (*pgx.Conn, error) {
	return pgx.Connect(ctx, rollingDSN(name))
}
func pgcode(e error) string {
	var p *pgconn.PgError
	if errors.As(e, &p) {
		return p.Code
	}
	return ""
}

type rollingRequest struct {
	ID           int
	Revision     int
	Owner, Label string
}
type rollingResponse struct {
	Status   string
	Revision int
	Payload  json.RawMessage
}

// TestRollingConsumerHelper is a bounded independent process with a private DB
// identity. JSON commands model two explicit SQL versions; no HTTP journey claim.
func TestRollingConsumerHelper(t *testing.T) {
	mode := os.Getenv("MAPS_ROLLING_HELPER")
	if mode == "" {
		t.Skip("owned subprocess only")
	}
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		os.Exit(3)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	c, e := rollingConn(ctx, "spatial")
	if e != nil {
		os.Exit(3)
	}
	defer c.Close(context.Background())
	version := 1
	if mode == "new" {
		version = 2
	}
	if version == 1 {
		if _, e = c.Exec(ctx, `SELECT pg_advisory_lock_shared($1)`, oldConsumerLock); e != nil {
			os.Exit(3)
		}
	}
	var floor int
	if e = c.QueryRow(ctx, `SELECT minimum_app FROM spatial.upgrade_policy`).Scan(&floor); e != nil || version < floor {
		fmt.Println(`{"Status":"incompatible"}`)
		os.Exit(4)
	}
	fmt.Println(`{"Status":"ready"}`)
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 4096), 8192)
	for scanner.Scan() {
		var q rollingRequest
		if json.Unmarshal(scanner.Bytes(), &q) != nil {
			os.Exit(3)
		}
		r := rollingResponse{Status: "failed"}
		tx, e := c.Begin(ctx)
		if e != nil {
			os.Exit(3)
		}
		// Gate and write share a transaction; a floor change cannot race this request.
		if e = tx.QueryRow(ctx, `SELECT minimum_app FROM spatial.upgrade_policy FOR SHARE`).Scan(&floor); e == nil && version >= floor {
			column := "label"
			if version == 2 {
				column = "display"
			}
			if q.Label == "" {
				e = tx.QueryRow(ctx, `SELECT revision,payload FROM spatial.upgrade_content WHERE id=$1 AND owner=$2`, q.ID, q.Owner).Scan(&r.Revision, &r.Payload)
			} else {
				set := column + `=$3`
				if version == 2 && floor == 1 {
					set = `label=$3,display=$3`
				}
				e = tx.QueryRow(ctx, `UPDATE spatial.upgrade_content SET `+set+`,revision=revision+1 WHERE id=$1 AND owner=$2 AND revision=$4 RETURNING revision,payload`, q.ID, q.Owner, q.Label, q.Revision).Scan(&r.Revision, &r.Payload)
				if e == nil {
					_, e = tx.Exec(ctx, `INSERT INTO spatial.upgrade_history VALUES($1,$2,$3)`, q.ID, r.Revision, r.Payload)
				}
			}
		} else {
			e = errors.New("incompatible")
		}
		if e == nil {
			e = tx.Commit(ctx)
		} else {
			_ = tx.Rollback(ctx)
		}
		if e == nil {
			r.Status = "ok"
		}
		_ = json.NewEncoder(os.Stdout).Encode(r)
	}
	os.Exit(0)
}

func backfill(ctx context.Context, c *pgx.Conn, barrier bool) (int, error) {
	tx, e := c.Begin(ctx)
	if e != nil {
		return 0, e
	}
	defer tx.Rollback(context.Background())
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='250ms';SET LOCAL statement_timeout='1s'`); e != nil {
		return 0, e
	}
	var last int
	if e = tx.QueryRow(ctx, `SELECT last_id FROM spatial.upgrade_checkpoint FOR UPDATE`).Scan(&last); e != nil {
		return 0, e
	}
	rows, e := tx.Query(ctx, `SELECT id FROM spatial.upgrade_content WHERE id>$1 ORDER BY id LIMIT 2 FOR UPDATE`, last)
	if e != nil {
		return 0, e
	}
	ids := []int{}
	for rows.Next() {
		var n int
		if e = rows.Scan(&n); e != nil {
			rows.Close()
			return 0, e
		}
		ids = append(ids, n)
	}
	rows.Close()
	if e = rows.Err(); e != nil {
		return 0, e
	}
	for _, id := range ids {
		if _, e = tx.Exec(ctx, `UPDATE spatial.upgrade_content SET display=label WHERE id=$1 AND display IS NULL`, id); e != nil {
			return 0, e
		}
		last = id
	}
	if barrier {
		if _, e = tx.Exec(ctx, `SELECT pg_advisory_xact_lock($1)`, backfillBarrier); e != nil {
			return 0, e
		}
	}
	if _, e = tx.Exec(ctx, `UPDATE spatial.upgrade_checkpoint SET last_id=$1`, last); e != nil {
		return 0, e
	}
	return len(ids), tx.Commit(ctx)
}
func TestRollingBackfillHelper(t *testing.T) {
	if os.Getenv("MAPS_ROLLING_BACKFILL") != "owned-disposable" {
		t.Skip("owned subprocess only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	c, e := rollingConn(ctx, "migrator")
	if e != nil {
		os.Exit(3)
	}
	defer c.Close(context.Background())
	if _, e = backfill(ctx, c, true); e != nil {
		os.Exit(3)
	}
	os.Exit(0)
}

type consumer struct {
	cmd    *exec.Cmd
	input  *json.Encoder
	output *json.Decoder
}

func startConsumer(t *testing.T, mode string, want string) *consumer {
	t.Helper()
	cmd := exec.Command(os.Args[0], "-test.run=^TestRollingConsumerHelper$", "-test.timeout=35s")
	cmd.Env = append(os.Environ(), "MAPS_ROLLING_HELPER="+mode)
	in, e := cmd.StdinPipe()
	if e != nil {
		t.Fatal(e)
	}
	out, e := cmd.StdoutPipe()
	if e != nil {
		t.Fatal(e)
	}
	cmd.Stderr = os.Stderr
	if e = cmd.Start(); e != nil {
		t.Fatal(e)
	}
	c := &consumer{cmd, json.NewEncoder(in), json.NewDecoder(out)}
	var r rollingResponse
	if e = c.output.Decode(&r); e != nil || r.Status != want {
		_ = cmd.Process.Kill()
		_ = cmd.Wait()
		t.Fatal("consumer startup", r, e)
	}
	t.Cleanup(func() { _ = in.Close(); _ = cmd.Process.Kill(); _ = cmd.Wait() })
	return c
}
func (c *consumer) request(t *testing.T, q rollingRequest, want string) rollingResponse {
	t.Helper()
	if e := c.input.Encode(q); e != nil {
		t.Fatal(e)
	}
	var r rollingResponse
	if e := c.output.Decode(&r); e != nil || r.Status != want {
		t.Fatal("consumer request", r, e)
	}
	return r
}

func TestNativeRollingUpgrade(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use make database-upgrade-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 95*time.Second)
	defer cancel()
	admin, e := rollingConn(ctx, "operator")
	if e != nil {
		t.Fatal(e)
	}
	defer admin.Close(context.Background())
	must := func(e error) {
		t.Helper()
		if e != nil {
			t.Fatal(e)
		}
	}
	execute := func(sql string, args ...any) { t.Helper(); _, e := admin.Exec(ctx, sql, args...); must(e) }
	scalar := func(sql string, args ...any) int {
		t.Helper()
		var n int
		must(admin.QueryRow(ctx, sql, args...).Scan(&n))
		return n
	}
	must(Bootstrap(ctx, admin))
	_, e = Migrate(ctx, admin)
	must(e)
	for _, name := range []string{"migrator", "spatial", "routing", "martin"} {
		cfg, e := pgx.ParseConfig(rollingDSN(name))
		must(e)
		var sql string
		must(admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.User, cfg.Password).Scan(&sql))
		execute(sql)
		execute(`GRANT maps_` + name + ` TO ` + pgx.Identifier{cfg.User}.Sanitize())
	}
	mig, e := rollingConn(ctx, "migrator")
	must(e)
	defer mig.Close(context.Background())
	catalogue, e := load(files)
	must(e)
	appendPhase := func(name string) []migration {
		raw, e := upgradeFiles.ReadFile("upgrade_fixture/" + name + ".sql")
		must(e)
		v := len(catalogue) + 1
		catalogue = append(catalogue, migration{v, fmt.Sprintf("%04d_upgrade_%s.sql", v, name), string(raw), digest.Hex(raw)})
		return catalogue
	}
	appendPhase("prepare")
	_, e = apply(ctx, mig, catalogue)
	must(e)
	execute(`INSERT INTO spatial.upgrade_content SELECT n,'Old '||n,1,'alice',jsonb_build_object('new_field',jsonb_build_array(false,0,null,'ಕನ್ನಡ')) FROM generate_series(1,5) n`)
	// Lock the policy row only via the existing column, with no privilege over its floor.
	execute(`ALTER TABLE spatial.upgrade_policy ADD COLUMN lock_guard boolean NOT NULL DEFAULT false CHECK(NOT lock_guard);GRANT UPDATE(lock_guard) ON spatial.upgrade_policy TO maps_spatial`)
	old := startConsumer(t, "old", "ready")
	t.Run("ExpandLockBudgetAndAtomicAbort", func(t *testing.T) {
		blocker, e := admin.Begin(ctx)
		must(e)
		defer blocker.Rollback(ctx)
		_, e = blocker.Exec(ctx, `SELECT * FROM spatial.upgrade_content`)
		must(e)
		appendPhase("expand")
		at := time.Now()
		_, e = apply(ctx, mig, catalogue)
		elapsed := time.Since(at)
		if pgcode(e) != "55P03" || elapsed > 2*time.Second {
			t.Fatal("DDL lock bound", e, elapsed)
		}
		if scalar(`SELECT count(*)::int FROM information_schema.columns WHERE table_schema='spatial' AND table_name='upgrade_content' AND column_name='display'`) != 0 || scalar(`SELECT max(version) FROM maps_migrations.versions`) != len(catalogue)-1 {
			t.Fatal("failed expansion leaked")
		}
		must(blocker.Rollback(ctx))
		_, e = apply(ctx, mig, catalogue)
		must(e)
		t.Log("DDL lock refusal ms", elapsed.Milliseconds())
	})
	if t.Failed() {
		return
	}
	newer := startConsumer(t, "new", "ready")
	t.Run("IncompleteBackfillBlocksContractWithoutOldConsumer", func(t *testing.T) {
		_ = old.cmd.Process.Kill()
		_ = old.cmd.Wait()
		raw, e := upgradeFiles.ReadFile("upgrade_fixture/contract.sql")
		must(e)
		v := len(catalogue) + 1
		candidate := append(append([]migration{}, catalogue...), migration{v, fmt.Sprintf("%04d_upgrade_contract.sql", v), string(raw), digest.Hex(raw)})
		deadline := time.Now().Add(2 * time.Second)
		for {
			_, e = apply(ctx, mig, candidate)
			var p *pgconn.PgError
			if errors.As(e, &p) && p.Code == "55000" && p.Message == "backfill incomplete" {
				break
			}
			if time.Now().After(deadline) {
				t.Fatal("incomplete backfill was not isolated", e)
			}
			time.Sleep(10 * time.Millisecond)
		}
		if scalar(`SELECT minimum_app FROM spatial.upgrade_policy`) != 1 || scalar(`SELECT max(version) FROM maps_migrations.versions`) != len(catalogue) {
			t.Fatal("failed contract changed policy/history")
		}
	})
	if t.Failed() {
		return
	}
	old = startConsumer(t, "old", "ready")
	t.Run("OldNewOverlapRevisionACLAndFuturePayload", func(t *testing.T) {
		r := old.request(t, rollingRequest{1, 1, "alice", "old writer"}, "ok")
		if r.Revision != 2 || !strings.Contains(string(r.Payload), "new_field") {
			t.Fatal("future field dropped")
		}
		newer.request(t, rollingRequest{1, 1, "alice", "stale"}, "failed")
		newer.request(t, rollingRequest{1, 2, "mallory", "denied"}, "failed")
		newer.request(t, rollingRequest{1, 2, "alice", "new writer"}, "ok")
		old.request(t, rollingRequest{1, 0, "alice", ""}, "ok")
		if scalar(`SELECT count(*)::int FROM spatial.upgrade_history WHERE id=1`) != 2 || scalar(`SELECT count(*)::int FROM spatial.upgrade_content WHERE id=1 AND label=display AND revision=3`) != 1 {
			t.Fatal("overlap lost or partial write")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("BackfillKillResumeAndConcurrentEditorLockBudget", func(t *testing.T) {
		n, e := backfill(ctx, mig, false)
		must(e)
		if n != 2 {
			t.Fatal(n)
		}
		barrier, e := admin.Begin(ctx)
		must(e)
		defer barrier.Rollback(ctx)
		_, e = barrier.Exec(ctx, `SELECT pg_advisory_xact_lock($1)`, backfillBarrier)
		must(e)
		child := exec.CommandContext(ctx, os.Args[0], "-test.run=^TestRollingBackfillHelper$", "-test.timeout=25s")
		child.Env = append(os.Environ(), "MAPS_ROLLING_BACKFILL=owned-disposable")
		must(child.Start())
		defer func() { _ = child.Process.Kill(); _ = child.Wait() }()
		deadline := time.Now().Add(4 * time.Second)
		for scalar(`SELECT count(*)::int FROM pg_locks WHERE locktype='advisory' AND NOT granted`) != 1 {
			if time.Now().After(deadline) {
				t.Fatal("backfill did not reach barrier")
			}
			time.Sleep(10 * time.Millisecond)
		}
		at := time.Now()
		old.request(t, rollingRequest{5, 1, "alice", "write during backfill"}, "ok")
		latency := time.Since(at)
		if latency > 1500*time.Millisecond {
			t.Fatal("unrelated editor blocked", latency)
		}
		must(child.Process.Kill())
		_ = child.Wait()
		must(barrier.Rollback(ctx))
		if scalar(`SELECT last_id FROM spatial.upgrade_checkpoint`) != 2 || scalar(`SELECT count(*)::int FROM spatial.upgrade_content WHERE id IN(3,4) AND display IS NOT NULL`) != 0 {
			t.Fatal("killed batch leaked checkpoint/data")
		}
		blocker, e := admin.Begin(ctx)
		must(e)
		_, e = blocker.Exec(ctx, `SELECT * FROM spatial.upgrade_content WHERE id=3 FOR UPDATE`)
		must(e)
		at = time.Now()
		_, e = backfill(ctx, mig, false)
		elapsed := time.Since(at)
		if pgcode(e) != "55P03" || elapsed > 2*time.Second {
			t.Fatal("backfill lock bound", e, elapsed)
		}
		must(blocker.Rollback(ctx))
		for {
			n, e = backfill(ctx, mig, false)
			must(e)
			if n == 0 {
				break
			}
		}
		n, e = backfill(ctx, mig, false)
		must(e)
		if n != 0 || scalar(`SELECT count(*)::int FROM spatial.upgrade_content WHERE display IS NULL OR label<>display`) != 0 || scalar(`SELECT last_id FROM spatial.upgrade_checkpoint`) != 5 {
			t.Fatal("resume/replay incomplete")
		}
		t.Log("concurrent editor ms", latency.Milliseconds(), "backfill lock refusal ms", elapsed.Milliseconds())
	})
	if t.Failed() {
		return
	}
	t.Run("ContractBlocksLiveOldAndUnsafeDowngrade", func(t *testing.T) {
		appendPhase("contract")
		_, e = apply(ctx, mig, catalogue)
		if pgcode(e) != "55000" {
			t.Fatal("contract while old live", e)
		}
		if scalar(`SELECT minimum_app FROM spatial.upgrade_policy`) != 1 {
			t.Fatal("failed contract leaked")
		}
		_ = old.cmd.Process.Kill()
		_ = old.cmd.Wait()
		deadline := time.Now().Add(2 * time.Second)
		for {
			_, e = apply(ctx, mig, catalogue)
			if e == nil {
				break
			}
			if pgcode(e) != "55000" || time.Now().After(deadline) {
				t.Fatal("contract", e)
			}
			time.Sleep(10 * time.Millisecond)
		}
		newer.request(t, rollingRequest{2, 1, "alice", "after contract"}, "ok")
		startConsumer(t, "old", "incompatible")
		// The actual old embedded migrator refuses future fixture versions; it never
		// edits history or attempts a destructive down migration.
		before := scalar(`SELECT count(*)::int FROM maps_migrations.versions`)
		if _, e = Migrate(ctx, mig); e == nil {
			t.Fatal("unsafe migrator downgrade")
		}
		if scalar(`SELECT count(*)::int FROM maps_migrations.versions`) != before {
			t.Fatal("downgrade changed history")
		}
		if scalar(`SELECT count(*)::int FROM spatial.upgrade_content WHERE payload->'new_field'=jsonb_build_array(false,0,null,'ಕನ್ನಡ')`) != 5 {
			t.Fatal("payload truncated")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("LeastPrivilegeAndDurableSeed", func(t *testing.T) {
		c, e := rollingConn(ctx, "spatial")
		must(e)
		defer c.Close(context.Background())
		for _, sql := range []string{`UPDATE spatial.upgrade_policy SET minimum_app=1`, `DELETE FROM spatial.upgrade_history`, `ALTER TABLE spatial.upgrade_content DROP COLUMN payload`, `DELETE FROM maps_migrations.versions`} {
			if _, e = c.Exec(ctx, sql); pgcode(e) != "42501" {
				t.Fatal("privilege leak", e)
			}
		}
		execute(`COMMENT ON TABLE spatial.upgrade_content IS 'owned completed upgrade rehearsal'`)
	})
}
func TestNativeRollingRecovery(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("owned only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	c, e := rollingConn(ctx, "operator")
	if e != nil {
		t.Fatal(e)
	}
	defer c.Close(context.Background())
	var n int
	if e = c.QueryRow(ctx, `SELECT count(*)::int FROM spatial.upgrade_content WHERE display IS NOT NULL AND payload ? 'new_field'`).Scan(&n); e != nil || n != 5 {
		t.Fatal("restart content", n, e)
	}
	if e = c.QueryRow(ctx, `SELECT minimum_app FROM spatial.upgrade_policy`).Scan(&n); e != nil || n != 2 {
		t.Fatal("restart floor", n, e)
	}
	if e = c.QueryRow(ctx, `SELECT count(*)::int FROM spatial.upgrade_history`).Scan(&n); e != nil || n != 4 {
		t.Fatal("restart history", n, e)
	}
}
