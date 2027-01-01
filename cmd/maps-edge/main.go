package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log/slog"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/businessplaces"
	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/marketplace"
	"mapsservice.local/maps/internal/outbox"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/privateareas"
	"mapsservice.local/maps/internal/privaterouting"
	"mapsservice.local/maps/internal/releaseadmin"
	"mapsservice.local/maps/internal/terrain"
	"net/http"
	"net/url"
	"os"
	"time"
)

func main() {
	if (os.Getenv("MAPS_PRIVATE_AREAS_CONFIG") != "" || os.Getenv("MAPS_PRIVATE_ROUTING_CONFIG") != "" || os.Getenv("MAPS_TERRAIN_CONFIG") != "" || os.Getenv("MAPS_RELEASE_ADMIN_CONFIG") != "") && os.Getenv("MAPS_JAVA_IDENTITY_CONFIG") == "" {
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
		admin, closeAdmin, err := releaseadmin.Configured(context.Background(), os.Getenv("MAPS_RELEASE_ADMIN_CONFIG"))
		if err != nil {
			os.Exit(1)
		}
		defer closeAdmin()
		var upstream *url.URL
		if raw := os.Getenv("MAPS_ROUTING_UPSTREAM"); raw != "" {
			if upstream, err = url.Parse(raw); err != nil {
				slog.Error("invalid Maps routing upstream", "operation", "edge_startup", "stage", "configuration", "error_kind", "invalid_routing_upstream")
				os.Exit(1)
			}
		}
		handler, err := edge.HandlerWithHeavyAdmission(auth, upstream, edge.HandlerWithReleaseAdmin(auth, admin, edge.HandlerWithTerrain(auth, elevation, edge.HandlerWithRouting(auth, routing, edge.HandlerWithAreasAndRoutingSearch(auth, repo, config.PublicOrigin, routing)))))
		if err != nil {
			slog.Error("invalid Maps heavy admission", "operation", "edge_startup", "stage", "configuration", "error_kind", "invalid_heavy_admission")
			os.Exit(1)
		}
		handler, places, closeDoor, err := withServices(os.Getenv("MAPS_SERVICES_DOOR_URL"), auth, config, repo, handler)
		if err != nil {
			slog.Error("invalid Maps services door", "operation", "edge_startup", "stage", "configuration", "error_kind", "invalid_services_door")
			os.Exit(1)
		}
		defer closeDoor()
		if raw := os.Getenv("MAPS_RELEASE_STATUS_URL"); raw != "" {
			if handler, err = edge.WithNationalCapabilities(handler, raw); err != nil {
				slog.Error("invalid Maps national release status URL", "operation", "edge_startup", "stage", "configuration", "error_kind", "invalid_release_status_url")
				os.Exit(1)
			}
		}
		recovery, err := configureRecovery(repo, routing)
		if err != nil {
			slog.Error("invalid Maps recovery configuration", "operation", "edge_startup", "stage", "recovery_configuration", "error_kind", "invalid_recovery_configuration")
			os.Exit(1)
		}
		defer recovery.close()
		if recovery.fence != nil {
			handler = recovering(handler, recovery.fence)
		}
		checks := readinessChecks(auth.ReadinessChecks(), repo)
		queues := []outbox.Queue{}
		if repo != nil {
			queues = append(queues, outbox.Queue{Name: "spatial", Store: repo.Authority})
		}
		if routing != nil {
			queues = append(queues, outbox.Queue{Name: "routing", Store: routing.Authority})
		}
		background := func(ctx context.Context) {
			if len(queues) > 0 {
				go func() {
					if err := outbox.Run(ctx, outbox.DefaultConfig(), queues...); err != nil {
						slog.Error("outbox_worker_refused", "operation", "outbox_dispatch", "stage", "configuration", "error_kind", "invalid_configuration")
					}
				}()
			}
			go places.Run(ctx)
			// recovery.run starts its scope goroutines and returns; RunReconciler
			// blocks for the process lifetime, so it must come last.
			recovery.run(ctx)
			auth.RunReconciler(ctx)
		}
		server.RunMutualTLS("edge", handler, "127.0.0.1:8780", transport, background, checks)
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

// withServices opens the way to the services door with the certificate that the edge already shows to IdentityService; the
// same authority signs both. Our own places are kept beside the areas, so they need that database. No address: no services.
func withServices(address string, auth *identity.JavaAdapter, config identity.JavaAdapterConfig, repo *areas.Repository, next http.Handler) (http.Handler, *businessplaces.Keeper, func(), error) {
	if address == "" {
		return edge.HandlerWithServices(auth, nil, nil, next), nil, func() {}, nil
	}
	door, err := marketplace.NewDoor(address, marketplace.Files{CA: config.Identity.CAFile, Certificate: config.Identity.CertificateFile, Key: config.Identity.KeyFile})
	if err != nil {
		return nil, nil, nil, err
	}
	var places *businessplaces.Keeper
	if repo != nil {
		places = businessplaces.New(door, businessplaces.Postgres{DB: repo.Authority.DB})
	}
	return edge.HandlerWithServices(auth, door, places, next), places, door.Close, nil
}
