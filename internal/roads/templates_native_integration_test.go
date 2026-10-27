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

const roadTemplateV1 = `{"schema_version":1,"name":"Road inspection ಮೌಲ್ಯ","additional_fields":false,"fields":{"amount":{"type":"number","unit":"m","required":true},"flag":{"type":"boolean","required":true},"optional":{"type":"text","nullable":true}}}`

func roadTemplate(t *testing.T, raw string) metadata.Template {
	t.Helper()
	v, e := metadata.DecodeTemplate(strings.NewReader(raw))
	if e != nil {
		t.Fatal(e)
	}
	return v
}
func runRoadTemplates(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, s Store, a, _ fixtureIdentity) {
	t.Helper()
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
	counts := func() string {
		return scalar(`SELECT (SELECT count(*) FROM routing.metadata_templates)||'|'||(SELECT count(*) FROM routing.metadata_template_revisions)||'|'||(SELECT count(*) FROM routing.metadata_records)||'|'||(SELECT count(*) FROM routing.metadata_revisions)||'|'||(SELECT count(*) FROM routing.resource_authorities)||'|'||(SELECT count(*) FROM routing.permission_events)||'|'||(SELECT count(*) FROM routing.mutation_receipts)||'|'||(SELECT count(*) FROM routing.mutation_outbox)`)
	}
	writer := fixtureIdentity{"road-template-writer", time.Now().Add(time.Hour)}
	issuer, _, _, _ := writer.Authority()
	exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'editor',true)`, issuer, writer.subject)
	exec(`UPDATE routing.actor_authorities SET role='publisher' WHERE issuer=$1 AND subject=$2`, issuer, a.subject)
	section, e := s.CreateSection(ctx, a, "road-template-section-01", resolve(t, s.catalog, request(s.catalog, Span{bigEdge, 250000, 750000})))
	if e != nil {
		t.Fatal(e)
	}
	selection, e := s.ReadSection(ctx, a, section.ResourceID, 0)
	if e != nil {
		t.Fatal(e)
	}
	for _, id := range []string{section.ResourceID, selection.Selection.RoadID()} {
		if e := s.authority.Grant(ctx, a, id, 1, issuer, writer.subject, []string{"read", "edit"}); e != nil {
			t.Fatal(e)
		}
	}
	definition := roadTemplate(t, roadTemplateV1)
	var template, record access.Receipt
	doc := func(id string, revision int64, attrs string) metadata.Document {
		t.Helper()
		raw := fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":%s,"template":{"id":%q,"revision":%d}}`, section.ResourceID, attrs, id, revision)
		d, e := metadata.DecodeRecord(strings.NewReader(raw))
		if e != nil {
			t.Fatal(e)
		}
		return d
	}
	attrs := `{"amount":0.123456789012345678901,"flag":false,"optional":null}`
	assertPin := func(id string, rev int64, expected metadata.Document) {
		t.Helper()
		v, e := (roadEditor{s}).GetRevision(ctx, a, id, rev)
		if e != nil || v.Template == nil || !bytes.Equal(v.Template.JSON(), definition.JSON()) || !bytes.Equal(v.Document.JSON(), expected.JSON()) {
			t.Fatal("immutable definition/value pin", e)
		}
	}
	issue := func(e error, code string) {
		t.Helper()
		var v *metadata.Issue
		if !errors.As(e, &v) || v.Code != code {
			t.Fatalf("expected %s, got %v", code, e)
		}
	}
	t.Run("PrivateRoutingOwnershipAndAtomicRetries", func(t *testing.T) {
		var wg sync.WaitGroup
		replies := make(chan access.Receipt, 4)
		errs := make(chan error, 4)
		for range 4 {
			wg.Add(1)
			go func() {
				defer wg.Done()
				r, e := s.CreateTemplate(ctx, a, "road-template-create-01", definition)
				replies <- r
				errs <- e
			}()
		}
		wg.Wait()
		close(replies)
		close(errs)
		for e := range errs {
			if e != nil {
				t.Fatal(e)
			}
		}
		for r := range replies {
			if template.ResourceID == "" {
				template = r
			}
			if r != template {
				t.Fatal("different retry receipt")
			}
		}
		if scalar(`SELECT owner_subject||'|'||visibility||'|'||publication||'|'||revision::text FROM routing.resource_authorities WHERE id=$1`, template.ResourceID) != "A|private|draft|1" {
			t.Fatal("template authority")
		}
		if scalar(`SELECT count(*)::text FROM routing.permission_events e JOIN routing.mutation_receipts r ON r.event_id=e.id JOIN routing.mutation_outbox o ON o.event_id=e.id WHERE e.resource_id=$1`, template.ResourceID) != "1" {
			t.Fatal("duplicate atomic effects")
		}
		before := counts()
		_, e := s.CreateTemplate(ctx, a, "road-template-create-01", roadTemplate(t, strings.Replace(roadTemplateV1, `"m"`, `"cm"`, 1)))
		if !errors.Is(e, access.ErrIdempotencyConflict) || counts() != before {
			t.Fatal("body conflict", e)
		}
		if _, e = s.ReadTemplate(ctx, writer, template.ResourceID, 1); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("ungranted read", e)
		}
		if _, e = s.ReadTemplate(ctx, nil, template.ResourceID, 1); e == nil {
			t.Fatal("anonymous definition leak")
		}
		if _, e = s.ListTemplates(ctx, nil, ""); !errors.Is(e, access.ErrUnauthenticated) {
			t.Fatal(e)
		}
		if _, e = s.ListTemplates(ctx, a, "not-a-uuid"); !errors.Is(e, ErrInput) {
			t.Fatal(e)
		}
		page, e := s.ListTemplates(ctx, a, "")
		if e != nil || len(page.Items) != 1 || page.Items[0].ID != template.ResourceID || page.Items[0].Revision != 1 {
			t.Fatal("template list", e)
		}
		if _, e = (roadEditor{s}).GetRevision(ctx, a, template.ResourceID, 0); !errors.Is(e, access.ErrNotFound) {
			t.Fatal("template projected as record", e)
		}
	})
	if t.Failed() {
		return
	}
	t.Run("AdmissionCurrentGrantAndReceiptReplay", func(t *testing.T) {
		d := doc(template.ResourceID, 1, attrs)
		before := counts()
		if _, e := s.PutMetadata(ctx, writer, "", "road-template-admission-01", 0, d); !errors.Is(e, access.ErrNotFound) || counts() != before {
			t.Fatal("ungranted admission", e)
		}
		if e := s.authority.Grant(ctx, a, template.ResourceID, 1, issuer, writer.subject, []string{"read"}); e != nil {
			t.Fatal(e)
		}
		record, e = s.PutMetadata(ctx, writer, "", "road-template-admission-01", 0, d)
		if e != nil {
			t.Fatal(e)
		}
		if e = s.authority.Revoke(ctx, a, template.ResourceID, 1, issuer, writer.subject); e != nil {
			t.Fatal(e)
		}
		before = counts()
		for _, key := range []string{"road-template-admission-01", "road-template-admission-02"} {
			if _, e = s.PutMetadata(ctx, writer, "", key, 0, d); !errors.Is(e, access.ErrNotFound) || counts() != before {
				t.Fatal("revoked replay/fresh admission", e)
			}
		}
		// Record access carries its admitted definition snapshot even after the
		// writer loses permission to use the template for new content.
		v, e := (roadEditor{s}).GetRevision(ctx, writer, record.ResourceID, 0)
		if e != nil || v.Template == nil || !bytes.Equal(v.Template.JSON(), definition.JSON()) {
			t.Fatal("admitted schema lost", e)
		}
		if e = s.authority.Grant(ctx, a, template.ResourceID, 1, issuer, writer.subject, []string{"read"}); e != nil {
			t.Fatal(e)
		}
		replay, e := s.PutMetadata(ctx, writer, "", "road-template-admission-01", 0, d)
		if e != nil || replay != record {
			t.Fatal("exact receipt recovery", e)
		}
		for _, bad := range []metadata.Document{doc(template.ResourceID, 1, `{"amount":"0","flag":false}`), doc(template.ResourceID, 1, `{"amount":0}`), doc(template.ResourceID, 1, `{"amount":0,"flag":false,"extra":1}`)} {
			before = counts()
			_, e := s.PutMetadata(ctx, a, "", "road-template-invalid-values", 0, bad)
			issue(e, "TEMPLATE_MISMATCH")
			if counts() != before {
				t.Fatal("invalid partial effects")
			}
		}
		before = counts()
		_, e = s.PutMetadata(ctx, a, "", "road-template-missing-version", 0, doc(template.ResourceID, 99, attrs))
		if !errors.Is(e, access.ErrNotFound) || counts() != before {
			t.Fatal("missing revision", e)
		}
	})
	if t.Failed() {
		return
	}
	var pinned access.Receipt
	pinnedDoc := doc(template.ResourceID, 1, attrs)
	t.Run("EvolutionExactPinsAndConcurrentPreconditions", func(t *testing.T) {
		pinned, e = s.PutMetadata(ctx, a, "", "road-template-owned-record-01", 0, pinnedDoc)
		if e != nil {
			t.Fatal(e)
		}
		changed := roadTemplate(t, strings.Replace(roadTemplateV1, `"m"`, `"cm"`, 1))
		if _, e := s.ReviseTemplate(ctx, a, template.ResourceID, "road-template-no-precondition", 0, changed, false); !errors.Is(e, access.ErrPreconditionRequired) {
			t.Fatal(e)
		}
		var wg sync.WaitGroup
		errs := make(chan error, 2)
		for _, key := range []string{"road-template-race-01", "road-template-race-02"} {
			wg.Add(1)
			go func(key string) {
				defer wg.Done()
				_, e := s.ReviseTemplate(ctx, a, template.ResourceID, key, 1, changed, false)
				errs <- e
			}(key)
		}
		wg.Wait()
		close(errs)
		ok, stale := 0, 0
		for e := range errs {
			if e == nil {
				ok++
			} else if errors.Is(e, access.ErrStale) {
				stale++
			} else {
				t.Fatal(e)
			}
		}
		if ok != 1 || stale != 1 {
			t.Fatal("template edit race")
		}
		assertPin(pinned.ResourceID, 1, pinnedDoc)
		if _, e = s.PutMetadata(ctx, a, "", "road-template-old-form-01", 0, pinnedDoc); e != nil {
			t.Fatal("active explicit historic pin", e)
		}
		newDoc := doc(template.ResourceID, 2, attrs)
		if _, e = s.PutMetadata(ctx, a, pinned.ResourceID, "road-template-record-replace", 1, newDoc); e != nil {
			t.Fatal(e)
		}
		v, e := (roadEditor{s}).GetRevision(ctx, a, pinned.ResourceID, 0)
		if e != nil || v.Template == nil || !bytes.Equal(v.Template.JSON(), changed.JSON()) || v.Revision != 2 {
			t.Fatal("new pin", e)
		}
		assertPin(pinned.ResourceID, 1, pinnedDoc)
		// Explicitly restore the v1 pin in a new draft, then publish it.
		pinned, e = s.PutMetadata(ctx, a, pinned.ResourceID, "road-template-record-repin", 2, pinnedDoc)
		if e != nil {
			t.Fatal(e)
		}
	})
	if t.Failed() {
		return
	}
	t.Run("PublicationEnrichmentAndRetirementKeepMeaning", func(t *testing.T) {
		pinned, e = s.PublishMetadata(ctx, a, pinned.ResourceID, "road-template-record-publish", 3, true)
		if e != nil {
			t.Fatal(e)
		}
		assertPin(pinned.ResourceID, 0, pinnedDoc)
		changed, e := s.ReadTemplate(ctx, a, template.ResourceID, 2)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.ReviseTemplate(ctx, a, template.ResourceID, "road-template-retire-01", 2, changed, true); e != nil {
			t.Fatal(e)
		}
		before := counts()
		for _, key := range []string{"road-template-owned-record-01", "road-template-retired-new-01"} {
			_, e := s.PutMetadata(ctx, a, "", key, 0, pinnedDoc)
			issue(e, "TEMPLATE_RETIRED")
			if counts() != before {
				t.Fatal("retired partial effect")
			}
		}
		_, e = s.ReviseTemplate(ctx, a, template.ResourceID, "road-template-revive-01", 3, definition, false)
		issue(e, "TEMPLATE_RETIRED")
		v, e := s.ReadTemplate(ctx, a, template.ResourceID, 1)
		if e != nil || !bytes.Equal(v.JSON(), definition.JSON()) {
			t.Fatal("retired history lost", e)
		}
		public, e := (roadEditor{s}).PublicRecord(ctx, pinned.ResourceID, time.Now().UTC())
		if e != nil || public.Template == nil || !bytes.Equal(public.Template.JSON(), definition.JSON()) {
			t.Fatal("public pin", e)
		}
		found := false
		after := ""
		for range 10 {
			page, e := s.Enrich(ctx, nil, path(s.catalog, Span{bigEdge, 250000, 750000}), time.Now().UTC(), after)
			if e != nil {
				t.Fatal(e)
			}
			for _, v := range page.Items {
				if v.ID == pinned.ResourceID {
					found = true
					if v.TemplateJSON != string(definition.JSON()) || v.DocumentJSON != string(pinnedDoc.JSON()) {
						t.Fatal("enrichment changed meaning")
					}
				}
			}
			if !page.Truncated {
				break
			}
			after = page.NextAfter
		}
		if !found {
			t.Fatal("published template projection missing")
		}
		// Retirement does not silently withdraw an already published record.
		assertPin(pinned.ResourceID, 0, pinnedDoc)
	})
	if t.Failed() {
		return
	}
	t.Run("AdmissionRetirementSerialization", func(t *testing.T) {
		for _, action := range []string{"create", "replace"} {
			for _, first := range []string{"retirement", "write"} {
				t.Run(action+"/"+first+"_first", func(t *testing.T) {
					bounded, cancel := context.WithTimeout(ctx, 8*time.Second)
					var workers sync.WaitGroup
					defer func() { cancel(); workers.Wait() }()
					prefix := "template-barrier-" + action + "-" + first
					tr, e := s.CreateTemplate(bounded, a, prefix+"-schema", definition)
					if e != nil {
						t.Fatal(e)
					}
					content := doc(tr.ResourceID, 1, attrs)
					id, expected := "", int64(0)
					if action == "replace" {
						r, e := s.PutMetadata(bounded, a, "", prefix+"-seed", 0, content)
						if e != nil {
							t.Fatal(e)
						}
						id, expected = r.ResourceID, 1
					}
					before := editorEffectCounts(t, bounded, admin)
					hold := &editorCommitBarrier{db: pool, pid: make(chan uint32, 1), ready: make(chan struct{}), release: make(chan struct{})}
					observe := &editorCommitBarrier{db: pool, pid: make(chan uint32, 1)}
					var release sync.Once
					defer release.Do(func() { close(hold.release) })
					retireStore, writeStore := NewStore(hold, s.catalog), NewStore(observe, s.catalog)
					if first == "write" {
						retireStore, writeStore = NewStore(observe, s.catalog), NewStore(hold, s.catalog)
					}
					type result struct {
						r access.Receipt
						e error
					}
					retired, written := make(chan result, 1), make(chan result, 1)
					retire := func() {
						workers.Add(1)
						go func() {
							defer workers.Done()
							r, e := retireStore.ReviseTemplate(bounded, a, tr.ResourceID, prefix+"-retire", 1, definition, true)
							retired <- result{r, e}
						}()
					}
					write := func() {
						workers.Add(1)
						go func() {
							defer workers.Done()
							r, e := writeStore.PutMetadata(bounded, a, id, prefix+"-write", expected, content)
							written <- result{r, e}
						}()
					}
					if first == "retirement" {
						retire()
					} else {
						write()
					}
					select {
					case <-hold.ready:
					case <-bounded.Done():
						t.Fatal("first transaction did not reach commit")
					}
					blocker, e := hold.backendPID(bounded)
					if e != nil {
						t.Fatal(e)
					}
					if first == "retirement" {
						write()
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
					if rr.e != nil {
						t.Fatal("retirement", rr.e)
					}
					want := before
					want[3]++
					want[4]++
					want[5]++ // one template retirement event/receipt/outbox.
					if first == "retirement" {
						issue(wr.e, "TEMPLATE_RETIRED")
					} else {
						if wr.e != nil {
							t.Fatal("write", wr.e)
						}
						want[1]++
						want[3]++
						want[4]++
						want[5]++
						if action == "create" {
							want[0]++
							want[2]++
						}
						v, e := (roadEditor{s}).GetRevision(bounded, a, wr.r.ResourceID, 0)
						if e != nil || v.Revision != expected+1 || v.Template == nil || !bytes.Equal(v.Template.JSON(), definition.JSON()) {
							t.Fatal("write-first snapshot", e)
						}
					}
					if actual := editorEffectCounts(t, bounded, admin); actual != want {
						t.Fatalf("serialization effects: got %v want %v", actual, want)
					}
					for _, key := range []string{prefix + "-write", prefix + "-fresh"} {
						_, e = s.PutMetadata(bounded, a, id, key, expected, content)
						issue(e, "TEMPLATE_RETIRED")
					}
					if actual := editorEffectCounts(t, bounded, admin); actual != want {
						t.Fatal("retired replay/fresh effects")
					}
				})
			}
		}
	})
	if t.Failed() {
		return
	}
	t.Run("ImmutableSQLCrossDomainAndRollbackCancellation", func(t *testing.T) {
		for _, query := range []string{`UPDATE routing.metadata_template_revisions SET retired=false`, `DELETE FROM routing.metadata_template_revisions`, `UPDATE routing.metadata_templates SET current_revision=99`, `UPDATE routing.resource_authorities SET visibility='public',publication='published' WHERE id='` + template.ResourceID + `'`, `SELECT * FROM spatial.metadata_template_revisions`} {
			if _, e = pool.Exec(ctx, query); e == nil {
				t.Fatal("SQL bypass", query)
			}
		}
		for _, role := range []string{"spatial", "martin"} {
			conn, e := pgx.Connect(ctx, fixtureDSN(t, role))
			if e != nil {
				t.Fatal(e)
			}
			for _, table := range []string{"metadata_templates", "metadata_template_revisions"} {
				if _, e = conn.Exec(ctx, `SELECT * FROM routing.`+table); e == nil {
					conn.Close(ctx)
					t.Fatal("cross-domain template leak")
				}
			}
			conn.Close(ctx)
		}
		before := counts()
		exec(`CREATE FUNCTION routing.fixture_template_fail() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'owned template fault'; END $$; CREATE TRIGGER fixture_template_fail BEFORE INSERT ON routing.permission_events FOR EACH ROW EXECUTE FUNCTION routing.fixture_template_fail()`)
		_, e = s.CreateTemplate(ctx, a, "road-template-rollback-01", definition)
		exec(`DROP TRIGGER fixture_template_fail ON routing.permission_events; DROP FUNCTION routing.fixture_template_fail()`)
		if e == nil || counts() != before {
			t.Fatal("partial template rollback", e)
		}
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer lock.Rollback(ctx)
		if _, e = lock.Exec(ctx, `LOCK TABLE routing.metadata_templates IN ACCESS EXCLUSIVE MODE`); e != nil {
			t.Fatal(e)
		}
		short, stop := context.WithTimeout(ctx, 100*time.Millisecond)
		_, e = s.CreateTemplate(short, a, "road-template-cancelled-01", definition)
		stop()
		lock.Rollback(ctx)
		if e == nil || counts() != before {
			t.Fatal("cancel partial effects", e)
		}
		if _, e = s.CreateTemplate(ctx, a, "road-template-cancelled-01", definition); e != nil {
			t.Fatal("template recovery", e)
		}
		// The pinned pgxpool Release destroys a cancelled/busy connection via
		// puddle's asynchronous destructor. Reuse metadata's bounded release
		// oracle: recovery and zero effects above are immediate; every acquired
		// slot must still reach zero within one second, without Reset/Close.
		releasedAt := time.Now()
		initialAcquired := pool.Stat().AcquiredConns()
		for pool.Stat().AcquiredConns() != 0 && time.Since(releasedAt) < time.Second {
			time.Sleep(10 * time.Millisecond)
		}
		t.Logf("template cancellation release: initial_acquired=%d final_acquired=%d elapsed_ms=%d", initialAcquired, pool.Stat().AcquiredConns(), time.Since(releasedAt).Milliseconds())
		if pool.Stat().AcquiredConns() != 0 {
			t.Fatal("template lease leak")
		}
	})
	if t.Failed() {
		return
	}
	seed, _ := json.Marshal(map[string]any{"template": template.ResourceID, "record": pinned.ResourceID, "document": string(pinnedDoc.JSON()), "catalog": json.RawMessage(s.catalog.raw)})
	exec(`INSERT INTO routing.engineering_fixtures(id,source_kind,label,revision,geom,private_value) VALUES('00000000-0000-4000-8000-000000000162','synthetic','owned-template-restart',1,public.ST_GeomFromText('LINESTRING(77 12,77.001 12)',4326),$1::jsonb)`, string(seed))
}

