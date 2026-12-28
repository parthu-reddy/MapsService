package access

import (
	"context"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// InspectExport applies the current authenticated actor and export permission
// to a single job resource. Public visibility alone cannot authorize a job.
func (s Store) InspectExport(ctx context.Context, p Identity, id string, effect Effect) error {
	return s.InspectExports(ctx, p, func(ctx context.Context, tx pgx.Tx, authorize func(string) (Resource, error)) error {
		resource, err := authorize(id)
		if err != nil {
			return err
		}
		return effect(ctx, tx, resource)
	})
}

// InspectExports holds one current actor transaction through projection and
// commit. The trusted projection selects its candidate resources, then calls
// authorize for each resource before reading the associated private result.
// Acquire resource locks in a stable order and buffer results until success.
func (s Store) InspectExports(ctx context.Context, p Identity, inspect func(context.Context, pgx.Tx, func(string) (Resource, error)) error) error {
	if p == nil {
		return ErrUnauthenticated
	}
	tx, a, err := s.begin(ctx, p)
	if err != nil {
		return err
	}
	defer pgtx.Rollback(tx)
	if a.subject == "" || a.issuer == "" {
		return ErrUnauthenticated
	}
	if !a.active {
		return ErrDenied
	}
	if err = inspect(ctx, tx, func(id string) (Resource, error) {
		return s.authorize(ctx, tx, a, "export", id, false)
	}); err != nil {
		return err
	}
	return commit(ctx, tx, a)
}
