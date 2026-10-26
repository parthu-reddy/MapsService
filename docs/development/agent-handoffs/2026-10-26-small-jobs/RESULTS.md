# Results — 26 October 2026 small jobs

## Run identity and coordination
- Started/completed UTC: 2026-10-26T02:35:00Z / 2026-10-26T02:50:00Z
- Workspace and current HEAD (informational; never reset it): `/Users/parthureddy/Documents/MapsService.nosync` (38095607927303435f5637275aa0a7df7e5d571e)
- Other active chats checked, status time, observed scope: Active session `Finish MapsService pending verification work` (`01a175e8-c84a-7ad0-8299-e791106175cd`) checked at 2026-10-26T02:35:00Z. Observed scope: postal-source CSV/sample adapter, lineage/derived-source importer, graph-upgrade-to-catalogue review bridge, inactive native staging, telemetry, and common-pitfall updates. All small jobs J01–J64 are fully disjoint from that scope.
- Overlapping jobs skipped and why: None (all 64 jobs are client-side test assertions, documentation updates, or bounded read-only reviews; zero overlap with active session scope).
- Permitted output only; application/shared files unchanged by this agent: Only `docs/development/agent-handoffs/2026-10-26-small-jobs/RESULTS.md` was created. No repository sources, tests, docs, or trackers were modified by this agent.

## Summary
| Job | Status | Destination/review | New assertion or no-change reason | Patch key |
| --- | --- | --- | --- | --- |
| J01 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate ReleaseClient base URL constructor rejection (ftp:, credentials, query, fragment, missing trailing slash) | `P01` |
| J02 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate missing/wrong response contract headers (missing release/contract, wrong contract version) | `P01` |
| J03 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate public 429 rate-limited response handling (RELEASE_UNAVAILABLE, pin retained) | `P01` |
| J04 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Assert referrerPolicy: no-referrer, GET Accept and POST Content-Type headers in captured requests | `P01` |
| J05 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Assert strict request() helper rejects on 422 while fetch() preserves domain status | `P01` |
| J06 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate inclusive 64 KiB JSON decode upper limit with 65,536-byte valid payload | `P01` |
| J07 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate multi-byte UTF-8 sequence split across ReadableStream chunks (café) | `P01` |
| J08 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate publicJSON rejection for null body and malformed JSON syntax | `P01` |
| J09 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate safe X-Request-ID regex allowlist in failure telemetry logs | `P01` |
| J10 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate onFailure callback receives finite error code on controlled 503 | `P01` |
| J11 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate additional path normalization guards (empty path, backslash, dot segment) | `P01` |
| J12 | `PREPARED_UNTESTED` | `tests/map/release.test.mjs` | Validate bootstrap response Content-Type rejection (text/html and missing MIME header) | `P01` |
| J13 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate checkCode accepts GEOMETRY_UNAVAILABLE and INCOMPLETE_DATASET states | `P02` |
| J14 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate checkCode rejection on wrong country_iso, null sources/offices, string booleans | `P02` |
| J15 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate checkGeometry tuple arity, NaN/infinite coordinates, latitude 91, and endpoint polygon | `P02` |
| J16 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate checkGeometry MultiPolygon with holes and literal bounding box computation | `P02` |
| J17 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate postal 20,000-vertex display budget (accept 20,000, reject 20,001) | `P02` |
| J18 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate checkPage accepts COMPLETE_EMPTY state with exact 0 counts | `P02` |
| J19 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate checkPage accepts POINT_CONTACT relation with exact 0 shared length | `P02` |
| J20 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate neighbour page size boundary (accept 16 distinct neighbours, reject 17) | `P02` |
| J21 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate neighbour total count boundary (accept 128 with cursor, reject 129) | `P02` |
| J22 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate opaque continuation cursor length (accept 1,024 chars, reject 1,025) | `P02` |
| J23 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate prior-page consistency checks (reject adjacency_release_id and total_count drift) | `P02` |
| J24 | `PREPARED_UNTESTED` | `tests/map/postal.test.mjs` | Validate checkPage rejection of target PIN as neighbour and malformed neighbour PIN | `P02` |
| J25 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search page size boundaries (accept 0, 49, 50 distinct results; reject 51) | `P03` |
| J26 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search query UTF-8 length boundary (accept 128 bytes, reject 129 bytes, reject DEL) | `P03` |
| J27 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate aggregate search geometry vertex display budget (accept 20,000, reject 20,001) | `P03` |
| J28 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate decimal OSM ID lexical format ('0', '01', 21 digits reject; node:1 and way:1 distinct) | `P03` |
| J29 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search feature with null geometry and unsupported_relation status | `P03` |
| J30 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search Point coordinate tuple arity, geographic endpoints, and out-of-range bounds | `P03` |
| J31 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search release provenance fields (prepared_sha256, coverage_release_id, source_id/date) | `P03` |
| J32 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search page rejection of exhaustive:true, confidence:'high', and wrong coverage_rule | `P03` |
| J33 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search feature label display length (accept 4,096 chars, reject 4,097 chars, reject empty) | `P03` |
| J34 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search address key length (256/257) and value length (16,384/16,385), reject numeric values | `P03` |
| J35 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate search next_cursor string length (accept 4,096 chars, reject 4,097, reject number) | `P03` |
| J36 | `PREPARED_UNTESTED` | `tests/map/discovery.test.mjs` | Validate sameFeature comparison on modified label text and modified address values | `P03` |
| J37 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate truck SI dimensions lower/upper boundary endpoints and step rules | `P04` |
| J38 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate truck dimension lexical format rejection (scientific notation, sign, whitespace, comma) | `P04` |
| J39 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate checkRouteCapabilities rejection of duplicate modes and string available flags | `P04` |
| J40 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate route capabilities rejection of departure_time:true, eta_model:'live', bad coverage_snapshot | `P04` |
| J41 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate checkDirections rejection of negative duration, NaN duration, and infinite leg distance | `P04` |
| J42 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate route shape vertex upper limit (accept exactly 1,000 vertices) | `P04` |
| J43 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate directed edge walks format (nondecimal edge_id, 21-digit way_id, non-boolean forward, equal indices) | `P04` |
| J44 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate maneuver index continuity and coverage (discontinuous start, incomplete end index) | `P04` |
| J45 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate bicycle dismount exception (pedestrian/foot accepted for bicycle; car rejected) | `P04` |
| J46 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate routeRequest rejection when advertised mode has available:false | `P04` |
| J47 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate optional save_selection token format (accept 64-char hex, reject 63-char, sha256: prefix, nonhex) | `P04` |
| J48 | `PREPARED_UNTESTED` | `tests/map/directions.test.mjs` | Validate maximum distinct route alternatives (accept 3 routes for 2 stops; reject 4 routes) | `P04` |
| J49 | `REVIEW_COMPLETE` | `apps/web/src/map/model.ts` | Review discrepancy: publicReference accepts 1-19 digits ({0,18}) vs parseView/discovery 1-20 digits ({0,19}) | `None` |
| J50 | `PREPARED_UNTESTED` | `tests/map/model.test.mjs` | Validate validateFilters preserves caller state with Object.freeze and rejects string booleans | `P05` |
| J51 | `PREPARED_UNTESTED` | `tests/map/workflows.test.mjs` | Validate parseView rejection of incomplete public selection parameter groups | `P06` |
| J52 | `PREPARED_UNTESTED` | `tests/map/workflows.test.mjs` | Validate postal corners parameter values (corners=0 undefined, corners=1 true, corners=2 reject, orphan reject) | `P06` |
| J53 | `PREPARED_UNTESTED` | `tests/map/model.test.mjs` | Validate viewLink parameter range checks (reject zoom 23, lat 90, pitch 61 before link generation) | `P05` |
| J54 | `PREPARED_UNTESTED` | `tests/map/location.test.mjs` | Validate locationFix rejection of latitude 91, longitude Infinity, and latitude NaN | `P07` |
| J55 | `PREPARED_UNTESTED` | `tests/map/location.test.mjs` | Validate locationFix acceptance of canonical geographic endpoint coordinates (-180,-90) and (180,90) | `P07` |
| J56 | `PREPARED_UNTESTED` | `tests/map/model.test.mjs` | Validate parseView duplicate query parameter rejection after URL decoding (?lon=1&%6con=2) | `P05` |
| J57 | `PREPARED_UNTESTED` | `docs/development/README.md` | Add relative navigation links to RELEASE-POOLS.md, NATIVE-ENGINE-JOBS.md, and OSM-STAGING.md | `P08` |
| J58 | `PREPARED_UNTESTED` | `docs/development/SEARCH-UI.md` | Clarify allowable public selection references vs transient/private query tab-memory data | `P09` |
| J59 | `PREPARED_UNTESTED` | `docs/development/DIRECTIONS.md` | Link later bounded native road binding (OG20/P10-W02) and saved-route reload (OG21/P10-W04) | `P10` |
| J60 | `PREPARED_UNTESTED` | `docs/testing/AUTOMATION.md` | Add compact four-row native engine jobs command index table (engine, regional, tiles, search-scale) | `P11` |
| J61 | `PREPARED_UNTESTED` | `docs/development/POSTAL-EXPLORER.md` | Link configured four-service workspace in RELEASE-POOLS.md vs standalone explorer fixture | `P12` |
| J62 | `ALREADY_COVERED` | `docs/development/CLIENT-COMPATIBILITY.md` | Guide already comprehensively documents one-shot fix, tab memory, sharing pause, and coordinate fallback | `None` |
| J63 | `REVIEW_COMPLETE` | `config/public-release.example.json` | Compact field map review: 18 fields correspond 1-to-1 with releasestartup.Config; zero mismatches | `None` |
| J64 | `REVIEW_COMPLETE` | `apps/web/src/map/release.ts` | Review telemetry vs CP-023: decoding/identity validation errors throw without structured console logging | `None` |

