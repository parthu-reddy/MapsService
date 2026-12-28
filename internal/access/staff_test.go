package access

import (
	"context"
	"errors"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

type staffPerson struct {
	mfa   bool
	until time.Time
}

func (p *staffPerson) Authority() (string, string, bool, time.Time) {
	return "issuer", "A", p.mfa, p.until
}

// staffDatabase answers the one question of BeginStaff and counts how its transactions ended.
type staffDatabase struct {
	pgx.Tx
	role                             string
	active, approved                 bool
	beginErr, limitsErr, rowErr      error
	commits, rollbacks, transactions int
}

func (d *staffDatabase) Begin(context.Context) (pgx.Tx, error) {
	if d.beginErr != nil {
		return nil, d.beginErr
	}
	d.transactions++
	return d, nil
}
func (d *staffDatabase) Exec(context.Context, string, ...any) (pgconn.CommandTag, error) {
	return pgconn.CommandTag{}, d.limitsErr
}
func (d *staffDatabase) QueryRow(context.Context, string, ...any) pgx.Row { return d }
func (d *staffDatabase) Scan(to ...any) error {
	*to[0].(*string), *to[1].(*bool), *to[2].(*bool) = d.role, d.active, d.approved
	return d.rowErr
}
func (d *staffDatabase) Commit(context.Context) error   { d.commits++; return nil }
func (d *staffDatabase) Rollback(context.Context) error { d.rollbacks++; return nil }

func TestBeginStaffLetsInApprovedStaffOnly(t *testing.T) {
	down := errors.New("down")
	for name, c := range map[string]struct {
		db        staffDatabase
		mfa       bool
		publisher bool
		want      error
	}{
		"editor":                            {staffDatabase{role: "editor", active: true, approved: true}, false, false, nil},
		"publisher":                         {staffDatabase{role: "publisher", active: true, approved: true}, true, true, nil},
		"publisher doing an editor's work":  {staffDatabase{role: "publisher", active: true, approved: true}, true, false, nil},
		"publisher without a second factor": {staffDatabase{role: "publisher", active: true, approved: true}, false, false, ErrDenied},
		"editor doing a publisher's work":   {staffDatabase{role: "editor", active: true, approved: true}, true, true, ErrDenied},
		"not active":                        {staffDatabase{role: "editor", approved: true}, true, false, ErrDenied},
		"not approved":                      {staffDatabase{role: "editor", active: true}, true, false, ErrDenied},
		"another role":                      {staffDatabase{role: "viewer", active: true, approved: true}, true, false, ErrDenied},
		"no row":                            {staffDatabase{rowErr: pgx.ErrNoRows}, true, false, ErrDenied},
		"no answer":                         {staffDatabase{rowErr: down}, true, false, ErrUnavailable},
		"no limits":                         {staffDatabase{limitsErr: down}, true, false, ErrUnavailable},
		"no database":                       {staffDatabase{beginErr: down}, true, false, ErrUnavailable},
	} {
		t.Run(name, func(t *testing.T) {
			tx, staff, err := BeginStaff(t.Context(), &c.db, &staffPerson{c.mfa, time.Now().Add(time.Hour)}, c.publisher)
			if !errors.Is(err, c.want) || (tx != nil) != (c.want == nil) {
				t.Fatal(tx, err)
			}
			if err != nil && c.db.rollbacks != c.db.transactions {
				t.Fatal("a refused transaction stays open")
			}
			if err == nil && (staff.Issuer != "issuer" || staff.Subject != "A" || staff.Role != c.db.role || c.db.rollbacks != 0) {
				t.Fatal(staff, c.db.rollbacks)
			}
		})
	}
	for name, person := range map[string]Identity{"nobody": nil, "an expired sign-in": &staffPerson{true, time.Now().Add(-time.Hour)}} {
		db := &staffDatabase{role: "publisher", active: true, approved: true}
		if _, _, err := BeginStaff(t.Context(), db, person, false); !errors.Is(err, ErrUnauthenticated) || db.transactions != 0 {
			t.Error(name, err, db.transactions)
		}
	}
}

func TestStaffCommitsOnlyWhileSignedIn(t *testing.T) {
	db, person := &staffDatabase{role: "editor", active: true, approved: true}, &staffPerson{false, time.Now().Add(time.Hour)}
	tx, staff, err := BeginStaff(t.Context(), db, person, false)
	if err != nil {
		t.Fatal(err)
	}
	person.until = time.Now().Add(-time.Second)
	if err = staff.Commit(t.Context(), tx); !errors.Is(err, ErrUnauthenticated) || db.commits != 0 {
		t.Fatal("work of a person who is no longer signed in was kept", err)
	}
	person.until = time.Now().Add(time.Hour)
	if err = staff.Commit(t.Context(), tx); err != nil || db.commits != 1 {
		t.Fatal(err, db.commits)
	}
}
