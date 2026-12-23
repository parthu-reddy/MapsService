//go:build integration

package savedplaces

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"slices"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/delivery"
)

// The platform around saved places: database privileges and guards, the generic
// resource routes, load-user cleanup and a database restart. Runs after
// TestNativeSavedPlaces, which migrates the database and provisions the role.
// Run through scripts/savedplaces/probe.py only.

// reuseFixture connects to the database newFixture already prepared.
func reuseFixture(t *testing.T) *fixture {
	t.Helper()
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use make saved-places-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
	t.Cleanup(cancel)
	admin, err := pgx.Connect(ctx, secret(t, "operator"))
	if err != nil {
		t.Fatal("operator connection failed")
	}
	t.Cleanup(func() { _ = admin.Close(context.Background()) })
	config, err := pgxpool.ParseConfig(secret(t, "spatial"))
	if err != nil {
		t.Fatal("spatial DSN")
	}
	config.MaxConns = 4
	f := &fixture{ctx: ctx, admin: admin}
	if f.pool, err = pgxpool.NewWithConfig(ctx, config); err != nil {
		t.Fatal("spatial pool")
	}
	t.Cleanup(f.pool.Close)
	f.store = NewStore(access.Store{DB: f.pool})
	return f
}

func sqlState(err error) string {
	var pg *pgconn.PgError
	if errors.As(err, &pg) {
		return pg.Code
	}
	return ""
}

func TestNativeSavedPlacesPlatform(t *testing.T) {
	f := reuseFixture(t)
	t.Run("DatabaseGuards", func(t *testing.T) { databaseGuards(t, f) })
	t.Run("GenericResourceRoutesNeverShowAPlace", func(t *testing.T) { genericRoutes(t, f) })
	t.Run("LoadUserCleanup", func(t *testing.T) { loadUserCleanup(t, f) })
	t.Run("RestartSeed", func(t *testing.T) { restartSeed(t, f) })
}

func TestNativeSavedPlacesPlatformRecovery(t *testing.T) {
	f := reuseFixture(t)
	t.Run("RestartKeepsPlaces", func(t *testing.T) { restartKeeps(t, f) })
}

func databaseGuards(t *testing.T, f *fixture) {
	a := f.actor(t, "guards-a", "editor")
	f.actor(t, "guards-b", "editor")
	home := starred("guarded")
	home.Kind = "home"
	id := f.create(t, a, key("guards", 1), home).ResourceID
	refused := func(why, code string, err error) {
		t.Helper()
		if sqlState(err) != code {
			t.Fatal(why, "want SQLSTATE", code, "got", sqlState(err), err == nil)
		}
	}
	service := func(sql string, args ...any) error {
		_, err := f.pool.Exec(f.ctx, sql, args...)
		return err
	}
	operator := func(sql string, args ...any) error {
		_, err := f.admin.Exec(f.ctx, sql, args...)
		return err
	}
	refused("delete", "42501", service(`DELETE FROM spatial.saved_places WHERE id=$1`, id))
	for _, column := range []string{"owner_issuer", "owner_subject", "id", "created_at"} {
		refused("update "+column, "42501", service(`UPDATE spatial.saved_places SET `+column+`=`+column+` WHERE id=$1`, id))
	}
	refused("publish", "23514", service(`UPDATE spatial.resource_authorities SET visibility='public',publication='published' WHERE id=$1`, id))
	refused("ledger owner", "23514", operator(`UPDATE spatial.resource_authorities SET owner_subject='guards-b' WHERE id=$1`, id))
	refused("place owner", "23514", operator(`UPDATE spatial.saved_places SET owner_subject='guards-b' WHERE id=$1`, id))
	const insert = `WITH ledger AS (INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES($1,'place',$2,'guards-a') RETURNING id)
	 INSERT INTO spatial.saved_places(id,owner_issuer,owner_subject,kind,label,lon,lat) SELECT id,$2,$3,$4,'direct',1,1 FROM ledger`
	refused("mismatched insert", "23514", service(insert, "30000000-0000-4000-8000-000000000001", issuer, "guards-b", "starred"))
	err := service(insert, "30000000-0000-4000-8000-000000000002", issuer, "guards-a", "home")
	refused("second home", "23505", err)
	var pg *pgconn.PgError
	if !errors.As(err, &pg) || pg.ConstraintName != "saved_place_single_kind" {
		t.Fatal("the store maps another constraint name")
	}
	for role, code := range map[string]string{"maps_spatial": "", "maps_routing": "42501", "maps_martin": "42501"} {
		tx, err := f.admin.Begin(f.ctx)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = tx.Exec(f.ctx, `SET LOCAL ROLE `+role); err != nil {
			t.Fatal(err)
		}
		_, err = tx.Exec(f.ctx, `SELECT label FROM spatial.saved_places`)
		_ = tx.Rollback(f.ctx)
		if sqlState(err) != code || code == "" && err != nil {
			t.Fatal(role, "select", sqlState(err))
		}
	}
	// Labels the database and the store might classify differently.
	for i, label := range []string{"a\u2028b", "a\u2029b", "a\u200bb", "a\ufeffb"} {
		if _, err := f.store.Create(f.ctx, a, key("guards", "label", i), starred(label)); err != nil && !errors.Is(err, ErrInput) {
			t.Fatalf("label %q: %v", label, err)
		}
	}
}

