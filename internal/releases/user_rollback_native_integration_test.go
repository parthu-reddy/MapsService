//go:build integration

package releases

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/savedroutes"
)

// Run after the database rehearsal in its owned database. Domain writes use
// real stores/current authority. Source sets and selected route are synthetic;
// the fixed principals and in-process stores are not authenticated UI journeys.
func TestNativeReleaseUserRollback(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 70*time.Second)
	defer cancel()
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal(e)
	}
	defer admin.Close(context.Background())
	must := func(e error) {
		t.Helper()
		if e != nil {
			t.Fatal(e)
		}
	}
	execute := func(sql string, args ...any) { t.Helper(); _, e := admin.Exec(ctx, sql, args...); must(e) }
	pool := func(name string) *pgxpool.Pool {
		t.Helper()
		c, e := pgxpool.ParseConfig(dsn(t, name))
		must(e)
		c.MaxConns = 4
		p, e := pgxpool.NewWithConfig(ctx, c)
		must(e)
		t.Cleanup(p.Close)
		return p
	}
	spatial, routing := pool("spatial"), pool("routing")
	author := principal{"upgrade-author", time.Now().Add(time.Hour), true}
	publisher := principal{"upgrade-publisher", author.expires, true}
	viewer := principal{"upgrade-viewer", author.expires, true}
	for _, p := range []principal{author, publisher, viewer} {
		role := "editor"
		if p.subject == publisher.subject {
			role = "publisher"
		}
		i, s, _, _ := p.Authority()
		execute(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,$3,true)`, i, s, role)
		execute(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,$3,true)`, i, s, role)
	}
	store := Store{DB: spatial, Engineering: true}
	counter := 0
	key := func() string { counter++; return fmt.Sprintf("upgrade-rollback-%06d", counter) }
	register := func(name string) Receipt {
		t.Helper()
		m, as, payloads := fixture(name, 86400)
		for kind, a := range as {
			raw, _ := json.Marshal(a)
			execute(`INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES($1,$2,$3,$4,true,true,$5)`, m.Components[kind].SHA256, raw, payloads[kind], a.PayloadSHA256, digest.Hex([]byte("independent upgrade review")))
		}
		r, e := store.Prepare(ctx, author, key(), m)
		must(e)
		r, e = store.Review(ctx, publisher, key(), r.SHA256, r.CandidateRevision, true, digest.Hex([]byte("reviewed upgrade fixture")))
		must(e)
		return r
	}
	old, newer := register("upgrade-old"), register("upgrade-new")
	current := func() Snapshot { t.Helper(); s, e := store.Current(ctx); must(e); return s }
	switchTo := func(r Receipt, revert bool) {
		t.Helper()
		_, e := store.Switch(ctx, publisher, key(), r.SHA256, current().Revision, revert)
		must(e)
		if current().SHA256 != r.SHA256 {
			t.Fatal("whole-set pointer")
		}
	}
	switchTo(old, false)
	switchTo(newer, false)
	auth := access.Store{DB: spatial}
	const coverage = "98000000-0000-4000-8000-000000000001"
	execute(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,'98000000-0000-4000-8000-000000000002',false,false)`, coverage)
	execute(`INSERT INTO spatial.postal_sources VALUES($1,'coverage','owned-upgrade-coverage',repeat('b',64))`, coverage)
	execute(`INSERT INTO spatial.postal_coverage VALUES($1,'upgrade','product_supported',public.ST_Multi(public.ST_MakeEnvelope(75,10,80,15,4326)))`, coverage)
	validator, e := areas.NewCandidateValidator(ctx, spatial, coverage, "synthetic")
	must(e)
	repo := areas.Repository{Authority: auth, Validator: validator}
	doc, e := areas.Decode(strings.NewReader(`{"name":"Created after upgrade","attributes":{"new_field":[false,0,null,"ಕನ್ನಡ"]},"geometry":{"type":"Polygon","coordinates":[[[76,11],[77,11],[77,12],[76,12],[76,11]]]}}`))
	must(e)
	area, e := repo.Create(ctx, author, "upgrade-area-create", doc)
	must(e)
	metaDoc, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"custom_area","subject_id":%q,"subject_revision":"1","attributes":{"future":null,"false":false,"zero":0,"text":"ಕನ್ನಡ"}}`, area.ResourceID)))
	must(e)
	meta := metadata.SpatialStore{Authority: auth}
	record, e := meta.CreateAreaRecord(ctx, author, "upgrade-metadata-create", metaDoc)
	must(e)
	options := routinggraph.ProfileOptions{Profile: "car"}
	profile, e := options.Release("upgrade-graph")
	must(e)
	d := routinggraph.Direction{ProfileRoute: routinggraph.ProfileRoute{Route: routinggraph.Route{GraphRelease: "upgrade-graph", ProfileRelease: profile, Profile: "car", ETAModel: "static_model", Summary: routinggraph.RouteSummary{Via: []string{}}}, NativeMode: "drive", NativeType: "car"}}
	d.Requested = []routinggraph.Point{{Lon: 77.5, Lat: 12.9}, {Lon: 77.51, Lat: 12.9}}
	d.Legs = []routinggraph.Leg{{Index: 0, Geometry: [][2]float64{{77.5, 12.9}, {77.505, 12.901}, {77.51, 12.9}}, Distance: 100, Duration: 10, Maneuvers: []routinggraph.Maneuver{{Type: "continue", StreetNames: []string{}, Instruction: "Retain selected path", Begin: 0, End: 2, Distance: 100, Duration: 10}}}}
	d.ManeuverModes = [][]routinggraph.NativeManeuverMode{{{Mode: "drive", Type: "car"}}}
	d.EdgeWalks = [][]routinggraph.ProfileEdge{{{ID: "18446744073709551615", Way: "9007199254740993", Forward: true, Begin: 0, End: 2}}}
	d.Distance = 100
	d.Duration = 10
	raw, _ := json.Marshal(d)
	d.ID = "sha256:" + digest.Hex(raw)
	d.ComputedAt = "2026-10-22T00:00:00Z"
	d.CoverageValidated = true
	path, e := savedroutes.Select(d, options, savedroutes.Context{SetID: "upgrade-set", ProfileGate: "upgrade-gate", Coverage: "upgrade-coverage", CoverageSource: "upgrade-source"})
	must(e)
	saved := savedroutes.NewStore(routing)
	route, e := saved.Create(ctx, author, "upgrade-route-create", "After upgrade", path)
	must(e)
	issuer, subject, _, _ := viewer.Authority()
	must(auth.Grant(ctx, author, area.ResourceID, 1, issuer, subject, []string{"read"}))
	must(auth.Grant(ctx, author, record.ResourceID, 1, issuer, subject, []string{"read"}))
	if _, e = meta.ReadRecord(ctx, viewer, record.ResourceID); e != nil {
		t.Fatal("grant not usable", e)
	}
	must(auth.Revoke(ctx, author, record.ResourceID, 1, issuer, subject))
	if _, e = meta.ReadRecord(ctx, viewer, record.ResourceID); !errors.Is(e, access.ErrNotFound) && !errors.Is(e, access.ErrDenied) {
		t.Fatal("revocation not applied", e)
	}
	// Capture every spatial/routing base-table row independently of domain code.
	// Only hashes go into the report; no private payload dump is produced.
	snapshot := func() map[string]string { return rollbackUserTables(t, ctx, admin) }
	before := snapshot()
	switchTo(old, true)
	after := snapshot()
	b, _ := json.Marshal(before)
	a, _ := json.Marshal(after)
	if string(a) != string(b) {
		t.Fatal("release rollback mutated acknowledged user state/grants/history")
	}
	retry, e := repo.Create(ctx, author, "upgrade-area-create", doc)
	must(e)
	if retry.ResourceID != area.ResourceID {
		t.Fatal("rollback lost receipt")
	}
	if _, e = meta.ReadRecord(ctx, author, record.ResourceID); e != nil {
		t.Fatal("metadata lost", e)
	}
	s, e := saved.Read(ctx, author, route.ResourceID, 0)
	must(e)
	if s.Path.SHA256() != path.SHA256() {
		t.Fatal("saved path changed")
	}
	if _, e = meta.ReadRecord(ctx, viewer, record.ResourceID); !errors.Is(e, access.ErrNotFound) && !errors.Is(e, access.ErrDenied) {
		t.Fatal("rollback resurrected grant", e)
	}
	// Retry/read must not add a duplicate acknowledged event.
	again, _ := json.Marshal(snapshot())
	if string(again) != string(b) {
		t.Fatal("rollback retry changed durable user state")
	}
	proof := map[string]any{"status": "passed", "tables_sha256": before, "area": area.ResourceID, "metadata": record.ResourceID, "route": route.ResourceID, "path_sha256": path.SHA256(), "old_release": old.SHA256, "new_release": newer.SHA256, "no_down_migration": true, "scope": "Actual domain APIs and full spatial/routing table hashes; synthetic sets/path and fixed principals, no product UI or source admission."}
	if p := os.Getenv("MAPS_USER_ROLLBACK_EVIDENCE"); p != "" {
		raw, _ := json.MarshalIndent(proof, "", "  ")
		must(os.WriteFile(p, raw, 0600))
	}
	t.Log("all spatial/routing base tables preserved", len(before), "including grants, immutable history, receipts and outbox")
}

