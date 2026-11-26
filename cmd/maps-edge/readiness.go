package main

import (
	"context"

	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/platform/readiness"
)

// readinessChecks is every configured dependency. Private areas are optional (an
// identity-only edge is valid), so an unconfigured repository adds no check; a
// configured one must answer before the listener opens.
func readinessChecks(identity []readiness.Check, repo *areas.Repository) []readiness.Check {
	checks := append([]readiness.Check(nil), identity...)
	if repo != nil {
		checks = append(checks, areasReadiness(repo))
	}
	return checks
}

func areasReadiness(repo *areas.Repository) readiness.Check {
	return readiness.Check{Name: "areas_database", Run: func(ctx context.Context) error {
		tx, err := repo.Authority.DB.Begin(ctx)
		if err != nil {
			return readiness.ErrUnavailable
		}
		return tx.Rollback(ctx)
	}}
}