func genericRoutes(t *testing.T, f *fixture) {
	a := f.actor(t, "generic-a", "editor")
	const label = "Secretplacelabel"
	ids := []string{}
	for i := range 120 {
		ids = append(ids, f.create(t, a, key("generic", i), starred(label)).ResourceID)
	}
	// One area of the same owner, ordered after every place, as a positive control.
	const area, areaName = "ffffffff-ffff-4fff-8fff-ffffffffffff", "Visible area"
	document := `{"name":"` + areaName + `","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[1,1],[2,1],[2,2],[1,2],[1,1]]]}}`
	f.exec(t, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES($1,'area',$2,'generic-a')`, area, issuer)
	f.exec(t, `WITH head AS (INSERT INTO spatial.area_records(id,lifecycle) VALUES($1,'active') RETURNING id),
	 shape AS (SELECT public.ST_SetSRID(public.ST_GeomFromGeoJSON(($2::text)::jsonb->>'geometry'),4326) AS g)
	 INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,canonical,canonical_document,geometry_summary,lifecycle,operation)
	 SELECT head.id,1,($2::text)::jsonb,encode(sha256(convert_to($2::text,'UTF8')),'hex'),'validated',$3,'generic-a',g,convert_to($2::text,'UTF8'),
	  jsonb_build_object('policy','fixture','coverage_snapshot','fixture','source_release','fixture','coverage_release','fixture','area_m2',1,'perimeter_m',1,'parts',1,'holes',0,'vertices',5,
	   'shape_sha256','sha256:'||encode(sha256(public.ST_AsEWKB(g,'NDR')),'hex')),'active','create' FROM head,shape`, area, document, issuer)

	handler, err := delivery.New(f.store.authority, areas.PrivateDelivery{}, func(*http.Request) (access.Identity, error) { return a, nil }, "https://maps.test")
	if err != nil {
		t.Fatal(err)
	}
	handler.CurrentPersonJobs = true
	handler.AuthorizeMutation = func(*http.Request) bool { return true }
	call := func(method, path, body string) (int, string) {
		t.Helper()
		r := httptest.NewRequest(method, path, strings.NewReader(body))
		if method == "GET" {
			r = httptest.NewRequest(method, path, nil)
		} else if body != "" {
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("Idempotency-Key", "saved-place-generic-grant-01")
		}
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, r)
		return w.Code, w.Body.String()
	}
	clean := func(path, body string) {
		t.Helper()
		if strings.Contains(body, label) {
			t.Fatal(path, "shows a place label")
		}
		for _, id := range ids {
			if strings.Contains(body, id) {
				t.Fatal(path, "shows a place ID")
			}
		}
	}
	for _, base := range []string{"/api/v1/resources", "/api/v1/search/resources"} {
		paths := []string{base, base + "?limit=1"}
		if strings.Contains(base, "search") {
			paths = append(paths, base+"?q="+label, base+"?limit=1&q="+label)
		}
		for _, path := range paths {
			status, body := call("GET", path, "")
			if status != 200 {
				t.Fatal(path, status, body)
			}
			clean(path, body)
			if !strings.Contains(path, "q=") && !strings.Contains(body, area) {
				t.Fatal(path, "lost the area", body)
			}
		}
	}
	const unknown = unknownID
	grant := `{"action":"grant","subject":"40000000-0000-4000-8000-000000000001","revision":1,"permissions":["read"]}`
	for _, route := range []struct {
		method, format, body string
	}{
		{"GET", "/api/v1/resources/%s", ""},
		{"GET", "/api/v1/resources/%s/history", ""},
		{"GET", "/api/v1/resources/%s/export", ""},
		{"GET", "/api/v1/resources/%s/tiles/0/0/0.mvt", ""},
		{"POST", "/api/v1/resources/%s/export-jobs", ""},
		{"POST", "/api/v1/resource-grants/place/%s", grant},
		{"POST", "/api/v1/resource-grants/area/%s", grant},
	} {
		wantStatus, wantBody := call(route.method, fmt.Sprintf(route.format, unknown), route.body)
		status, body := call(route.method, fmt.Sprintf(route.format, ids[0]), route.body)
		if wantStatus != 404 || status != wantStatus || body != wantBody {
			t.Fatal(route.format, "a place differs from an unknown ID", status, body, wantStatus, wantBody)
		}
		clean(route.format, body)
	}
	if got := f.text(t, `SELECT (SELECT count(*) FROM spatial.delivery_jobs)||'|'||(SELECT count(*) FROM spatial.resource_grants)`); got != "0|0" {
		t.Fatal("a job or grant appeared", got)
	}
}

// loadUserCleanup runs the SQL scripts/performance/load_users_vm.py generates.
func loadUserCleanup(t *testing.T, f *fixture) {
	// The issuer and subjects the probe generated the cleanup SQL for.
	const loadIssuer, doomed, kept = "https://maps.test/identity", "50000000-0000-4000-8000-000000000001", "50000000-0000-4000-8000-000000000002"
	read := func(name string) string {
		raw, err := os.ReadFile("/fixtures/" + name)
		if err != nil {
			t.Fatal("generated cleanup fixture missing", name)
		}
		return string(raw)
	}
	user := func(subject string) loadUser {
		f.exec(t, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'editor',true)`, loadIssuer, subject)
		return loadUser{loadIssuer, subject, time.Now().Add(time.Hour)}
	}
	a, b := user(doomed), user(kept)
	create := func(p loadUser, n int) access.Receipt {
		r, err := f.store.Create(f.ctx, p, key("cleanup", n), starred("load user place"))
		if err != nil {
			t.Fatal(err)
		}
		return r
	}
	first, second, other := create(a, 1), create(a, 2), create(b, 3)
	if _, err := f.store.Archive(f.ctx, a, second.ResourceID, key("cleanup", 4), 1); err != nil {
		t.Fatal(err)
	}
	var listed []string
	if json.Unmarshal([]byte(read("cleanup_tables.json")), &listed) != nil {
		t.Fatal("cleanup table list")
	}
	rows, err := f.admin.Query(f.ctx, read("closure.sql"))
	if err != nil {
		t.Fatal(err)
	}
	closure, err := pgx.CollectRows(rows, pgx.RowTo[string])
	if err != nil {
		t.Fatal(err)
	}
	slices.Sort(closure)
	slices.Sort(listed)
	if !slices.Equal(closure, listed) || !slices.Contains(listed, "spatial.saved_places") {
		t.Fatal("cleanup does not list the foreign key closure", closure, listed)
	}
	results, err := f.admin.PgConn().Exec(f.ctx, read("cleanup.sql")).ReadAll()
	if err != nil {
		t.Fatal(err)
	}
	remaining, deleted := map[string]int{}, -1
	for _, result := range results {
		for _, row := range result.Rows {
			parts := strings.Fields(string(row[0]))
			n, err := strconv.Atoi(parts[len(parts)-1])
			if err != nil {
				t.Fatal("cleanup answer", parts)
			}
			switch {
			case len(parts) == 3 && parts[0] == "remaining":
				remaining[parts[1]] = n
			case len(parts) == 2 && parts[0] == "deleted":
				deleted = n
			}
		}
	}
	if deleted != 2 || len(remaining) != len(listed)+1 {
		t.Fatal("deleted", deleted, "remaining", remaining)
	}
	for table, n := range remaining {
		if n != 0 {
			t.Fatal("rows left in", table, n)
		}
	}
	if got := f.text(t, `SELECT (SELECT count(*) FROM spatial.saved_places WHERE owner_subject=$1)||'|'||(SELECT count(*) FROM spatial.resource_authorities WHERE owner_subject=$1)||'|'||(SELECT count(*) FROM spatial.permission_events WHERE resource_id IN ($2,$3))`, doomed, first.ResourceID, second.ResourceID); got != "0|0|0" {
		t.Fatal("the load user's rows remain", got)
	}
	if got, _, err := f.store.Read(f.ctx, b, other.ResourceID); err != nil || got.Label != "load user place" {
		t.Fatal("another owner's place was touched", err)
	}
}

