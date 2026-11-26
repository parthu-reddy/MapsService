package main

import (
	"context"
	"testing"

	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/platform/readiness"
)

func TestReadinessCoversExactlyTheConfiguredDependencies(t *testing.T) {
	identity := []readiness.Check{{Name: "java_identity", Run: func(context.Context) error { return nil }}}
	if got := readinessChecks(identity, nil); len(got) != 1 || got[0].Name != "java_identity" {
		t.Fatalf("an identity-only edge must be ready on its identity checks alone: %+v", got)
	}
	got := readinessChecks(identity, &areas.Repository{})
	if len(got) != 2 || got[0].Name != "java_identity" || got[1].Name != "areas_database" {
		t.Fatalf("a configured areas repository must be checked: %+v", got)
	}
	if len(identity) != 1 {
		t.Fatal("the identity check list was modified")
	}
}
