//go:build integration

package releases

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/recoveryfence"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routingcontrols"
)

const backupControlPath = "/history/routing-control-withdrawal.json"
const backupControlKey = "backup-lost-control-withdraw-01"
const backupControlDeparture = "2026-10-22T00:00:00Z"

type backupControlWithdrawal struct {
	Key          string         `json:"idempotency_key"`
	Prior        int64          `json:"prior_revision"`
	Receipt      access.Receipt `json:"acknowledged_receipt"`
	PolicyEpoch  int64          `json:"policy_epoch"`
	CatalogHash  string         `json:"catalog_sha256"`
	CompilerHash string         `json:"compiler_sha256"`
	Acknowledged string         `json:"acknowledged_at_utc"`
}

func backupControlStore(t *testing.T, ctx context.Context) (*pgxpool.Pool, *roads.Catalog, *routingcontrols.Compiler, routingcontrols.Rule) {
	t.Helper()
	var fixture struct {
		Graph string                              `json:"graph"`
		IDs   []string                            `json:"ids"`
		Legal map[string]routingcontrols.Legality `json:"legal"`
	}
	raw, err := os.ReadFile("/proof/fixture.json")
	if err != nil || json.Unmarshal(raw, &fixture) != nil || len(fixture.IDs) != 2 {
		t.Fatal("owned corridor graph inspection missing")
	}
	const road = "98000000-0000-4000-8000-000000000003"
	catalog, err := roads.NewCatalog(roads.CatalogDocument{
		Schema: 1, Graph: fixture.Graph, Profile: "p02-native-v1",
		SourceSHA256: "8cdaa786c5ccf9a50e9bbcfe54b082add3921ff93c779d744a89a9ce13634310",
		Edges: []roads.Edge{
			{ID: fixture.IDs[0], Segment: "low-1", RoadID: road, Forward: true, Carriageway: "low", OSMWay: "101", Geometry: [2]roads.Point{{77.590, 12.970}, {77.600, 12.970}}, Nodes: [2]string{"1", "2"}},
			{ID: fixture.IDs[1], Segment: "low-2", RoadID: road, Forward: true, Carriageway: "low", OSMWay: "101", Geometry: [2]roads.Point{{77.600, 12.970}, {77.610, 12.970}}, Nodes: [2]string{"2", "3"}},
		},
	})
	if err != nil {
		t.Fatal("owned corridor catalogue unavailable")
	}
	compiler, err := routingcontrols.NewCompiler(catalog, routingcontrols.Support{Polygon: true}, fixture.Legal)
	if err != nil {
		t.Fatal("owned corridor compiler unavailable")
	}
	pool, err := pgxpool.New(ctx, dsn(t, "routing"))
	if err != nil {
		t.Fatal("routing pool unavailable")
	}
	t.Cleanup(pool.Close)
	rule := routingcontrols.Rule{
		Schema: 1, Graph: fixture.Graph, ProfileRelease: "p02-native-v1", Profile: "car",
		Kind: "polygon_exclusion", From: backupControlDeparture, Until: "2026-10-23T00:00:00Z",
		Polygon: []routingcontrols.Point{{77.5945, 12.9695}, {77.5955, 12.9695}, {77.5955, 12.9705}, {77.5945, 12.9705}, {77.5945, 12.9695}},
	}
	return pool, catalog, compiler, rule
}

func applyBackupControlFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, phase string) string {
	t.Helper()
	if phase == "C" {
		return ""
	}
	pool, catalog, compiler, rule := backupControlStore(t, ctx)
	store := routingcontrols.NewStore(pool, compiler)
	publisher := backupPublisher()
	if phase == "A" {
		if _, err := admin.Exec(ctx, "INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)", rule.Graph, rule.ProfileRelease, catalog.Hash(), catalog.JSON()); err != nil {
			t.Fatal("corridor catalogue registration failed")
		}
		owner, _ := backupSecurityActors()
		draft, err := store.Propose(ctx, owner, "backup-control-propose-01", rule)
		if err != nil {
			t.Fatal("control proposal failed")
		}
		issuer, subject, _, _ := publisher.Authority()
		if err := access.NewRouting(pool).Grant(ctx, owner, draft.ResourceID, draft.Revision, issuer, subject, []string{"read", "publish"}); err != nil {
			t.Fatal("control publisher grant failed")
		}
		approved, err := store.Approve(ctx, publisher, draft.ResourceID, "backup-control-review-01", draft.Revision)
		if err != nil || approved.Revision != 2 {
			t.Fatal("control approval failed")
		}
		accepted, err := store.Compile(ctx, "car", backupControlDeparture)
		if err != nil || !backupControlActive(accepted, approved.ResourceID) {
			t.Fatal("pre-loss control did not affect accepted policy")
		}
		return approved.ResourceID
	}
	id := backupSecurityCheckpoint(t).Control
	receipt, err := store.Withdraw(ctx, publisher, id, backupControlKey, 2)
	if err != nil || receipt.ResourceID != id || receipt.Revision != 3 || receipt.EventID == "" {
		t.Fatal("control withdrawal was not acknowledged")
	}
	var operation string
	if err := admin.QueryRow(ctx, "SELECT operation FROM routing.permission_events WHERE id=$1 AND resource_id=$2 AND revision=$3 AND epoch=$4", receipt.EventID, id, receipt.Revision, receipt.Epoch).Scan(&operation); err != nil || operation != "withdraw" {
		t.Fatal("control withdrawal did not match the authority ledger")
	}
	fresh, err := store.Compile(ctx, "car", backupControlDeparture)
	if err != nil || len(fresh.Policy().Revisions) != 0 || len(fresh.Policy().Payload.Polygons) != 0 {
		t.Fatal("withdrawn control remained active at acknowledged source")
	}
	retainBackupHistory(t, backupControlPath, backupControlWithdrawal{
		backupControlKey, 2, receipt, fresh.Policy().Epoch, catalog.Hash(), compiler.Fingerprint(),
		time.Now().UTC().Format(time.RFC3339Nano),
	})
	return id
}

func backupControlActive(accepted routingcontrols.Accepted, id string) bool {
	policy := accepted.Policy()
	return len(policy.Revisions) == 1 && policy.Revisions[0] == (routingcontrols.Revision{ID: id, Revision: 2}) && len(policy.Payload.Polygons) == 1
}

