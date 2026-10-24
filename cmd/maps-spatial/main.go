package main

import (
	"log/slog"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/spatial"
	"os"
)

func main() {
	store, cleanup, err := postal.Configured()
	if err != nil {
		slog.Error("invalid postal configuration")
		os.Exit(1)
	}
	defer cleanup()
	server.Run("spatial", spatial.HandlerWithPostal(store), "127.0.0.1:8781")
}
