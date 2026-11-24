# Java-combined code and in-process tests — 24 November 2026

## Delivery status

Review PR: [MapsService #28](https://github.com/parthu-reddy/MapsService/pull/28), opened against `main` and not merged. The implementation commit tested by the local gates is `8fe6308f081877605ebf52816f5a820248e7bb2e`; the PR head and final CI result are reported in its delivery conversation because this record-linking commit necessarily has a later SHA.

Nine of the 15 open `java_combined` targets received production changes and/or genuinely new in-process regression coverage. Baseline source is `9cb1dcc56f4996fdc65446058949db07b24452b0`; the [frozen ledger](FROZEN-LEDGER.json) SHA-256 is `2ccb975c0f16bbfee0b8400f92783c6f895914b6314bdb9909e1fc2ddcb8e98d`. [PLAN.json](PLAN.json) retains all 15 verbatim original procedures, criterion hashes, dependencies, production entry points and existing coverage. [CHECKPOINT.json](CHECKPOINT.json) records commands, exits, timings, hashes and red→green evidence.

This was an engineering-only batch because the user restricted the session to code changes and in-process tests. The delivery-schema acceptance runner was not invoked. No original procedure was closed, no canonical scenario receipt was promoted, and no status or acceptance count changed: **462/507 scoped, 123/168 delivery, 45 open; `production_ready: false`**.

Only MapsService changed. No Java, TypeScript, deployment or browser files changed, and no Java branch/PR dependency was added.

## Nine targets meeting the engineering floor

| ID | Production code | Test → production assertion | Red→green proof | Still needs the original owned runtime procedure |
|---|---|---|---|---|
| P05-T028 | Added `identity.JavaAdapter.GuardBody`; applied exact declared limits to metadata, relations, grants/jobs, saved routes/annotations, road selections and road metadata in `internal/edge/areas.go` and `routing.go`. | `TestJavaGuardBodyAdmissionIsHeaderOnlyAcrossDomains` → `JavaAdapter.GuardBody` and all newly admitted mounts. Declared overflow returns 413 before Java/domain calls and reads zero body bytes; exact-limit bodies arrive unread/intact; streamed overflow remains bounded in the authorized domain. | Initial compile red (`GuardBody` undefined) in `logs/p05-t028-first-red.log`; implementation green in `logs/p05-t028-green.log`. | Full actor/resource matrix, compressed/uncompressed L−1/L/L+1 cases, actual parser/worker instrumentation and combined Java/Gateway behavior. |
| P15-T005 | The route-wide body-admission mounts above now cover additional resource derivatives with their owning limits. | Reused `TestAreaResourceRepresentationsRequireJavaAndExplicitRepository`; new cross-domain admission and `TestMetadataHandlerActorRepresentationMatrix` → `mountAreaResources`, delivery/metadata handlers. Guards and non-disclosing representations cover newly exposed derivative boundaries. | P05-T028 red→green plus `logs/p10-t023-injected-red.log` / `p10-t023-restored-green.log`. | Complete actor×operation×visibility derivative and tenant-switch matrix, including actual tiles/search/export/history/route/rebinding/jobs and cache contents. |
| P05-T022 | No production defect found; request authority was already request-scoped. | `TestJavaAlternatingActorsNeverShareRequestAuthority` → `JavaAdapter.Resolve` / `javaRequestState`. A→B→A through one adapter produces three independent Java decisions and only each request's subject. | Reintroduced cookie lookup mis-keying: `logs/p05-t022-injected-red.log`; restored: `p05-t022-restored-green.log`. | Alternating actors through the real shared DB connection pool/cache and organisation/tenant context, with private canaries and pool reset evidence. |
| XC-T013 | No production defect found in the Go guard. | `TestJavaGuardForwardedHostCannotChooseAuthorityOrOrigin` → `JavaAdapter.GuardWithBodyAdmission`. Host/forwarded fields cannot select Java authority or replace configured Origin/CSRF policy. | Reintroduced forwarded-host Origin trust: `logs/xc-t013-injected-red.log`; restored: `xc-t013-restored-green.log`. | Deployed proxy/base-path fixture, auth redirects/style/TileJSON, actual protected cookie mutation and telemetry through ApiGateway. |
| P15-T007 | No production defect found in the public upstream client. | Expanded `TestPublicLiveBoundary` → `Hosting.fetch`. Configured upstream URL/host remain fixed; cookies, credentials, roles and forwarding headers never reach the live public upstream. | Reintroduced upstream role injection: `logs/p15-t007-injected-red.log`; restored: `p15-t007-restored-green.log`. | Deployed staging ingress/network/database grants and Martin sources; direct public-network access and private-table/catalogue denial. |
| P10-T023 | No production defect found in the metadata handler. | New `internal/metadata/http_test.go::TestMetadataHandlerActorRepresentationMatrix` → `metadata.EditorHandler`. Fourteen direct/revision/list/history/write/template/public routes forward one current resolver identity; denied/unknown responses are identical non-disclosing 404s; public projection omits private revision fields. | Reintroduced nil resolver identity: `logs/p10-t023-injected-red.log`; restored: `p10-t023-restored-green.log`. | Real anonymous/viewer/editor A/B/publisher/revoked/expired identities, separate public/private records, and all map/route/search/export product representations. |
| XC-T002 | No production defect found in inspection reads. | `TestInspectionAlwaysUsesCurrentReaderDecision` → `inspection.Handler` and current metadata readers. Every request re-invokes the reader; after withdrawal, repeats return non-disclosing, private-no-store 404 rather than cached publication data. | Reintroduced `ErrNotFound` suppression: `logs/xc-t002-injected-red.log`; restored: `xc-t002-restored-green.log`. | Real publication, primed route/search/export projections, delayed/replayed outbox events, replica reads, retained audit and telemetry. |
| P15-T024 | No production defect found in static/range hosting. | `TestPublicSnapshotGuards/IndependentSecondOriginTransport` → `Hosting.ServeHTTP`. Second-origin credentialless requests verify MIME, wildcard non-credentialed CORS, immutable caching, gzip/Vary, HEAD, strong/weak 304 and exact single-range 206 bytes. | Replaced `http.ServeContent` range handling with an unconditional 200: `logs/p15-t024-injected-red.log`; restored: `p15-t024-restored-green.log`. | Independent deployed second-origin client and scoped machine credential rotation/revocation/quota/private-endpoint lifecycle. |
| P12-T030 | No production defect found in Java readiness. | Expanded `TestJavaReadinessRequiresExactReadyAnswer` and new `TestJavaReadinessRejectsLateSuccess` → `JavaClient.reachable`. Oversize and post-deadline success responses fail closed. | Raised the readiness response cap: `logs/p12-t030-injected-red.log`; restored: `p12-t030-restored-green.log`. | Actual persistent services, acknowledged save/publish/calculate state, API/DB/cache/engine restarts and repeated public/editor journeys. |

All injected production edits were restored. Final known-good SHA-256 values are recorded in `CHECKPOINT.json`; `logs/fault-injection-summary.log` has `red_exit=1 green_exit=0` for each of the seven test-only targets.

## Six code-level exclusions (not counted toward the floor)

These rows were inspected but received no change. Existing tests already cover the implementable logic identified in this pass; the uncovered original assertions require the actual product/runtime composition. This is not an acceptance claim.

| ID | Production entry points read | Exact existing in-process/native assertions checked | Why no additional implementable in-process gap was changed |
|---|---|---|---|
| P15-T003 | IdentityService `MapsSessionTokens.java:verified`; Go `internal/identity/bff.go` verification/session policy. | `MapsSessionTokensTest.invalidCredentialMatrixFailsClosedWithoutTokenOrResourceDisclosure`; `TestVerifiedIDTokenPolicy`; `TestKeyAlgorithmAndRevocation`; `TestSessionExpiryLogoutAndPolicyFailure`; `TestNativeOIDC`. | Invalid issuer/audience/signature/expiry/stale-key and non-disclosure logic is already covered. The remaining assertion is every protected API/tile/search/history/export/job path with actual forged JWT/cookie sessions, rotated keys and revoked users across Java/Gateway/Maps. |
| XC-T010 | IdentityService `MapsSessionTokens.verified`; `publicmaps.Hosting.ServeHTTP`. | `MapsSessionTokensTest.configuredOverlapAcceptsBothKeysAndRetirementRefusesTheOldKey`; `TestPublicSnapshotGuards`; `TestNativeSessionRecovery`; `TestVerifiedIDTokenPolicy`; `TestKeyAlgorithmAndRevocation`; `TestSessionExpiryLogoutAndPolicyFailure`. | Key overlap/retirement and independent public handler behavior are covered. Actual key rotation during identity dependency unavailability, persisted state and worker/cache/engine telemetry remain runtime-only. |
| P13-T025 | `delivery.Handler.page` / `serveHTTP`; `releasepool.Manager.Acquire`. | `TestPrivatePageCursorBindsActorPathAndRevisionContext`; `TestHTTPConditionalCredentialsVersionsAndBoundedResponses`; `TestRevocationBeforeProjectionAndReadmissionFence`; `TestWholeSetSwitchRetainsInflightAndOldClient`; `TestConcurrentSwitchChainsNeverMix`. | Actor/path/revision cursor binding, private no-store, release-specific public cache identity, revocation and switch fencing already have focused coverage. Warm real S1 caches, S2 activation/rollback, old cache keys and current Java grants remain. |
| P13-T028 | `releases.Store.begin` / `commit`. | `internal/releases/native_integration_test.go::TestNativeReleases`. | Current-revision role gates and active-set mutation are owned by the native release store and already exercised there. The uncovered procedure needs direct mounted admin/job/release calls with current Java anonymous/editor/publisher/admin identities and real rights/QA/source gates; a fake in-process store would duplicate rather than prove that boundary. |
| P08-T041 | `areas/revisions.go`, `areas/saved_http.go`; `spatial.mutation_outbox` consumer. | `TestNativeAreaRevisions`; `TestNativeAreaRevisionRecovery`; existing saved-area retry specs including `lost committed create response retries the same key once and retains newer local edits`. | Transactional one-revision/outbox behavior belongs to the real persistent area store and consumer; existing native recovery coverage owns it. The remaining duplicate click plus duplicate worker delivery and one-overlay assertion requires the actual Java-authenticated product and persistent projection. |
| P10-T043 | `routingcontrols/rule.go:Compiler` cache/graph binding. | `TestPolicyImmutabilityAndCacheContext`; `TestCompilerScopesConflictsLegalityAndUnsupported`; `TestDecoderRejectsIrrelevantFieldsAndCompilerCacheEvidence`; `TestApprovalPermissionTimeProfileGraphAndRevisionGuards`; `TestWithdrawalAndAuthorityChangeRejectCompiledRequestWithoutHTTP`. | Compiler cache context, graph/profile/revision binding and unsupported-control refusal are already covered. Building/activating a real G2 with changed controlled edge IDs/geometry and retrying controlled routes remains a runtime release procedure. |

## Verbatim original criteria still open

In-process fixtures cannot establish the deployed proxy/network, real identity lifecycle, persistent store/projection, restart, source or telemetry assertions below. All listed criteria remain open even where a supporting request-level assertion now passes.

### P05-T028

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use compressed and uncompressed bodies at L−1, L and L+1 byte limits.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.
- Submit each with known parser/worker instrumentation.
- Within-limit requests proceed only with valid permission; excess bytes return 413 PAYLOAD_TOO_LARGE before costly parsing; no truncation occurs.

### P15-T005

- Actor×operation×visibility matrix covers direct/list/tile/search/export/history/route/rebinding/jobs.
- Enumerate IDs and change tenant/resource context for all actor types.
- Resource grants govern every derivative, not just frontend or resource detail page.
- No private attribute, geometry, existence count, job result or withdrawn note leaks in public responses/cache.

### P05-T022

- Use isolated anonymous, viewer, editor A, editor B, publisher, revoked-user and machine-client fixtures; resources include public, A-private and explicitly granted records.
- Use alternating A/B requests through the same connection pool/cache and tenant context.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.
- Read identical URLs in A→B→A and organisation-switch order.
- Each response is actor/resource authorised; DB pool context resets and no private canary crosses to B/other tenant.

### XC-T013

- Use the deployed proxy/base-path fixture and requests with attacker-controlled Host/forwarded headers.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.
- Fetch style/TileJSON/auth redirects and make a protected cookie mutation.
- Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.
- Only trusted proxy configuration determines external URLs/origins; no attacker host/token redirect or CSRF bypass.
- Asset URLs and CORS continue to match the documented public/private integration contract.

### P15-T007

- Ingress/network/service DB grants and Martin public sources are deployed to staging.
- Attempt direct database/cache/engine/private Martin-source access and catalogue enumeration from public network.
- Only documented public interfaces are reachable and public read role cannot access private tables.
- Hidden internal service URLs or role query parameters cannot bypass first-party ACLs.

### P10-T023

- Anonymous, viewer, editors A/B, publisher, revoked and expired identities; separately scoped private/draft/public metadata records exist. Different public/private content is held in separate records under record-level grants.
- Attempt direct/list/map/route/search/history/export reads and mutations for each actor.
- Only explicit record/resource-level grants permit access and mutation across direct/list/map/route/search/history/export representations; no per-field ACL mechanism is assumed.
- A published record exposes its permitted record projection as one scope. Sensitive values requiring narrower access reside in a separate private record and are never merged into that public projection.
- Denied reads disclose neither private record existence nor its keys, values, history or source details.

### XC-T002

- Publish a metadata record, prime route enrichment/search/export projections and delay outbox delivery.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.
- Withdraw the record while reads occur across replicas, then replay delayed prior publication events.
- Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.
- New authorised projections obey the withdrawal/current revision; stale events cannot resurrect published data.
- Historical audit remains retained under policy without leaking through current public responses.

### P15-T024

- Independent second-origin client, public map URLs and scoped machine credentials if offered exist.
- Render style/TileJSON/XYZ/glyph/sprite/range assets; rotate/revoke scoped credentials and try excess quota.
- Hosting works without app-internal state with correct MIME/CORS/encoding/cache/206/304.
- Revoked/scoped client cannot access forbidden private/resource endpoints or exceed limits.

### P12-T030

- Actual services with persistent state and public/editor data exist.
- Complete save/publish/calculate journeys; restart API/DB/cache/engine in permitted test environment; repeat reads.
- Acknowledged areas/metadata/saved paths/grants survive and overlays reconcile to committed revision.
- Dependency startup readiness is honest and no fixture/mock substitute is counted as real service acceptance.

## Next delivery boundary

No existing scenario-specific owned-stack command for these still-open originals was found, so this record does not fabricate one. The next delivery batch must record the actual runnable owned-stack invocation and independent oracles in `execution/maps-priority/next-java-combined-runtime/PLAN.json`, then use exactly:

```bash
python3 scripts/testing/acceptance_batch.py --plan execution/maps-priority/next-java-combined-runtime/PLAN.json
python3 scripts/testing/acceptance_batch.py --finish
```

Those are delivery-validator commands, not substitutes for the required runtime invocation. No browser, composed-stack or recovery run was performed or proposed as completed here. Existing Java integration branches remain prerequisites only where the original combined procedure uses them; this batch changed no cross-repository SHA.

## Changed files and gates

Production: `internal/identity/java_relay.go`, `internal/edge/areas.go`, `internal/edge/routing.go`.

Tests: `internal/identity/java_area_contract_test.go`, `java_test.go`, `java_readiness_test.go`, `internal/metadata/http_test.go`, `internal/inspection/http_test.go`, `internal/publicmaps/hosting_test.go`.

Records/checklists: this execution directory, the five owning OG checklists, `PROGRESS.md`, and one additive `engineering_changes` entry in `execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json`.

Final local gates passed: focused tests, five-package scoped race selection, five-package vet, `make contracts-test` (16/16), `make contracts-check`, and `make doctor`. The first contract run used Python 3.9.6 and failed P00-T012 because `hashlib.file_digest` was unavailable; Homebrew Python 3.15.2 passed. The first doctor run lacked Go on `PATH`; pinned Go 1.27.3 passed. Both first failures are retained under `logs/`. TypeScript and Java suites were not applicable because those source trees did not change.
