//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
)

// A separate subtest within the existing correction fixture isolates template
// ownership and grants from the earlier untemplated and exact-list inventories.
func runTemplateTransfers(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool) {
	t.Helper()
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	owner := fixtureIdentity{"transfer-template-owner", time.Now().Add(time.Hour)}
	writer := fixtureIdentity{"transfer-template-writer", time.Now().Add(time.Hour)}
	issuer, _, _, _ := writer.Authority()
	for _, p := range []fixtureIdentity{owner, writer} {
		exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'publisher',true)`, issuer, p.subject)
	}
	s1 := NewStore(pool, nil)
	r1, e := s1.CreateRoad(ctx, owner, "template-transfer-road-1", "Owned transfer road")
	if e != nil {
		t.Fatal(e)
	}
	r2, e := s1.CreateRoad(ctx, owner, "template-transfer-road-2", "Other transfer road")
	if e != nil {
		t.Fatal(e)
	}
	cd := catalogFixture(r1.ResourceID, r2.ResourceID)
	cd.Graph = "template-transfer-G1"
	c1 := mustCatalog(t, cd)
	cd.Graph = "template-transfer-G2"
	c2 := mustCatalog(t, cd)
	for _, c := range []*Catalog{c1, c2} {
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, c.doc.Graph, c.doc.Profile, c.hash, c.raw)
	}
	s1, s2 := NewStore(pool, c1), NewStore(pool, c2)
	grant := func(id string, permissions []string) {
		t.Helper()
		var rev int64
		if e := admin.QueryRow(ctx, `SELECT revision FROM routing.resource_authorities WHERE id=$1`, id).Scan(&rev); e != nil {
			t.Fatal(e)
		}
		if e := s2.authority.Grant(ctx, owner, id, rev, issuer, writer.subject, permissions); e != nil {
			t.Fatal(e)
		}
	}
	revoke := func(id string) {
		t.Helper()
		var rev int64
		if e := admin.QueryRow(ctx, `SELECT revision FROM routing.resource_authorities WHERE id=$1`, id).Scan(&rev); e != nil {
			t.Fatal(e)
		}
		if e := s2.authority.Revoke(ctx, owner, id, rev, issuer, writer.subject); e != nil {
			t.Fatal(e)
		}
	}
	grant(r1.ResourceID, []string{"read", "edit", "export"})
	definition := roadTemplate(t, roadTemplateV1)
	attrs := `{"amount":0.123456789012345678901,"flag":false,"optional":null}`
	document := func(section, template string, rev int64) metadata.Document {
		t.Helper()
		d, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":%q,"attributes":%s,"sources":["owned transfer fixture"],"template":{"id":%q,"revision":1}}`, section, fmt.Sprint(rev), attrs, template)))
		if e != nil {
			t.Fatal(e)
		}
		return d
	}
	issue := func(e error, code string) {
		t.Helper()
		var v *metadata.Issue
		if !errors.As(e, &v) || v.Code != code {
			t.Fatalf("want %s, got %v", code, e)
		}
	}
	type fixture struct {
		template, section, record access.Receipt
		transfer                  metadata.Transfer
	}
	makeFixture := func(prefix string) fixture {
		t.Helper()
		tr, e := s1.CreateTemplate(ctx, owner, prefix+"-template", definition)
		if e != nil {
			t.Fatal(e)
		}
		grant(tr.ResourceID, []string{"read"})
		section, e := s1.CreateSection(ctx, owner, prefix+"-section", resolve(t, c1, request(c1, Span{bigEdge, 0, FractionScale})))
		if e != nil {
			t.Fatal(e)
		}
		grant(section.ResourceID, []string{"read", "edit", "export"})
		record, e := s1.PutMetadata(ctx, writer, "", prefix+"-record", 0, document(section.ResourceID, tr.ResourceID, 1))
		if e != nil {
			t.Fatal(e)
		}
		record, e = s1.PublishMetadata(ctx, writer, record.ResourceID, prefix+"-publish", 1, true)
		if e != nil {
			t.Fatal(e)
		}
		req := request(c2, Span{bigEdge, 0, FractionScale})
		section, e = s2.ReviewRebinding(ctx, owner, section.ResourceID, prefix+"-review", 1, "accept", "Explicit compatible graph review", &req)
		if e != nil {
			t.Fatal(e)
		}
		selected, e := s2.ReadSection(ctx, owner, section.ResourceID, 0)
		if e != nil {
			t.Fatal(e)
		}
		x, e := metadata.NewTransfer(prefix+"-import", document(section.ResourceID, tr.ResourceID, 2), json.RawMessage(selected.Selection.JSON()))
		if e != nil {
			t.Fatal(e)
		}
		return fixture{tr, section, record, x}
	}
	counts := func() string {
		t.Helper()
		var n int
		if e := admin.QueryRow(ctx, `SELECT count(*) FROM routing.metadata_binding_corrections`).Scan(&n); e != nil {
			t.Fatal(e)
		}
		return fmt.Sprint(editorEffectCounts(t, ctx, admin), n)
	}
	f := makeFixture("template-transfer-main")
	changed := roadTemplate(t, strings.Replace(roadTemplateV1, `"m"`, `"cm"`, 1))
	if _, e = s2.ReviseTemplate(ctx, owner, f.template.ResourceID, "template-transfer-evolve", 1, changed, false); e != nil {
		t.Fatal(e)
	}
	before := counts()
	correct := func(store Store, c context.Context, key string) (access.Receipt, error) {
		return store.CorrectMetadataBinding(c, writer, f.record.ResourceID, key, 2, 2, "Keep original template meaning")
	}
	corrected, e := correct(s2, ctx, "template-transfer-correct")
	if e != nil || corrected.Revision != 3 || counts() == before {
		t.Fatal("template correction", e)
	}
	v, e := (roadEditor{s2}).GetRevision(ctx, writer, f.record.ResourceID, 0)
	if e != nil || v.Lifecycle != "draft" || v.Template == nil || !bytes.Equal(v.Template.JSON(), definition.JSON()) || !bytes.Equal(v.Document.JSON(), f.transfer.Document().JSON()) {
		t.Fatal("correction reinterpreted content/pin", e)
	}
	var original, pin []byte
	if e = admin.QueryRow(ctx, `SELECT v.canonical_document,t.canonical_document FROM routing.metadata_revisions v JOIN routing.metadata_template_revisions t ON (t.template_id,t.revision)=(v.template_id,v.template_revision) WHERE v.record_id=$1 AND v.revision=2`, f.record.ResourceID).Scan(&original, &pin); e != nil || !bytes.Equal(original, document(f.section.ResourceID, f.template.ResourceID, 1).JSON()) || !bytes.Equal(pin, definition.JSON()) {
		t.Fatal("old history changed", e)
	}
	exported, e := s2.ExportMetadata(ctx, writer, f.record.ResourceID, f.transfer.SourceKey())
	if e != nil || !bytes.Equal(exported.JSON(), f.transfer.JSON()) {
		t.Fatal("export differs", e)
	}
	imported, e := s2.ImportMetadata(ctx, writer, bytes.NewReader(exported.JSON()))
	if e != nil || imported.Revision != 1 {
		t.Fatal("template import", e)
	}
	v, e = (roadEditor{s2}).GetRevision(ctx, writer, imported.ResourceID, 0)
	if e != nil || v.Lifecycle != "draft" || v.Template == nil || !bytes.Equal(v.Template.JSON(), definition.JSON()) || !bytes.Equal(v.Document.JSON(), exported.Document().JSON()) {
		t.Fatal("import exact private pin", e)
	}
	before = counts()
	again, e := correct(s2, ctx, "template-transfer-correct")
	if e != nil || again != corrected || counts() != before {
		t.Fatal("correction replay", e)
	}
	again, e = s2.ImportMetadata(ctx, writer, bytes.NewReader(exported.JSON()))
	if e != nil || again != imported || counts() != before {
		t.Fatal("import replay", e)
	}
	for _, bad := range []struct{ old, next, code string }{
		{`"amount":0.123456789012345678901`, `"amount":"wrong type"`, "TEMPLATE_MISMATCH"},
		{`"revision":1`, `"revision":999`, ""},
		{f.template.ResourceID, "00000000-0000-4000-8000-000000000999", ""},
	} {
		raw := bytes.Replace(exported.JSON(), []byte(bad.old), []byte(bad.next), 1)
		_, e = s2.ImportMetadata(ctx, writer, bytes.NewReader(raw))
		if bad.code != "" {
			issue(e, bad.code)
		} else if !errors.Is(e, access.ErrNotFound) {
			t.Fatal("missing template/pin accepted", e)
		}
		if counts() != before {
			t.Fatal("bad template caused effects")
		}
	}
	conflict := bytes.Replace(exported.JSON(), []byte(`"flag":false`), []byte(`"flag":true`), 1)
	if _, e = s2.ImportMetadata(ctx, writer, bytes.NewReader(conflict)); !errors.Is(e, access.ErrIdempotencyConflict) || counts() != before {
		t.Fatal("changed source-key body", e)
	}
	for _, target := range []struct {
		id          string
		permissions []string
	}{
		{f.template.ResourceID, []string{"read"}},
		{f.section.ResourceID, []string{"read", "edit", "export"}},
		{r1.ResourceID, []string{"read", "edit", "export"}},
	} {
		revoke(target.id)
		before = counts()
		for _, key := range []string{"template-transfer-correct", "template-transfer-fresh-correct"} {
			if _, e = correct(s2, ctx, key); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("correction authority replay", e)
			}
		}
		for _, key := range []string{exported.SourceKey(), "template-transfer-fresh-import"} {
			raw := bytes.Replace(exported.JSON(), []byte(exported.SourceKey()), []byte(key), 1)
			if _, e = s2.ImportMetadata(ctx, writer, bytes.NewReader(raw)); !errors.Is(e, access.ErrNotFound) {
				t.Fatal("import authority replay", e)
			}
		}
		if counts() != before {
			t.Fatal("revoked command changed effects")
		}
		grant(target.id, target.permissions)
	}
	// An event failure must roll back the imported record, and a correction
	// failure must roll back its draft/head, receipt and outbox together.
	rollback := makeFixture("template-transfer-rollback")
	exec(`CREATE FUNCTION routing.transfer_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'owned transfer fault'; END $$; CREATE TRIGGER transfer_fail BEFORE INSERT ON routing.permission_events FOR EACH ROW EXECUTE FUNCTION routing.transfer_fail()`)
	before = counts()
	_, e = s2.ImportMetadata(ctx, writer, bytes.NewReader(rollback.transfer.JSON()))
	if e == nil || counts() != before {
		t.Fatal("import rollback", e)
	}
	_, e = s2.CorrectMetadataBinding(ctx, writer, rollback.record.ResourceID, "template-transfer-rollback-correct", 2, 2, "Rollback fixture")
	if e == nil || counts() != before {
		t.Fatal("correction rollback", e)
	}
	exec(`DROP TRIGGER transfer_fail ON routing.permission_events; DROP FUNCTION routing.transfer_fail()`)
	lock, e := admin.Begin(ctx)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = lock.Exec(ctx, `SELECT id FROM routing.resource_authorities WHERE id=$1 FOR UPDATE`, rollback.template.ResourceID); e != nil {
		t.Fatal(e)
	}
	before = counts()
	for _, action := range []string{"import", "correction"} {
		short, stop := context.WithTimeout(ctx, 100*time.Millisecond)
		if action == "import" {
			_, e = s2.ImportMetadata(short, writer, bytes.NewReader(rollback.transfer.JSON()))
		} else {
			_, e = s2.CorrectMetadataBinding(short, writer, rollback.record.ResourceID, "template-transfer-rollback-correct", 2, 2, "Rollback fixture")
		}
		stop()
		if e == nil || counts() != before {
			t.Fatal("canceled admission", action, e)
		}
	}
	lock.Rollback(ctx)
	if _, e = s2.ImportMetadata(ctx, writer, bytes.NewReader(rollback.transfer.JSON())); e != nil {
		t.Fatal("import recovery", e)
	}
	if _, e = s2.CorrectMetadataBinding(ctx, writer, rollback.record.ResourceID, "template-transfer-rollback-correct", 2, 2, "Rollback fixture"); e != nil {
		t.Fatal("correction recovery", e)
	}
	for _, action := range []string{"import", "correction"} {
		for _, first := range []string{"retirement", "write"} {
			t.Run(action+"/"+first+"_first", func(t *testing.T) {
				f := makeFixture("template-transfer-" + action + "-" + first)
				bounded, cancel := context.WithTimeout(ctx, 8*time.Second)
				var workers sync.WaitGroup
				defer func() { cancel(); workers.Wait() }()
				hold := &editorCommitBarrier{db: pool, pid: make(chan uint32, 1), ready: make(chan struct{}), release: make(chan struct{})}
				observe := &editorCommitBarrier{db: pool, pid: make(chan uint32, 1)}
				var release sync.Once
				defer release.Do(func() { close(hold.release) })
				rs, ws := NewStore(hold, c2), NewStore(observe, c2)
				if first == "write" {
					rs, ws = ws, rs
				}
				type result struct {
					receipt access.Receipt
					err     error
				}
				retired, written := make(chan result, 1), make(chan result, 1)
				write := func(store Store, key string) (access.Receipt, error) {
					if action == "import" {
						raw := bytes.Replace(f.transfer.JSON(), []byte(f.transfer.SourceKey()), []byte(key), 1)
						return store.ImportMetadata(bounded, writer, bytes.NewReader(raw))
					}
					return store.CorrectMetadataBinding(bounded, writer, f.record.ResourceID, key, 2, 2, "Serialized correction")
				}
				retire := func() {
					workers.Add(1)
					go func() {
						defer workers.Done()
						r, e := rs.ReviseTemplate(bounded, owner, f.template.ResourceID, "retire-"+f.template.ResourceID, 1, definition, true)
						retired <- result{r, e}
					}()
				}
				mutate := func() {
					workers.Add(1)
					go func() {
						defer workers.Done()
						r, e := write(ws, "write-"+f.template.ResourceID)
						written <- result{r, e}
					}()
				}
				before := editorEffectCounts(t, bounded, admin)
				if first == "retirement" {
					retire()
				} else {
					mutate()
				}
				select {
				case <-hold.ready:
				case <-bounded.Done():
					t.Fatal("first commit barrier")
				}
				blocker, e := hold.backendPID(bounded)
				if e != nil {
					t.Fatal(e)
				}
				if first == "retirement" {
					mutate()
				} else {
					retire()
				}
				waiter, e := observe.backendPID(bounded)
				if e != nil {
					t.Fatal(e)
				}
				if e = editorWaitBlocked(bounded, admin, waiter, blocker); e != nil {
					t.Fatal(e)
				}
				release.Do(func() { close(hold.release) })
				rr, wr := <-retired, <-written
				if rr.err != nil {
					t.Fatal(rr.err)
				}
				want := before
				want[3]++
				want[4]++
				want[5]++
				if first == "retirement" {
					issue(wr.err, "TEMPLATE_RETIRED")
				} else {
					if wr.err != nil {
						t.Fatal(wr.err)
					}
					want[1]++
					want[3]++
					want[4]++
					want[5]++
					if action == "import" {
						want[0]++
						want[2]++
					}
					v, e := (roadEditor{s2}).GetRevision(bounded, writer, wr.receipt.ResourceID, 0)
					if e != nil || v.Lifecycle != "draft" || v.Template == nil || !bytes.Equal(v.Template.JSON(), definition.JSON()) || !bytes.Equal(v.Document.JSON(), f.transfer.Document().JSON()) {
						t.Fatal("write-first meaning", e)
					}
				}
				if got := editorEffectCounts(t, bounded, admin); got != want {
					t.Fatalf("serialization got %v want %v", got, want)
				}
				for _, key := range []string{"write-" + f.template.ResourceID, "fresh-" + f.template.ResourceID} {
					_, e = write(s2, key)
					issue(e, "TEMPLATE_RETIRED")
				}
				if got := editorEffectCounts(t, bounded, admin); got != want {
					t.Fatal("retired replay/fresh effects")
				}
			})
		}
	}
	if _, e = s2.ReviseTemplate(ctx, owner, f.template.ResourceID, "template-transfer-retire", 2, changed, true); e != nil {
		t.Fatal(e)
	}
	before = counts()
	_, e = correct(s2, ctx, "template-transfer-correct")
	issue(e, "TEMPLATE_RETIRED")
	_, e = s2.ImportMetadata(ctx, writer, bytes.NewReader(exported.JSON()))
	issue(e, "TEMPLATE_RETIRED")
	if counts() != before {
		t.Fatal("retired main effects")
	}
	seed, _ := json.Marshal(map[string]any{"record": f.record.ResourceID, "imported": imported.ResourceID, "template": f.template.ResourceID, "document": string(exported.Document().JSON()), "transfer": string(exported.JSON()), "catalog": json.RawMessage(c2.JSON())})
	exec(`INSERT INTO routing.engineering_fixtures(id,source_kind,label,revision,geom,private_value) VALUES('00000000-0000-4000-8000-000000000163','synthetic','template-transfer-restart',1,public.ST_GeomFromText('LINESTRING(77 12,77.001 12)',4326),$1::jsonb)`, string(seed))
	if pool.Stat().AcquiredConns() != 0 {
		t.Fatal("transfer lease leak")
	}
}

