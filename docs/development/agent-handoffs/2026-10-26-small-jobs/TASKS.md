# 64 small MapsService preparation jobs for another agent

Prepared: 26 October 2026. Snapshot UTC: 2026-10-26T02:28:01.406683+00:00.
Workspace: `/Users/parthureddy/Documents/MapsService.nosync`.
This is a reviewable preparation backlog, not authorization to complete 64 phases or a claim of 64 product defects. Most jobs add missing boundary assertions to existing tests; six consider short guide clarifications and three are bounded reviews. Already-covered/no-change findings are valid work.

## Copy this prompt to the other agent

> Read `/Users/parthureddy/Documents/MapsService.nosync/docs/development/agent-handoffs/2026-10-26-small-jobs/TASKS.md` and follow it. Work through J01–J64 sequentially in batches of four, starting with J01–J04. Save after each job and each batch. Put all findings and complete proposed diffs in `/Users/parthureddy/Documents/MapsService.nosync/docs/development/agent-handoffs/2026-10-26-small-jobs/RESULTS.md`, creating it if absent. Only edit that RESULTS.md file in the repository; do not apply patches or run services/regressions. Recheck the active-session exclusions before each four-job batch. Skip overlap, duplicate coverage, unclear contracts and changed inputs with an explicit status, then continue independent jobs. Preserve earlier results. The primary agent will verify and integrate accepted proposals.

## Output file and operating limits

**The receiving agent creates this single output file:**

`/Users/parthureddy/Documents/MapsService.nosync/docs/development/agent-handoffs/2026-10-26-small-jobs/RESULTS.md`

Keep this TASKS.md unchanged. Do not create separate job reports, patch files in the checkout, new chats or subagents. Scratch files beneath `/private/tmp` are allowed. Only the output file may change in this checkout. Proposed patches are real complete unified diffs embedded in RESULTS.md, ready for the primary agent to inspect and apply. A prose suggestion alone is not a completed patch job.

No application/test/doc patch is applied by the receiving agent. Do not stage/commit, reset/stash, install/update dependencies, start Docker/browsers/servers, run data parsers/imports/builds, clean caches, inspect secret contents, change ports or run CI/native/browser suites. No network research or external messages are needed. Read-only source searches, hashing and `git apply --check` against a scratch diff are enough. A patch dry run is **not** a passing runtime test. Label every prepared diff PREPARED_UNTESTED.

Aim for 5–12 minutes per ordinary job; J17/J27/J42 may take up to 15 minutes. These are effort estimates, not measured test runtimes. Stop digging after that bound, record the uncertainty and continue independent jobs. Keep additions around 5–20 lines per job, at most 25 unless this file explicitly says otherwise. No broad refactor, test framework, generic helper library, dependency or fixture file is needed. There is no requirement to finish all 64 in one response; resume from the last saved job without repeating completed work.

## Active-session overlap check — mandatory

At preparation, the other active chat was **Finish MapsService pending verification work**, ID `01a175e8-c84a-7ad0-8299-e791106175cd` on host `local`. Its latest visible scope was:

- The selected postal-source CSV/sample adapter, lineage/derived-source importer, source comparison and inactive native staging.
- The durable graph-upgrade-to-catalogue review bridge, current authority/admission/replay checks, held locks and restart recovery.
- Their native/shared CI/lifecycle/packaging checks, first-failure recording, guide updates, proof reconciliation and final tracking.

That scope was verified by reading the active chat and current source, not inferred only from file names. **None of those implementation or verification tasks are assigned here.** Do not work on `internal/ingestion/`, `internal/graphupgrade/`, `internal/catalogue/`, `cmd/maps-postal-source/`, `cmd/maps-postal-import/`, their tests/wrappers, or `config/data-source-selection.json`. Exclude the active session's `POSTAL-SOURCE.md`, `POSTAL-IMPORT.md`, `LAYER-CATALOGUE.md`, TELEMETRY updates, common-pitfall updates and owning execution records.

Also exclude shared `PROGRESS.md`, `phased-plan/README.md`, plan trackers/coverage/validation, `execution/`, canonical `evidence/`, human-responsibility resources and original source documents. They may be read as evidence; do not propose competing status patches or rerun their gates. The earlier 24 October S01–S04 and J01–J04 handoffs are integrated and must not be repeated. This file's IDs are local to the 26 October directory.

Before each four-job batch, inspect available active-chat status/recent commentary and current changes read-only. The relevant tools are list_threads/read_thread; prefer includeOutputs:false and summarize only pertinent messages/paths. Do not contact the other chat. If it has taken one of these jobs, mark that job SKIPPED_ACTIVE_SESSION and move on. If active scope cannot be checked, mark the affected group COORDINATION_NEEDED; do not assume a stale snapshot is a reservation. Recheck after source drift or resuming on another day. A new active chat working on the same behavior also counts.

The no-application-edits rule prevents shared-checkout collisions, but does not by itself prevent duplicated analysis. Compare **behavior/assertions and intended deliverables**, not just destination file names. A shared regression run by that chat is not the same work as preparing a missing unit assertion; it also does not prove an unexecuted proposed assertion passes.

## Required reading and coverage preflight

Read root AGENTS.md, current CHECKPOINT next_safe_action and the top of PROGRESS.md, docs/testing/AUTOMATION.md, and the common-pitfalls index. Relevant prevention rules: CP-001 (valid non-target constraints), CP-002 (independent expected values), CP-006 (current input closure versus historical proof), CP-009 (environment versus product), CP-014 (preserve response observation), CP-018 (coverage/reuse/runtime), CP-023 (safe actionable failures), CP-026/027 (public transport/readiness). For each group read its owning plan/checklist/validation and relevant implementation/preflight; follow exact tracker prerequisites and their actual lessons. OG01's completed mistakes_and_improvements.md explains the boundary-fixture and independent-oracle mistakes. Do not pre-create unit lessons or promote acceptance.

The primary agent read all seven current tests/map suites and the corresponding release/postal/discovery/directions/model/location source when preparing these candidates. The coverage notes below identify the observed missing assertion in that model suite; they are **not** proof no equivalent assertion exists elsewhere. Before each proposal, read its current complete test body, shared helpers and the relevant existing native/browser assertions. For release also inspect tests/e2e/releasepool/; postal tests/e2e/postalexplorer/; search tests/e2e/search/; directions tests/e2e/directions/; map/location tests/e2e/mapexperience/ and compatibility/. Use searches to narrow the exact assertion, then read the body. Never infer duplicate coverage from a name alone.

