//go:build integration

package releasepool_test

import (
	"context"
	"encoding/json"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
)

func copyOwnedSnapshot(t *testing.T, source, target string) {
	t.Helper()
	if e := filepath.WalkDir(source, func(path string, d fs.DirEntry, e error) error {
		if e != nil {
			return e
		}
		if d.Type()&os.ModeSymlink != 0 {
			return fmt.Errorf("fixture symlink refused")
		}
		rel, e := filepath.Rel(source, path)
		if e != nil {
			return e
		}
		dest := filepath.Join(target, rel)
		if d.IsDir() {
			return os.MkdirAll(dest, 0700)
		}
		info, e := d.Info()
		if e != nil || !info.Mode().IsRegular() || info.Size() > 8<<20 {
			return fmt.Errorf("fixture file refused")
		}
		raw, e := os.ReadFile(path)
		if e != nil {
			return e
		}
		return os.WriteFile(dest, raw, 0600)
	}); e != nil {
		t.Fatal(e)
	}
}

// Actual acknowledged domain content and independent full-table hashes. Fixed
// trusted principals are native integration setup, not a Java sign-in journey.
var compositionRecoveryState func() map[string]string

func seedRecoveryUser(t *testing.T, ctx context.Context, admin *pgx.Conn) func() map[string]string {
	t.Helper()
	for _, name := range []string{"recovery-author", "recovery-viewer"} {
		_, e := admin.Exec(ctx, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:startup-fixture',$1,'editor',true)`, name)
		if e != nil {
			t.Fatal(e)
		}
	}
	c, e := pgxpool.ParseConfig("host=/var/run/postgresql user=www-data dbname=maps sslmode=disable pool_max_conns=2")
	if e != nil {
		t.Fatal(e)
	}
	db, e := pgxpool.NewWithConfig(ctx, c)
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(db.Close)
	validator, e := areas.NewCandidateValidator(ctx, db, compositionReleaseID, "synthetic")
	if e != nil {
		t.Fatal(e)
	}
	authority := access.Store{DB: db}
	repo := areas.Repository{Authority: authority, Validator: validator}
	doc, e := areas.Decode(strings.NewReader(`{"name":"Acknowledged before recovery","attributes":{"future":[false,0,null,"ಕನ್ನಡ"]},"geometry":{"type":"Polygon","coordinates":[[[77.596,12.971],[77.598,12.971],[77.598,12.973],[77.596,12.973],[77.596,12.971]]]}}`))
	if e != nil {
		t.Fatal(e)
	}
	author, viewer := startupPrincipal("recovery-author"), startupPrincipal("recovery-viewer")
	area, e := repo.Create(ctx, author, "recovery-area-create-0001", doc)
	if e != nil {
		t.Fatal(e)
	}
	command, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"custom_area","subject_id":%q,"subject_revision":"1","attributes":{"future":null,"false":false,"text":"ಕನ್ನಡ"}}`, area.ResourceID)))
	if e != nil {
		t.Fatal(e)
	}
	store := metadata.SpatialStore{Authority: authority}
	record, e := store.CreateAreaRecord(ctx, author, "recovery-metadata-create-0001", command)
	if e != nil {
		t.Fatal(e)
	}
	issuer, subject, _, _ := viewer.Authority()
	if e = authority.Grant(ctx, author, area.ResourceID, 1, issuer, subject, []string{"read"}); e != nil {
		t.Fatal(e)
	}
	if e = authority.Grant(ctx, author, record.ResourceID, 1, issuer, subject, []string{"read"}); e != nil {
		t.Fatal(e)
	}
	if _, e = store.ReadRecord(ctx, viewer, record.ResourceID); e != nil {
		t.Fatal(e)
	}
	read := func() map[string]string {
		t.Helper()
		ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
		defer cancel()
		if _, e := store.ReadRecord(ctx, viewer, record.ResourceID); e != nil {
			t.Fatal("acknowledged grant/content lost", e)
		}
		rows, e := admin.Query(ctx, `SELECT schemaname,tablename FROM pg_tables WHERE schemaname IN('spatial','routing') ORDER BY 1,2`)
		if e != nil {
			t.Fatal(e)
		}
		names := [][2]string{}
		for rows.Next() {
			var n [2]string
			if e = rows.Scan(&n[0], &n[1]); e != nil {
				t.Fatal(e)
			}
			names = append(names, n)
		}
		rows.Close()
		if e = rows.Err(); e != nil {
			t.Fatal(e)
		}
		hashes := map[string]string{}
		for _, n := range names {
			var raw string
			e = admin.QueryRow(ctx, `SELECT COALESCE(jsonb_agg(to_jsonb(v) ORDER BY to_jsonb(v)::text),'[]'::jsonb)::text FROM `+pgx.Identifier{n[0], n[1]}.Sanitize()+` v`).Scan(&raw)
			if e != nil {
				t.Fatal(e)
			}
			hashes[n[0]+"."+n[1]] = compositionDigest([]byte(raw))
		}
		return hashes
	}
	compositionRecoveryState = read
	return read
}

func sameUserHashes(t *testing.T, before, after map[string]string) {
	t.Helper()
	a, _ := json.Marshal(before)
	b, _ := json.Marshal(after)
	if string(a) != string(b) {
		t.Fatal("acknowledged user tables changed during source recovery")
	}
}
