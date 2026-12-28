//go:build integration

package quality

import (
	"context"
	"encoding/json"
	"fmt"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
)

func TestNativeQuality(t *testing.T) {
	if os.Getenv("MAPS_INGEST_FIXTURE") != "owned-disposable" {
		t.Fatal("use make quality-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
	defer cancel()
	raw, _ := os.ReadFile("/secrets/operator_dsn")
	admin, e := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal(e)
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
		t.Fatal(e)
	}
	var create string
	_ = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, config.User, config.Password).Scan(&create)
	if _, e = admin.Exec(ctx, create); e != nil {
		t.Fatal("fixture role")
	}
	if _, e = admin.Exec(ctx, `GRANT maps_ingest TO `+pgx.Identifier{config.User}.Sanitize()); e != nil {
		t.Fatal(e)
	}
	const baselineSQL = `SELECT json_agg(s ORDER BY id)::text FROM(SELECT id,revision,public.ST_AsEWKB(geom) geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures)s`
	var serving string
	if e = admin.QueryRow(ctx, baselineSQL).Scan(&serving); e != nil {
		t.Fatal(e)
	}
	type reply struct {
		Status, Artifact, SHA256 string
		Issue                    *ingestion.Issue
	}
	sequence := 0
	invoke := func(t *testing.T, args []string, want string) reply {
		t.Helper()
		output, e := exec.CommandContext(ctx, "/maps-quality", args...).CombinedOutput()
		var r reply
		if json.Unmarshal(output, &r) != nil {
			t.Fatalf("unsafe command output %s", output)
		}
		if want == "" {
			if e != nil || r.Status != "recorded" {
				t.Fatalf("failed command %s", output)
			}
		} else if e == nil || r.Issue == nil || r.Issue.Code != want {
			t.Fatalf("wanted %s got %s", want, output)
		}
		t.Logf("argv=%q output=%s", args, output)
		var actual string
		if e = admin.QueryRow(ctx, baselineSQL).Scan(&actual); e != nil || actual != serving {
			t.Fatal("serving data changed")
		}
		return r
	}
	inspect := func(t *testing.T, name string, extra ...string) (*Report, reply) {
		t.Helper()
		sequence++
		release := fmtRelease(sequence)
		args := []string{"inspect", "--root", "/fixtures", "--output-root", "/fixtures/reports", "--manifest", "qa-" + name + "-manifest.json", "--release", release, "--dsn-file", "/secrets/ingest_dsn", "--local-insecure"}
		args = append(args, extra...)
		result := invoke(t, args, "")
		raw, e := os.ReadFile("/fixtures/reports/" + result.Artifact)
		if e != nil || digest.Hex(raw) != result.SHA256 {
			t.Fatal("report artifact missing or wrong hash")
		}
		report, e := DecodeReport(raw, result.SHA256)
		if e != nil {
			t.Fatal(e)
		}
		if report.ProductionAdmitted || !report.ReviewRequired || !report.Source.Synthetic {
			t.Fatal("fixture/source gate confusion")
		}
		original, e := os.ReadFile("/fixtures/" + report.Source.OriginalURI)
		if e != nil || digest.Hex(original) != report.Source.SHA256 {
			t.Fatal("original changed")
		}
		return report, result
	}
	review := func(t *testing.T, r reply, decision, want string) reply {
		return invoke(t, []string{"review", "--root", "/fixtures", "--output-root", "/fixtures/reports", "--report", "reports/" + r.Artifact, "--expected-sha", r.SHA256, "--reviewer", "fixture-operator", "--reason", "synthetic reviewed geometry and strata", "--decision", decision}, want)
	}
	t.Run("P04T010UnchangedQuarantine", func(t *testing.T) {
		report, r := inspect(t, "invalid")
		f := report.Features[0]
		if !f.Quarantined || f.Canonical.Valid || f.Repair == nil || !f.Repair.Polygon() || f.Canonical.SHA256 == f.Repair.SHA256 || f.Canonical.Area != nil {
			t.Fatal("silent repair or invented metric")
		}
		before, _ := os.ReadFile("/fixtures/reports/" + r.Artifact)
		review(t, r, "decline", "")
		after, _ := os.ReadFile("/fixtures/reports/" + r.Artifact)
		if string(before) != string(after) {
			t.Fatal("review replaced report")
		}
		t.Logf("original_sha256=%s canonical_invalid=%s preview=%s", report.Source.SHA256, f.Canonical.Reason, f.Repair.Type)
	})
	t.Run("P04T011SplitApprovalDeclineStaleAndCollision", func(t *testing.T) {
		report, r := inspect(t, "invalid")
		f := report.Features[0]
		if !f.StructureChanged || f.Canonical.Parts != 1 || f.Repair.Parts != 2 || f.AreaDelta != nil || f.Repair.Area == nil || *f.Repair.Area <= 0 {
			t.Fatal("split/undefined original area concealed")
		}
		args := []string{"review", "--root", "/fixtures", "--output-root", "/fixtures/reports", "--report", "reports/" + r.Artifact, "--expected-sha", strings.Repeat("0", 64), "--reviewer", "fixture-operator", "--reason", "stale", "--decision", "approve"}
		invoke(t, args, "REPORT_HASH_MISMATCH")
		approved := review(t, r, "approve", "")
		raw, _ := os.ReadFile("/fixtures/reports/" + approved.Artifact)
		var d Decision
		_ = json.Unmarshal(raw, &d)
		if d.ProductionAdmitted || d.ReportSHA != r.SHA256 || len(d.Derivatives) != 1 || d.Derivatives[0] != f.Repair.SHA256 {
			t.Fatal("unbound review")
		}
		review(t, r, "decline", "ARTIFACT_EXISTS_OR_UNAVAILABLE")
		current, _ := os.ReadFile("/fixtures/reports/" + approved.Artifact)
		if string(raw) != string(current) {
			t.Fatal("decision clobbered")
		}
	})
	t.Run("CollapsedAndCollectionRepairsFailClosed", func(t *testing.T) {
		for _, name := range []string{"collapsed", "collection"} {
			r, p := inspect(t, name)
			f := r.Features[0]
			if !f.Quarantined || f.RepairReviewable || f.Repair == nil {
				t.Fatal("collapse/collection discarded")
			}
			review(t, p, "approve", "NONPOLYGON_REPAIR_UNSUPPORTED")
			review(t, p, "decline", "")
		}
	})
	t.Run("P04T012HoleIslandPrecision", func(t *testing.T) {
		r, _ := inspect(t, "hole-island")
		f := r.Features[0]
		if f.Quarantined || f.Canonical.Parts != 2 || f.Canonical.Holes != 1 || f.Repair != nil {
			t.Fatal("valid holes/islands repaired")
		}
		var hole, island bool
		e = admin.QueryRow(ctx, `WITH g AS(SELECT public.ST_GeomFromEWKB(decode($1,'hex')) g) SELECT public.ST_Covers(g,public.ST_SetSRID(public.ST_Point(2.007,2.007),4326)),public.ST_Covers(g,public.ST_SetSRID(public.ST_Point(2.032,2.002),4326)) FROM g`, f.Canonical.EWKB).Scan(&hole, &island)
		if e != nil || hole || !island {
			t.Fatal("canonical meaning lost", e)
		}
	})
	t.Run("P04T013TinyEdgeSurvivesDisplayLoss", func(t *testing.T) {
		r, _ := inspect(t, "precision")
		a, b := r.Features[0], r.Features[1]
		if b.Display == nil || !b.Display.Shape.Empty || b.Display.InputSHA256 != b.Canonical.SHA256 || b.Display.Shape.SHA256 == b.Canonical.SHA256 {
			t.Fatal("display lineage/collapse not visible")
		}
		var length float64
		e = admin.QueryRow(ctx, `SELECT public.ST_Length(public.ST_CollectionExtract(public.ST_Intersection(public.ST_Boundary(public.ST_GeomFromEWKB(decode($1,'hex'))),public.ST_Boundary(public.ST_GeomFromEWKB(decode($2,'hex')))),2)::public.geography,true)`, a.Canonical.EWKB, b.Canonical.EWKB).Scan(&length)
		if e != nil || length <= 0 || length >= .002 {
			t.Fatal("tiny canonical edge lost", length, e)
		}
		if len(r.Pairs) != 1 || r.Pairs[0].SharedMetres != length {
			t.Fatal("diagnostic used display shape")
		}
		t.Logf("canonical_positive_shared_m=%.14g display_empty=true", length)
	})
	t.Run("P04T014IndependentGeodesicAreaPerimeter", func(t *testing.T) {
		r, _ := inspect(t, "metrics")
		raw, _ := os.ReadFile("/fixtures/quality/metric-oracles.json")
		var oracle struct {
			AreaTolerance   float64 `json:"area_absolute_tolerance_m2"`
			LengthTolerance float64 `json:"length_absolute_tolerance_m"`
			Records         []struct {
				ID     string  `json:"source_feature_id"`
				Area   float64 `json:"area_m2"`
				Length float64 `json:"perimeter_m"`
			} `json:"records"`
		}
		if json.Unmarshal(raw, &oracle) != nil || len(oracle.Records) != 2 {
			t.Fatal("independent oracle unavailable")
		}
		for i, f := range r.Features {
			o := oracle.Records[i]
			if f.ID != o.ID || f.Canonical.Area == nil || f.Canonical.Perimeter == nil || math.Abs(*f.Canonical.Area-o.Area) > oracle.AreaTolerance || math.Abs(*f.Canonical.Perimeter-o.Length) > oracle.LengthTolerance {
				t.Fatalf("metric mismatch %+v oracle=%+v", f.Canonical, o)
			}
			t.Logf("id=%s area_m2=%.14g oracle_m2=%.14g perimeter_m=%.14g oracle_m=%.14g", f.ID, *f.Canonical.Area, o.Area, *f.Canonical.Perimeter, o.Length)
		}
	})
	t.Run("P04T027StratifiedDriftAndExplicitReview", func(t *testing.T) {
		base, b := inspect(t, "baseline")
		if len(base.MissingStrata) != 0 {
			t.Fatal("baseline fixture missing stratum")
		}
		review(t, b, "approve", "")
		r, p := inspect(t, "drift", "--baseline", "reports/"+b.Artifact, "--baseline-sha", b.SHA256)
		d := r.Drift
		if d == nil || d.CodeCountBefore != 7 || d.CodeCountAfter != 4 || d.BaselineSHA256 != b.SHA256 || len(r.MissingStrata) != 3 {
			t.Fatal("drift counts/binding missing")
		}
		found := map[string]bool{}
		for _, f := range d.Findings {
			found[f.Code+":"+f.FeatureID] = true
		}
		for _, key := range []string{"STATE_CHANGED:area-0", "FEATURE_REMOVED:area-6", "STRATUM_LOST:island", "CODE_COUNT_DRIFT:all"} {
			if !found[key] {
				t.Fatal("missing specific finding", key)
			}
		}
		review(t, p, "decline", "")
		// Total code count is unchanged, but a metro shape is replaced by an
		// independently authored far-away, unreviewed geographic feature.
		equal, er := inspect(t, "equal-count-drift", "--baseline", "reports/"+b.Artifact, "--baseline-sha", b.SHA256)
		if equal.Drift == nil || equal.Drift.CodeCountBefore != 7 || equal.Drift.CodeCountAfter != 7 || equal.Drift.CodeDeltaFraction != 0 || !equal.ReviewRequired || equal.ProductionAdmitted {
			t.Fatal("equal count hid geographic change")
		}
		findings := map[string]bool{}
		for _, f := range equal.Drift.Findings {
			findings[f.Code+":"+f.FeatureID] = true
		}
		for _, want := range []string{"FEATURE_REMOVED:area-0", "FEATURE_ADDED:unreviewed-replacement", "STRATUM_LOST:metro"} {
			if !findings[want] {
				t.Fatal("missing count-preserving change", want)
			}
		}
		raw, e := os.ReadFile("/fixtures/reports/" + er.Artifact)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = Review(raw, er.SHA256, "approve", "fixture-operator", ""); e == nil {
			t.Fatal("unexplained change approved")
		}
		review(t, er, "decline", "")
		t.Log("source_feature_count=7 postal_code_count=7 unchanged; removed metro and far-away unreviewed replacement remain explicit; office entities are not inferred from polygon rows; blank review refuses; no source admission")
	})
	t.Run("DuplicateOverlapAndProximityDiagnostics", func(t *testing.T) {
		r, _ := inspect(t, "pairs")
		found := map[string]bool{}
		for _, p := range r.Pairs {
			found[p.Kind] = true
			if p.Kind == "proximity_only" && (p.DistanceMetres <= 0 || p.SharedMetres != 0) {
				t.Fatal("gap became shared edge")
			}
		}
		for _, k := range []string{"duplicate_area", "interior_overlap", "proximity_only"} {
			if !found[k] {
				t.Fatal("missing quality finding", k)
			}
		}
	})
	t.Run("QualityBudgetAndCoordinateRejection", func(t *testing.T) {
		// Test our own 32-feature boundary independently of the W01 1000 cap.
		root := t.TempDir()
		source := func(body []byte) string {
			h := digest.Hex(body)
			uri := "data/originals/sha256/" + h[:2] + "/" + h + "/original"
			if e := os.MkdirAll(filepath.Dir(filepath.Join(root, uri)), 0700); e != nil {
				t.Fatal(e)
			}
			if e := os.WriteFile(filepath.Join(root, uri), body, 0400); e != nil {
				t.Fatal(e)
			}
			m := ingestion.Manifest{SchemaVersion: 1, SourceID: "quality-budget", RecordKind: "original", SHA256: h, Bytes: int64(len(body)), OriginalURI: uri, CRS: "EPSG:4326", Synthetic: true, Acquisition: "acquired", Availability: "passed"}
			raw, _ := json.Marshal(m)
			name := h + ".json"
			if e := os.WriteFile(filepath.Join(root, name), raw, 0400); e != nil {
				t.Fatal(e)
			}
			return name
		}
		call := func(body []byte, want string) reply {
			sequence++
			return invoke(t, []string{"inspect", "--root", root, "--output-root", "/fixtures/reports", "--manifest", source(body), "--release", fmtRelease(sequence), "--dsn-file", "/secrets/ingest_dsn", "--local-insecure"}, want)
		}
		rows := []any{}
		for n := 1; n <= 33; n++ {
			x := float64(n)
			rows = append(rows, map[string]any{"type": "Feature", "properties": map[string]any{"source_feature_id": "budget-" + strconv.Itoa(n), "postal_code": "123456", "state_id": "s1", "review_stratum": "rural"}, "geometry": map[string]any{"type": "Polygon", "coordinates": [][][]float64{{{x, 1}, {x + .001, 1}, {x + .001, 1.001}, {x, 1.001}, {x, 1}}}}})
			if n >= 31 {
				raw, _ := json.Marshal(map[string]any{"type": "FeatureCollection", "features": rows})
				want := ""
				if n == 33 {
					want = "TOO_COMPLEX"
				}
				r := call(raw, want)
				if n <= 32 {
					data, _ := os.ReadFile("/fixtures/reports/" + r.Artifact)
					report, e := DecodeReport(data, r.SHA256)
					if e != nil || len(report.Features) != n {
						t.Fatal("budget boundary", e)
					}
				}
			}
		}
		for _, coordinate := range []string{"181,1", "1,91", "1e309,1", "NaN,1", "Infinity,1"} {
			body := []byte(`{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"source_feature_id":"invalid-coordinate"},"geometry":{"type":"Polygon","coordinates":[[[` + coordinate + `],[1,1],[1,2],[` + coordinate + `]]]}}]}`)
			want := "INVALID_COORDINATE"
			if strings.Contains(coordinate, "NaN") || strings.Contains(coordinate, "Infinity") {
				want = "MALFORMED_JSON"
			}
			call(body, want)
		}
		t.Log("quality feature L-1/L/L+1=31/32/33; nonfinite/out-of-range coordinates reject without clamping or an artifact")
	})
	t.Run("LexicalSourceAndUnknownMetadata", func(t *testing.T) {
		r, _ := inspect(t, "metadata")
		f := r.Features[0]
		if digest.Hex([]byte(f.OriginalGeometry)) != f.SourceGeometrySHA || !strings.Contains(f.OriginalGeometry, "\n") {
			t.Fatal("lexical geometry representation changed")
		}
		codes := map[string]bool{}
		for _, c := range f.Findings {
			codes[c] = true
		}
		if !codes["STRATUM_UNKNOWN"] || !codes["STATE_UNKNOWN"] || !codes["POSTAL_CODE_INVALID"] || len(r.MissingStrata) != 7 {
			t.Fatal("missing metadata inferred")
		}
	})
	t.Run("NoStagingMutationAndRestrictedPermissions", func(t *testing.T) {
		var n int
		if e = admin.QueryRow(ctx, `SELECT (SELECT count(*) FROM ingest.objects)+(SELECT count(*) FROM ingest.postal_batches)`).Scan(&n); e != nil || n != 0 {
			t.Fatal("QA mutated staging", e)
		}
		conn, e := pgx.ConnectConfig(ctx, config)
		if e != nil {
			t.Fatal(e)
		}
		defer conn.Close(context.Background())
		for _, q := range []string{`SELECT * FROM spatial.engineering_fixtures`, `UPDATE ingest.postal_batches SET production_admitted=true`, `UPDATE spatial.engineering_fixtures SET revision=revision+1`, `SET ROLE maps_migrator`} {
			if _, e = conn.Exec(ctx, q); e == nil {
				t.Fatal("worker privilege exceeded")
			}
		}
		t.Logf("serving_sha256=%s staging_objects=0 postal_batches=0 permission_denials=4", digest.Hex([]byte(serving)))
	})
	for _, n := range []string{"memory.peak", "memory.max"} {
		raw, e := os.ReadFile(filepath.Join("/sys/fs/cgroup", n))
		if e != nil {
			t.Fatal(e)
		}
		t.Logf("worker_cgroup_%s=%s", strings.ReplaceAll(n, ".", "_"), strings.TrimSpace(string(raw)))
	}
}
func fmtRelease(n int) string { return "00000000-0000-4000-8000-" + fmt.Sprintf("%012d", n) }