For each job record: existing assertion owner and line, exact gap, proposed assertion, extend/new/no-change decision and reason. If current coverage already protects it adequately, cite that assertion and mark ALREADY_COVERED; do not manufacture a second test. Different layers may protect different failures, but state the distinct risk. Extend the existing test wherever clear; J01 is the explicit constructor-only exception. If an expectation rests only on incidental implementation behavior rather than an intentional contract, mark NEEDS_OWNER_DECISION instead of freezing a bug into a test. Do not fix a discovered product bug as part of this handoff.

All malformed inputs must change only the intended constraint. Keep identity, page counts, cursor state, geometry, hashes and SI sums otherwise valid. Use literal independently justified expectations; never copy the implementation's predicate into the oracle. Preserve every original unique assertion, failure path and fixture-isolation rule. No synthetic/model assertion closes actual-source, India, publication, device, distributed/operator, production or whole-unit acceptance. Identity/private integration, further search languages/corpus work, national work and optional supplemental features stay deferred.

## Queue and ownership

| Batch | Jobs | Group | Proposed work |
| --- | --- | --- | --- |
| 01 | J01–J04 | A | Prepare at most four small results; checkpoint before continuing. |
| 02 | J05–J08 | A | Prepare at most four small results; checkpoint before continuing. |
| 03 | J09–J12 | A | Prepare at most four small results; checkpoint before continuing. |
| 04 | J13–J16 | B | Prepare at most four small results; checkpoint before continuing. |
| 05 | J17–J20 | B | Prepare at most four small results; checkpoint before continuing. |
| 06 | J21–J24 | B | Prepare at most four small results; checkpoint before continuing. |
| 07 | J25–J28 | C | Prepare at most four small results; checkpoint before continuing. |
| 08 | J29–J32 | C | Prepare at most four small results; checkpoint before continuing. |
| 09 | J33–J36 | C | Prepare at most four small results; checkpoint before continuing. |
| 10 | J37–J40 | D | Prepare at most four small results; checkpoint before continuing. |
| 11 | J41–J44 | D | Prepare at most four small results; checkpoint before continuing. |
| 12 | J45–J48 | D | Prepare at most four small results; checkpoint before continuing. |
| 13 | J49–J52 | E | Prepare at most four small results; checkpoint before continuing. |
| 14 | J53–J56 | E | Prepare at most four small results; checkpoint before continuing. |
| 15 | J57–J60 | F | Prepare at most four small results; checkpoint before continuing. |
| 16 | J61–J64 | F | Prepare at most four small results; checkpoint before continuing. |

Batches have no acceptance dependency on one another. Jobs sharing a test file share one cumulative proposed diff. An earlier skipped job never blocks independent later assertions.

## Group A — Release client

Owner: OG07 / P13-W03; read `phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/` plan, checklist, validation and relevant implementation. Proposed test destination: `tests/map/release.test.mjs`. Read source: `apps/web/src/map/release.ts`. Contract/guide: `docs/development/RELEASE-POOLS.md`.

Reuse context(), json(), and the existing five model tests. The only expected new top-level test is J01, because constructor validation is a separate contract. All other assertions extend their existing owning test.

### J01 — Release base URL validation

**Coverage/reuse:** No existing release model test directly exercises constructor rejection; keep all transport tests.

**Small job:** Propose one small constructor-only test accepting the existing HTTPS base and rejecting ftp:, embedded username/password, a query, a fragment, and a base without its trailing slash. No fetch stub is needed. A separate test is justified by the constructor contract, distinct from pinned resource paths. Use INVALID_RELEASE_BASE only for deliberate constructor checks; do not assert engine-generated URL parsing text.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J02 — Missing and wrong response contract headers

**Coverage/reuse:** The expiry/mismatch test checks a wrong release hash but does not explicitly isolate missing release headers or wrong/missing X-Maps-Contract.

**Small job:** Extend the existing expiry/mismatch test with otherwise-valid 200 responses: missing X-Maps-Release; missing X-Maps-Contract; X-Maps-Contract: 2. Require RELEASE_CONTEXT_MISMATCH, the original pin, and no context refetch. Use independently created Headers so cases cannot contaminate each other. Preserve existing status and count checks; update any exact request count to account for the added requests explicitly.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J03 — Rate-limited public response

**Coverage/reuse:** The same status table covers 409, 426 and 503; 429 has a distinct unavailable branch but is absent from that table.

**Small job:** Add the single 429 response to the existing status table, with correct release/contract headers. Expect RELEASE_UNAVAILABLE and retention of the original pin. Preserve the domain 422 assertion and exact fetch accounting. Do not add a timeout, retry or second test.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J04 — Complete credential-free request options

**Coverage/reuse:** The public POST/query test asserts credentials, redirect and cache, but does not assert every existing referrer/method/content-type option.

**Small job:** Extend that SAME captured-request loop to assert referrerPolicy is no-referrer. Assert the search read uses GET and Accept: application/json; assert the existing graph POST uses Content-Type: application/json. Reuse existing requests and rows; add zero network calls and preserve all URL/body assertions.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J05 — Strict request helper versus domain-response fetch

**Coverage/reuse:** The existing domain 422 case verifies fetch returns the response; request() has a different documented success-only role.

**Small job:** Using the existing mocked 422 response, propose the additional request() assertion: it rejects with RELEASE_UNAVAILABLE while fetch still preserves status 422. Keep the pin and exact call accounting. Explain this distinct helper contract in one sentence; do not change fetch to throw for every domain error.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J06 — Inclusive 64 KiB JSON decode limit

**Coverage/reuse:** The bounded-decoding test rejects 65,537 bytes and accepts a small object; it lacks a valid exactly-65,536-byte payload.

**Small job:** Extend that test with JSON consisting of a quote, 65,534 ASCII x characters, and a closing quote. Independently assert TextEncoder reports 65,536 bytes, then require the decoded string to equal the original x string. Keep the existing oversized and invalid-UTF-8 assertions. Do not use an invalid JSON body as the accepted boundary fixture.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J07 — UTF-8 sequence split across stream chunks

**Coverage/reuse:** The decoder test checks invalid UTF-8, but no valid multibyte sequence divided between chunks.

**Small job:** In the existing bounded-decoding test, construct a tiny ReadableStream containing valid JSON for the string café, with the two bytes of U+00E9 in separate chunks. Use explicit independent UTF-8 bytes, close the stream, and expect exactly café. Do not import a stream library or add delayed timers.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J08 — Absent body and malformed JSON decode

