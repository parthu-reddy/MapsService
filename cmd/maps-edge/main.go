package main

import (
	"context"
	"log/slog"
	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/platform/server"
	"net/http"
	"os"
)

func main() {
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
		server.RunMutualTLS("edge", edge.HandlerWithIdentity(auth), "127.0.0.1:8780", transport, auth.RunReconciler)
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
