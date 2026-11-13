package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"strings"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/delivery"
)

type TestIdentity struct {
	issuer, subject string
	mfa             bool
	expires         time.Time
}

func (t TestIdentity) Authority() (string, string, bool, time.Time) {
	return t.issuer, t.subject, t.mfa, t.expires
}

func sha(b []byte) string {
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:])
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 60*time.Second)
	defer cancel()

	dsn := "postgres://maps_bootstrap@127.0.0.1:15432/maps?sslmode=disable"
	pool, err := pgxpool.New(ctx, dsn)
	if err != nil {
		panic(fmt.Sprintf("pool connect: %v", err))
	}
	defer pool.Close()

	issuer := "https://identity.local.test"
	actors := map[string]TestIdentity{
		"editor-a":     {issuer: issuer, subject: "editor-a-sub", mfa: true, expires: time.Now().Add(2 * time.Hour)},
		"viewer":       {issuer: issuer, subject: "viewer-sub", mfa: false, expires: time.Now().Add(2 * time.Hour)},
		"editor-b":     {issuer: issuer, subject: "editor-b-sub", mfa: true, expires: time.Now().Add(2 * time.Hour)},
		"revoked-user": {issuer: issuer, subject: "revoked-user-sub", mfa: false, expires: time.Now().Add(2 * time.Hour)},
	}

	// Register actors in spatial and routing
	for _, schema := range []string{"spatial", "routing"} {
		for roleName, id := range actors {
			role := "viewer"
			approved := false
			if strings.HasPrefix(roleName, "editor") {
				role = "editor"
				approved = true
			}
			_, err = pool.Exec(ctx, fmt.Sprintf(`INSERT INTO %s.actor_authorities(issuer,subject,role,approved,active)
				VALUES($1,$2,$3,$4,true)
				ON CONFLICT(issuer,subject) DO UPDATE SET role=EXCLUDED.role, approved=EXCLUDED.approved, active=true`, schema),
				id.issuer, id.subject, role, approved)
			if err != nil {
				panic(fmt.Sprintf("insert actor %s in %s: %v", roleName, schema, err))
			}
		}
	}

	// Fixture IDs
	areaAlpha := "05030000-0000-4000-8000-000000000101"
	areaBravo := "05030000-0000-4000-8000-000000000102"
	routeCharlie := "05030000-0000-4000-8000-000000000201"
	routeDelta := "05030000-0000-4000-8000-000000000202"
	metaEcho := "05030000-0000-4000-8000-000000000301"
	metaFoxtrot := "05030000-0000-4000-8000-000000000302"

	// Copy a valid geometry and summary from an existing area for Alpha & Bravo
	var sampleGeom []byte
	var sampleSummary []byte
	var sampleDocRaw []byte
	err = pool.QueryRow(ctx, `SELECT ST_AsEWKB(canonical), geometry_summary, canonical_document FROM spatial.area_revisions WHERE area_id='01b7fa73-f09d-82dd-829a-de8347aefa6b' LIMIT 1`).Scan(&sampleGeom, &sampleSummary, &sampleDocRaw)
	if err != nil {
		panic(fmt.Sprintf("sample geom: %v", err))
	}

	makeAreaDoc := func(name, note string) []byte {
		var doc map[string]any
		if err := json.Unmarshal(sampleDocRaw, &doc); err != nil {
			panic(err)
		}
		doc["name"] = name
		doc["attributes"] = map[string]any{"custom_note": note}
		raw, err := json.Marshal(doc)
		if err != nil {
			panic(err)
		}
		return raw
	}

	cleanResource := func(id, schema string) {
		tx, err := pool.Begin(ctx)
		if err != nil {
			panic(err)
		}
		defer tx.Rollback(ctx)
		_, _ = tx.Exec(ctx, fmt.Sprintf(`DELETE FROM %s.resource_grants WHERE resource_id=$1`, schema), id)
		_, _ = tx.Exec(ctx, fmt.Sprintf(`DELETE FROM %s.permission_events WHERE resource_id=$1`, schema), id)
		if schema == "spatial" {
			_, _ = tx.Exec(ctx, `DELETE FROM spatial.area_revisions WHERE area_id=$1`, id)
			_, _ = tx.Exec(ctx, `DELETE FROM spatial.area_records WHERE id=$1`, id)
		} else {
			_, _ = tx.Exec(ctx, `DELETE FROM routing.annotations WHERE route_id=$1`, id)
			_, _ = tx.Exec(ctx, `DELETE FROM routing.saved_route_revisions WHERE route_id=$1`, id)
			_, _ = tx.Exec(ctx, `DELETE FROM routing.path_revisions WHERE route_id=$1`, id)
			_, _ = tx.Exec(ctx, `DELETE FROM routing.saved_routes WHERE id=$1`, id)
			_, _ = tx.Exec(ctx, `DELETE FROM routing.metadata_revisions WHERE record_id=$1`, id)
			_, _ = tx.Exec(ctx, `DELETE FROM routing.metadata_records WHERE id=$1`, id)
		}
		_, _ = tx.Exec(ctx, fmt.Sprintf(`DELETE FROM %s.resource_authorities WHERE id=$1`, schema), id)
		if err := tx.Commit(ctx); err != nil {
			panic(fmt.Sprintf("cleanResource commit %s %s: %v", id, schema, err))
		}
	}

	// Setup Area Alpha (Granted to viewer)
	cleanResource(areaAlpha, "spatial")
	txAlpha, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txAlpha.Rollback(ctx)
	_, err = txAlpha.Exec(ctx, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'area',$2,$3,'private','draft',1,1)`, areaAlpha, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth area alpha: %v", err))
	}
	_, err = txAlpha.Exec(ctx, `INSERT INTO spatial.area_records(id,current_revision,lifecycle) VALUES($1,1,'active')`, areaAlpha)
	if err != nil {
		panic(fmt.Sprintf("insert area record alpha: %v", err))
	}
	docAlpha := makeAreaDoc("Area-Canary-Alpha", "CANARY_AREA_CUSTOM_ALPHA_FIELD")
	_, err = txAlpha.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,lifecycle,operation,canonical,canonical_document,geometry_summary)
		VALUES($1,1,$2::jsonb,$3,'validated',$4,$5,'active','create',ST_GeomFromEWKB($6),$7,$8::jsonb)`,
		areaAlpha, docAlpha, sha(docAlpha), actors["editor-a"].issuer, actors["editor-a"].subject, sampleGeom, docAlpha, sampleSummary)
	if err != nil {
		panic(fmt.Sprintf("insert area alpha: %v", err))
	}
	_, err = txAlpha.Exec(ctx, `INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions)
		VALUES($1,$2,$3,ARRAY['read'])`, areaAlpha, actors["viewer"].issuer, actors["viewer"].subject)
	if err != nil {
		panic(fmt.Sprintf("grant area alpha: %v", err))
	}
	if err = txAlpha.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit area alpha: %v", err))
	}

	// Setup Area Bravo (Owner-only)
	cleanResource(areaBravo, "spatial")
	txBravo, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txBravo.Rollback(ctx)
	_, err = txBravo.Exec(ctx, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'area',$2,$3,'private','draft',1,1)`, areaBravo, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth area bravo: %v", err))
	}
	_, err = txBravo.Exec(ctx, `INSERT INTO spatial.area_records(id,current_revision,lifecycle) VALUES($1,1,'active')`, areaBravo)
	if err != nil {
		panic(fmt.Sprintf("insert area record bravo: %v", err))
	}
	docBravo := makeAreaDoc("Area-Canary-Bravo", "CANARY_AREA_CUSTOM_BRAVO_FIELD")
	_, err = txBravo.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,lifecycle,operation,canonical,canonical_document,geometry_summary)
		VALUES($1,1,$2::jsonb,$3,'validated',$4,$5,'active','create',ST_GeomFromEWKB($6),$7,$8::jsonb)`,
		areaBravo, docBravo, sha(docBravo), actors["editor-a"].issuer, actors["editor-a"].subject, sampleGeom, docBravo, sampleSummary)
	if err != nil {
		panic(fmt.Sprintf("insert area bravo: %v", err))
	}
	if err = txBravo.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit area bravo: %v", err))
	}

	// Query a valid sample path revision for Charlie & Delta
	var sampleGraphRel, sampleProfileRel string
	var samplePathDoc []byte
	err = pool.QueryRow(ctx, `SELECT graph_release, profile_release, canonical_document FROM routing.path_revisions LIMIT 1`).Scan(&sampleGraphRel, &sampleProfileRel, &samplePathDoc)
	if err != nil {
		panic(fmt.Sprintf("sample path revision: %v", err))
	}

	// Setup Route Charlie (Granted to viewer)
	cleanResource(routeCharlie, "routing")
	txCharlie, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txCharlie.Rollback(ctx)
	_, err = txCharlie.Exec(ctx, `INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'saved_route',$2,$3,'private','draft',1,1)`, routeCharlie, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth route charlie: %v", err))
	}
	_, err = txCharlie.Exec(ctx, `INSERT INTO routing.saved_routes(id,current_revision) VALUES($1,1)`, routeCharlie)
	if err != nil {
		panic(fmt.Sprintf("insert route charlie: %v", err))
	}
	_, err = txCharlie.Exec(ctx, `INSERT INTO routing.path_revisions(route_id,revision,canonical_document,document_sha256,graph_release,profile_release,author_issuer,author_subject)
		VALUES($1,1,$2,$3,$4,$5,$6,$7)`, routeCharlie, samplePathDoc, sha(samplePathDoc), sampleGraphRel, sampleProfileRel, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert path charlie: %v", err))
	}
	_, err = txCharlie.Exec(ctx, `INSERT INTO routing.saved_route_revisions(route_id,revision,name,state,path_revision,author_issuer,author_subject)
		VALUES($1,1,'Route-Canary-Charlie','active',1,$2,$3)`, routeCharlie, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert route revision charlie: %v", err))
	}
	annotCharlieID := "05030000-0000-4000-8000-000000000211"
	annotDocCharlie := fmt.Sprintf(`{"id":"%s","route_id":"%s","revision":1,"path_revision":1,"scope":"route","state":"active","record":{"subject_kind":"saved_route","subject_id":"%s","subject_revision":"1","attributes":{"note":"CANARY_ROUTE_CUSTOM_CHARLIE_FIELD"}}}`, annotCharlieID, routeCharlie, routeCharlie)
	_, err = txCharlie.Exec(ctx, `INSERT INTO routing.annotations(route_id,id,revision,path_revision,route_revision,canonical_document,document_sha256)
		VALUES($1,$2,1,1,1,$3,$4)`, routeCharlie, annotCharlieID, []byte(annotDocCharlie), sha([]byte(annotDocCharlie)))
	if err != nil {
		panic(fmt.Sprintf("insert annotation charlie: %v", err))
	}
	_, err = txCharlie.Exec(ctx, `INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions)
		VALUES($1,$2,$3,ARRAY['read'])`, routeCharlie, actors["viewer"].issuer, actors["viewer"].subject)
	if err != nil {
		panic(fmt.Sprintf("grant route charlie: %v", err))
	}
	if err = txCharlie.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit route charlie: %v", err))
	}

	// Setup Route Delta (Granted to revoked-user, then REVOKED before access)
	cleanResource(routeDelta, "routing")
	txDelta, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txDelta.Rollback(ctx)
	_, err = txDelta.Exec(ctx, `INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'saved_route',$2,$3,'private','draft',1,1)`, routeDelta, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth route delta: %v", err))
	}
	_, err = txDelta.Exec(ctx, `INSERT INTO routing.saved_routes(id,current_revision) VALUES($1,1)`, routeDelta)
	if err != nil {
		panic(fmt.Sprintf("insert route delta: %v", err))
	}
	_, err = txDelta.Exec(ctx, `INSERT INTO routing.path_revisions(route_id,revision,canonical_document,document_sha256,graph_release,profile_release,author_issuer,author_subject)
		VALUES($1,1,$2,$3,$4,$5,$6,$7)`, routeDelta, samplePathDoc, sha(samplePathDoc), sampleGraphRel, sampleProfileRel, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert path delta: %v", err))
	}
	_, err = txDelta.Exec(ctx, `INSERT INTO routing.saved_route_revisions(route_id,revision,name,state,path_revision,author_issuer,author_subject)
		VALUES($1,1,'Route-Canary-Delta','active',1,$2,$3)`, routeDelta, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert route revision delta: %v", err))
	}
	annotDeltaID := "05030000-0000-4000-8000-000000000212"
	annotDocDelta := fmt.Sprintf(`{"id":"%s","route_id":"%s","revision":1,"path_revision":1,"scope":"route","state":"active","record":{"subject_kind":"saved_route","subject_id":"%s","subject_revision":"1","attributes":{"note":"CANARY_ROUTE_CUSTOM_DELTA_FIELD"}}}`, annotDeltaID, routeDelta, routeDelta)
	_, err = txDelta.Exec(ctx, `INSERT INTO routing.annotations(route_id,id,revision,path_revision,route_revision,canonical_document,document_sha256)
		VALUES($1,$2,1,1,1,$3,$4)`, routeDelta, annotDeltaID, []byte(annotDocDelta), sha([]byte(annotDocDelta)))
	if err != nil {
		panic(fmt.Sprintf("insert annotation delta: %v", err))
	}
	// Initial grant
	_, err = txDelta.Exec(ctx, `INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions)
		VALUES($1,$2,$3,ARRAY['read'])`, routeDelta, actors["revoked-user"].issuer, actors["revoked-user"].subject)
	if err != nil {
		panic(fmt.Sprintf("grant route delta: %v", err))
	}
	if err = txDelta.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit route delta: %v", err))
	}

	// Revoke grant for revoked-user on Route Delta
	_, err = pool.Exec(ctx, `DELETE FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`,
		routeDelta, actors["revoked-user"].issuer, actors["revoked-user"].subject)
	if err != nil {
		panic(fmt.Sprintf("revoke route delta: %v", err))
	}

	// Setup Road Section for metadata references
	var roadSectionID string
	var roadSectionRev int64
	err = pool.QueryRow(ctx, `SELECT section_id, revision FROM routing.road_section_revisions LIMIT 1`).Scan(&roadSectionID, &roadSectionRev)
	if err != nil {
		panic(fmt.Sprintf("road section: %v", err))
	}

	// Setup Metadata Echo (Granted to viewer)
	cleanResource(metaEcho, "routing")
	txEcho, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txEcho.Rollback(ctx)
	_, err = txEcho.Exec(ctx, `INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'metadata',$2,$3,'private','draft',1,1)`, metaEcho, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth meta echo: %v", err))
	}
	_, err = txEcho.Exec(ctx, `INSERT INTO routing.metadata_records(id,current_revision) VALUES($1,1)`, metaEcho)
	if err != nil {
		panic(fmt.Sprintf("insert meta record echo: %v", err))
	}
	metaDocEcho := fmt.Sprintf(`{"subject_kind":"road_section","subject_id":"%s","subject_revision":"%d","attributes":{"title":"RoadNote-Canary-Echo","note":"CANARY_ROADNOTE_CUSTOM_ECHO_FIELD"}}`, roadSectionID, roadSectionRev)
	_, err = txEcho.Exec(ctx, `INSERT INTO routing.metadata_revisions(record_id,revision,section_id,section_revision,canonical_document,document_sha256,lifecycle,author_issuer,author_subject)
		VALUES($1,1,$2,$3,$4,$5,'draft',$6,$7)`, metaEcho, roadSectionID, roadSectionRev, []byte(metaDocEcho), sha([]byte(metaDocEcho)), actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert meta revision echo: %v", err))
	}
	_, err = txEcho.Exec(ctx, `INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions)
		VALUES($1,$2,$3,ARRAY['read'])`, metaEcho, actors["viewer"].issuer, actors["viewer"].subject)
	if err != nil {
		panic(fmt.Sprintf("grant meta echo: %v", err))
	}
	if err = txEcho.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit meta echo: %v", err))
	}

	// Setup Metadata Foxtrot (Owner-only)
	cleanResource(metaFoxtrot, "routing")
	txFoxtrot, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txFoxtrot.Rollback(ctx)
	_, err = txFoxtrot.Exec(ctx, `INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'metadata',$2,$3,'private','draft',1,1)`, metaFoxtrot, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth meta foxtrot: %v", err))
	}
	_, err = txFoxtrot.Exec(ctx, `INSERT INTO routing.metadata_records(id,current_revision) VALUES($1,1)`, metaFoxtrot)
	if err != nil {
		panic(fmt.Sprintf("insert meta record foxtrot: %v", err))
	}
	metaDocFoxtrot := fmt.Sprintf(`{"subject_kind":"road_section","subject_id":"%s","subject_revision":"%d","attributes":{"title":"RoadNote-Canary-Foxtrot","note":"CANARY_ROADNOTE_CUSTOM_FOXTROT_FIELD"}}`, roadSectionID, roadSectionRev)
	_, err = txFoxtrot.Exec(ctx, `INSERT INTO routing.metadata_revisions(record_id,revision,section_id,section_revision,canonical_document,document_sha256,lifecycle,author_issuer,author_subject)
		VALUES($1,1,$2,$3,$4,$5,'draft',$6,$7)`, metaFoxtrot, roadSectionID, roadSectionRev, []byte(metaDocFoxtrot), sha([]byte(metaDocFoxtrot)), actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert meta revision foxtrot: %v", err))
	}
	if err = txFoxtrot.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit meta foxtrot: %v", err))
	}

	// Start delivery handler with unified store
	store := access.NewUnified(pool)
	domain := areas.PrivateDelivery{}
	resolve := func(r *http.Request) (access.Identity, error) {
		actorHeader := r.Header.Get("X-Test-Actor")
		if actor, ok := actors[actorHeader]; ok {
			return actor, nil
		}
		return nil, nil // anonymous
	}

	handler, err := delivery.New(store, domain, resolve, "https://localhost:8443")
	if err != nil {
		panic(fmt.Sprintf("delivery.New: %v", err))
	}

	server := httptest.NewServer(handler)
	defer server.Close()

	client := server.Client()

	doReq := func(actor, method, path string) (int, map[string]string, []byte) {
		req, err := http.NewRequest(method, server.URL+path, nil)
		if err != nil {
			panic(err)
		}
		if actor != "anonymous" {
			req.Header.Set("X-Test-Actor", actor)
		}
		req.Header.Set("Origin", "https://localhost:8443")
		resp, err := client.Do(req)
		if err != nil {
			panic(err)
		}
		defer resp.Body.Close()
		body, _ := io.ReadAll(resp.Body)
		headers := map[string]string{
			"Cache-Control": resp.Header.Get("Cache-Control"),
			"Vary":          resp.Header.Get("Vary"),
			"Content-Type":  resp.Header.Get("Content-Type"),
		}
		return resp.StatusCode, headers, body
	}

	type ResultItem struct {
		ID       string `json:"id"`
		Kind     string `json:"kind"`
		Revision int64  `json:"revision"`
		Label    string `json:"label"`
	}
	type PageResult struct {
		Items      []ResultItem `json:"items"`
		NextCursor string       `json:"next_cursor,omitempty"`
	}

	outMatrix := map[string]any{
		"scenario":  "P11-T011",
		"timestamp": time.Now().UTC().Format(time.RFC3339),
		"actors":    []string{"editor-a", "viewer", "editor-b", "revoked-user", "anonymous"},
		"fixtures": map[string]any{
			"area_alpha":     map[string]string{"id": areaAlpha, "name": "Area-Canary-Alpha", "custom": "CANARY_AREA_CUSTOM_ALPHA_FIELD", "grant": "viewer"},
			"area_bravo":     map[string]string{"id": areaBravo, "name": "Area-Canary-Bravo", "custom": "CANARY_AREA_CUSTOM_BRAVO_FIELD", "grant": "owner-only"},
			"route_charlie":  map[string]string{"id": routeCharlie, "name": "Route-Canary-Charlie", "custom": "CANARY_ROUTE_CUSTOM_CHARLIE_FIELD", "grant": "viewer"},
			"route_delta":    map[string]string{"id": routeDelta, "name": "Route-Canary-Delta", "custom": "CANARY_ROUTE_CUSTOM_DELTA_FIELD", "grant": "revoked"},
			"meta_echo":      map[string]string{"id": metaEcho, "name": "RoadNote-Canary-Echo", "custom": "CANARY_ROADNOTE_CUSTOM_ECHO_FIELD", "grant": "viewer"},
			"meta_foxtrot":   map[string]string{"id": metaFoxtrot, "name": "RoadNote-Canary-Foxtrot", "custom": "CANARY_ROADNOTE_CUSTOM_FOXTROT_FIELD", "grant": "owner-only"},
		},
		"queries": map[string]any{},
	}

	queries := []struct {
		name string
		q    string
	}{
		{"name_alpha", "Area-Canary-Alpha"},
		{"name_charlie", "Route-Canary-Charlie"},
		{"name_echo", "RoadNote-Canary-Echo"},
		{"custom_alpha", "CANARY_AREA_CUSTOM_ALPHA_FIELD"},
		{"custom_charlie", "CANARY_ROUTE_CUSTOM_CHARLIE_FIELD"},
		{"custom_echo", "CANARY_ROADNOTE_CUSTOM_ECHO_FIELD"},
		{"id_alpha", areaAlpha},
		{"id_charlie", routeCharlie},
		{"id_echo", metaEcho},
	}

	actorList := []string{"editor-a", "viewer", "editor-b", "revoked-user", "anonymous"}

	for _, qItem := range queries {
		qRes := map[string]any{}
		for _, actor := range actorList {
			status, headers, body := doReq(actor, "GET", "/api/v1/search/resources?q="+url.QueryEscape(qItem.q))
			var p PageResult
			if status == 200 {
				_ = json.Unmarshal(body, &p)
			}
			foundIDs := []string{}
			for _, it := range p.Items {
				foundIDs = append(foundIDs, it.ID)
			}
			qRes[actor] = map[string]any{
				"status":        status,
				"cache_control": headers["Cache-Control"],
				"vary":          headers["Vary"],
				"count":         len(foundIDs),
				"ids":           foundIDs,
			}
		}
		outMatrix["queries"].(map[string]any)[qItem.name] = qRes
	}

	// Test Direct ID Reads
	directReads := map[string]any{}
	allIDs := []struct {
		name string
		id   string
	}{
		{"area_alpha", areaAlpha},
		{"area_bravo", areaBravo},
		{"route_charlie", routeCharlie},
		{"route_delta", routeDelta},
		{"meta_echo", metaEcho},
		{"meta_foxtrot", metaFoxtrot},
	}

	for _, item := range allIDs {
		itemRes := map[string]any{}
		for _, actor := range actorList {
			status, headers, body := doReq(actor, "GET", "/api/v1/resources/"+item.id)
			itemRes[actor] = map[string]any{
				"status":        status,
				"cache_control": headers["Cache-Control"],
				"body_len":      len(body),
			}
		}
		directReads[item.name] = itemRes
	}
	outMatrix["direct_reads"] = directReads

	// Test Pagination and Cursor Cryptographic Binding
	status, _, body := doReq("editor-a", "GET", "/api/v1/resources?limit=2")
	if status != 200 {
		panic(fmt.Sprintf("editor-a initial page: %d", status))
	}
	var page1 PageResult
	_ = json.Unmarshal(body, &page1)
	if page1.NextCursor == "" {
		panic("expected non-empty next_cursor for editor-a with limit=2")
	}

	// Replay cursor as viewer, editor-b, anonymous -> Must fail with 400 MALFORMED_REQUEST
	replayResults := map[string]int{}
	for _, intruder := range []string{"viewer", "editor-b", "anonymous"} {
		st, _, _ := doReq(intruder, "GET", "/api/v1/resources?limit=2&cursor="+url.QueryEscape(page1.NextCursor))
		replayResults[intruder] = st
		if st != 400 {
			panic(fmt.Sprintf("expected 400 on cross-actor cursor replay for %s, got %d", intruder, st))
		}
	}
	outMatrix["cursor_isolation"] = map[string]any{
		"editor_a_cursor_received": true,
		"cross_actor_replays":      replayResults,
	}

	// Non-disclosure verification: ensure search items never contain internal raw properties
	// E.g. raw geometry coordinates, internal secrets, etc.
	_, _, searchRaw := doReq("editor-a", "GET", "/api/v1/search/resources?q=Area-Canary-Alpha")
	if strings.Contains(string(searchRaw), "CANARY_AREA_CUSTOM_ALPHA_FIELD") || strings.Contains(string(searchRaw), "coordinates") {
		panic("search summary leaked private internal document fields!")
	}
	outMatrix["non_disclosure_verified"] = true

	resJSON, _ := json.MarshalIndent(outMatrix, "", "  ")
	fmt.Println(string(resJSON))
}
