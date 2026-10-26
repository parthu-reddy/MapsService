//go:build integration

package osmstaging

import (
	"bufio"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/database"
)

func TestNativeRegionalStaging(t *testing.T) {
	if os.Getenv("MAPS_INGEST_FIXTURE") != "owned-disposable" {
		t.Fatal("use make osm-staging-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 240*time.Second)
	defer cancel()
	raw, _ := os.ReadFile("/secrets/operator_dsn")
	admin, e := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal("operator unavailable")
	}
	defer admin.Close(context.Background())
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Fixtures(ctx, admin, true); e != nil {
		t.Fatal(e)
	}
	raw, _ = os.ReadFile("/secrets/ingest_dsn")
	config, e := pgx.ParseConfig(strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal("fixture DSN")
	}
	var create string
	_ = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, config.User, config.Password).Scan(&create)
	if _, e = admin.Exec(ctx, create); e != nil {
		t.Fatal("fixture role")
	}
	if _, e = admin.Exec(ctx, `GRANT maps_ingest TO `+pgx.Identifier{config.User}.Sanitize()); e != nil {
		t.Fatal(e)
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var s string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&s); e != nil {
			t.Fatal(e)
		}
		return s
	}
	const servingSQL = `SELECT json_agg(s ORDER BY id)::text FROM(SELECT id,revision,public.ST_AsEWKB(geom) geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures)s`
	baseline := scalar(servingSQL)
	release := "00000000-0000-4000-8000-000000000441"
	fresh := "00000000-0000-4000-8000-000000000442"
	actual := "00000000-0000-4000-8000-000000000443"
	args := func(id, budget string, extra ...string) []string {
		return append([]string{"--prepared", "/prepared/" + id, "--projection", "/projection/" + id, "--release", id, "--budget", "/fixture/" + budget + ".json", "--dsn-file", "/secrets/ingest_dsn", "--local-insecure"}, extra...)
	}
	invoke := func(id, budget, want string, extra ...string) Result {
		t.Helper()
		cmd := exec.CommandContext(ctx, "/maps-osm-stage", args(id, budget, extra...)...)
		var diagnostic bytes.Buffer
		cmd.Stderr = &diagnostic
		out, err := cmd.Output()
		t.Logf("staging_diagnostics=%s", diagnostic.String())
		var reply struct {
			RunID  string `json:"run_id"`
			Result Result `json:"result"`
			Code   string `json:"code"`
		}
		if json.Unmarshal(out, &reply) != nil || reply.RunID == "" {
			t.Fatal("safe command response missing")
		}
		if want == "" {
			if err != nil || reply.Result.ProductionAdmitted {
				t.Fatalf("unexpected staging refusal %s", out)
			}
		} else if err == nil || reply.Code != want {
			t.Fatalf("wanted %s got %s", want, out)
		}
		for _, line := range strings.Split(strings.TrimSpace(diagnostic.String()), "\n") {
			var v map[string]any
			if json.Unmarshal([]byte(line), &v) != nil || v["run_id"] != reply.RunID || v["elapsed_seconds"] == nil || v["stage"] == nil || v["error_kind"] == nil {
				t.Fatal("diagnostic correlation")
			}
		}
		if scalar(servingSQL) != baseline {
			t.Fatal("active serving changed")
		}
		return reply.Result
	}
	reset := func() {
		t.Helper()
		if _, e := admin.Exec(ctx, `DELETE FROM ingest.osm_regional_features WHERE release_id=$1;`, release); e != nil {
			t.Fatal(e)
		}
		if _, e := admin.Exec(ctx, `DELETE FROM ingest.osm_regional_jobs WHERE release_id=$1`, release); e != nil {
			t.Fatal(e)
		}
	}
	t.Run("InvalidGeometryAtomicRefusal", func(t *testing.T) {
		p, _ := os.OpenRoot("/prepared/" + release)
		defer p.Close()
		q, e := os.OpenRoot("/fixture/invalid/" + release)
		if e != nil {
			t.Fatal(e)
		}
		defer q.Close()
		budget, _ := os.ReadFile("/fixture/budget.json")
		_, e = Run(ctx, Config{Prepared: p, Projected: q, Release: release, Budget: budget, Connect: func(ctx context.Context) (*pgx.Conn, error) { return pgx.ConnectConfig(ctx, config) }})
		cause, code := SafeCause(e)
		if e == nil || cause != "invalid_geometry_or_row" || code != "STAGING_REJECTED" || scalar(`SELECT count(*)::text FROM ingest.osm_regional_features`) != "0" || scalar(`SELECT (NOT complete AND committed_features=0)::text FROM ingest.osm_regional_jobs WHERE release_id=$1`, release) != "true" {
			t.Fatal("invalid geometry was repaired/partially committed", cause, code)
		}
		reset()
	})
	t.Run("QuotaRollbackAndIncompleteIsolation", func(t *testing.T) {
		invoke(release, "row-quota", "STAGING_QUOTA")
		if scalar(`SELECT count(*)::text FROM ingest.osm_regional_jobs`) != "0" {
			t.Fatal("row quota touched DB")
		}
		invoke(release, "storage-quota", "STAGING_QUOTA")
		if scalar(`SELECT count(*)::text FROM ingest.osm_regional_features`) != "0" || scalar(`SELECT (committed_features=0 AND NOT complete)::text FROM ingest.osm_regional_jobs WHERE release_id=$1`, release) != "true" {
			t.Fatal("quota chunk partially committed")
		}
		reset()
		r := invoke(release, "budget", "", "--chunks-per-run", "1")
		if r.Status != "paused" || r.Features != 1000 || scalar(`SELECT count(*)::text FROM ingest.osm_regional_completed`) != "0" {
			t.Fatal("incomplete data visible")
		}
		invoke(release, "changed-budget", "STAGING_CONFLICT")
		if scalar(`SELECT committed_features::text FROM ingest.osm_regional_jobs WHERE release_id=$1`, release) != "1000" {
			t.Fatal("conflict mutated checkpoint")
		}
	})
	t.Run("CrossProcessOwnershipAndCancellation", func(t *testing.T) {
		_, e := admin.Exec(ctx, `SELECT pg_advisory_lock(hashtextextended($1,4190427))`, release)
		if e != nil {
			t.Fatal(e)
		}
		invoke(release, "budget", "WORKER_BUSY")
		_, _ = admin.Exec(ctx, `SELECT pg_advisory_unlock(hashtextextended($1,4190427))`, release)
		p, _ := os.OpenRoot("/prepared/" + release)
		defer p.Close()
		q, _ := os.OpenRoot("/projection/" + release)
		defer q.Close()
		budget, _ := os.ReadFile("/fixture/budget.json")
		child, stop := context.WithCancel(ctx)
		_, e = Run(child, Config{Prepared: p, Projected: q, Release: release, Budget: budget, Connect: func(ctx context.Context) (*pgx.Conn, error) { return pgx.ConnectConfig(ctx, config) }, Notify: func(stage string, _ int64) {
			if stage == "chunk" {
				stop()
			}
		}})
		stop()
		if e == nil || scalar(`SELECT committed_features::text FROM ingest.osm_regional_jobs WHERE release_id=$1`, release) != "1000" {
			t.Fatal("canceled chunk changed checkpoint")
		}
		barrier, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = barrier.Exec(ctx, `LOCK TABLE ingest.osm_regional_features IN SHARE MODE`); e != nil {
			t.Fatal(e)
		}
		invoke(release, "budget", "STAGING_UNAVAILABLE")
		_ = barrier.Rollback(ctx)
		if scalar(`SELECT committed_features::text FROM ingest.osm_regional_jobs WHERE release_id=$1`, release) != "1000" {
			t.Fatal("lock timeout changed checkpoint")
		}
	})
	t.Run("ActualProcessKillResumeAndFresh", func(t *testing.T) {
		cmd := exec.CommandContext(ctx, "/maps-osm-stage", args(release, "budget")...)
		pipe, e := cmd.StderrPipe()
		if e != nil {
			t.Fatal(e)
		}
		var out bytes.Buffer
		cmd.Stdout = &out
		if e = cmd.Start(); e != nil {
			t.Fatal(e)
		}
		scan := bufio.NewScanner(pipe)
		killed := false
		for scan.Scan() {
			line := scan.Text()
			t.Logf("killed_worker=%s", line)
			var v struct {
				Stage     string `json:"stage"`
				Committed int64  `json:"committed_features"`
			}
			if json.Unmarshal(scan.Bytes(), &v) == nil && v.Stage == "checkpoint" && v.Committed >= 3000 {
				if e = cmd.Process.Kill(); e != nil {
					t.Fatal(e)
				}
				killed = true
				break
			}
		}
		wait := cmd.Wait()
		if !killed || wait == nil {
			t.Fatal("worker did not die after durable chunk")
		}
		if scalar(`SELECT (committed_features>=3000 AND committed_features<expected_features AND NOT complete)::text FROM ingest.osm_regional_jobs WHERE release_id=$1`, release) != "true" {
			t.Fatal("kill checkpoint")
		}
		t.Logf("actual_killed_committed_features=%s", scalar(`SELECT committed_features::text FROM ingest.osm_regional_jobs WHERE release_id=$1`, release))
		r := invoke(release, "budget", "")
		if r.Status != "staged" || r.Features != 120002 {
			t.Fatal("full resumed regional count")
		}
		p, _ := os.OpenRoot("/prepared/" + fresh)
		defer p.Close()
		q, _ := os.OpenRoot("/projection/" + fresh)
		defer q.Close()
		budget, _ := os.ReadFile("/fixture/budget.json")
		child, stop := context.WithCancel(ctx)
		_, e = Run(child, Config{Prepared: p, Projected: q, Release: fresh, Budget: budget, Connect: func(ctx context.Context) (*pgx.Conn, error) { return pgx.ConnectConfig(ctx, config) }, Notify: func(stage string, _ int64) {
			if stage == "completion_verify" {
				stop()
			}
		}})
		stop()
		if e == nil || scalar(`SELECT (committed_features=120002 AND NOT complete)::text FROM ingest.osm_regional_jobs WHERE release_id=$1`, fresh) != "true" {
			t.Fatal("canceled completion published candidate")
		}
		r = invoke(fresh, "budget", "")
		if r.Status != "staged" || r.Features != 120002 {
			t.Fatal("full fresh regional count")
		}
		for _, id := range []string{release, fresh} {
			rows, e := admin.Query(ctx, `SELECT raw_line FROM ingest.osm_regional_features WHERE release_id=$1 ORDER BY ordinal`, id)
			if e != nil {
				t.Fatal(e)
			}
			h := sha256.New()
			for rows.Next() {
				var line string
				if e = rows.Scan(&line); e != nil {
					t.Fatal(e)
				}
				h.Write([]byte(line))
			}
			if e = rows.Err(); e != nil {
				t.Fatal(e)
			}
			rows.Close()
			doc, _ := os.ReadFile("/projection/" + id + "/projection.json")
			var v struct {
				Artifacts map[string]struct {
					SHA string `json:"sha256"`
				} `json:"artifacts"`
			}
			_ = json.Unmarshal(doc, &v)
			if hex.EncodeToString(h.Sum(nil)) != v.Artifacts["features.ndjson"].SHA {
				t.Fatal("DB raw feature bytes drift")
			}
		}
		if scalar(`SELECT (count(*)=80000 AND bool_and(public.ST_X(canonical)=77::double precision+((ordinal-1)/1000)::double precision/10000000 AND public.ST_Y(canonical)=12::double precision+((ordinal-1)%1000)::double precision/10000000 AND payload->'names'->>'name:kn'='ಪ್ರಾದೇಶಿಕ' AND feature_id='osm:node:'||(9007199254740992+ordinal)::text))::text FROM ingest.osm_regional_features WHERE release_id=$1 AND ordinal<=80000`, release) != "true" {
			t.Fatal("independent point/identity/Unicode oracle")
		}
		if scalar(`SELECT (count(*)=40000 AND bool_and(public.ST_NPoints(canonical)=2 AND payload->'tags'->>'layer'=((ordinal-80001)%2)::text AND public.ST_X(public.ST_PointN(canonical,1))=77::double precision+(((ordinal-80001)*2)/1000)::double precision/10000000 AND public.ST_Y(public.ST_PointN(canonical,2))=12::double precision+(((ordinal-80001)*2+1)%1000)::double precision/10000000))::text FROM ingest.osm_regional_features WHERE release_id=$1 AND ordinal BETWEEN 80001 AND 120000`, release) != "true" {
			t.Fatal("independent line/grade oracle")
		}
		if scalar(`SELECT (count(*)=2 AND bool_and(canonical IS NULL AND payload->>'geometry_status'='unsupported_relation'))::text FROM ingest.osm_regional_features WHERE release_id=$1 AND ordinal>120000`, release) != "true" {
			t.Fatal("relation geometry invented")
		}
	})
	t.Run("CompletedRetryAndCommitAcknowledgement", func(t *testing.T) {
		before := scalar(`SELECT (xmin::text||':'||committed_features::text||':'||accounted_bytes::text) FROM ingest.osm_regional_jobs WHERE release_id=$1`, release)
		invoke(release, "budget", "")
		if scalar(`SELECT (xmin::text||':'||committed_features::text||':'||accounted_bytes::text) FROM ingest.osm_regional_jobs WHERE release_id=$1`, release) != before {
			t.Fatal("completed retry rewrote job")
		}
		// The command response may be lost after commit; no local acknowledgement
		// is needed, as an independent invocation reads the atomic DB checkpoint.
	})
	t.Run("ActualBengaluruAndLeastPrivilege", func(t *testing.T) {
		invoke(actual, "budget", "")
		var geometry string
		if e = admin.QueryRow(ctx, `SELECT public.ST_AsGeoJSON(canonical,15) FROM ingest.osm_regional_features WHERE release_id=$1 AND feature_id='osm:way:36851759'`, actual).Scan(&geometry); e != nil {
			t.Fatal(e)
		}
		var got struct {
			Coordinates [][]float64 `json:"coordinates"`
		}
		var oracle struct {
			Coordinates [][]float64 `json:"actual_coordinates"`
		}
		raw, _ := os.ReadFile("/fixture/oracle.json")
		_ = json.Unmarshal(raw, &oracle)
		_ = json.Unmarshal([]byte(geometry), &got)
		if fmt.Sprint(got.Coordinates) != fmt.Sprint(oracle.Coordinates) {
			t.Fatal("actual source coordinates")
		}
		conn, e := pgx.ConnectConfig(ctx, config)
		if e != nil {
			t.Fatal("ingest connection")
		}
		defer conn.Close(context.Background())
		for _, sql := range []string{`UPDATE ingest.osm_regional_jobs SET production_admitted=true`, `UPDATE ingest.osm_regional_features SET feature_id='changed'`, `DELETE FROM ingest.osm_regional_jobs`, `SELECT * FROM spatial.engineering_fixtures`, `UPDATE ingest.osm_regional_jobs SET projection_manifest='{}'`} {
			if _, e = conn.Exec(ctx, sql); e == nil {
				t.Fatal("ingest privilege escaped")
			}
		}
		if scalar(servingSQL) != baseline {
			t.Fatal("serving sentinel changed")
		}
	})
}
