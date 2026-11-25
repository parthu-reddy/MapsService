package releases

import (
	"context"
	"errors"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"time"
)

type actor struct {
	issuer, subject, role string
	expires               time.Time
	identity              access.Identity
}

func rollback(tx pgx.Tx) {
	ctx, c := context.WithTimeout(context.Background(), time.Second)
	defer c()
	_ = tx.Rollback(ctx)
}
func (s Store) begin(ctx context.Context, p access.Identity, publisher bool) (pgx.Tx, actor, error) {
	a := actor{}
	if p == nil {
		return nil, a, access.ErrUnauthenticated
	}
	p, err := access.Current(ctx, p)
	if err != nil {
		return nil, a, err
	}
	var mfa bool
	a.issuer, a.subject, mfa, a.expires = p.Authority()
	a.identity = p
	if a.issuer == "" || a.subject == "" {
		return nil, a, access.ErrUnauthenticated
	}
	tx, e := s.DB.Begin(ctx)
	if e != nil {
		return nil, a, access.ErrUnavailable
	}
	fail := func() (pgx.Tx, actor, error) { rollback(tx); return nil, a, access.ErrDenied }
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL idle_in_transaction_session_timeout='8s'`); e != nil {
		rollback(tx)
		return nil, a, access.ErrUnavailable
	}
	var active, approved bool
	e = tx.QueryRow(ctx, `SELECT role,active,approved FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2 FOR SHARE`, a.issuer, a.subject).Scan(&a.role, &active, &approved)
	if errors.Is(e, pgx.ErrNoRows) {
		return fail()
	}
	if e != nil {
		rollback(tx)
		return nil, a, access.ErrUnavailable
	}
	if !active || !approved || (a.role != "editor" && a.role != "publisher") || a.role == "publisher" && !mfa || publisher && a.role != "publisher" {
		return fail()
	}
	return tx, a, nil
}
func commit(ctx context.Context, tx pgx.Tx, a actor) error {
	if _, err := access.Current(ctx, a.identity); err != nil {
		return err
	}
	if tx.Commit(ctx) != nil {
		return access.ErrUnavailable
	}
	return nil
}
