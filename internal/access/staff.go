package access

import (
	"context"
	"errors"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"

	"mapsservice.local/maps/internal/platform/pgtx"
)

// Staff is a person whom an operator made an editor or a publisher, as read inside the transaction that acts for them.
type Staff struct {
	Issuer, Subject, Role string
	Expires               time.Time
	Identity              Identity
}

// BeginStaff opens a transaction for an approved editor, or only for a publisher where publisher is true. A publisher needs
// a second factor. The row stays locked for sharing, so the rights cannot be taken away before the transaction ends.
func BeginStaff(ctx context.Context, db interface {
	Begin(context.Context) (pgx.Tx, error)
}, p Identity, publisher bool) (pgx.Tx, Staff, error) {
	a := Staff{}
	if p == nil {
		return nil, a, ErrUnauthenticated
	}
	p, err := Current(ctx, p)
	if err != nil {
		return nil, a, err
	}
	var mfa bool
	a.Issuer, a.Subject, mfa, a.Expires = p.Authority()
	a.Identity = p
	if a.Issuer == "" || a.Subject == "" {
		return nil, a, ErrUnauthenticated
	}
	tx, e := db.Begin(ctx)
	if e != nil {
		return nil, a, ErrUnavailable
	}
	fail := func(cause error) (pgx.Tx, Staff, error) { pgtx.Rollback(tx); return nil, a, cause }
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL idle_in_transaction_session_timeout='8s'`); e != nil {
		return fail(ErrUnavailable)
	}
	var active, approved bool
	e = tx.QueryRow(ctx, `SELECT role,active,approved FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2 FOR SHARE`, a.Issuer, a.Subject).Scan(&a.Role, &active, &approved)
	if errors.Is(e, pgx.ErrNoRows) {
		return fail(ErrDenied)
	}
	if e != nil {
		return fail(ErrUnavailable)
	}
	if !active || !approved || (a.Role != "editor" && a.Role != "publisher") || a.Role == "publisher" && !mfa || publisher && a.Role != "publisher" {
		return fail(ErrDenied)
	}
	return tx, a, nil
}

// Commit ends tx only if the person is still signed in.
func (a Staff) Commit(ctx context.Context, tx pgx.Tx) error {
	if _, err := Current(ctx, a.Identity); err != nil {
		return err
	}
	if tx.Commit(ctx) != nil {
		return ErrUnavailable
	}
	return nil
}

// ValidReason says whether a person's reason for a change can be kept: some text, at most 1024 bytes.
func ValidReason(reason string) bool {
	return strings.TrimSpace(reason) != "" && len(reason) <= 1024 && utf8.ValidString(reason) && !strings.ContainsRune(reason, 0)
}
