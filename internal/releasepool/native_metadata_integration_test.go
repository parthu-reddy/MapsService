//go:build integration

package releasepool

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/database"
)

type cutoverActor struct {
	subject string
	expires time.Time
}

func (a cutoverActor) Authority() (string, string, bool, time.Time) {
	return "urn:owned-graph-cutover", a.subject, false, a.expires
}

func seedCutoverMetadata(t *testing.T, ctx context.Context) (read func(*Lease, string, int), revoke func()) {
	t.Helper()
	must := func(err error) {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
	}
	secret, err := os.ReadFile("/fixture-db/password")
	must(err)
	config, err := pgx.ParseConfig("postgres://maps_bootstrap@" + os.Getenv("MAPS_GRAPH_PREFIX") + "-db/maps?sslmode=disable")
	must(err)
	config.Password = strings.TrimSpace(string(secret))
	admin, err := pgx.ConnectConfig(ctx, config)
	must(err)
	t.Cleanup(func() { _ = admin.Close(context.Background()) })
	must(database.Bootstrap(ctx, admin))
	_, err = database.Migrate(ctx, admin)
	must(err)
	exec := func(query string, args ...any) {
		t.Helper()
		_, err := admin.Exec(ctx, query, args...)
		must(err)
	}
	var roleSQL string
	must(admin.QueryRow(ctx, `SELECT format('CREATE ROLE fixture_spatial LOGIN PASSWORD %L',$1::text)`, config.Password).Scan(&roleSQL))
	exec(roleSQL)
	exec("GRANT maps_spatial TO fixture_spatial")
	serviceConfig, err := pgxpool.ParseConfig("postgres://fixture_spatial@" + config.Host + "/maps?sslmode=disable")
	must(err)
	serviceConfig.ConnConfig.Password = config.Password
	db, err := pgxpool.NewWithConfig(ctx, serviceConfig)
	must(err)
	t.Cleanup(db.Close)

	owner := cutoverActor{"owner", time.Now().Add(time.Minute)}
	viewer := cutoverActor{"viewer", owner.expires}
	issuer, _, _, _ := owner.Authority()
	exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved)
	      VALUES($1,'owner','editor',true),($1,'viewer','viewer',true)`, issuer)
	const coverage = "93000000-0000-4000-8000-000000000001"
	exec(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,'94000000-0000-4000-8000-000000000001',false,false)`, coverage)
	exec(`INSERT INTO spatial.postal_sources VALUES($1,'coverage','cutover-fixture',repeat('b',64))`, coverage)
	exec(`INSERT INTO spatial.postal_coverage VALUES($1,'cutover','product_supported',public.ST_Multi(public.ST_MakeEnvelope(75,10,80,15,4326)))`, coverage)
	validator, err := areas.NewCandidateValidator(ctx, db, coverage, "synthetic")
	must(err)
	store := access.Store{DB: db}
	repo := areas.Repository{Authority: store, Validator: validator}
	shape, err := areas.Decode(strings.NewReader(`{"name":"Cutover private area","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`))
	must(err)
	area, err := repo.Create(ctx, owner, "cutover-private-area-01", shape)
	must(err)
	const canary = "owned-cutover-private-canary"
	doc, err := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(
		`{"schema_version":1,"subject_kind":"custom_area","subject_id":%q,"subject_revision":"1","attributes":{"text":%q}}`, area.ResourceID, canary)))
	must(err)
	records := metadata.SpatialStore{Authority: store}
	note, err := records.CreateAreaRecord(ctx, owner, "cutover-private-note-01", doc)
	must(err)
	must(store.Grant(ctx, owner, area.ResourceID, 1, issuer, viewer.subject, []string{"read"}))
	change := access.Mutation{
		Key: "cutover-grant-viewer-01", Action: "grant", ID: note.ResourceID, Kind: "metadata", Expected: 1,
		GranteeIssuer: issuer, GranteeSubject: viewer.subject, Permissions: []string{"read"},
	}
	granted, err := store.Mutate(ctx, owner, change, nil)
	must(err)

	// The native fixture binds each client to a known principal. Its real
	// metadata handler shares the graph test process, and checks the live
	// PostGIS resource/parent ACL independently of the client's graph pin.
	mux := http.NewServeMux()
	for _, actor := range []cutoverActor{owner, viewer} {
		mux.Handle("/"+actor.subject+"/", http.StripPrefix("/"+actor.subject,
			metadata.Handler(records, func(*http.Request) access.Identity { return actor })))
	}
	srv := httptest.NewServer(mux)
	t.Cleanup(srv.Close)
	read = func(lease *Lease, actor string, expected int) {
		t.Helper()
		if lease.closed.Load() || lease.ctx.Err() != nil {
			t.Fatal("already drained graph pin")
		}
		req, err := http.NewRequestWithContext(ctx, "GET", srv.URL+"/"+actor+"/api/v1/metadata/records/"+note.ResourceID, nil)
		must(err)
		req.Header.Set("If-None-Match", "*")
		resp, err := srv.Client().Do(req)
		must(err)
		defer resp.Body.Close()
		body, err := io.ReadAll(io.LimitReader(resp.Body, 65536))
		must(err)
		if resp.StatusCode != expected || resp.Header.Get("Cache-Control") != "private, no-store" ||
			strings.Contains(string(body), canary) != (expected == 200) {
			t.Fatalf("metadata projection actor=%s status=%d expected=%d cache=%q", actor, resp.StatusCode, expected, resp.Header.Get("Cache-Control"))
		}
		t.Logf("protected_metadata graph_context=%s actor=%s status=%d", lease.Snapshot().Manifest.Name, actor, resp.StatusCode)
	}
	revoke = func() {
		t.Helper()
		change.Action, change.Key, change.Permissions = "revoke", "cutover-revoke-viewer-01", nil
		revoked, err := store.Mutate(ctx, owner, change, nil)
		must(err)
		var epoch, revision int64
		var action string
		must(admin.QueryRow(ctx, `SELECT p.operation,r.epoch,r.revision FROM spatial.permission_events p
		  JOIN spatial.resource_authorities r ON r.id=p.resource_id WHERE p.id=$1 AND r.id=$2`,
			revoked.EventID, note.ResourceID).Scan(&action, &epoch, &revision))
		if action != "revoke" || revision != 1 || epoch != revoked.Epoch || epoch != granted.Epoch+1 {
			t.Fatal("metadata revoke was not observed at the next committed authorization epoch")
		}
		t.Logf("protected_metadata committed_grant_epoch=%d committed_revoke_epoch=%d revision=%d", granted.Epoch, epoch, revision)
	}
	return read, revoke
}