func runTemplateTransferRecovery(t *testing.T, ctx context.Context, pool *pgxpool.Pool) {
	t.Helper()
	var raw []byte
	if e := pool.QueryRow(ctx, `SELECT private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000163'`).Scan(&raw); e != nil {
		t.Fatal(e)
	}
	var seed struct {
		Record, Imported, Template, Document, Transfer string
		Catalog                                        CatalogDocument
	}
	if json.Unmarshal(raw, &seed) != nil {
		t.Fatal("template transfer seed")
	}
	s := NewStore(pool, mustCatalog(t, seed.Catalog))
	p := fixtureIdentity{"transfer-template-writer", time.Now().Add(time.Hour)}
	for _, id := range []string{seed.Record, seed.Imported} {
		v, e := (roadEditor{s}).GetRevision(ctx, p, id, 0)
		if e != nil || v.Lifecycle != "draft" || v.Template == nil || string(v.Document.JSON()) != seed.Document || !bytes.Equal(v.Template.JSON(), roadTemplate(t, roadTemplateV1).JSON()) {
			t.Fatal("restart template transfer meaning", e)
		}
	}
	x, e := s.ExportMetadata(ctx, p, seed.Record, "template-transfer-main-import")
	if e != nil || string(x.JSON()) != seed.Transfer {
		t.Fatal("restart transfer", e)
	}
	_, e = s.ImportMetadata(ctx, p, bytes.NewReader(x.JSON()))
	var issue *metadata.Issue
	if !errors.As(e, &issue) || issue.Code != "TEMPLATE_RETIRED" {
		t.Fatal("restart import retirement", e)
	}
	_, e = s.CorrectMetadataBinding(ctx, p, seed.Record, "template-transfer-correct", 2, 2, "Keep original template meaning")
	if !errors.As(e, &issue) || issue.Code != "TEMPLATE_RETIRED" {
		t.Fatal("restart correction retirement", e)
	}
}