**Coverage/reuse:** Malformed bootstrap data is covered indirectly, but publicJSON itself has separate no-reader and parse-error paths.

**Small job:** Extend the bounded-decoding test to reject publicJSON(new Response(null)) and publicJSON(new Response("{")) with INVALID_RELEASE_CONTEXT. Preserve malformed UTF-8 coverage as a distinct fault. No new test or custom stream helper is needed.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J09 — Safe request correlation in failure logs

**Coverage/reuse:** The safe-log test checks operation/stage/duration and private-text exclusion, but not the request-ID allowlist.

**Small job:** Extend the existing captured-console test with one failed public response containing a safe X-Request-ID such as owned-42 and one with an invalid ID such as bad id. Expect owned-42 and null respectively in the new log rows. Reuse a connected client, preserve console/fetch restoration in finally, and never print raw response bodies. Do not add arbitrary exception text to logs.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J10 — Failure callback receives the finite error code

**Coverage/reuse:** The release model suite does not assert onFailure behavior.

**Small job:** In the existing failure/logging test, attach onFailure to an array on an otherwise-valid connected client and provoke one controlled 503. Assert exactly one callback with RELEASE_UNAVAILABLE and the original pin. Keep failure logging assertions. Do not test speculative callback exceptions or introduce a callback retry policy.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J11 — Additional path normalization guards

**Coverage/reuse:** The POST/query test already rejects traversal, encoded traversal, absolute paths, fragments and cross-origin URLs.

**Small job:** Extend its existing invalid path list only with the missing empty path, a literal backslash, and an interior dot segment such as query/./next. Preserve the existing accepted encoded query and resource-placeholder assertion. Do not repeat the existing ../ or %2e%2e cases and do not reject percent escapes in the query portion merely because the path portion forbids them.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J12 — Bootstrap MIME rejection

**Coverage/reuse:** The bootstrap loop supplies application/json; it does not isolate a valid body delivered with the wrong or absent MIME header.

**Small job:** Reuse the existing valid version/base bootstrap body and assert null for text/html and for an explicitly absent Content-Type. For the absent case remove the auto-added Response content-type header explicitly. Keep root/subpath success checks, private request options and malformed-body cases. Do not equate an absent header with an empty header without inspecting the constructed Response.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

## Group B — Postal explorer model

Owner: OG11 / P07-W04; read `phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/` plan, checklist, validation and relevant implementation. Proposed test destination: `tests/map/postal.test.mjs`. Read source: `apps/web/src/map/postal.ts`. Contract/guide: `docs/development/POSTAL-EXPLORER.md`.

Reuse release, target, feature() and page(), extending the existing identity/geometry or page-validation test. Public model validation is separate from the active session's CSV source adapter and native staging.

### J13 — Known PIN unavailable and incomplete states

**Coverage/reuse:** The identity test accepts AVAILABLE and rejects an unrelated state; positive GEOMETRY_UNAVAILABLE and INCOMPLETE_DATASET cases are absent.

**Small job:** Extend the existing postal identity test with a geometry-unavailable response whose geometry_available is false and a dataset-incomplete response whose dataset_complete is false. Require their exact state and false value to survive checkCode. Keep identity/release fields valid. Do not infer completeness from the existence of a PIN or manufacture geometry.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J14 — Postal response metadata types

**Coverage/reuse:** The identity test checks wrong country/code/state/release ID but not all metadata container and boolean types.

**Small job:** Add separate otherwise-valid checkCode cases rejecting a wrong release.country_iso, sources:null, offices:null, geometry_available:"true", and dataset_complete:"false". Retain existing mutations and use one mutation per input. Do not add coercion to the application.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J15 — Postal coordinate tuple and finite bounds

**Coverage/reuse:** Geometry rejection covers a wrong geometry type and longitude 181, but not tuple arity or independent latitude/finite faults.

**Small job:** Extend checkGeometry assertions with an otherwise-matching feature containing a three-number position, NaN longitude, infinite latitude, and latitude 91 in separate fixtures. Add a small accepted polygon using valid geographic endpoint coordinates. Keep feature ID, code, country and boundary release correct so each rejection reaches geometry validation. Label this display validation, not topology validity proof.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J16 — Multipart bounds include holes and all components

**Coverage/reuse:** The current bounds assertion uses only one simple polygon.

**Small job:** Construct one tiny valid MultiPolygon with two separated polygon parts and a hole inside one part. Require checkGeometry acceptance and literal independently calculated overall bounds. Keep the hole inside its outer ring and all rings closed. Do not derive expected bounds by calling another production helper or claim antimeridian semantics.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J17 — Postal 20,000-vertex display budget

**Coverage/reuse:** The geometry budget branch has no exact accepted/rejected boundary assertion in the model suite.

**Small job:** Extend the existing geometry test with a closed ring of exactly 20,000 coordinate positions, then a separate 20,001-position ring. Use a simple small circle with a final closing coordinate, independently assert position counts, require acceptance then rejection. Keep coordinates finite/in range and every feature identity valid. At most 25 added lines; this is a display-count guard and does not establish native geometry acceptance.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J18 — Complete empty neighbour result

**Coverage/reuse:** The page test rejects inconsistent zero counts but does not accept a valid complete-empty page.

**Small job:** Using the existing page factory, propose one COMPLETE_EMPTY page with total_count:0, returned_count:0, features:[], complete:true and next_cursor:null. Require the exact zero counts and state. Preserve existing invalid zero-count and incomplete cases. Do not interpret an unavailable dataset as a valid empty result.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J19 — Corner contact with zero shared length

**Coverage/reuse:** POINT_CONTACT with positive length is rejected; the valid zero-length counterpart is absent.

**Small job:** Change only the relation and shared_border_m of one existing valid neighbour to POINT_CONTACT and 0. Require checkPage acceptance and exact zero preservation. Keep the positive-length POINT_CONTACT refusal and every edge-neighbour length assertion unchanged.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J20 — Neighbour page size 16 versus 17

**Coverage/reuse:** The current model suite does not isolate PAGE_SIZE with distinct valid neighbours.

**Small job:** Create 16 independently identified valid neighbour features with six-digit codes different from the target; set matching counts and a null cursor, and accept. Build 17 distinct features with counts 17 and reject. Reuse feature(); do not use duplicate objects/IDs that would test identity rejection instead. Keep the global total under 128.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J21 — Neighbour total 128 versus 129

