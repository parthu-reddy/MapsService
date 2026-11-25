package delivery

import (
	"context"
	"errors"
	"net/http"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

func (h *Handler) personExecute(w http.ResponseWriter, r *http.Request, p access.Identity) {
	if !httpapi.Method(w, r, "POST") || httpapi.RejectQuery(w, r) {
		return
	}
	parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/api/v1/resource-jobs/"), "/")
	if len(parts) != 2 || !uuid.MatchString(parts[0]) || parts[1] != "execute" {
		fail(w, r, access.ErrNotFound)
		return
	}
	if !httpapi.EmptyBody(r) {
		malformed(w, r)
		return
	}
	if p == nil {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	if h.AuthorizeMutation == nil || !h.AuthorizeMutation(r) {
		fail(w, r, access.ErrDenied)
		return
	}
	err := h.executePerson(r.Context(), parts[0], p)
	if err != nil {
		fail(w, r, err)
		return
	}
	httpapi.JSON(w, 200, map[string]string{"state": "complete"})
}

// executePerson never falls back to the persisted actor as authority. That
// projection identifies the creator and retention deadline only in this mode.
func (h *Handler) executePerson(ctx context.Context, id string, p access.Identity) (err error) {
	started := time.Now()
	defer func() {
		if errors.Is(err, access.ErrUnavailable) || ctx.Err() != nil {
			cause := err
			if ctx.Err() != nil {
				cause = ctx.Err()
			}
			httpapi.DependencyFailure(ctx, httpapi.DeliveryJobExecute, started, cause)
		}
	}()
	if p == nil {
		return access.ErrUnauthenticated
	}
	if p, err = access.Current(ctx, p); err != nil {
		return err
	}
	issuer, subject, _, _ := p.Authority()
	if issuer == "" || subject == "" {
		return access.ErrUnauthenticated
	}
	j, err := h.loadJob(ctx, id)
	if err != nil {
		return err
	}
	return jobVisibilityError(h.executeCurrent(ctx, h.Store, j, p))
}

func (h *Handler) executeCurrent(ctx context.Context, store access.Store, j job, p access.Identity) error {
	if p == nil {
		return access.ErrUnauthenticated
	}
	p, err := access.Current(ctx, p)
	if err != nil {
		return err
	}
	issuer, subject, _, _ := p.Authority()
	if issuer == "" || subject == "" {
		return access.ErrUnauthenticated
	}
	if issuer != j.actor.issuer || subject != j.actor.subject || !time.Now().Before(j.actor.expires) {
		return access.ErrNotFound
	}
	return store.InspectExport(ctx, p, j.resource, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		var epoch *int64
		var deadline time.Time
		if err := tx.QueryRow(ctx, `SELECT state,result_epoch,expires_at FROM spatial.delivery_jobs WHERE id=$1 AND issuer=$2 AND subject=$3 AND COALESCE(initiating_relay,'')=$4 FOR UPDATE`, j.id, issuer, subject, j.initiatingRelay).Scan(&j.state, &epoch, &deadline); err != nil {
			if errors.Is(err, pgx.ErrNoRows) {
				return access.ErrNotFound
			}
			return access.ErrUnavailable
		}
		if !time.Now().Before(deadline) {
			return access.ErrNotFound
		}
		if j.state == "complete" && epoch != nil && *epoch == res.Epoch {
			return nil
		}
		out, err := h.Domain.Project(ctx, tx, res, View{Name: "export"})
		if err != nil {
			return err
		}
		if !safe(out) {
			return access.ErrUnavailable
		}
		if !time.Now().Before(deadline) {
			return access.ErrNotFound
		}
		if _, err := tx.Exec(ctx, `UPDATE spatial.delivery_jobs SET state='complete',result=$2,result_type=$3,result_epoch=$4 WHERE id=$1`, j.id, out.Data, out.Type, res.Epoch); err != nil {
			return access.ErrUnavailable
		}
		if err := recordJobEvent(ctx, tx, j.id, issuer, subject, res, "completed"); err != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}
