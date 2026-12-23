//go:build integration

package rollingapp

import (
	"bytes"
	"context"
	"encoding/json"
	"net/http"
	"os"
	"os/exec"
	"syscall"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
)

func tableHashes(t *testing.T, ctx context.Context, c *pgx.Conn) map[string]string {
	t.Helper()
	rows, e := c.Query(ctx, `SELECT schemaname,tablename FROM pg_tables WHERE schemaname IN('spatial','routing') ORDER BY 1,2`)
	must(t, e)
	names := [][2]string{}
	for rows.Next() {
		var n [2]string
		must(t, rows.Scan(&n[0], &n[1]))
		names = append(names, n)
	}
	rows.Close()
	must(t, rows.Err())
	result := map[string]string{}
	for _, n := range names {
		var raw string
		must(t, c.QueryRow(ctx, `SELECT COALESCE(jsonb_agg(to_jsonb(v) ORDER BY to_jsonb(v)::text),'[]'::jsonb)::text FROM `+pgx.Identifier{n[0], n[1]}.Sanitize()+` v`).Scan(&raw))
		result[n[0]+"."+n[1]] = digest([]byte(raw))
	}
	return result
}
func same(t *testing.T, a, b any) {
	t.Helper()
	x, _ := json.Marshal(a)
	y, _ := json.Marshal(b)
	if !bytes.Equal(x, y) {
		t.Fatal("acknowledged state changed")
	}
}

type application struct {
	cmd     *exec.Cmd
	log     *os.File
	port    string
	stopped bool
}

func start(t *testing.T, phase, port string, refuse bool) *application {
	t.Helper()
	log, e := os.Create("/proof/app-" + phase + "-" + port + "-" + time.Now().UTC().Format("150405.000000000") + ".log")
	must(t, e)
	cmd := exec.Command("/build/"+phase+"-rolling.test", "-test.run=^TestApplicationHelper$", "-test.timeout=160s")
	cmd.Env = append(os.Environ(), "MAPS_ROLLING_APP_PORT="+port)
	cmd.Stdout = log
	cmd.Stderr = log
	must(t, cmd.Start())
	app := &application{cmd: cmd, log: log, port: port}
	t.Cleanup(func() {
		if !app.stopped {
			_ = app.cmd.Process.Kill()
			_ = app.cmd.Wait()
			app.stopped = true
		}
		_ = app.log.Close()
	})
	if refuse {
		exit := make(chan error, 1)
		go func() { exit <- cmd.Wait() }()
		select {
		case e = <-exit:
			if e == nil {
				t.Fatal("unsupported app started")
			}
		case <-time.After(4 * time.Second):
			_ = cmd.Process.Kill()
			_ = <-exit
			app.stopped = true
			t.Fatal("unsupported application did not refuse before listener")
		}
		app.stopped = true
		return app
	}
	client := http.Client{Timeout: 200 * time.Millisecond}
	for until := time.Now().Add(8 * time.Second); time.Now().Before(until); {
		r, e := client.Get("http://127.0.0.1:" + port + "/_fixture/ready")
		if e == nil {
			r.Body.Close()
			if r.StatusCode == 204 {
				return app
			}
		}
		time.Sleep(20 * time.Millisecond)
	}
	t.Fatal("actual app readiness deadline")
	return nil
}
func (app *application) stop(t *testing.T, kill bool) {
	t.Helper()
	if app.stopped {
		return
	}
	if kill {
		must(t, app.cmd.Process.Kill())
	} else {
		must(t, app.cmd.Process.Signal(syscall.SIGTERM))
	}
	result := make(chan error, 1)
	go func() { result <- app.cmd.Wait() }()
	select {
	case e := <-result:
		if e != nil && !kill {
			t.Fatal("actual app drain")
		}
	case <-time.After(6 * time.Second):
		_ = app.cmd.Process.Kill()
		t.Fatal("actual app did not reap")
	}
	app.stopped = true
}
func migrate(t *testing.T, phase string, want bool) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "/build/"+phase+"-maps-db", "--dsn-file", "/secrets/migrator_dsn", "--local-insecure", "migrate")
	raw, e := cmd.CombinedOutput()
	if (e == nil) != want || ctx.Err() != nil {
		t.Fatalf("migration phase%s expectedpass%v got%s", phase, want, raw)
	}
	if bytes.Contains(raw, []byte("postgres://")) || bytes.Contains(raw, []byte("Written by expanded")) {
		t.Fatal("migration diagnostics leaked private content")
	}
	write(t, "migration-"+phase+"-"+time.Now().UTC().Format("150405.000000000")+".json", map[string]any{"passed": e == nil, "raw": string(raw)})
}
func edit(t *testing.T, port, id string, revision int, key string) {
	t.Helper()
	raw := []byte(`{"name":"Edited in mixed window","attributes":{"future":[false,0,null,"ಕನ್ನಡ"]},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`)
	status, _, _ := fetch(t, "PUT", "http://127.0.0.1:"+port+"/owner/api/v1/areas/"+id, raw, map[string]string{"Content-Type": "application/json", "If-Match": `"area:` + id + `:` + string(rune('0'+revision)) + `"`, "Idempotency-Key": key})
	if status != 200 {
		t.Fatal("actual mixed app edit", status)
	}
}

