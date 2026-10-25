//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
)

func runSelectionHTTP(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, a, b fixtureIdentity, c *Catalog) {
	t.Run("SelectionHTTPAuthorityPinsExactScopeAndStrictWire", func(t *testing.T) {
		s := NewStore(pool, c)
		principal := access.Identity(a)
		h := Handler(s, func(*http.Request) access.Identity { return principal })
		call := func(method, path, body, key string, want int) []byte {
			t.Helper()
			r := httptest.NewRequest(method, "/api/v1/roads/"+path, strings.NewReader(body))
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("Idempotency-Key", key)
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if w.Code != want || w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatalf("%s %s got %d %s", method, path, w.Code, w.Body.String())
			}
			return w.Body.Bytes()
		}
		raw := call("GET", "catalog", "", "", 200)
		if !bytes.Contains(raw, []byte(c.doc.Edges[0].RoadID)) {
			t.Fatal("road absent")
		}
		call("GET", "catalog?actor=B", "", "", 400)
		call("GET", "catalog?after=%zz", "", "", 400)
		call("GET", "catalog/"+c.doc.Edges[0].RoadID, "", "", 200)
		req := request(c, Span{bigEdge, 250000, 750000})
		v := selectionInput{c.doc.Graph, c.doc.Profile, c.Hash(), req}
		body, _ := json.Marshal(v)
		preview := call("POST", "preview", string(body), "", 200)
		var result struct {
			Document string `json:"document_json"`
		}
		json.Unmarshal(preview, &result)
		if !strings.Contains(result.Document, bigEdge) || !strings.Contains(result.Document, `"from_ppm":250000`) {
			t.Fatal("scope/precision")
		}
		key := "selection-http-save-0001"
		created := call("POST", "sections", string(body), key, 200)
		again := call("POST", "sections", string(body), key, 200)
		if !bytes.Equal(created, again) {
			t.Fatal("retry differs")
		}
		var receipt access.Receipt
		json.Unmarshal(created, &receipt)
		saved := call("GET", "sections/"+receipt.ResourceID, "", "", 200)
		if !bytes.Contains(saved, []byte(receipt.ResourceID)) {
			t.Fatal("missing saved")
		}
		runSectionInspection(t, ctx, admin, pool, a, b, c, receipt.ResourceID)
		runRoadMetadataEditor(t, ctx, admin, s, a, b, receipt.ResourceID)
		bad := strings.Replace(string(body), `"anchors":[[`, `"anchors":[[0,0,`, 1)
		call("POST", "preview", bad, "", 400)
		call("POST", "preview", strings.Replace(string(body), `"scope":"interval"`, `"scope":"point","scope":"interval"`, 1), "", 400)
		call("POST", "preview", string(body)+" {}", "", 400)
		call("POST", "preview", strings.Replace(string(body), `"confidence_permille":1000`, `"confidence_permille":1000,"actor":"B"`, 1), "", 400)
		v.Graph = "stale-graph"
		changed, _ := json.Marshal(v)
		call("POST", "sections", string(changed), key, 409)
		principal = b
		call("GET", "sections/"+receipt.ResourceID, "", "", 404)
		call("POST", "preview", string(body), "", 404)
		principal = nil
		call("GET", "catalog", "", "", 401)
	})
	// Complete the exact native-owner inventory before the browser fixture adds
	// independently authored templates under its existing fixed principal.
	t.Run("RoutingTemplatesOwnershipAdmissionAndRecovery", func(t *testing.T) {
		runRoadTemplates(t, ctx, admin, pool, NewStore(pool, c), a, b)
	})
	if os.Getenv("MAPS_ROAD_SELECTION_HOLD") != "owned" {
		return
	}
	t.Run("RenderedNativeRoadSelectionFixture", func(t *testing.T) {
		// Use the exact native catalogue previously persisted by the bridge test.
		var raw []byte
		if e := admin.QueryRow(ctx, `SELECT private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000123'`).Scan(&raw); e != nil {
			t.Fatal(e)
		}
		var seed struct{ Catalog CatalogDocument }
		if json.Unmarshal(raw, &seed) != nil {
			t.Fatal("seed")
		}
		native := mustCatalog(t, seed.Catalog)
		store := NewStore(pool, native)
		roadHandler := Handler(store, func(*http.Request) access.Identity { return a })
		metadataHandler := MetadataHandler(store, func(*http.Request) access.Identity { return a })
		seedSectionMetadata(t, ctx, store, a)
		inspector, err := inspection.Handler(bytes.Repeat([]byte{63}, 32), func(*http.Request) access.Identity { return a }, map[string]inspection.Reader{"road-sections": store.SectionReader()})
		if err != nil {
			t.Fatal(err)
		}
		h := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if strings.HasPrefix(r.URL.Path, "/api/v1/road-metadata/") {
				metadataHandler.ServeHTTP(w, r)
			} else if strings.HasPrefix(r.URL.Path, "/api/v1/inspection/") {
				inspector.ServeHTTP(w, r)
			} else {
				roadHandler.ServeHTTP(w, r)
			}
		})
		server := &http.Server{Addr: ":8080", ReadHeaderTimeout: 2 * time.Second, ReadTimeout: 5 * time.Second, WriteTimeout: 8 * time.Second, MaxHeaderBytes: 8192}
		server.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path == "/fixture-status" {
				w.WriteHeader(200)
				return
			}
			h.ServeHTTP(w, r)
		})
		done := make(chan error, 1)
		go func() { done <- server.ListenAndServe() }()
		defer server.Close()
		dir := os.Getenv("MAPS_ROAD_SELECTION_RESULTS")
		if dir == "" {
			t.Fatal("result path")
		}
		deadline := time.NewTimer(1100 * time.Second)
		defer deadline.Stop()
		ticker := time.NewTicker(100 * time.Millisecond)
		defer ticker.Stop()
		for {
			select {
			case e := <-done:
				t.Fatal(e)
			case <-deadline.C:
				t.Fatal("bounded browser fixture timeout")
			case <-ticker.C:
				if _, e := os.Stat(filepath.Join(dir, "browser.done")); e == nil {
					goto finished
				}
			}
		}
	finished:
		// Browser-created rows are inspected independently after the journey; no row
		// injection is used to create selections for the rendered test.
		rows, e := admin.Query(context.Background(), `SELECT v.section_id::text,v.canonical_document FROM routing.road_section_revisions v WHERE v.graph_release=$1 AND v.section_id NOT IN (SELECT section_id FROM routing.metadata_revisions WHERE convert_from(canonical_document,'UTF8')::jsonb->'sources' @> '["independent-map-source-0"]'::jsonb) AND v.section_id NOT IN (SELECT (private_value->>'section')::uuid FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000123')`, native.doc.Graph)
		if e != nil {
			t.Fatal(e)
		}
		defer rows.Close()
		docs := []map[string]string{}
		for rows.Next() {
			var b []byte
			var id string
			if e = rows.Scan(&id, &b); e != nil {
				t.Fatal(e)
			}
			page, err := store.EnrichSection(ctx, a, id, 1, time.Now().UTC(), "")
			if err != nil || len(page.Items) != 2 {
				t.Fatal("browser selection inspection", id, err, page)
			}
			page.At = ""
			exact, _ := json.Marshal(page)
			docs = append(docs, map[string]string{"id": id, "document_json": string(b), "inspection_json": string(exact)})
		}
		if rows.Err() != nil || len(docs) == 0 {
			t.Fatal("no rendered durable writes")
		}
		captureRoadEditor(t, ctx, admin, store, a, dir)
		payload, _ := json.Marshal(docs)
		if e = os.WriteFile(filepath.Join(dir, "browser-saved-documents.json"), payload, 0600); e != nil {
			t.Fatal(e)
		}
	})
}

