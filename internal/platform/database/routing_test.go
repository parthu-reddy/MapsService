package database

import "testing"

func TestRoutingPoolCapabilitySeparationAndVerifiedTLS(t *testing.T) {
	for _, role := range []string{"maps_routing", "maps_route_results"} {
		open := RoutingPoolConfig
		if role == "maps_route_results" {
			open = RouteResultsPoolConfig
		}
		cfg, err := open([]byte("postgres://runtime:fixture-only@database/maps?sslmode=verify-full"))
		if err != nil || cfg.ConnConfig.RuntimeParams["role"] != role || cfg.MaxConns != 2 || cfg.MinConns != 0 || cfg.AfterConnect == nil {
			t.Fatal("scoped routing pool configuration")
		}
		for _, bad := range []string{"postgres://runtime:fixture-only@database/maps?sslmode=disable", "postgres://runtime:fixture-only@database/maps?sslmode=require", "postgres://runtime:fixture-only@database/maps?sslmode=prefer", "postgres:///maps"} {
			if _, err = open([]byte(bad)); err == nil {
				t.Fatal("unverified routing database accepted")
			}
		}
	}
}
