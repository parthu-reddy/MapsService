package main

import (
	"fmt"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/database"
	"os"
)

func readConfig(path string, insecure bool) (*pgx.ConnConfig, error) {
	info, err := os.Lstat(path)
	if err != nil || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 {
		return nil, fmt.Errorf("private DSN file required")
	}
	return database.ToolConfig(path, "maps-postal-graph", insecure)
}
