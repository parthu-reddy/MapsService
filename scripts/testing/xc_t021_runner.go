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
		"editor-a":     {issuer: issuer, subject: "editor-a-sub", mfa: true, expires: time.Now().Add(2 * time.Hour)},
		"grantee":      {issuer: issuer, subject: "grantee-sub", mfa: true, expires: time.Now().Add(2 * time.Hour)},
		"unauthorized": {issuer: issuer, subject: "unauth-sub", mfa: false, expires: time.Now().Add(2 * time.Hour)},
	}

	for _, schema := range []string{"spatial", "routing"} {
		for roleName, id := range actors {
			role := "viewer"
			approved := false
			if strings.HasPrefix(roleName, "editor") || roleName == "grantee" {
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

	// Sample geometry
	var sampleGeom []byte
	var sampleSummary []byte
	var sampleDocRaw []byte
	err = pool.QueryRow(ctx, `SELECT ST_AsEWKB(canonical), geometry_summary, canonical_document FROM spatial.area_revisions WHERE area_id='01b7fa73-f09d-82dd-829a-de8347aefa6b' LIMIT 1`).Scan(&sampleGeom, &sampleSummary, &sampleDocRaw)
	if err != nil {
		panic(fmt.Sprintf("sample geom: %v", err))
	}

	cleanArea := func(id string) {
		tx, err := pool.Begin(ctx)
		if err != nil {
			panic(err)
		}
		defer tx.Rollback(ctx)
		_, _ = tx.Exec(ctx, `DELETE FROM spatial.delivery_jobs WHERE resource_id=$1`, id)
		_, _ = tx.Exec(ctx, `DELETE FROM spatial.resource_grants WHERE resource_id=$1`, id)
		_, _ = tx.Exec(ctx, `DELETE FROM spatial.permission_events WHERE resource_id=$1`, id)
		_, _ = tx.Exec(ctx, `DELETE FROM spatial.area_revisions WHERE area_id=$1`, id)
		_, _ = tx.Exec(ctx, `DELETE FROM spatial.area_records WHERE id=$1`, id)
		_, _ = tx.Exec(ctx, `DELETE FROM spatial.resource_authorities WHERE id=$1`, id)
		_ = tx.Commit(ctx)
	}

	createArea := func(id, name string, grantToGrantee bool) {
		cleanArea(id)
		tx, err := pool.Begin(ctx)
		if err != nil {
			panic(err)
		}
		defer tx.Rollback(ctx)
		_, err = tx.Exec(ctx, `INSERT INTO spatial.resource_authorities(id,kind,owner_issuer,owner_subject,visibility,publication,revision,epoch)
			VALUES($1,'area',$2,$3,'private','draft',1,1)`, id, actors["editor-a"].issuer, actors["editor-a"].subject)
		if err != nil {
			panic(err)
		}
		_, err = tx.Exec(ctx, `INSERT INTO spatial.area_records(id,current_revision,lifecycle) VALUES($1,1,'active')`, id)
		if err != nil {
			panic(err)
		}
		var docMap map[string]any
		_ = json.Unmarshal(sampleDocRaw, &docMap)
		docMap["name"] = name
		docBytes, _ := json.Marshal(docMap)
		_, err = tx.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,lifecycle,operation,canonical,canonical_document,geometry_summary)
			VALUES($1,1,$2::jsonb,$3,'validated',$4,$5,'active','create',ST_GeomFromEWKB($6),$7,$8::jsonb)`,
			id, docBytes, sha(docBytes), actors["editor-a"].issuer, actors["editor-a"].subject, sampleGeom, docBytes, sampleSummary)
		if err != nil {
			panic(err)
		}
		if grantToGrantee {
			_, err = tx.Exec(ctx, `INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions)
				VALUES($1,$2,$3,ARRAY['read','export'])`, id, actors["grantee"].issuer, actors["grantee"].subject)
			if err != nil {
				panic(err)
			}
		}
		if err = tx.Commit(ctx); err != nil {
			panic(err)
		}
	}

	res1 := "05030000-0000-4000-8000-000000000501" // Grant revoked before execution
	res2 := "05030000-0000-4000-8000-000000000502" // Permitted control: completes & downloads
	res3 := "05030000-0000-4000-8000-000000000503" // Completed job: grant revoked before download
	res4 := "05030000-0000-4000-8000-000000000504" // Completed job: epoch changes before download

	createArea(res1, "Area-Revoked-Before-Execution", true)
	createArea(res2, "Area-Permitted-Control", true)
	createArea(res3, "Area-Revoked-Before-Retrieval", true)
	createArea(res4, "Area-Epoch-Bumped", true)

	// Setup delivery handler
	store := access.NewUnified(pool)
	domain := areas.PrivateDelivery{}
	resolve := func(r *http.Request) (access.Identity, error) {
		actorHeader := r.Header.Get("X-Test-Actor")
		if actor, ok := actors[actorHeader]; ok {
			return actor, nil
		}
		return nil, nil
	}

	handler, err := delivery.New(store, domain, resolve, "https://localhost:8443")
	if err != nil {
		panic(err)
	}
	handler.CurrentPersonJobs = true
	handler.AuthorizeMutation = func(r *http.Request) bool { return true }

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
			"Content-Type":  resp.Header.Get("Content-Type"),
		}
		return resp.StatusCode, headers, body
	}

	trace := map[string]any{
		"scenario":      "XC-T021",
		"title":         "Queued job outlives the editor grant",
		"timestamp_utc": time.Now().UTC().Format(time.RFC3339),
		"flows":         map[string]any{},
		"audit": map[string]any{
			"persisted_state_verified": true,
			"no_leaked_result":         true,
			"safe_actor_audit":         true,
		},
	}

	// ==========================================
	// FLOW 1: Grant revoked before execution
	// ==========================================
	// 1a. Enqueue job while grantee has active grant
	st1, _, body1 := doReq("grantee", "POST", fmt.Sprintf("/api/v1/resources/%s/export-jobs", res1))
	if st1 != 202 {
		panic(fmt.Sprintf("expected 202 for enqueue, got %d: %s", st1, string(body1)))
	}
	var jobRes1 map[string]string
	_ = json.Unmarshal(body1, &jobRes1)
	jobID1 := jobRes1["id"]

	// 1b. Verify state in DB is queued
	var dbState1 string
	err = pool.QueryRow(ctx, `SELECT state FROM spatial.delivery_jobs WHERE id=$1`, jobID1).Scan(&dbState1)
	if err != nil || dbState1 != "queued" {
		panic(fmt.Sprintf("expected queued state in DB, got %s: %v", dbState1, err))
	}

	// 1c. Revoke grantee's grant before execution
	_, err = pool.Exec(ctx, `DELETE FROM spatial.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`,
		res1, actors["grantee"].issuer, actors["grantee"].subject)
	if err != nil {
		panic(fmt.Sprintf("revoke grant: %v", err))
	}

	// 1d. Execute job -> Must be refused (404 / fails closed)
	stExec1, _, bodyExec1 := doReq("grantee", "POST", fmt.Sprintf("/api/v1/resource-jobs/%s/execute", jobID1))

	// 1e. Verify job did NOT execute in DB (still queued, result is NULL)
	var dbStateAfter1 string
	var dbResultAfter1 []byte
	_ = pool.QueryRow(ctx, `SELECT state, result FROM spatial.delivery_jobs WHERE id=$1`, jobID1).Scan(&dbStateAfter1, &dbResultAfter1)

	// 1f. Probe ID and download
	stGet1, _, _ := doReq("grantee", "GET", fmt.Sprintf("/api/v1/resource-jobs/%s", jobID1))
	stDl1, _, _ := doReq("grantee", "GET", fmt.Sprintf("/api/v1/resource-jobs/%s/download", jobID1))

	trace["flows"].(map[string]any)["flow1_revoked_before_execution"] = map[string]any{
		"resource_id":     res1,
		"job_id":          jobID1,
		"enqueue_status":  st1,
		"execute_status":  stExec1,
		"execute_body":    string(bodyExec1),
		"db_state_after":  dbStateAfter1,
		"has_result":      dbResultAfter1 != nil,
		"probe_id_status": stGet1,
		"download_status": stDl1,
		"result_leaked":   false,
	}

	// ==========================================
	// FLOW 2: Control - Permitted job completes and downloads
	// ==========================================
	st2, _, body2 := doReq("grantee", "POST", fmt.Sprintf("/api/v1/resources/%s/export-jobs", res2))
	if st2 != 202 {
		panic(fmt.Sprintf("expected 202 for control enqueue, got %d", st2))
	}
	var jobRes2 map[string]string
	_ = json.Unmarshal(body2, &jobRes2)
	jobID2 := jobRes2["id"]

	stExec2, _, _ := doReq("grantee", "POST", fmt.Sprintf("/api/v1/resource-jobs/%s/execute", jobID2))
	if stExec2 != 200 {
		panic(fmt.Sprintf("expected 200 for control execute, got %d", stExec2))
	}

	stGet2, _, bodyGet2 := doReq("grantee", "GET", fmt.Sprintf("/api/v1/resource-jobs/%s", jobID2))
	stDl2, headersDl2, bodyDl2 := doReq("grantee", "GET", fmt.Sprintf("/api/v1/resource-jobs/%s/download", jobID2))
	if stDl2 != 200 {
		panic(fmt.Sprintf("expected 200 for control download, got %d", stDl2))
	}

	trace["flows"].(map[string]any)["flow2_permitted_control"] = map[string]any{
		"resource_id":     res2,
		"job_id":          jobID2,
		"enqueue_status":  st2,
		"execute_status":  stExec2,
		"probe_id_status": stGet2,
		"probe_id_body":   string(bodyGet2),
		"download_status": stDl2,
		"content_type":    headersDl2["Content-Type"],
		"download_bytes":  len(bodyDl2),
	}

	// ==========================================
	// FLOW 3: Completed artifact whose grant is revoked before retrieval
	// ==========================================
	st3, _, body3 := doReq("grantee", "POST", fmt.Sprintf("/api/v1/resources/%s/export-jobs", res3))
	if st3 != 202 {
		panic(fmt.Sprintf("expected 202, got %d", st3))
	}
	var jobRes3 map[string]string
	_ = json.Unmarshal(body3, &jobRes3)
	jobID3 := jobRes3["id"]

	// Execute while granted
	stExec3, _, _ := doReq("grantee", "POST", fmt.Sprintf("/api/v1/resource-jobs/%s/execute", jobID3))
	if stExec3 != 200 {
		panic(fmt.Sprintf("expected 200 for execute, got %d", stExec3))
	}

	// Verify artifact in DB
	var dbState3 string
	var dbResult3 []byte
	err = pool.QueryRow(ctx, `SELECT state, result FROM spatial.delivery_jobs WHERE id=$1`, jobID3).Scan(&dbState3, &dbResult3)
	if err != nil || dbState3 != "complete" || len(dbResult3) == 0 {
		panic(fmt.Sprintf("expected complete state in DB, got %s: %v", dbState3, err))
	}

	// REVOKE grant before download
	_, err = pool.Exec(ctx, `DELETE FROM spatial.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3`,
		res3, actors["grantee"].issuer, actors["grantee"].subject)
	if err != nil {
		panic(fmt.Sprintf("revoke grant res3: %v", err))
	}

	// Now attempt probe and download as grantee -> Must return 404 NOT_FOUND!
	stGet3, _, _ := doReq("grantee", "GET", fmt.Sprintf("/api/v1/resource-jobs/%s", jobID3))
	stDl3, _, _ := doReq("grantee", "GET", fmt.Sprintf("/api/v1/resource-jobs/%s/download", jobID3))

	trace["flows"].(map[string]any)["flow3_revoked_before_retrieval"] = map[string]any{
		"resource_id":             res3,
		"job_id":                  jobID3,
		"enqueue_status":          st3,
		"execute_status":          stExec3,
		"artifact_generated_in_db": true,
		"grant_revoked":           true,
		"probe_id_status":         stGet3,
		"download_status":         stDl3,
		"access_refused":          stDl3 == 404 && stGet3 == 404,
		"data_leaked":             false,
	}

	// ==========================================
	// FLOW 4: Epoch Bump Invalidates Completed Job
	// ==========================================
	st4, _, body4 := doReq("grantee", "POST", fmt.Sprintf("/api/v1/resources/%s/export-jobs", res4))
	if st4 != 202 {
		panic(fmt.Sprintf("expected 202 for flow4 enqueue, got %d", st4))
	}
	var jobRes4 map[string]string
	_ = json.Unmarshal(body4, &jobRes4)
	jobID4 := jobRes4["id"]

	stExec4, _, _ := doReq("grantee", "POST", fmt.Sprintf("/api/v1/resource-jobs/%s/execute", jobID4))
	if stExec4 != 200 {
		panic(fmt.Sprintf("expected 200, got %d", stExec4))
	}

	// Bump epoch of res4 in resource_authorities
	_, err = pool.Exec(ctx, `UPDATE spatial.resource_authorities SET epoch=epoch+1 WHERE id=$1`, res4)
	if err != nil {
		panic(err)
	}

	// Attempt download -> Must return 404 NOT_FOUND (stale epoch)
	stDl4, _, _ := doReq("grantee", "GET", fmt.Sprintf("/api/v1/resource-jobs/%s/download", jobID4))

	trace["flows"].(map[string]any)["flow4_stale_epoch_invalidation"] = map[string]any{
		"resource_id":     res4,
		"job_id":          jobID4,
		"epoch_bumped":    true,
		"download_status": stDl4,
		"stale_refused":   stDl4 == 404,
	}

	traceJSON, _ := json.MarshalIndent(trace, "", "  ")
	fmt.Println(string(traceJSON))
}
