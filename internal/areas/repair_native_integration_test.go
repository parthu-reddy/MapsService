//go:build integration

package areas

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"reflect"
	"strings"

	"testing"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
)

func runRepairConsentNative(t *testing.T, ctx context.Context, repo Repository, v *Validator, a fixtureIdentity) {
	t.Helper()
	admin, err := pgx.Connect(ctx, revisionDSN(t, "operator"))
	if err != nil {
		t.Fatal(err)
	}
	defer admin.Close(context.Background())
	var oracle struct {
		Input    string          `json:"input_document_json"`
		InputSHA string          `json:"input_sha256"`
		Valid    string          `json:"valid_document_json"`
		Expected json.RawMessage `json:"expected_geometry"`
		Metrics  struct {
			Area      float64 `json:"area_m2"`
			Perimeter float64 `json:"perimeter_m"`
		} `json:"metrics"`
	}
	raw, err := os.ReadFile("/fixtures/repair-consent.json")
	if err != nil || json.Unmarshal(raw, &oracle) != nil {
		t.Fatal("missing independent repair oracle", err)
	}
	roles, err := admin.Query(ctx, `SELECT subject,role,approved,active FROM spatial.actor_authorities WHERE issuer='urn:owned-area-fixture' AND subject IN ('A','B','publisher')`)
	if err != nil {
		t.Fatal(err)
	}
	authorities := map[string]string{}
	for roles.Next() {
		var subject, role string
		var approved, active bool
		if roles.Scan(&subject, &role, &approved, &active) != nil || !approved || !active {
			roles.Close()
			t.Fatal("fixture authorities unavailable")
		}
		authorities[subject] = role
	}
	err = roles.Err()
	roles.Close()
	if err != nil || !reflect.DeepEqual(authorities, map[string]string{"A": "editor", "B": "editor", "publisher": "publisher"}) {
		t.Fatal("distinct approved authority fixtures", authorities, err)
	}
	count := func() string {
		t.Helper()
		var x string
		if err := admin.QueryRow(ctx, `SELECT (SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.area_repair_consents)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_receipts)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)`).Scan(&x); err != nil {
			t.Fatal(err)
		}
		return x
	}
	input := revisionDoc(t, oracle.Input)
	created, err := repo.Create(ctx, a, "repair-consent-base-0001", revisionDoc(t, oracle.Valid))
	if err != nil {
		t.Fatal(err)
	}
	before, err := repo.Get(ctx, a, created.ResourceID)
	if err != nil {
		t.Fatal(err)
	}
	baseline := count()
	var wire []map[string]any
	post := func(who access.Identity, expected int64, key, match string) int {
		t.Helper()
		r := httptest.NewRequest("POST", "/api/v1/areas/"+created.ResourceID+"/repair", strings.NewReader(oracle.Input))
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("Idempotency-Key", key)
		r.Header.Set("If-Repair-Match", `"area-repair:`+match+`"`)
		r.Header.Set("If-Match", (RevisionInfo{ID: created.ResourceID, Revision: expected}).ETag())
		w := httptest.NewRecorder()
		h := RepairHandler(repo, func(*http.Request) access.Identity { return who })
		var diagnostic bytes.Buffer
		server.HandlerWithTelemetry("spatial", h, nil, httpapi.NewTelemetry("spatial", &diagnostic)).ServeHTTP(w, r)
		if w.Code == 503 {
			found := false
			for _, line := range strings.Split(strings.TrimSpace(diagnostic.String()), "\n") {
				var event map[string]any
				if json.Unmarshal([]byte(line), &event) != nil {
					t.Fatal("invalid repair diagnostic")
				}
				if event["stage"] == "area_repair_consent_write" {
					found = true
					if event["error_kind"] != "constraint_violation" || event["sqlstate"] != "23514" || event["request_id"] != w.Header().Get("X-Request-ID") || event["duration_seconds"] == nil {
						t.Fatal("repair failure cause/correlation missing", event)
					}
				}
			}
			if !found || strings.Contains(diagnostic.String(), "12.974") || strings.Contains(diagnostic.String(), "Repair consent") {
				t.Fatal("missing or private repair diagnostic")
			}
		}
		wire = append(wire, map[string]any{"path": r.URL.Path, "method": r.Method, "status": w.Code, "body": json.RawMessage(w.Body.Bytes()), "request_id": w.Header().Get("X-Request-ID")})
		return w.Code
	}
	defer func() {
		b, _ := json.Marshal(wire)
		if e := os.WriteFile("/results/repair-command-boundaries.json", b, 0600); e != nil {
			t.Error(e)
		}
	}()

	preview, err := v.RepairPreview(ctx, input)
	if err != nil || preview.InputSHA256 != oracle.InputSHA || preview.Summary == nil || preview.Summary.Parts != 2 || preview.Summary.Holes != 0 {
		t.Fatal("independent repair input/part oracle", preview, err)
	}
	if math.Abs(preview.Summary.AreaM2-oracle.Metrics.Area) > math.Max(.002, oracle.Metrics.Area*1e-9) || math.Abs(preview.Summary.PerimeterM-oracle.Metrics.Perimeter) > .00001 {
		t.Fatal("independent repair metrics", preview.Summary, oracle.Metrics)
	}
	var deviation float64
	if err = admin.QueryRow(ctx, `SELECT public.ST_HausdorffDistance(public.ST_GeomFromGeoJSON($1::text),public.ST_GeomFromGeoJSON($2::text))`, string(preview.Geometry), string(oracle.Expected)).Scan(&deviation); err != nil || deviation > 1e-11 {
		t.Fatal("independent triangle geometry", deviation, err)
	}
	unchanged, err := repo.Get(ctx, a, created.ResourceID)
	if err != nil || count() != baseline || !reflect.DeepEqual(before, unchanged) {
		t.Fatal("preview/decline changed server state", err)
	}
	wrong, err := repo.AcceptRepair(ctx, a, created.ResourceID, 1, "repair-preview-wrong-0001", input, strings.Repeat("f", 64))
	var issue *Issue
	if !errors.As(err, &issue) || issue.Code != "REPAIR_PREVIEW_CHANGED" || wrong.ResourceID != "" || count() != baseline {
		t.Fatal("wrong preview had effects", wrong, err)
	}
	changed := revisionDoc(t, strings.Replace(oracle.Input, "Repair consent", "Different consent", 1))
	if _, err = repo.AcceptRepair(ctx, a, created.ResourceID, 1, "repair-original-wrong-0001", changed, preview.PreviewSHA256); !errors.As(err, &issue) || issue.Code != "REPAIR_PREVIEW_CHANGED" || count() != baseline {
		t.Fatal("preview not bound to complete original document", err)
	}
	if code := post(a, 1, "repair-http-wrong-0001", strings.Repeat("f", 64)); code != 409 || count() != baseline {
		t.Fatal("HTTP preview refusal", code)
	}
	accepted, err := repo.AcceptRepair(ctx, a, created.ResourceID, 1, "repair-consent-accept-0001", input, preview.PreviewSHA256)
	if err != nil || accepted.Revision != 2 {
		t.Fatal("explicit acceptance", accepted, err)
	}
	saved, err := repo.Get(ctx, a, created.ResourceID)
	if err != nil || saved.Repair == nil || saved.Repair.Revision != 2 || saved.Repair.InputSHA256 != oracle.InputSHA || saved.Repair.PreviewSHA256 != preview.PreviewSHA256 || saved.Repair.Reason != RepairReason || saved.Repair.Algorithm != RepairAlgorithm || !bytes.Equal(saved.Document, preview.Document) {
		t.Fatal("immutable derivative provenance", saved, err)
	}
	after := count()
	var auditCount, receiptCount, outboxCount int
	if err = admin.QueryRow(ctx, `SELECT (SELECT count(*) FROM spatial.permission_events WHERE resource_id=$1),(SELECT count(*) FROM spatial.mutation_receipts r JOIN spatial.permission_events e ON e.id=r.event_id WHERE e.resource_id=$1),(SELECT count(*) FROM spatial.mutation_outbox WHERE resource_id=$1)`, created.ResourceID).Scan(&auditCount, &receiptCount, &outboxCount); err != nil || auditCount != 2 || receiptCount != 2 || outboxCount != 2 {
		t.Fatal("repair commit missing unique create/edit audit, receipt or outbox", auditCount, receiptCount, outboxCount, err)
	}
	if code := post(a, 1, "repair-consent-accept-0001", preview.PreviewSHA256); code != 200 || count() != after {
		t.Fatal("HTTP durable repair receipt replay", code)
	}
	replayed, err := repo.AcceptRepair(ctx, a, created.ResourceID, 1, "repair-consent-accept-0001", input, preview.PreviewSHA256)
	if err != nil || replayed != accepted || count() != after {
		t.Fatal("repair retry duplicated logical mutation", err)
	}
	if _, err = repo.AcceptRepair(ctx, a, created.ResourceID, 1, "repair-consent-accept-0001", changed, preview.PreviewSHA256); !errors.As(err, &issue) || issue.Code != "IDEMPOTENCY_CONFLICT" || count() != after {
		t.Fatal("changed repair retry accepted", err)
	}
	if _, err = repo.AcceptRepair(ctx, fixtureIdentity{"B", a.expires}, created.ResourceID, 2, "repair-consent-other-0001", input, preview.PreviewSHA256); !errors.Is(err, access.ErrNotFound) && !errors.Is(err, access.ErrDenied) {
		t.Fatal("other editor repaired owner geometry", err)
	}
	if _, err = repo.GetRevision(ctx, fixtureIdentity{"B", a.expires}, created.ResourceID, 2); !errors.Is(err, access.ErrNotFound) {
		t.Fatal("private provenance disclosed", err)
	}
	if _, err = repo.AcceptRepair(ctx, a, created.ResourceID, 1, "repair-consent-stale-0001", input, preview.PreviewSHA256); !errors.As(err, &issue) || issue.Code != "STALE_REVISION" || count() != after {
		t.Fatal("stale repair overwrote current area", err)
	}
	if code := post(a, 1, "repair-http-stale-0001", preview.PreviewSHA256); code != 412 || count() != after {
		t.Fatal("HTTP stale repair refusal", code)
	}
	// An actual final INSERT fault must roll back the already inserted area
	// revision and leave the audit, receipt, outbox and current head unchanged.
	if _, err = admin.Exec(ctx, `ALTER TABLE spatial.area_repair_consents ADD CONSTRAINT owned_repair_fault CHECK(revision<>3) NOT VALID`); err != nil {
		t.Fatal(err)
	}
	defer admin.Exec(context.Background(), `ALTER TABLE spatial.area_repair_consents DROP CONSTRAINT IF EXISTS owned_repair_fault`)
	if code := post(a, 2, "repair-consent-fault-0001", preview.PreviewSHA256); code != 503 || count() != after {
		t.Fatal("repair provenance failure was not atomic", code)
	}
	if _, err = admin.Exec(ctx, `ALTER TABLE spatial.area_repair_consents DROP CONSTRAINT owned_repair_fault`); err != nil {
		t.Fatal(err)
	}
	// Domain access never gains UPDATE/DELETE on immutable consent records.
	for _, sql := range []string{`UPDATE spatial.area_repair_consents SET reason_code=reason_code`, `DELETE FROM spatial.area_repair_consents`} {
		tx, e := repo.Authority.DB.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		_, e = tx.Exec(ctx, sql)
		tx.Rollback(ctx)
		if e == nil {
			t.Fatal("immutable consent service privilege")
		}
	}
	ordinary, err := repo.Replace(ctx, a, created.ResourceID, 2, "repair-normal-replace-0001", revisionDoc(t, oracle.Valid))
	if err != nil || ordinary.Revision != 3 {
		t.Fatal(err)
	}
	latest, err := repo.Get(ctx, a, created.ResourceID)
	if err != nil || latest.Repair != nil {
		t.Fatal("repair reason inherited by unrelated revision", err)
	}
	historical, err := repo.GetRevision(ctx, a, created.ResourceID, 2)
	if err != nil || !reflect.DeepEqual(historical, saved) {
		t.Fatal("repair history changed", err)
	}
	copy, err := repo.AcceptRepair(ctx, a, "", 0, "repair-consent-new-0001", input, preview.PreviewSHA256)
	if err != nil || copy.Revision != 1 {
		t.Fatal("accepted repair creates separate area", err)
	}
	copySnapshot, err := repo.Get(ctx, a, copy.ResourceID)
	if err != nil || copySnapshot.Repair == nil || copySnapshot.Repair.Revision != 1 || !bytes.Equal(copySnapshot.Document, saved.Document) {
		t.Fatal("new repair provenance", err)
	}
	if _, err = repo.Archive(ctx, a, created.ResourceID, 3, "repair-fixture-archive-0001"); err != nil {
		t.Fatal(err)
	}
	if _, err = repo.Archive(ctx, a, copy.ResourceID, 1, "repair-fixture-archive-0002"); err != nil {
		t.Fatal(err)
	}
	proof, _ := json.Marshal(map[string]any{"authorities": authorities, "preview": preview, "accepted": accepted, "snapshot": saved, "replayed": replayed, "audit_count_after_acceptance": auditCount, "receipt_count_after_acceptance": receiptCount, "outbox_count_after_acceptance": outboxCount, "ordinary_revision": ordinary.Revision, "historical": historical, "independent_coordinate_deviation": deviation, "independent_metrics": oracle.Metrics, "preview_and_decline_unchanged": true, "atomic_failed_provenance_insert": true, "scope": "Synthetic fixed-principal repair consent procedure; no Java/source/production acceptance."})
	if err = os.WriteFile("/results/repair-consent-native.json", proof, 0600); err != nil {
		t.Fatal(err)
	}
}
