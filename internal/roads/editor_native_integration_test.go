//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/jackc/pgx/v5/pgxpool"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
)

// Extends the existing selection HTTP inventory: transport and road authority
// differ from the spatial editor; generic JSON complexity tests remain shared.
func runRoadMetadataEditor(t *testing.T, ctx context.Context, admin *pgx.Conn, s Store, a, b fixtureIdentity, section string) {
	t.Helper()
	own, e := s.CreateSection(ctx, a, "road-authoring-owned-section", resolve(t, s.catalog, request(s.catalog, Span{bigEdge, 250000, 750000})))
	if e != nil {
		t.Fatal(e)
	}
	section = own.ResourceID
	principal := access.Identity(a)
	h := MetadataHandler(s, func(*http.Request) access.Identity { return principal })
	sendHTTP := func(t *testing.T, method, path, body, key, tag, reason string, want int) []byte {
		t.Helper()
		r := httptest.NewRequest(method, "/api/v1/road-metadata/"+path, strings.NewReader(body))
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("Idempotency-Key", key)
		r.Header.Set("If-Match", tag)
		r.Header.Set("X-Change-Reason", reason)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != want || w.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatalf("road metadata %s %s got %d %s wanted %d", method, path, w.Code, w.Body.String(), want)
		}
		return w.Body.Bytes()
	}
	call := func(method, path, body, key, tag, reason string, want int) []byte {
		t.Helper()
		return sendHTTP(t, method, path, body, key, tag, reason, want)
	}
	body := fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"exact":0.123456789012345678901,"null":null,"false":false,"zero":0,"ಕನ್ನಡ":"é"}}`, section)
	created := call("POST", "records", body, "road-editor-create-01", "", "", 200)
	var receipt access.Receipt
	json.Unmarshal(created, &receipt)
	id := receipt.ResourceID
	if !bytes.Equal(created, call("POST", "records", body, "road-editor-create-01", "", "", 200)) {
		t.Fatal("different retry")
	}
	call("POST", "records", strings.Replace(body, `"zero":0`, `"zero":1`, 1), "road-editor-create-01", "", "", 409)
	raw := call("GET", "records/"+id, "", "", "", "", 200)
	if !bytes.Contains(raw, []byte("0.123456789012345678901")) {
		t.Fatal("lost exact values")
	}
	checkSearch := func(actor access.Identity, query string, want bool) {
		t.Helper()
		found := false
		err := s.authority.PageWhere(ctx, actor, "", 1, "r.kind='metadata' AND r.id=$6", []any{id}, func(ctx context.Context, tx pgx.Tx, resources []access.Resource) error {
			for _, resource := range resources {
				raw, err := s.SearchNoteSummary(ctx, tx, actor, resource, query)
				if err != nil {
					return err
				}
				if raw != nil {
					var row struct{ ID, Kind, Label string }
					if json.Unmarshal(raw, &row) != nil || row.ID != id || row.Kind != "metadata" || row.Label != id || bytes.Contains(raw, []byte("0.123456")) {
						t.Fatal("road note search returned an invalid summary")
					}
					found = true
				}
			}
			return nil
		})
		if err != nil || found != want {
			t.Fatalf("road note search found=%t want=%t error=%v", found, want, err)
		}
	}
	checkSearch(a, "0.123456789012345678901", true)
	checkSearch(a, id, true)
	checkSearch(b, id, false)
	checkSearch(nil, id, false)
	bIssuer, bSubject, _, _ := b.Authority()
	if err := s.authority.Grant(ctx, a, id, 1, bIssuer, bSubject, []string{"read"}); err != nil {
		t.Fatal(err)
	}
	// The note grant alone cannot bypass the road section's current ACL.
	checkSearch(b, id, false)
	if err := s.authority.Revoke(ctx, a, id, 1, bIssuer, bSubject); err != nil {
		t.Fatal(err)
	}
	var v map[string]any
	json.Unmarshal(call("GET", "sections/"+section, "", "", "", "", 200), &v)
	if len(v["items"].([]any)) != 1 {
		t.Fatal("list projection")
	}
	t.Run("SingleTransactionSmallPoolConcurrentListsAndCancellation", func(t *testing.T) {
		// This distinct resource regression shares the existing owned subject and
		// immutable record. A nested checkout cannot succeed with MaxConns=1.
		for _, cap := range []int32{1, 2} {
			t.Run(fmt.Sprintf("pool_%d", cap), func(t *testing.T) {
				pc, err := pgxpool.ParseConfig(fixtureDSN(t, "routing"))
				if err != nil {
					t.Fatal(err)
				}
				pc.MaxConns = cap
				pool, err := pgxpool.NewWithConfig(ctx, pc)
				if err != nil {
					t.Fatal(err)
				}
				defer pool.Close()
				editor := roadEditor{NewStore(pool, s.catalog)}
				check := func(c context.Context) error {
					page, err := editor.ListRecords(c, a, section, "")
					if err != nil {
						return err
					}
					if len(page.Items) != 1 || page.Items[0].ID != id || page.Items[0].Revision != 1 || page.Items[0].Lifecycle != "draft" || page.NextAfter != "" {
						return fmt.Errorf("list differs from independent fixture receipt")
					}
					return nil
				}
				bounded, cancel := context.WithTimeout(ctx, 3*time.Second)
				defer cancel()
				if err = check(bounded); err != nil {
					t.Fatal("single list", err)
				}
				start, results := make(chan struct{}), make(chan error, 8)
				var workers sync.WaitGroup
				for i := 0; i < 8; i++ {
					workers.Add(1)
					go func() { defer workers.Done(); <-start; results <- check(bounded) }()
				}
				close(start)
				workers.Wait()
				close(results)
				for err := range results {
					if err != nil {
						t.Fatal("concurrent list", err)
					}
				}
				if pool.Stat().AcquiredConns() != 0 || pool.Stat().TotalConns() > cap {
					t.Fatal("pool connection leaked or cap exceeded")
				}
				// Force cancellation at acquisition without changing query timeouts.
				held := make([]*pgxpool.Conn, 0, cap)
				for i := int32(0); i < cap; i++ {
					conn, err := pool.Acquire(bounded)
					if err != nil {
						t.Fatal(err)
					}
					held = append(held, conn)
				}
				canceled, stop := context.WithCancel(ctx)
				stop()
				_, err = editor.ListRecords(canceled, a, section, "")
				for _, conn := range held {
					conn.Release()
				}
				if !errors.Is(err, access.ErrUnavailable) {
					t.Fatal("canceled acquisition", err)
				}
				if err = check(bounded); err != nil {
					t.Fatal("recovery after cancellation", err)
				}
			})
		}
	})
	call("GET", "sections/"+section+"?after=%zz", "", "", "", "", 400)
	call("GET", "sections/"+section+"?after=not-a-uuid", "", "", "", "", 400)
	call("PUT", "records/"+id, body, "road-editor-edit-01", "", "Correct", 428)
	call("POST", "records/"+id+"/publish", "{}", "road-editor-publish-01", metadata.ETag(id, 1), "", 400)
	// An editor with record and both subject grants still lacks publisher authority.
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	issuer, subject, _, _ := b.Authority()
	for _, resource := range []string{id, section, s.catalog.doc.Edges[0].RoadID} {
		exec(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES($1,$2,$3,ARRAY['read','edit','publish']) ON CONFLICT(resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions`, resource, issuer, subject)
	}
	defer func() {
		for _, resource := range []string{id, section, s.catalog.doc.Edges[0].RoadID} {
			exec(`DELETE FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`, resource, issuer, subject)
		}
	}()
	principal = b
	// Section/road read does not imply record read; hiding happens before LIMIT.
	exec(`DELETE FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`, id, issuer, subject)
	var hidden metadata.Page
	if json.Unmarshal(call("GET", "sections/"+section, "", "", "", "", 200), &hidden) != nil || len(hidden.Items) != 0 || hidden.NextAfter != "" {
		t.Fatal("hidden record disclosed by list")
	}
	exec(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES($1,$2,$3,ARRAY['read','edit','publish'])`, id, issuer, subject)
	var visible metadata.Page
	if json.Unmarshal(call("GET", "sections/"+section, "", "", "", "", 200), &visible) != nil || len(visible.Items) != 1 || visible.Items[0].ID != id {
		t.Fatal("granted list projection")
	}
	call("GET", "records/"+id, "", "", "", "", 200)
	call("POST", "records/"+id+"/publish", "{}", "road-editor-denied-pub", metadata.ETag(id, 1), "Review", 404)
	// Commit a B-owned record, then revoke its related road access. Replaying the
	// exact successful create must recheck the related authority before its receipt.
	replayBody := call("POST", "records", body, "road-editor-B-create-01", "", "", 200)
	var bReceipt access.Receipt
	json.Unmarshal(replayBody, &bReceipt)
	call("POST", "records/"+bReceipt.ResourceID+"/publish", `{"role":"publisher","publisher":true}`, "road-editor-own-forged", metadata.ETag(bReceipt.ResourceID, 1), "Review", 400)
	call("POST", "records/"+bReceipt.ResourceID+"/publish", "{}", "road-editor-own-denied", metadata.ETag(bReceipt.ResourceID, 1), "Review", 404)
	// Owning the record and holding subject grants do not grant publication.
	aIssuer, aSubject, _, _ := a.Authority()
	if e := s.authority.Grant(ctx, b, bReceipt.ResourceID, 1, aIssuer, aSubject, []string{"read", "publish"}); e != nil {
		t.Fatal(e)
	}
	principal = a
	call("POST", "records/"+bReceipt.ResourceID+"/publish", "{}", "road-editor-own-approved", metadata.ETag(bReceipt.ResourceID, 1), "Distinct approved publisher", 200)
	principal = b
	// Current road access is independent from record/section access.
	exec(`DELETE FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`, s.catalog.doc.Edges[0].RoadID, issuer, subject)
	call("GET", "sections/"+section, "", "", "", "", 404)
	call("GET", "records/"+id, "", "", "", "", 404)
	call("GET", "records/"+id+"/history", "", "", "", "", 404)
	call("POST", "records", body, "road-editor-B-create-01", "", "", 404)
	// An ordinary unknown key is refused independently too.

	call("POST", "records", body, "road-editor-denied-create", "", "", 404)
	principal = a
	call("POST", "records/"+id+"/publish", "{}", "road-editor-publish-01", metadata.ETag(id, 1), "Reviewed", 200)
	pub := call("GET", "public/"+id, "", "", "", "", 200)
	for _, key := range []string{`"author"`, `"reason"`, `"recorded_at"`} {
		if bytes.Contains(pub, []byte(key)) {
			t.Fatal("private public projection")
		}
	}
	changed := strings.Replace(body, `"zero":0`, `"replacement":true`, 1)
	call("PUT", "records/"+id, changed, "road-editor-edit-02", metadata.ETag(id, 2), "Correction", 200)
	call("GET", "public/"+id, "", "", "", "", 404)
	call("PUT", "records/"+id, body, "road-editor-stale-01", metadata.ETag(id, 2), "Stale", 412)
	old := call("GET", "records/"+id+"/1", "", "", "", "", 200)
	if !bytes.Contains(old, []byte(`\"zero\":0`)) {
		t.Fatal("rewritten history")
	}
	call("POST", "records/"+id+"/publish", "{}", "road-editor-publish-02", metadata.ETag(id, 3), "Reviewed", 200)
	call("POST", "records/"+id+"/withdraw", "{}", "road-editor-withdraw-01", metadata.ETag(id, 4), "Withdrawn", 200)
	call("POST", "records/"+id+"/withdraw", "{}", "road-editor-withdraw-01", metadata.ETag(id, 4), "Changed", 409)
	call("GET", "public/"+id, "", "", "", "", 404)
	history := call("GET", "records/"+id+"/history", "", "", "", "", 200)
	if !bytes.Contains(history, []byte("Correction")) {
		t.Fatal("missing immutable reason")
	}
	call("GET", "records/"+id+"/history?before=not-a-number", "", "", "", "", 400)
	call("GET", "records/"+id+"/history?before=-1", "", "", "", "", 400)
	var count int
	admin.QueryRow(ctx, `SELECT count(*) FROM routing.metadata_revisions WHERE record_id=$1`, id).Scan(&count)
	if count != 5 {
		t.Fatal("duplicate/rejected mutation persisted", count)
	}
	t.Run("BoundedRecordAndHistoryPagination", func(t *testing.T) {
		call := func(method, path, body, key, tag, reason string, want int) []byte {
			t.Helper()
			return sendHTTP(t, method, path, body, key, tag, reason, want)
		}
		exec := func(sql string, args ...any) {
			t.Helper()
			if _, err := admin.Exec(ctx, sql, args...); err != nil {
				t.Fatal(err)
			}
		}
		// Independent subject keeps the original five-revision and one-record
		// assertions intact. Receipt IDs supply the expected UUID ordering.
		own, err := s.CreateSection(ctx, a, "road-pagination-section", resolve(t, s.catalog, request(s.catalog, Span{bigEdge, 250000, 750000})))
		if err != nil {
			t.Fatal(err)
		}
		doc := strings.Replace(body, section, own.ResourceID, 1)
		ids := []string{}
		list := func(after string, expected []string, next string) {
			t.Helper()
			var page metadata.Page
			if err := json.Unmarshal(call("GET", "sections/"+own.ResourceID+"?after="+after, "", "", "", "", 200), &page); err != nil {
				t.Fatal(err)
			}
			if len(page.Items) != len(expected) || page.NextAfter != next {
				t.Fatalf("list boundary: got %d rows/cursor %q; want %d/%q", len(page.Items), page.NextAfter, len(expected), next)
			}
			for i, item := range page.Items {
				if item.ID != expected[i] || item.Revision != 1 || item.Lifecycle != "draft" {
					t.Fatal("list differs from independent receipt order", i, item)
				}
			}
		}
		for i := 1; i <= 42; i++ {
			var receipt access.Receipt
			if err := json.Unmarshal(call("POST", "records", doc, fmt.Sprintf("road-page-create-%02d", i), "", "", 200), &receipt); err != nil || receipt.ResourceID == "" {
				t.Fatal("pagination create", err)
			}
			ids = append(ids, receipt.ResourceID)
			sort.Strings(ids)
			if i == 19 || i == 20 {
				list("", ids, "")
			}
			if i == 21 {
				list("", ids[:20], ids[19])
				list(ids[19], ids[20:], "")
				list(ids[20], nil, "")
			}
		}
		list("", ids[:20], ids[19])
		list(ids[19], ids[20:40], ids[39])
		list(ids[39], ids[40:], "")
		list(ids[41], nil, "")
		// B sees only the last 21 sorted records. All 21 hidden rows precede
		// them, so filtering after LIMIT cannot satisfy these assertions.
		grant := func(id string, enabled bool) {
			t.Helper()
			if enabled {
				exec(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES($1,$2,$3,ARRAY['read']) ON CONFLICT(resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions`, id, issuer, subject)
			} else {
				exec(`DELETE FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`, id, issuer, subject)
			}
		}
		road := s.catalog.doc.Edges[0].RoadID
		grant(own.ResourceID, true)
		grant(road, true)
		defer func() {
			principal = a
			grant(own.ResourceID, false)
			grant(road, false) // B's prior road grant was revoked above.
			for _, id := range ids[21:] {
				grant(id, false)
			}
		}()
		for _, id := range ids[21:] {
			grant(id, true)
		}
		principal = b
		list("", ids[21:41], ids[40])
		list(ids[40], ids[41:], "")
		grant(ids[41], false)
		list(ids[40], nil, "")
		list("", ids[21:41], "") // Exactly 20 currently visible rows.
		grant(ids[41], true)
		grant(own.ResourceID, false)
		call("GET", "sections/"+own.ResourceID+"?after="+ids[40], "", "", "", "", 404)
		grant(own.ResourceID, true)
		grant(road, false)
		call("GET", "sections/"+own.ResourceID+"?after="+ids[40], "", "", "", "", 404)
		grant(road, true)
		principal = a
		// Cross the history limit with real immutable replacements and reasons.
		record := ids[41]
		checkHistory := func(before int64, first, last int64, next int64) {
			t.Helper()
			var page metadata.History
			if err := json.Unmarshal(call("GET", fmt.Sprintf("records/%s/history?before=%d", record, before), "", "", "", "", 200), &page); err != nil {
				t.Fatal(err)
			}
			want := int(first - last + 1)
			if len(page.Items) != want || page.NextBefore != next {
				t.Fatalf("history boundary: got %d rows/%d; want %d/%d", len(page.Items), page.NextBefore, want, next)
			}
			for i, item := range page.Items {
				rev := first - int64(i)
				reason := ""
				if rev > 1 {
					reason = fmt.Sprintf("Page revision %d", rev)
				}
				if item.Revision != rev || item.Lifecycle != "draft" || item.Reason != reason {
					t.Fatal("history order/reason changed", item)
				}
				if _, err := time.Parse(time.RFC3339Nano, item.RecordedAt); err != nil {
					t.Fatal("history clock", err)
				}
			}
		}
		for rev := int64(2); rev <= 21; rev++ {
			call("PUT", "records/"+record, doc, fmt.Sprintf("road-page-revision-%02d", rev), metadata.ETag(record, rev-1), fmt.Sprintf("Page revision %d", rev), 200)
			if rev == 19 || rev == 20 {
				checkHistory(0, rev, 1, 0)
			}
		}
		checkHistory(0, 21, 2, 2)
		checkHistory(2, 1, 1, 0)
		checkHistory(1, 0, 1, 0)
		checkHistory(100, 21, 2, 2)
		for _, rev := range []int64{1, 21} {
			v := call("GET", fmt.Sprintf("records/%s/%d", record, rev), "", "", "", "", 200)
			if !bytes.Contains(v, []byte("0.123456789012345678901")) {
				t.Fatal("history precision lost")
			}
		}
		principal = b
		checkHistory(0, 21, 2, 2)
		for _, resource := range []string{record, own.ResourceID, road} {
			grant(resource, false)
			call("GET", "records/"+record+"/history?before=2", "", "", "", "", 404)
			grant(resource, true)
		}
		checkHistory(2, 1, 1, 0)
		principal = a
		stale := s
		copy := *s.catalog
		copy.hash = strings.Repeat("a", 64)
		stale.catalog = &copy
		h = MetadataHandler(stale, func(*http.Request) access.Identity { return principal })
		call("GET", "sections/"+own.ResourceID+"?after="+ids[40], "", "", "", "", 409)
		call("GET", "records/"+record+"/history?before=2", "", "", "", "", 409)
		h = MetadataHandler(s, func(*http.Request) access.Identity { return principal })
		current, err := s.ReadSection(ctx, a, own.ResourceID, 1)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = s.ReviseSection(ctx, a, own.ResourceID, "road-page-new-section", 1, current.Selection); err != nil {
			t.Fatal(err)
		}
		list(ids[40], nil, "")
		call("GET", "records/"+record+"/history?before=2", "", "", "", "", 412)
	})
	// Same graph name with a different trusted catalogue must fail in the adapter.
	stale := s
	copy := *s.catalog
	copy.hash = strings.Repeat("a", 64)
	stale.catalog = &copy
	h = MetadataHandler(stale, func(*http.Request) access.Identity { return a })
	call("POST", "records", body, "road-editor-stale-catalog", "", "", 409)
	call("GET", "sections/"+section, "", "", "", "", 409)
	h = MetadataHandler(s, func(*http.Request) access.Identity { return principal })
	// A revised section cannot receive another write pinned to revision 1.
	current, e := s.ReadSection(ctx, a, section, 1)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = s.ReviseSection(ctx, a, section, "road-editor-new-section", 1, current.Selection); e != nil {
		t.Fatal(e)
	}
	call("POST", "records", body, "road-editor-stale-section", "", "", 412)
	var revised metadata.Page
	if json.Unmarshal(call("GET", "sections/"+section, "", "", "", "", 200), &revised) != nil || len(revised.Items) != 0 {
		t.Fatal("list projected old section revision")
	}
	t.Run("CurrentSectionMutationAndRevokeBarriers", func(t *testing.T) {
		runEditorMutationBarriers(t, ctx, admin)
	})
	t.Run("RoutingTemplateHTTP", func(t *testing.T) {
		runRoadTemplateHTTP(t, ctx, admin, s, a, b, &principal, func(method, path, body, key, tag, reason string, want int) []byte {
			return sendHTTP(t, method, path, body, key, tag, reason, want)
		})
	})
	principal = nil
	call("GET", "records/"+id, "", "", "", "", 404)
}

type editorRecovery struct {
	Versions map[int64]string

	ID        string
	Snapshot  metadata.Snapshot
	History   metadata.History
	Pages     []metadata.History
	Revisions int
	Events    int
	Catalog   CatalogDocument
	JSON      string
}

func captureRoadEditor(t *testing.T, c context.Context, admin *pgx.Conn, s Store, a fixtureIdentity, dir string) {
	t.Helper()
	rows, e := admin.Query(c, `SELECT DISTINCT v.record_id::text FROM routing.metadata_revisions v JOIN routing.road_section_revisions b ON (b.section_id,b.revision)=(v.section_id,v.section_revision) WHERE b.graph_release=$1`, s.catalog.doc.Graph)
	if e != nil {
		t.Fatal(e)
	}
	ids := []string{}
	for rows.Next() {
		var id string
		if e = rows.Scan(&id); e != nil {
			t.Fatal(e)
		}
		ids = append(ids, id)
	}
	e = rows.Err()
	rows.Close()
	if e != nil {
		t.Fatal(e)
	}
	if os.Getenv("MAPS_ROAD_SELECTION_CLOSED") == "owned" {
		// Preserve the real rendered-extra-record gate before creating a
		// native transfer result; imports cannot manufacture a browser pass.
		if len(ids) < 3 {
			t.Fatal("no extra rendered metadata before transfer")
		}
		sourceKey := "browser-large-edge-" + s.catalog.Hash()[:16]
		exported, e := s.ExportMetadata(c, a, ids[0], sourceKey)
		if e != nil {
			t.Fatal(e)
		}
		if !bytes.Contains(exported.JSON(), []byte(`"edge_id":"18446744073709551614"`)) || !bytes.Contains(exported.JSON(), []byte(s.catalog.doc.Graph)) {
			t.Fatal("large edge ID/context lost on export")
		}
		imported, e := s.ImportMetadata(c, a, bytes.NewReader(exported.JSON()))
		if e != nil {
			t.Fatal(e)
		}
		retried, e := s.ImportMetadata(c, a, bytes.NewReader(exported.JSON()))
		if e != nil || retried != imported {
			t.Fatal("large edge transfer replay", e)
		}
		again, e := s.ExportMetadata(c, a, imported.ResourceID, sourceKey)
		if e != nil || !bytes.Equal(exported.JSON(), again.JSON()) {
			t.Fatal("binding transfer not byte exact", e)
		}
		ids = append(ids, imported.ResourceID)
		if e := os.WriteFile(filepath.Join(dir, "large-edge-binding-transfer.json"), exported.JSON(), 0600); e != nil {
			t.Fatal(e)
		}
	}
	values := []editorRecovery{}
	for _, id := range ids {
		v, e := (roadEditor{s}).GetRevision(c, a, id, 0)
		if e != nil {
			t.Fatal(e)
		}
		history, e := (roadEditor{s}).History(c, a, id, 0, 20)
		if e != nil {
			t.Fatal(e)
		}
		item := editorRecovery{ID: id, Snapshot: v, History: history, Catalog: s.catalog.doc, JSON: string(v.Document.JSON()), Versions: map[int64]string{}}
		// Keep the original first-page oracle and additionally walk every cursor.
		// The independently known head/count prevents a truncated capture from
		// becoming its own successful restart expectation.
		remaining := v.Revision
		for page := history; ; {
			want := min(int64(20), remaining)
			if int64(len(page.Items)) != want || want < 1 {
				t.Fatal("incomplete captured history page")
			}
			item.Pages = append(item.Pages, page)
			for _, entry := range page.Items {
				if entry.Revision != remaining {
					t.Fatal("captured history order/gap", entry.Revision, remaining)
				}
				snapshot, e := (roadEditor{s}).GetRevision(c, a, id, entry.Revision)
				if e != nil {
					t.Fatal(e)
				}
				item.Versions[entry.Revision] = string(snapshot.Document.JSON())
				remaining--
			}
			if remaining == 0 {
				if page.NextBefore != 0 {
					t.Fatal("captured terminal history cursor")
				}
				break
			}
			if page.NextBefore != remaining+1 {
				t.Fatal("captured history continuation skipped or repeated a revision")
			}
			page, e = (roadEditor{s}).History(c, a, id, page.NextBefore, 20)
			if e != nil {
				t.Fatal(e)
			}
		}
		if e = admin.QueryRow(c, `SELECT (SELECT count(*) FROM routing.metadata_revisions WHERE record_id=$1),(SELECT count(*) FROM routing.permission_events WHERE resource_id=$1)`, id).Scan(&item.Revisions, &item.Events); e != nil {
			t.Fatal(e)
		}
		if len(item.Versions) != item.Revisions || int64(item.Revisions) != v.Revision {
			t.Fatal("captured history disagrees with independent SQL count")
		}
		values = append(values, item)
	}
	beforeRaw, beforeErr := os.ReadFile(filepath.Join(dir, "fixture-before-metadata.json"))
	if beforeErr != nil {
		t.Fatal("pre-browser metadata inventory unavailable", beforeErr)
	}
	var beforeIDs []string
	if json.Unmarshal(beforeRaw, &beforeIDs) != nil {
		t.Fatal("pre-browser metadata inventory invalid")
	}
	beforeSet := map[string]bool{}
	for _, id := range beforeIDs {
		beforeSet[id] = true
	}
	fresh := 0
	for _, value := range values {
		if !beforeSet[value.ID] {
			fresh++
		}
	}
	if fresh == 0 {
		t.Fatal("no actual browser-created metadata beyond native fixtures")
	}
	raw, _ := json.Marshal(values)
	if len(values) < 3 {
		t.Fatal("no browser-created metadata")
	}
	if e = os.WriteFile(filepath.Join(dir, "browser-metadata.json"), raw, 0600); e != nil {
		t.Fatal(e)
	}
}
func recoverRoadEditor(t *testing.T, c context.Context, pool *pgxpool.Pool, a fixtureIdentity, dir string) {
	t.Helper()
	raw, e := os.ReadFile(filepath.Join(dir, "browser-metadata.json"))
	if e != nil {
		t.Fatal(e)
	}
	var values []editorRecovery
	if json.Unmarshal(raw, &values) != nil || len(values) < 3 {
		t.Fatal("metadata recovery inventory")
	}
	pages, versions, multipage := 0, 0, 0
	for _, item := range values {
		s := NewStore(pool, mustCatalog(t, item.Catalog))
		v, e := (roadEditor{s}).GetRevision(c, a, item.ID, 0)
		if e != nil || string(v.Document.JSON()) != item.JSON || v.Revision != item.Snapshot.Revision || v.Lifecycle != item.Snapshot.Lifecycle || v.Reason != item.Snapshot.Reason || v.RecordedAt != item.Snapshot.RecordedAt || v.AuthorSubject != item.Snapshot.AuthorSubject {
			t.Fatal("metadata changed after actual restart", e)
		}
		for rev, expected := range item.Versions {
			historical, e := (roadEditor{s}).GetRevision(c, a, item.ID, rev)
			if e != nil || string(historical.Document.JSON()) != expected {
				t.Fatal("historical raw metadata changed after restart", e)
			}
		}
		h, e := (roadEditor{s}).History(c, a, item.ID, 0, 20)
		actual, _ := json.Marshal(h)
		expected, _ := json.Marshal(item.History)
		if e != nil || !bytes.Equal(actual, expected) {
			t.Fatal("history changed after restart", e)
		}
		if len(item.Pages) == 0 || len(item.Versions) != item.Revisions || item.Versions[1] == "" {
			t.Fatal("incomplete restart history oracle")
		}
		principal := access.Identity(a)
		handler := MetadataHandler(s, func(*http.Request) access.Identity { return principal })
		get := func(suffix string, want int) []byte {
			t.Helper()
			req := httptest.NewRequest("GET", "/api/v1/road-metadata/records/"+item.ID+suffix, nil).WithContext(c)
			w := httptest.NewRecorder()
			handler.ServeHTTP(w, req)
			if w.Code != want || w.Header().Get("Cache-Control") != "private, no-store" || w.Header().Get("X-Content-Type-Options") != "nosniff" {
				t.Fatal("restart history HTTP status/privacy", want, w.Code)
			}
			return w.Body.Bytes()
		}
		before := int64(0)
		for _, page := range item.Pages {
			var got metadata.History
			if json.Unmarshal(get(fmt.Sprintf("/history?before=%d", before), 200), &got) != nil {
				t.Fatal("invalid restart history response")
			}
			actual, _ := json.Marshal(got)
			expected, _ := json.Marshal(page)
			if !bytes.Equal(actual, expected) {
				t.Fatal("history continuation changed after restart", before)
			}
			before = page.NextBefore
			pages++
		}
		var tail metadata.History
		if json.Unmarshal(get("/history?before=1", 200), &tail) != nil || len(tail.Items) != 0 || tail.NextBefore != 0 {
			t.Fatal("restart terminal history page")
		}
		var oldest struct {
			Document string `json:"document_json"`
			Revision int64  `json:"revision"`
		}
		if json.Unmarshal(get("/1", 200), &oldest) != nil || oldest.Revision != 1 || oldest.Document != item.Versions[1] {
			t.Fatal("oldest HTTP snapshot changed after restart")
		}
		if len(item.Pages) > 1 {
			multipage++
			// A fresh reader receives only this record's current read grants.
			// Revoke each related grant independently after restart and require
			// both the retained cursor and the oldest snapshot to deny access.
			admin, err := pgx.Connect(c, fixtureDSN(t, "operator"))
			if err != nil {
				t.Fatal("restart authority fixture connection")
			}
			defer admin.Close(context.Background())
			reader := fixtureIdentity{"history-restart-" + item.ID, time.Now().Add(time.Hour)}
			issuer, subject, _, _ := reader.Authority()
			exec := func(sql string, args ...any) {
				t.Helper()
				if _, err := admin.Exec(c, sql, args...); err != nil {
					t.Fatal("restart authority fixture statement")
				}
			}
			exec(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'editor',true)`, issuer, subject)
			var road string
			section := v.Document.Subject().ID
			if err := pool.QueryRow(c, `SELECT road_id::text FROM routing.road_sections WHERE id=$1`, section).Scan(&road); err != nil {
				t.Fatal("restart authority road lookup")
			}
			resources := []string{item.ID, section, road}
			grant := func(id string) {
				exec(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES($1,$2,$3,ARRAY['read'])`, id, issuer, subject)
			}
			for _, id := range resources {
				grant(id)
			}
			principal = reader
			cursor := fmt.Sprintf("/history?before=%d", item.Pages[0].NextBefore)
			get(cursor, 200)
			get("/1", 200)
			for _, id := range resources {
				exec(`DELETE FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`, id, issuer, subject)
				get(cursor, 404)
				get("/1", 404)
				grant(id)
				get(cursor, 200)
			}
			exec(`DELETE FROM routing.resource_grants WHERE issuer=$1 AND subject=$2`, issuer, subject)
			exec(`DELETE FROM routing.actor_authorities WHERE issuer=$1 AND subject=$2`, issuer, subject)
			principal = a
		}
		var revisions, events int
		if e = pool.QueryRow(c, `SELECT (SELECT count(*) FROM routing.metadata_revisions WHERE record_id=$1),(SELECT count(*) FROM routing.permission_events WHERE resource_id=$1)`, item.ID).Scan(&revisions, &events); e != nil || revisions != item.Revisions || events != item.Events {
			t.Fatal("duplicate metadata effects", e)
		}
		versions += len(item.Versions)
	}
	t.Logf("complete metadata restart recovery: records=%d revisions=%d pages=%d multipage=%d", len(values), versions, pages, multipage)
}

// Shares the owning HTTP harness; a separate section keeps existing list counts
// and authority fixtures independent from template record creation.
func runRoadTemplateHTTP(t *testing.T, ctx context.Context, admin *pgx.Conn, s Store, a, b fixtureIdentity, principal *access.Identity, call func(string, string, string, string, string, string, int) []byte) {
	t.Helper()
	previous := *principal
	a = fixtureIdentity{"road-template-http-owner", time.Now().Add(time.Hour)}
	issuerA, subjectA, _, _ := a.Authority()
	if _, e := admin.Exec(ctx, `INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES($1,$2,'editor',true)`, issuerA, subjectA); e != nil {
		t.Fatal(e)
	}
	if _, e := admin.Exec(ctx, `INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES($1,$2,$3,ARRAY['read','edit'])`, s.catalog.doc.Edges[0].RoadID, issuerA, subjectA); e != nil {
		t.Fatal(e)
	}
	*principal = a
	defer func() { *principal = previous }()
	own, err := s.CreateSection(ctx, a, "road-template-http-section", resolve(t, s.catalog, request(s.catalog, Span{bigEdge, 250000, 750000})))
	if err != nil {
		t.Fatal(err)
	}
	decodeReceipt := func(raw []byte) access.Receipt {
		t.Helper()
		var v access.Receipt
		if json.Unmarshal(raw, &v) != nil || !uuid.MatchString(v.ResourceID) {
			t.Fatal("invalid HTTP receipt")
		}
		return v
	}
	schema := `{"additional_fields":true,"fields":{"distance":{"required":true,"type":"number","unit":"m"}},"name":"Road measurement","schema_version":1}`
	call("GET", "templates?after=not-a-uuid", "", "", "", "", 400)
	call("GET", "templates/not-a-uuid/1", "", "", "", "", 400)
	call("POST", "templates", schema, "", "", "", 400)
	raw := call("POST", "templates", schema, "road-template-http-create", "", "", 200)
	tr := decodeReceipt(raw)
	if !bytes.Equal(raw, call("POST", "templates", schema, "road-template-http-create", "", "", 200)) {
		t.Fatal("template retry changed")
	}
	read := func(rev int64, expected string) {
		t.Helper()
		var v struct {
			ID       string `json:"id"`
			Revision int64  `json:"revision"`
			Document string `json:"document_json"`
			ETag     string `json:"etag"`
		}
		if json.Unmarshal(call("GET", fmt.Sprintf("templates/%s/%d", tr.ResourceID, rev), "", "", "", "", 200), &v) != nil || v.ID != tr.ResourceID || v.Revision != rev || v.ETag != metadata.ETag(tr.ResourceID, rev) || v.Document != expected {
			t.Fatal("template wire pin changed")
		}
	}
	read(1, schema)
	var page metadata.Page
	if json.Unmarshal(call("GET", "templates", "", "", "", "", 200), &page) != nil {
		t.Fatal("template page")
	}
	found := false
	for _, item := range page.Items {
		if item.ID == tr.ResourceID && item.Revision == 1 {
			found = true
		}
	}
	if !found {
		t.Fatal("owned template missing")
	}
	call("PUT", "templates/"+tr.ResourceID, schema, "road-template-http-missing", "", "", 428)
	call("PUT", "templates/"+tr.ResourceID, schema, "road-template-http-stale", metadata.ETag(tr.ResourceID, 9), "", 412)
	call("PUT", "templates/"+tr.ResourceID, `{}`, "road-template-http-invalid", metadata.ETag(tr.ResourceID, 1), "", 400)
	doc := fmt.Sprintf(`{"attributes":{"distance":0.123456789012345678901},"schema_version":1,"subject_id":%q,"subject_kind":"road_section","subject_revision":"1","template":{"id":%q,"revision":1}}`, own.ResourceID, tr.ResourceID)
	rec := decodeReceipt(call("POST", "records", doc, "road-template-http-record", "", "", 200))
	call("PUT", "records/"+rec.ResourceID, strings.Replace(doc, `0.123456789012345678901`, `"wrong"`, 1), "road-template-http-mismatch", metadata.ETag(rec.ResourceID, 1), "Check", 422)
	next := strings.Replace(schema, `"unit":"m"`, `"unit":"cm"`, 1)
	call("PUT", "templates/"+tr.ResourceID, next, "road-template-http-revise", metadata.ETag(tr.ResourceID, 1), "", 200)
	read(1, schema)
	read(2, next)
	// Historic definitions are returned exactly, including their original units.
	var snap struct {
		Document string `json:"document_json"`
		Template string `json:"template_json"`
	}
	if json.Unmarshal(call("GET", "records/"+rec.ResourceID, "", "", "", "", 200), &snap) != nil || snap.Document != doc || snap.Template != schema {
		t.Fatal("record reinterpreted after template edit")
	}
	issuer, subject, _, _ := b.Authority()
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	*principal = b
	call("GET", "templates/"+tr.ResourceID+"/1", "", "", "", "", 404)
	call("PUT", "templates/"+tr.ResourceID, next, "road-template-http-denied", metadata.ETag(tr.ResourceID, 2), "", 404)
	exec(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES($1,$2,$3,ARRAY['read'])`, tr.ResourceID, issuer, subject)
	read(1, schema)
	call("PUT", "templates/"+tr.ResourceID, next, "road-template-http-readonly", metadata.ETag(tr.ResourceID, 2), "", 404)
	exec(`DELETE FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`, tr.ResourceID, issuer, subject)
	call("GET", "templates/"+tr.ResourceID+"/1", "", "", "", "", 404)
	*principal = a
	call("POST", "templates/"+tr.ResourceID+"/retire", next, "road-template-http-retire", metadata.ETag(tr.ResourceID, 2), "", 200)
	read(1, schema)
	read(3, next)
	call("POST", "records", doc, "road-template-http-retired", "", "", 422)
	call("POST", "records", doc, "road-template-http-record", "", "", 422) // guard before receipt replay
	if json.Unmarshal(call("GET", "records/"+rec.ResourceID+"/1", "", "", "", "", 200), &snap) != nil || snap.Document != doc || snap.Template != schema {
		t.Fatal("retirement changed saved meaning")
	}
	*principal = nil
	call("GET", "templates", "", "", "", "", 401)
	call("GET", "templates/"+tr.ResourceID+"/1", "", "", "", "", 404)
}
