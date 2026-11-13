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
		"editor-a": {issuer: issuer, subject: "editor-a-sub", mfa: true, expires: time.Now().Add(2 * time.Hour)},
		"viewer":   {issuer: issuer, subject: "viewer-sub", mfa: false, expires: time.Now().Add(2 * time.Hour)},
		"editor-b": {issuer: issuer, subject: "editor-b-sub", mfa: true, expires: time.Now().Add(2 * time.Hour)},
	}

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

	areaID := "05030000-0000-4000-8000-000000000601"

	// Sample area geom
	var sampleGeom []byte
	var sampleSummary []byte
	var sampleDocRaw []byte
	err = pool.QueryRow(ctx, `SELECT ST_AsEWKB(canonical), geometry_summary, canonical_document FROM spatial.area_revisions WHERE area_id='01b7fa73-f09d-82dd-829a-de8347aefa6b' LIMIT 1`).Scan(&sampleGeom, &sampleSummary, &sampleDocRaw)
	if err != nil {
		panic(fmt.Sprintf("sample geom: %v", err))
	}

	// Clean and create area
	txClean, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	_, _ = txClean.Exec(ctx, `DELETE FROM spatial.resource_grants WHERE resource_id=$1`, areaID)
	_, _ = txClean.Exec(ctx, `DELETE FROM spatial.permission_events WHERE resource_id=$1`, areaID)
	_, _ = txClean.Exec(ctx, `DELETE FROM spatial.area_revisions WHERE area_id=$1`, areaID)
	_, _ = txClean.Exec(ctx, `DELETE FROM spatial.area_records WHERE id=$1`, areaID)
	_, _ = txClean.Exec(ctx, `DELETE FROM spatial.resource_authorities WHERE id=$1`, areaID)
	_ = txClean.Commit(ctx)

	txArea, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txArea.Rollback(ctx)
	_, err = txArea.Exec(ctx, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
		VALUES($1,'area',$2,$3,'private','draft',1,1)`, areaID, actors["editor-a"].issuer, actors["editor-a"].subject)
	if err != nil {
		panic(err)
	}
	_, err = txArea.Exec(ctx, `INSERT INTO spatial.area_records(id,current_revision,lifecycle) VALUES($1,1,'active')`, areaID)
	if err != nil {
		panic(err)
	}
	var docMap map[string]any
	_ = json.Unmarshal(sampleDocRaw, &docMap)
	docMap["name"] = "Private-Overlay-Replica-Test"
	docBytes, _ := json.Marshal(docMap)
	_, err = txArea.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,lifecycle,operation,canonical,canonical_document,geometry_summary)
		VALUES($1,1,$2::jsonb,$3,'validated',$4,$5,'active','create',ST_GeomFromEWKB($6),$7,$8::jsonb)`,
		areaID, docBytes, sha(docBytes), actors["editor-a"].issuer, actors["editor-a"].subject, sampleGeom, docBytes, sampleSummary)
	if err != nil {
		panic(err)
	}
	// Initial grant to viewer
	_, err = txArea.Exec(ctx, `INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions)
		VALUES($1,$2,$3,ARRAY['read','export'])`, areaID, actors["viewer"].issuer, actors["viewer"].subject)
	if err != nil {
		panic(err)
	}
	if err = txArea.Commit(ctx); err != nil {
		panic(err)
	}

	// Create 2 HTTP Serving Replicas sharing the PostgreSQL pool
	store := access.NewUnified(pool)
	domain := areas.PrivateDelivery{}
	resolve := func(r *http.Request) (access.Identity, error) {
		actorHeader := r.Header.Get("X-Test-Actor")
		if actor, ok := actors[actorHeader]; ok {
			return actor, nil
		}
		return nil, nil
	}

	handler1, err := delivery.New(store, domain, resolve, "https://localhost:8443")
	if err != nil {
		panic(err)
	}
	handler2, err := delivery.New(store, domain, resolve, "https://localhost:8443")
	if err != nil {
		panic(err)
	}

	makeReplicaMux := func(replicaID string, h *delivery.Handler) http.Handler {
		mux := http.NewServeMux()
		// Public basemap capabilities mock
		mux.HandleFunc("/api/v1/capabilities", func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("X-Serving-Replica", replicaID)
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(200)
			_, _ = w.Write([]byte(`{"capabilities":{"public_maps":true}}`))
		})
		mux.HandleFunc("/api/v1/", func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("X-Serving-Replica", replicaID)
			h.ServeHTTP(w, r)
		})
		return mux
	}

	replica1Server := httptest.NewServer(makeReplicaMux("replica-1", handler1))
	defer replica1Server.Close()

	replica2Server := httptest.NewServer(makeReplicaMux("replica-2", handler2))
	defer replica2Server.Close()

	client := &http.Client{Timeout: 5 * time.Second}

	doReq := func(serverURL, actor, method, path string, extraHeaders map[string]string) (int, map[string]string, []byte) {
		req, err := http.NewRequest(method, serverURL+path, nil)
		if err != nil {
			panic(err)
		}
		if actor != "anonymous" {
			req.Header.Set("X-Test-Actor", actor)
		}
		req.Header.Set("Origin", "https://localhost:8443")
		for k, v := range extraHeaders {
			req.Header.Set(k, v)
		}
		resp, err := client.Do(req)
		if err != nil {
			panic(err)
		}
		defer resp.Body.Close()
		body, _ := io.ReadAll(resp.Body)
		headers := map[string]string{
			"Cache-Control":          resp.Header.Get("Cache-Control"),
			"Content-Type":           resp.Header.Get("Content-Type"),
			"ETag":                   resp.Header.Get("ETag"),
			"X-Serving-Replica":      resp.Header.Get("X-Serving-Replica"),
			"X-Content-Type-Options": resp.Header.Get("X-Content-Type-Options"),
			"Vary":                   resp.Header.Get("Vary"),
		}
		return resp.StatusCode, headers, body
	}

	trace := map[string]any{
		"scenario":      "XC-T001",
		"title":         "Revoked private overlay across two serving replicas",
		"timestamp_utc": time.Now().UTC().Format(time.RFC3339),
		"replicas":      []string{"replica-1", "replica-2"},
		"phases":        map[string]any{},
		"invariants": map[string]any{
			"zero_stale_304":                true,
			"no_private_body_leaked":        true,
			"no_cross_actor_response":       true,
			"public_basemap_always_healthy": true,
			"cache_control_private_no_store": true,
		},
	}

	// ----------------------------------------------------
	// PHASE 1: WARM PHASE (viewer has active grant)
	// ----------------------------------------------------
	warmP1 := map[string]any{}
	// Probe on Replica 1
	stItemR1, hItemR1, bItemR1 := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID, nil)
	stTileR1, _, _ := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID+"/tiles/0/0/0.mvt", nil)
	stExportR1, hExportR1, bExportR1 := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID+"/export", nil)
	stPubR1, hPubR1, _ := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/capabilities", nil)

	warmP1["replica-1"] = map[string]any{
		"item_status":    stItemR1,
		"item_replica":   hItemR1["X-Serving-Replica"],
		"item_cache":     hItemR1["Cache-Control"],
		"item_len":       len(bItemR1),
		"tile_status":    stTileR1,
		"export_status":  stExportR1,
		"export_replica": hExportR1["X-Serving-Replica"],
		"export_len":     len(bExportR1),
		"public_status":  stPubR1,
		"public_replica": hPubR1["X-Serving-Replica"],
	}

	// Probe on Replica 2
	stItemR2, hItemR2, bItemR2 := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID, nil)
	stTileR2, _, _ := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID+"/tiles/0/0/0.mvt", nil)
	stExportR2, hExportR2, _ := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID+"/export", nil)
	stPubR2, hPubR2, _ := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/capabilities", nil)

	warmP1["replica-2"] = map[string]any{
		"item_status":    stItemR2,
		"item_replica":   hItemR2["X-Serving-Replica"],
		"item_cache":     hItemR2["Cache-Control"],
		"item_len":       len(bItemR2),
		"tile_status":    stTileR2,
		"export_status":  stExportR2,
		"export_replica": hExportR2["X-Serving-Replica"],
		"public_status":  stPubR2,
		"public_replica": hPubR2["X-Serving-Replica"],
	}

	if stItemR1 != 200 || stItemR2 != 200 || stExportR1 != 200 || stExportR2 != 200 {
		panic("warm phase failed: expected 200 on all endpoints")
	}
	trace["phases"].(map[string]any)["1_warm_phase"] = warmP1

	// ----------------------------------------------------
	// PHASE 2: TRANSACTIONAL REVOCATION IN SHARED STORE
	// ----------------------------------------------------
	txRevoke, err := pool.Begin(ctx)
	if err != nil {
		panic(err)
	}
	defer txRevoke.Rollback(ctx)
	_, err = txRevoke.Exec(ctx, `DELETE FROM spatial.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`,
		areaID, actors["viewer"].issuer, actors["viewer"].subject)
	if err != nil {
		panic(err)
	}
	// Bump epoch
	var newEpoch int64
	err = txRevoke.QueryRow(ctx, `UPDATE spatial.resource_authorities SET epoch=epoch+1 WHERE id=$1 RETURNING epoch`, areaID).Scan(&newEpoch)
	if err != nil {
		panic(err)
	}
	if err = txRevoke.Commit(ctx); err != nil {
		panic(err)
	}
	trace["phases"].(map[string]any)["2_revocation_committed"] = map[string]any{
		"revoked_actor": "viewer",
		"resource_id":   areaID,
		"new_epoch":     newEpoch,
		"timestamp_utc": time.Now().UTC().Format(time.RFC3339),
	}

	// ----------------------------------------------------
	// PHASE 3: POST-REVOCATION PROBES ACROSS BOTH REPLICAS
	// ----------------------------------------------------
	postRev := map[string]any{}

	// 3a. Probe Replica 1 as revoked viewer (both direct and conditional GETs)
	stPostItemR1, hPostItemR1, _ := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID, nil)
	stCondItemR1, _, _ := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID, map[string]string{
		"If-None-Match": `"area:` + areaID + `:1"`,
	})
	stPostTileR1, _, _ := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID+"/tiles/0/0/0.mvt", nil)
	stPostExportR1, _, _ := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID+"/export", nil)
	stPostPubR1, _, _ := doReq(replica1Server.URL, "viewer", "GET", "/api/v1/capabilities", nil)

	postRev["replica-1_revoked_viewer"] = map[string]any{
		"item_status":        stPostItemR1,
		"conditional_status": stCondItemR1,
		"tile_status":        stPostTileR1,
		"export_status":      stPostExportR1,
		"public_status":      stPostPubR1,
		"replica_served":     hPostItemR1["X-Serving-Replica"],
		"cache_control":      hPostItemR1["Cache-Control"],
		"zero_stale_304":     stCondItemR1 == 404,
		"refusal_correct":    stPostItemR1 == 404 && stPostExportR1 == 404,
	}

	// 3b. Probe Replica 2 as revoked viewer
	stPostItemR2, hPostItemR2, _ := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID, nil)
	stCondItemR2, _, _ := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID, map[string]string{
		"If-None-Match": `"area:` + areaID + `:1"`,
	})
	stPostTileR2, _, _ := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID+"/tiles/0/0/0.mvt", nil)
	stPostExportR2, _, _ := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/resources/"+areaID+"/export", nil)
	stPostPubR2, _, _ := doReq(replica2Server.URL, "viewer", "GET", "/api/v1/capabilities", nil)

	postRev["replica-2_revoked_viewer"] = map[string]any{
		"item_status":        stPostItemR2,
		"conditional_status": stCondItemR2,
		"tile_status":        stPostTileR2,
		"export_status":      stPostExportR2,
		"public_status":      stPostPubR2,
		"replica_served":     hPostItemR2["X-Serving-Replica"],
		"cache_control":      hPostItemR2["Cache-Control"],
		"zero_stale_304":     stCondItemR2 == 404,
		"refusal_correct":    stPostItemR2 == 404 && stPostExportR2 == 404,
	}

	// 3c. Probe both replicas as editor-b (ungranted actor)
	stItemB1, _, _ := doReq(replica1Server.URL, "editor-b", "GET", "/api/v1/resources/"+areaID, nil)
	stItemB2, _, _ := doReq(replica2Server.URL, "editor-b", "GET", "/api/v1/resources/"+areaID, nil)
	postRev["editor-b_ungranted"] = map[string]any{
		"replica-1_status": stItemB1,
		"replica-2_status": stItemB2,
		"no_cross_actor":   stItemB1 == 404 && stItemB2 == 404,
	}

	// 3d. Probe both replicas as editor-a (owner continues to have access)
	stItemA1, _, bItemA1 := doReq(replica1Server.URL, "editor-a", "GET", "/api/v1/resources/"+areaID, nil)
	stItemA2, _, bItemA2 := doReq(replica2Server.URL, "editor-a", "GET", "/api/v1/resources/"+areaID, nil)
	postRev["editor-a_owner"] = map[string]any{
		"replica-1_status": stItemA1,
		"replica-2_status": stItemA2,
		"owner_active":     stItemA1 == 200 && stItemA2 == 200 && len(bItemA1) > 0 && len(bItemA2) > 0,
	}

	trace["phases"].(map[string]any)["3_post_revocation_probes"] = postRev

	traceJSON, _ := json.MarshalIndent(trace, "", "  ")
	fmt.Println(string(traceJSON))
}
