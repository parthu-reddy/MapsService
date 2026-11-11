//go:build integration

package releases

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areapublication"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/recoveryfence"
)

const backupPublicationPath = "/history/area-publication-withdrawal.json"
const backupWithdrawalKey = "backup-lost-publication-withdraw-01"

type backupPublicationWithdrawal struct {
	Key          string         `json:"idempotency_key"`
	Prior        int64          `json:"prior_revision"`
	Receipt      access.Receipt `json:"acknowledged_receipt"`
	Acknowledged string         `json:"acknowledged_at_utc"`
}

func backupPublisher() principal {
	return principal{"upgrade-publisher", time.Now().Add(time.Hour), true}
}

func applyBackupPublicationFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, repo areas.Repository, phase string, doc areas.Document) string {
	t.Helper()
	publisher := backupPublisher()
	service := areapublication.Service{Areas: repo}
	switch phase {
	case "A":
		owner, _ := backupSecurityActors()
		area, err := repo.Create(ctx, owner, "backup-publication-create-01", doc)
		if err != nil {
			t.Fatal("publication fixture creation failed")
		}
		issuer, subject, _, _ := publisher.Authority()
		if err := repo.Authority.Grant(ctx, owner, area.ResourceID, area.Revision, issuer, subject, []string{"read", "publish"}); err != nil {
			t.Fatal("publication fixture publisher grant failed")
		}
		published, err := repo.Publish(ctx, publisher, area.ResourceID, area.Revision, "backup-publication-review-01")
		if err != nil || published.Revision != 2 {
			t.Fatal("publication fixture distinct review failed")
		}
		if projection, err := service.Public(ctx, area.ResourceID, ""); err != nil || projection.Area.Revision != published.Revision {
			t.Fatal("publication fixture anonymous projection missing")
		}
		return area.ResourceID
	case "B":
		id := backupSecurityCheckpoint(t).Publication
		receipt, err := repo.Withdraw(ctx, publisher, id, 2, backupWithdrawalKey)
		if err != nil || receipt.ResourceID != id || receipt.Revision != 3 || receipt.EventID == "" {
			t.Fatal("publication fixture withdrawal was not acknowledged")
		}
		var operation string
		if err := admin.QueryRow(ctx, "SELECT operation FROM spatial.permission_events WHERE id=$1 AND resource_id=$2 AND revision=$3 AND epoch=$4", receipt.EventID, id, receipt.Revision, receipt.Epoch).Scan(&operation); err != nil || operation != "withdraw" {
			t.Fatal("publication fixture withdrawal does not match the authority ledger")
		}
		if _, err := service.Public(ctx, id, ""); !errors.Is(err, access.ErrNotFound) {
			t.Fatal("withdrawn publication still visible at acknowledged source point")
		}
		retainBackupHistory(t, backupPublicationPath, backupPublicationWithdrawal{backupWithdrawalKey, 2, receipt, time.Now().UTC().Format(time.RFC3339Nano)})
		return id
	default:
		return ""
	}
}

type backupPublicationReview struct {
	t          *testing.T
	service    areapublication.Service
	checkpoint backupCheckpoint
	publisher  principal
	handler    http.Handler
	digest     string
	revision   int64
	epoch      int64
	applied    access.Receipt
}

func prepareBackupPublicationReview(t *testing.T, ctx context.Context, admin *pgx.Conn, repo areas.Repository, gate *recoveryfence.Fence, checkpoint backupCheckpoint) *backupPublicationReview {
	t.Helper()
	service := areapublication.Service{Areas: repo}
	projection, err := service.Public(ctx, checkpoint.Publication, "")
	if err != nil || projection.Area.Revision != 2 || projection.ContentRevision != 1 {
		t.Fatal("earlier database did not restore the stale reviewed publication")
	}
	handler := areapublication.Handler(service, nil)
	review := &backupPublicationReview{
		t: t, service: service, checkpoint: checkpoint, publisher: backupPublisher(),
		handler: handler, revision: projection.Area.Revision,
		digest: os.Getenv("MAPS_BACKUP_PUBLICATION_HISTORY_SHA256"),
	}
	review.probe(200)
	review.handler = gate.Handler(recoveryfence.Areas, handler)
	if err := admin.QueryRow(ctx, "SELECT epoch FROM spatial.resource_authorities WHERE id=$1", checkpoint.Publication).Scan(&review.epoch); err != nil || review.epoch < 1 {
		t.Fatal("restored publication epoch unavailable")
	}
	return review
}

func (r *backupPublicationReview) probe(want int) {
	r.t.Helper()
	w := httptest.NewRecorder()
	r.handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/api/v1/areas/"+r.checkpoint.Publication+"/publication", nil))
	if w.Code != want || !strings.Contains(w.Header().Get("Cache-Control"), "no-store") {
		r.t.Fatal("wrong scoped publication recovery response")
	}
	if strings.Contains(w.Body.String(), "Backup checkpoint A") != (want == http.StatusOK) {
		r.t.Fatal("unexpected publication payload during recovery")
	}
}

func (r *backupPublicationReview) reconcile(ctx context.Context) error {
	var event backupPublicationWithdrawal
	if err := readBackupHistory(backupPublicationPath, r.digest, &event); err != nil {
		return err
	}
	if event.Key != backupWithdrawalKey || event.Prior != r.revision || event.Receipt.ResourceID != r.checkpoint.Publication || event.Receipt.Revision != r.revision+1 || event.Receipt.Epoch != r.epoch+1 || event.Receipt.EventID == "" {
		return errors.New("withdrawal history does not match restored publication")
	}
	ack, err := time.Parse(time.RFC3339Nano, event.Acknowledged)
	before, priorErr := time.Parse(time.RFC3339Nano, r.checkpoint.Acknowledged)
	if err != nil || priorErr != nil || !ack.After(before) {
		return errors.New("withdrawal history is not later than the restore point")
	}
	applied, err := r.service.Areas.Withdraw(ctx, r.publisher, r.checkpoint.Publication, event.Prior, event.Key)
	if err != nil || applied.ResourceID != event.Receipt.ResourceID || applied.Epoch != event.Receipt.Epoch || applied.Revision != event.Receipt.Revision || applied.EventID == "" {
		return errors.New("current publication withdrawal replay failed")
	}
	r.applied = applied
	return nil
}

func (r *backupPublicationReview) verify(ctx context.Context) error {
	if _, err := r.service.Public(ctx, r.checkpoint.Publication, ""); !errors.Is(err, access.ErrNotFound) {
		return errors.New("withdrawn publication remains anonymously visible")
	}
	return nil
}

func (r *backupPublicationReview) repeat(ctx context.Context, admin *pgx.Conn) {
	r.t.Helper()
	repeated, err := r.service.Areas.Withdraw(ctx, r.publisher, r.checkpoint.Publication, r.revision, backupWithdrawalKey)
	if err != nil || repeated != r.applied {
		r.t.Fatal("replaying retained withdrawal changed its effect")
	}
	var events int
	if err := admin.QueryRow(ctx, "SELECT count(*) FROM spatial.permission_events WHERE resource_id=$1 AND operation='withdraw'", r.checkpoint.Publication).Scan(&events); err != nil || events != 1 {
		r.t.Fatal("withdrawal replay duplicated authority events")
	}
	fmt.Printf("lost_publication_recovery verified_history_sha256=%s restored_epoch=%d reconciled_epoch=%d\n", r.digest, r.epoch, r.applied.Epoch)
}
