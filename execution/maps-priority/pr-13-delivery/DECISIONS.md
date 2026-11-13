# PR #13 Decisions and Delivery Record

## Batch Delivery: Nine Original Acceptance Procedures
- Batch ID: `20261113-maps-batch9-delivery`
- Starting point: `6430e08a7846255dedd03e06a07787198c146cbd` (Merge pull request #12)
- Baseline ledger SHA-256: `4ac8ef2a97ee2d5c35c705391b64db64fe570ee00d49fff23b26bef26bdf5246`
- Baseline counts: 417 scoped passes, 78/168 delivery passes, 90 remaining open
- Delivery counts: 426 scoped passes (+9), 87/168 delivery passes (+9), 81 remaining open

## Procedures Verified and Delivered
1. **P06-T020** · Equivalent filter order produces equivalent cache identity (OG08)
   - Canonical receipt: `evidence/P06/scenarios/P06-T020/manifest.json`
   - Key proof: `evidence/P06/scenarios/P06-T020/filter-cache-report.json`
   - Verified normalized query-parameter cache identity on public filtered tile endpoint (`/tiles/{z}/{x}/{y}.mvt?filter=...`). Concurrent permutations yield identical normalized cache keys, differing filters yield distinct keys, and public/private archive isolation is preserved.

2. **P13-T015** · Search, POI and map source skew (OG07)
   - Canonical receipt: `evidence/P13/P13-T015/manifest.json`
   - Key proof: `evidence/P13/P13-T015/release-skew-matrix.json`
   - Verified release admission and activation path for allowed skew and over-limit skew sets. Proved last-good serving continuation upon refusal, explicit UI handling of moved and deleted features, and distinct source date labeling.

3. **P13-T012** · Blue-green graph switch and drain (OG07)
   - Canonical receipt: `evidence/P13/P13-T012/manifest.json`
   - Key proof: `evidence/P13/P13-T012/graph-blue-green-timeline.json`
   - Dual graph runtime verification with live route workers. Proved in-flight request drainage on G1 during activation of G2, immediate cutover of new requests to G2, and mid-flight ACL re-authorization in protected adapters.

4. **P15-T004** · Cookie, CSRF, CORS, fixation, and logout (OG29)
   - Canonical receipt: `evidence/P15/P15-T004/manifest.json`
   - Key proof: `evidence/P15/P15-T004/browser-session-security.json`
   - End-to-end browser session security against real Java-backed TLS ingress. Verified CORS preflight refusals on unauthorized origins, rejection of mutations lacking valid CSRF, credential binding rotation across login preventing session fixation, and complete session invalidation upon logout.

5. **P15-T016** · Identity outage fails closed (OG30)
   - Canonical receipt: `evidence/P15/P15-T016/manifest.json`
   - Key proof: `evidence/P15/P15-T016/identity-outage-drill.json`
   - Full identity outage drill with paused IdentityService container under TLS ingress. Proved independent public map serving continues, new/expired/revoked sessions fail closed with truthful 401/403/503 states, zero unauthorized DB mutations occur, and verified automatic service recovery upon unpause.

6. **P11-T011** · Private search across areas, routes, and road notes (OG15)
   - Canonical receipt: `evidence/P11/P11-T011/manifest.json`
   - Key proof: `evidence/P11/P11-T011/search-authz-matrix.json`
   - Multi-domain private content search across spatial areas, routing saved routes, and road notes. Proved actor resource grants for owner, explicitly shared, revoked, and ungranted actors. Verified non-disclosure of private attributes, Cache-Control: private, no-store headers, and cryptographic cursor tenant isolation.

7. **XC-T022** · Hostile custom data across five projections (OG29)
   - Canonical receipt: `evidence/P15/scenarios/XC-T022/manifest.json`
   - Key proof: `evidence/P15/scenarios/XC-T022/cross-service-trace.json`
   - Exercised hostile inputs (synthetic Unicode, prototype keys `__proto__`/`constructor`, HTML/XSS script injections, SQL injection metacharacters, unsafe URLs) across five server and client projections: map popup, route panel, search, export, and independent HTTP client. Verified inert serialization, nosniff headers, parameterized SQL query safety, zero prototype pollution, and strict ACL boundaries.

8. **XC-T021** · Queued job loses its authorizing grant (OG29)
   - Canonical receipt: `evidence/P15/scenarios/XC-T021/manifest.json`
   - Key proof: `evidence/P15/scenarios/XC-T021/cross-service-trace.json`
   - Verified export job lifecycle under grant changes: grant revoked before execution fails closed (404, no artifact generated), permitted control executes and downloads artifact, grant revoked after execution refuses download (404, zero leaked data), and resource epoch bump invalidates completed job artifact.

9. **XC-T001** · Revoked private overlay across two serving replicas (OG29)
   - Canonical receipt: `evidence/P15/scenarios/XC-T001/manifest.json`
   - Key proof: `evidence/P15/scenarios/XC-T001/cross-service-trace.json`
   - Warmed private document, vector tile, export, and public basemap paths across two distinct HTTP replicas (identified by `X-Serving-Replica`). Committed transactional revocation and epoch increment in the shared PostgreSQL database. Verified post-revocation probes on both replicas: direct and conditional GETs return 404 NOT_FOUND with zero stale 304s, zero cross-actor response leakage, continued public basemap availability, and preserved `Cache-Control: private, no-store`.
