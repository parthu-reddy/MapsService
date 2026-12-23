// Package access implements current domain scopes and resource grants.
// Callers supply an in-process verified identity, never browser role fields.
// Domain writes run in the same transaction as the locked authorisation state.
package access

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
)

var (
	ErrUnauthenticated = errors.New("authentication required")
	ErrDenied          = errors.New("operation denied")
	ErrNotFound        = errors.New("resource unavailable")
	ErrConflict        = errors.New("revision conflict")
	ErrUnavailable     = errors.New("authority unavailable")
	// ErrOverloaded is an admission refusal (a rate or concurrency limit): the caller retries later.
	ErrOverloaded = errors.New("admission exceeded")
	// Preserve ErrConflict compatibility for existing adapters while domain
	// adapters can distinguish missing/stale preconditions from retry conflicts.
	ErrPreconditionRequired = fmt.Errorf("precondition required: %w", ErrConflict)
	ErrStale                = fmt.Errorf("stale revision: %w", ErrConflict)
	ErrIdempotencyConflict  = fmt.Errorf("idempotency conflict: %w", ErrConflict)
)

// Identity is implemented by the opaque BFF principal. This is a trusted Go
// boundary, not a JSON/token parser or a cross-service authentication protocol.
type Identity interface {
	Authority() (issuer, subject string, mfa bool, expires time.Time)
}

// Renewer is implemented by a principal whose short-lived decision can be taken
// again for the same session while its request runs. Renew returns the current
// decision, ErrUnauthenticated when the session has ended, or ErrUnavailable when
// the authority cannot answer.
type Renewer interface {
	Renew(context.Context) (Identity, error)
}

// Current returns p while its decision is valid, otherwise one fresh decision for
// the same issuer and subject. A slow upload, lock wait or write therefore does not
// turn a valid session into 401, and an unreachable authority stays ErrUnavailable.
// An expired principal that cannot be renewed is ErrUnauthenticated. A renewal that
// names another actor or loses MFA is ErrUnauthenticated. Anonymous principals
// (nil, or without a subject) are returned unchanged.
func Current(ctx context.Context, p Identity) (Identity, error) {
	if p == nil {
		return nil, nil
	}
	issuer, subject, mfa, expires := p.Authority()
	if subject == "" || time.Now().Before(expires) {
		return p, nil
	}
	renewer, ok := p.(Renewer)
	if !ok {
		return nil, ErrUnauthenticated
	}
	next, err := renewer.Renew(ctx)
	if err != nil {
		return nil, err
	}
	if next == nil {
		return nil, ErrUnauthenticated
	}
	i, s, m, e := next.Authority()
	if i != issuer || s != subject || mfa && !m || !time.Now().Before(e) {
		return nil, ErrUnauthenticated
	}
	return next, nil
}

// PlaceKind is the one personal kind: an account's own Home, Work and starred
// points. Every other kind is content that only an approved editor may write.
const PlaceKind = "place"

type Beginner interface {
	Begin(context.Context) (pgx.Tx, error)
}
type Store struct {
	DB      Beginner
	routing bool
}

// NewRouting selects the routing-owned authority ledger. SQL qualification is
// chosen only by trusted Go construction, never by a request or search_path.
// Zero-value construction retains the spatial adapter's existing behavior.
func NewRouting(db Beginner) Store { return Store{DB: db, routing: true} }
func (s Store) sql(query string) string {
	if s.routing {
		return strings.ReplaceAll(query, "spatial.", "routing.")
	}
	return query
}

type actor struct {
	issuer, subject, role string
	approved, active, mfa bool
	registered            bool // The ledger has a row for this account.
	expires               time.Time
	identity              Identity
}

// current renews the actor's decision when it has expired during the transaction.
func current(ctx context.Context, a actor) (actor, error) {
	if a.subject == "" || time.Now().Before(a.expires) {
		return a, nil
	}
	p, err := Current(ctx, a.identity)
	if err != nil {
		return a, err
	}
	a.identity = p
	_, _, a.mfa, a.expires = p.Authority()
	return a, nil
}

type Resource struct {
	ID, Kind, OwnerIssuer, OwnerSubject, Visibility, Publication string
	Revision, Epoch                                              int64
}
type Effect func(context.Context, pgx.Tx, Resource) error