**Coverage/reuse:** A total_count:129 rejection exists, but not an otherwise-valid accepted total of 128 with a continuation.

**Small job:** Prepare a valid first page with one loaded neighbour, returned_count:1, total_count:128 and a nonempty next_cursor. Require acceptance; change only total_count to 129 and require rejection. Reuse the existing refusal where possible rather than retaining an equivalent extra case. The accepted fixture must not imply all 128 neighbours were loaded.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J22 — Postal continuation length 1,024 versus 1,025

**Coverage/reuse:** The current invalid cursor case targets an empty cursor/count mismatch, not the maximum length.

**Small job:** Use one loaded neighbour, total_count:2 and a nonempty ASCII continuation. Accept exactly 1,024 characters and reject 1,025; assert the accepted token survives exactly. Keep every other page field valid. These are the current opaque-token display limits, not a fabricated valid server signature or byte-budget admission claim.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J23 — Continuation graph and total drift

**Coverage/reuse:** Prior-page algorithm drift is already checked; adjacency identity and total-count drift are separate missing assertions.

**Small job:** Use a first page with total_count:3, one neighbour and a continuation as prior. Construct the second page with a different valid neighbour, the same total/graph/algorithm, and another nonempty cursor. Show it is individually valid, then independently mutate adjacency_release_id to another valid UUID and total_count to 4 while keeping page-local counts/cursor valid. Require the prior-aware check to reject each. Do not repeat the algorithm_version case or rely on malformed UUID rejection.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J24 — Self-neighbour and malformed neighbour code

**Coverage/reuse:** Duplicate neighbour IDs are covered, but target-as-neighbour is a distinct identity refusal.

**Small job:** Add two separate one-feature page cases: a feature for the target PIN itself, and a feature whose code is six characters containing a letter. In each case keep feature.id/properties mutually consistent, counts valid and geometry/release correct. Require rejection without removing the existing duplicate-ID check.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

## Group C — Search response model

Owner: OG15 / P11-W05; read `phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/` plan, checklist, validation and relevant implementation. Proposed test destination: `tests/map/discovery.test.mjs`. Read source: `apps/web/src/map/discovery.ts`. Contract/guide: `docs/development/SEARCH-UI.md`.

Reuse release, feature and page(), and the existing four tests. Preserve the import-resolution hook. Do not expand language, corpus, ranking, autocomplete or source-acquisition scope.

### J25 — Search page 0, 49, 50 and 51 distinct results

**Coverage/reuse:** The existing 51-result mutation repeats the same feature and can overlap duplicate-ID rejection; exact allowed counts are absent.

**Small job:** Propose a small distinct-ID fixture using independently generated decimal string IDs and matching typed feature IDs. Accept 0, 49 and 50 results with exact counts; reject 51 distinct valid results. Replace only the confounded 51-duplicate overflow input when safe, preserving a separate two-feature duplicate assertion. Do not change the 50-result limit or add native imports.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J26 — Exact 129-byte search-text refusal

**Coverage/reuse:** The UTF-8 test accepts 128 bytes of é and rejects 130 bytes; it misses the immediate 129-byte boundary.

**Small job:** Extend the existing UTF-8 test with acceptance of 128 ASCII x characters and rejection of 129, plus rejection of DEL U+007F if still uncovered. Independently assert encoded lengths. Preserve existing multibyte, empty, newline and inert-script cases; do not change trimming or normalization policy.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J27 — Aggregate search geometry vertex limit

**Coverage/reuse:** The page validator counts vertices across features, but model tests do not isolate its 20,000 total.

**Small job:** Use two distinct valid LineString features with 10,000 positions each: accept their aggregate 20,000. Add one position to the second line and reject 20,001. Keep point nesting, coverage, geometry_status and identities valid, and assert both individual and aggregate counts independently. At most 25 added lines; no native corpus/build is required.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J28 — Typed decimal source identity

**Coverage/reuse:** The suite already rejects a mismatched osm_id and duplicates; zero/leading-zero/overlong IDs and same-number different types need distinct review.

**Small job:** Propose separate invalid cases for osm_id "0", "01" and a 21-digit decimal, updating id to match the mutated type/value so only lexical identity is targeted. Accept two otherwise-valid features for node:1 and way:1 together. Keep matching geometry allowed by the validator; do not cast IDs to Number. Omit any case already covered by a current exact assertion.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J29 — Explicit geometry-unavailable feature

**Coverage/reuse:** Null geometry with an available/covered feature is rejected, but an honest unavailable feature has no positive model case.

**Small job:** Propose one feature with geometry:null, supported_coverage:false and the actual server-defined unavailable geometry_status. Verify the owning server representation first; if no stable status value is defined, report NEEDS_OWNER_DECISION. Require page acceptance and a null featureEndpoint. Preserve the inconsistent null/available rejection; never synthesize a centroid.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J30 — Search coordinate tuple and geographic limits

**Coverage/reuse:** The geometry test checks NaN and nested Point coordinates but not exact position arity or both geographic limits.

**Small job:** Accept a canonical Point at valid longitude/latitude endpoints and reject, separately, a three-number position, longitude 181 and latitude 91. Reuse page(); mutate only geometry. Preserve NaN and nesting cases. These are canonical coordinate display checks, not claims about supported real geography.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J31 — Search release provenance field validation

**Coverage/reuse:** Existing mutations cover index release, admission and source SHA; prepared SHA, coverage ID and source-field types are not isolated.

**Small job:** Extend the current response-validation mutation list with invalid prepared_sha256, malformed coverage_release_id, empty source_id and a numeric source_effective_at. Keep every other release field valid and preserve null as an unknown date. Do not require parsing date strings unless the actual contract does so.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J32 — No invented exhaustive or confidence claims

**Coverage/reuse:** Address verification and resolved ambiguity are already rejected; exhaustive/confidence/coverage-rule flags are separate fields.

**Small job:** Add separate mutations exhaustive:true, interpretation.confidence:"high", and a wrong coverage_rule. Require the same checked-page refusal. Keep the accepted literals unassessed, false, not_resolved and full_canonical_geometry explicit; preserve the prior two certainty checks.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J33 — Search label display length

**Coverage/reuse:** The suite rejects a null label but does not bound label.text exactly.

**Small job:** Using one valid feature, accept a 4,096-ASCII-character label and reject 4,097; also reject an empty label if still missing. Require exact accepted label preservation. Describe the current string-length guard accurately; do not claim this is a UTF-8 byte count or change a server text limit.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J34 — Address key/value boundaries

