package main

import (
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/routing"
)

func main() { server.Run("routing", routing.Handler(), "127.0.0.1:8782") }