func runSelectionRecovery(t *testing.T, ctx context.Context, pool *pgxpool.Pool, a fixtureIdentity) {
	dir := os.Getenv("MAPS_ROAD_SELECTION_RESULTS")
	if dir == "" {
		return
	}
	raw, e := os.ReadFile(filepath.Join(dir, "browser-saved-documents.json"))
	if e != nil {
		t.Fatal(e)
	}
	var docs []map[string]string
	if json.Unmarshal(raw, &docs) != nil || len(docs) == 0 {
		t.Fatal("rendered recovery inventory")
	}
	s := NewStore(pool, nil)
	recoverRoadEditor(t, ctx, pool, a, dir)
	for _, d := range docs {
		v, e := s.ReadSection(ctx, a, d["id"], 1)
		if e != nil || string(v.Selection.JSON()) != d["document_json"] {
			t.Fatal("rendered selection changed after real restart", e)
		}
		var raw []byte
		if e = pool.QueryRow(ctx, `SELECT canonical_document FROM routing.road_graph_catalogs WHERE catalog_sha256=$1`, v.Selection.doc.CatalogSHA256).Scan(&raw); e != nil {
			t.Fatal(e)
		}
		var cd CatalogDocument
		if json.Unmarshal(raw, &cd) != nil {
			t.Fatal("recovery catalog")
		}
		current := NewStore(pool, mustCatalog(t, cd))
		page, err := current.EnrichSection(ctx, a, d["id"], 1, time.Now().UTC(), "")
		page.At = ""
		exact, _ := json.Marshal(page)
		if err != nil || string(exact) != d["inspection_json"] {
			t.Fatal("selection metadata changed after restart", err)
		}
	}
}

