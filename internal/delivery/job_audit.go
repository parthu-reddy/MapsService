package delivery

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

// Write in the same transaction as the job state change. Retries at an
// already completed epoch return before either write.
func recordJobEvent(ctx context.Context, tx pgx.Tx, jobID, issuer, subject string, resource access.Resource, event string) error {
	actor, _ := json.Marshal([]string{issuer, subject})
	sum := sha256.Sum256(actor)
	_, err := tx.Exec(ctx, `INSERT INTO spatial.delivery_job_audit(job_id,actor_hash,revision,epoch,event)
		VALUES($1,$2,$3,$4,$5)`, jobID, hex.EncodeToString(sum[:]), resource.Revision, resource.Epoch, event)
	return err
}
