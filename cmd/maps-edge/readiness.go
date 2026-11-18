package main

import (
	"context"

	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/platform/readiness"
)

func areasReadiness(repo *areas.Repository) readiness.Check {
	return readiness.Check{Name: "areas_database", Run: func(ctx context.Context) error {
		// Private areas are optional in the existing identity-only local stack.
		// Missing configuration is unavailable, not a polling-goroutine panic.
		if repo == nil {
			return readiness.ErrUnavailable
		}
		tx, err := repo.Authority.DB.Begin(ctx)
		if err != nil {
			return readiness.ErrUnavailable
		}
		return tx.Rollback(ctx)
	}}
}
