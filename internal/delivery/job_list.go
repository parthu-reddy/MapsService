package delivery

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type jobSummary struct {
	ID         string `json:"id"`
	ResourceID string `json:"resource_id"`
	State      string `json:"state"`
}

func (h *Handler) listJobs(w http.ResponseWriter, r *http.Request, p access.Identity) {
	if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
		return
	}
	if p == nil {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	issuer, subject, _, _ := p.Authority()
	started := time.Now()
	stage := httpapi.DeliveryJobList
	jobs := []jobSummary{}
	err := h.Store.InspectExports(r.Context(), p, func(ctx context.Context, tx pgx.Tx, authorize func(string) (access.Resource, error)) error {
		stage = httpapi.DeliveryJobListQuery
		now := time.Now()
		// Filter before the cap. The snapshot can race a revoke, so recheck
		// every entry under the same resource locks used by status/execute.
		rows, err := tx.Query(ctx, `
			SELECT j.id::text,j.resource_id::text
			FROM spatial.delivery_jobs j
			JOIN spatial.resource_authorities r ON r.id=j.resource_id
			WHERE j.issuer=$1 AND j.subject=$2 AND j.expires_at>$3 AND
				((r.visibility='public' AND r.publication='published') OR
				 (r.owner_issuer=$1 AND r.owner_subject=$2) OR
				 EXISTS (SELECT 1 FROM spatial.resource_grants g
					WHERE g.resource_id=r.id AND g.issuer=$1 AND g.subject=$2 AND 'export'=ANY(g.permissions)))
			ORDER BY j.resource_id,j.id LIMIT 50`, issuer, subject, now)
		if err != nil {
			return err
		}
		candidates, err := pgx.CollectRows(rows, pgx.RowToStructByPos[jobCandidate])
		if err != nil {
			return err
		}
		stage = httpapi.DeliveryJobListRecheck
		for _, candidate := range candidates {
			resource, err := authorize(candidate.ResourceID)
			if errors.Is(err, access.ErrNotFound) {
				continue
			}
			if err != nil {
				return err
			}
			var state string
			var epoch *int64
			var deadline time.Time
			err = tx.QueryRow(ctx, `SELECT state,result_epoch,expires_at FROM spatial.delivery_jobs
				WHERE id=$1 AND resource_id=$2 AND issuer=$3 AND subject=$4 FOR SHARE`,
				candidate.ID, candidate.ResourceID, issuer, subject).Scan(&state, &epoch, &deadline)
			if errors.Is(err, pgx.ErrNoRows) {
				continue
			}
			if err != nil {
				return err
			}
			if time.Now().Before(deadline) {
				jobs = append(jobs, jobSummary{candidate.ID, candidate.ResourceID, currentJobState(state, epoch, resource.Epoch)})
			}
		}
		stage = httpapi.DeliveryJobList
		return nil
	})
	if err != nil {
		if !errors.Is(err, access.ErrUnauthenticated) && !errors.Is(err, access.ErrDenied) {
			httpapi.DependencyFailure(r.Context(), stage, started, err)
		}
		fail(w, r, err)
		return
	}
	raw, _ := json.Marshal(jobs)
	send(w, r, Payload{"application/json", raw}, nil)
}

type jobCandidate struct {
	ID, ResourceID string
}

func currentJobState(state string, epoch *int64, currentEpoch int64) string {
	if state == "complete" && (epoch == nil || *epoch != currentEpoch) {
		return "queued"
	}
	return state
}
