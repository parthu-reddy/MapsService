//go:build integration

package releases

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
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
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/recoveryfence"
)

const backupRevocationKey = "backup-lost-grant-revoke-01"
const backupHistoryPath = "/history/area-grant-revocation.json"

type backupRevocation struct {
	Command      access.Mutation `json:"command"`
	Receipt      access.Receipt  `json:"acknowledged_receipt"`
	Acknowledged string          `json:"acknowledged_at_utc"`
}

func backupSecurityActors() (principal, principal) {
	expires := time.Now().Add(time.Hour)
	return principal{"upgrade-author", expires, true}, principal{"upgrade-viewer", expires, true}
}

func backupSecurityCheckpoint(t *testing.T) backupCheckpoint {
	t.Helper()
	raw, err := os.ReadFile("/proof/checkpoint-A.json")
	var checkpoint backupCheckpoint
	if err != nil || json.Unmarshal(raw, &checkpoint) != nil || checkpoint.Phase != "A" || checkpoint.Area == "" {
		t.Fatal("missing original named restore checkpoint")
	}
	return checkpoint
}

func backupRevokeCommand(id string, viewer principal) access.Mutation {
	issuer, subject, _, _ := viewer.Authority()
	return access.Mutation{Key: backupRevocationKey, Action: "revoke", ID: id, Expected: 1, GranteeIssuer: issuer, GranteeSubject: subject}
}

func applyBackupSecurityFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, repo areas.Repository, phase, id string) {
	t.Helper()
	owner, viewer := backupSecurityActors()
	if phase == "A" {
		issuer, subject, _, _ := viewer.Authority()
		if err := repo.Authority.Grant(ctx, owner, id, 1, issuer, subject, []string{"read", "export"}); err != nil {
			t.Fatal("pre-loss grant could not be recorded")
		}
		if _, err := repo.Export(ctx, viewer, id); err != nil {
			t.Fatal("pre-loss grant does not authorize export")
		}
		return
	}
	if phase != "B" {
		return
	}
	checkpoint := backupSecurityCheckpoint(t)
	cmd := backupRevokeCommand(checkpoint.Area, viewer)
	receipt, err := repo.Authority.Mutate(ctx, owner, cmd, nil)
	if err != nil || receipt.ResourceID != checkpoint.Area || receipt.Revision != 1 || receipt.Epoch <= 1 || receipt.EventID == "" {
		t.Fatal("security change was not acknowledged")
	}
	var recorded string
	if err := admin.QueryRow(ctx, "SELECT operation FROM spatial.permission_events WHERE id=$1 AND resource_id=$2 AND revision=$3 AND epoch=$4", receipt.EventID, receipt.ResourceID, receipt.Revision, receipt.Epoch).Scan(&recorded); err != nil || recorded != "revoke" {
		t.Fatal("acknowledged revocation does not match the authority ledger")
	}
	if _, err := repo.Export(ctx, viewer, checkpoint.Area); !errors.Is(err, access.ErrNotFound) {
		t.Fatal("old grant is still usable at the acknowledged source point")
	}
	retainBackupHistory(t, backupHistoryPath, backupRevocation{cmd, receipt, time.Now().UTC().Format(time.RFC3339Nano)})
}

func retainBackupHistory(t *testing.T, path string, event any) {
	t.Helper()
	raw, err := json.MarshalIndent(event, "", "  ")
	if err != nil {
		t.Fatal("independent history encoding failed")
	}
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		t.Fatal("independent history creation failed")
	}
	_, writeErr := f.Write(raw)
	syncErr, closeErr := f.Sync(), f.Close()
	if writeErr != nil || syncErr != nil || closeErr != nil {
		t.Fatal("independent history was not retained durably")
	}
	dir, err := os.Open("/history")
	if err != nil {
		t.Fatal("independent history directory unavailable")
	}
	syncErr, closeErr = dir.Sync(), dir.Close()
	if syncErr != nil || closeErr != nil {
		t.Fatal("independent history directory was not synced")
	}
}