**Coverage/reuse:** The suite rejects address:null; individual entry limits and non-string values are distinct.

**Small job:** Propose acceptance/rejection at ASCII key lengths 256/257 and ASCII value lengths 16,384/16,385, with one entry and one valid feature per input. Add a separate numeric value refusal. Keep expected lengths literal, accepted text exact, and no added data normalization. At most 20 added lines.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J35 — Search continuation display length

**Coverage/reuse:** No current model assertion isolates the search next_cursor limit.

**Small job:** Use an otherwise-valid page and accept a 4,096-character ASCII next_cursor, reject 4,097 and reject a number. Verify exact accepted token preservation. Do not invent signed cursor contents, a cursor TTL, rejection of the empty string, or a claim that this browser validator authenticates the token.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J36 — Resolved feature label and address drift

**Coverage/reuse:** sameFeature currently has positive identity and geometry-change assertions; label and address comparisons are not isolated.

**Small job:** Extend the existing chosen-source test with independent cloned features changing only label.text and only one address value. Require sameFeature false for each while retaining the unchanged clone true case. Do not create an order-sensitive address-object test or normalize source values.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

## Group D — Directions model

Owner: OG14 / P09-W05; read `phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/` plan, checklist, validation and relevant implementation. Proposed test destination: `tests/map/directions.test.mjs`. Read source: `apps/web/src/map/directions.ts`. Contract/guide: `docs/development/DIRECTIONS.md`.

Reuse caps, q, result(), and the existing three tests; preserve the import-resolution hook. Fixtures remain small JavaScript objects, with no native build or new route API. Read the saved-selection contract for J47 only.

### J37 — Truck SI dimension endpoints

**Coverage/reuse:** The request test checks one accepted truck and selected invalid height/weight examples, but does not cover all four dimension endpoints.

**Small job:** Use a table of the existing declared ranges: height 0.1–10 m, width 0.1–5 m, length 0.1–30 m, weight 100–100000 kg. Accept each lower/upper endpoint with other values valid; reject one immediately out-of-range value per dimension while respecting allowed decimal/10 kg steps. Assert SI output values. Reuse current rows/caps; do not add dimension defaults.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J38 — Truck lexical numeric forms

**Coverage/reuse:** The truck test rejects excess decimal precision and empty input; exponent/sign/whitespace/comma forms are absent.

**Small job:** Extend that SAME request test with separate height strings "3e0", "+3", " 3" and "3,0", keeping width/length/weight valid. Require refusal under the existing explicit decimal-input policy. Preserve accepted "3" and existing precision/weight-step cases. Do not change ordinary coordinate numeric parsing.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J39 — Duplicate advertised routing mode

**Coverage/reuse:** The capability test rejects an available unknown mode, but does not isolate duplicate entries or a non-boolean available flag.

**Small job:** Add one capability fixture duplicating an otherwise-valid car mode and one changing only available to the string "true". Require refusal. Keep graph/coverage/profile hashes and all static-model flags valid. Do not add a new mode or infer that a missing reason field must reject.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J40 — Static capabilities and coverage identity

**Coverage/reuse:** live_traffic and production admission are covered; departure_time, ETA model and coverage digest are distinct.

**Small job:** Extend the existing capability mutation list with departure_time:true, eta_model:"live", and malformed coverage_snapshot. Preserve live-traffic/admission/profile-gate assertions. Keep at least one available valid mode for the digest case so validation must require the pin.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J41 — Nonfinite and negative SI route summaries

**Coverage/reuse:** The response test rejects a mismatched distance sum but does not isolate invalid SI scalar values.

**Small job:** Add separate result() mutations for negative route duration, NaN route duration, infinite leg distance, and negative maneuver duration. Require checkedDirections refusal, retaining all existing summary-consistency cases. Change one field per fixture and never serialize NaN through JSON before calling the model validator.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J42 — Exactly 1,000 route vertices

**Coverage/reuse:** The suite rejects a 1,001-position array but does not prove acceptance at the inclusive limit.

**Small job:** Build one 1,000-position straight line between the existing endpoints and set its single maneuver/edge end indices to 999. Keep valid identities, mode, requested locations and SI sums. Independently assert 1,000 positions and unchanged endpoints, require acceptance, and retain the existing overflow refusal. At most 20 added lines; do not derive SI summaries from the implementation.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J43 — Directed edge lexical and interval guards

**Coverage/reuse:** The positive large-string edge-ID assertion exists; negative edge-walk validation is not directly isolated.

**Small job:** Propose separate mutations: a nondecimal edge_id, a 21-digit osm_way_id, a non-boolean forward value, and equal begin/end indices. Require refusal while keeping route shape/maneuvers valid. Preserve the existing >2^53 string assertion. Do not assert new graph-connectivity checks the browser cannot perform.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J44 — Maneuver continuity and final coverage

**Coverage/reuse:** An out-of-range maneuver end is already rejected; discontinuous start and incomplete final coverage are different paths.

**Small job:** With the current two-position valid leg, independently change begin_shape_index to 1 and end_shape_index to 0. Each must reject: one skips the first position; the other fails to cover the final position. Preserve the existing end index 99 refusal. Do not change shape geometry or SI fields to provoke unrelated errors.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J45 — Bicycle dismount representation

**Coverage/reuse:** The model suite rejects transit for car; the valid pedestrian/foot exception for bicycle is exercised in browser flow but not isolated here.

**Small job:** Clone the existing valid request/result, select bicycle consistently, and use pedestrian/foot for its maneuver mode. Require acceptance. Change only travel_type to car and require rejection. Reuse the same shape and identities. Explain that this protects the narrow browser response contract and does not rerun native bicycle legality or duplicate the rendered journey.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J46 — Unavailable advertised mode request

**Coverage/reuse:** The request model is exercised with all available modes; there is no direct case selecting an advertised-but-unavailable mode.

**Small job:** Clone caps, mark only car unavailable, and require the existing car stop request to refuse with the current unavailable-mode error. Preserve truck and other available entries. No network request, native fixture, new mode or fabricated availability is needed.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J47 — Optional opaque save-selection token format

**Coverage/reuse:** result() implicitly covers an absent token; the directions validator does not have direct optional-token format assertions.

