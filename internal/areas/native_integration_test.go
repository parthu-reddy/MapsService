//go:build integration

package areas

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/database"
)

type fixtureIdentity struct {
	subject string
	expires time.Time
}

func (p fixtureIdentity) Authority() (string, string, bool, time.Time) {
	return "urn:owned-area-fixture", p.subject, true, p.expires
}

// Trusted fixed identities are domain integration fixtures, not a login or
// rendered editor journey. Only the owned disposable harness may run this.
func TestNativeAreas(t *testing.T) {
	if os.Getenv("MAPS_DATABASE_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/implementation/probe_areas.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
	defer cancel()
	dsn := func(name string) string {
		t.Helper()
		b, e := os.ReadFile("/secrets/" + name + "_dsn")
		if e != nil {
			t.Fatal("private DSN missing")
		}
		return strings.TrimSpace(string(b))
	}
	admin, e := pgx.Connect(ctx, dsn("operator"))
	if e != nil {
		t.Fatal("fixture connection")
	}
	defer admin.Close(context.Background())
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var v string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&v); e != nil {
			t.Fatal(e)
		}
		return v
	}
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Fixtures(ctx, admin, true); e != nil {
		t.Fatal(e)
	}
	for _, name := range []string{"spatial", "routing", "martin"} {
		c, e := pgx.ParseConfig(dsn(name))
		if e != nil {
			t.Fatal("config")
		}
		var sql string
		if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, c.User, c.Password).Scan(&sql); e != nil {
			t.Fatal("login provisioning")
		}
		exec(sql)
		exec(`GRANT maps_` + name + ` TO ` + pgx.Identifier{c.User}.Sanitize())
	}
	pc, e := pgxpool.ParseConfig(dsn("spatial"))
	if e != nil {
		t.Fatal(e)
	}
	pc.MaxConns = 4
	pool, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	authority := access.Store{DB: pool}
	s := Store{authority}
	a := fixtureIdentity{"A", time.Now().Add(time.Hour)}
	b := fixtureIdentity{"B", a.expires}
	viewer := fixtureIdentity{"viewer", a.expires}
	for _, p := range []fixtureIdentity{a, b, viewer, {"publisher", a.expires}} {
		role := "editor"
		if p.subject == "viewer" {
			role = "viewer"
		} else if p.subject == "publisher" {
			role = "publisher"
		}
		exec(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-area-fixture',$1,$2,true)`, p.subject, role)
	}
	d, err := Decode(strings.NewReader(request(`{"null":null,"empty":"","false":false,"zero":0,"text":"ಕನ್ನಡ é 👋","list":[1,true,null],"__proto__":{"constructor":"<script>"},"url":"http://127.0.0.1/no-fetch","formula":"=1+1"}`)))
	if err != nil {
		t.Fatal(err)
	}
	var first access.Receipt
	t.Run("PrivateSnapshotOwnerTypedValuesAndAtomicAudit", func(t *testing.T) {
		var e error
		first, e = s.CreateDraft(ctx, a, "owned-create-key-0001", d)
		if e != nil {
			t.Fatal(e)
		}
		if scalar(`SELECT owner_subject||'|'||visibility||'|'||publication||'|'||revision FROM spatial.resource_authorities WHERE id=$1`, first.ResourceID) != "A|private|draft|1" {
			t.Fatal("authority defaults")
		}
		if scalar(`SELECT r.current_revision||'|'||v.geometry_state||'|'||v.author_subject FROM spatial.area_records r JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(r.id,r.current_revision) WHERE r.id=$1`, first.ResourceID) != "1|unvalidated|A" {
			t.Fatal("snapshot identity")
		}
		if scalar(`SELECT (document=$2::jsonb)::text FROM spatial.area_revisions WHERE area_id=$1`, first.ResourceID, string(d.JSON())) != "true" {
			t.Fatal("typed fields changed")
		}
		for k, want := range map[string]string{"null": "null", "empty": "string", "false": "boolean", "zero": "number"} {
			if scalar(`SELECT jsonb_typeof(document->'attributes'->$2) FROM spatial.area_revisions WHERE area_id=$1`, first.ResourceID, k) != want {
				t.Fatal("value type", k)
			}
		}
		if scalar(`SELECT (document->'attributes' ? 'missing')::text FROM spatial.area_revisions WHERE area_id=$1`, first.ResourceID) != "false" {
			t.Fatal("missing changed")
		}
		h := sha256.Sum256(d.JSON())
		if scalar(`SELECT document_sha256 FROM spatial.area_revisions WHERE area_id=$1`, first.ResourceID) != hex.EncodeToString(h[:]) {
			t.Fatal("document identity")
		}
		if scalar(`SELECT count(*)::text FROM spatial.permission_events e JOIN spatial.mutation_outbox o ON o.event_id=e.id JOIN spatial.mutation_receipts r ON r.event_id=e.id WHERE e.resource_id=$1`, first.ResourceID) != "1" {
			t.Fatal("non-atomic receipt/event/outbox")
		}
	})
	if t.Failed() {
		return
	}
	t.Run("RetryCanonicalBodyConflictAndActorOperationScope", func(t *testing.T) {
		r, e := s.CreateDraft(ctx, a, "owned-create-key-0001", d)
		if e != nil || r != first {
			t.Fatal("retry", r, e)
		}
		changed, _ := Decode(strings.NewReader(request(`{"different":true}`)))
		if _, e = s.CreateDraft(ctx, a, "owned-create-key-0001", changed); !errors.Is(e, access.ErrConflict) {
			t.Fatal("body conflict", e)
		}
		other, e := s.CreateDraft(ctx, b, "owned-create-key-0001", d)
		if e != nil || other.ResourceID == first.ResourceID {
			t.Fatal("actor scopes alias")
		}
		if e = authority.Apply(ctx, b, "read", first.ResourceID, 0, nil); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("cross-owner read", e)
		}
		if e = authority.Apply(ctx, nil, "read", first.ResourceID, 0, nil); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("anonymous read", e)
		}
		// The same caller key in another operation namespace stays independent.
		if _, e = authority.Mutate(ctx, a, access.Mutation{Key: "owned-create-key-0001", Action: "create", ID: "10000000-0000-4000-8000-000000000001", Kind: "metadata"}, nil); e != nil {
			t.Fatal("operation namespace collision", e)
		}
		if scalar(`SELECT count(*)::text FROM spatial.area_revisions WHERE area_id=$1`, first.ResourceID) != "1" {
			t.Fatal("retry duplicated snapshot")
		}
	})
	t.Run("ConcurrentSameKeyOneSnapshotAndReceipt", func(t *testing.T) {
		start := make(chan struct{})
		var wg sync.WaitGroup
		receipts := make(chan access.Receipt, 6)
		errs := make(chan error, 6)
		for range 6 {
			wg.Add(1)
			go func() {
				defer wg.Done()
				<-start
				r, e := s.CreateDraft(ctx, a, "concurrent-area-key-0002", d)
				receipts <- r
				errs <- e
			}()
		}
		close(start)
		wg.Wait()
		close(receipts)
		close(errs)
		for e := range errs {
			if e != nil {
				t.Fatal(e)
			}
		}
		var one access.Receipt
		for r := range receipts {
			if one.EventID == "" {
				one = r
			}
			if r != one {
				t.Fatal("concurrent duplicate", r, one)
			}
		}
		if scalar(`SELECT count(*)::text FROM spatial.area_revisions WHERE area_id=$1`, one.ResourceID) != "1" || scalar(`SELECT count(*)::text FROM spatial.permission_events WHERE resource_id=$1`, one.ResourceID) != "1" {
			t.Fatal("duplicate effect")
		}
	})
	t.Run("CurrentActorReplayDenialsAndGrantLedger", func(t *testing.T) {
		for _, p := range []access.Identity{nil, viewer, fixtureIdentity{"A", time.Now().Add(-time.Second)}} {
			if _, e := s.CreateDraft(ctx, p, "denied-create-key-0003", d); e == nil {
				t.Fatal("untrusted write")
			}
		}
		exec(`UPDATE spatial.actor_authorities SET active=false WHERE subject='A'`)
		if _, e := s.CreateDraft(ctx, a, "owned-create-key-0001", d); e == nil {
			t.Fatal("inactive replay")
		}
		exec(`UPDATE spatial.actor_authorities SET active=true WHERE subject='A'`)
		if e := authority.Grant(ctx, a, first.ResourceID, 1, "urn:owned-area-fixture", "B", []string{"read"}); e != nil {
			t.Fatal(e)
		}
		if e := authority.Apply(ctx, b, "read", first.ResourceID, 0, nil); e != nil {
			t.Fatal("grantee", e)
		}
		if e := authority.Revoke(ctx, a, first.ResourceID, 1, "urn:owned-area-fixture", "B"); e != nil {
			t.Fatal(e)
		}
		if e := authority.Apply(ctx, b, "read", first.ResourceID, 0, nil); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("revoked read", e)
		}
	})
	t.Run("ImmutableSnapshotsPrivateSQLIsolationAndPublicationGuard", func(t *testing.T) {
		for _, sql := range []string{`UPDATE spatial.area_revisions SET document='{}' WHERE area_id=$1`, `DELETE FROM spatial.area_revisions WHERE area_id=$1`, `UPDATE spatial.area_records SET current_revision=2 WHERE id=$1`} {
			if _, e := pool.Exec(ctx, sql, first.ResourceID); e == nil {
				t.Fatal("mutable snapshot/head")
			}
		}
		for _, name := range []string{"routing", "martin"} {
			c, e := pgx.Connect(ctx, dsn(name))
			if e != nil {
				t.Fatal("role connect")
			}
			for _, table := range []string{"area_records", "area_revisions"} {
				if _, e = c.Exec(ctx, `SELECT * FROM spatial.`+table); e == nil {
					t.Fatal("private read", name, table)
				}
			}
			c.Close(ctx)
		}
		if _, e := pool.Exec(ctx, `UPDATE spatial.resource_authorities SET visibility='public',publication='published' WHERE id=$1`, first.ResourceID); e == nil {
			t.Fatal("unvalidated publication")
		}
		if scalar(`SELECT visibility||'|'||publication FROM spatial.resource_authorities WHERE id=$1`, first.ResourceID) != "private|draft" {
			t.Fatal("publication mutated")
		}
	})
	t.Run("DeferredHeadMissingOwnerWrongKindAndRollback", func(t *testing.T) {
		before := scalar(`SELECT (SELECT count(*) FROM spatial.resource_authorities)||'|'||(SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)`)
		if e := authority.Create(ctx, a, "20000000-0000-4000-8000-000000000002", "area", func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			_, e := tx.Exec(ctx, `INSERT INTO spatial.area_records(id) VALUES($1)`, r.ID)
			return e
		}); e == nil {
			t.Fatal("head without snapshot committed")
		}
		if e := authority.Create(ctx, a, "30000000-0000-4000-8000-000000000003", "metadata", func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			_, e := tx.Exec(ctx, `INSERT INTO spatial.area_records(id) VALUES($1)`, r.ID)
			return e
		}); e == nil {
			t.Fatal("wrong resource kind")
		}
		if _, e := pool.Exec(ctx, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES('40000000-0000-4000-8000-000000000004','area','','')`); e == nil {
			t.Fatal("missing owner")
		}
		after := scalar(`SELECT (SELECT count(*) FROM spatial.resource_authorities)||'|'||(SELECT count(*) FROM spatial.area_records)||'|'||(SELECT count(*) FROM spatial.area_revisions)||'|'||(SELECT count(*) FROM spatial.permission_events)||'|'||(SELECT count(*) FROM spatial.mutation_outbox)`)
		if after != before {
			t.Fatal("partial commit", before, after)
		}
		if r, e := database.Migrate(ctx, admin); e != nil || len(r.Applied) != 0 {
			t.Fatal("repeat migration", r, e)
		}
		t.Log(fmt.Sprintf("preserved authority/area/revision/audit/outbox counts %s; repeat applies zero", after))
	})
}
