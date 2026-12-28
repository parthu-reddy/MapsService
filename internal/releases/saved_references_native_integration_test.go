//go:build integration

package releases

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"reflect"
	"testing"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/pgtx"
)

func savedReferencesFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, domain Store, rules RetentionRules) {
	t.Helper()
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	// The independent oracle authors one archived saved route with two immutable
	// paths, and two graph catalogues, one with no current user. No private data is
	// exported by the inventory and nothing is deleted after the inspection.
	exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:retention-owned','author','editor',true)`)
	for _, g := range []string{"retention_graph_old", "retention_graph_new"} {
		raw := []byte(`{"owned":"retention catalogue"}`)
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,'retention_profile',$2,$3)`, g, digest.Hex(raw), raw)
	}
	route := "00000000-0000-4000-8000-000000009301"
	tx, e := admin.Begin(ctx)
	if e != nil {
		t.Fatal(e)
	}
	defer pgtx.Rollback(tx)
	must := func(sql string, args ...any) {
		t.Helper()
		if _, e := tx.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	must(`SET CONSTRAINTS ALL DEFERRED`)
	must(`INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject,revision) VALUES($1,'saved_route','urn:retention-owned','author',2)`, route)
	must(`INSERT INTO routing.saved_routes(id,current_revision) VALUES($1,2)`, route)
	for revision, g := range []string{"retention_graph_old", "retention_graph_new"} {
		raw, _ := json.Marshal(map[string]any{"schema_version": 1, "direction": map[string]string{"graph_release": g, "profile_release": "retention_profile"}})
		must(`INSERT INTO routing.path_revisions(route_id,revision,canonical_document,document_sha256,graph_release,profile_release,author_issuer,author_subject) VALUES($1,$2,$3,$4,$5,'retention_profile','urn:retention-owned','author')`, route, revision+1, raw, digest.Hex(raw), g)
		must(`INSERT INTO routing.saved_route_revisions(route_id,revision,name,state,path_revision,author_issuer,author_subject) VALUES($1,$2,'PRIVATE-REFERENCE-CANARY','archived',$2,'urn:retention-owned','author')`, route, revision+1)
	}
	road, section := "00000000-0000-4000-8000-000000009302", "00000000-0000-4000-8000-000000009303"
	must(`INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES($1,'road','urn:retention-owned','author'),($2,'road_section','urn:retention-owned','author')`, road, section)
	must(`INSERT INTO routing.road_assets(id,label) VALUES($1,'Owned reference road')`, road)
	must(`INSERT INTO routing.road_sections(id,road_id) VALUES($1,$2)`, section, road)
	sectionRaw, _ := json.Marshal(map[string]any{"schema_version": 1, "graph_release": "retention_graph_old", "profile_release": "retention_profile", "catalog_sha256": digest.Hex([]byte(`{"owned":"retention catalogue"}`)), "state": "review_required", "selection": map[string]string{"road_id": road}})
	must(`INSERT INTO routing.road_section_revisions(section_id,revision,road_id,graph_release,profile_release,catalog_sha256,binding_state,document,canonical_document,document_sha256,author_issuer,author_subject) VALUES($1,1,$2,'retention_graph_old','retention_profile',$3,'review_required',$4::jsonb,$5,$6,'urn:retention-owned','author')`, section, road, digest.Hex([]byte(`{"owned":"retention catalogue"}`)), string(sectionRaw), sectionRaw, digest.Hex(sectionRaw))
	if e = tx.Commit(ctx); e != nil {
		t.Fatal(e)
	}
	pc, e := pgxpool.ParseConfig(dsn(t, "operator"))
	if e != nil {
		t.Fatal(e)
	}
	pc.MaxConns = 1
	db, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer db.Close()
	operator := Store{DB: db, Engineering: true}
	var before SavedNativeReferences
	called := false
	if e = domain.InspectRetentionWithSavedReferences(ctx, rules, func(context.Context, RetentionInventory) error { called = true; return nil }); !errors.Is(e, access.ErrUnavailable) || called {
		t.Fatal("domain role gained private inventory", e)
	}
	e = operator.InspectRetentionWithSavedReferences(ctx, rules, func(c context.Context, out RetentionInventory) error {
		if out.SavedNativeReferences == nil {
			t.Fatal("missing saved reference projection")
		}
		before = *out.SavedNativeReferences
		want := []GraphReference{{GraphRelease: "retention_graph_new", ProfileRelease: "retention_profile", Catalogues: 1, PathRevisions: 1}, {GraphRelease: "retention_graph_old", ProfileRelease: "retention_profile", Catalogues: 1, PathRevisions: 1, SectionRevisions: 1}}
		if !reflect.DeepEqual(before.Graphs, want) || before.DeletionAuthorized {
			t.Fatal("all-history oracle", before)
		}
		// Real conflicting writer proves the insert fence; a row-only snapshot would
		// allow this mutation. Its failed transaction produces no catalogue.
		writer, e := pgx.Connect(c, dsn(t, "operator"))
		if e != nil {
			return e
		}
		defer writer.Close(context.Background())
		if _, e = writer.Exec(c, `SET lock_timeout='80ms'`); e != nil {
			return e
		}
		_, e = writer.Exec(c, `INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES('raced','retention_profile',encode(sha256('{}'::bytea),'hex'),'{}'::bytea)`)
		var p *pgconn.PgError
		if !errors.As(e, &p) || p.Code != "55P03" {
			t.Fatal("saved reference writer escaped fence")
		}
		raw, _ := json.Marshal(out.SavedNativeReferences)
		if e = os.WriteFile("/proof/saved-native-references.json", raw, 0600); e != nil {
			return e
		}
		return c.Err()
	})
	if e != nil {
		t.Fatal(e)
	}
	var unchanged int
	if e = admin.QueryRow(ctx, `SELECT count(*) FROM routing.path_revisions WHERE route_id=$1`, route).Scan(&unchanged); e != nil || unchanged != 2 {
		t.Fatal("user path history changed", e)
	}
	cancelCtx, cancel := context.WithCancel(ctx)
	cancel()
	called = false
	if e = operator.InspectRetentionWithSavedReferences(cancelCtx, rules, func(context.Context, RetentionInventory) error { called = true; return nil }); e == nil || called {
		t.Fatal("cancelled inventory callback", e)
	}
	t.Log("operator-only all-history reference inventory and conflicting insert fence passed; no deletion")
}
