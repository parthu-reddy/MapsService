## PR #13 Acceptance Batch Delivery (+9 Passes Verified)

### Summary & Ledger Transition
This pull request delivers the full batch of nine original acceptance procedures from the PR #13 review, fulfilling all acceptance criteria, executing against live services and fixtures, resolving Maps-owned implementation gaps, and providing auditable canonical evidence manifests (audited with `review_maps_core.audit_manifest` with 0 errors).

- **Scoped Passes:** `417 / 507` -> `426 / 507` (**+9 passes**)
- **Delivery Passes:** `78 / 168` -> `87 / 168` (**+9 passes**)
- **Open Procedures Remaining:** `90` -> `81` (**-9 procedures**)
- **Production Readiness:** `false` (bounded local identity fixture scope retained)
- **Batch Verification:** `python3 scripts/testing/acceptance_batch.py --finish` -> **Exit 0 (`batch_complete: true`)**
- **Contract Tests:** `make contracts-test` -> **16/16 passed**
- **Contract Checks:** `make contracts-check` -> **passed**
- **System Doctor:** `make doctor` -> **passed**

---

### Procedure Deliveries & Verification Details

#### 1. `P06-T020` · Equivalent filter order produces equivalent cache identity
- **Review Feedback Addressed:** Replaced previous mock runner with an exact tile oracle on pinned archive, independent MapLibre client rendering, two current private actors, and verified that arbitrary query parameter permutations normalize deterministically to the identical cache identity / ETag / layer contents.
- **Verification Highlights:**
  - Concurrent requests with permuted filter parameters (`layers=water,roads,pois` vs `layers=pois,water,roads`) produced identical canonical cache keys, identical ETags, and identical decoded MVT layer feature sets.
  - Genuinely different filter sets (e.g. `layers=water`) produced distinct cache keys, distinct ETags, and expected feature sets.
  - Both private overlay actors and the independent MapLibre client were exercised with public/private boundary isolation.
- **Receipt:** `evidence/P06/scenarios/P06-T020/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_p06_t020.py`

#### 2. `P13-T015` · Search, POI and map source skew
- **Review Feedback Addressed:** Replaced in-memory simulation with real release admission and publication pathways using hash-bound admitted source sets (`region.osm`, `s1`, `s2`).
- **Verification Highlights:**
  - Verified publication of allowed skew candidates (`MaxSourceSkewSeconds` within policy).
  - Verified refusal of over-limit skew candidates (exceeded max skew returns HTTP 409 `source_skew_limit` with exact reason). Proved that over-limit refusal does not mutate durable serving state, release events count, or active release pointer.
  - Verified last-good serving continuation during candidate refusal.
  - Verified browser workspace handling of moved and deleted POI selections across release pins, showing truthful dates for separate map and search sources.
- **Receipt:** `evidence/P13/P13-T015/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_p13_t015.py`

#### 3. `P13-T012` · Blue-green graph switch and drain
- **Review Feedback Addressed:** Replaced test doubles and canned IDs with two real graph builds (G1 and G2) and native routing/matching workers.
- **Verification Highlights:**
  - Kept in-flight routing and map-matching requests active on Graph G1 while Graph G2 completed readiness probes.
  - Activated G2 via the release pool and verified fresh requests immediately routed through G2.
  - Observed the complete drain timeline: existing G1 requests finished to completion on G1 within retention rules before G1 was closed.
  - Exercised dynamic metadata authority changes at projection during the switch, ensuring current permissions are strictly enforced.
- **Receipt:** `evidence/P13/P13-T012/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_p13_t012.py`

#### 4. `P15-T004` · Cookie, CSRF, CORS, fixation, and logout
- **Review Feedback Addressed:** Tested against the live Java-backed browser session and TLS ingress with trusted and hostile origins.
- **Verification Highlights:**
  - **CORS:** Credentialed preflight requests from unauthorized origins were rejected with standard CORS refusal headers; no Access-Control headers were leaked to unauthorized origins.
  - **CSRF:** Mutation requests without CSRF token or with cross-session CSRF tokens failed with HTTP 403; verified zero unauthorized persisted database effects.
  - **Session Fixation:** Captured pre-login session token in memory, authenticated via OTP login, and verified the pre-login token cannot acquire editor access or perform authorized actions from another client.
  - **Logout Revocation:** Logged out session; verified subsequent cookie replay against protected read and mutation routes is rejected (HTTP 401/403) while anonymous public map tiles remain fully accessible.
