//go:build integration

package areas

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"math"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/database"
)

func TestNativeAreaGeometry(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/areageometry/probe.py")
	}
	defer func() {
		if b, err := os.ReadFile("/sys/fs/cgroup/memory.peak"); err == nil {
			t.Logf("owned worker memory.peak bytes=%s", strings.TrimSpace(string(b)))
		}
	}()
	timeout := 100 * time.Second
	if os.Getenv("MAPS_EDITOR_HOLD") != "" || os.Getenv("MAPS_SAVED_HOLD") != "" {
		timeout = 36 * time.Minute
	}
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	dsn := func(name string) string {
		t.Helper()
		b, e := os.ReadFile("/secrets/" + name + "_dsn")
		if e != nil {
			t.Fatal("private DSN missing")
		}
		return strings.TrimSpace(string(b))
	}
	admin, e := pgx.Connect(ctx, dsn("operator"))
	if e != nil {
		t.Fatal("fixture connection")
	}
	defer admin.Close(context.Background())
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var v string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&v); e != nil {
			t.Fatal(e)
		}
		return v
	}
	// The companion W01 inventory has already provisioned the owned service
	// login; no fixture principal or release is made active by this test.
	pc, e := pgxpool.ParseConfig(dsn("spatial"))
	if e != nil {
		t.Fatal(e)
	}
	pc.MaxConns = 2
	pool, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	const release = "81000000-0000-4000-8000-000000000001"
	const covRelease = "82000000-0000-4000-8000-000000000001"
	var fixture struct {
		Coverage []struct {
			ID       string          `json:"id"`
			Purpose  string          `json:"purpose"`
			Geometry json.RawMessage `json:"geometry"`
		} `json:"coverage"`
		Cases []struct {
			ID        string          `json:"id"`
			Geometry  json.RawMessage `json:"geometry"`
			Code      string          `json:"code"`
			Status    int             `json:"status"`
			Area      float64         `json:"area_m2"`
			Perimeter float64         `json:"perimeter_m"`
		} `json:"cases"`
	}
	raw, e := os.ReadFile("/fixtures/geometry.json")
	if e != nil || json.Unmarshal(raw, &fixture) != nil {
		t.Fatal("frozen oracle missing")
	}
	exec(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$2,false,false)`, release, covRelease)
	exec(`INSERT INTO spatial.postal_sources(release_id,role,source_id,source_sha256) VALUES($1,'coverage','owned-area-coverage-v1',repeat('a',64))`, release)
	for _, c := range fixture.Coverage {
		exec(`INSERT INTO spatial.postal_coverage VALUES($1,$2,$3,public.ST_Multi(public.ST_GeomFromGeoJSON($4::text)))`, release, c.ID, c.Purpose, string(c.Geometry))
	}
	v, e := NewCandidateValidator(ctx, pool, release)
	if e != nil {
		t.Fatal(e)
	}
	if os.Getenv("MAPS_SAVED_HOLD") != "" {
		runNativeSavedMaps(t, v)
		return
	}
	if os.Getenv("MAPS_EDITOR_HOLD") != "" {
		beforeEditor := scalar(`SELECT (SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)`)
		runNativeEditor(t, v)
		if afterEditor := scalar(`SELECT (SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)`); afterEditor != beforeEditor {
			t.Fatal("read-only editor mutated records")
		}
		return
	}
	before := scalar(`SELECT (SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)`)
	validate := func(raw []byte) (Validation, error) { return v.Validate(ctx, geometryDocument(t, string(raw))) }
	var good Validation
	t.Run("CanonicalPartsHolesPrecisionAndIndependentMetrics", func(t *testing.T) {
		for _, c := range fixture.Cases {
			if c.Code != "" {
				continue
			}
			result, e := validate(c.Geometry)
			if e != nil {
				t.Fatalf("%s: %v", c.ID, e)
			}
			s := result.Summary()
			if math.Abs(s.AreaM2-c.Area) > math.Max(.002, c.Area*1e-9) || math.Abs(s.PerimeterM-c.Perimeter) > .00001 {
				t.Fatalf("%s metric oracle: %.12f / %.12f want %.12f / %.12f", c.ID, s.AreaM2, s.PerimeterM, c.Area, c.Perimeter)
			}
			if s.SourceRelease != release || s.CoverageRelease != covRelease || s.CoverageSnapshot != v.snapshot || s.Policy != validationPolicy {
				t.Fatal("wrong validation context")
			}
			var equals, ccw bool
			if e = admin.QueryRow(ctx, `SELECT public.ST_Equals(public.ST_GeomFromGeoJSON($1::text),public.ST_GeomFromEWKB($2)),public.ST_IsPolygonCCW(public.ST_GeomFromEWKB($2))`, string(c.Geometry), result.EWKB()).Scan(&equals, &ccw); e != nil || !equals || !ccw {
				t.Fatal("membership/orientation changed", e)
			}
			g, e := preflight(geometryDocument(t, string(result.Geometry())))
			if e != nil || g.parts != s.Parts || g.holes != s.Holes || g.vertices != s.Vertices {
				t.Fatal("parts/holes/vertices lost", e)
			}
			again, e := validate(result.Geometry())
			if e != nil || again.Summary() != s || !bytes.Equal(again.EWKB(), result.EWKB()) {
				t.Fatal("canonical roundtrip changed", e)
			}
			t.Logf("%s: area_m2=%.12f perimeter_m=%.12f parts=%d holes=%d vertices=%d shape=%s", c.ID, s.AreaM2, s.PerimeterM, s.Parts, s.Holes, s.Vertices, s.ShapeSHA256)
			if c.ID == "hole_precision_12" {
				good = result
			}
		}
		geometry := good.Geometry()
		geometry[0] = '!'
		ewkb := good.EWKB()
		ewkb[0] = 0
		if good.Geometry()[0] != '{' || good.EWKB()[0] != 1 {
			t.Fatal("result aliases mutable byte slice")
		}
	})
	t.Run("TopologyDiagnosticsNoRepairOrMutation", func(t *testing.T) {
		for _, c := range fixture.Cases {
			if c.Code != "INVALID_GEOMETRY" {
				continue
			}
			_, e := validate(c.Geometry)
			requireGeometryError(t, e, c.Status, c.Code)
			g, ok := e.(*GeometryIssue)
			if !ok || g.Field != "geometry" || g.Reason == "" {
				t.Fatal("missing topology diagnostic")
			}
			if c.ID == "bowtie" && (g.Location == nil || math.Abs(g.Location[0]-76.21) > 1e-10 || math.Abs(g.Location[1]-12.21) > 1e-10) {
				t.Fatal("missing bowtie location", g)
			}
			t.Logf("%s: %s %v", c.ID, g.Reason, g.Location)
		}
	})
	t.Run("WholeCoverageHoleGapBoundaryIslandAndUnion", func(t *testing.T) {
		for _, c := range fixture.Cases {
			if c.Code != "OUT_OF_COVERAGE" {
				continue
			}
			_, e := validate(c.Geometry)
			requireGeometryError(t, e, 422, c.Code)
		}
		var individual bool
		for _, c := range fixture.Cases {
			if c.ID == "union_required" {
				e = admin.QueryRow(ctx, `SELECT bool_or(public.ST_Covers(canonical,public.ST_GeomFromGeoJSON($2::text))) FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported'`, release, string(c.Geometry)).Scan(&individual)
				if e != nil || individual {
					t.Fatal("union fixture is covered by one region", e)
				}
			}
		}
	})
	t.Run("OrientationPolicyAndShapeIdentity", func(t *testing.T) {
		var shape map[string]any
		if json.Unmarshal(good.Geometry(), &shape) != nil {
			t.Fatal("geometry JSON")
		}
		for _, r := range shape["coordinates"].([]any) {
			points := r.([]any)
			for i, j := 0, len(points)-1; i < j; i, j = i+1, j-1 {
				points[i], points[j] = points[j], points[i]
			}
		}
		raw, _ := json.Marshal(shape)
		reversed, e := validate(raw)
		if e != nil || reversed.Summary() != good.Summary() || !bytes.Equal(reversed.EWKB(), good.EWKB()) {
			t.Fatal("reversing orientation changed canonical identity", e)
		}
		// Ring start positions remain significant by contract: this is exact
		// canonical-byte identity, not a general topological-equivalence hash.
		for _, r := range shape["coordinates"].([]any) {
			p := r.([]any)
			n := len(p) - 1
			first := p[0]
			copy(p[:n-1], p[1:n])
			p[n-1] = first
			p[n] = p[0]
		}
		raw, _ = json.Marshal(shape)
		rotated, e := validate(raw)
		if e != nil || rotated.Summary().ShapeSHA256 == good.Summary().ShapeSHA256 || math.Abs(rotated.Summary().AreaM2-good.Summary().AreaM2) > .002 {
			t.Fatal("ring-start identity contract", e)
		}
	})
	t.Run("UsableInclusiveComplexityAndEarlyRefusal", func(t *testing.T) {
		for kind, limit := range map[string]int{"vertices": 25000, "parts": 100, "holes": 100} {
			for _, delta := range []int{-1, 0, 1} {
				d := geometryDocument(t, complexityGeometry(kind, limit+delta))
				start := time.Now()
				r, e := v.Validate(ctx, d)
				if delta == 1 {
					requireGeometryError(t, e, 422, "TOO_COMPLEX")
				} else if e != nil || r.Summary().Vertices < 4 {
					t.Fatalf("%s %d: %v", kind, delta, e)
				}
				t.Logf("%s %d native elapsed_ms=%d result=%v", kind, delta, time.Since(start).Milliseconds(), e)
			}
		}
		// A closed pool makes all SQL impossible. Above-limit and malformed
		// shapes still receive their preflight errors, rather than availability.
		closed, e := pgxpool.NewWithConfig(ctx, pc)
		if e != nil {
			t.Fatal(e)
		}
		closed.Close()
		frozen := *v
		frozen.db = closed
		_, e = frozen.Validate(ctx, geometryDocument(t, complexityGeometry("vertices", 25001)))
		requireGeometryError(t, e, 422, "TOO_COMPLEX")
		_, e = frozen.Validate(ctx, geometryDocument(t, `{"type":"Polygon","coordinates":[[[181,0],[0,0],[0,1],[181,0]]]}`))
		requireGeometryError(t, e, 422, "INVALID_GEOMETRY")
	})
	t.Run("NativeSQLTimeoutAndCoverageAdmissionBudgets", func(t *testing.T) {
		tx, e := validationTx(ctx, pool)
		if e != nil {
			t.Fatal(e)
		}
		start := time.Now()
		_, e = tx.Exec(ctx, `SELECT pg_sleep(2)`)
		var pg *pgconn.PgError
		if !errors.As(e, &pg) || pg.Code != "57014" || time.Since(start) > 1600*time.Millisecond {
			rollbackValidation(tx)
			t.Fatal("native statement timeout not enforced", e)
		}
		rollbackValidation(tx)
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = lock.Exec(ctx, `LOCK TABLE spatial.postal_coverage IN ACCESS EXCLUSIVE MODE`); e != nil {
			_ = lock.Rollback(ctx)
			t.Fatal(e)
		}
		start = time.Now()
		_, e = NewCandidateValidator(ctx, pool, release)
		_ = lock.Rollback(ctx)
		requireGeometryError(t, e, 503, "COVERAGE_UNAVAILABLE")
		if time.Since(start) > 1600*time.Millisecond {
			t.Fatal("lock timeout not bounded")
		}
		if _, e = NewCandidateValidator(ctx, pool, release); e != nil {
			t.Fatal("lock release did not recover", e)
		}
		exec(`UPDATE spatial.postal_releases SET source_kind='admitted' WHERE id=$1`, release)
		_, e = NewCandidateValidator(ctx, pool, release)
		requireGeometryError(t, e, 503, "COVERAGE_UNAVAILABLE")
		exec(`UPDATE spatial.postal_releases SET source_kind='synthetic' WHERE id=$1`, release)
		exec(`INSERT INTO spatial.postal_coverage SELECT $1,'budget-'||n,'product_supported',public.ST_Multi(public.ST_GeomFromGeoJSON($2::text)) FROM generate_series(1,61) n`, release, complexityGeometry("vertices", 5))
		_, e = NewCandidateValidator(ctx, pool, release)
		requireGeometryError(t, e, 503, "COVERAGE_UNAVAILABLE")
		exec(`DELETE FROM spatial.postal_coverage WHERE release_id=$1 AND region_id LIKE 'budget-%'`, release)
		exec(`INSERT INTO spatial.postal_coverage SELECT $1,'points-'||n,'product_supported',public.ST_Multi(public.ST_GeomFromGeoJSON($2::text)) FROM generate_series(1,3) n`, release, complexityGeometry("vertices", 4000))
		_, e = NewCandidateValidator(ctx, pool, release)
		requireGeometryError(t, e, 503, "COVERAGE_UNAVAILABLE")
		exec(`DELETE FROM spatial.postal_coverage WHERE release_id=$1 AND region_id LIKE 'points-%'`, release)
		if _, e = v.Validate(ctx, geometryDocument(t, string(good.Geometry()))); e != nil {
			t.Fatal("SQL timeout/admission recovery", e)
		}
	})
	t.Run("CoverageSnapshotSourceIdentityAndMissingContext", func(t *testing.T) {
		for _, r := range []string{"", "81000000-0000-4000-8000-000000000099", release + "'"} {
			_, e := NewCandidateValidator(ctx, pool, r)
			requireGeometryError(t, e, 503, "COVERAGE_UNAVAILABLE")
		}
		exec(`UPDATE spatial.postal_sources SET source_sha256=repeat('b',64) WHERE release_id=$1`, release)
		changed, e := NewCandidateValidator(ctx, pool, release)
		if e != nil || changed.snapshot == v.snapshot {
			t.Fatal("source hash absent from snapshot", e)
		}
		exec(`DELETE FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported'`, release)
		_, e = NewCandidateValidator(ctx, pool, release)
		requireGeometryError(t, e, 503, "COVERAGE_UNAVAILABLE")
		// The already frozen validator retains its exact coverage bytes, while
		// newly constructed candidates refuse missing context.
		if _, e = v.Validate(ctx, geometryDocument(t, string(good.Geometry()))); e != nil {
			t.Fatal("frozen coverage changed", e)
		}
		exec(`DELETE FROM spatial.postal_sources WHERE release_id=$1 AND role='coverage'`, release)
		_, e = NewCandidateValidator(ctx, pool, release)
		requireGeometryError(t, e, 503, "COVERAGE_UNAVAILABLE")
	})
	t.Run("BoundedCapacityCancellationAndPoolRecovery", func(t *testing.T) {
		// Hold every real pool connection and start two real validation calls.
		// Their two admitted slots block acquiring SQL; the third must refuse.
		one, e := pool.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		two, e := pool.Acquire(ctx)
		if e != nil {
			one.Release()
			t.Fatal(e)
		}
		blocked, cancelBlocked := context.WithCancel(ctx)
		var wg sync.WaitGroup
		errs := make(chan error, 2)
		requests := []Document{geometryDocument(t, string(good.Geometry())), geometryDocument(t, complexityGeometry("vertices", 25000))}
		for _, request := range requests {
			wg.Add(1)
			go func(request Document) {
				defer wg.Done()
				_, e := v.Validate(blocked, request)
				errs <- e
			}(request)
		}
		deadline := time.Now().Add(time.Second)
		for len(v.slots) != 2 && time.Now().Before(deadline) {
			time.Sleep(time.Millisecond)
		}
		if len(v.slots) != 2 {
			cancelBlocked()
			one.Release()
			two.Release()
			wg.Wait()
			t.Fatal("validation barriers not reached")
		}
		_, e = v.Validate(ctx, geometryDocument(t, string(good.Geometry())))
		requireGeometryError(t, e, 429, "VALIDATION_BUSY")
		start := time.Now()
		cancelBlocked()
		wg.Wait()
		close(errs)
		for e := range errs {
			requireGeometryError(t, e, 503, "VALIDATION_UNAVAILABLE")
		}
		one.Release()
		two.Release()
		if time.Since(start) > time.Second || len(v.slots) != 0 {
			t.Fatal("cancelled capacity leaked")
		}
		for i, request := range requests {
			result, err := v.Validate(ctx, request)
			if err != nil || result.Summary().Vertices < 4 || i == 1 && result.Summary().Vertices != 25000 {
				t.Fatal("mixed-size capacity recovery", i, err)
			}
		}
		t.Log("mixed_size_validation admitted_slots=2 excess_status=429 cancellation_and_exact_large_recovery=passed")
		// A native backend is terminated; the pool must replace it without
		// contaminating the next read-only validation transaction.
		conn, e := pool.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		pid := conn.Conn().PgConn().PID()
		exec(`SELECT pg_terminate_backend($1)`, pid)
		conn.Release()
		if _, e = v.Validate(ctx, geometryDocument(t, string(good.Geometry()))); e != nil {
			requireGeometryError(t, e, 503, "VALIDATION_UNAVAILABLE")
			t.Log("terminated backend produced explicit unavailable; caller retries separately")
		}
		if _, e = v.Validate(ctx, geometryDocument(t, string(good.Geometry()))); e != nil {
			t.Fatal("subsequent request did not recover after backend replacement", e)
		}
		already, cancelNow := context.WithCancel(ctx)
		cancelNow()
		_, e = v.Validate(already, geometryDocument(t, string(good.Geometry())))
		requireGeometryError(t, e, 503, "VALIDATION_UNAVAILABLE")
	})
	t.Run("ReadOnlySQLAndNoPriorRevisionEffects", func(t *testing.T) {
		tx, e := validationTx(ctx, pool)
		if e != nil {
			t.Fatal(e)
		}
		var readOnly, role string
		if e = tx.QueryRow(ctx, `SELECT current_setting('transaction_read_only'),current_user`).Scan(&readOnly, &role); e != nil || readOnly != "on" || role != "maps_spatial" {
			rollbackValidation(tx)
			t.Fatal("SQL role/read-only", e)
		}
		if _, e = tx.Exec(ctx, `UPDATE spatial.area_records SET current_revision=current_revision`); e == nil {
			rollbackValidation(tx)
			t.Fatal("validator transaction permitted write")
		}
		rollbackValidation(tx)
		after := scalar(`SELECT (SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)`)
		if after != before {
			t.Fatal("validation mutated prior area/audit state")
		}
	})
}
