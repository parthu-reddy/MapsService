//go:build integration

package releases

import (
	"bytes"
	"context"
	"encoding/json"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
)

// The runner compiles two actual maps-release/maps-db applications. The
// candidate renames the durable publication revision and updates its real SQL;
// the baseline cannot read that shape. All acknowledged user writes are made
// through the candidate's real domain stores before this downgrade attempt.
func TestNativeSchemaDowngrade(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 25*time.Second)
	defer cancel()
	admin, err := pgx.Connect(ctx, dsn(t, "operator"))
	if err != nil {
		t.Fatal(err)
	}
	defer admin.Close(context.Background())
	pool, err := pgxpool.New(ctx, dsn(t, "spatial"))
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	if _, err = database.CheckSchema(ctx, pool); err != database.ErrSchemaCompatibility {
		t.Fatal("unsupported schema accepted", err)
	}
	var installedVersion int
	if err = admin.QueryRow(ctx, `SELECT max(version) FROM maps_migrations.versions`).Scan(&installedVersion); err != nil {
		t.Fatal("candidate migration identity unavailable", err)
	}
	// Independent negative control: bypassing the new gate cannot interpret the
	// candidate's real durable publication schema with the baseline reader.
	if _, err = (&Store{DB: pool, Engineering: true}).Current(ctx); err == nil {
		t.Fatal("baseline unexpectedly interprets candidate publication")
	}
	users, _ := json.Marshal(rollbackUserTables(t, ctx, admin))
	snapshot := func() string {
		t.Helper()
		var value string
		if err := admin.QueryRow(ctx, `SELECT jsonb_build_object('active',(SELECT to_jsonb(a) FROM platform.release_active a),'events',(SELECT jsonb_agg(to_jsonb(e) ORDER BY e.id) FROM platform.release_events e),'ledger',(SELECT jsonb_agg(to_jsonb(v) ORDER BY v.version) FROM maps_migrations.versions v))::text`).Scan(&value); err != nil {
			t.Fatal(err)
		}
		return digest.Hex([]byte(value))
	}
	before := snapshot()
	dir := t.TempDir()
	listen := "127.0.0.1:17870"
	c := map[string]any{"version": 1, "mode": "engineering", "listen": listen, "public_url": "http://" + listen + "/", "web_directory": "/unavailable-web", "database_file": "/secrets/spatial_dsn", "cursor_key_file": "/unavailable-key", "descriptors_directory": "/unavailable-descriptors", "graph_directory": "/unavailable-graphs", "graph_engine_url": "http://127.0.0.1:17871", "profile_corpus_file": "/unavailable-corpus", "coverage_release": "owned", "postal_release": "owned", "map_directory": "/unavailable-map", "assets_directory": "/unavailable-assets", "martin_url": "http://127.0.0.1:17872", "search_directory": "/unavailable-search", "discovery_release": "owned"}
	raw, _ := json.Marshal(c)
	config := filepath.Join(dir, "config.json")
	if err := os.WriteFile(config, raw, 0600); err != nil {
		t.Fatal(err)
	}
	for _, prefix := range []string{"baseline", "candidate"} {
		command := exec.CommandContext(ctx, "/build/"+prefix+"-maps-release")
		command.Env = append(os.Environ(), "MAPS_RELEASE_CONFIG="+config)
		output, err := command.CombinedOutput()
		if err == nil || ctx.Err() != nil {
			t.Fatal("application did not refuse before missing fixture dependencies")
		}
		stage, cause := "schema_compatibility", "schema_unsupported"
		if prefix == "candidate" {
			stage, cause = "descriptors", "configuration_invalid"
		}
		var row map[string]any
		decoder := json.NewDecoder(bytes.NewReader(output))
		for decoder.More() {
			var event map[string]any
			if decoder.Decode(&event) != nil {
				t.Fatal("malformed startup diagnostic")
			}
			row = event
		}
		if row["operation"] != "public_startup" || row["stage"] != stage || row["error_kind"] != cause || row["run_id"] == "" || row["duration_seconds"] == nil || len(row) != 8 {
			t.Fatalf("unsafe or wrong-stage diagnostic: %s", output)
		}
		if strings.Contains(string(output), "postgres") || strings.Contains(string(output), "generation_v2") || strings.Contains(string(output), "Created after upgrade") {
			t.Fatal("diagnostic leaked database/private detail")
		}
		if err := os.WriteFile("/proof/schema-"+prefix+"-startup.json", output, 0600); err != nil {
			t.Fatal(err)
		}
		connection, e := net.DialTimeout("tcp", listen, 100*time.Millisecond)
		if e == nil {
			connection.Close()
			t.Fatal("refused application left listener")
		}
		command = exec.CommandContext(ctx, "/build/"+prefix+"-maps-db", "--dsn-file", "/secrets/spatial_dsn", "--local-insecure", "schema-check")
		var diagnostic bytes.Buffer
		command.Stderr = &diagnostic
		output, err = command.Output()
		if prefix == "baseline" && err == nil || prefix == "candidate" && err != nil {
			t.Fatal("compiled operator check", prefix, err)
		}
		if prefix == "candidate" {
			var result database.Result
			if json.Unmarshal(output, &result) != nil || result.Versions != installedVersion || result.Action != "schema-check" {
				t.Fatal("compatible operator identity")
			}
		} else {
			var detail map[string]any
			if json.Unmarshal(diagnostic.Bytes(), &detail) != nil || detail["operation"] != "application_schema" || detail["stage"] != "compatibility" || detail["run_id"] == "" || detail["duration_seconds"] == nil || detail["error_kind"] != "schema_unsupported" || len(detail) != 8 || string(output) != "{\"status\":\"failed\",\"code\":\"DATABASE_COMMAND_FAILED\"}\n" {
				t.Fatal("operator refusal diagnostics")
			}
		}
		if err := os.WriteFile("/proof/schema-"+prefix+"-operator.stdout", output, 0600); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile("/proof/schema-"+prefix+"-operator.stderr", diagnostic.Bytes(), 0600); err != nil {
			t.Fatal(err)
		}
	}
	afterUsers, _ := json.Marshal(rollbackUserTables(t, ctx, admin))
	if before != snapshot() || string(users) != string(afterUsers) {
		t.Fatal("downgrade/recovery checks changed acknowledged content, grants, history or publication")
	}
	proof := map[string]any{"status": "passed", "users_sha256": digest.Hex(users), "user_tables": len(rollbackUserTables(t, ctx, admin)), "publication_ledger_sha256": before, "baseline_schema_refused": true, "baseline_reader_negative_control": true, "compatible_candidate_publication_read": true, "compatible_candidate_schema_check": true, "listeners_absent": true, "no_down_migration": true, "scope": "Compiled baseline/candidate startup and operator checks; candidate reaches missing-descriptor boundary after actual publication read. Full native serving recovery is a separate configured-startup fixture."}
	raw, _ = json.MarshalIndent(proof, "", "  ")
	if err := os.WriteFile("/proof/schema-downgrade.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
	// Keep previous-process evidence independent across the actual DB restart.
	t.Log("compiled unsafe downgrade refused; compatible candidate reads real publication; all user tables and publication/history unchanged")
}
