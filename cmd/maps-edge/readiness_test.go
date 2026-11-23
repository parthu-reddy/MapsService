package main

import (
	"context"
	"errors"
	"testing"

	"mapsservice.local/maps/internal/platform/readiness"
)

func TestAreasReadinessWithoutConfiguredRepository(t *testing.T) {
	check := areasReadiness(nil)
	if check.Name != "areas_database" || !errors.Is(check.Run(context.Background()), readiness.ErrUnavailable) {
		t.Fatal("unconfigured areas must remain safely unavailable")
	}
}