**Small job:** Verify the saved-selection contract, then accept a literal 64-character lowercase hex save_selection and reject 63 characters, a sha256:-prefixed value, and a nonhex character. Extend the current response test; preserve missing-token compatibility. This tests parsing only, not token authority, anonymous saving or publication.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J48 — Maximum distinct alternatives

**Coverage/reuse:** Duplicate route IDs are rejected today; the three-distinct-result maximum is not independently isolated.

**Small job:** Clone the valid two-stop result into three routes with three distinct valid literal hashes; require acceptance. Add a fourth distinct valid route and require refusal. Keep alternatives_supported:true, all route bodies otherwise valid, and preserve the existing duplicate-ID assertion. Never claim three copies prove distinct native route alternatives.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

## Group E — Map links and one-shot location

Owner: OG09 / P06-W04; read `phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/` plan, checklist, validation and relevant implementation. Read source: `apps/web/src/map/model.ts`, `apps/web/src/map/location.ts`. Contract/guide: `docs/development/CLIENT-COMPATIBILITY.md`.

J49 is a read-only review. J50/J53/J56 target tests/map/model.test.mjs. J51/J52 target tests/map/workflows.test.mjs (OG24/P12-W01). J54/J55 target tests/map/location.test.mjs (OG25/P12-W05). Extend existing named tests; do not touch saved-route/private assertions or application code.

### J49 — Public source-reference length consistency review

**Coverage/reuse:** publicReference uses a different decimal-ID length regex from parseView and discovery; changing it safely requires an owning contract decision.

**Small job:** Read only publicReference, parseView, checkSearchPage and their exact ID contracts/tests. In at most 180 words report the current accepted lengths and whether a 20-digit public tile reference can pass one boundary but fail another. Cite literal source lines and distinguish intentional policy from an unconfirmed defect. Produce no implementation patch and no assertion freezing an accidental discrepancy; status REVIEW_COMPLETE or NEEDS_OWNER_DECISION.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J50 — Filter validator preserves caller state

**Coverage/reuse:** Current tests check rejection and canonical ordering but not input mutation or a false POI flag.

**Small job:** Extend the existing filter test with an Object.freeze input and frozen highway array. Require a normalized returned array, exact false roads/pois values, and unchanged input order/content. Add separate string-valued boolean refusals if absent. Do not freeze or mutate DEFAULT_FILTERS globally and do not introduce a new helper.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J51 — Incomplete public-selection groups

**Coverage/reuse:** The workflow test rejects missing postal release and a partial search selection; not every missing member is isolated.

**Small job:** Extend the existing bounded-links test with postal_release alone, tile alone, tile_release alone, and the missing search group members not already asserted. Each fixture must contain valid values for the present members. Require refusal and preserve the complete-group roundtrip. Avoid duplicate unknown-key or malformed-ID tests.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J52 — Explicit postal corner-link values

**Coverage/reuse:** The complete link roundtrip includes corners:true; false/zero and malformed/orphan corner parameters are not isolated.

**Small job:** In the existing bounded-links test, accept a valid PIN/release with corners=0 and verify no true corner selection; accept corners=1 and verify true. Reject corners=2 and corners=1 without a PIN. Keep the complete postal selection valid for the malformed-value case. Do not change link parameter policy.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J53 — Generated invalid views fail before sharing

**Coverage/reuse:** parseView rejects invalid incoming ranges; viewLink currently has only valid roundtrip and invalid-origin assertions.

**Small job:** Extend the safe-link test with otherwise-valid View values changing only zoom to 23, latitude to 90, and pitch to 61. Require viewLink refusal for each. Reuse valid base and filters, preserve the exact valid high-precision roundtrip, and never clamp invalid coordinates silently.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J54 — Location latitude and nonfinite fields

**Coverage/reuse:** The location suite checks longitude 181 and NaN accuracy/timestamp; latitude bounds and nonfinite longitude/latitude are absent.

**Small job:** Extend the existing invalid-platform-fix array with latitude 91, longitude Infinity and latitude NaN as separate fixtures. Keep timestamp and accuracy valid. Preserve all inclusive age/accuracy checks. Do not add new geolocation permission calls or fake physical-device evidence.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J55 — Valid geographic endpoint fixes

**Coverage/reuse:** The location suite accepts only the default Bengaluru point and does not isolate coordinate endpoints.

**Small job:** In the same existing test, accept (-180,-90) and (180,90) with a current timestamp and valid accuracy, requiring exact output points. Keep these as platform coordinate validity only; do not imply they are within supported product coverage or add a coverage bypass.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J56 — Duplicate query keys after decoding

**Coverage/reuse:** The view parser rejects literal duplicate z keys; decoded aliases are a distinct parser ambiguity case.

**Small job:** Extend the existing strict-view test with ?lon=1&%6con=2, requiring duplicate-parameter refusal after decoding. Both numeric values are individually valid. Preserve the ordinary duplicate test and malformed percent-escape case. Do not reject all percent-encoded values or change URLSearchParams.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

## Group F — Documentation proposals and tiny reviews



J57–J62 produce document-only proposed diffs when justified; J63/J64 produce findings only. Never rewrite shared status, a completed historical record, source admission, the active session's guides or canonical evidence.

For group F, use the guide's owning unit: J57 OG04 (with OG06/OG07 links), J58 OG15/OG24, J59 OG14/OG20/OG21, J60 OG06 and the shared automation rules, J61 OG11/OG07, J62 OG25/OG09, J63/J64 OG07. Resolve their exact directories from PLAN-TRACKER.json. Read only the relevant current sections; do not re-audit all work packages.

Proposed patch destinations are limited to the seven named tests/map files and, for J57–J62 respectively, docs/development/README.md, docs/development/SEARCH-UI.md, docs/development/DIRECTIONS.md, docs/testing/AUTOMATION.md, docs/development/POSTAL-EXPLORER.md and docs/development/CLIENT-COMPATIBILITY.md. J49/J63/J64 have no patch destination. If another file needs a change, record it for the primary verifier; do not expand this batch.

### J57 — Development guide navigation links

**Coverage/reuse:** docs/development/README.md is a foundation guide and lacks navigation to several later maps engineering guides at preparation time.

**Small job:** Propose at most one short paragraph with relative links to RELEASE-POOLS.md, NATIVE-ENGINE-JOBS.md and OSM-STAGING.md, explicitly identifying them as later bounded maps engineering. Keep historical scaffold descriptions intact. Do not link new postal-source/catalogue work being edited by the active session, or update a current checkpoint/status. Mark ALREADY_COVERED if navigation now exists.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J58 — Search guide share-link scope clarification