type loadUser struct {
	issuer, subject string
	expires         time.Time
}

func (p loadUser) Authority() (string, string, bool, time.Time) {
	return p.issuer, p.subject, true, p.expires
}

var restartPlace = Input{"ಮನೆ after restart", "home", "osm:node:7", [2]float64{77.59461234567891, -12.000000000000002}}

func restartSeed(t *testing.T, f *fixture) {
	a := f.actor(t, "restart-a", "editor")
	f.create(t, a, key("restart", 1), restartPlace)
	gone := f.create(t, a, key("restart", 2), starred("archived before restart"))
	if _, err := f.store.Archive(f.ctx, a, gone.ResourceID, key("restart", 3), 1); err != nil {
		t.Fatal(err)
	}
}

func restartKeeps(t *testing.T, f *fixture) {
	a := person{"restart-a", time.Now().Add(time.Hour)}
	page, _, err := f.store.List(f.ctx, a, "", MaxPage)
	if err != nil || len(page.Items) != 1 {
		t.Fatal(len(page.Items), err)
	}
	got := page.Items[0]
	if (Input{got.Label, got.Kind, got.FeatureRef, got.Point}) != restartPlace || got.Revision != 1 || got.CreatedAt == "" {
		t.Fatal("the place changed across a restart", got.Revision)
	}
	// The receipt survived too: the same key returns the same place.
	if again := f.create(t, a, key("restart", 1), restartPlace); again.ResourceID != got.ID {
		t.Fatal("a replay created another place")
	}
}
