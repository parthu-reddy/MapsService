//go:build integration

package privateareas

import (
	"context"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/privaterouting"
	"os"
	"strings"
	"testing"
	"time"
)

func TestNativePrivateRoutingDependenciesRejectCrossDomainAndElevatedLogins(t *testing.T) {
	path := os.Getenv("MAPS_PRIVATE_ROUTING_CONTRACT_FILE")
	if path == "" {
		t.Skip("use the owned dependency fixture")
	}
	c, err := privaterouting.Load(path)
	if err != nil {
		t.Fatal("routing configuration unavailable")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
	defer cancel()
	runtime, close, err := privaterouting.Open(ctx, c)
	close()
	if err != nil || runtime == nil || runtime.Roads != nil {
		t.Fatal("scoped routing dependency refused")
	}
	bad := c
	bad.DatabaseFile = "/run/maps/areas-dsn"
	runtime, close, err = privaterouting.Open(ctx, bad)
	close()
	if err == nil || runtime != nil {
		t.Fatal("spatial login accepted for routing")
	}
	bad.DatabaseFile = "/run/maps/areas-super-dsn"
	runtime, close, err = privaterouting.Open(ctx, bad)
	close()
	if err == nil || runtime != nil {
		t.Fatal("elevated login accepted for routing")
	}
	raw, err := os.ReadFile(c.DatabaseFile)
	if err != nil {
		t.Fatal("routing fixture")
	}
	loginConfig, err := pgx.ParseConfig(strings.TrimSpace(string(raw)))
	clear(raw)
	if err != nil {
		t.Fatal("routing fixture configuration")
	}
	raw, err = os.ReadFile("/run/maps/areas-super-dsn")
	if err != nil {
		t.Fatal("operator fixture")
	}
	admin, err := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	clear(raw)
	if err != nil {
		t.Fatal("operator fixture connection")
	}
	defer admin.Close(context.Background())
	for _, role := range []string{"maps_relay", "maps_spatial", "maps_route_results"} {
		if _, err = admin.Exec(ctx, `GRANT `+pgx.Identifier{role}.Sanitize()+` TO `+pgx.Identifier{loginConfig.User}.Sanitize()); err != nil {
			t.Fatal("cross-domain fixture grant")
		}
		runtime, close, err = privaterouting.Open(ctx, c)
		close()
		if _, e := admin.Exec(ctx, `REVOKE `+pgx.Identifier{role}.Sanitize()+` FROM `+pgx.Identifier{loginConfig.User}.Sanitize()); e != nil {
			t.Fatal("fixture grant restore")
		}
		if err == nil || runtime != nil {
			t.Errorf("cross-domain membership accepted: %s", role)
		}
	}
	runtime, close, err = privaterouting.Open(ctx, c)
	close()
	if err != nil || runtime == nil {
		t.Fatal("restored routing dependency refused")
	}
}