**Coverage/reuse:** SEARCH-UI.md says view links share only the viewport, while current public view models support bounded public references.

**Small job:** Compare its exact wording with model.ts and the existing public-reference workflow test. Propose one short current-scope paragraph clarifying allowable public references versus search query/private/tab-only data. Preserve the historical native/browser scope and English-only limits. Do not assert production feature completeness or change code.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J59 — Directions guide later bounded integrations

**Coverage/reuse:** DIRECTIONS.md retains initial-slice limits saying durable binding and saved-route reload are not established by that early proof.

**Small job:** Find exact current OG20/OG21 records and current execution keys supporting later bounded native binding/saved-route work. Propose at most 100 words linking those later scopes while retaining the original proof limits. Do not rewrite a historical failure/acceptance statement or imply authenticated product integration. If the exact current evidence cannot support wording, report NEEDS_OWNER_DECISION.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J60 — Automation guide native-job command index

**Coverage/reuse:** AUTOMATION.md lists older suites but lacks a concise native-engine-job command index.

**Small job:** Propose one compact four-row table for make engine-jobs-test, make engine-regional-jobs-test, make tile-jobs-test and make search-scale-jobs-test. Verify exact Makefile recipes and guide ownership; state tiny versus larger synthetic/inactive scope. Do not run the commands, estimate new measured runtime, alter mandatory full gates or add postal-source/catalogue commands owned by the active session.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J61 — Postal guide configured workspace note

**Coverage/reuse:** POSTAL-EXPLORER.md documents the original standalone fixture; current configured four-service binding and restart cursor scope live in RELEASE-POOLS.md.

**Small job:** Propose at most 90 words linking the existing configured-workspace section and distinguishing its same-pin/restart proof from the standalone explorer/browser fixture. Preserve the authored-graph versus actual-builder distinction and physical-device/source gates. Do not claim source admission or repeat the active postal-source import work.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J62 — Location privacy boundary reference

**Coverage/reuse:** The locationFix message explicitly pauses view sharing; client compatibility documentation owns the policy.

**Small job:** Review CLIENT-COMPATIBILITY.md, location.ts and the locate/share controls in Workspace.tsx read-only. Propose a clarification only if the guide currently confuses one-shot consent, tab memory, sharing pause or manual coordinate fallback. Limit output to one 80-word paragraph and exact references; ALREADY_COVERED is a complete result. No UI or behavior patch.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J63 — Startup example-to-config field map

**Coverage/reuse:** Config validation and its example are separate artifacts; a small read-only correspondence review helps later verification.

**Small job:** Read config/public-release.example.json and releasestartup.Config/validate only. In RESULTS.md create a compact field map identifying required paths, private-file references, explicit release pins and engineering mode. Report at most one concrete mismatch, or say none. Do not read referenced secret files, parse datasets, change startup, or repeat source-adapter/bridge checks. No patch; status REVIEW_COMPLETE or NEEDS_OWNER_DECISION.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

### J64 — Public release decode failure diagnostic review

**Coverage/reuse:** Transport failures are logged; bounded context decoding and identity rejection have separate code paths.

**Small job:** Review only ReleaseClient.connect/publicJSON and the existing safe-log test against CP-023. In at most 180 words map transport, malformed JSON, invalid UTF-8 and invalid context identity to their actual current log/throw behavior. Report at most one actionable omission with exact source references; keep hypotheses explicit. Do not patch telemetry or runtime code, change logging policy, or audit postal-source/catalogue diagnostics owned by the active session.

**Output:** Add the job result and its coverage references to RESULTS.md; if a patch is justified, update the one cumulative diff for its destination. Otherwise give the precise no-patch status and reason.

## RESULTS.md format — use this exact organization

````markdown
# Results — 26 October 2026 small jobs

## Run identity and coordination
- Started/completed UTC:
- Workspace and current HEAD (informational; never reset it):
- Other active chats checked, status time, observed scope:
- Overlapping jobs skipped and why:
- Permitted output only; application/shared files unchanged by this agent:

## Summary
| Job | Status | Destination/review | New assertion or no-change reason | Patch key |
| --- | --- | --- | --- | --- |

## J01 — [repeat one section for each attempted job]
- Status:
- Before/after reviewed input SHA-256 map (test, implementation, contract/guide,
  relevant helpers and any fixture actually used):
- Existing assertion and source/contract file:line references:
- Coverage mapping: existing / proposed / distinct risk / reuse decision:
- Applicable CP IDs:
- Active-session overlap check result:
- Expected literals and how the contract supports them:
- Exact command, cwd, exit code, measured elapsed if available:
- Failures/earlier attempts, retained separately:
- Patch destination/key or explicit no-patch reason:
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## Cumulative proposed patches
### Patch P01 — tests/map/release.test.mjs
- Jobs included:
- Base source SHA-256:
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention):
- git apply --check result and exact command:
- Runtime status: PREPARED_UNTESTED.
```diff
[complete unified diff, with a/ and b/ repository-relative paths]
```
[One analogous section per destination; do not repeat overlapping patches.]

## Unresolved and skipped work
- Exact job IDs, concrete reason, what the primary verifier needs.

## Primary verifier decision — leave blank
````

Valid statuses: PREPARED_UNTESTED, ALREADY_COVERED, REVIEW_COMPLETE,
NEEDS_OWNER_DECISION, SOURCE_CHANGED, SKIPPED_ACTIVE_SESSION,
COORDINATION_NEEDED, NOT_STARTED. Preserve earlier attempts in dated subsections.
Never mark a proposed patch PASSED or VERIFIED without execution.

After each job save its findings. After each four-job batch update summary and
cumulative diffs. Each destination gets ONE patch against ONE recorded current
base, containing all accepted proposals for that file so far. Do not stack
independently prepared diffs against the same original lines. Use exact test names
and small context hunks. For an ALREADY_COVERED job provide no redundant diff.

To check a proposed patch, copy its exact diff text to a unique scratch file under
/private/tmp and run `git apply --check /private/tmp/<your-patch-file>`. Never
omit --check. This reads the shared checkout without applying the patch. Preserve
failed dry runs and separately record the corrected attempt. Keep patch hashes
aligned with the actual final fenced text. For a cumulative file patch whose base
changes, mark SOURCE_CHANGED and re-review rather than force applying or restoring
old bytes. Never modify an existing results file from either 24 October batch.

