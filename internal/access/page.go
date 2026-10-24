package access

import (
	"context"
	"github.com/jackc/pgx/v5"
)

// Page selects only visible IDs before LIMIT, then holds their shared authority
// locks through projection and commit. after is a last-visible UUID, never an
// offset into hidden rows. The caller authenticates and binds its opaque cursor.
// There is no unfiltered count or visibility cache.
func (s Store) Page(ctx context.Context, p Identity, after string, limit int, effect func(context.Context, pgx.Tx, []Resource) error) error {
	return s.PageWhere(ctx, p, after, limit, "true", nil, effect)
}

// PageWhere adds a trusted domain predicate before permission filtering and
// LIMIT. predicate is static Go-owned SQL over alias r; never pass request SQL.
// Bind domain values as arguments starting at $6. All projection/reauthorization
// and resource locks have the same contract as Page.
func (s Store) PageWhere(ctx context.Context, p Identity, after string, limit int, predicate string, args []any, effect func(context.Context, pgx.Tx, []Resource) error) error {
	if limit < 1 || limit > 50 {
		return ErrDenied
	}
	tx, a, err := s.begin(ctx, p)
	if err != nil {
		return err
	}
	defer rollback(tx)
	active := a.active && a.subject != ""
	params := append([]any{after, active, a.issuer, a.subject, limit}, args...)
	rows, err := tx.Query(ctx, s.sql(`SELECT r.id::text,r.kind,r.owner_issuer,r.owner_subject,r.visibility,r.publication,r.revision,r.epoch
	 FROM spatial.resource_authorities r WHERE (`+predicate+`) AND ($1='' OR r.id > NULLIF($1,'')::uuid) AND
	 ((r.visibility='public' AND r.publication='published') OR ($2 AND
	 ((r.owner_issuer=$3 AND r.owner_subject=$4) OR EXISTS(SELECT FROM spatial.resource_grants g
	 WHERE g.resource_id=r.id AND g.issuer=$3 AND g.subject=$4 AND 'read'=ANY(g.permissions)))))
	 ORDER BY r.id LIMIT $5 FOR SHARE OF r`), params...)
	if err != nil {
		return ErrUnavailable
	}
	items := []Resource{}
	for rows.Next() {
		var r Resource
		if err = rows.Scan(&r.ID, &r.Kind, &r.OwnerIssuer, &r.OwnerSubject, &r.Visibility, &r.Publication, &r.Revision, &r.Epoch); err != nil {
			rows.Close()
			return ErrUnavailable
		}
		items = append(items, r)
	}
	err = rows.Err()
	rows.Close()
	if err != nil {
		return ErrUnavailable
	}
	// A revoke may have won a row lock after the candidate scan's snapshot.
	// Re-read each grant after acquiring locks; hidden candidates are omitted.
	visible := items[:0]
	for _, r := range items {
		var grants []string
		if active {
			err = tx.QueryRow(ctx, s.sql(`SELECT permissions FROM spatial.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`), r.ID, a.issuer, a.subject).Scan(&grants)
			if err != nil && err != pgx.ErrNoRows {
				return ErrUnavailable
			}
		}
		if !allowed(a, "read", r, grants) {
			// Do not return a short/empty page and silently lose later visible
			// records when a revoke wins a candidate lock. Retry a fresh page.
			return ErrUnavailable
		}
		visible = append(visible, r)
	}
	if err = effect(ctx, tx, visible); err != nil {
		return err
	}
	return commit(ctx, tx, a)
}
