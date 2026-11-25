package delivery

import (
	"context"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

// executeDelegated reserves one worker attempt before reading the initiating
// session. The reservation is charged even if the subject has since lost
// authority. No database checkout is held while obtaining the Java decision.
func (h *Handler) executeDelegated(ctx context.Context, token, id string) error {
	var j job
	var reservedClient string
	err := h.withMachine(ctx, token, func(tx pgx.Tx, client string) error {
		reservedClient = client
		var err error
		j, err = readJob(ctx, tx, id)
		return err
	})
	if err != nil {
		return err
	}
	if j.initiatingRelay == "" || !time.Now().Before(j.actor.expires) {
		return access.ErrNotFound
	}
	p, err := h.ResolveJobInitiator(ctx, j.initiatingRelay)
	if errors.Is(err, access.ErrUnauthenticated) {
		return access.ErrNotFound
	}
	if err != nil {
		return err
	}
	tx, err := h.Store.DB.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer tx.Rollback(ctx)
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='3s'; SET LOCAL statement_timeout='5s'; SET LOCAL idle_in_transaction_session_timeout='10s'`); err != nil {
		return access.ErrUnavailable
	}
	client, workerExpiry, err := machineCredential(ctx, tx, token)
	if err != nil {
		return err
	}
	if client != reservedClient {
		return access.ErrUnauthenticated
	}
	var active bool
	if err = tx.QueryRow(ctx, `SELECT active FROM spatial.machine_clients WHERE id=$1 FOR SHARE`, client).Scan(&active); err != nil {
		return access.ErrUnavailable
	}
	if !active {
		return access.ErrUnauthenticated
	}
	// The savepoint locks current Maps grants and the matched job. Results and
	// audit remain uncommitted until both worker and human deadlines pass.
	if err = h.executeCurrent(ctx, access.Store{DB: tx}, j, p); err != nil {
		return jobVisibilityError(err)
	}
	// The initiator's decision must still be current at commit; a renewal that
	// finds the session ended hides the job exactly as a failed initial check does.
	if _, err = access.Current(ctx, p); errors.Is(err, access.ErrUnauthenticated) {
		return access.ErrNotFound
	} else if err != nil {
		return err
	}
	now := time.Now()
	if !now.Before(workerExpiry) {
		return access.ErrUnauthenticated
	}
	if !now.Before(j.actor.expires) {
		return access.ErrNotFound
	}
	if err := tx.Commit(ctx); err != nil {
		return access.ErrUnavailable
	}
	return nil
}