At completion reply with the absolute RESULTS.md path, completed/skipped/pending
counts, and any required owner decisions. Do not paste all patches into chat.

## Verification the primary agent will perform later

The receiving agent does not run these checks. After semantic review, active-session
coordination and integration, the primary agent selects affected current commands:

```sh
node --test tests/map/release.test.mjs
node --test tests/map/postal.test.mjs
node --test tests/map/discovery.test.mjs
node --test tests/map/directions.test.mjs
node --test tests/map/model.test.mjs tests/map/workflows.test.mjs
node --test tests/map/location.test.mjs
```

Use the repository's exact pinned Node runtime; do not install another version.
Run each affected file once for the accepted combined changes instead of once per
job. These selectors are model checks, not browser/native acceptance. First verify
patch/base hashes, non-target valid fixtures, unique assertions and only intended
file changes. Reuse unchanged current evidence only within its exact recorded
scope. Runtime is unmeasured for these future proposals; existing harnesses use
bounded model invocations. The verifier records the actual selection/runtime and
whether source/closure changes require owner records, additional regressions or
canonical evidence reconciliation. No automatic whole-suite rerun or claim of
full acceptance follows from a successful model run. Document-only changes need
link/wording/source checks; no new tests are required merely for reversible prose.

## Initial source fingerprints and navigation

These identify the initial preparation snapshot only. Recompute before and after
work and after a resume. Do not restore these bytes if another session changes a
file. A changed guide/status is not itself a new application pass or failure.

| Source | SHA-256 |
| --- | --- |
| `tests/map/release.test.mjs` | `e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7` |
| `tests/map/postal.test.mjs` | `3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480` |
| `tests/map/discovery.test.mjs` | `ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd` |
| `tests/map/directions.test.mjs` | `07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b` |
| `tests/map/model.test.mjs` | `d16db3e824f477c29b42c64273dd4604368e7b513e709986041b3fdc15173996` |
| `tests/map/location.test.mjs` | `9efa930cc12b7072f8aae11e8edfe473f331075cfae2bdf35f505f0294e5b726` |
| `tests/map/workflows.test.mjs` | `c5b382accf75f31ef5becb2efec15a10971c0c1fcec52de354680fa6e50da75c` |
| `apps/web/src/map/release.ts` | `df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1` |
| `apps/web/src/map/postal.ts` | `95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b` |
| `apps/web/src/map/discovery.ts` | `64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70` |
| `apps/web/src/map/directions.ts` | `bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e` |
| `apps/web/src/map/model.ts` | `b30dd18c21aa840b50f330f6854dd5e1ce5d95d38b3ff887401c73c76e460d8c` |
| `apps/web/src/map/location.ts` | `8fe1772c9af1cd2171953a39e7b4acbf98fff26626f1bde717a951a78441d56b` |
| `docs/development/RELEASE-POOLS.md` | `fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7` |
| `docs/development/POSTAL-EXPLORER.md` | `003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d` |
| `docs/development/SEARCH-UI.md` | `125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e` |
| `docs/development/DIRECTIONS.md` | `31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054` |
| `docs/development/CLIENT-COMPATIBILITY.md` | `f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354` |
| `docs/development/README.md` | `fb46791788ee5292c257ae1de7d8c44ac55647b4f08a5dcdd38ea78e5d57e40d` |
| `docs/testing/AUTOMATION.md` | `eb84088388b4cdf3ba7c302d8749948141fa7a17b35ef45b50f8adb6b88374f9` |
| `config/public-release.example.json` | `ad7c844855d1672aeb894e5c98d9d189831dddb6df655802a7385918051b891a` |
| `internal/releasestartup/config.go` | `bb56cf9157bb4d41772b945c48404142ee23065ee50d8c09520d3205b8b6d1e5` |
| `internal/releasestartup/config_test.go` | `d5f40981ef50bb5ebf96c1dbb9bd84da6f63465042282619e7e81d80f36610cf` |

Existing model test names/lines at preparation (read current bodies before use):

`tests/map/release.test.mjs`

- Line 7: concurrent context responses pin the whole workspace once.
- Line 11: public POST and encoded query use the original pin and omit all credentials.
- Line 15: expiry, mismatch and unavailable fail without fetching a new context; domain errors retain status.
- Line 19: context and bootstrap decoding are bounded independently of declared length.
- Line 33: cancelled context cannot leave a pin; transport logs contain safe categories only.

`tests/map/postal.test.mjs`

- Line 8: postal identity keeps six ASCII digits, country and boundary release.
- Line 14: invalid page identities, counts, classifications, lengths and changed graph reject.

`tests/map/discovery.test.mjs`

- Line 9: chosen source identity and exact point survive without deriving polygon centroids.
- Line 13: response validation rejects source skew duplicates malformed geometry and invented certainty.
- Line 17: query budget is UTF-8 bytes and inert strings stay data.
- Line 20: coordinate dispatch binds the exact explicit query and postal coverage identity.

`tests/map/directions.test.mjs`

- Line 10: route request preserves visit order repeated stops and strict SI units.
- Line 17: response identity geometry SI summaries and narrative are one checked unit.
- Line 21: only explicit validated static modes can be offered.

`tests/map/model.test.mjs`

- Line 4: coordinate boundaries, lexical validation and canonical precision.
- Line 8: strict view and filter allowlist rejects duplicates, injection, role, private payload.
- Line 14: safe link roundtrips public precision and removes original query and hash.
- Line 21: same-number OSM types and large string references remain distinct.
- Line 26: reversed asynchronous success and failure cannot replace the current generation.

`tests/map/location.test.mjs`

- Line 5: location age and uncertainty inclusive boundaries, invalid platform fixes.

`tests/map/workflows.test.mjs`

- Line 10: bounded links preserve public references and release identity, excluding private data.
- Line 20: private saved path validates exact hash, identity, state and native direction before display.


Current supporting checkpoint keys inspected: public_postal_composition,
public_postal_composition_final_evidence, small_agent_assertion_integration and
small_agent_batch2_assertions. The public composition reference at preparation is
`evidence/P13/public-composition-doc-repair/20261026T005919.513611Z/report.json`.
The active source/catalogue session may add later records. Its work remains
excluded; reread its current scope instead of assigning its work from an old
next-safe-action sentence.

This handoff itself changes no implementation status, application behavior,
source admission, resource, release or canonical proof. No runtime suite was
needed to author it. The primary agent checks job IDs/counts, source destinations,
output permissions, overlap exclusions and Markdown/patch instructions before
handing it to the user.
