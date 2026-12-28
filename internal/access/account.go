package access

import (
	"context"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Active supplies the BFF's current-account check when wiring a domain adapter.
// An unavailable authority is never interpreted as anonymous permission.
// Domain reads/writes independently lock and recheck authority through commit.
func (s Store) Active(ctx context.Context, p Identity) (bool, error) {
	tx, a, err := s.begin(ctx, p)
	if err != nil {
		return false, err
	}
	defer pgtx.Rollback(tx)
	if err = commit(ctx, tx, a); err != nil {
		return false, err
	}
	return a.subject != "" && a.active, nil
}
