package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/platform/readiness"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/privateareas"
	"mapsservice.local/maps/internal/privaterouting"
	"mapsservice.local/maps/internal/terrain"
	"net/http"
	"os"
	"time"
)

func main() {
	if (os.Getenv("MAPS_PRIVATE_AREAS_CONFIG") != "" || os.Getenv("MAPS_PRIVATE_ROUTING_CONFIG") != "" || os.Getenv("MAPS_TERRAIN_CONFIG") != "") && os.Getenv("MAPS_JAVA_IDENTITY_CONFIG") == "" {
		started := time.Now()
		var id [16]byte
		_, _ = rand.Read(id[:])
		slog.Error("private_area_startup_refused", "operation", "private_area_startup", "stage", "identity_boundary", "run_id", hex.EncodeToString(id[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", "identity_unavailable")
		os.Exit(1)
	}
	if path := os.Getenv("MAPS_JAVA_IDENTITY_CONFIG"); path != "" {
		if os.Getenv("MAPS_IDENTITY_CONFIG") != "" {
			slog.Error("select exactly one identity adapter")
			os.Exit(1)
		}
		config, err := identity.LoadJavaConfig(path)
		if err != nil {
			slog.Error("invalid Maps Java identity configuration")
			os.Exit(1)
		}
		transport, err := config.ListenerTLS()
		if err != nil {
			slog.Error("invalid Maps gateway TLS configuration")
			os.Exit(1)
		}
		auth, err := identity.NewJavaAdapter(context.Background(), config)
		if err != nil {
			slog.Error("Maps Java identity dependencies unavailable")
			os.Exit(1)
		}
		defer auth.Close()
		repo, closeAreas, err := privateareas.Configured(context.Background(), os.Getenv("MAPS_PRIVATE_AREAS_CONFIG"))
		if err != nil {
			os.Exit(1)
		}
		defer closeAreas()
		routing, closeRouting, err := privaterouting.Configured(context.Background(), os.Getenv("MAPS_PRIVATE_ROUTING_CONFIG"))
		if err != nil {
			os.Exit(1)
		}
		defer closeRouting()
		elevation, closeTerrain, err := terrain.ConfiguredRuntime(context.Background(), os.Getenv("MAPS_TERRAIN_CONFIG"), config.PublicOrigin)
		if err != nil {
			os.Exit(1)
		}
		defer closeTerrain()
		handler := edge.HandlerWithTerrain(auth, elevation, edge.HandlerWithRouting(auth, routing, edge.HandlerWithAreasAndRoutingSearch(auth, repo, config.PublicOrigin, routing)))
		checks := append(auth.ReadinessChecks(), readiness.Check{Name: "areas_database", Run: func(ctx context.Context) error {
			tx, err := repo.Authority.DB.Begin(ctx)
			if err != nil {
				return readiness.ErrUnavailable
			}
			return tx.Rollback(ctx)
		}})
		server.RunMutualTLS("edge", handler, "127.0.0.1:8780", transport, auth.RunReconciler, checks)
		return
	}
	var auth http.Handler
	if path := os.Getenv("MAPS_IDENTITY_CONFIG"); path != "" {
		c, err := identity.LoadConfig(path)
		if err != nil {
			slog.Error("identity startup failed; invalid configuration")
			os.Exit(1)
		}
		auth = identity.Configured(c)
	}
	server.Run("edge", edge.HandlerWithIdentity(auth), "127.0.0.1:8780")
}
