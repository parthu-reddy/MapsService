package main

import (
	"log/slog"
	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/platform/server"
	"net/http"
	"os"
)

func main() {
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