func runRoadTemplateRecovery(t *testing.T, ctx context.Context, pool *pgxpool.Pool, a fixtureIdentity) {
	t.Helper()
	var raw []byte
	if e := pool.QueryRow(ctx, `SELECT private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000162'`).Scan(&raw); e != nil {
		t.Fatal(e)
	}
	var seed struct {
		Template, Record, Document string
		Catalog                    json.RawMessage
	}
	if json.Unmarshal(raw, &seed) != nil {
		t.Fatal("template seed")
	}
	var catalog CatalogDocument
	if json.Unmarshal(seed.Catalog, &catalog) != nil {
		t.Fatal("template catalog seed")
	}
	s := NewStore(pool, mustCatalog(t, catalog))
	v, e := (roadEditor{s}).GetRevision(ctx, a, seed.Record, 0)
	if e != nil || v.Template == nil || string(v.Document.JSON()) != seed.Document || !bytes.Equal(v.Template.JSON(), roadTemplate(t, roadTemplateV1).JSON()) || v.Revision != 4 || v.Lifecycle != "published" {
		t.Fatal("restart lost exact template/record", e)
	}
	old, e := (roadEditor{s}).GetRevision(ctx, a, seed.Record, 1)
	if e != nil || old.Template == nil || !bytes.Equal(old.Template.JSON(), v.Template.JSON()) {
		t.Fatal("restart changed history", e)
	}
	definition, e := s.ReadTemplate(ctx, a, seed.Template, 1)
	if e != nil || !bytes.Equal(definition.JSON(), v.Template.JSON()) {
		t.Fatal("restart definition", e)
	}
	d, e := metadata.DecodeRecord(strings.NewReader(seed.Document))
	if e != nil {
		t.Fatal(e)
	}
	_, e = s.PutMetadata(ctx, a, "", "road-template-restart-new-01", 0, d)
	var issue *metadata.Issue
	if !errors.As(e, &issue) || issue.Code != "TEMPLATE_RETIRED" {
		t.Fatal("restart retirement lost", e)
	}
}
