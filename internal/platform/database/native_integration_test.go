//go:build integration

package database

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"mapsservice.local/maps/internal/platform/digest"
)

// Run only via the owned disposable PostGIS harness. These are dependency
// integration tests, not API/browser journeys, real-source or product RBAC proof.
func TestNativeDatabaseFoundation(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/implementation/probe_database.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 110*time.Second)
	defer cancel()
	connect := func(t *testing.T, name string) *pgx.Conn {
		t.Helper()
		raw, err := os.ReadFile("/secrets/" + name + "_dsn")
		if err != nil {
			t.Fatal("private fixture DSN missing")
		}
		conn, err := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
		if err != nil {
			t.Fatal("fixture connection failed")
		}
		t.Cleanup(func() {
			closeCtx, stop := context.WithTimeout(context.Background(), time.Second)
			defer stop()
			_ = conn.Close(closeCtx)
		})
		return conn
	}
	admin := connect(t, "operator")
	execute := func(t *testing.T, conn *pgx.Conn, sql string, args ...any) {
		t.Helper()
		if _, err := conn.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	scalar := func(t *testing.T, sql string) string {
		t.Helper()
		var value string
		if err := admin.QueryRow(ctx, sql).Scan(&value); err != nil {
			t.Fatal(err)
		}
		return value
	}
	cli := func(name, action string, synthetic bool) (Result, error) {
		args := []string{"--dsn-file", "/secrets/" + name + "_dsn", "--local-insecure"}
		if synthetic {
			args = append(args, "--synthetic")
		}
		args = append(args, action)
		raw, err := exec.CommandContext(ctx, "/maps-db", args...).CombinedOutput()
		if err != nil {
			return Result{}, fmt.Errorf("CLI failed: %s", raw)
		}
		var result Result
		if err = json.Unmarshal(raw, &result); err != nil {
			return result, err
		}
		return result, nil
	}
	t.Run("OperatorBootstrapAndDedicatedLogins", func(t *testing.T) {
		if _, err := cli("operator", "bootstrap", false); err != nil {
			t.Fatal(err)
		}
		if _, err := cli("operator", "bootstrap", false); err != nil {
			t.Fatal(err)
		}
		// The PostGIS image installs topology and the tiger geocoder, whose tables PUBLIC can read; bootstrap leaves
		// only what Maps uses (P15-T007).
		if got := scalar(t, `SELECT string_agg(extname, ',' ORDER BY extname) FROM pg_extension`); got != "plpgsql,postgis" {
			t.Fatalf("extensions after bootstrap = %s, want plpgsql,postgis", got)
		}
		for _, schema := range []string{"topology", "tiger", "tiger_data"} {
			if scalar(t, `SELECT count(*)::text FROM pg_namespace WHERE nspname = '`+schema+`'`) != "0" {
				t.Fatalf("schema %s survived bootstrap", schema)
			}
		}
		// Login identities are independent from capability roles and are never used
		// with operator credentials for permission probes.
		for _, name := range []string{"migrator", "spatial", "routing", "martin"} {
			raw, _ := os.ReadFile("/secrets/" + name + "_dsn")
			config, err := pgx.ParseConfig(strings.TrimSpace(string(raw)))
			if err != nil {
				t.Fatal("invalid fixture DSN")
			}
			var sql string
			err = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', $1::text,$2::text)`, config.User, config.Password).Scan(&sql)
			if err != nil {
				t.Fatal("cannot construct private fixture login")
			}
			execute(t, admin, sql)
			execute(t, admin, `GRANT maps_`+name+` TO `+pgx.Identifier{config.User}.Sanitize())
		}
		t.Log("operator bootstrap repeated; four independent nonprivileged credential identities provisioned")
	})
	if t.Failed() {
		return
	}
	migrator := connect(t, "migrator")
	t.Run("P03T011ConcurrentCLIAndRepeat", func(t *testing.T) {
		barrier, err := admin.Begin(ctx)
		if err != nil {
			t.Fatal(err)
		}
		defer barrier.Rollback(ctx)
		if _, err = barrier.Exec(ctx, `SELECT pg_advisory_xact_lock($1)`, LockKey); err != nil {
			t.Fatal(err)
		}
		var wg sync.WaitGroup
		results := make(chan Result, 2)
		errs := make(chan error, 2)
		for range 2 {
			wg.Add(1)
			go func() {
				defer wg.Done()
				result, err := cli("migrator", "migrate", false)
				results <- result
				errs <- err
			}()
		}
		deadline := time.Now().Add(4 * time.Second)
		for {
			var waiters int
			if err = admin.QueryRow(ctx, `SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND NOT granted`).Scan(&waiters); err != nil {
				t.Fatal(err)
			}
			if waiters == 2 {
				break
			}
			if time.Now().After(deadline) {
				t.Fatal("both CLI invocations did not reach lock barrier")
			}
			time.Sleep(10 * time.Millisecond)
		}
		if err = barrier.Commit(ctx); err != nil {
			t.Fatal(err)
		}
		wg.Wait()
		close(results)
		close(errs)
		for err := range errs {
			if err != nil {
				t.Fatal(err)
			}
		}
		applied := 0
		for result := range results {
			applied += len(result.Applied)
			if result.Versions != 37 {
				t.Fatal("unexpected version")
			}
		}
		if applied != 37 || scalar(t, `SELECT count(*)::text FROM maps_migrations.versions`) != "37" {
			t.Fatal("migration did not apply exactly once")
		}
		result, err := cli("migrator", "migrate", false)
		if err != nil || len(result.Applied) != 0 {
			t.Fatal("repeat migration unsafe")
		}
		t.Log("two overlapping real CLI processes reached the lock barrier; one migration committed; repeat was a no-op")
	})
	if t.Failed() {
		return
	}
	t.Run("P03T013DeterministicSeedsAndConflictPreservation", func(t *testing.T) {
		if _, err := Fixtures(ctx, migrator, false); err == nil {
			t.Fatal("implicit synthetic seed accepted")
		}
		a, err := cli("migrator", "fixtures", true)
		if err != nil {
			t.Fatal(err)
		}
		b, err := cli("migrator", "fixtures", true)
		if err != nil {
			t.Fatal(err)
		}
		// Frozen independent expected rows, labels, WKT and private values; not a
		// comparison solely between two outputs of the seeder.
		if a.FixtureSHA256 != "d7202be034f5d3246f338d7d2d943e74e4c02d494b7a7067e12751abd6a7c7b7" || b.FixtureSHA256 != a.FixtureSHA256 {
			t.Fatal("canonical fixture hash differs")
		}
		if scalar(t, `SELECT string_agg(n::text,',' ORDER BY domain) FROM (SELECT 'spatial' domain,count(*) n FROM spatial.engineering_fixtures UNION ALL SELECT 'routing',count(*) FROM routing.engineering_fixtures UNION ALL SELECT 'tiles',count(*) FROM tiles_public.engineering_fixtures) x`) != "1,1,1" {
			t.Fatal("fixture counts differ")
		}
		if scalar(t, `SELECT label || '|' || revision || '|' || source_kind || '|' || public.ST_AsText(geom) || '|' || (private_value->>'fixture') FROM spatial.engineering_fixtures`) != "Synthetic private area|1|synthetic|POLYGON((1 1,2 1,2 2,1 2,1 1))|spatial-private" {
			t.Fatal("independent area oracle differs")
		}
		if scalar(t, `SELECT public.ST_AsText(geom) || '|' || (private_value->>'fixture') FROM routing.engineering_fixtures`) != "LINESTRING(1 1,2 2)|routing-private" {
			t.Fatal("independent path oracle differs")
		}
		execute(t, admin, `INSERT INTO spatial.engineering_fixtures SELECT '00000000-0000-4000-8000-000000000102',source_kind,'Acknowledged unrelated sentinel',7,geom,'{}' FROM spatial.engineering_fixtures LIMIT 1`)
		if _, err = cli("migrator", "fixtures", true); err != nil {
			t.Fatal(err)
		}
		execute(t, admin, `UPDATE spatial.engineering_fixtures SET revision=77 WHERE id='00000000-0000-4000-8000-000000000101'; DELETE FROM tiles_public.engineering_fixtures`)
		if _, err = cli("migrator", "fixtures", true); err == nil {
			t.Fatal("conflicting fixture overwritten or accepted")
		}
		if scalar(t, `SELECT revision::text FROM spatial.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000101'`) != "77" || scalar(t, `SELECT count(*)::text FROM tiles_public.engineering_fixtures`) != "0" {
			t.Fatal("failed seed not atomic")
		}
		execute(t, admin, `UPDATE spatial.engineering_fixtures SET revision=1 WHERE id='00000000-0000-4000-8000-000000000101'`)
		if _, err = cli("migrator", "fixtures", true); err != nil {
			t.Fatal(err)
		}
		if scalar(t, `SELECT label || '|' || revision FROM spatial.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000102'`) != "Acknowledged unrelated sentinel|7" {
			t.Fatal("unrelated acknowledged fixture lost")
		}
		t.Log("three frozen synthetic rows verified; repeated seed stable; conflicting row and unrelated acknowledged state preserved; failed seed insert rolled back")
	})
	t.Run("P03T012TransactionalFailureDriftAndRecovery", func(t *testing.T) {
		migrations, err := load(files)
		if err != nil {
			t.Fatal(err)
		}
		sql := `CREATE TABLE spatial.failed_partial(value text); UPDATE spatial.engineering_fixtures SET revision=99; SELECT 1/0;`
		failed := append(append([]migration{}, migrations...), migration{len(migrations) + 1, fmt.Sprintf("%04d_injected_failure.sql", len(migrations)+1), sql, digest.Hex([]byte(sql))})
		if _, err = apply(ctx, migrator, failed); err == nil {
			t.Fatal("intentional failure accepted")
		}
		var pgFailure *pgconn.PgError
		if !errors.As(err, &pgFailure) || pgFailure.Code != "22012" {
			t.Fatal("failure did not reach intentional SQL step")
		}
		t.Logf("intentional migration %04d failed with SQLSTATE 22012; raw prior-state assertions follow", len(migrations)+1)
		if scalar(t, `SELECT count(*)::text FROM maps_migrations.versions`) != "37" || scalar(t, `SELECT (to_regclass('spatial.failed_partial') IS NULL)::text`) != "true" || scalar(t, `SELECT revision::text FROM spatial.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000101'`) != "1" {
			t.Fatal("prior schema/state not recovered atomically")
		}
		altered := append([]migration{}, migrations...)
		altered[0].checksum = strings.Repeat("a", 64)
		if _, err = apply(ctx, migrator, altered); err == nil {
			t.Fatal("history drift accepted")
		}
		execute(t, admin, `INSERT INTO maps_migrations.versions VALUES($1,$2,repeat('a',64),now())`, len(migrations)+1, fmt.Sprintf("%04d_unknown.sql", len(migrations)+1))
		if _, err = Migrate(ctx, migrator); err == nil {
			t.Fatal("unknown future ledger accepted")
		}
		execute(t, admin, `DELETE FROM maps_migrations.versions WHERE version=$1`, len(migrations)+1)
		if _, err = Migrate(ctx, migrator); err != nil {
			t.Fatal("safe recovery failed")
		}
		t.Log("failing DDL/data transaction rolled back; old checksum drift and unknown future history rejected; unchanged build resumed without down/reset")
	})
	t.Run("ApplicationSchemaIdentityAndLeastPrivilege", func(t *testing.T) {
		conn := connect(t, "spatial")
		if result, err := CheckSchema(ctx, conn); err != nil || result.Versions != 37 {
			t.Fatal("current service build denied", err)
		}
		for _, sql := range []string{`UPDATE platform.application_schema SET name=name`, `DELETE FROM platform.application_schema`, `SELECT * FROM platform.application_schema FOR UPDATE`} {
			if _, err := conn.Exec(ctx, sql); err == nil {
				t.Fatal("service mutated or locked migration identity")
			}
		}
		var name, checksum string
		if err := admin.QueryRow(ctx, `SELECT name,sha256 FROM maps_migrations.versions WHERE version=31`).Scan(&name, &checksum); err != nil {
			t.Fatal(err)
		}
		for _, fault := range []string{"checksum", "name", "pending", "future"} {
			switch fault {
			case "checksum":
				execute(t, admin, `UPDATE maps_migrations.versions SET sha256=repeat('f',64) WHERE version=31`)
			case "name":
				execute(t, admin, `UPDATE maps_migrations.versions SET name='0031_untrusted.sql' WHERE version=31`)
			case "pending":
				execute(t, admin, `DELETE FROM maps_migrations.versions WHERE version=31`)
			case "future":
				execute(t, admin, `INSERT INTO maps_migrations.versions(version,name,sha256) VALUES(38,'0038_future.sql',repeat('f',64))`)
			}
			_, refused := CheckSchema(ctx, conn)
			if fault == "future" {
				execute(t, admin, `DELETE FROM maps_migrations.versions WHERE version=38`)
			} else {
				execute(t, admin, `INSERT INTO maps_migrations.versions(version,name,sha256) VALUES(31,$1,$2) ON CONFLICT(version) DO UPDATE SET name=excluded.name,sha256=excluded.sha256`, name, checksum)
			}
			if refused != ErrSchemaCompatibility {
				t.Fatal("unsupported identity accepted", fault, refused)
			}
		}
		cancelled, stop := context.WithCancel(ctx)
		stop()
		if _, err := CheckSchema(cancelled, conn); err != ErrSchemaCompatibility {
			t.Fatal("cancelled check accepted")
		}
		// pgx may close a connection when cancellation interrupts protocol work.
		if _, err := CheckSchema(ctx, connect(t, "spatial")); err != nil {
			t.Fatal("restored exact build refused", err)
		}
	})
	t.Run("P03T006ActualServiceCredentialIsolation", func(t *testing.T) {
		denied := func(conn *pgx.Conn, sql string) {
			t.Helper()
			_, err := conn.Exec(ctx, sql)
			var pg *pgconn.PgError
			if !errors.As(err, &pg) || pg.Code != "42501" {
				t.Fatalf("expected permission denial, observed %v", err)
			}
		}
		for _, name := range []string{"spatial", "routing", "martin"} {
			conn := connect(t, name)
			var safe bool
			if err := conn.QueryRow(ctx, `SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls) FROM pg_roles WHERE rolname=current_user`).Scan(&safe); err != nil || !safe {
				t.Fatal("unsafe service login")
			}
			for _, sql := range []string{`SET ROLE maps_migrator`, `CREATE TABLE public.denied(x int)`, `CREATE TEMP TABLE denied(x int)`, `SELECT * FROM maps_migrations.versions`, `DELETE FROM maps_migrations.versions WHERE false`, `GRANT maps_migrator TO ` + pgx.Identifier{"fixture_" + name}.Sanitize()} {
				denied(conn, sql)
			}
			for _, domain := range []string{"spatial", "routing", "tiles_public"} {
				table := domain + ".engineering_fixtures"
				own := name == domain
				if own {
					execute(t, conn, `INSERT INTO `+table+` SELECT '00000000-0000-4000-8000-000000000999',source_kind,'Owned service write',2,geom,private_value FROM `+table+` LIMIT 1`)
					execute(t, conn, `UPDATE `+table+` SET revision=3 WHERE id='00000000-0000-4000-8000-000000000999'`)
					var revision int
					if err := conn.QueryRow(ctx, `SELECT revision FROM `+table+` WHERE id='00000000-0000-4000-8000-000000000999'`).Scan(&revision); err != nil || revision != 3 {
						t.Fatal("intended service read/write failed")
					}
					execute(t, conn, `DELETE FROM `+table+` WHERE id='00000000-0000-4000-8000-000000000999'`)
				} else {
					if name == "martin" && domain == "tiles_public" {
						execute(t, conn, `SELECT * FROM `+table)
					} else {
						denied(conn, `SELECT * FROM `+table)
					}
					for _, verb := range []string{`UPDATE ` + table + ` SET revision=1 WHERE false`, `DELETE FROM ` + table + ` WHERE false`, `INSERT INTO ` + table + `(id) VALUES('00000000-0000-4000-8000-000000000999')`, `TRUNCATE ` + table} {
						denied(conn, verb)
					}
				}
				denied(conn, `CREATE TABLE `+domain+`.denied(x int)`)
			}
			denied(conn, `ALTER TABLE `+map[string]string{"spatial": "spatial", "routing": "routing", "martin": "tiles_public"}[name]+`.engineering_fixtures ADD COLUMN denied int`)
			t.Log("actual credential " + name + ": required operations succeed, foreign/private/DDL/role/ledger/temp operations denied with SQLSTATE 42501")
		}
		execute(t, migrator, `SET ROLE maps_migrator; CREATE TABLE spatial.future_private(value text); CREATE FUNCTION tiles_public.future_private() RETURNS integer LANGUAGE sql AS 'SELECT 1'`)
		denied(connect(t, "spatial"), `SELECT * FROM spatial.future_private`)
		denied(connect(t, "martin"), `SELECT tiles_public.future_private()`)
		t.Log("future table has no implicit service grant; future function has no implicit PUBLIC execute")
	})
	t.Run("LockCancellationAndBootstrapCollision", func(t *testing.T) {
		barrier, err := admin.Begin(ctx)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = barrier.Exec(ctx, `SELECT pg_advisory_xact_lock($1)`, LockKey); err != nil {
			t.Fatal(err)
		}
		short, stop := context.WithTimeout(ctx, 150*time.Millisecond)
		_, err = Migrate(short, migrator)
		stop()
		if err == nil {
			t.Fatal("cancelled lock wait succeeded")
		}
		if err = barrier.Rollback(ctx); err != nil {
			t.Fatal(err)
		}
		migrator = connect(t, "migrator")
		if _, err = Migrate(ctx, migrator); err != nil {
			t.Fatal("cancelled lock not released")
		}
		migrations, _ := load(files)
		sql := `CREATE TABLE spatial.cancelled_partial(value text); SELECT pg_sleep(10)`
		slow := append(append([]migration{}, migrations...), migration{len(migrations) + 1, fmt.Sprintf("%04d_cancel.sql", len(migrations)+1), sql, digest.Hex([]byte(sql))})
		short, stop = context.WithTimeout(ctx, 300*time.Millisecond)
		_, err = apply(short, migrator, slow)
		stop()
		if err == nil {
			t.Fatal("cancelled migration succeeded")
		}
		// pgx closes a connection when cancelling some query paths; reconnect.
		migrator = connect(t, "migrator")
		if scalar(t, `SELECT (to_regclass('spatial.cancelled_partial') IS NULL)::text`) != "true" {
			t.Fatal("cancelled DDL persisted")
		}
		if _, err = Migrate(ctx, migrator); err != nil {
			t.Fatal("cancellation recovery failed")
		}
		execute(t, admin, `ALTER ROLE maps_martin LOGIN`)
		if err = Bootstrap(ctx, admin); err == nil {
			t.Fatal("unsafe reserved role silently adopted")
		}
		execute(t, admin, `ALTER ROLE maps_martin NOLOGIN; ALTER SCHEMA routing OWNER TO maps_bootstrap`)
		if err = Bootstrap(ctx, admin); err == nil {
			t.Fatal("foreign schema owner silently adopted")
		}
		execute(t, admin, `ALTER SCHEMA routing OWNER TO maps_migrator`)
		if err = Bootstrap(ctx, admin); err != nil {
			t.Fatal(err)
		}
		if scalar(t, `SELECT label || '|' || revision FROM spatial.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000102'`) != "Acknowledged unrelated sentinel|7" {
			t.Fatal("sentinel lost")
		}
		t.Log("lock and active DDL cancellation release transaction state; unsafe existing roles/owners reject without takeover; sentinel retained")
	})
}