func known(action string) bool {
	switch action {
	case "read", "export", "history", "create", "edit", "grant", "revoke", "publish", "withdraw":
		return true
	}
	return false
}
func allowed(a actor, action string, r Resource, grants []string) bool {
	if !known(action) {
		return false
	}
	if (action == "read" || action == "export") && r.Visibility == "public" && r.Publication == "published" {
		return true
	}
	if a.subject == "" || !a.active || !time.Now().Before(a.expires) {
		return false
	}
	owner := a.issuer == r.OwnerIssuer && a.subject == r.OwnerSubject
	has := func(p string) bool {
		for _, v := range grants {
			if v == p {
				return true
			}
		}
		return false
	}
	if action == "read" || action == "export" || action == "history" {
		if action == "history" {
			action = "read" // Historical private values never inherit public visibility.
		}
		return owner || has(action)
	}
	if r.Kind == PlaceKind {
		return owner && (action == "create" || action == "edit")
	}
	editor := a.approved && (a.role == "editor" || a.role == "publisher")
	if !editor || a.role == "publisher" && !a.mfa {
		return false
	}
	switch action {
	case "create":
		return true
	case "edit":
		return owner || has("edit")
	case "grant", "revoke":
		return owner
	case "publish", "withdraw":
		return a.role == "publisher" && (owner || has("read") && has("publish"))
	}
	return false
}
func (s Store) begin(ctx context.Context, p Identity) (pgx.Tx, actor, error) {
	a := actor{}
	p, err := Current(ctx, p)
	if err != nil {
		return nil, a, err
	}
	if p != nil {
		a.issuer, a.subject, a.mfa, a.expires = p.Authority()
		a.identity = p
	}
	if a.subject != "" && a.issuer == "" {
		return nil, a, ErrUnauthenticated
	}
	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return nil, a, ErrUnavailable
	}
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='3s'; SET LOCAL statement_timeout='5s'; SET LOCAL idle_in_transaction_session_timeout='10s'`); err != nil {
		rollback(tx)
		return nil, a, ErrUnavailable
	}
	if a.subject != "" {
		err = tx.QueryRow(ctx, s.sql(`SELECT role,approved,active FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2 FOR SHARE`), a.issuer, a.subject).Scan(&a.role, &a.approved, &a.active)
		if errors.Is(err, pgx.ErrNoRows) {
			a.active = false
		} else if err != nil {
			rollback(tx)
			return nil, a, ErrUnavailable
		} else {
			a.registered = true
		}
	}
	// The actor row lock can wait past the decision, and allowed runs next.
	if a, err = current(ctx, a); err != nil {
		rollback(tx)
		return nil, a, err
	}
	return tx, a, nil
}

// register adds a verified account the ledger has not seen, as an unapproved
// viewer. The row commits only with the save that needs it. An existing row,
// also one a concurrent save adds first, is read and never changed, so a blocked
// account stays blocked.
func (s Store) register(ctx context.Context, tx pgx.Tx, a actor) (actor, error) {
	if _, err := tx.Exec(ctx, s.sql(`INSERT INTO spatial.actor_authorities(issuer,subject) VALUES($1,$2) ON CONFLICT DO NOTHING`), a.issuer, a.subject); err != nil {
		return a, ErrUnavailable
	}
	if err := tx.QueryRow(ctx, s.sql(`SELECT role,approved,active FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2 FOR SHARE`), a.issuer, a.subject).Scan(&a.role, &a.approved, &a.active); err != nil {
		return a, ErrUnavailable
	}
	a.registered = true
	// Waiting for a concurrent save can outlast the decision.
	return current(ctx, a)
}
func rollback(tx pgx.Tx) {
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	_ = tx.Rollback(ctx)
}
func commit(ctx context.Context, tx pgx.Tx, a actor) error {
	if _, err := current(ctx, a); err != nil {
		return err
	}
	if tx.Commit(ctx) != nil {
		return ErrUnavailable
	}
	return nil
}
func (s Store) event(ctx context.Context, tx pgx.Tx, a actor, action string, r Resource, m *mutation) error {
	raw, _ := json.Marshal([]string{a.issuer, a.subject})
	hash := sha256.Sum256(raw)
	var id string
	err := tx.QueryRow(ctx, s.sql(`INSERT INTO spatial.permission_events(resource_id,actor_hash,operation,revision,epoch) VALUES($1,$2,$3,$4,$5) RETURNING id::text`), r.ID, hex.EncodeToString(hash[:]), action, r.Revision, r.Epoch).Scan(&id)
	if err != nil {
		return ErrUnavailable
	}
	if m != nil {
		m.receipt = Receipt{id, r.ID, r.Revision, r.Epoch}
		_, err = tx.Exec(ctx, s.sql(`INSERT INTO spatial.mutation_receipts(actor_hash,key_hash,request_hash,event_id) VALUES($1,$2,$3,$4)`), m.actorHash, m.keyHash, m.requestHash, id)
		if err != nil {
			return ErrUnavailable
		}
	}
	return nil
}
func denied(a actor, resource bool) error {
	if resource {
		return ErrNotFound
	}
	if a.subject == "" {
		return ErrUnauthenticated
	}
	return ErrDenied
}

// Create sets ownership from verified issuer+subject and creates a private
// draft only. The trusted domain adapter chooses ID/kind and owns the payload.
func (s Store) Create(ctx context.Context, p Identity, id, kind string, effect Effect) error {
	return s.create(ctx, p, id, kind, effect, nil)
}
func (s Store) create(ctx context.Context, p Identity, id, kind string, effect Effect, m *mutation) error {
	tx, a, err := s.begin(ctx, p)
	if err != nil {
		return err
	}
	defer rollback(tx)
	if kind == PlaceKind && a.subject != "" && !a.registered {
		if a, err = s.register(ctx, tx, a); err != nil {
			return err
		}
	}
	if !allowed(a, "create", Resource{Kind: kind, OwnerIssuer: a.issuer, OwnerSubject: a.subject}, nil) {
		return denied(a, false)
	}
	if m != nil {
		if err = m.lock(ctx, tx, a); err != nil {
			return err
		}
		if m.guard != nil {
			if err = m.guard(ctx, tx, Resource{ID: id, Kind: kind}); err != nil {
				return err
			}
		}
		exists, e := m.load(ctx, tx, s)
		if e != nil {
			return e
		}
		if exists {
			var ownerIssuer, ownerSubject string
			if e = tx.QueryRow(ctx, s.sql(`SELECT owner_issuer,owner_subject FROM spatial.resource_authorities WHERE id=$1 FOR SHARE`), id).Scan(&ownerIssuer, &ownerSubject); e != nil {
				return ErrUnavailable
			}
			if ownerIssuer != a.issuer || ownerSubject != a.subject {
				return ErrNotFound
			}
			return commit(ctx, tx, a)
		}
	}
	r := Resource{id, kind, a.issuer, a.subject, "private", "draft", 1, 1}
	if _, err = tx.Exec(ctx, s.sql(`INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES($1,$2,$3,$4)`), id, kind, a.issuer, a.subject); err != nil {
		return ErrUnavailable
	}
	if effect != nil {
		if err = effect(ctx, tx, r); err != nil {
			return err
		}
	}
	if err = s.event(ctx, tx, a, "create", r, m); err != nil {
		return err
	}
	return commit(ctx, tx, a)
}

// Apply locks current authority and grants through effect+commit. expected is
// mandatory for mutations, and checked only after access to avoid disclosure.
// Reads use a shared resource lock; grant/revoke and mutations use FOR UPDATE.
// effect is a trusted domain adapter: buffer responses and never send bytes or
// perform external side effects before success. Public projection must select
// explicitly public domain fields. Publication activation is not done here.
func (s Store) Apply(ctx context.Context, p Identity, action, id string, expected int64, effect Effect) error {
	return s.apply(ctx, p, action, id, expected, "", "", nil, effect, nil)
}
func (s Store) Grant(ctx context.Context, p Identity, id string, expected int64, issuer, subject string, permissions []string) error {
	if issuer == "" || subject == "" || len(permissions) == 0 || len(permissions) > 4 {
		return ErrDenied
	}
	seen := map[string]bool{}
	for _, v := range permissions {
		if seen[v] || !(v == "read" || v == "edit" || v == "export" || v == "publish") {
			return ErrDenied
		}
		seen[v] = true
	}
	return s.apply(ctx, p, "grant", id, expected, issuer, subject, permissions, nil, nil)
}
func (s Store) Revoke(ctx context.Context, p Identity, id string, expected int64, issuer, subject string) error {
	return s.apply(ctx, p, "revoke", id, expected, issuer, subject, nil, nil, nil)
}
func (s Store) apply(ctx context.Context, p Identity, action, id string, expected int64, granteeIssuer, granteeSubject string, permissions []string, effect Effect, m *mutation) error {
	if !known(action) || action == "create" || (action == "grant" || action == "revoke") && granteeSubject == "" {
		return ErrDenied
	}
	// With a security journal installed, a revoke or withdraw must come through
	// Mutate: a keyless change could not be replayed after a restore.
	if m == nil && securityReducing(action) && journal.Load() != nil {
		return ErrDenied
	}
	tx, a, err := s.begin(ctx, p)
	if err != nil {
		return err
	}
	defer rollback(tx)
	if a.subject == "" && action != "read" && action != "export" && action != "history" {
		return ErrUnauthenticated
	}
	if m != nil {
		if err = m.lock(ctx, tx, a); err != nil {
			return err
		}
	}
	read := action == "read" || action == "export" || action == "history"
	r, err := s.authorize(ctx, tx, a, action, id, m != nil && m.requirePrivateRead)
	if err != nil {
		return err
	}
	if m != nil {
		if m.guard != nil {
			if err = m.guard(ctx, tx, r); err != nil {
				return err
			}
		}
		exists, e := m.load(ctx, tx, s)
		if e != nil {
			return e
		}
		if exists {
			return commit(ctx, tx, a)
		}
	}
	if !read && expected <= 0 {
		return ErrPreconditionRequired
	}
	if !read && expected != r.Revision {
		return ErrStale
	}
	if action == "grant" {
		_, err = tx.Exec(ctx, s.sql(`INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES($1,$2,$3,$4) ON CONFLICT(resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions`), id, granteeIssuer, granteeSubject, permissions)
	} else if action == "revoke" {
		_, err = tx.Exec(ctx, s.sql(`DELETE FROM spatial.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`), id, granteeIssuer, granteeSubject)
	}
	if err != nil {
		return ErrUnavailable
	}
	if !read {
		r.Epoch++
		if action != "grant" && action != "revoke" {
			r.Revision++
		}
		if action == "publish" {
			r.Visibility = "public"
			r.Publication = "published"
		}
		if action == "withdraw" {
			r.Visibility = "private"
			r.Publication = "draft"
		}
		_, err = tx.Exec(ctx, s.sql(`UPDATE spatial.resource_authorities SET visibility=$2,publication=$3,revision=$4,epoch=$5 WHERE id=$1`), id, r.Visibility, r.Publication, r.Revision, r.Epoch)
		if err != nil {
			return ErrUnavailable
		}
	}
	if effect != nil {
		if err = effect(ctx, tx, r); err != nil {
			return err
		}
	}
	if !read {
		if err = s.event(ctx, tx, a, action, r, m); err != nil {
			return err
		}
	}
	return commit(ctx, tx, a)
}

// authorize locks and rechecks current resource permission in the caller's
// authority transaction. Read/page composition shares exactly the same policy.
func (s Store) authorize(ctx context.Context, tx pgx.Tx, a actor, action, id string, requirePrivateRead bool) (Resource, error) {
	r := Resource{}
	lock := " FOR UPDATE"
	if action == "read" || action == "export" || action == "history" {
		lock = " FOR SHARE"
	}
	err := tx.QueryRow(ctx, s.sql(`SELECT id::text,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch FROM spatial.resource_authorities WHERE id=$1`+lock), id).Scan(&r.ID, &r.Kind, &r.OwnerIssuer, &r.OwnerSubject, &r.Visibility, &r.Publication, &r.Revision, &r.Epoch)
	if errors.Is(err, pgx.ErrNoRows) {
		return Resource{}, ErrNotFound
	}
	if err != nil {
		return Resource{}, ErrUnavailable
	}
	grants := []string{}
	if a.active {
		err = tx.QueryRow(ctx, s.sql(`SELECT permissions FROM spatial.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`), id, a.issuer, a.subject).Scan(&grants)
		if err != nil && !errors.Is(err, pgx.ErrNoRows) {
			return Resource{}, ErrUnavailable
		}
		err = nil // An absent explicit grant is normal for an owner/public read.
	}
	if a, err = current(ctx, a); err != nil {
		return Resource{}, err
	}
	// History uses the same owner/read-grant policy as a private view.
	if !allowed(a, action, r, grants) || requirePrivateRead && !allowed(a, "history", r, grants) {
		return Resource{}, denied(a, true)
	}
	return r, nil
}