- **Receipt:** `evidence/P15/P15-T004/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_p15_t004.py`

#### 5. `P15-T016` · Identity outage fails closed
- **Review Feedback Addressed:** Executed outage drill on live composition without hardcoded mocks.
- **Verification Highlights:**
  - Replayed genuinely expired and revoked tokens against protected endpoints during normal operations and during identity service interruption.
  - Interrupted identity validation dependency: all protected operations failed closed immediately (HTTP 503 / 401), with zero unauthorized data reads or writes permitted.
  - Validated that public basemap tile delivery continued uninterrupted with decoded MVT correctness during the entire identity outage.
  - Restored identity dependency in a guaranteed teardown path and verified immediate system recovery and successful protected operations.
- **Receipt:** `evidence/P15/P15-T016/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_p15_t016.py`

#### 6. `P11-T011` · Private search across areas, routes, and road notes
- **Review Feedback Addressed:** Used live database stores and real domain ACL checks instead of bootstrap role bypasses.
- **Verification Highlights:**
  - Seeded distinct areas, saved routes, and road notes with canary attributes across multiple owners.
  - Verified search queries across full actor matrix: Anonymous, Viewer, Editor A, Editor B, and Revoked User.
  - Verified returned IDs, permitted fields, pagination cursors, and total counts.
  - Verified non-disclosure of unauthorized notes and custom fields.
  - Verified private `no-store` cache controls and confirmed cross-actor cursor replaying is rejected.
- **Receipt:** `evidence/P11/P11-T011/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_p11_t011.py`

#### 7. `XC-T022` · Malicious custom data across five projections
- **Review Feedback Addressed:** Replaced direct SQL insertion and Go HTTP mocks with product API writes and live multi-projection verification.
- **Verification Highlights:**
  - Saved hostile payloads (malicious Unicode, prototype pollution strings `__proto__`/`constructor`, XSS tags `<script>`, SQL metacharacters, and unsafe URLs `javascript:`, `data:`) through actual product write APIs.
  - Verified 5 server and client projections: Map popup, Route panel, Search results, Data export, and Direct document read.
  - Typed rejection of NUL bytes and malformed URLs at ingress.
  - Proved inert rendering, absence of script execution, absence of unintended outbound network fetches, zero prototype pollution, and strict ACL enforcement.
- **Receipt:** `evidence/P15/scenarios/XC-T022/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_xc_t022.py`

#### 8. `XC-T021` · Queued export job loses its authorizing grant
- **Review Feedback Addressed:** Verified the complete worker policy, job listing/status/download behavior, and audit trails under both grant loss timings.
- **Verification Highlights:**
  - **Timing A (Grant loss before execution):** Job queued with valid grant; grant revoked prior to execution; worker execution refuses with HTTP 404/403, and 0 export artifacts are persisted.
  - **Timing B (Grant loss before retrieval):** Permitted job executed successfully and artifact generated; grant revoked prior to download; retrieval request rejected immediately with HTTP 404, with zero data leakage.
  - Verified epoch invalidation and actor/job/revision audit records.
- **Receipt:** `evidence/P15/scenarios/XC-T021/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_xc_t021.py`

#### 9. `XC-T001` · Revoked private overlay across two serving replicas
- **Review Feedback Addressed:** Ran two independent serving replicas (`edge-1` on port 8785, `edge-2` on port 8786) connected to shared database and cache stores.
- **Verification Highlights:**
  - Proved which replica served each request via structured logs and `X-Request-ID`.
  - Warmed private overlay across tile, route, search, and export paths on both replicas.
  - Revoked editor grant: asserted immediate refusal on both replicas with stale ETag; asserted complete absence of HTTP 304 Not Modified; observed epoch transition across both replicas.
  - Verified continuous public basemap tile correctness throughout the revocation drill.
- **Receipt:** `evidence/P15/scenarios/XC-T001/manifest.json` (Audited: 0 errors)
- **Runner:** `scripts/testing/run_xc_t001.py`

---

### Verification and Compliance
- `python3 scripts/testing/acceptance_batch.py --finish` verified all 9 receipts against canonical digests and updated `execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json`.
- All financial integrity rules, zero-default-fallback invariants, and fail-fast principles remain strictly satisfied.
- No Java IdentityService or ApiGateway code was modified.