func TestNativeRollingApplications(t *testing.T) {
	owned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 130*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	must(t, e)
	defer admin.Close(context.Background())
	mig, e := pgx.Connect(ctx, dsn(t, "migrator"))
	must(t, e)
	defer mig.Close(context.Background())
	scalar := func(sql string, args ...any) int {
		t.Helper()
		var n int
		must(t, admin.QueryRow(ctx, sql, args...).Scan(&n))
		return n
	}
	proof := readProof(t, "user-rollback.json")
	old := start(t, "baseline", "8781", false)
	checkPrivate(t, "8781", proof)
	seedStatus, _, _ := fetch(t, "POST", "http://127.0.0.1:8781/_fixture/seed", nil, nil)
	if seedStatus != 204 {
		t.Fatal("actual pre-expansion drafts")
	}
	migrate(t, "candidate", true) // additive expansion while real old SQL is live
	newer := start(t, "candidate", "8782", false)
	checkPrivate(t, "8781", proof)
	checkPrivate(t, "8782", proof)
	// Contract first refuses live old/new connections. After both stop it still
	// refuses the isolated missing-backfill condition, with zero DDL effects.
	migrate(t, "contract", false)
	old.stop(t, false)
	newer.stop(t, false)
	migrate(t, "contract", false)
	if scalar(`SELECT count(*)::int FROM information_schema.columns WHERE table_schema='spatial' AND table_name='area_records' AND column_name='current_revision'`) != 1 || scalar(`SELECT max(version) FROM maps_migrations.versions`) != 37 {
		t.Fatal("failed contract leaked schema/history")
	}
	old = start(t, "baseline", "8781", false)
	newer = start(t, "candidate", "8782", false)
	// Actual new app creates all three domain types after candidate activation.
	status, _, _ := fetch(t, "POST", "http://127.0.0.1:8782/_fixture/switch?key=activate-new", nil, nil)
	if status != 204 {
		t.Fatal("candidate data activation")
	}
	status, _, _ = fetch(t, "POST", "http://127.0.0.1:8782/_fixture/create", nil, nil)
	if status != 204 {
		t.Fatal("new app acknowledged domain writes", status)
	}
	added := readProof(t, "after-new.json")
	checkPrivate(t, "8781", added)
	checkPrivate(t, "8782", added)
	// Four-row bounded backfill uses the actual expanded user table and durable
	// checkpoint while both actual applications perform revisioned HTTP writes.
	batches := 0
	for {
		tx, e := mig.Begin(ctx)
		must(t, e)
		_, e = tx.Exec(ctx, `SET LOCAL lock_timeout='250ms';SET LOCAL statement_timeout='1s'`)
		must(t, e)
		var last string
		must(t, tx.QueryRow(ctx, `SELECT last_id::text FROM platform.rolling_checkpoint WHERE singleton FOR UPDATE`).Scan(&last))
		rows, e := tx.Query(ctx, `SELECT id::text FROM spatial.area_records WHERE id>$1::uuid ORDER BY id LIMIT 4 FOR UPDATE`, last)
		must(t, e)
		ids := []string{}
		for rows.Next() {
			var id string
			must(t, rows.Scan(&id))
			ids = append(ids, id)
		}
		rows.Close()
		must(t, rows.Err())
		if len(ids) == 0 {
			must(t, tx.Rollback(ctx))
			break
		}
		_, e = tx.Exec(ctx, `UPDATE spatial.area_records SET current_revision_v2=current_revision WHERE id=ANY($1::uuid[]) AND current_revision_v2 IS NULL`, ids)
		must(t, e)
		_, e = tx.Exec(ctx, `UPDATE platform.rolling_checkpoint SET last_id=$1::uuid,batches=batches+1 WHERE singleton`, ids[len(ids)-1])
		must(t, e)
		must(t, tx.Commit(ctx))
		batches++
		checkPrivate(t, "8781", added)
		checkPrivate(t, "8782", added)
		if batches == 1 {
			edit(t, "8781", added.Area, 1, "rolling-prior-edit-0001")
			edit(t, "8782", added.Area, 2, "rolling-current-edit-0001")
		}
	}
	if scalar(`SELECT count(*)::int FROM spatial.area_records a JOIN spatial.resource_authorities r ON r.id=a.id WHERE current_revision_v2 IS NULL OR current_revision_v2<>current_revision OR current_revision_v2<>r.revision`) != 0 {
		t.Fatal("mixed window lost revision")
	}
	// Freeze actual TS clients against live APIs while another client activates
	// the complete data set. Host runner executes Node over the byte bridge.
	write(t, "clients-ready.json", map[string]any{"status": "ready", "old": proof.Old, "new": proof.New})
	for until := time.Now().Add(45 * time.Second); ; {
		raw, e := os.ReadFile("/proof/clients-result.json")
		if e == nil {
			var result struct {
				Status string `json:"status"`
			}
			must(t, json.Unmarshal(raw, &result))
			if result.Status != "passed" {
				t.Fatal("actual TypeScript client matrix")
			}
			break
		}
		if time.Now().After(until) {
			t.Fatal("host client matrix deadline")
		}
		time.Sleep(30 * time.Millisecond)
	}
	before := tableHashes(t, ctx, admin)
	status, _, _ = fetch(t, "POST", "http://127.0.0.1:8781/_fixture/switch?to=old&key=rollback-old", nil, nil)
	if status != 204 {
		t.Fatal("data rollback")
	}
	newer.stop(t, false) // compatible application rollback: only old app serves
	checkPrivate(t, "8781", added)
	same(t, before, tableHashes(t, ctx, admin))
	// Conflicts and denied current edits must have no effects in the old app.
	validEdit := []byte(`{"name":"Denied stale overwrite","attributes":{"future":[false,0,null,"ಕನ್ನಡ"]},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`)
	status, _, _ = fetch(t, "PUT", "http://127.0.0.1:8781/owner/api/v1/areas/"+added.Area, validEdit, map[string]string{"Content-Type": "application/json", "If-Match": `"area:` + added.Area + `:1"`, "Idempotency-Key": "rolling-stale-edit-0001"})
	if status != 412 {
		t.Fatal("stale revision semantics changed", status)
	}
	same(t, before, tableHashes(t, ctx, admin))
	status, _, _ = fetch(t, "PUT", "http://127.0.0.1:8781/denied/api/v1/areas/"+added.Area, validEdit, map[string]string{"Content-Type": "application/json", "If-Match": `"area:` + added.Area + `:3"`, "Idempotency-Key": "rolling-denied-edit-0001"})
	if status != 404 {
		t.Fatal("private write ACL changed", status)
	}
	same(t, before, tableHashes(t, ctx, admin))
	// Live old connection still blocks completed-backfill contract. Killing the
	// exact process releases only its connections; a new actual candidate still
	// owns its independent lease and blocks until its normal drain finishes.
	newer = start(t, "candidate", "8782", false)
	migrate(t, "contract", false)
	old.stop(t, true)
	migrate(t, "contract", false)
	newer.stop(t, false)
	migrate(t, "contract", true)
	if scalar(`SELECT max(version) FROM maps_migrations.versions`) != 38 || scalar(`SELECT count(*)::int FROM information_schema.columns WHERE table_schema='spatial' AND table_name='area_records' AND column_name='current_revision'`) != 0 {
		t.Fatal("contract incomplete")
	}
	start(t, "baseline", "8781", true)
	start(t, "candidate", "8782", true)
	final := start(t, "contract", "8782", false)
	checkPrivate(t, "8782", added)
	checkPrivate(t, "8782", proof)
	// A real current-store write succeeds after contract, and immutable content
	// written after candidate activation is still interpretable by compatible app.
	edit(t, "8782", added.Area, 3, "rolling-after-contract-0001")
	checkPrivate(t, "8782", added)
	final.stop(t, false)
	hashes := tableHashes(t, ctx, admin)
	write(t, "rolling-final-tables.json", hashes)
	write(t, "rolling-applications.json", map[string]any{"status": "passed", "separately_compiled_apps": 3, "schema_versions": []int{36, 37, 38}, "additive_migration_during_old_service": true, "actual_old_new_http_during_backfill": true, "backfill_batches": batches, "independent_revision_oracle": true, "contract_blocked_live_old": true, "contract_blocked_live_new": true, "contract_blocked_incomplete_backfill": true, "old_process_kill_reaped": true, "new_process_drain_reaped": true, "post_contract_old_app_refused": true, "compatible_post_contract_serving": true, "new_user_content_survived_application_data_rollback": true, "actual_user_tables": len(hashes), "no_down_migration": true, "scope": "Actual compiled Go domain stores/HTTP and public coordinator with synthetic API dimensional responses; fixed native principals, not Java sign-in, rendered journey, native-engine revalidation or deployed capacity."})
}

func TestNativeRollingApplicationsRecovery(t *testing.T) {
	owned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 25*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	must(t, e)
	defer admin.Close(context.Background())
	raw, e := os.ReadFile("/proof/rolling-final-tables.json")
	must(t, e)
	var expected map[string]string
	must(t, json.Unmarshal(raw, &expected))
	same(t, expected, tableHashes(t, ctx, admin))
	start(t, "baseline", "8781", true)
	current := start(t, "contract", "8782", false)
	checkPrivate(t, "8782", readProof(t, "after-new.json"))
	current.stop(t, false)
	write(t, "rolling-restart.json", map[string]any{"status": "passed", "database_and_fresh_application_restart": true, "all_user_table_hashes_preserved": len(expected), "prior_still_refused": true, "new_content_current_acl_read": true})
}