func TestNativeBackupLostControlFence(t *testing.T) {
	if os.Getenv("MAPS_BACKUP_CONTROLS_FIXTURE") != "owned" {
		t.Skip("requires opt-in physical controls fixture")
	}
	ctx, admin := backupAdmin(t)
	checkpoint := backupSecurityCheckpoint(t)
	pool, catalog, compiler, _ := backupControlStore(t, ctx)
	first := routingcontrols.NewStore(pool, compiler)
	second := routingcontrols.NewStore(pool, compiler)
	stale, err := first.Compile(ctx, "car", backupControlDeparture)
	if err != nil || !backupControlActive(stale, checkpoint.Control) {
		t.Fatal("earlier database did not restore the stale approved control")
	}
	var beforeEpoch int64
	if err := admin.QueryRow(ctx, "SELECT epoch FROM routing.resource_authorities WHERE id=$1", checkpoint.Control).Scan(&beforeEpoch); err != nil {
		t.Fatal("restored control authority epoch unavailable")
	}
	gate, err := recoveryfence.New([]recoveryfence.Scope{recoveryfence.Controls, recoveryfence.Jobs}, 64<<10, 2, nil)
	if err != nil {
		t.Fatal("control scope fence unavailable")
	}
	defer gate.Close()
	calls := 0
	handler := gate.Handler(recoveryfence.Controls, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls++
		accepted, err := first.Compile(r.Context(), "car", backupControlDeparture)
		if err != nil {
			w.WriteHeader(502)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write(accepted.JSON())
	}))
	probe := func(want int, expected routingcontrols.Accepted) {
		t.Helper()
		before := calls
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/fixture/required-control-policy", nil))
		if w.Code != want || want == 503 && (calls != before || strings.Contains(w.Body.String(), checkpoint.Control)) {
			t.Fatal("closed control policy reached compilation or escaped the fence")
		}
		if want == 200 && (calls != before+1 || w.Body.String() != string(expected.JSON())) {
			t.Fatal("released control scope returned incorrect policy")
		}
	}
	probe(503, routingcontrols.Accepted{})
	digest := os.Getenv("MAPS_BACKUP_CONTROL_HISTORY_SHA256")
	publisher := backupPublisher()
	var event backupControlWithdrawal
	var applied access.Receipt
	var fresh routingcontrols.Accepted
	var invalidated bool
	review := recoveryfence.Review{
		ReconcileHistory: func(ctx context.Context) error {
			if err := readBackupHistory(backupControlPath, digest, &event); err != nil {
				return err
			}
			ack, err := time.Parse(time.RFC3339Nano, event.Acknowledged)
			before, priorErr := time.Parse(time.RFC3339Nano, checkpoint.Acknowledged)
			if err != nil || priorErr != nil || !ack.After(before) || event.Key != backupControlKey || event.Prior != 2 ||
				event.Receipt.ResourceID != checkpoint.Control || event.Receipt.Revision != 3 || event.Receipt.Epoch != beforeEpoch+1 ||
				event.Receipt.EventID == "" || event.PolicyEpoch != stale.Policy().Epoch+1 || event.CatalogHash != catalog.Hash() || event.CompilerHash != compiler.Fingerprint() {
				return errors.New("control history does not match the restored scope")
			}
			applied, err = first.Withdraw(ctx, publisher, checkpoint.Control, event.Key, event.Prior)
			if err != nil || applied.ResourceID != event.Receipt.ResourceID || applied.Revision != event.Receipt.Revision || applied.Epoch != event.Receipt.Epoch || applied.EventID == "" {
				return errors.New("current control withdrawal replay failed")
			}
			return nil
		},
		Invalidate: func(context.Context) error {
			invalidated = true
			return nil
		},
		VerifyCurrent: func(ctx context.Context) error {
			if !invalidated {
				return errors.New("control invalidation stage was skipped")
			}
			for _, store := range []routingcontrols.Store{first, second} {
				accepted, err := store.Compile(ctx, "car", backupControlDeparture)
				policy := accepted.Policy()
				if err != nil || policy.Epoch != event.PolicyEpoch || len(policy.Revisions) != 0 || len(policy.Payload.Polygons) != 0 ||
					accepted.RouteCacheKey([]byte("owned-two-corridor-request")) == stale.RouteCacheKey([]byte("owned-two-corridor-request")) {
					return errors.New("withdrawn control remained active or reused stale policy cache identity")
				}
				fresh = accepted
			}
			return nil
		},
	}
	ticket := gate.Ticket()
	err = gate.Reconcile(ctx, ticket, recoveryfence.Controls, review)
	if digest == "" {
		if !errors.Is(err, recoveryfence.ErrFenced) || invalidated || gate.Ready(recoveryfence.Controls) {
			t.Fatal("missing control history released required policy")
		}
		probe(503, routingcontrols.Accepted{})
		t.Log("missing history on physical fallback kept stale required control fenced")
		return
	}
	if err != nil || !gate.Ready(recoveryfence.Controls) || gate.Ready(recoveryfence.Jobs) {
		t.Fatal("verified withdrawal did not open exactly the Controls scope")
	}
	probe(200, fresh)
	repeated, err := second.Withdraw(ctx, publisher, checkpoint.Control, event.Key, event.Prior)
	if err != nil || repeated != applied || gate.Reconcile(ctx, ticket, recoveryfence.Controls, review) != nil {
		t.Fatal("replaying retained control withdrawal changed its effect")
	}
	var events int
	if err := admin.QueryRow(ctx, "SELECT count(*) FROM routing.permission_events WHERE resource_id=$1 AND operation='withdraw'", checkpoint.Control).Scan(&events); err != nil || events != 1 {
		t.Fatal("withdrawal replay duplicated control authority events")
	}
	writeBackupControlPolicies(t, stale, fresh)
	fmt.Printf("lost_control_recovery verified_history_sha256=%s restored_policy_epoch=%d reconciled_policy_epoch=%d\n", digest, stale.Policy().Epoch, fresh.Policy().Epoch)
}

func writeBackupControlPolicies(t *testing.T, stale, fresh routingcontrols.Accepted) {
	t.Helper()
	type engineCase struct {
		Name   string          `json:"name"`
		Policy json.RawMessage `json:"policy"`
		Points [][2]float64    `json:"points"`
		High   bool            `json:"high"`
	}
	points := [][2]float64{{77.590, 12.970}, {77.610, 12.970}}
	raw, err := json.Marshal([]engineCase{
		{"restored-stale-control", stale.JSON(), points, true},
		{"reconciled-withdrawn-control", fresh.JSON(), points, false},
	})
	if err != nil || os.WriteFile("/proof/engine-cases.json", raw, 0o600) != nil {
		t.Fatal("could not retain physical replay policies for the native engine")
	}
}
