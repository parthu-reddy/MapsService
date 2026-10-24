//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"github.com/jackc/pgx/v5/pgxpool"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"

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
	call := func(method, path, body, key, tag, reason string, want int) []byte {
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
	var v map[string]any
	json.Unmarshal(call("GET", "sections/"+section, "", "", "", "", 200), &v)
	if len(v["items"].([]any)) != 1 {
		t.Fatal("list projection")
	}
	call("GET", "templates", "", "", "", "", 422)
	call("GET", "sections/"+section+"?after=%zz", "", "", "", "", 400)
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
	call("GET", "records/"+id, "", "", "", "", 200)
	call("POST", "records/"+id+"/publish", "{}", "road-editor-denied-pub", metadata.ETag(id, 1), "Review", 404)
	// Commit a B-owned record, then revoke its related road access. Replaying the
	// exact successful create must recheck the related authority before its receipt.
	replayBody := call("POST", "records", body, "road-editor-B-create-01", "", "", 200)
	var bReceipt access.Receipt
	json.Unmarshal(replayBody, &bReceipt)
	// Current road access is independent from record/section access.
	exec(`DELETE FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`, s.catalog.doc.Edges[0].RoadID, issuer, subject)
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
	var count int
	admin.QueryRow(ctx, `SELECT count(*) FROM routing.metadata_revisions WHERE record_id=$1`, id).Scan(&count)
	if count != 5 {
		t.Fatal("duplicate/rejected mutation persisted", count)
	}
	// Same graph name with a different trusted catalogue must fail in the adapter.
	stale := s
	copy := *s.catalog
	copy.hash = strings.Repeat("a", 64)
	stale.catalog = &copy
	h = MetadataHandler(stale, func(*http.Request) access.Identity { return a })
	call("POST", "records", body, "road-editor-stale-catalog", "", "", 409)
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
	principal = nil
	call("GET", "records/"+id, "", "", "", "", 404)
}

type editorRecovery struct {
	Versions map[int64]string

	ID        string
	Snapshot  metadata.Snapshot
	History   metadata.History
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
		for _, entry := range history.Items {
			snapshot, e := (roadEditor{s}).GetRevision(c, a, id, entry.Revision)
			if e != nil {
				t.Fatal(e)
			}
			item.Versions[entry.Revision] = string(snapshot.Document.JSON())
		}
		if e = admin.QueryRow(c, `SELECT (SELECT count(*) FROM routing.metadata_revisions WHERE record_id=$1),(SELECT count(*) FROM routing.permission_events WHERE resource_id=$1)`, id).Scan(&item.Revisions, &item.Events); e != nil {
			t.Fatal(e)
		}
		values = append(values, item)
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
		var revisions, events int
		if e = pool.QueryRow(c, `SELECT (SELECT count(*) FROM routing.metadata_revisions WHERE record_id=$1),(SELECT count(*) FROM routing.permission_events WHERE resource_id=$1)`, item.ID).Scan(&revisions, &events); e != nil || revisions != item.Revisions || events != item.Events {
			t.Fatal("duplicate metadata effects", e)
		}
	}
}
