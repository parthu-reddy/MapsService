//go:build integration

package postalgraph

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/postal"
)

func TestNativePostalGraph(t *testing.T) {
	if os.Getenv("MAPS_POSTAL_FIXTURE") != "owned-disposable" {
		t.Fatal("use python3 scripts/postalgraph/probe.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 180*time.Second)
	defer cancel()
	raw, err := os.ReadFile("/secrets/operator_dsn")
	if err != nil {
		t.Fatal("private DSN")
	}
	dsn := strings.TrimSpace(string(raw))
	admin, err := pgx.Connect(ctx, dsn)
	if err != nil {
		t.Fatal("operator connection")
	}
	defer admin.Close(context.Background())
	must := func(t *testing.T, sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	scalar := func(t *testing.T, sql string, args ...any) string {
		t.Helper()
		var s string
		if err := admin.QueryRow(ctx, sql, args...).Scan(&s); err != nil {
			t.Fatal(err)
		}
		return s
	}
	if err = database.Bootstrap(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err = database.Migrate(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err = database.Fixtures(ctx, admin, true); err != nil {
		t.Fatal(err)
	}
	baseline := scalar(t, `SELECT json_agg(s ORDER BY id)::text FROM(SELECT id,revision,public.ST_AsEWKB(geom) geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures)s`)
	pool, err := pgxpool.New(ctx, dsn)
	if err != nil {
		t.Fatal("read pool")
	}
	defer pool.Close()
	var oracle struct {
		Cases []struct {
			ID, A, B, Expected string
			Length             float64 `json:"oracle_shared_border_m"`
			Distance           float64 `json:"oracle_distance_m"`
		} `json:"cases"`
		Tolerance float64 `json:"metric_tolerance_m"`
	}
	raw, err = os.ReadFile("/fixtures/graph.json")
	if err != nil || json.Unmarshal(raw, &oracle) != nil {
		t.Fatal("oracle")
	}
	reports := []Report{}
	measurements := []map[string]any{}
	invalidInputs := []map[string]any{}
	defer func() {
		v, _ := json.MarshalIndent(map[string]any{"reports": reports, "measurements": measurements, "invalid_inputs": invalidInputs}, "", "  ")
		if os.WriteFile("/results/graph.json", v, 0600) != nil {
			t.Error("retain results")
		}
	}()
	next := 0
	seed := func(t *testing.T, a, b string) string {
		t.Helper()
		next++
		release := fmt.Sprintf("00000000-0000-4000-8000-%012d", next)
		must(t, `INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, release)
		must(t, `INSERT INTO spatial.postal_sources SELECT $1,role,'self-authored-'||role,repeat('a',64),NULL,NULL FROM unnest(ARRAY['directory','boundaries','coverage']) role`, release)
		for i, wkt := range []string{a, b} {
			if wkt == "" {
				continue
			}
			code := fmt.Sprintf("%06d", i+1)
			must(t, `INSERT INTO spatial.postal_codes VALUES($1,$2,'active',true,true)`, release, code)
			must(t, `INSERT INTO spatial.postal_boundaries VALUES($1,$2,ARRAY[$2],public.ST_Multi(public.ST_GeomFromText($3,4326)))`, release, code, wkt)
		}
		return release
	}
	build := func(t *testing.T, release string) Report {
		t.Helper()
		r, e := Build(ctx, admin, release)
		if e != nil {
			t.Fatal(e)
		}
		reports = append(reports, r)
		return r
	}
	assertIssue := func(t *testing.T, release, want string) {
		t.Helper()
		_, e := Build(ctx, admin, release)
		if e == nil || e.Error() != want {
			t.Fatalf("want %s got %v", want, e)
		}
	}
	const a = "POLYGON((77 12,77.001 12,77.001 12.001,77 12.001,77 12))"
	const b = "POLYGON((77.001 12,77.002 12,77.002 12.001,77.001 12.001,77.001 12))"
	t.Run("FrozenTopologyAndIndependentMetreOracles", func(t *testing.T) {
		for _, c := range oracle.Cases {
			t.Run(c.ID, func(t *testing.T) {
				var actual, reverse Pair
				var raw []byte
				for i, p := range [][2]string{{c.A, c.B}, {c.B, c.A}} {
					if err = admin.QueryRow(ctx, `SELECT spatial.postal_relation_v1(public.ST_GeomFromText($1,4326),public.ST_GeomFromText($2,4326))`, p[0], p[1]).Scan(&raw); err != nil {
						t.Fatal(err)
					}
					if i == 0 {
						err = json.Unmarshal(raw, &actual)
					} else {
						err = json.Unmarshal(raw, &reverse)
					}
					if err != nil {
						t.Fatal(err)
					}
				}
				wantReverse := c.Expected
				if c.Expected == "CONTAINS" {
					wantReverse = "WITHIN"
				}
				if c.Expected == "WITHIN" {
					wantReverse = "CONTAINS"
				}
				if actual.Relation != c.Expected || reverse.Relation != wantReverse {
					t.Fatalf("want %s/%s got %+v/%+v", c.Expected, wantReverse, actual, reverse)
				}
				if c.Length > 0 && (math.Abs(actual.SharedBorderM-c.Length) > oracle.Tolerance || math.Abs(reverse.SharedBorderM-c.Length) > oracle.Tolerance) {
					t.Fatalf("independent common-line oracle %.12g got %.12g/%.12g", c.Length, actual.SharedBorderM, reverse.SharedBorderM)
				}
				if c.Expected == "POINT_CONTACT" && (actual.SharedBorderM != 0 || reverse.SharedBorderM != 0) {
					t.Fatal("point contact has nonzero line length")
				}
				if c.Distance > 0 && (actual.DistanceM == nil || math.Abs(*actual.DistanceM-c.Distance) > oracle.Tolerance) {
					t.Fatalf("independent distance %.12g got %+v", c.Distance, actual)
				}
				measurements = append(measurements, map[string]any{"id": c.ID, "actual": actual, "reverse": reverse, "oracle_shared_border_m": c.Length, "oracle_distance_m": c.Distance})
				if c.Expected == "INVALID_GEOMETRY" {
					return
				}
				release := seed(t, c.A, c.B)
				before := scalar(t, `SELECT string_agg(encode(public.ST_AsEWKB(canonical),'hex'),',' ORDER BY postal_code) FROM spatial.postal_boundaries WHERE release_id=$1`, release)
				r := build(t, release)
				measurements[len(measurements)-1]["graph_report"] = r
				switch c.Expected {
				case "EDGE_NEIGHBOUR", "POINT_CONTACT":
					if r.Status != "built" || len(r.Relationships) != 1 || r.Relationships[0].Relation != c.Expected {
						t.Fatal(r)
					}
					store, _ := postal.New(pool, release, true)
					for _, code := range []string{"000001", "000002"} {
						v, e := store.Neighbors(ctx, code, true)
						if e != nil {
							t.Fatal(e)
						}
						n := v.(postal.Neighborhood)
						if len(n.Neighbors) != 1 || n.Neighbors[0].SharedBorderM != actual.SharedBorderM || n.Neighbors[0].Relation != c.Expected {
							t.Fatal(n)
						}
					}
					if c.Expected == "POINT_CONTACT" {
						v, e := store.Neighbors(ctx, "000001", false)
						if e != nil || v.(postal.Neighborhood).State != "COMPLETE_EMPTY" {
							t.Fatal(v, e)
						}
					}
				case "PROXIMITY_DIAGNOSTIC":
					if r.Status != "built" || len(r.Relationships) != 0 || len(r.Diagnostics) != 1 {
						t.Fatal(r)
					}
				case "DISJOINT":
					if r.Status != "built" || len(r.Relationships) != 0 || len(r.Diagnostics) != 0 {
						t.Fatal(r)
					}
				default:
					if r.Status != "quality_rejected" || len(r.Diagnostics) != 1 || scalar(t, `SELECT count(*)::text FROM spatial.postal_graphs WHERE release_id=$1`, release) != "0" {
						t.Fatal(r)
					}
					store, _ := postal.New(pool, release, true)
					if _, e := store.Neighbors(ctx, "000001", false); e == nil || e.Error() != "ADJACENCY_UNAVAILABLE" {
						t.Fatal("quality-rejected graph returned neighbours")
					}
					measurements[len(measurements)-1]["neighbour_query"] = "ADJACENCY_UNAVAILABLE"
				}
				again := build(t, release)
				if r.ResultSHA256 != again.ResultSHA256 || r.Adjacency != again.Adjacency {
					t.Fatal("retry drift")
				}
				if before != scalar(t, `SELECT string_agg(encode(public.ST_AsEWKB(canonical),'hex'),',' ORDER BY postal_code) FROM spatial.postal_boundaries WHERE release_id=$1`, release) {
					t.Fatal("canonical input mutated")
				}
			})
		}
	})
	t.Run("InvalidCanonicalAdmissionAndSeparateFindings", func(t *testing.T) {
		release := seed(t, a, "")
		for _, wkt := range []string{"POLYGON((77 12,77.001 12.001,77 12.001,77.001 12,77 12))", "POLYGON((77 12,77.001 12,77.002 12,77 12))", "POLYGON EMPTY", "POLYGON((181 12,182 12,182 13,181 13,181 12))"} {
			_, e := admin.Exec(ctx, `UPDATE spatial.postal_boundaries SET canonical=public.ST_Multi(public.ST_GeomFromText($2,4326)) WHERE release_id=$1`, release, wkt)
			if e == nil {
				t.Fatal("invalid geometry admitted")
			}
			var constraint *pgconn.PgError
			if !errors.As(e, &constraint) || constraint.Code != "23514" {
				t.Fatal("invalid fixture did not reach the canonical check constraint")
			}
			invalidInputs = append(invalidInputs, map[string]any{"original_wkt": wkt, "sha256": fmt.Sprintf("%x", sha256.Sum256([]byte(wkt))), "finding": "CANONICAL_CHECK_VIOLATION", "sqlstate": constraint.Code, "accepted": false, "repair_performed": false})
		}
		if scalar(t, `SELECT spatial.postal_relation_v1(public.ST_MakeEnvelope(77,12,78,13,3857),public.ST_MakeEnvelope(78,12,79,13,4326))->>'relation'`) != "INVALID_GEOMETRY" {
			t.Fatal("wrong CRS guessed")
		}
		if scalar(t, `SELECT count(*)::text FROM spatial.postal_graph_builds WHERE release_id=$1`, release) != "0" {
			t.Fatal("invalid admission built graph")
		}
	})
	t.Run("SnapshotGuardsAndImmutableRetry", func(t *testing.T) {
		release := seed(t, a, b)
		r := build(t, release)
		must(t, `UPDATE spatial.postal_boundaries SET canonical=public.ST_Translate(canonical,.00001,0) WHERE release_id=$1 AND postal_code='000002'`, release)
		assertIssue(t, release, "GRAPH_IMMUTABLE")
		if scalar(t, `SELECT report->>'result_sha256' FROM spatial.postal_graph_builds WHERE release_id=$1`, release) != r.ResultSHA256 {
			t.Fatal("replaced graph")
		}
		release = seed(t, a, b)
		build(t, release)
		must(t, `UPDATE spatial.postal_relationships SET shared_border_m=1 WHERE release_id=$1`, release)
		assertIssue(t, release, "GRAPH_IMMUTABLE")
		release = seed(t, a, b)
		must(t, `UPDATE spatial.postal_releases SET source_kind='admitted' WHERE id=$1`, release)
		assertIssue(t, release, "SOURCE_ADMISSION_REQUIRED")
		release = seed(t, a, b)
		must(t, `DELETE FROM spatial.postal_sources WHERE release_id=$1 AND role='directory'`, release)
		assertIssue(t, release, "SOURCE_METADATA_UNAVAILABLE")
		assertIssue(t, "00000000-0000-4000-8000-999999999999", "DATA_RELEASE_UNAVAILABLE")
	})
	t.Run("InclusiveGeometryAndCandidateBudgets", func(t *testing.T) {
		ring := func(n int, x float64) string {
			points := []string{}
			for i := 0; i < n-1; i++ {
				angle := 2 * math.Pi * float64(i) / float64(n-1)
				points = append(points, fmt.Sprintf("%.17g %.17g", x+.001*math.Cos(angle), 12+.001*math.Sin(angle)))
			}
			points = append(points, points[0])
			return "POLYGON((" + strings.Join(points, ",") + "))"
		}
		for _, vertices := range []int{VertexLimit - 1, VertexLimit, VertexLimit + 1} {
			release := seed(t, ring(vertices-10005, 77), ring(10000, 78))
			must(t, `INSERT INTO spatial.postal_codes VALUES($1,'000003','active',true,true);`, release)
			must(t, `INSERT INTO spatial.postal_boundaries VALUES($1,'000003',ARRAY['third'],public.ST_Multi(public.ST_MakeEnvelope(79,12,79.001,12.001,4326)))`, release)
			if vertices > VertexLimit {
				assertIssue(t, release, "TOO_COMPLEX")
			} else if r := build(t, release); r.Vertices != vertices {
				t.Fatal(r.Vertices, vertices)
			}
		}
		for _, count := range []int{CodeLimit - 1, CodeLimit, CodeLimit + 1} {
			release := seed(t, a, "")
			must(t, `INSERT INTO spatial.postal_codes SELECT $1,lpad(i::text,6,'0'),'active',true,true FROM generate_series(2,$2::int)i`, release, count)
			must(t, `INSERT INTO spatial.postal_boundaries SELECT $1,lpad(i::text,6,'0'),ARRAY[i::text],public.ST_Multi(public.ST_MakeEnvelope(78+i*.01,12,78+i*.01+.001,12.001,4326)) FROM generate_series(2,$2::int)i`, release, count)
			if count > CodeLimit {
				assertIssue(t, release, "TOO_COMPLEX")
			} else if r := build(t, release); r.Codes != count || len(r.Relationships) != 0 {
				t.Fatal(r)
			}
		}
		// Sixty-five identical small inputs produce 2080 candidates; no exact
		// classification/graph/report can be committed beyond the 2048 cap.
		release := seed(t, a, "")
		must(t, `INSERT INTO spatial.postal_codes SELECT $1,lpad(i::text,6,'0'),'active',true,true FROM generate_series(2,65)i`, release)
		must(t, `INSERT INTO spatial.postal_boundaries SELECT $1,lpad(i::text,6,'0'),ARRAY[i::text],public.ST_Multi(public.ST_GeomFromText($2,4326)) FROM generate_series(2,65)i`, release, a)
		assertIssue(t, release, "TOO_COMPLEX")
		if scalar(t, `SELECT count(*)::text FROM spatial.postal_graph_builds WHERE release_id=$1`, release) != "0" {
			t.Fatal("over-budget result committed")
		}
	})
	t.Run("AtomicFailureAndCancelledBuild", func(t *testing.T) {
		release := seed(t, a, b)
		must(t, `CREATE FUNCTION spatial.inject_graph_failure() RETURNS trigger LANGUAGE plpgsql AS 'BEGIN RAISE EXCEPTION ''owned injected failure''; END'; CREATE TRIGGER owned_graph_failure BEFORE INSERT ON spatial.postal_relationships FOR EACH ROW EXECUTE FUNCTION spatial.inject_graph_failure()`)
		if _, e := Build(ctx, admin, release); e == nil {
			t.Fatal("injected write passed")
		}
		must(t, `DROP TRIGGER owned_graph_failure ON spatial.postal_relationships; DROP FUNCTION spatial.inject_graph_failure()`)
		if scalar(t, `SELECT (SELECT count(*) FROM spatial.postal_graph_builds WHERE release_id=$1)+(SELECT count(*) FROM spatial.postal_graphs WHERE release_id=$1)`, release) != "0" {
			t.Fatal("partial committed graph")
		}
		c, stop := context.WithCancel(ctx)
		stop()
		if _, e := Build(c, admin, release); e == nil {
			t.Fatal("cancelled build passed")
		}
		build(t, release)
		// Cancel while a dedicated builder is blocked at the real advisory
		// lock; no continued worker or partial state may survive cancellation.
		release = seed(t, a, b)
		must(t, `SELECT pg_advisory_lock(hashtextextended($1,70402))`, release)
		conn, e := pgx.Connect(ctx, dsn)
		if e != nil {
			t.Fatal("cancel connection")
		}
		c, stop = context.WithTimeout(ctx, 100*time.Millisecond)
		at := time.Now()
		_, e = Build(c, conn, release)
		stop()
		_ = conn.Close(context.Background())
		must(t, `SELECT pg_advisory_unlock(hashtextextended($1,70402))`, release)
		if e == nil || time.Since(at) > 2*time.Second {
			t.Fatal("cancellation bound", e)
		}
		if scalar(t, `SELECT count(*)::text FROM spatial.postal_graph_builds WHERE release_id=$1`, release) != "0" {
			t.Fatal("cancelled report committed")
		}
	})
	t.Run("ActualOperatorCLI", func(t *testing.T) {
		release := seed(t, a, b)
		args := []string{"--release", release, "--dsn-file", "/secrets/operator_dsn", "--synthetic", "--local-insecure"}
		out, e := exec.CommandContext(ctx, "/maps-postal-graph", args...).CombinedOutput()
		if e != nil {
			t.Fatal("CLI", string(out))
		}
		var r Report
		if json.Unmarshal(out, &r) != nil || r.Status != "built" || len(r.Relationships) != 1 {
			t.Fatal(string(out))
		}
		out, e = exec.CommandContext(ctx, "/maps-postal-graph", args...).CombinedOutput()
		if e != nil {
			t.Fatal("CLI retry", string(out))
		}
		var again Report
		_ = json.Unmarshal(out, &again)
		if r.ResultSHA256 != again.ResultSHA256 {
			t.Fatal("CLI retry drift")
		}
	})
	t.Run("ConcurrentBuildersAndReadIsolation", func(t *testing.T) {
		release := seed(t, a, b)
		must(t, `SELECT pg_advisory_lock(hashtextextended($1,70402))`, release)
		type result struct {
			r Report
			e error
		}
		done := make(chan result, 2)
		for range 2 {
			go func() {
				conn, e := pgx.Connect(ctx, dsn)
				if e != nil {
					done <- result{e: e}
					return
				}
				defer conn.Close(context.Background())
				r, e := Build(ctx, conn, release)
				done <- result{r, e}
			}()
		}
		deadline := time.Now().Add(3 * time.Second)
		waiting := false
		for time.Now().Before(deadline) {
			var n int
			if e := admin.QueryRow(ctx, `SELECT count(*) FROM pg_stat_activity WHERE wait_event='advisory' AND pid<>pg_backend_pid()`).Scan(&n); e != nil {
				t.Fatal(e)
			}
			if n == 2 {
				waiting = true
				break
			}
			time.Sleep(10 * time.Millisecond)
		}
		store, _ := postal.New(pool, release, true)
		if _, e := store.Neighbors(ctx, "000001", false); e == nil || e.Error() != "ADJACENCY_UNAVAILABLE" {
			t.Fatal("partial graph exposed", e)
		}
		must(t, `SELECT pg_advisory_unlock(hashtextextended($1,70402))`, release)
		if !waiting {
			t.Fatal("missing controlled concurrency barrier")
		}
		x, y := <-done, <-done
		if x.e != nil || y.e != nil || x.r.ResultSHA256 != y.r.ResultSHA256 {
			t.Fatal("concurrent build mismatch", x.e, y.e)
		}
		if scalar(t, `SELECT count(*)::text FROM spatial.postal_relationships WHERE release_id=$1`, release) != "1" {
			t.Fatal("duplicate pair")
		}
		if scalar(t, `SELECT count(*)::text FROM spatial.postal_relationships WHERE release_id=$1 AND (code_low>=code_high OR shared_border_m<0)`, release) != "0" {
			t.Fatal("self/reversed/negative relation")
		}
	})
	t.Run("RuntimeRolesCannotBuildAndFixturesPreserved", func(t *testing.T) {
		// A real runtime login cannot escalate into the operator builder.
		raw, e := os.ReadFile("/secrets/spatial_dsn")
		if e != nil {
			t.Fatal("reader DSN")
		}
		cfg, e := pgx.ParseConfig(strings.TrimSpace(string(raw)))
		if e != nil {
			t.Fatal("reader config")
		}
		var roleSQL string
		if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.User, cfg.Password).Scan(&roleSQL); e != nil {
			t.Fatal(e)
		}
		must(t, roleSQL)
		must(t, `GRANT maps_spatial TO `+pgx.Identifier{cfg.User}.Sanitize())
		reader, e := pgx.ConnectConfig(ctx, cfg)
		if e != nil {
			t.Fatal("reader login")
		}
		defer reader.Close(context.Background())
		if _, e = Build(ctx, reader, "00000000-0000-4000-8000-999999999999"); e == nil {
			t.Fatal("runtime escalated into builder")
		}
		for _, role := range []string{"maps_spatial", "maps_ingest", "maps_routing", "maps_martin"} {
			tx, e := admin.Begin(ctx)
			if e != nil {
				t.Fatal(e)
			}
			if _, e = tx.Exec(ctx, "SET LOCAL ROLE "+pgx.Identifier{role}.Sanitize()); e != nil {
				t.Fatal(e)
			}
			if _, e = tx.Exec(ctx, `SELECT spatial.postal_relation_v1(public.ST_MakeEnvelope(77,12,78,13,4326),public.ST_MakeEnvelope(78,12,79,13,4326))`); e == nil {
				t.Fatal("runtime unbounded classifier allowed", role)
			}
			_ = tx.Rollback(ctx)
			tx, e = admin.Begin(ctx)
			if e != nil {
				t.Fatal(e)
			}
			_, _ = tx.Exec(ctx, "SET LOCAL ROLE "+pgx.Identifier{role}.Sanitize())
			if _, e = tx.Exec(ctx, `SELECT * FROM spatial.postal_graph_builds`); e == nil {
				t.Fatal("operator findings leaked", role)
			}
			_ = tx.Rollback(ctx)
		}
		if baseline != scalar(t, `SELECT json_agg(s ORDER BY id)::text FROM(SELECT id,revision,public.ST_AsEWKB(geom) geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures)s`) {
			t.Fatal("shared fixtures mutated")
		}
	})
	if os.Getenv("MAPS_POSTAL_INDIA_REFERENCE") == "pinned-source-sample" {
		t.Run("AcceptedIndiaSourceReleaseAndHTTP", func(t *testing.T) {
			raw, e := os.ReadFile("/fixtures/india.json")
			if e != nil {
				t.Fatal("source reference")
			}
			var input struct {
				Acceptance SourceAcceptance `json:"acceptance"`
				Targets    []string         `json:"target_codes"`
				Features   []struct {
					Code    string `json:"postal_code"`
					Feature struct {
						Geometry json.RawMessage `json:"geometry"`
					} `json:"feature"`
					Receipt struct {
						SHA string `json:"feature_sha256"`
					} `json:"receipt"`
					Offices []json.RawMessage `json:"offices"`
				} `json:"features"`
				Expected      map[string][]postal.Neighbor `json:"expected_neighbors"`
				DirectoryOnly struct {
					Code string `json:"postal_code"`
				} `json:"directory_only"`
			}
			if json.Unmarshal(raw, &input) != nil || len(input.Targets) != 10 || len(input.Features) < 10 {
				t.Fatal("reference inventory")
			}
			a := input.Acceptance
			release := a.Release
			// Completeness is per reviewed target in this bounded snapshot. Context
			// rows and unknown codes cannot claim complete national coverage.
			must(t, `INSERT INTO spatial.postal_releases VALUES($1,'IN','admitted',$1,$1,$1,false,true)`, release)
			for role, hash := range map[string]string{"boundaries": a.BoundarySHA256, "directory": a.DirectorySHA256, "coverage": a.CoverageSHA256} {
				must(t, `INSERT INTO spatial.postal_sources VALUES($1,$2,$3,$4,NULL,NULL)`, release, role, "accepted-bounded-source-"+role, hash)
			}
			targets := map[string]bool{}
			for _, code := range input.Targets {
				targets[code] = true
			}
			for _, feature := range input.Features {
				must(t, `INSERT INTO spatial.postal_codes VALUES($1,$2,'unknown',$3,$4)`, release, feature.Code, len(feature.Offices) > 0, targets[feature.Code])
				must(t, `INSERT INTO spatial.postal_boundaries VALUES($1,$2,ARRAY[$3],public.ST_Multi(public.ST_SetSRID(public.ST_GeomFromGeoJSON($4),4326)))`, release, feature.Code, feature.Receipt.SHA, string(feature.Feature.Geometry))
				for _, office := range feature.Offices {
					var entry map[string]any
					if json.Unmarshal(office, &entry) != nil {
						t.Fatal("directory row")
					}
					must(t, `INSERT INTO spatial.postal_offices VALUES($1,$2,$3,$4::jsonb)`, release, feature.Code, entry["source_office_id"], string(office))
				}
			}
			must(t, `INSERT INTO spatial.postal_codes VALUES($1,$2,'unknown',true,false)`, release, input.DirectoryOnly.Code)
			unchanged := scalar(t, `SELECT string_agg(encode(public.ST_AsEWKB(canonical),'hex'),',' ORDER BY postal_code) FROM spatial.postal_boundaries WHERE release_id=$1`, release)
			if _, e = Build(ctx, admin, release); e != Issue("SOURCE_ADMISSION_REQUIRED") {
				t.Fatal("implicit accepted-source bypass", e)
			}
			bad := a
			bad.BoundarySHA256 = strings.Repeat("f", 64)
			if _, e = BuildAccepted(ctx, admin, release, bad); e != Issue("SOURCE_ACCEPTANCE_MISMATCH") {
				t.Fatal("changed source accepted", e)
			}
			if scalar(t, `SELECT count(*)::text FROM spatial.postal_graph_builds WHERE release_id=$1`, release) != "0" {
				t.Fatal("failed acceptance wrote graph")
			}
			// Execute the operator CLI, not a seeded answer or copied graph row.
			command := exec.CommandContext(ctx, "/maps-postal-graph", "--release", release, "--dsn-file", "/secrets/operator_dsn", "--source-acceptance-file", "/fixtures/acceptance.json", "--local-insecure")
			output, e := command.CombinedOutput()
			if e != nil {
				t.Fatal("accepted source CLI failed", string(output))
			}
			var result Report
			if json.Unmarshal(output, &result) != nil || result.Status != "built" || result.SourceAcceptanceSHA256 == "" || result.Release != release || result.Boundary != release || result.Adjacency == release {
				t.Fatal("unpinned accepted graph")
			}
			reports = append(reports, result)
			again, e := BuildAccepted(ctx, admin, release, a)
			if e != nil || again.ResultSHA256 != result.ResultSHA256 || again.Adjacency != result.Adjacency {
				t.Fatal("accepted immutable retry", e)
			}
			bad = a
			bad.DecisionSHA256 = strings.Repeat("e", 64)
			if _, e = BuildAccepted(ctx, admin, release, bad); e != Issue("GRAPH_IMMUTABLE") {
				t.Fatal("changed decision reused graph", e)
			}
			store, e := postal.New(pool, release, false)
			if e != nil {
				t.Fatal(e)
			}
			handler := postal.Handler(store)
			request := func(code, kind, query string, want int) []byte {
				t.Helper()
				req := httptest.NewRequest(http.MethodGet, "/api/v1/countries/IN/postal-codes/"+code+kind+"?release_id="+release+query, nil)
				response := httptest.NewRecorder()
				handler.ServeHTTP(response, req)
				if response.Code != want {
					t.Fatalf("%s%s want%d got%d %s", code, kind, want, response.Code, response.Body.String())
				}
				return response.Body.Bytes()
			}
			observations := []map[string]any{}
			for _, code := range input.Targets {
				for _, corners := range []bool{false, true} {
					body := request(code, "/neighbors", fmt.Sprintf("&include_corners=%t", corners), 200)
					var actual postal.Neighborhood
					if json.Unmarshal(body, &actual) != nil || !actual.Complete || actual.Target.Release.Kind != "admitted" || actual.AdjacencyRelease != result.Adjacency || actual.Target.Release.Boundary != result.Boundary {
						t.Fatal("release context")
					}
					expected := []postal.Neighbor{}
					for _, n := range input.Expected[code] {
						if corners || n.Relation == "EDGE_NEIGHBOUR" {
							expected = append(expected, n)
						}
					}
					if len(actual.Neighbors) != len(expected) {
						t.Fatalf("%s neighbor inventory %d/%d", code, len(actual.Neighbors), len(expected))
					}
					for i, n := range actual.Neighbors {
						w := expected[i]
						if n.Code != w.Code || n.Relation != w.Relation || math.Abs(n.SharedBorderM-w.SharedBorderM) > .001 {
							t.Fatal("source neighborhood mismatch", code, n, w)
						}
					}
					observations = append(observations, map[string]any{"postal_code": code, "include_corners": corners, "neighbors": actual.Neighbors, "adjacency_release_id": actual.AdjacencyRelease, "boundary_release_id": actual.Target.Release.Boundary})
				}
				body := request(code, "/geometry", "", 200)
				var actual struct {
					Geometry json.RawMessage `json:"geometry"`
				}
				_ = json.Unmarshal(body, &actual)
				var original json.RawMessage
				for _, f := range input.Features {
					if f.Code == code {
						original = f.Feature.Geometry
					}
				}
				var same bool
				if e = admin.QueryRow(ctx, `SELECT public.ST_OrderingEquals(public.ST_Multi(public.ST_GeomFromGeoJSON($1)),public.ST_GeomFromGeoJSON($2))`, string(original), string(actual.Geometry)).Scan(&same); e != nil || !same {
					t.Fatal("source geometry changed", e)
				}
			}
			request(input.DirectoryOnly.Code, "", "", 200)
			request(input.DirectoryOnly.Code, "/geometry", "", 404)
			request(input.DirectoryOnly.Code, "/neighbors", "", 409)
			request("000000", "", "", 409)
			for _, feature := range input.Features {
				if !targets[feature.Code] {
					request(feature.Code, "/neighbors", "", 409)
					break
				}
			}
			must(t, `UPDATE spatial.postal_graphs SET boundary_release_id='70303000-0000-4000-8000-000000000002' WHERE release_id=$1`, release)
			request(input.Targets[0], "/neighbors", "", 409)
			must(t, `UPDATE spatial.postal_graphs SET boundary_release_id=$1 WHERE release_id=$1`, release)
			if unchanged != scalar(t, `SELECT string_agg(encode(public.ST_AsEWKB(canonical),'hex'),',' ORDER BY postal_code) FROM spatial.postal_boundaries WHERE release_id=$1`, release) {
				t.Fatal("canonical input mutated")
			}
			if e = os.WriteFile("/results/india-postal-http.json", mustJSON(t, map[string]any{"observations": observations, "graph": result, "source_geometry_unchanged": true, "target_count": len(input.Targets), "context_and_target_features": len(input.Features), "complete_country_coverage": false}), 0600); e != nil {
				t.Fatal(e)
			}
		})
	}
}

func mustJSON(t *testing.T, v any) []byte {
	t.Helper()
	raw, e := json.MarshalIndent(v, "", "  ")
	if e != nil {
		t.Fatal(e)
	}
	return raw
}