func TestNativeBackupLostGrantFence(t *testing.T) {
	if os.Getenv("MAPS_BACKUP_SECURITY_FIXTURE") != "owned" {
		t.Skip("requires the opt-in physical recovery fixture")
	}
	ctx, admin := backupAdmin(t)
	checkpoint := backupSecurityCheckpoint(t)
	owner, viewer := backupSecurityActors()
	pool, err := pgxpool.New(ctx, dsn(t, "spatial"))
	if err != nil {
		t.Fatal("spatial pool unavailable")
	}
	defer pool.Close()
	repo := areas.Repository{Authority: access.Store{DB: pool}}
	if _, err := repo.Export(ctx, viewer, checkpoint.Area); err != nil {
		t.Fatal("earlier database did not restore the stale grant")
	}
	var beforeEpoch int64
	if err := admin.QueryRow(ctx, "SELECT epoch FROM spatial.resource_authorities WHERE id=$1", checkpoint.Area).Scan(&beforeEpoch); err != nil {
		t.Fatal("restored epoch unavailable")
	}
	gate, err := recoveryfence.New([]recoveryfence.Scope{recoveryfence.Areas, recoveryfence.Jobs}, 64<<10, 2, nil)
	if err != nil {
		t.Fatal("security fence unavailable")
	}
	defer gate.Close()
	probe := func(scope recoveryfence.Scope, actor principal, want int) {
		t.Helper()
		calls := 0
		next := areas.ReadHandler(repo, func(*http.Request) access.Identity { calls++; return actor })
		handler := gate.Handler(scope, next)
		for _, suffix := range []string{"", "/export"} {
			w := httptest.NewRecorder()
			handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/api/v1/areas/"+checkpoint.Area+suffix, nil))
			if w.Code != want || w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatal("wrong scoped recovery response status")
			}
			if want != http.StatusOK && (w.Header().Get("ETag") != "" || w.Header().Get("Content-Disposition") != "" || strings.Contains(w.Body.String(), "Backup checkpoint")) {
				t.Fatal("protected representation escaped the fence")
			}
		}
		if want == http.StatusServiceUnavailable && calls != 0 {
			t.Fatal("closed scope reached the private resolver")
		}
	}
	probe(recoveryfence.Areas, viewer, 503)
	probe(recoveryfence.Areas, owner, 503)
	var publication *backupPublicationReview
	if os.Getenv("MAPS_BACKUP_PUBLICATION_FIXTURE") == "owned" {
		publication = prepareBackupPublicationReview(t, ctx, admin, repo, gate, checkpoint)
		publication.probe(503)
	}
	ticket := gate.Ticket()
	var history backupRevocation
	var applied access.Receipt
	var invalidated bool
	digest := os.Getenv("MAPS_BACKUP_HISTORY_SHA256")
	review := recoveryfence.Review{
		ReconcileHistory: func(ctx context.Context) error {
			if err := readBackupHistory(backupHistoryPath, digest, &history); err != nil {
				return err
			}
			command := backupRevokeCommand(checkpoint.Area, viewer)
			wantCommand, _ := json.Marshal(command)
			gotCommand, _ := json.Marshal(history.Command)
			if string(gotCommand) != string(wantCommand) || history.Receipt.EventID == "" || history.Receipt.ResourceID != checkpoint.Area || history.Receipt.Revision != command.Expected || history.Receipt.Epoch != beforeEpoch+1 {
				return errors.New("independent security history does not match this restore scope")
			}
			ack, err := time.Parse(time.RFC3339Nano, history.Acknowledged)
			before, priorErr := time.Parse(time.RFC3339Nano, checkpoint.Acknowledged)
			if err != nil || priorErr != nil || !ack.After(before) {
				return errors.New("independent security history is not later than the restore point")
			}
			if publication != nil {
				if err := publication.reconcile(ctx); err != nil {
					return err
				}
			}
			applied, err = repo.Authority.Mutate(ctx, owner, command, nil)
			if err != nil || applied.Epoch != history.Receipt.Epoch || applied.EventID == "" {
				return errors.New("current grant revocation replay failed")
			}
			return nil
		},
		Invalidate: func(context.Context) error {
			// The native fixture owns no real session/key/cache service. This
			// callback witnesses ordering at the Maps fence boundary only.
			invalidated = true
			return nil
		},
		VerifyCurrent: func(ctx context.Context) error {
			if !invalidated {
				return errors.New("fixture invalidation stage was skipped")
			}
			if _, err := repo.Export(ctx, viewer, checkpoint.Area); !errors.Is(err, access.ErrNotFound) {
				return errors.New("revoked grant still allows protected export")
			}
			if _, err := repo.Get(ctx, owner, checkpoint.Area); err != nil {
				return errors.New("current owner cannot read the restored area")
			}
			if publication != nil {
				return publication.verify(ctx)
			}
			return nil
		},
	}
	if publication != nil && digest != "" {
		publicationDigest := publication.digest
		publication.digest = ""
		if err := gate.Reconcile(ctx, ticket, recoveryfence.Areas, review); !errors.Is(err, recoveryfence.ErrFenced) || invalidated || gate.Ready(recoveryfence.Areas) {
			t.Fatal("grant history alone released a scope with missing publication history")
		}
		publication.probe(503)
		probe(recoveryfence.Areas, viewer, 503)
		publication.digest = publicationDigest
		t.Log("verified grant history alone kept publication and private responses fenced")
	}
	started := time.Now()
	err = gate.Reconcile(ctx, ticket, recoveryfence.Areas, review)
	if digest == "" {
		if !errors.Is(err, recoveryfence.ErrFenced) || invalidated || gate.Ready(recoveryfence.Areas) {
			t.Fatal("missing independent security history released a protected scope")
		}
		probe(recoveryfence.Areas, owner, 503)
		probe(recoveryfence.Areas, viewer, 503)
		if publication != nil {
			publication.probe(503)
			t.Log("missing history on physical fallback kept stale publication fenced")
		}
		t.Log("missing history on physical fallback kept protected read/export fenced")
		return
	}
	if err != nil || !gate.Ready(recoveryfence.Areas) || gate.Ready(recoveryfence.Jobs) {
		t.Fatal("verified security reconciliation did not open the exact approved scope")
	}
	probe(recoveryfence.Areas, viewer, 404)
	probe(recoveryfence.Areas, owner, 200)
	probe(recoveryfence.Jobs, owner, 503)
	if publication != nil {
		publication.probe(404)
		publication.repeat(ctx, admin)
	}
	repeated, err := repo.Authority.Mutate(ctx, owner, history.Command, nil)
	if err != nil || repeated != applied || gate.Reconcile(ctx, ticket, recoveryfence.Areas, review) != nil {
		t.Fatal("replaying the same retained revocation changed its effect")
	}
	var events int
	if err := admin.QueryRow(ctx, "SELECT count(*) FROM spatial.permission_events WHERE resource_id=$1 AND operation='revoke'", checkpoint.Area).Scan(&events); err != nil || events != 1 {
		t.Fatal("revocation replay duplicated authority events")
	}
	fmt.Printf("lost_grant_recovery verified_history_sha256=%s restored_epoch=%d reconciled_epoch=%d reconciliation_ms=%d\n", digest, beforeEpoch, applied.Epoch, time.Since(started).Milliseconds())
}

func readBackupHistory(path, digest string, event any) error {
	info, err := os.Stat(path)
	if err != nil || !info.Mode().IsRegular() || info.Size() > 4096 || digest == "" {
		return errors.New("independent security history unavailable")
	}
	raw, err := os.ReadFile(path)
	actual := sha256.Sum256(raw)
	if err != nil || hex.EncodeToString(actual[:]) != digest || json.Unmarshal(raw, event) != nil {
		return errors.New("independent security history failed integrity check")
	}
	return nil
}
