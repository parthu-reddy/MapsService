//go:build integration

package releases

import (
	"context"
	"encoding/json"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/platform/database"
)

type backupCheckpoint struct {
	Phase        string             `json:"phase"`
	Started      string             `json:"ack_started_at_utc"`
	Acknowledged string             `json:"ack_observed_at_utc"`
	LSN          string             `json:"observed_flush_lsn"`
	Tables       map[string]string  `json:"tables_sha256"`
	Area         string             `json:"additional_area,omitempty"`
	Publication  string             `json:"publication_area,omitempty"`
	Control      string             `json:"routing_control,omitempty"`
	RoadBinding  *backupRoadBinding `json:"road_binding,omitempty"`
}

func backupAdmin(t *testing.T) (context.Context, *pgx.Conn) {
	t.Helper()
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 70*time.Second)
	t.Cleanup(cancel)
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal("owned database unavailable")
	}
	t.Cleanup(func() { admin.Close(context.Background()) })
	return ctx, admin
}

func retainBackupCheckpoint(t *testing.T, ctx context.Context, admin *pgx.Conn, c backupCheckpoint) {
	t.Helper()
	c.Tables = rollbackUserTables(t, ctx, admin)
	if len(c.Tables) < 50 {
		t.Fatal("incomplete domain schema")
	}
	if e := admin.QueryRow(ctx, `SELECT pg_current_wal_flush_lsn()::text`).Scan(&c.LSN); e != nil {
		t.Fatal("flush observation")
	}
	b, _ := json.MarshalIndent(c, "", "  ")
	if os.WriteFile(os.Getenv("MAPS_BACKUP_CHECKPOINT"), b, 0600) != nil {
		t.Fatal("checkpoint retention")
	}
}

func TestNativeBackupSeed(t *testing.T) {
	ctx, admin := backupAdmin(t)
	if database.Bootstrap(ctx, admin) != nil {
		t.Fatal("bootstrap")
	}
	if _, e := database.Migrate(ctx, admin); e != nil {
		t.Fatal("migrate")
	}
	for _, name := range []string{"spatial", "routing", "martin", "ingest"} {
		c, e := pgx.ParseConfig(dsn(t, name))
		if e != nil {
			t.Fatal("role configuration")
		}
		var sql string
		if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password).Scan(&sql); e != nil {
			t.Fatal("role preparation")
		}
		if _, e = admin.Exec(ctx, sql); e != nil {
			t.Fatal("role creation")
		}
		if _, e = admin.Exec(ctx, `GRANT maps_`+name+` TO `+pgx.Identifier{c.User}.Sanitize()); e != nil {
			t.Fatal("role grants")
		}
	}
	// Reuse the actual area/metadata/saved-path/grant/revision/outbox seed and
	// its existing domain assertions, without rerunning the unrelated18releasecases.
	TestNativeReleaseUserRollback(t)
	backupWrite(t, ctx, admin, "A")
}

func TestNativeBackupAcknowledgedWrite(t *testing.T) {
	ctx, admin := backupAdmin(t)
	phase := os.Getenv("MAPS_BACKUP_PHASE")
	if phase != "B" && phase != "C" {
		t.Fatal("bounded phase")
	}
	backupWrite(t, ctx, admin, phase)
}

func backupWrite(t *testing.T, ctx context.Context, admin *pgx.Conn, phase string) {
	t.Helper()
	pool, e := pgxpool.New(ctx, dsn(t, "spatial"))
	if e != nil {
		t.Fatal("spatial connection")
	}
	defer pool.Close()
	validator, e := areas.NewCandidateValidator(ctx, pool, "98000000-0000-4000-8000-000000000001", "synthetic")
	if e != nil {
		t.Fatal("coverage")
	}
	repo := areas.Repository{Authority: access.Store{DB: pool}, Validator: validator}
	doc, e := areas.Decode(strings.NewReader(`{"name":"Backup checkpoint ` + phase + `","attributes":{"zero":0,"false":false,"null":null},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`))
	if e != nil {
		t.Fatal("authored document")
	}
	started := time.Now().UTC().Format(time.RFC3339Nano)
	area, e := repo.Create(ctx, principal{"upgrade-author", time.Now().Add(time.Hour), true}, "backup-checkpoint-"+phase, doc)
	ack := time.Now().UTC().Format(time.RFC3339Nano)
	if e != nil {
		t.Fatal("acknowledged domain write")
	}
	var publication, control string
	if os.Getenv("MAPS_BACKUP_SECURITY_FIXTURE") == "owned" {
		applyBackupSecurityFixture(t, ctx, admin, repo, phase, area.ResourceID)
		if os.Getenv("MAPS_BACKUP_PUBLICATION_FIXTURE") == "owned" {
			publication = applyBackupPublicationFixture(t, ctx, admin, repo, phase, doc)
		}
		if os.Getenv("MAPS_BACKUP_CONTROLS_FIXTURE") == "owned" {
			control = applyBackupControlFixture(t, ctx, admin, phase)
		}
		ack = time.Now().UTC().Format(time.RFC3339Nano)
	}
	var binding *backupRoadBinding
	if os.Getenv("MAPS_BACKUP_ROAD_BINDING_FIXTURE") == "owned" && phase != "C" {
		binding = applyBackupRoadBindingFixture(t, ctx, admin, phase)
		ack = time.Now().UTC().Format(time.RFC3339Nano)
	}
	retainBackupCheckpoint(t, ctx, admin, backupCheckpoint{Phase: phase, Started: started, Acknowledged: ack, Area: area.ResourceID, Publication: publication, Control: control, RoadBinding: binding})
}

func TestNativeBackupVerify(t *testing.T) {
	ctx, admin := backupAdmin(t)
	raw, e := os.ReadFile(os.Getenv("MAPS_BACKUP_CHECKPOINT"))
	if e != nil {
		t.Fatal("checkpoint")
	}
	var want backupCheckpoint
	if json.Unmarshal(raw, &want) != nil {
		t.Fatal("checkpoint schema")
	}
	actual := rollbackUserTables(t, ctx, admin)
	a, _ := json.Marshal(actual)
	b, _ := json.Marshal(want.Tables)
	if string(a) != string(b) {
		t.Fatal("physical recovery differs from independent original checkpoint")
	}
	var recovering bool
	if admin.QueryRow(ctx, `SELECT pg_is_in_recovery()`).Scan(&recovering) != nil || recovering {
		t.Fatal("target has not completed")
	}
	var target string
	if admin.QueryRow(ctx, `SELECT current_setting('recovery_target_name')`).Scan(&target) != nil || target != "maps_"+want.Phase {
		t.Fatal("wrong configured recovery target")
	}
	t.Log("physical recovery matches every original spatial/routing table", len(actual), "protected product serving remains unmounted")
}
