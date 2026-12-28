//go:build integration

package publicmaps

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
)

func TestNativeMartinPublicCatalogue(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use native harness")
	}
	raw, e := os.ReadFile("/snapshot/manifest.json")
	if e != nil {
		t.Fatal(e)
	}
	var m Manifest
	if json.Unmarshal(raw, &m) != nil {
		t.Fatal("manifest")
	}
	client := &http.Client{Timeout: 3 * time.Second, Transport: &http.Transport{DisableCompression: true}}
	get := func(path string) []byte {
		r, _ := http.NewRequest("GET", "http://martin:3000"+path, nil)
		r.Header.Set("Accept-Encoding", "identity")
		res, e := client.Do(r)
		if e != nil {
			t.Fatal(e)
		}
		defer res.Body.Close()
		b, e := io.ReadAll(io.LimitReader(res.Body, 256<<10))
		if e != nil || res.StatusCode != 200 {
			t.Fatalf("Martin status on %s", path)
		}
		return b
	}
	var catalog struct {
		Tiles map[string]any `json:"tiles"`
	}
	body := get("/catalog")
	if json.Unmarshal(body, &catalog) != nil {
		t.Fatal("catalogue JSON")
	}
	if len(catalog.Tiles) != 3 {
		t.Fatalf("unexpected public source count %d", len(catalog.Tiles))
	}
	for _, name := range []string{"basemap", "packed", "public_fixture"} {
		if _, ok := catalog.Tiles[name]; !ok {
			t.Fatal("explicit source missing")
		}
	}
	if bytes.Contains(body, []byte("PRIVATE_SOURCE_CANARY")) || bytes.Contains(body, []byte("postgres://")) || bytes.Contains(body, []byte("private_canary")) {
		t.Fatal("catalogue disclosed private configuration")
	}
	for _, tile := range m.Tiles {
		key := fmt.Sprintf("/%d/%d/%d", tile.Z, tile.X, tile.Y)
		for _, source := range []string{"basemap", "packed"} {
			b := get("/" + source + key)
			if digest.Hex(b) != tile.SHA256 {
				t.Fatalf("native PMTiles/MBTiles XYZ mismatch %s%s", source, key)
			}
		}
	}
	t.Logf("explicit catalogue and %d independent PMTiles/MBTiles XYZ byte comparisons passed", len(m.Tiles)*2)
}

func TestNativePublicMapSQL(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/publicmaps/probe.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	connect := func(name string) *pgx.Conn {
		raw, e := os.ReadFile("/secrets/" + name + "_dsn")
		if e != nil {
			t.Fatal("DSN unavailable")
		}
		c, e := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
		if e != nil {
			t.Fatal("connection failed")
		}
		t.Cleanup(func() { _ = c.Close(context.Background()) })
		return c
	}
	admin := connect("operator")
	exec := func(c *pgx.Conn, sql string, args ...any) {
		if _, e := c.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	if e := database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	raw, _ := os.ReadFile("/secrets/martin_dsn")
	cfg, e := pgx.ParseConfig(strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal("configuration")
	}
	var sql string
	if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD %L', $1::text,$2::text)`, cfg.User, cfg.Password).Scan(&sql); e != nil {
		t.Fatal(e)
	}
	exec(admin, sql)
	exec(admin, `GRANT maps_martin TO `+pgx.Identifier{cfg.User}.Sanitize())
	exec(admin, `SET ROLE maps_migrator`)
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	exec(admin, `RESET ROLE`)
	exec(admin, `CREATE TABLE spatial.private_canary(secret text); INSERT INTO spatial.private_canary VALUES ('PRIVATE_SOURCE_CANARY');
INSERT INTO tiles_public.engineering_fixtures VALUES ('00000000-0000-4000-8000-000000000201','synthetic','Revision one',1,ST_MakeEnvelope(77.59,12.97,77.60,12.98,4326))`)
	reader := connect("martin")
	t.Run("ReadOnlyPublicFunctionAndPrivateDenial", func(t *testing.T) {
		for _, sql := range []string{`SELECT * FROM spatial.private_canary`, `SELECT * FROM ingest.osm_batches`, `INSERT INTO tiles_public.engineering_fixtures SELECT * FROM tiles_public.engineering_fixtures`, `DELETE FROM tiles_public.engineering_fixtures`, `CREATE TABLE tiles_public.forbidden(id int)`, `SET ROLE maps_migrator`} {
			if _, e := reader.Exec(ctx, sql); e == nil {
				t.Fatal("forbidden operation succeeded")
			}
		}
		var volatility string
		if e := admin.QueryRow(ctx, `SELECT provolatile::text FROM pg_proc WHERE oid='tiles_public.public_fixture(integer,integer,integer,json)'::regprocedure`).Scan(&volatility); e != nil || volatility != "s" {
			t.Fatal("function volatility")
		}
	})
	t.Run("PreparedPlanReadsNewCommittedRevision", func(t *testing.T) {
		_, e := reader.Prepare(ctx, "public_current", `SELECT tiles_public.public_fixture(14,11723,7596,$1::json)`)
		if e != nil {
			t.Fatal(e)
		}
		get := func(revision string) []byte {
			var b []byte
			if e := reader.QueryRow(ctx, "public_current", `{"revision":"`+revision+`"}`).Scan(&b); e != nil {
				t.Fatal(e)
			}
			return b
		}
		before := get("1")
		if len(before) == 0 {
			t.Fatal("fixture tile empty")
		}
		if len(get("2")) != 0 {
			t.Fatal("uncommitted revision visible")
		}
		exec(admin, `BEGIN; UPDATE tiles_public.engineering_fixtures SET revision=2,label='Revision two'; COMMIT`)
		after := get("2")
		if len(after) == 0 || bytes.Equal(before, after) || len(get("1")) != 0 {
			t.Fatal("prepared plan froze data")
		}
	})
	t.Run("DynamicArgumentAndFeatureLimits", func(t *testing.T) {
		for _, arg := range []string{`{}`, `{"secret":"2"}`, `{"revision":"2","secret":"x"}`, `{"revision":"0"}`, `[]`, `{"revision":"2","revision":"2"}`} {
			if _, e := reader.Exec(ctx, `SELECT tiles_public.public_fixture(14,11723,7596,$1::json)`, arg); e == nil {
				t.Fatal("invalid query accepted")
			}
		}
		exec(admin, `INSERT INTO tiles_public.engineering_fixtures SELECT gen_random_uuid(),'synthetic','Dense',3,ST_MakeEnvelope(77.59,12.97,77.60,12.98,4326) FROM generate_series(1,129)`)
		if _, e := reader.Exec(ctx, `SELECT tiles_public.public_fixture(14,11723,7596,'{"revision":"3"}')`); e == nil {
			t.Fatal("dense silently truncated")
		}
		exec(admin, `DELETE FROM tiles_public.engineering_fixtures WHERE revision=3`)
	})
}