func rollbackUserTables(t *testing.T, ctx context.Context, admin *pgx.Conn) map[string]string {
	must := func(e error) {
		t.Helper()
		if e != nil {
			t.Fatal(e)
		}
	}
	t.Helper()
	rows, e := admin.Query(ctx, `SELECT schemaname,tablename FROM pg_tables WHERE schemaname IN('spatial','routing') ORDER BY 1,2`)
	must(e)
	names := [][2]string{}
	for rows.Next() {
		var n [2]string
		must(rows.Scan(&n[0], &n[1]))
		names = append(names, n)
	}
	rows.Close()
	must(rows.Err())
	out := map[string]string{}
	for _, n := range names {
		var content string
		sql := `SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),'[]'::jsonb)::text FROM ` + pgx.Identifier{n[0], n[1]}.Sanitize() + ` t`
		must(admin.QueryRow(ctx, sql).Scan(&content))
		out[n[0]+"."+n[1]] = digest.Hex([]byte(content))
	}
	return out
}

func TestNativeReleaseUserRecovery(t *testing.T) {
	requireOwned(t)
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	raw, e := os.ReadFile(os.Getenv("MAPS_USER_ROLLBACK_EVIDENCE"))
	if e != nil {
		t.Fatal(e)
	}
	var proof struct {
		Tables   map[string]string `json:"tables_sha256"`
		Old      string            `json:"old_release"`
		Route    string            `json:"route"`
		Path     string            `json:"path_sha256"`
		Metadata string            `json:"metadata"`
	}
	if e = json.Unmarshal(raw, &proof); e != nil {
		t.Fatal(e)
	}
	admin, e := pgx.Connect(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal(e)
	}
	defer admin.Close(context.Background())
	current := rollbackUserTables(t, ctx, admin)
	a, _ := json.Marshal(current)
	b, _ := json.Marshal(proof.Tables)
	if string(a) != string(b) {
		t.Fatal("restart changed user table hashes")
	}
	spatial, e := pgxpool.New(ctx, dsn(t, "spatial"))
	if e != nil {
		t.Fatal(e)
	}
	defer spatial.Close()
	routing, e := pgxpool.New(ctx, dsn(t, "routing"))
	if e != nil {
		t.Fatal(e)
	}
	defer routing.Close()
	release, e := (Store{DB: spatial, Engineering: true}).Current(ctx)
	if e != nil || release.SHA256 != proof.Old {
		t.Fatal("restart release pointer", e)
	}
	author := principal{"upgrade-author", time.Now().Add(time.Hour), true}
	viewer := principal{"upgrade-viewer", author.expires, true}
	saved, e := savedroutes.NewStore(routing).Read(ctx, author, proof.Route, 0)
	if e != nil || saved.Path.SHA256() != proof.Path {
		t.Fatal("restart saved path", e)
	}
	meta := metadata.SpatialStore{Authority: access.Store{DB: spatial}}
	if _, e = meta.ReadRecord(ctx, author, proof.Metadata); e != nil {
		t.Fatal(e)
	}
	if _, e = meta.ReadRecord(ctx, viewer, proof.Metadata); !errors.Is(e, access.ErrNotFound) && !errors.Is(e, access.ErrDenied) {
		t.Fatal("restart reopened revoked grant", e)
	}
}