func seedSectionMetadata(t *testing.T, ctx context.Context, s Store, a fixtureIdentity) {
	t.Helper()
	c := s.catalog
	edge := c.doc.Edges[0]
	r := request(c, Span{edge.ID, 0, FractionScale})
	r.Direction = "both"
	section, e := s.CreateSection(ctx, a, "map-inspection-subject-"+c.Hash()[:8], resolve(t, c, r))
	if e != nil {
		t.Fatal(e)
	}
	for i := 0; i < 2; i++ {
		d, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"claim":%d,"exact":0.12345678901234567890123456789,"text":"<script>inert</script>"},"sources":["independent-map-source-%d"]}`, section.ResourceID, i, i)))
		if e != nil {
			t.Fatal(e)
		}
		record, e := s.PutMetadata(ctx, a, "", fmt.Sprintf("map-inspection-record-%s-%02d", c.Hash()[:8], i), 0, d)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = s.PublishMetadata(ctx, a, record.ResourceID, fmt.Sprintf("map-inspection-publish-%s-%02d", c.Hash()[:8], i), record.Revision, true); e != nil {
			t.Fatal(e)
		}
	}
}

func runSectionInspection(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, a, b fixtureIdentity, c *Catalog, id string) {
	t.Helper()
	s := NewStore(pool, c)
	seedSectionMetadata(t, ctx, s, a)
	principal := access.Identity(a)
	h, e := inspection.Handler(bytes.Repeat([]byte{64}, 32), func(*http.Request) access.Identity { return principal }, map[string]inspection.Reader{"road-sections": s.SectionReader()})
	if e != nil {
		t.Fatal(e)
	}
	call := func(target string, want int) metadata.Enrichment {
		t.Helper()
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/inspection/road-sections/"+target, nil))
		if w.Code != want || w.Header().Get("Cache-Control") != "private, no-store" {
			t.Fatalf("inspection %s: %d %s", target, w.Code, w.Body.String())
		}
		var page metadata.Enrichment
		if want == 200 && json.Unmarshal(w.Body.Bytes(), &page) != nil {
			t.Fatal("page")
		}
		return page
	}
	page := call(id+"/1", 200)
	if len(page.Items) == 0 {
		t.Fatal("missing matching publications")
	}
	for _, r := range page.Items {
		for _, m := range r.Matches {
			if m.Kind != "road_selection" || m.From < 250000 || m.To > 750000 || m.From >= m.To {
				t.Fatal("wrong selection scope", m)
			}
		}
	}
	withdrawn := page.Items[0]
	if _, e = s.PublishMetadata(ctx, a, withdrawn.ID, "map-inspection-withdraw-01", withdrawn.Revision, false); e != nil {
		t.Fatal(e)
	}
	for _, v := range call(id+"/1", 200).Items {
		if v.ID == withdrawn.ID {
			t.Fatal("warmed selection retained withdrawn record")
		}
	}
	call(id+"/01", 400)
	call(id+"/1?actor=A", 400)
	call(id+"/2", 404)
	principal = b
	call(id+"/1", 404)
	for _, target := range []string{id, c.doc.Edges[0].RoadID} {
		if e = s.authority.Grant(ctx, a, target, 1, "urn:owned-road-fixture", "B", []string{"read"}); e != nil {
			t.Fatal(e)
		}
	}
	call(id+"/1", 200)
	if e = s.authority.Revoke(ctx, a, c.doc.Edges[0].RoadID, 1, "urn:owned-road-fixture", "B"); e != nil {
		t.Fatal(e)
	}
	call(id+"/1", 404)
	if e = s.authority.Grant(ctx, a, c.doc.Edges[0].RoadID, 1, "urn:owned-road-fixture", "B", []string{"read"}); e != nil {
		t.Fatal(e)
	}
	if e = s.authority.Revoke(ctx, a, id, 1, "urn:owned-road-fixture", "B"); e != nil {
		t.Fatal(e)
	}
	call(id+"/1", 404)
	if e = s.authority.Revoke(ctx, a, c.doc.Edges[0].RoadID, 1, "urn:owned-road-fixture", "B"); e != nil {
		t.Fatal(e)
	}
	principal = nil
	call(id+"/1", 404)
	principal = a
	barrier := &headBarrier{pool: pool, paused: make(chan struct{}), release: make(chan struct{})}
	guarded := NewStore(barrier, c)
	done := make(chan error, 1)
	go func() { _, e := guarded.EnrichSection(ctx, a, id, 1, time.Now(), ""); done <- e }()
	select {
	case <-barrier.paused:
	case <-ctx.Done():
		t.Fatal("inspection barrier")
	}
	for _, target := range []string{id, c.doc.Edges[0].RoadID} {
		short, cancel := context.WithTimeout(ctx, 100*time.Millisecond)
		writer, err := pgx.ConnectConfig(ctx, admin.Config())
		if err != nil {
			t.Fatal(err)
		}
		_, err = writer.Exec(short, `UPDATE routing.resource_authorities SET epoch=epoch+1 WHERE id=$1`, target)
		_ = writer.Close(ctx)
		cancel()
		if err == nil {
			t.Fatal("authority not held through projection")
		}
	}
	close(barrier.release)
	if e = <-done; e != nil {
		t.Fatal(e)
	}
	// Current revision is pinned independently of authority epochs.
	if _, e = s.ReviseSection(ctx, a, id, "map-inspection-revise-01", 1, resolve(t, c, request(c, Span{bigEdge, 300000, 700000}))); e != nil {
		t.Fatal(e)
	}
	call(id+"/1", 404)
	call(id+"/2", 200)
	stale := catalogFixture(c.doc.Edges[0].RoadID, c.doc.Edges[4].RoadID)
	stale.Graph = "missing-selection-catalog"
	if _, e = NewStore(pool, mustCatalog(t, stale)).EnrichSection(ctx, a, id, 2, time.Now(), ""); e != ErrGraph {
		t.Fatal("catalog mismatch", e)
	}
	short, cancel := context.WithCancel(ctx)
	cancel()
	if _, e = s.EnrichSection(short, a, id, 2, time.Now(), ""); e == nil {
		t.Fatal("cancelled success")
	}
	if pool.Stat().AcquiredConns() != 0 {
		t.Fatal("inspection leaked lease")
	}
	t.Log("Current section/road grants and catalogue, exact revision, authority held through projection, cancellation and recovery verified at revision " + strconv.Itoa(2))
}