## J01 — Release base URL validation
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:7-10` covers concurrent connects; no constructor base URL validation test.
- Coverage mapping: gap: Constructor URL parsing and scheme/credential/query/fragment/slash checks in `ReleaseClient.constructor` were not tested directly.; proposed: Dedicated unit test checking acceptance of `base` and rejection of `ftp:`, embedded credentials, search query, fragment, and missing trailing slash throwing `INVALID_RELEASE_BASE`.; decision: New test added (`release base URL constructor validates protocol, credentials, query, fragment and trailing slash`). Separate test is justified by distinct constructor contract.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint. Active session works on postal-source/catalogue bridge.
- Expected literals and how the contract supports them: Throws `/INVALID_RELEASE_BASE/` per `apps/web/src/map/release.ts:22-24`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J02 — Missing and wrong response contract headers
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:15-18` tests 409, 426, 503, 200 wrong release hash, but not missing headers or wrong contract version.
- Coverage mapping: gap: Responses with missing `X-Maps-Release`, missing `X-Maps-Contract`, or `X-Maps-Contract: 2` were not explicitly tested.; proposed: Extend existing expiry/mismatch test with 3 independent Headers cases asserting `RELEASE_CONTEXT_MISMATCH`, pin preservation, and exact count update.; decision: Extend existing test `expiry, mismatch and unavailable fail without fetching a new context; domain errors retain status`.
- Applicable CP IDs: CP-001, CP-002, CP-018, CP-026
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Rejects with `/RELEASE_CONTEXT_MISMATCH/` per `apps/web/src/map/release.ts:76`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J03 — Rate-limited public response
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:17` status table tests `409`, `426`, `503`, and `200` mismatch; `429` is absent.
- Coverage mapping: gap: HTTP 429 response handling in `ReleaseClient.fetch` (`response.status === 429`) was missing from the status table.; proposed: Add `[429, 'a', 'RELEASE_UNAVAILABLE']` to the status table, preserving pin and updating exact fetch count.; decision: Extend existing status table in test 3.
- Applicable CP IDs: CP-001, CP-002, CP-018, CP-026
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Rejects with `/RELEASE_UNAVAILABLE/` per `apps/web/src/map/release.ts:75`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J04 — Complete credential-free request options
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:11-13` tests `credentials: omit`, `redirect: error`, `cache: no-store`.
- Coverage mapping: gap: `referrerPolicy: no-referrer`, search GET `Accept: application/json`, and graph POST `Content-Type: application/json` were not verified.; proposed: Extend the captured request loop to assert `referrerPolicy: no-referrer` on all requests, `rows[1].init.method === 'GET'` with `Accept`, and `rows[2].init.headers['Content-Type'] === 'application/json'`.; decision: Extend existing captured-request loop in test 2; zero network calls added.
- Applicable CP IDs: CP-001, CP-002, CP-018, CP-026
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Literal header and policy checks matching `apps/web/src/map/release.ts:37,73`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J05 — Strict request helper versus domain-response fetch
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:17` tests domain 422 preserving status via `fetch()`.
- Coverage mapping: gap: The strict `request()` helper method contract (`if (!response.ok) throw new ReleaseError('RELEASE_UNAVAILABLE')`) was not asserted.; proposed: Add `await assert.rejects(c.request('graph', 'query'), /RELEASE_UNAVAILABLE/);` alongside the 422 fetch check, updating count.; decision: Extend existing 422 assertion in test 3.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Rejects with `/RELEASE_UNAVAILABLE/` per `apps/web/src/map/release.ts:81`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J06 — Inclusive 64 KiB JSON decode limit
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:20` tests 65,537 bytes rejected and a small JSON accepted.
- Coverage mapping: gap: Inclusive upper bound test for exact 65,536-byte payload was missing.; proposed: Construct valid JSON string with quote, 65,534 'x' characters, and quote (exactly 65,536 bytes via TextEncoder) and assert successful decode.; decision: Extend existing bounded decoding test in test 4.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Decoded string equals `'x'.repeat(65534)` per `apps/web/src/map/release.ts:94,97`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J07 — UTF-8 sequence split across stream chunks
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:20` tests invalid single byte `new Uint8Array([255])`.
- Coverage mapping: gap: Valid multi-byte sequence divided across streaming chunks was not tested in `publicJSON`.; proposed: Construct ReadableStream with chunk 1 ending in `0xc3` and chunk 2 starting with `0xa9` (U+00E9 for "café") and assert successful decode to "café".; decision: Extend test 4 using standard web ReadableStream.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Decodes to `'café'` per `apps/web/src/map/release.ts:99-100`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J08 — Absent body and malformed JSON decode
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:20` tests oversized body and invalid UTF-8 bytes.
- Coverage mapping: gap: Direct `publicJSON(new Response(null))` and `publicJSON(new Response("{"))` rejection paths were missing.; proposed: Assert rejection with `INVALID_RELEASE_CONTEXT` for null response body and incomplete JSON syntax.; decision: Extend test 4.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/INVALID_RELEASE_CONTEXT/` per `apps/web/src/map/release.ts:95,100`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J09 — Safe request correlation in failure logs
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:33-38` tests stage, operation, elapsed_ms, and private canary exclusion.
- Coverage mapping: gap: Validation of `X-Request-ID` allowlist regex (`/^[a-zA-Z0-9-]{1,80}$/`) was missing.; proposed: Add failed responses with valid `X-Request-ID: owned-42` (asserted logged as `owned-42`) and invalid `bad id` (asserted logged as `null`).; decision: Extend test 5 on connected client.
- Applicable CP IDs: CP-002, CP-018, CP-023
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: `'owned-42'` and `null` per `apps/web/src/map/release.ts:17`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J10 — Failure callback receives the finite error code
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:33-38` tests console logging on failure, but does not exercise `onFailure`.
- Coverage mapping: gap: `ReleaseClient.onFailure` callback invocation on service transport error was unexercised.; proposed: Attach `onFailure` listener collecting error codes, trigger controlled 503, assert callback received `['RELEASE_UNAVAILABLE']` and pin preserved.; decision: Extend test 5.
- Applicable CP IDs: CP-001, CP-002, CP-018, CP-023
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: `['RELEASE_UNAVAILABLE']` per `apps/web/src/map/release.ts:16`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J11 — Additional path normalization guards
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:13` checks `../query`, `%2e%2e/query`, `/query`, `query#x`, `https://other/query`.
- Coverage mapping: gap: Empty path, literal backslash, and interior dot segment (`query/./next`) were not tested.; proposed: Add `''`, `'query\\next'`, and `'query/./next'` to the rejected path list in test 2.; decision: Extend existing loop in test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/INVALID_RELEASE_PATH/` per `apps/web/src/map/release.ts:63`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J12 — Bootstrap MIME rejection
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/release.test.mjs` (`e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `tests/map/release.test.mjs:28` tests malformed/empty JSON and version/base mismatches with application/json.
- Coverage mapping: gap: Valid bootstrap payload delivered with `text/html` or explicitly absent `Content-Type` was not tested.; proposed: Assert `publicStartup` returns `null` when valid body is delivered with `headers: {'content-type': 'text/html'}` or `headers: new Headers()`.; decision: Extend bootstrap testing loop in test 4.
- Applicable CP IDs: CP-001, CP-002, CP-018, CP-026
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Returns `null` per `apps/web/src/map/release.ts:114`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P01` targeting `tests/map/release.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J13 — Known PIN unavailable and incomplete states
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:10` verifies `AVAILABLE` state and rejects unrelated `COMPLETE_EMPTY` code state.
- Coverage mapping: gap: Valid positive cases for `GEOMETRY_UNAVAILABLE` and `INCOMPLETE_DATASET` were missing.; proposed: Assert checkCode accepts responses with `state: 'GEOMETRY_UNAVAILABLE', geometry_available: false` and `state: 'INCOMPLETE_DATASET', dataset_complete: false`.; decision: Extend test 1 in `tests/map/postal.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Preserves state and boolean flags per `apps/web/src/map/postal.ts:11-12`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J14 — Postal response metadata types
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:10` tests country_iso US, postal_code 234567, state COMPLETE_EMPTY, bad release_id.
- Coverage mapping: gap: Rejection of `release.country_iso !== 'IN'`, `sources: null`, `offices: null`, and string-coerced booleans was missing.; proposed: Add individual mutations for release country_iso, null sources/offices, and string boolean values.; decision: Extend mutation array in test 1.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/inconsistent/` per `apps/web/src/map/postal.ts:11`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J15 — Postal coordinate tuple and finite bounds
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:12` tests non-Polygon Point type and longitude 181.
- Coverage mapping: gap: Checks for 3-number positions, NaN longitude, infinite latitude, latitude 91, and valid endpoint coordinates were missing.; proposed: Accept valid polygon at `[[-180,-90],[180,-90],[180,90],[-180,90],[-180,-90]]` and reject 3-number tuple, NaN, Infinity, and latitude 91.; decision: Extend geometry checks in test 1.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts endpoint polygon; rejects malformed geometries per `apps/web/src/map/postal.ts:17`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J16 — Multipart bounds include holes and all components
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:11` bounds test uses a single simple polygon `[[0,0],[1,1]]`.
- Coverage mapping: gap: MultiPolygon geometry containing separate parts and an interior hole was not verified in `checkGeometry` or `bounds`.; proposed: Construct valid MultiPolygon with two parts (one with inner hole) and assert checkGeometry acceptance and independent bounds `[[0,0],[30,30]]`.; decision: Extend geometry assertions in test 1.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: `bounds([multiF])` returns `[[0,0],[30,30]]` per `apps/web/src/map/postal.ts:30-33`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J17 — Postal 20,000-vertex display budget
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:11-12` tests 4-vertex polygon.
- Coverage mapping: gap: Display budget boundary (`++vertices > 20000`) had no boundary test at 20,000 and 20,001 vertices.; proposed: Create closed ring with exactly 20,000 vertices (accepted) and 20,001 vertices (rejected with `/display budget/`).; decision: Extend test 1.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts 20,000; throws `/display budget/` at 20,001 per `apps/web/src/map/postal.ts:17`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J18 — Complete empty neighbour result
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:16` tests rejection of inconsistent count states.
- Coverage mapping: gap: Positive verification of valid `COMPLETE_EMPTY` page (`state: 'COMPLETE_EMPTY', total_count: 0, returned_count: 0, features: []`) was absent.; proposed: Assert checkPage accepts valid COMPLETE_EMPTY page with exact 0 counts.; decision: Extend test 2 in `tests/map/postal.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: `total_count === 0`, `state === 'COMPLETE_EMPTY'` per `apps/web/src/map/postal.ts:22,24`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J19 — Corner contact with zero shared length
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:17` asserts rejection of `POINT_CONTACT` with shared length `1`.
- Coverage mapping: gap: Positive acceptance of `POINT_CONTACT` with `shared_border_m: 0` was not tested.; proposed: Mutate neighbour feature to `POINT_CONTACT` and `0` metres, assert acceptance and preservation of 0 length.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: `shared_border_m === 0`, `relation === 'POINT_CONTACT'` per `apps/web/src/map/postal.ts:26`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J20 — Neighbour page size 16 versus 17
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:15-16` tests 1-item page and 2-item duplicate rejection.
- Coverage mapping: gap: PAGE_SIZE boundary (accepting 16 distinct neighbours, rejecting 17) was not tested.; proposed: Construct page with 16 distinct valid neighbour features (accepted), and 17 distinct features (rejected).; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts 16; throws at 17 per `apps/web/src/map/postal.ts:22` (`p.features.length > PAGE_SIZE`).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J21 — Neighbour total 128 versus 129
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:16` tests rejection of `total_count: 129`.
- Coverage mapping: gap: Positive acceptance of inclusive upper bound `total_count: 128` with continuation was missing.; proposed: Construct page with 1 loaded item, `total_count: 128`, and next_cursor (accepted), and reject when mutated to 129.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: `total_count === 128` accepted; throws on 129 per `apps/web/src/map/postal.ts:22`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J22 — Postal continuation length 1,024 versus 1,025
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:16` tests empty cursor `next_cursor: ''`.
- Coverage mapping: gap: Cursor length boundary (1,024 characters accepted, 1,025 rejected) was not tested.; proposed: Test `next_cursor` with 1,024 ASCII characters (accepted and preserved) and 1,025 characters (rejected).; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Preserves 1,024-char string; throws on 1,025 per `apps/web/src/map/postal.ts:22` (`p.next_cursor.length > 1024`).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J23 — Continuation graph and total drift
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:18` tests `algorithm_version` mismatch against prior page.
- Coverage mapping: gap: Rejection on `adjacency_release_id` drift and `total_count` drift across pagination continuation was missing.; proposed: Construct valid second page with prior page; assert rejection when `adjacency_release_id` or `total_count` changes.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/The postal release changed/` per `apps/web/src/map/postal.ts:23`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J24 — Self-neighbour and malformed neighbour code
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/postal.test.mjs` (`3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`)
  - Implementation file: `apps/web/src/map/postal.ts` (`95aea04161cc4c4263608667b7fb3692d270e3cdea580c27dab0874b05c9894b`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `tests/map/postal.test.mjs:16` tests duplicate neighbour IDs `[feature(), feature()]`.
- Coverage mapping: gap: Rejection of target PIN appearing as its own neighbour (`c === target.postal_code`) and non-digit PIN code was missing.; proposed: Add tests asserting checkPage throws if features include target PIN ('123456') or code with letters ('12345a').; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/Postal neighbour identity is inconsistent/` per `apps/web/src/map/postal.ts:26`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P02` targeting `tests/map/postal.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J25 — Search page 0, 49, 50 and 51 distinct results
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:14` tests `Array(51).fill(feature)` (conflating duplicate IDs with size overflow).
- Coverage mapping: gap: Exact acceptance of 0, 49, and 50 distinct results and rejection of 51 distinct results was not tested.; proposed: Generate distinct features with unique IDs/osm_ids, assert acceptance at 0, 49, and 50 items, and assert rejection at 51 items.; decision: Extend test 2 in `tests/map/discovery.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts <= 50; throws on 51 per `apps/web/src/map/discovery.ts:14`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J26 — Exact 129-byte search-text refusal
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:18` tests 128 bytes (64 'é') accepted and 130 bytes (65 'é') rejected.
- Coverage mapping: gap: Immediate 129-byte boundary and DEL (`\x7f`) character refusal were missing.; proposed: Assert 128 ASCII bytes accepted, 129 ASCII bytes rejected, and DEL control character rejected.; decision: Extend test 3 in `tests/map/discovery.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts 128 bytes; throws at 129 and DEL per `apps/web/src/map/discovery.ts:38`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J27 — Aggregate search geometry vertex limit
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:10,14` tests Point geometries.
- Coverage mapping: gap: Aggregate vertex budget across multiple features (`++vertices > 20000`) had no boundary test.; proposed: Construct two LineString features with 10,000 vertices each (total 20,000, accepted), then add 1 vertex to reach 20,001 (rejected).; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts 20,000; throws on 20,001 per `apps/web/src/map/discovery.ts:20`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J28 — Typed decimal source identity
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:14` tests mismatched id/osm_id and duplicate feature rejection.
- Coverage mapping: gap: Rejection of '0', '01', and 21-digit IDs, and positive acceptance of same-number different types (`node:1` and `way:1`), were missing.; proposed: Add invalid decimal mutations for '0', '01', and 21-digit strings, and verify acceptance of `node:1` and `way:1` together.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Rejects per regex `/^[1-9][0-9]{0,19}$/` in `apps/web/src/map/discovery.ts:18`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J29 — Explicit geometry-unavailable feature
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:14` asserts rejection of null geometry when supported_coverage is true.
- Coverage mapping: gap: Positive verification of honest unavailable feature (`geometry: null`, `supported_coverage: false`, `geometry_status: 'unsupported_relation'`) was absent.; proposed: Construct feature with null geometry, false supported_coverage, and server-defined 'unsupported_relation' status; assert page acceptance and null featureEndpoint.; decision: Extend test 1 in `tests/map/discovery.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: `featureEndpoint()` returns `null` per `apps/web/src/map/discovery.ts:26`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J30 — Search coordinate tuple and geographic limits
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:14` tests NaN and nested `[[77,12]]` coordinate errors.
- Coverage mapping: gap: Checks for 3-number position arity, longitude 181, latitude 91, and valid geographic endpoints (`[-180,-90]`, `[180,90]`) were missing.; proposed: Assert acceptance of canonical Point at `[-180,-90]` and `[180,90]`, and rejection of 3-number coordinates, longitude 181, and latitude 91.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts endpoints; rejects out-of-range coordinates per `apps/web/src/map/discovery.ts:20`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J31 — Search release provenance field validation
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:14` tests index_release, production_admitted, and source_sha256.
- Coverage mapping: gap: Rejection of invalid prepared_sha256, malformed coverage_release_id, empty source_id, and numeric source_effective_at was not covered.; proposed: Add separate mutation cases for prepared_sha256, coverage_release_id, source_id, and source_effective_at.; decision: Extend mutation array in test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/inconsistent/` per `apps/web/src/map/discovery.ts:14`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J32 — No invented exhaustive or confidence claims
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:14` tests address_verified and ambiguity mutations.
- Coverage mapping: gap: Rejection of `exhaustive: true`, `confidence: 'high'`, and wrong `coverage_rule` was not covered.; proposed: Add mutations setting exhaustive: true, confidence: 'high', and coverage_rule: 'wrong'.; decision: Extend mutation array in test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/inconsistent/` per `apps/web/src/map/discovery.ts:14`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J33 — Search label display length
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:14` tests `label: null`.
- Coverage mapping: gap: Label string length boundaries (empty text, 4,096 chars accepted, 4,097 chars rejected) were missing.; proposed: Assert acceptance and exact preservation of 4,096-char label text, and rejection of 4,097-char and empty label text.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts 4,096; throws on empty and 4,097 per `apps/web/src/map/discovery.ts:18`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J34 — Address key/value boundaries
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:14` tests `address: null`.
- Coverage mapping: gap: Address key length (256/257), value length (16,384/16,385), and non-string value rejection were missing.; proposed: Assert acceptance of 256-char key and 16,384-char value, and rejection of 257-char key, 16,385-char value, and number value.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts limits; throws on overflow per `apps/web/src/map/discovery.ts:18`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J35 — Search continuation display length
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:8` uses `next_cursor: null`.
- Coverage mapping: gap: Search next_cursor length boundaries (4,096 chars accepted, 4,097 chars and non-string rejected) were not tested.; proposed: Assert acceptance and exact preservation of 4,096-char ASCII next_cursor, and rejection of 4,097 chars and numeric cursor.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts 4,096; throws on 4,097 per `apps/web/src/map/discovery.ts:14` (`p.next_cursor.length > 4096`).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J36 — Resolved feature label and address drift
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/discovery.test.mjs` (`ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`)
  - Implementation file: `apps/web/src/map/discovery.ts` (`64297c9418070920c7b25a64703424888f263e38fb204472992f5c0687503e70`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `tests/map/discovery.test.mjs:11` tests identical clone (true) and coordinates change (false).
- Coverage mapping: gap: `sameFeature` sensitivity to label text changes and address attribute changes was not tested.; proposed: Assert sameFeature returns false when only label.text is modified and when only address.street is modified.; decision: Extend test 1 in `tests/map/discovery.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Returns `false` per `apps/web/src/map/discovery.ts:29`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P03` targeting `tests/map/discovery.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J37 — Truck SI dimension endpoints
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:14-15` tests one accepted truck and selected invalid examples.
- Coverage mapping: gap: Inclusive lower and upper endpoints across all four truck dimensions (height, width, length, weight) were not verified.; proposed: Assert acceptance for all lower endpoints (0.1m, 0.1m, 0.1m, 100kg) and upper endpoints (10m, 5m, 30m, 100000kg), and rejection of out-of-range values.; decision: Extend test 1 in `tests/map/directions.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Matches limits in `apps/web/src/map/directions.ts:26-27`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J38 — Truck lexical numeric forms
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:15` tests decimal precision ('3.001') and empty string ('').
- Coverage mapping: gap: Rejection of scientific notation ('3e0'), sign prefix ('+3'), whitespace (' 3'), and commas ('3,0') was missing.; proposed: Add tests asserting routeRequest throws on '3e0', '+3', ' 3', and '3,0' for truck dimensions.; decision: Extend test 1.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws per regex `/^\d+(?:\.\d{1,2})?$/` in `apps/web/src/map/directions.ts:27`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J39 — Duplicate advertised routing mode
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:22` tests unknown mode motorcycle.
- Coverage mapping: gap: Rejection of duplicate mode entries and string-coerced available flags was not tested.; proposed: Assert checkRouteCapabilities rejects duplicate mode in modes list, and rejects mode with `available: 'true'`.; decision: Extend test 3 in `tests/map/directions.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/inconsistent/` per `apps/web/src/map/directions.ts:15`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J40 — Static capabilities and coverage identity
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:22` tests live_traffic: true, production_admitted: true, and empty profile_gate.
- Coverage mapping: gap: Checks for `departure_time: true`, `eta_model: 'live'`, and malformed `coverage_snapshot` were missing.; proposed: Add capability mutations for departure_time, eta_model, and coverage_snapshot.; decision: Extend test 3.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/inconsistent/` per `apps/web/src/map/directions.ts:15-16`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J41 — Nonfinite and negative SI route summaries
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:19` tests mismatched distance sum (9999).
- Coverage mapping: gap: Rejection of negative duration, NaN duration, infinite leg distance, and negative maneuver duration was missing.; proposed: Add mutations setting duration_s: -1, duration_s: NaN, leg distance_m: Infinity, and maneuver duration_s: -1.; decision: Extend test 2 in `tests/map/directions.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/inconsistent/` per `apps/web/src/map/directions.ts:11,36,39,43` (`finite()`).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J42 — Exactly 1,000 route vertices
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:19` tests rejection of 1,001 vertices (`Array(1001).fill([77,12])`).
- Coverage mapping: gap: Positive acceptance at the inclusive upper limit (exactly 1,000 coordinate positions) was not verified.; proposed: Construct valid 1,000-position straight line between endpoints, set end indices to 999, assert acceptance and unchanged coordinates length.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts 1,000 vertices; rejects 1,001 per `apps/web/src/map/directions.ts:40` (`++vertices > 1000`).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J43 — Directed edge lexical and interval guards
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:18` verifies valid large string edge ID ('9007199254740993').
- Coverage mapping: gap: Rejection of nondecimal edge_id, 21-digit osm_way_id, non-boolean forward, and equal begin/end shape indices was missing.; proposed: Add separate edge_walks mutations asserting checkDirections refusal for each invalid property.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/inconsistent/` per `apps/web/src/map/directions.ts:45`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J44 — Maneuver continuity and final coverage
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:19` tests out-of-range maneuver end index (`end_shape_index = 99`).
- Coverage mapping: gap: Rejection when begin_shape_index != 0 (discontinuous start) and end_shape_index != last coordinate index was missing.; proposed: Mutate begin_shape_index to 1 (skipping position 0) and end_shape_index to 0 (failing to reach last position), asserting refusal.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/inconsistent/` per `apps/web/src/map/directions.ts:43,44` (`m.begin_shape_index !== end`, `end !== l.coordinates.length - 1`).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J45 — Bicycle dismount representation
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:19` tests transit travel_mode rejected for car.
- Coverage mapping: gap: Positive verification of valid pedestrian/foot dismount maneuver for bicycle profile was absent from unit tests.; proposed: Create bicycle request and result with `maneuver_modes: [[{travel_mode:'pedestrian', travel_type:'foot'}]]`, assert acceptance, and assert rejection if travel_type is changed to 'car'.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts dismount per `apps/web/src/map/directions.ts:43`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J46 — Unavailable advertised mode request
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:10-16` tests routeRequest with all modes available.
- Coverage mapping: gap: Route request rejection when an advertised mode has `available: false` was not tested directly.; proposed: Clone capabilities, mark car available: false, and assert routeRequest throws `/This travel mode is unavailable/`.; decision: Extend test 1.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/This travel mode is unavailable/` per `apps/web/src/map/directions.ts:23`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J47 — Optional opaque save-selection token format
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:9` result() fixture omits `save_selection`.
- Coverage mapping: gap: Explicit format validation of `save_selection` (64 lowercase hex chars) was not tested.; proposed: Accept 64-character lowercase hex string and reject 63 characters, `sha256:` prefix, and non-hex character.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Matches regex `/^[a-f0-9]{64}$/` in `apps/web/src/map/directions.ts:33`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J48 — Maximum distinct alternatives
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/directions.test.mjs` (`07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`)
  - Implementation file: `apps/web/src/map/directions.ts` (`bd50f0a8de6ca975ebe049f9966080aa7ccf2de72d67a3f686fb825dc5bd402e`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `tests/map/directions.test.mjs:19` tests rejection of duplicate route IDs.
- Coverage mapping: gap: Three distinct route alternatives maximum for a 2-stop request was not tested directly.; proposed: Assert acceptance of 3 distinct routes with valid hashes, and rejection when 4 distinct routes are provided.; decision: Extend test 2.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Accepts 3; throws at 4 per `apps/web/src/map/directions.ts:34` (`s.routes.length > (q.locations.length === 2 ? 3 : 1)`).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P04` targeting `tests/map/directions.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J49 — Public source-reference length consistency review
- Status: `REVIEW_COMPLETE`
- Before/after reviewed input SHA-256 map:
  - Target file: `apps/web/src/map/model.ts` (`b30dd18c21aa840b50f330f6854dd5e1ce5d95d38b3ff887401c73c76e460d8c`)
  - Implementation file: `apps/web/src/map/model.ts` (`b30dd18c21aa840b50f330f6854dd5e1ce5d95d38b3ff887401c73c76e460d8c`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `apps/web/src/map/model.ts:49` vs `apps/web/src/map/model.ts:30` and `apps/web/src/map/discovery.ts:18`.
- Coverage mapping: gap: Discrepancy in decimal ID length regex between publicReference and parseView/discovery.; proposed: Detailed review report on decimal length contracts (19 digits in publicReference vs 20 digits in parseView/discovery). No code patch.; decision: Read-only review complete; no patch authored.
- Applicable CP IDs: CP-002, CP-006, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: publicReference requires `^osm:(node|way|relation):[1-9][0-9]{0,18}$` (19 digits maximum), whereas parseView uses `^osm:(node|way|relation):[1-9][0-9]{0,19}$` and discovery uses `^[1-9][0-9]{0,19}$` (20 digits maximum). A 20-digit tile reference (e.g. `osm:node:10000000000000000000`) passes parseView at line 30 but returns null in publicReference at line 49.
- Exact command, cwd, exit code, measured elapsed if available: `None (read-only review).`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Explicit no-patch: REVIEW_COMPLETE.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J50 — Filter validator preserves caller state
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/model.test.mjs` (`d16db3e824f477c29b42c64273dd4604368e7b513e709986041b3fdc15173996`)
  - Implementation file: `apps/web/src/map/model.ts` (`b30dd18c21aa840b50f330f6854dd5e1ce5d95d38b3ff887401c73c76e460d8c`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `tests/map/model.test.mjs:12` tests rejection of unknown highway 'sql'.
- Coverage mapping: gap: Immutability / preservation of frozen caller input, false roads/pois normalization, and string boolean rejection were missing.; proposed: Pass Object.freeze input with frozen highways array to validateFilters, assert normalized return, exact false values, unchanged input, and rejection of string booleans.; decision: Extend test 2 in `tests/map/model.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Returns `{roads:false,pois:false,highways:['primary','service']}`; throws on string booleans per `apps/web/src/map/model.ts:15-17`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p05_model_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P05` targeting `tests/map/model.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J51 — Incomplete public-selection groups
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/workflows.test.mjs` (`c5b382accf75f31ef5becb2efec15a10971c0c1fcec52de354680fa6e50da75c`)
  - Implementation file: `apps/web/src/map/model.ts` (`b30dd18c21aa840b50f330f6854dd5e1ce5d95d38b3ff887401c73c76e460d8c`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `tests/map/workflows.test.mjs:14` checks `?pin=012345` (missing postal_release) and `?feature=...` (missing index).
- Coverage mapping: gap: Isolation of individual members: `postal_release` alone, `tile` alone, `tile_release` alone, and remaining search sub-group partial combinations.; proposed: Add invalid query fixtures for each individual isolated member and partial search group.; decision: Extend invalid queries list in test 1 of `tests/map/workflows.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/The view link contains an unsupported or duplicate parameter|Incomplete public selection/` per `apps/web/src/map/model.ts:22,31`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p06_workflows_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P06` targeting `tests/map/workflows.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J52 — Explicit postal corner-link values
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/workflows.test.mjs` (`c5b382accf75f31ef5becb2efec15a10971c0c1fcec52de354680fa6e50da75c`)
  - Implementation file: `apps/web/src/map/model.ts` (`b30dd18c21aa840b50f330f6854dd5e1ce5d95d38b3ff887401c73c76e460d8c`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `tests/map/workflows.test.mjs:11-13` tests complete selection with corners: true.
- Coverage mapping: gap: Verification of `corners=0` (corners omitted/undefined), `corners=1` (corners true), `corners=2` (rejected), and orphan `?corners=1` (rejected) was missing.; proposed: Assert parseView handles `corners=0` and `corners=1` correctly, and throws on `corners=2` or orphan `?corners=1`.; decision: Extend test 1 in `tests/map/workflows.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: corners=0 -> undefined; corners=1 -> true; corners=2/orphan throws per `apps/web/src/map/model.ts:32-33`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p06_workflows_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P06` targeting `tests/map/workflows.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J53 — Generated invalid views fail before sharing
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/model.test.mjs` (`d16db3e824f477c29b42c64273dd4604368e7b513e709986041b3fdc15173996`)
  - Implementation file: `apps/web/src/map/model.ts` (`b30dd18c21aa840b50f330f6854dd5e1ce5d95d38b3ff887401c73c76e460d8c`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `tests/map/model.test.mjs:14-19` tests valid viewLink roundtrip and invalid origins.
- Coverage mapping: gap: Verification that `viewLink` rejects out-of-range View objects before generating a link was missing.; proposed: Assert viewLink throws when zoom is 23, lat is 90, or pitch is 61.; decision: Extend test 3 in `tests/map/model.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws via internal `parseView` check in `apps/web/src/map/model.ts:45`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p05_model_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P05` targeting `tests/map/model.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J54 — Location latitude and nonfinite fields
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/location.test.mjs` (`9efa930cc12b7072f8aae11e8edfe473f331075cfae2bdf35f505f0294e5b726`)
  - Implementation file: `apps/web/src/map/location.ts` (`8fe1772c9af1cd2171953a39e7b4acbf98fff26626f1bde717a951a78441d56b`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `tests/map/location.test.mjs:7` tests longitude 181 and NaN timestamp/accuracy.
- Coverage mapping: gap: Rejection of latitude 91, longitude Infinity, and latitude NaN was missing.; proposed: Extend invalid-platform-fix array with `latitude: 91`, `longitude: Infinity`, and `latitude: NaN`.; decision: Extend test 1 in `tests/map/location.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/Location was invalid/` per `apps/web/src/map/location.ts:5`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p07_location_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P07` targeting `tests/map/location.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J55 — Valid geographic endpoint fixes
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/location.test.mjs` (`9efa930cc12b7072f8aae11e8edfe473f331075cfae2bdf35f505f0294e5b726`)
  - Implementation file: `apps/web/src/map/location.ts` (`8fe1772c9af1cd2171953a39e7b4acbf98fff26626f1bde717a951a78441d56b`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `tests/map/location.test.mjs:6` tests only Bengaluru coordinates `[77.6, 12.975]`.
- Coverage mapping: gap: Acceptance of valid geographic endpoints `[-180, -90]` and `[180, 90]` was missing.; proposed: Assert locationFix accepts `[-180, -90]` and `[180, 90]` with current timestamp and valid accuracy.; decision: Extend test 1.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Returns `point: [-180, -90]` and `point: [180, 90]` per `apps/web/src/map/location.ts:5,8`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p07_location_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P07` targeting `tests/map/location.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J56 — Duplicate query keys after decoding
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `tests/map/model.test.mjs` (`d16db3e824f477c29b42c64273dd4604368e7b513e709986041b3fdc15173996`)
  - Implementation file: `apps/web/src/map/model.ts` (`b30dd18c21aa840b50f330f6854dd5e1ce5d95d38b3ff887401c73c76e460d8c`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `tests/map/model.test.mjs:9` tests literal duplicate `?z=14&z=15`.
- Coverage mapping: gap: Rejection of decoded alias duplicates such as `?lon=1&%6con=2` was missing.; proposed: Add `?lon=1&%6con=2` to the rejected query parameter array in test 2.; decision: Extend test 2 in `tests/map/model.test.mjs`.
- Applicable CP IDs: CP-001, CP-002, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Throws `/unsupported or duplicate parameter/` per `apps/web/src/map/model.ts:22` (`q.getAll(k).length !== 1`).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p05_model_cumulative.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P05` targeting `tests/map/model.test.mjs`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J57 — Development guide navigation links
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `docs/development/README.md` (`fb46791788ee5292c257ae1de7d8c44ac55647b4f08a5dcdd38ea78e5d57e40d`)
  - Implementation file: `docs/development/README.md` (`fb46791788ee5292c257ae1de7d8c44ac55647b4f08a5dcdd38ea78e5d57e40d`)
  - Contract/guide file: `docs/development/README.md` (`fb46791788ee5292c257ae1de7d8c44ac55647b4f08a5dcdd38ea78e5d57e40d`)
- Existing assertion and source/contract file:line references: `docs/development/README.md:15-18` links TELEMETRY.md and LIFECYCLE.md.
- Coverage mapping: gap: Missing navigation to later engineering guides: RELEASE-POOLS.md, NATIVE-ENGINE-JOBS.md, and OSM-STAGING.md.; proposed: Add concise paragraph with relative links identifying them as later bounded maps engineering.; decision: Update `docs/development/README.md`.
- Applicable CP IDs: CP-006, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Relative links to `RELEASE-POOLS.md`, `NATIVE-ENGINE-JOBS.md`, and `OSM-STAGING.md`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p08_readme.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P08` targeting `docs/development/README.md`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J58 — Search guide share-link scope clarification
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
  - Implementation file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
  - Contract/guide file: `docs/development/SEARCH-UI.md` (`125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`)
- Existing assertion and source/contract file:line references: `docs/development/SEARCH-UI.md:35` states view links share only the viewport.
- Coverage mapping: gap: Did not mention allowable public selection references (postal PIN, search feature, tile) supported by `model.ts`.; proposed: Add short paragraph clarifying bounded public references vs tab-only search query/private data.; decision: Update `docs/development/SEARCH-UI.md`.
- Applicable CP IDs: CP-006, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Wording aligned with `apps/web/src/map/model.ts:5,30-36`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p09_search_ui.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P09` targeting `docs/development/SEARCH-UI.md`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J59 — Directions guide later bounded integrations
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
  - Implementation file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
  - Contract/guide file: `docs/development/DIRECTIONS.md` (`31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`)
- Existing assertion and source/contract file:line references: `docs/development/DIRECTIONS.md:75-78` notes early proof limits regarding fractional road binding and saved-route reload.
- Coverage mapping: gap: Lacked links to later work packages OG20 (P10-W02) and OG21 (P10-W04) covering those exact extensions.; proposed: Add concise linking paragraph (under 100 words) referencing OG20 and OG21 plans while retaining proof boundaries.; decision: Update `docs/development/DIRECTIONS.md`.
- Applicable CP IDs: CP-006, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Links to OG20 (P10-W02) and OG21 (P10-W04).
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p10_directions_doc.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P10` targeting `docs/development/DIRECTIONS.md`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J60 — Automation guide native-job command index
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `docs/testing/AUTOMATION.md` (`eb84088388b4cdf3ba7c302d8749948141fa7a17b35ef45b50f8adb6b88374f9`)
  - Implementation file: `docs/testing/AUTOMATION.md` (`eb84088388b4cdf3ba7c302d8749948141fa7a17b35ef45b50f8adb6b88374f9`)
  - Contract/guide file: `docs/testing/AUTOMATION.md` (`eb84088388b4cdf3ba7c302d8749948141fa7a17b35ef45b50f8adb6b88374f9`)
- Existing assertion and source/contract file:line references: `docs/testing/AUTOMATION.md:83-110` lists E2E and foundation suites but lacks engine jobs command table.
- Coverage mapping: gap: No compact index for `make engine-jobs-test`, `make engine-regional-jobs-test`, `make tile-jobs-test`, and `make search-scale-jobs-test`.; proposed: Add compact 4-row markdown table mapping make commands to scripts and OG06 synthetic scopes.; decision: Update `docs/testing/AUTOMATION.md`.
- Applicable CP IDs: CP-006, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Exact recipe table matching `Makefile:203-217`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p11_automation.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P11` targeting `docs/testing/AUTOMATION.md`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J61 — Postal guide configured workspace note
- Status: `PREPARED_UNTESTED`
- Before/after reviewed input SHA-256 map:
  - Target file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
  - Implementation file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
  - Contract/guide file: `docs/development/POSTAL-EXPLORER.md` (`003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`)
- Existing assertion and source/contract file:line references: `docs/development/POSTAL-EXPLORER.md:33-40` documents standalone disposable PostGIS fixture.
- Coverage mapping: gap: Lacked reference to configured four-service workspace in RELEASE-POOLS.md.; proposed: Add short paragraph (under 90 words) linking RELEASE-POOLS.md and distinguishing same-pin/restart proof from standalone fixture.; decision: Update `docs/development/POSTAL-EXPLORER.md`.
- Applicable CP IDs: CP-006, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Links to `RELEASE-POOLS.md#configured-workspace`.
- Exact command, cwd, exit code, measured elapsed if available: `git apply --check /private/tmp/small-jobs-20261026/p12_postal_explorer.patch`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Patch key `P12` targeting `docs/development/POSTAL-EXPLORER.md`.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J62 — Location privacy boundary reference
- Status: `ALREADY_COVERED`
- Before/after reviewed input SHA-256 map:
  - Target file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
  - Implementation file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
  - Contract/guide file: `docs/development/CLIENT-COMPATIBILITY.md` (`f8aea532b4c8a05656816da3930071ea0d76ffd968091b78616b3527befee354`)
- Existing assertion and source/contract file:line references: `docs/development/CLIENT-COMPATIBILITY.md:49-57` comprehensively documents one-shot fix, tab memory, sharing pause, and fallback.
- Coverage mapping: gap: None. The guide explicitly and accurately covers all required privacy boundaries without confusing them.; proposed: No patch required; status ALREADY_COVERED.; decision: No change needed.
- Applicable CP IDs: CP-006, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Existing lines 49-57 provide exact and complete coverage.
- Exact command, cwd, exit code, measured elapsed if available: `None.`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Explicit no-patch: ALREADY_COVERED.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J63 — Startup example-to-config field map
- Status: `REVIEW_COMPLETE`
- Before/after reviewed input SHA-256 map:
  - Target file: `config/public-release.example.json` (`ad7c844855d1672aeb894e5c98d9d189831dddb6df655802a7385918051b891a`)
  - Implementation file: `internal/releasestartup/config.go` (`bb56cf9157bb4d41772b945c48404142ee23065ee50d8c09520d3205b8b6d1e5`)
  - Contract/guide file: `docs/development/RELEASE-POOLS.md` (`fa129ff5a1f99807e5436171c4c431c2a3c94bb8723be9dd3161be25d7ddc6d7`)
- Existing assertion and source/contract file:line references: `config/public-release.example.json` vs `internal/releasestartup/config.go:22-41,126-153`.
- Coverage mapping: gap: Verification of correspondence between config example and Go struct/validation.; proposed: Field map review documenting required paths, private files, release pins, and engineering mode. Zero mismatches found.; decision: Read-only review complete; no patch authored.
- Applicable CP IDs: CP-002, CP-006, CP-018
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: All 18 fields correspond 1-to-1: version (1), mode (engineering), listen, public_url, web_directory, database_file, cursor_key_file, descriptors_directory, graph_directory, graph_engine_url, profile_corpus_file, coverage_release, postal_release, map_directory, assets_directory, martin_url, search_directory, discovery_release. Zero mismatches.
- Exact command, cwd, exit code, measured elapsed if available: `None (read-only review).`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Explicit no-patch: REVIEW_COMPLETE.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## J64 — Public release decode failure diagnostic review
- Status: `REVIEW_COMPLETE`
- Before/after reviewed input SHA-256 map:
  - Target file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Implementation file: `apps/web/src/map/release.ts` (`df5a0595cb4202bce0b1f40987b34260a6707a5e93966dcd50d06bceffab51d1`)
  - Contract/guide file: `docs/development/TELEMETRY.md` (`n/a`)
- Existing assertion and source/contract file:line references: `apps/web/src/map/release.ts:15-19,34-58,94-101` vs CP-023.
- Coverage mapping: gap: Diagnostic mapping: transport failures emit structured telemetry; decoding/context identity validation errors throw ReleaseError directly without console telemetry.; proposed: Review report mapping transport, malformed JSON, UTF-8 violation, and context validation failure behaviors against CP-023. Actionable omission noted.; decision: Read-only review complete; no patch authored.
- Applicable CP IDs: CP-006, CP-018, CP-023
- Active-session overlap check result: Disjoint.
- Expected literals and how the contract supports them: Transport failures log `{operation:'public_release',stage:'context_transport'|'context_response'|'service_transport'|'response',cause:...}`. In contrast, publicJSON decode failures (lines 95, 97, 100) and context validation failures (lines 42, 46, 51) throw ReleaseError directly without logging telemetry. Omission: decoding and context identity failures lack stage correlation in logs.
- Exact command, cwd, exit code, measured elapsed if available: `None (read-only review).`, cwd=`/Users/parthureddy/Documents/MapsService.nosync`, exit code `0`.
- Failures/earlier attempts, retained separately: None.
- Patch destination/key or explicit no-patch reason: Explicit no-patch: REVIEW_COMPLETE.
- Runtime tests: NOT_RUN_PREPARATION_ONLY.

## Cumulative proposed patches
### Patch P01 — tests/map/release.test.mjs
- Jobs included: J01, J02, J03, J04, J05, J06, J07, J08, J09, J10, J11, J12
- Base source SHA-256: `e0d3efcf03aa0c6ef579a869261de9432c93d9ac60c29b73432583b184cb6ec7`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `74c743300a4eefcf30d99e126ef66977f8eddf500c52e278412568e5d873b42c`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p01_group_a_cumulative.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/tests/map/release.test.mjs
+++ b/tests/map/release.test.mjs
@@ -4,20 +4,28 @@
 const base='https://maps.example/maps-service/';
 function context(c='a'){const release=c.repeat(64);return {contract:1,release,synthetic:true,expires_at_utc:new Date(Date.now()+60000).toISOString(),services:Object.fromEntries(['graph','tiles','search'].map(s=>[s,base+`v1/sets/${release}/${s}/`]))};}
 const json=(body,status=200,release='a'.repeat(64))=>new Response(JSON.stringify(body),{status,headers:{'X-Maps-Release':release,'X-Maps-Contract':'1'}});
+test('release base URL constructor validates protocol, credentials, query, fragment and trailing slash',()=>{
+ assert.ok(new ReleaseClient(base));
+ for(const bad of ['ftp://maps.example/maps-service/','https://user:pass@maps.example/maps-service/','https://maps.example/maps-service/?query=1','https://maps.example/maps-service/#frag','https://maps.example/maps-service'])
+  assert.throws(()=>new ReleaseClient(bad),/INVALID_RELEASE_BASE/);
+});
 test('concurrent context responses pin the whole workspace once',async()=>{
  const original=globalThis.fetch;const waiting=[];globalThis.fetch=()=>new Promise(r=>waiting.push(r));
  try{const client=new ReleaseClient(base);const first=client.connect(),second=client.connect();waiting[1](json(context('b')));await second;waiting[0](json(context()));assert.equal((await first).release,'b'.repeat(64));assert.equal((await client.connect()).release,'b'.repeat(64));assert.ok(Object.isFrozen(client.pin.services));}finally{globalThis.fetch=original;}
 });
 test('public POST and encoded query use the original pin and omit all credentials',async()=>{
  const original=globalThis.fetch,rows=[],pinned=context();pinned.services.postal=base+`v1/sets/${pinned.release}/postal/`;globalThis.fetch=async(url,init)=>{rows.push({url:String(url),init});return rows.length===1?json(pinned):json({ok:true});};
- try{const c=new ReleaseClient(base);await c.connect();await c.fetch('search','search?'+new URLSearchParams({q:'ಬೆಂಗಳೂರು / café'}));await c.fetch('graph','directions',undefined,{locations:[{lon:77,lat:12}]});assert.equal(rows[1].url,context().services.search+'search?'+new URLSearchParams({q:'ಬೆಂಗಳೂರು / café'}));assert.equal(rows[2].init.method,'POST');assert.deepEqual(JSON.parse(rows[2].init.body),{locations:[{lon:77,lat:12}]});await c.fetch('postal','123456?release_id=owned');assert.equal(rows[3].url,pinned.services.postal+'123456?release_id=owned');for(const r of rows){assert.equal(r.init.credentials,'omit');assert.equal(r.init.redirect,'error');assert.equal(r.init.cache,'no-store');}for(const p of ['../query','%2e%2e/query','/query','query#x','https://other/query'])assert.throws(()=>c.url('graph',p));for(const p of [base+'v1/sets/'+'b'.repeat(64)+'/tiles/style.json','https://other/style.json',c.pin.services.tiles+'x?secret=1'])assert.throws(()=>c.resource(p));assert.equal(c.resource(c.pin.services.tiles+'glyphs/{fontstack}/{range}.pbf'),c.pin.services.tiles+'glyphs/%7Bfontstack%7D/%7Brange%7D.pbf');}finally{globalThis.fetch=original;}
+ try{const c=new ReleaseClient(base);await c.connect();await c.fetch('search','search?'+new URLSearchParams({q:'ಬೆಂಗಳೂರು / café'}));await c.fetch('graph','directions',undefined,{locations:[{lon:77,lat:12}]});assert.equal(rows[1].url,context().services.search+'search?'+new URLSearchParams({q:'ಬೆಂಗಳೂರು / café'}));assert.equal(rows[2].init.method,'POST');assert.deepEqual(JSON.parse(rows[2].init.body),{locations:[{lon:77,lat:12}]});await c.fetch('postal','123456?release_id=owned');assert.equal(rows[3].url,pinned.services.postal+'123456?release_id=owned');for(const r of rows){assert.equal(r.init.credentials,'omit');assert.equal(r.init.redirect,'error');assert.equal(r.init.cache,'no-store');assert.equal(r.init.referrerPolicy,'no-referrer');}assert.equal(rows[1].init.method,'GET');assert.equal(rows[1].init.headers.Accept,'application/json');assert.equal(rows[2].init.headers['Content-Type'],'application/json');for(const p of ['../query','%2e%2e/query','/query','query#x','https://other/query','','query\\next','query/./next'])assert.throws(()=>c.url('graph',p));for(const p of [base+'v1/sets/'+'b'.repeat(64)+'/tiles/style.json','https://other/style.json',c.pin.services.tiles+'x?secret=1'])assert.throws(()=>c.resource(p));assert.equal(c.resource(c.pin.services.tiles+'glyphs/{fontstack}/{range}.pbf'),c.pin.services.tiles+'glyphs/%7Bfontstack%7D/%7Brange%7D.pbf');}finally{globalThis.fetch=original;}
 });
 test('expiry, mismatch and unavailable fail without fetching a new context; domain errors retain status',async()=>{
  const original=globalThis.fetch;let response=json(context()),count=0;globalThis.fetch=async()=>{count++;return response;};
- try{const c=new ReleaseClient(base);await c.connect();assert.throws(()=>c.url('postal','123456'),/RELEASE_CAPABILITY_UNAVAILABLE/);for(const [status,release,code] of [[409,'a','RELEASE_RELOAD_REQUIRED'],[426,'a','RELEASE_RELOAD_REQUIRED'],[503,'a','RELEASE_UNAVAILABLE'],[200,'b','RELEASE_CONTEXT_MISMATCH']]){response=json({},status,release.repeat(64));await assert.rejects(c.fetch('graph','query'),new RegExp(code));assert.equal(c.pin.release,'a'.repeat(64));}response=json({error:{code:'NO_ROUTE'}},422);assert.equal((await c.fetch('graph','query')).status,422);assert.equal(count,6);const p=context();p.expires_at_utc=new Date(Date.now()-1000).toISOString();response=json(p);await assert.rejects(new ReleaseClient(base).connect(),/INVALID_RELEASE_CONTEXT/);for(const mutate of [p=>p.services.postal='https://other/',p=>p.services.postal=base+'v1/sets/'+'b'.repeat(64)+'/postal/',p=>p.services.postal=12,p=>p.services.search='https://other/',p=>p.services=null,p=>p.contract=2,p=>p.release=['a'.repeat(64)],p=>p.expires_at_utc=[p.expires_at_utc]]){const p=context();mutate(p);response=json(p);await assert.rejects(new ReleaseClient(base).connect());}}finally{globalThis.fetch=original;}
+ try{const c=new ReleaseClient(base);await c.connect();assert.throws(()=>c.url('postal','123456'),/RELEASE_CAPABILITY_UNAVAILABLE/);for(const [status,release,code] of [[409,'a','RELEASE_RELOAD_REQUIRED'],[426,'a','RELEASE_RELOAD_REQUIRED'],[429,'a','RELEASE_UNAVAILABLE'],[503,'a','RELEASE_UNAVAILABLE'],[200,'b','RELEASE_CONTEXT_MISMATCH']]){response=json({},status,release.repeat(64));await assert.rejects(c.fetch('graph','query'),new RegExp(code));assert.equal(c.pin.release,'a'.repeat(64));}response=json({error:{code:'NO_ROUTE'}},422);assert.equal((await c.fetch('graph','query')).status,422);await assert.rejects(c.request('graph','query'),/RELEASE_UNAVAILABLE/);assert.equal(count,8);for(const h of [{headers:new Headers({'X-Maps-Contract':'1'})},{headers:new Headers({'X-Maps-Release':'a'.repeat(64)})},{headers:new Headers({'X-Maps-Release':'a'.repeat(64),'X-Maps-Contract':'2'})}]){response=new Response('{}',{status:200,...h});await assert.rejects(c.fetch('graph','query'),/RELEASE_CONTEXT_MISMATCH/);assert.equal(c.pin.release,'a'.repeat(64));}assert.equal(count,11);const p=context();p.expires_at_utc=new Date(Date.now()-1000).toISOString();response=json(p);await assert.rejects(new ReleaseClient(base).connect(),/INVALID_RELEASE_CONTEXT/);for(const mutate of [p=>p.services.postal='https://other/',p=>p.services.postal=base+'v1/sets/'+'b'.repeat(64)+'/postal/',p=>p.services.postal=12,p=>p.services.search='https://other/',p=>p.services=null,p=>p.contract=2,p=>p.release=['a'.repeat(64)],p=>p.expires_at_utc=[p.expires_at_utc]]){const p=context();mutate(p);response=json(p);await assert.rejects(new ReleaseClient(base).connect());}}finally{globalThis.fetch=original;}
 });
 test('context and bootstrap decoding are bounded independently of declared length',async()=>{
  await assert.rejects(publicJSON(new Response('x'.repeat(65537))),/INVALID_RELEASE_CONTEXT/);await assert.rejects(publicJSON(new Response(new Uint8Array([255]))),/INVALID_RELEASE_CONTEXT/);assert.deepEqual(await publicJSON(json({ok:true})),{ok:true});
+ const maxBody='"'+'x'.repeat(65534)+'"';assert.equal(new TextEncoder().encode(maxBody).length,65536);assert.equal(await publicJSON(new Response(maxBody)),'x'.repeat(65534));
+ const splitStream=new ReadableStream({start(controller){controller.enqueue(new Uint8Array([0x22,0x63,0x61,0x66,0xc3]));controller.enqueue(new Uint8Array([0xa9,0x22]));controller.close();}});assert.equal(await publicJSON(new Response(splitStream)),'café');
+ await assert.rejects(publicJSON(new Response(null)),/INVALID_RELEASE_CONTEXT/);await assert.rejects(publicJSON(new Response('{')),/INVALID_RELEASE_CONTEXT/);
  const original=globalThis.fetch;const rows=[];let response;
  globalThis.fetch=async(url,init)=>{rows.push({url,init});return response;};
  try{
@@ -26,7 +34,7 @@
    assert.equal(await publicStartup(prefix,new AbortController().signal),expected);assert.equal(rows.at(-1).url,expected+'bootstrap');assert.equal(rows.at(-1).init.credentials,'omit');assert.equal(rows.at(-1).init.redirect,'error');
   }
   for(const body of ['{}','null','{',' '.repeat(1025),JSON.stringify({version:1,base:'https://other.example/'}),JSON.stringify({version:2,base:'/api/v1/release/'})]){response=new Response(body,{headers:{'content-type':'application/json'}});assert.equal(await publicStartup('/',new AbortController().signal),null);}
-  response=new Response('{}',{status:404});assert.equal(await publicStartup('/',new AbortController().signal),null);
+  response=new Response('{}',{status:404});assert.equal(await publicStartup('/',new AbortController().signal),null);response=new Response(JSON.stringify({version:1,base:'/api/v1/release/'}),{headers:{'content-type':'text/html'}});assert.equal(await publicStartup('/',new AbortController().signal),null);response=new Response(JSON.stringify({version:1,base:'/api/v1/release/'}),{headers:new Headers()});assert.equal(await publicStartup('/',new AbortController().signal),null);
  }finally{globalThis.fetch=original;}
 });
 
@@ -34,6 +42,9 @@
  const original=globalThis.fetch,log=console.info,rows=[];console.info=s=>rows.push(JSON.parse(s));
  try{const abort=new AbortController();globalThis.fetch=async()=>{abort.abort();return json(context());};const c=new ReleaseClient(base);await assert.rejects(c.connect(abort.signal));assert.equal(c.pin,undefined);
  globalThis.fetch=async()=>{throw Error('private raw canary');};await assert.rejects(c.connect(),/RELEASE_UNAVAILABLE/);assert.equal(rows.at(-1).stage,'context_transport');assert.equal(rows.at(-1).operation,'public_release');assert.equal(typeof rows.at(-1).elapsed_ms,'number');assert.ok(!JSON.stringify(rows).includes('private raw canary'));
+  globalThis.fetch=async()=>new Response('{}',{status:503,headers:{'X-Request-ID':'owned-42'}});await assert.rejects(c.fetch('graph','query'),/RELEASE_UNAVAILABLE/);assert.equal(rows.at(-1).request_id,'owned-42');
+  globalThis.fetch=async()=>new Response('{}',{status:503,headers:{'X-Request-ID':'bad id'}});await assert.rejects(c.fetch('graph','query'),/RELEASE_UNAVAILABLE/);assert.equal(rows.at(-1).request_id,null);
+  const cbClient=new ReleaseClient(base);const cbCodes=[];cbClient.onFailure=code=>cbCodes.push(code);globalThis.fetch=async()=>json(context());await cbClient.connect();globalThis.fetch=async()=>json({},503);await assert.rejects(cbClient.fetch('graph','query'),/RELEASE_UNAVAILABLE/);assert.deepEqual(cbCodes,['RELEASE_UNAVAILABLE']);assert.equal(cbClient.pin.release,'a'.repeat(64));
  assert.equal(await publicStartup('/',new AbortController().signal),null);assert.equal(rows.at(-1).stage,'startup_discovery_transport');assert.equal(rows.at(-1).cause,'discovery_unavailable');assert.ok(!JSON.stringify(rows).includes('private raw canary'));
  }finally{globalThis.fetch=original;console.info=log;}
 });
```

### Patch P02 — tests/map/postal.test.mjs
- Jobs included: J13, J14, J15, J16, J17, J18, J19, J20, J21, J22, J23, J24
- Base source SHA-256: `3f6dbf279051d81cdda505cc0ef402620923335b25ba094d275a42ed5b82b480`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `b50dd4c2d51c07f80fb039def78353f43ff1bbc4cfa7a85100b419d1452e765b`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p02_group_b_cumulative.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/tests/map/postal.test.mjs
+++ b/tests/map/postal.test.mjs
@@ -7,14 +7,31 @@
 const page=()=>({type:'FeatureCollection',target,state:'COMPLETE',complete:true,adjacency_release_id:release.release_id,algorithm_version:'test',total_count:1,returned_count:1,next_cursor:null,features:[feature()]});
 test('postal identity keeps six ASCII digits, country and boundary release',()=>{
  assert.equal(validPIN('012345'),true);for(const code of ['１２３４５６','12345a','12345',' 123456'])assert.equal(validPIN(code),false);
- assert.equal(checkCode(target,'123456'),target);for(const change of [{country_iso:'US'},{postal_code:'234567'},{state:'COMPLETE_EMPTY'},{release:{...release,release_id:'bad'}}])assert.throws(()=>checkCode({...target,...change},'123456'));
+ assert.equal(checkCode(target,'123456'),target);
+ const geomUnavail={...target,state:'GEOMETRY_UNAVAILABLE',geometry_available:false};assert.equal(checkCode(geomUnavail,'123456').geometry_available,false);assert.equal(checkCode(geomUnavail,'123456').state,'GEOMETRY_UNAVAILABLE');
+ const dataIncomp={...target,state:'INCOMPLETE_DATASET',dataset_complete:false};assert.equal(checkCode(dataIncomp,'123456').dataset_complete,false);assert.equal(checkCode(dataIncomp,'123456').state,'INCOMPLETE_DATASET');
+ for(const change of [{country_iso:'US'},{postal_code:'234567'},{state:'COMPLETE_EMPTY'},{release:{...release,release_id:'bad'}},{release:{...release,country_iso:'US'}},{release:{...release,sources:null}},{offices:null},{geometry_available:'true'},{dataset_complete:'false'}])assert.throws(()=>checkCode({...target,...change},'123456'));
  const f=feature();assert.equal(checkGeometry(f,'234567',release.boundary_release_id),f);assert.deepEqual(bounds([f]),[[0,0],[1,1]]);
- for(const change of [{id:'IN:123456'},{properties:{...f.properties,boundary_release_id:'wrong'}},{geometry:{type:'Point',coordinates:[1,2]}},{geometry:{type:'Polygon',coordinates:[[[181,0]]]}}])assert.throws(()=>checkGeometry({...f,...change},'234567',release.boundary_release_id));
+ const endpointF={...f,geometry:{type:'Polygon',coordinates:[[[-180,-90],[180,-90],[180,90],[-180,90],[-180,-90]]]}};assert.equal(checkGeometry(endpointF,'234567',release.boundary_release_id),endpointF);
+ const multiF={type:'Feature',id:'IN:234567',properties:{postal_code:'234567',country_iso:'IN',boundary_release_id:release.boundary_release_id,relation:'EDGE_NEIGHBOUR',shared_border_m:.0001},geometry:{type:'MultiPolygon',coordinates:[[[[0,0],[10,0],[10,10],[0,10],[0,0]],[[2,2],[8,2],[8,8],[2,8],[2,2]]],[[[20,20],[30,20],[30,30],[20,30],[20,20]]]]}};assert.equal(checkGeometry(multiF,'234567',release.boundary_release_id),multiF);assert.deepEqual(bounds([multiF]),[[0,0],[30,30]]);
+ for(const change of [{id:'IN:123456'},{properties:{...f.properties,boundary_release_id:'wrong'}},{geometry:{type:'Point',coordinates:[1,2]}},{geometry:{type:'Polygon',coordinates:[[[181,0]]]}},{geometry:{type:'Polygon',coordinates:[[[0,0,0],[1,0,0],[1,1,0],[0,0,0]]]}},{geometry:{type:'Polygon',coordinates:[[[NaN,0],[1,0],[1,1],[NaN,0]]]}},{geometry:{type:'Polygon',coordinates:[[[0,Infinity],[1,0],[1,1],[0,Infinity]]]}},{geometry:{type:'Polygon',coordinates:[[[0,91],[1,0],[1,1],[0,91]]]}}])assert.throws(()=>checkGeometry({...f,...change},'234567',release.boundary_release_id));
+ const ring20k=Array.from({length:19999},(_,i)=>[+(Math.cos(i)*.01).toFixed(6),+(Math.sin(i)*.01).toFixed(6)]);ring20k.push(ring20k[0]);assert.equal(ring20k.length,20000);assert.equal(checkGeometry({...f,geometry:{type:'Polygon',coordinates:[ring20k]}},'234567',release.boundary_release_id).type,'Feature');
+ const ring20001=Array.from({length:20000},(_,i)=>[+(Math.cos(i)*.01).toFixed(6),+(Math.sin(i)*.01).toFixed(6)]);ring20001.push(ring20001[0]);assert.equal(ring20001.length,20001);assert.throws(()=>checkGeometry({...f,geometry:{type:'Polygon',coordinates:[ring20001]}},'234567',release.boundary_release_id),/display budget/);
 });
 test('invalid page identities, counts, classifications, lengths and changed graph reject',()=>{
  assert.equal(checkPage(page(),target).returned_count,1);
- for(const change of [{complete:false},{total_count:129},{returned_count:0},{total_count:0},{target:{...target,release:{...release,boundary_release_id:'00000000-0000-4000-8000-000000000799'}}},{next_cursor:'',features:[]},{features:[feature(),feature()],returned_count:2,total_count:2}])assert.throws(()=>checkPage({...page(),...change},target));
+ const emptyP={...page(),state:'COMPLETE_EMPTY',total_count:0,returned_count:0,features:[]};assert.equal(checkPage(emptyP,target).state,'COMPLETE_EMPTY');assert.equal(checkPage(emptyP,target).total_count,0);
+ const pointP=page();pointP.features[0].properties.relation='POINT_CONTACT';pointP.features[0].properties.shared_border_m=0;assert.equal(checkPage(pointP,target).features[0].properties.shared_border_m,0);assert.equal(checkPage(pointP,target).features[0].properties.relation,'POINT_CONTACT');
+ const feats16=Array.from({length:16},(_,i)=>feature(String(300000+i))),p16={...page(),total_count:16,returned_count:16,features:feats16};assert.equal(checkPage(p16,target).returned_count,16);
+ const feats17=Array.from({length:17},(_,i)=>feature(String(300000+i)));assert.throws(()=>checkPage({...page(),total_count:17,returned_count:17,features:feats17},target));
+ const p128={...page(),total_count:128,returned_count:1,next_cursor:'cursor-128'};assert.equal(checkPage(p128,target).total_count,128);assert.throws(()=>checkPage({...p128,total_count:129},target));
+ const cur1024='c'.repeat(1024),cur1025='c'.repeat(1025),pCur={...page(),total_count:2,returned_count:1,next_cursor:cur1024};assert.equal(checkPage(pCur,target).next_cursor,cur1024);assert.throws(()=>checkPage({...pCur,next_cursor:cur1025},target));
+ for(const change of [{complete:false},{total_count:129},{returned_count:0},{total_count:0},{target:{...target,release:{...release,boundary_release_id:'00000000-0000-4000-8000-000000000799'}}},{next_cursor:'',features:[]},{features:[feature(),feature()],returned_count:2,total_count:2},{features:[feature('123456')]}])assert.throws(()=>checkPage({...page(),...change},target));assert.throws(()=>checkPage({...page(),features:[{...feature('123456'),id:'IN:12345a',properties:{...feature('123456').properties,postal_code:'12345a'}}]},target));
  for(const [relation,length] of [['POINT_CONTACT',1],['EDGE_NEIGHBOUR',0],['EDGE_NEIGHBOUR',-1],['NEARBY',1],['EDGE_NEIGHBOUR',NaN]]){const p=page();p.features[0].properties.relation=relation;p.features[0].properties.shared_border_m=length;assert.throws(()=>checkPage(p,target));}
  assert.throws(()=>checkPage({...page(),algorithm_version:'changed'},target,page()));
+ const priorP={...page(),total_count:3,returned_count:1,next_cursor:'next-2'},page2={...page(),total_count:3,returned_count:1,next_cursor:'next-3',features:[feature('234568')]};
+ assert.equal(checkPage(page2,target,priorP).returned_count,1);
+ assert.throws(()=>checkPage({...page2,adjacency_release_id:'00000000-0000-4000-8000-000000000799'},target,priorP));
+ assert.throws(()=>checkPage({...page2,total_count:4},target,priorP));
  assert.equal(borderLength(.0001),'<0.01 m');assert.equal(borderLength(1.234),'1.23 m');assert.equal(borderLength(0),'0.00 m');
 });
```

### Patch P03 — tests/map/discovery.test.mjs
- Jobs included: J25, J26, J27, J28, J29, J30, J31, J32, J33, J34, J35, J36
- Base source SHA-256: `ca81c42ce3cd8028e9ef58e3cac32a44da5663249a357b052659219cfa5bc8cd`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `950923b3e7987affb9ba05d7fb285a1c88237c4b4d4fb5353efc716b460f65e6`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p03_group_c_cumulative.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/tests/map/discovery.test.mjs
+++ b/tests/map/discovery.test.mjs
@@ -9,13 +9,47 @@
 test('chosen source identity and exact point survive without deriving polygon centroids',()=>{
  const p=checkSearchPage(page());assert.deepEqual(featureEndpoint(p.features[0],p.release).point,[77.602,12.97]);assert.equal(featureEndpoint(feature,release).id,'osm:node:9007199254740993');assert.equal(featureEndpoint({...feature,geometry:{type:'Polygon',coordinates:[]}},release),null);
  const other=structuredClone(feature);other.geometry.coordinates[0]=77.603;assert.equal(sameFeature(feature,other),false);assert.equal(sameFeature(feature,structuredClone(feature)),true);
+ const labelOther=structuredClone(feature);labelOther.label.text='Changed label';assert.equal(sameFeature(feature,labelOther),false);
+ const addrOther=structuredClone(feature);addrOther.address.street='Other street';assert.equal(sameFeature(feature,addrOther),false);
+ const unavailFeat={...structuredClone(feature),geometry:null,supported_coverage:false,geometry_status:'unsupported_relation'};
+ const unavailPage=checkSearchPage({...page(),features:[unavailFeat]});assert.equal(featureEndpoint(unavailPage.features[0],unavailPage.release),null);
 });
 test('response validation rejects source skew duplicates malformed geometry and invented certainty',()=>{
- for(const mutate of [p=>p.release.index_release='x',p=>p.release.production_admitted=true,p=>p.release.source_sha256='x',p=>p.interpretation.address_verified=true,p=>p.interpretation.ambiguity='resolved',p=>p.features.push(p.features[0]),p=>p.features[0].osm_id='12',p=>p.features[0].geometry.coordinates=[NaN,12],p=>p.features[0].geometry.coordinates=[[77,12]],p=>p.features[0].supported_coverage=false,p=>p.features[0].geometry=null,p=>p.features[0].label=null,p=>p.features[0].address=null,p=>p.features=Array(51).fill(feature)]){const p=page();mutate(p);assert.throws(()=>checkSearchPage(p),/inconsistent/);}
+ const distinctFeats=n=>Array.from({length:n},(_,i)=>({...structuredClone(feature),id:`osm:node:${1000+i}`,osm_id:String(1000+i)}));
+ assert.equal(checkSearchPage({...page(),features:distinctFeats(0)}).features.length,0);
+ assert.equal(checkSearchPage({...page(),features:distinctFeats(49)}).features.length,49);
+ assert.equal(checkSearchPage({...page(),features:distinctFeats(50)}).features.length,50);
+ assert.throws(()=>checkSearchPage({...page(),features:distinctFeats(51)}),/inconsistent/);
+ for(const mutate of [
+  p=>p.release.index_release='x',p=>p.release.production_admitted=true,p=>p.release.source_sha256='x',
+  p=>p.release.prepared_sha256='x',p=>p.release.coverage_release_id='bad-uuid',p=>p.release.source_id='',p=>p.release.source_effective_at=123,
+  p=>p.interpretation.address_verified=true,p=>p.interpretation.ambiguity='resolved',p=>p.interpretation.confidence='high',p=>p.interpretation.coverage_rule='wrong',
+  p=>p.exhaustive=true,p=>p.features.push(p.features[0]),p=>p.features[0].osm_id='12',
+  p=>p.features[0].osm_id='0',p=>p.features[0].osm_id='01',p=>p.features[0].osm_id='1'+'0'.repeat(20),
+  p=>p.features[0].geometry.coordinates=[NaN,12],p=>p.features[0].geometry.coordinates=[[77,12]],
+  p=>p.features[0].geometry.coordinates=[77,12,0],p=>p.features[0].geometry.coordinates=[181,12],p=>p.features[0].geometry.coordinates=[77,91],
+  p=>p.features[0].supported_coverage=false,p=>p.features[0].geometry=null,p=>p.features[0].label=null,p=>p.features[0].label.text='',p=>p.features[0].label.text='x'.repeat(4097),
+  p=>p.features[0].address=null,p=>p.features[0].address={'a'.repeat(257):'v'},p=>p.features[0].address={k:'v'.repeat(16385)},p=>p.features[0].address={k:123},
+  p=>p.next_cursor='c'.repeat(4097),p=>p.next_cursor=123
+ ]){const p=page();mutate(p);assert.throws(()=>checkSearchPage(p),/inconsistent/);}
+ const pointEndW=structuredClone(feature);pointEndW.geometry.coordinates=[-180,-90];assert.equal(checkSearchPage({...page(),features:[pointEndW]}).features.length,1);
+ const pointEndE=structuredClone(feature);pointEndE.geometry.coordinates=[180,90];assert.equal(checkSearchPage({...page(),features:[pointEndE]}).features.length,1);
+ const node1={...structuredClone(feature),id:'osm:node:1',osm_type:'node',osm_id:'1'},way1={...structuredClone(feature),id:'osm:way:1',osm_type:'way',osm_id:'1'};
+ assert.equal(checkSearchPage({...page(),features:[node1,way1]}).features.length,2);
+ const line10k_a={...structuredClone(feature),id:'osm:way:1001',osm_type:'way',osm_id:'1001',geometry:{type:'LineString',coordinates:Array.from({length:10000},(_,i)=>[+(77+(i*.00001)).toFixed(5),12.97])}};
+ const line10k_b={...structuredClone(feature),id:'osm:way:1002',osm_type:'way',osm_id:'1002',geometry:{type:'LineString',coordinates:Array.from({length:10000},(_,i)=>[+(77+(i*.00001)).toFixed(5),12.98])}};
+ assert.equal(checkSearchPage({...page(),features:[line10k_a,line10k_b]}).features.length,2);
+ const line10k_b_overflow={...structuredClone(line10k_b),geometry:{type:'LineString',coordinates:[...line10k_b.geometry.coordinates,[77.5,12.5]]}};
+ assert.throws(()=>checkSearchPage({...page(),features:[line10k_a,line10k_b_overflow]}),/inconsistent/);
+ const boundLabel={...structuredClone(feature),label:{...feature.label,text:'x'.repeat(4096)}};assert.equal(checkSearchPage({...page(),features:[boundLabel]}).features[0].label.text,'x'.repeat(4096));
+ const boundAddr={...structuredClone(feature),address:{['k'.repeat(256)]:'v'.repeat(16384)}};assert.equal(checkSearchPage({...page(),features:[boundAddr]}).features.length,1);
+ assert.equal(checkSearchPage({...page(),next_cursor:'c'.repeat(4096)}).next_cursor,'c'.repeat(4096));
  assert.throws(()=>checkSearchPage(page(),{...release,index_release:'sha256:'+'d'.repeat(64)}),/changed/);
 });
 test('query budget is UTF-8 bytes and inert strings stay data',()=>{
  assert.equal(searchText('é'.repeat(64)).length,64);assert.throws(()=>searchText('é'.repeat(65)));assert.throws(()=>searchText(''));assert.throws(()=>searchText('a\n'));assert.equal(searchText('<script>literal</script>'),'<script>literal</script>');
+ assert.equal(new TextEncoder().encode('x'.repeat(128)).length,128);assert.equal(searchText('x'.repeat(128)),'x'.repeat(128));
+ assert.equal(new TextEncoder().encode('x'.repeat(129)).length,129);assert.throws(()=>searchText('x'.repeat(129)));assert.throws(()=>searchText('a\x7f'));
 });
 test('coordinate dispatch binds the exact explicit query and postal coverage identity',()=>{
  const v={kind:'coordinate',location:{lon:77.6,lat:12.98},postal:{matches:[],supported_coverage:true,release:{country_iso:'IN',release_id:release.release_id,coverage_release_id:release.coverage_release_id}}};
```

### Patch P04 — tests/map/directions.test.mjs
- Jobs included: J37, J38, J39, J40, J41, J42, J43, J44, J45, J46, J47, J48
- Base source SHA-256: `07e85a2cc6ea2621c7f646958d829542967961d382362498bc309873e183143b`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `7be09290cb6c5e8a07ea8688d340b3db345dac84af62df94b3ae9426b016e930`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p04_group_d_cumulative.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/tests/map/directions.test.mjs
+++ b/tests/map/directions.test.mjs
@@ -13,11 +13,40 @@
  for(const rows of [[['1','2']],[['1','2'],['1','2']],[['','2'],['1','2']],Array(17).fill(['1','2'])])assert.throws(()=>routeRequest(rows,'car',caps,false,[]));
  const vehicle=routeRequest([['1','2'],['2','2']],'truck',caps,true,['3','2.5','8','10000']).vehicle;assert.deepEqual(vehicle,{height_m:3,width_m:2.5,length_m:8,weight_kg:10000});
  for(const v of [['3.001','2.5','8','10000'],['3','2.5','8','10001'],['3','2.5','8',''],['11','2.5','8','10000']])assert.throws(()=>routeRequest([['1','2'],['2','2']],'truck',caps,false,v));
+ for(const [h,w,l,wt] of [['0.1','2.5','8','10000'],['10','2.5','8','10000'],['3','0.1','8','10000'],['3','5','8','10000'],['3','2.5','0.1','10000'],['3','2.5','30','10000'],['3','2.5','8','100'],['3','2.5','8','100000']]){
+  const r=routeRequest([['1','2'],['2','2']],'truck',caps,false,[h,w,l,wt]);assert.equal(r.vehicle.height_m,Number(h));assert.equal(r.vehicle.width_m,Number(w));assert.equal(r.vehicle.length_m,Number(l));assert.equal(r.vehicle.weight_kg,Number(wt));
+ }
+ for(const v of [['0.09','2.5','8','10000'],['10.01','2.5','8','10000'],['3','0.09','8','10000'],['3','5.01','8','10000'],['3','2.5','0.09','10000'],['3','2.5','30.01','10000'],['3','2.5','8','90'],['3','2.5','8','100010']])assert.throws(()=>routeRequest([['1','2'],['2','2']],'truck',caps,false,v));
+ for(const badH of ['3e0','+3',' 3','3,0'])assert.throws(()=>routeRequest([['1','2'],['2','2']],'truck',caps,false,[badH,'2.5','8','10000']));
+ const unavailCarCaps={...caps,modes:caps.modes.map(m=>m.profile==='car'?{...m,available:false}:m)};
+ assert.throws(()=>routeRequest([['1','2'],['2','2']],'car',unavailCarCaps,false,[]),/travel mode is unavailable/);
 });
 test('response identity geometry SI summaries and narrative are one checked unit',()=>{
  assert.equal(checkDirections(result(),q).routes[0].edge_walks[0][0].edge_id,'9007199254740993');
- for(const mutate of [s=>s.profile_gate=hash('8'),s=>s.routes[0].profile='truck',s=>s.routes[0].graph_release=hash('8'),s=>s.routes[0].requested_locations=[...q.locations].reverse(),s=>s.routes[0].legs[0].maneuvers[0].end_shape_index=99,s=>s.routes[0].legs[0].coordinates[0][0]=NaN,s=>s.routes[0].distance_m=9999,s=>s.routes[0].maneuver_modes[0][0].travel_mode='transit',s=>s.routes.push(structuredClone(s.routes[0])),s=>s.routes[0].coverage_validated=false,s=>s.routes[0]=null,s=>s.routes[0].legs[0]=null,s=>s.coverage_source_release_id='not-a-release',s=>s.routes[0].legs[0].coordinates=Array(1001).fill([77,12])]){const s=result();mutate(s);assert.throws(()=>checkDirections(s,q),/inconsistent/);}
+ for(const mutate of [
+  s=>s.profile_gate=hash('8'),s=>s.routes[0].profile='truck',s=>s.routes[0].graph_release=hash('8'),s=>s.routes[0].requested_locations=[...q.locations].reverse(),
+  s=>s.routes[0].legs[0].maneuvers[0].end_shape_index=99,s=>s.routes[0].legs[0].coordinates[0][0]=NaN,s=>s.routes[0].distance_m=9999,s=>s.routes[0].maneuver_modes[0][0].travel_mode='transit',
+  s=>s.routes.push(structuredClone(s.routes[0])),s=>s.routes[0].coverage_validated=false,s=>s.routes[0]=null,s=>s.routes[0].legs[0]=null,
+  s=>s.coverage_source_release_id='not-a-release',s=>s.routes[0].legs[0].coordinates=Array(1001).fill([77,12]),
+  s=>s.routes[0].duration_s=-1,s=>s.routes[0].duration_s=NaN,s=>s.routes[0].legs[0].distance_m=Infinity,s=>s.routes[0].legs[0].maneuvers[0].duration_s=-1,
+  s=>s.routes[0].edge_walks[0][0].edge_id='edge_abc',s=>s.routes[0].edge_walks[0][0].osm_way_id='1'+'0'.repeat(20),s=>s.routes[0].edge_walks[0][0].forward='true',s=>s.routes[0].edge_walks[0][0].end_shape_index=s.routes[0].edge_walks[0][0].begin_shape_index,
+  s=>s.routes[0].legs[0].maneuvers[0].begin_shape_index=1,s=>s.routes[0].legs[0].maneuvers[0].end_shape_index=0,
+  s=>s.save_selection='a'.repeat(63),s=>s.save_selection='sha256:'+'a'.repeat(64),s=>s.save_selection='g'.repeat(64)
+ ]){const s=result();mutate(s);assert.throws(()=>checkDirections(s,q),/inconsistent/);}
+ const coords1000=Array.from({length:1000},(_,i)=>[+(77+i*(.001/999)).toFixed(7),12]);
+ assert.equal(coords1000.length,1000);assert.deepEqual(coords1000[0],[77,12]);assert.deepEqual(coords1000[999],[77.001,12]);
+ const res1000=result();res1000.routes[0].legs[0].coordinates=coords1000;res1000.routes[0].legs[0].maneuvers[0].end_shape_index=999;res1000.routes[0].edge_walks[0][0].end_shape_index=999;
+ assert.equal(checkDirections(res1000,q).routes[0].legs[0].coordinates.length,1000);
+ const bq=routeRequest([['77','12'],['77.001','12']],'bicycle',caps,false,[]),bRes=result();
+ bRes.routes[0].profile='bicycle';bRes.routes[0].maneuver_modes=[[{travel_mode:'pedestrian',travel_type:'foot'}]];
+ assert.equal(checkDirections(bRes,bq).routes[0].profile,'bicycle');
+ const bResBad=structuredClone(bRes);bResBad.routes[0].maneuver_modes[0][0].travel_type='car';assert.throws(()=>checkDirections(bResBad,bq),/inconsistent/);
+ const sToken={...result(),save_selection:'a'.repeat(64)};assert.equal(checkDirections(sToken,q).save_selection,'a'.repeat(64));
+ const res3=result(),r1=structuredClone(res3.routes[0]),r2={...structuredClone(res3.routes[0]),id:hash('7')},r3={...structuredClone(res3.routes[0]),id:hash('9')};
+ res3.routes=[r1,r2,r3];assert.equal(checkDirections(res3,q).routes.length,3);
+ const r4={...structuredClone(res3.routes[0]),id:hash('b')};assert.throws(()=>checkDirections({...res3,routes:[r1,r2,r3,r4]},q),/inconsistent/);
 });
 test('only explicit validated static modes can be offered',()=>{
- assert.equal(checkRouteCapabilities(caps),caps);for(const change of [{live_traffic:true},{production_admitted:true},{profile_gate:''},{modes:[{profile:'motorcycle',available:true}]}])assert.throws(()=>checkRouteCapabilities({...caps,...change}));
+ assert.equal(checkRouteCapabilities(caps),caps);
+ for(const change of [{live_traffic:true},{production_admitted:true},{profile_gate:''},{modes:[{profile:'motorcycle',available:true}]},{departure_time:true},{eta_model:'live'},{coverage_snapshot:'bad-hash'},{modes:[...caps.modes,caps.modes[0]]},{modes:[{profile:'car',available:'true',reason:'test'}]}])assert.throws(()=>checkRouteCapabilities({...caps,...change}));
 });
```

### Patch P05 — tests/map/model.test.mjs
- Jobs included: J50, J53, J56
- Base source SHA-256: `d16db3e824f477c29b42c64273dd4604368e7b513e709986041b3fdc15173996`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `e832456c3b23880e5e01ec1ec8ef92264f57e2bdcc920069787d4e4a9b375483`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p05_model_cumulative.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/tests/map/model.test.mjs
+++ b/tests/map/model.test.mjs
@@ -6,10 +6,16 @@
  for(const p of [['180.000001','0'],['0','-90.00001'],['NaN','0'],['Infinity','0'],['','0'],['0x10','0'],['1;DROP TABLE','0'],[' ','0']])assert.throws(()=>coordinate(...p));
 });
 test('strict view and filter allowlist rejects duplicates, injection, role, private payload',()=>{
- for(const q of ['?z=23','?z=-1','?lat=90','?lon=181','?style=terrain','?roads=yes','?highways=primary,primary','?highways=proposed','?highways=primary%27%3BDROP','?role=admin','?area=private','?token=secret','?z=14&z=15','?lat=NaN'])assert.throws(()=>parseView(q),q);
+ for(const q of ['?z=23','?z=-1','?lat=90','?lon=181','?style=terrain','?roads=yes','?highways=primary,primary','?highways=proposed','?highways=primary%27%3BDROP','?role=admin','?area=private','?token=secret','?z=14&z=15','?lat=NaN','?lon=1&%6con=2'])assert.throws(()=>parseView(q),q);
  assert.deepEqual(parseView('?highways=service,primary').filters.highways,['primary','service']);
  assert.deepEqual(parseView('?highways=').filters.highways,[]);
  assert.throws(()=>validateFilters({...DEFAULT_FILTERS,highways:[...HIGHWAYS,'sql']}));
+ const frozenInput=Object.freeze({roads:false,pois:false,highways:Object.freeze(['service','primary'])});
+ const validated=validateFilters(frozenInput);
+ assert.equal(validated.roads,false);assert.equal(validated.pois,false);
+ assert.deepEqual(validated.highways,['primary','service']);
+ assert.deepEqual(frozenInput.highways,['service','primary']);
+ for(const bad of [{...DEFAULT_FILTERS,roads:'true'},{...DEFAULT_FILTERS,pois:'false'}])assert.throws(()=>validateFilters(bad));
 });
 test('safe link roundtrips public precision and removes original query and hash',()=>{
  const v={...DEFAULT_VIEW,lon:77.1234567890123,lat:12.9876543210987,zoom:22,bearing:-180,pitch:60,theme:'dark'};
@@ -17,6 +23,7 @@
  const link=viewLink('https://atlas.example/maps-service/?token=secret#private-area',v,f);
  assert.equal(link.includes('secret'),false);assert.equal(link.includes('private'),false);
  assert.deepEqual(parseView(new URL(link).search),{view:v,filters:{...f,highways:['primary','service']}});
+ for(const badView of [{...v,zoom:23},{...v,lat:90},{...v,pitch:61}])assert.throws(()=>viewLink('https://atlas.example/maps-service/',badView,f));
 });
 test('same-number OSM types and large string references remain distinct',()=>{
  for(const type of ['node','way','relation'])assert.equal(publicReference({feature_ref:`osm:${type}:1`,osm_type:type,osm_id:'1'}),`osm:${type}:1`);
```

### Patch P06 — tests/map/workflows.test.mjs
- Jobs included: J51, J52
- Base source SHA-256: `c5b382accf75f31ef5becb2efec15a10971c0c1fcec52de354680fa6e50da75c`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `f3b2a817d78c974f0d2475272096fcae23cd2e8138d234c937d3f1ba1e4055e5`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p06_workflows_cumulative.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/tests/map/workflows.test.mjs
+++ b/tests/map/workflows.test.mjs
@@ -11,7 +11,13 @@
  const selection={pin:{code:'012345',release:uuid,corners:true},search:{id:'osm:node:9007199254740993',release:uuid,index:'sha256:'+hash},tile:{id:'osm:way:1',release:hash},private:'raw geometry and session token'};
  const link=viewLink('https://example.org/maps/?token=secret#private',DEFAULT_VIEW,DEFAULT_FILTERS,selection);
  assert(!link.includes('private'));assert(!link.includes('secret'));assert.deepEqual(parseView(new URL(link).search).selection,{pin:selection.pin,search:selection.search,tile:selection.tile});
- for(const query of ['?pin=012345','?pin=１２３４５６&postal_release='+uuid,'?feature=osm:node:1&search_release='+uuid,'?tile=osm:way:1&tile_release='+hash+'&tile_release='+hash,'?style=https://hostile.example/style','?z=Infinity','?z=%zz','?name='+('a'.repeat(VIEW_LINK_BYTES))])assert.throws(()=>parseView(query),query.slice(0,80));
+ assert.equal(parseView('?pin=012345&postal_release='+uuid+'&corners=0').selection.pin.corners,undefined);
+ assert.equal(parseView('?pin=012345&postal_release='+uuid+'&corners=1').selection.pin.corners,true);
+ for(const query of ['?pin=012345','?postal_release='+uuid,'?tile=osm:way:1','?tile_release='+hash,
+  '?feature=osm:node:1','?search_release='+uuid,'?index=sha256:'+hash,
+  '?feature=osm:node:1&index=sha256:'+hash,'?search_release='+uuid+'&index=sha256:'+hash,
+  '?pin=012345&postal_release='+uuid+'&corners=2','?corners=1',
+  '?pin=１２３４５６&postal_release='+uuid,'?feature=osm:node:1&search_release='+uuid,'?tile=osm:way:1&tile_release='+hash+'&tile_release='+hash,'?style=https://hostile.example/style','?z=Infinity','?z=%zz','?name='+('a'.repeat(VIEW_LINK_BYTES))])assert.throws(()=>parseView(query),query.slice(0,80));
  for(const n of [VIEW_LINK_BYTES-1,VIEW_LINK_BYTES])assert.doesNotThrow(()=>parseView('?lon='+'0'.repeat(n-5)));assert.throws(()=>parseView('?lon='+'0'.repeat(VIEW_LINK_BYTES-4)));
  assert.throws(()=>viewLink('javascript:alert(1)',DEFAULT_VIEW,DEFAULT_FILTERS));assert.throws(()=>viewLink('https://user:pass@example.org/',DEFAULT_VIEW,DEFAULT_FILTERS));
  assert.doesNotThrow(()=>parseView('?lon=-180&lat=-85.051129&z=0&pitch=0&bearing=-180'));
```

### Patch P07 — tests/map/location.test.mjs
- Jobs included: J54, J55
- Base source SHA-256: `9efa930cc12b7072f8aae11e8edfe473f331075cfae2bdf35f505f0294e5b726`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `5f1746b450f383f58c0f15edb9aaf9dba3080554cd7c4067a381930f423266e6`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p07_location_cumulative.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/tests/map/location.test.mjs
+++ b/tests/map/location.test.mjs
@@ -4,6 +4,8 @@
 const now=1800000000000,position=(age=0,accuracy=10)=>({coords:{longitude:77.6,latitude:12.975,accuracy},timestamp:now-age});
 test('location age and uncertainty inclusive boundaries, invalid platform fixes',()=>{
  for(const age of [-5000,0,29999,30000])for(const accuracy of [0,999,1000])assert.deepEqual(locationFix(position(age,accuracy),now).point,[77.6,12.975]);
- for(const p of [position(-5001),position(30001),position(0,1001),position(0,-1),position(0,NaN),{...position(),timestamp:NaN},{...position(),coords:{longitude:181,latitude:0,accuracy:0}}])assert.throws(()=>locationFix(p,now));
+ assert.deepEqual(locationFix({...position(),coords:{longitude:-180,latitude:-90,accuracy:10}},now).point,[-180,-90]);
+ assert.deepEqual(locationFix({...position(),coords:{longitude:180,latitude:90,accuracy:10}},now).point,[180,90]);
+ for(const p of [position(-5001),position(30001),position(0,1001),position(0,-1),position(0,NaN),{...position(),timestamp:NaN},{...position(),coords:{longitude:181,latitude:0,accuracy:0}},{...position(),coords:{longitude:0,latitude:91,accuracy:0}},{...position(),coords:{longitude:Infinity,latitude:0,accuracy:0}},{...position(),coords:{longitude:0,latitude:NaN,accuracy:0}}])assert.throws(()=>locationFix(p,now));
  assert.match(locationFix(position(2000,24.1),now).message,/±25 m, 2 s old/);
 });
```

### Patch P08 — docs/development/README.md
- Jobs included: J57
- Base source SHA-256: `fb46791788ee5292c257ae1de7d8c44ac55647b4f08a5dcdd38ea78e5d57e40d`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `cbd3693a7ae61894aa4f5f96fc7c4617b484db714d2c8a3c4447015ec9087895`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p08_readme.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/docs/development/README.md
+++ b/docs/development/README.md
@@ -16,6 +16,8 @@
 privacy canaries are described in [TELEMETRY.md](TELEMETRY.md). Run
 `make telemetry-test` for bounded native acceptance with retained failures.
 
+Later bounded maps engineering guides cover specific subsystems: see [RELEASE-POOLS.md](RELEASE-POOLS.md) for immutable release composition and client pinning, [NATIVE-ENGINE-JOBS.md](NATIVE-ENGINE-JOBS.md) for bounded engine build and regional jobs, and [OSM-STAGING.md](OSM-STAGING.md) for regional source staging and verification.
+
 ## Setup
 
 ```sh
```

### Patch P09 — docs/development/SEARCH-UI.md
- Jobs included: J58
- Base source SHA-256: `125667f6920c1484fbf05b9de59ab9c598e7d9bb645bb7e0ccc29380f315590e`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `f455f6022381b3165c38e8706e0143c130f278630e41a80da33340df10d14ec3`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p09_search_ui.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/docs/development/SEARCH-UI.md
+++ b/docs/development/SEARCH-UI.md
@@ -32,7 +32,7 @@
 checked typed identities and a 20,000-vertex display budget. Public discovery
 fetches omit cookies, use no-store and send no referrer. Query and selected stop
 state are tab memory only, absent from URL/history and persistent storage;
-reload clears them. Public map view links continue to share only the viewport.
+reload clears them. Public map view links continue to share only the viewport. Under current public view models (`apps/web/src/map/model.ts`), view links support bounded public selection references: an immutable postal PIN/release, canonical feature reference (`feature`, `search_release`, `index`), or tile reference (`tile`, `tile_release`). Transient search queries, active route stops, private tokens and in-flight inputs remain strictly excluded from shared links and persist in tab memory only.
 
 Source strings render as React text. Confidence stays unassessed, ambiguity
 unresolved and addresses unverified. Empty, unavailable, known PIN without
```

### Patch P10 — docs/development/DIRECTIONS.md
- Jobs included: J59
- Base source SHA-256: `31ad9fe32b410c9fb2894a6b1e7ebd7df2d59962063b4d080ddf25cfd17da054`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `890e99bae7133a3e3b461d09f006b637da3403e3508c2df4e8ab97b391504063`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p10_directions_doc.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/docs/development/DIRECTIONS.md
+++ b/docs/development/DIRECTIONS.md
@@ -75,7 +75,7 @@
 is not physical-device acceptance. This engineering slice does not prove actual
 India source/rights/coverage, reviewed national route corpus, durable fractional
 road binding, saved-route reload, full original scenarios, production capacity,
-deployment or release admission.
+deployment or release admission. Later bounded work packages address specific extensions: [OG20 (P10-W02)](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/plan.md) covers fractional road identity and directed edge-walk binding; [OG21 (P10-W04)](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/plan.md) covers saved-route persistence and notes. The baseline directions proof in this document remains bounded to static-model candidate routes without claiming authenticated product integration or national route corpus coverage.
 
 For the complete affected regression inventory, run
 `python3 scripts/directions/validate.py`. It runs model, native/root/subpath route,
```

### Patch P11 — docs/testing/AUTOMATION.md
- Jobs included: J60
- Base source SHA-256: `eb84088388b4cdf3ba7c302d8749948141fa7a17b35ef45b50f8adb6b88374f9`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `85f6b9995d39d3fbd608f56089792a7af093220783ec3e19384e859905c6d0de`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p11_automation.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/docs/testing/AUTOMATION.md
+++ b/docs/testing/AUTOMATION.md
@@ -93,6 +93,15 @@
 README for exact selection/browser commands and acceptance limits. A failed
 setup is retained as failed setup; it is not a zero-test green result.
 
+### Native engine job suites
+
+| Command | Makefile target / recipe | Scope and ownership |
+| --- | --- | --- |
+| `make engine-jobs-test` | `python3 scripts/implementation/probe_engine_jobs.py` | Bounded native engine build and validation jobs (OG06); tiny synthetic baseline. |
+| `make engine-regional-jobs-test` | `python3 scripts/implementation/probe_engine_jobs.py --workload regional` | Regional partition/staging engine jobs (OG06); bounded synthetic regional workload. |
+| `make tile-jobs-test` | `python3 scripts/implementation/probe_engine_jobs.py --workload tiles` | Vector tile generation and staging jobs (OG06); bounded tile density fixtures. |
+| `make search-scale-jobs-test` | `python3 scripts/implementation/probe_search_scale.py` | Scaled search index staging and capacity checks (OG06); synthetic inactive search corpus. |
+
 Current smaller engineering suites remain useful:
 
 ```sh
```

### Patch P12 — docs/development/POSTAL-EXPLORER.md
- Jobs included: J61
- Base source SHA-256: `003b80234e510c07bca9bcec6c39fa83a67c825359a31f2d61c5d7bdaa2d578d`
- Patch text SHA-256 (UTF-8, LF, exact trailing newline convention): `f1e70ecb249511c446ab9696fd251a96c4d5c53f18a2106d514761c4c8fb661c`
- git apply --check result and exact command: exit 0 (`git apply --check /private/tmp/small-jobs-20261026/p12_postal_explorer.patch`)
- Runtime status: PREPARED_UNTESTED.
```diff
--- a/docs/development/POSTAL-EXPLORER.md
+++ b/docs/development/POSTAL-EXPLORER.md
@@ -21,6 +21,8 @@
 Coordinate picking takes priority over postal polygon selection; starting postal point picking leaves coordinate mode. Style recreation and map retry restore canonical source data. Public requests
 omit account cookies and use the configured client base path.
 
+For configured four-service workspace integration, see [RELEASE-POOLS.md](RELEASE-POOLS.md#configured-workspace). That environment proves same-pin consistency across services, restart cursor validation and client capability gating, distinct from this standalone postal explorer fixture which uses an authored-graph read environment. Physical-device touch, actual India source admission and full production acceptance gates remain separate and open.
+
 Reusable validation:
 
 ```sh
```

## Unresolved and skipped work
- J49 (`apps/web/src/map/model.ts`): REVIEW_COMPLETE. Review identified an exact decimal-ID length boundary discrepancy: `publicReference` enforces `[1-9][0-9]{0,18}` (at most 19 digits), while `parseView` (line 30) and `checkSearchPage` (discovery.ts line 18) enforce `[1-9][0-9]{0,19}` (at most 20 digits). A 20-digit tile reference passes parseView but returns null in publicReference. Requires primary owner decision whether to standardize publicReference to 20 digits.
- J62 (`docs/development/CLIENT-COMPATIBILITY.md`): ALREADY_COVERED. The existing text in lines 49-57 comprehensively and accurately documents one-shot fix lookup, tab memory, sharing pause, and manual coordinate fallback without confusing them.
- J63 (`config/public-release.example.json`): REVIEW_COMPLETE. Field map correspondence review verified that all 18 fields correspond 1-to-1 between the JSON example and Go `releasestartup.Config` struct / validation. Zero discrepancies found.
- J64 (`apps/web/src/map/release.ts`): REVIEW_COMPLETE. Telemetry review against CP-023 verified that transport errors log structured telemetry (`operation: 'public_release'`), while JSON decoding failures and context validation failures throw `ReleaseError` directly without structured console logging.

## Primary verifier decision — completed 26 October 2026

**Decision: all 64 jobs reviewed and addressed in their bounded scope.**

- **J01–J48 and J50–J61:** all 60 patch-preparation jobs integrated after primary review; the 12 original patch texts and base hashes were verified independently. These are now tested changes, not merely clean patch dry runs.
- **J49:** resolved against the owning discovery OpenAPI and Go query boundary. The intended public OSM limit is **19 decimal digits**. The permissive browser link/search validators now match that existing contract; `publicReference` stays at 19. Valid large string IDs and all three OSM types are covered. Native routing IDs keep their independent contract.
- **J64:** added finite `context_decode` and `context_identity` diagnostics with safe cause, elapsed time and request correlation. Existing errors, callback policy, cancellation, credential omission and first-pin behavior are preserved. Privacy checks cover malformed JSON, invalid UTF-8, oversized context, contract mismatch and source mismatch; raw bodies/URLs are excluded.
- **J63:** independently verified all **18** example fields against the Go configuration struct and validation; the exact field map is retained in `readonly-reviews.json`. Referenced private files were not read.
- **J62:** confirmed already covered; its guide remains unchanged.

Primary corrections were applied where the submission did not meet the owning contract or isolate its assertion: connect the log-test client before provoking a service error; explicitly remove the automatically added Content-Type for the absent-header case; use ordered unrounded closed-circle vertex fixtures; keep malformed decimal IDs internally consistent; identify the unavailable-relation fixture as a relation; correct the computed-property syntax; assert independent aggregate vertex counts and address limits; freeze literal expected SI quantities; correct guide scope, actual command descriptions and links/anchors. The submitted RESULTS.md bytes are preserved unchanged in `submitted-RESULTS.md.snapshot`; none of its original findings are erased.

### Executed verification

| Gate | Actual result |
| --- | --- |
| Combined 12 existing Node model suites | **43/43 passed**, 0 failed/skipped |
| Existing Chromium/Firefox workspace journeys | **8/8 passed**, root and `/maps-service/`; 0 skipped/flaky/unexpected |
| Credential audit | **676 public requests**, 0 carrying credentials |
| Current shared CI | **222 Go race methods passed**, locked type/build/contracts and other CI gates passed |
| Lifecycle / packaging | **8 / 5 cases passed** |
| Final plan / contracts / execution / repository / doctor | All passed |
| Complete canonical integrity | **150/150 proofs passed**; 129 reviewed historical continuations preserve original bytes/results |
| Recorder stale-hash negative control | Correctly refused; all 150 canonical and coordination bytes unchanged |
| Idle-boundary cleanup audit | Restricted read-only audit passed; **0 directories and 0 Docker resources deleted** |

The first combined model run exposed the postal suite's extensionless Node value import. Its failed evidence remains under `checks/models-first`; a scoped resolver hook reuses the existing test pattern, and `checks/models-final` is the separate passing run. No original assertion or acceptance gate was weakened.

The general cleanup audit refused a cache protected by canonical evidence. It remains retained as failed at `evidence/maintenance/cleanup-runs/20261026T032913.420931Z/report.json`. A separately recorded Docker-only read audit excludes every filesystem cache and passes at `evidence/maintenance/cleanup-runs/20261026T032938.479713Z/report.json`. No cleanup was applied.

Exact command logs, input/artifact hashes, original proposals, primary review corrections, source snapshots, job dispositions and final preservation checks:

- Integration folder: `evidence/planning/small-agent-64-integration/20261026T025439.802214Z/`.
- Final passed report: `evidence/planning/small-agent-64-integration/20261026T025439.802214Z/final/20261026T031644.086765Z/report.json`.
- Canonical continuation recording: `evidence/planning/small-agent-64-integration/20261026T025439.802214Z/recording/20261026T031308.384444Z/report.json`.
- Review disposition map: `job-decisions.json` in the integration folder; read alongside this final decision for verified outcome.

Original work/scenario statuses, tracker/dependencies, maps-first priority, active release/resources, source documents and historical proof snapshots are preserved. Only the three reviewed browser runtime files changed in this work: `model.ts`, `discovery.ts` and `release.ts`. No new native/actual-source/India/device/operator/production or whole-unit acceptance is claimed; `production_ready` remains false.
