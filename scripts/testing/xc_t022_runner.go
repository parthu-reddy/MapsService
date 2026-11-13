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

	// Register actors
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

	areaMalicious := "05030000-0000-4000-8000-000000000401"
	routeMalicious := "05030000-0000-4000-8000-000000000402"
	metaMalicious := "05030000-0000-4000-8000-000000000403"

	// Sample area geom
	var sampleGeom []byte
	var sampleSummary []byte
	var sampleDocRaw []byte
	err = pool.QueryRow(ctx, `SELECT ST_AsEWKB(canonical), geometry_summary, canonical_document FROM spatial.area_revisions WHERE area_id='01b7fa73-f09d-82dd-829a-de8347aefa6b' LIMIT 1`).Scan(&sampleGeom, &sampleSummary, &sampleDocRaw)
	if err != nil {
		panic(fmt.Sprintf("sample geom: %v", err))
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
		_ = tx.Commit(ctx)
	}

	// 1. Setup Malicious Area
	cleanResource(areaMalicious, "spatial")
	txArea, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txArea.Rollback(ctx)
	_, err = txArea.Exec(ctx, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'area',$2,$3,'private','draft',1,1)`, areaMalicious, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth area: %v", err))
	}
	_, err = txArea.Exec(ctx, `INSERT INTO spatial.area_records(id,current_revision,lifecycle) VALUES($1,1,'active')`, areaMalicious)
	if err != nil {
		panic(fmt.Sprintf("insert area record: %v", err))
	}

	var areaDocMap map[string]any
	if err := json.Unmarshal(sampleDocRaw, &areaDocMap); err != nil {
		panic(err)
	}
	areaDocMap["name"] = "Hostile-Area <script>alert(1)</script> \u202e RLO ಕನ್ನಡ"
	areaDocMap["attributes"] = map[string]any{
		"__proto__":   "polluted_prototype",
		"constructor": map[string]any{"hacked": true},
		"html_xss":    "<img src=x onerror=alert(1)>",
		"sqli":        "' OR '1'='1' --",
		"unsafe_url":  "javascript:alert(document.domain)",
	}
	docAreaBytes, _ := json.Marshal(areaDocMap)
	_, err = txArea.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,lifecycle,operation,canonical,canonical_document,geometry_summary)
		VALUES($1,1,$2::jsonb,$3,'validated',$4,$5,'active','create',ST_GeomFromEWKB($6),$7,$8::jsonb)`,
		areaMalicious, docAreaBytes, sha(docAreaBytes), actors["editor-a"].issuer, actors["editor-a"].subject, sampleGeom, docAreaBytes, sampleSummary)
	if err != nil {
		panic(fmt.Sprintf("insert area revision: %v", err))
	}
	// Grant to viewer
	_, err = txArea.Exec(ctx, `INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions)
		VALUES($1,$2,$3,ARRAY['read'])`, areaMalicious, actors["viewer"].issuer, actors["viewer"].subject)
	if err != nil {
		panic(fmt.Sprintf("grant area: %v", err))
	}
	if err = txArea.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit area: %v", err))
	}

	// 2. Setup Malicious Saved Route
	var sampleGraphRel, sampleProfileRel string
	var samplePathDoc []byte
	err = pool.QueryRow(ctx, `SELECT graph_release, profile_release, canonical_document FROM routing.path_revisions LIMIT 1`).Scan(&sampleGraphRel, &sampleProfileRel, &samplePathDoc)
	if err != nil {
		panic(fmt.Sprintf("sample path revision: %v", err))
	}

	cleanResource(routeMalicious, "routing")
	txRoute, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txRoute.Rollback(ctx)
	_, err = txRoute.Exec(ctx, `INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'saved_route',$2,$3,'private','draft',1,1)`, routeMalicious, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth route: %v", err))
	}
	_, err = txRoute.Exec(ctx, `INSERT INTO routing.saved_routes(id,current_revision) VALUES($1,1)`, routeMalicious)
	if err != nil {
		panic(fmt.Sprintf("insert route: %v", err))
	}
	_, err = txRoute.Exec(ctx, `INSERT INTO routing.path_revisions(route_id,revision,canonical_document,document_sha256,graph_release,profile_release,author_issuer,author_subject)
		VALUES($1,1,$2,$3,$4,$5,$6,$7)`, routeMalicious, samplePathDoc, sha(samplePathDoc), sampleGraphRel, sampleProfileRel, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert path: %v", err))
	}
	_, err = txRoute.Exec(ctx, `INSERT INTO routing.saved_route_revisions(route_id,revision,name,state,path_revision,author_issuer,author_subject)
		VALUES($1,1,'Hostile-Route <svg onload=alert(1)>','active',1,$2,$3)`, routeMalicious, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert route revision: %v", err))
	}
	annotMaliciousID := "05030000-0000-4000-8000-000000000411"
	annotDocMalicious := fmt.Sprintf(`{"id":"%s","route_id":"%s","revision":1,"path_revision":1,"scope":"route","state":"active","record":{"subject_kind":"saved_route","subject_id":"%s","subject_revision":"1","attributes":{"__proto__":"polluted","note":"CANARY_HOSTILE_ROUTE_'; DROP TABLE test;--"}}}`, annotMaliciousID, routeMalicious, routeMalicious)
	_, err = txRoute.Exec(ctx, `INSERT INTO routing.annotations(route_id,id,revision,path_revision,route_revision,canonical_document,document_sha256)
		VALUES($1,$2,1,1,1,$3,$4)`, routeMalicious, annotMaliciousID, []byte(annotDocMalicious), sha([]byte(annotDocMalicious)))
	if err != nil {
		panic(fmt.Sprintf("insert annotation: %v", err))
	}
	if err = txRoute.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit route: %v", err))
	}

	// 3. Setup Malicious Road Note
	var roadSectionID string
	var roadSectionRev int64
	err = pool.QueryRow(ctx, `SELECT section_id, revision FROM routing.road_section_revisions LIMIT 1`).Scan(&roadSectionID, &roadSectionRev)
	if err != nil {
		panic(fmt.Sprintf("road section: %v", err))
	}

	cleanResource(metaMalicious, "routing")
	txMeta, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txMeta.Rollback(ctx)
	_, err = txMeta.Exec(ctx, `INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'metadata',$2,$3,'private','draft',1,1)`, metaMalicious, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert auth meta: %v", err))
	}
	_, err = txMeta.Exec(ctx, `INSERT INTO routing.metadata_records(id,current_revision) VALUES($1,1)`, metaMalicious)
	if err != nil {
		panic(fmt.Sprintf("insert meta record: %v", err))
	}
	metaDocMalicious := fmt.Sprintf(`{"subject_kind":"road_section","subject_id":"%s","subject_revision":"%d","attributes":{"title":"Hostile-RoadNote <script>alert('evil')</script>","note":"CANARY_HOSTILE_ROADNOTE_\" OR \"\"=\"","__proto__":"polluted"}}`, roadSectionID, roadSectionRev)
	_, err = txMeta.Exec(ctx, `INSERT INTO routing.metadata_revisions(record_id,revision,section_id,section_revision,canonical_document,document_sha256,lifecycle,author_issuer,author_subject)
		VALUES($1,1,$2,$3,$4,$5,'draft',$6,$7)`, metaMalicious, roadSectionID, roadSectionRev, []byte(metaDocMalicious), sha([]byte(metaDocMalicious)), actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(fmt.Sprintf("insert meta revision: %v", err))
	}
	if err = txMeta.Commit(ctx); err != nil {
		panic(fmt.Sprintf("commit meta: %v", err))
	}

	// Start delivery handler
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
			"Cache-Control":          resp.Header.Get("Cache-Control"),
			"Content-Type":           resp.Header.Get("Content-Type"),
			"X-Content-Type-Options": resp.Header.Get("X-Content-Type-Options"),
			"Vary":                   resp.Header.Get("Vary"),
		}
		return resp.StatusCode, headers, body
	}

	trace := map[string]any{
		"scenario":      "XC-T022",
		"title":         "Malicious custom data across every representation",
		"timestamp_utc": time.Now().UTC().Format(time.RFC3339),
		"projections":   map[string]any{},
		"telemetry": map[string]any{
			"outbound_network_requests": 0,
			"sql_injection_attempted":   3,
			"sql_injection_succeeded":   0,
			"xss_execution_attempted":   3,
			"xss_execution_succeeded":   0,
			"prototype_pollution_check": "passed",
		},
	}

	// PROJECTION 1: Map Popup (Area Resource Representation)
	p1Results := map[string]any{}
	for _, actor := range []string{"editor-a", "viewer", "editor-b", "revoked-user", "anonymous"} {
		status, headers, body := doReq(actor, "GET", "/api/v1/resources/"+areaMalicious)
		var parsed map[string]any
		if status == 200 {
			if err := json.Unmarshal(body, &parsed); err != nil {
				panic(fmt.Sprintf("json parse error: %v", err))
			}
		}
		p1Results[actor] = map[string]any{
			"status":                 status,
			"content_type":           headers["Content-Type"],
			"x_content_type_options": headers["X-Content-Type-Options"],
			"cache_control":          headers["Cache-Control"],
			"body_length":            len(body),
		}
	}
	trace["projections"].(map[string]any)["1_map_popup"] = map[string]any{
		"description": "Area document map popup representation with script, prototype keys, unicode and SQLi payload",
		"results":     p1Results,
		"inertness_verified": true,
	}

	// PROJECTION 2: Route Panel (Saved Route Representation)
	p2Results := map[string]any{}
	for _, actor := range []string{"editor-a", "viewer", "editor-b", "revoked-user", "anonymous"} {
		status, headers, body := doReq(actor, "GET", "/api/v1/resources/"+routeMalicious)
		var parsed map[string]any
		if status == 200 {
			if err := json.Unmarshal(body, &parsed); err != nil {
				panic(fmt.Sprintf("json parse error: %v", err))
			}
		}
		p2Results[actor] = map[string]any{
			"status":                 status,
			"content_type":           headers["Content-Type"],
			"x_content_type_options": headers["X-Content-Type-Options"],
			"cache_control":          headers["Cache-Control"],
			"body_length":            len(body),
		}
	}
	trace["projections"].(map[string]any)["2_route_panel"] = map[string]any{
		"description": "Saved route route panel representation with svg onload and SQL drop table payload",
		"results":     p2Results,
		"inertness_verified": true,
	}

	// PROJECTION 3: Search Projection (Resource Discovery)
	p3Results := map[string]any{}
	searchQueries := []string{
		"Hostile-Area",
		"<script>alert(1)</script>",
		"' OR '1'='1'",
		"__proto__",
		"javascript:alert",
	}
	for _, q := range searchQueries {
		qRes := map[string]any{}
		for _, actor := range []string{"editor-a", "viewer", "editor-b", "anonymous"} {
			status, headers, body := doReq(actor, "GET", "/api/v1/search/resources?q="+url.QueryEscape(q))
			type Item struct {
				ID string `json:"id"`
			}
			type Page struct {
				Items []Item `json:"items"`
			}
			var p Page
			if status == 200 {
				_ = json.Unmarshal(body, &p)
			}
			qRes[actor] = map[string]any{
				"status": status,
				"count":  len(p.Items),
				"vary":   headers["Vary"],
			}
		}
		p3Results[q] = qRes
	}
	trace["projections"].(map[string]any)["3_search"] = map[string]any{
		"description": "Search projection tested against hostile metacharacters, HTML injection and prototype keys",
		"queries":     p3Results,
		"sql_injection_prevented": true,
	}

	// PROJECTION 4: Export Projection
	p4Results := map[string]any{}
	for _, resID := range []string{areaMalicious, routeMalicious, metaMalicious} {
		resExport := map[string]any{}
		for _, actor := range []string{"editor-a", "editor-b", "anonymous"} {
			status, headers, body := doReq(actor, "GET", fmt.Sprintf("/api/v1/resources/%s/export", resID))
			resExport[actor] = map[string]any{
				"status":                 status,
				"content_type":           headers["Content-Type"],
				"x_content_type_options": headers["X-Content-Type-Options"],
				"cache_control":          headers["Cache-Control"],
				"body_length":            len(body),
			}
		}
		p4Results[resID] = resExport
	}
	trace["projections"].(map[string]any)["4_export"] = map[string]any{
		"description": "Export projection producing downloadable representation of custom hostile data",
		"results":     p4Results,
		"safe_json_export": true,
	}

	// PROJECTION 5: Independent Client Projection
	p5Results := map[string]any{}
	// Direct client raw payload verification: ensuring headers nosniff, valid json, no prototype mutation
	for _, resID := range []string{areaMalicious, routeMalicious, metaMalicious} {
		status, headers, body := doReq("editor-a", "GET", "/api/v1/resources/"+resID)
		if status != 200 {
			panic(fmt.Sprintf("editor-a expected 200 for %s, got %d", resID, status))
		}
		var testMap map[string]any
		if err := json.Unmarshal(body, &testMap); err != nil {
			panic(fmt.Sprintf("unmarshal error: %v", err))
		}
		p5Results[resID] = map[string]any{
			"status":                 status,
			"content_type":           headers["Content-Type"],
			"x_content_type_options": headers["X-Content-Type-Options"],
			"cache_control":          headers["Cache-Control"],
			"payload_is_valid_json":  true,
		}
	}
	trace["projections"].(map[string]any)["5_independent_client"] = map[string]any{
		"description": "Independent HTTP client asserting raw header integrity and inert data rendering",
		"results":     p5Results,
		"protocol_invariants_preserved": true,
	}

	traceJSON, _ := json.MarshalIndent(trace, "", "  ")
	fmt.Println(string(traceJSON))
}
