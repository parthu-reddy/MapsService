# Combined Java/Go runtime batch — 25 November 2026

This batch continued from a handoff left by an agent that ran out of context. The handoff ran on base `48e9896` with ApiGateway `fc27ad5`. No procedure had passed: the last run failed at the publisher's sign-in. The batch was moved onto MapsService `main` `6e092d4`, IdentityService `6079315` and ApiGateway `c7bc7f7`. Two new ApiGateway commits were added on `codex/maps-production-integration`.

## Result

| Target | Outcome |
|---|---|
| P05-T022 | **Passed** |
| P10-T023 | **Passed** |
| P15-T003 | **Passed** |
| XC-T010 | **Passed** |
| XC-T013 | **Passed** |
| XC-T011 | Reopened, user-scoped: its 1 November local pass relied on the edge gzip decoder, which was removed on 25 November ([below](#xc-t011-and-the-edge-decoder--25-november-2026)) |
| P05-T028 | Unfinished, user-scoped: on 25 November the user kept the gateway's refusal of compressed bodies, so the compressed variant has no supported path ([decision](P05-T028-BLOCKER.md)) |
| P15-T007 | Blocked: explicit staging precondition ([blocker](P15-T007-BLOCKER.md)) |
| P13-T025, P13-T028 | Blocked: the admitted-source and full release QA chain ([blocker](P13-BLOCKERS.md)) |

- **Ledger:** 462 → 467 → **466/507** scoped, 123 → 128 → **127/168** delivery, 45 → 40 → **41** open (XC-T011 rescoped).
- **`acceptance_batch.py --finish`:** exit 2, unfinished with evidenced blockers. It counts 5 audited passes ([finish-1.json](finish-1.json)).
- **Final run:** `20261125T112850Z`, one serial run of all six procedures on one stack. Reports are in [final-20261125T112850Z/](final-20261125T112850Z/).
- **Production readiness:** every receipt keeps `production_ready=false`.

## Product changes

The procedures proved these changes were missing.

1. **Edge mounts** (`internal/edge/areas.go`, from the handoff). Area-metadata history, publish and withdraw are now behind identity, and the published projection `GET /api/v1/metadata/public/{id}` is anonymous through `auth.Wrap`. The route tables in `edge_composition_test.go` classify these routes. Removing the public mount or the history mount turned the edge and identity tests red, and restoring them turned the tests green again.
2. **ApiGateway `25fa101`.** The gateway refused all three area-metadata operations with its own Spring 404. Its test even asserted that they stayed closed, a record of "not yet implemented at the edge". The commit routes publish and withdraw as private `area-metadata`, and the projection as public `public-metadata`.
   - Red before: the publisher's publish got the gateway's 404 ([runtime-p05-t028-3.log](runtime-p05-t028-3.log)).
   - Unit check: reverting `MapsRoutes` with the new test kept made the test fail.
3. **Record-level grants on area metadata** (`internal/delivery/grants.go`, ApiGateway `c2cbdb1`). The grant kind `metadata` looks up a road-metadata record in the routing schema, so no API could grant on an area-metadata record, which is stored in the spatial schema. The new kind `area_metadata` uses the spatial store and is guarded on the stored kind `metadata`.
   - Red before: granting on the record got 404 ([runtime-p10-t023-1.log](runtime-p10-t023-1.log)). After the change, B can edit only once A grants the record.
   - The gateway test failed against the previous `MapsRoutes`.
   - `internal/delivery` has only native integration tests, and they were not run here.

A probe of every edge route through the chain ([gateway-route-parity-1.txt](gateway-route-parity-1.txt)) found no other edge route that the gateway refuses.

## Oracle corrections

The handoff harness asserted several outcomes that the source contradicts. Each one was read in the code before it was changed:

- **P05-T022:**
  - An unprivileged "expired" viewer is 404 on a private record, not 200.
  - The connection-pool check read `current_setting` on the probing session itself. It was replaced by three checks:
    - a source scan for database settings that outlive one transaction (it went red on an injected probe; the dedicated `searchindex` connection is the single named exception);
    - a count of pooled connections left in a transaction;
    - a byte-identity check across organisation headers.
  - Maps has no tenant or organisation context in its source. The run records this.
- **P05-T028:**
  - The gateway refuses any `Content-Encoding`, including `identity`.
  - A machine bearer token on a cookie route is refused 400 `MIXED_CREDENTIAL_REFUSED` before its size is checked.
  - A revoke must carry no permissions.
  - "Body read" now comes from the edge `upload` event, matched by `X-Request-ID`, not from the generic `domain` summary.
- **P10-T023:**
  - Search answers a filtered 200, so the check is which areas each actor's results list.
  - A published record is public only through `/metadata/public`. Private routes read private history, which never inherits public visibility.
  - The viewer role cannot edit, even with an edit grant.
  - Replacing a record also needs edit on its subject area.
- **P15-T003:**
  - The route set comes from the running composition: 69 mounted protected routes. The two conditional road-publication routes are not mounted here: they answer anonymous and signed-in callers with the same `httpapi.NotFound`.
  - The tile path needs `.mvt`.
  - Prefix mounts are expanded into their concrete routes.
- **XC-T013:**
  - The client helper overwrote the hostile `Origin` (CP-061). With the hostile value really sent, every attacker-origin and missing-CSRF mutation is refused, and a trusted-origin control succeeds.
  - A forged `Host` is answered 421 by Caddy.
  - A foreign `Origin` on public routes gets the gateway's configured-origin CORS refusal. That is the case variable, separate from the forwarded headers.
- **XC-T010 and XC-T013:**
  - The public reads are now real: TileJSON, a populated vector tile, the street style and capabilities.
  - `/owned-overlay-client/config.json` is the web shell.

## Fixture changes

- The publisher's Java user is seeded with the configured subject, because IdentityService admits the publisher factor only for it.
- The fixed publisher account uses the product's own `replace_session_id` flow at the three-session limit.
- OTP phone numbers are random per run.
- The owned gateway raises `MAPS_GATEWAY_SIGN_IN_CLIENT_RPH` to 600, because all actors share one proxy address. Production keeps 30.
- The expired-credential variant waits 2.5 s after sign-in. The fixture forges `exp = now - 1 s`, and `RelayStore.open` rejects a credential that expires before its relay was created.
- Scenarios that share actors run before the rotation scenarios. A relay idles out after 5 minutes, which caused the first final run to fail in XC-T013 ([runtime-final-1.log](runtime-final-1.log)). A probe disproved the first hypothesis, that a rotation round trip ends earlier sessions ([rotation-roundtrip-probe.log](rotation-roundtrip-probe.log)).

## Gates

- **Go:** `go test -race -count=1` passed for edge, identity, access, metadata, `cmd/maps-edge`, httpapi, savedroutes, roads and areas. `go vet ./internal/... ./cmd/...` passed.
- **Contracts:** `make contracts-test` passed ([log](contracts-test-1.log)) and `make contracts-check` passed.
- **ApiGateway:** MapsGatewayConfigurationTest 14/14, MapsStandaloneProfileTest 11/11 and MapsGatewayFilterTest 24/24 passed.
- **Receipt audit:** changing one byte of a receipt artifact turned `--finish` to exit 1 with "Digest mismatch". Restoring the file returned exit 2.
- **Not run:** native integration suites, because no native PostgreSQL is available in this checkout.

## Retained first failures

These logs are kept in this folder:

- `runtime-p05-t022-3.log`
- `runtime-p05-t028-1.log`, `-2.log`, `-3.log`
- `runtime-p10-t023-1.log` … `-4.log`
- `runtime-p15-t003-1.log`, `-2.log`
- `runtime-xc-t013-2.log` … `-4.log`
- `runtime-final-1.log`
- `runtime-failure-*.json`

The handoff's own logs (`runtime-p05-t022-1.log`, `-2.log`, `runtime-first-failure*.json`) are kept unchanged.

## Applicable pitfalls

CP-001, CP-037, CP-046, CP-055, CP-056, CP-057, CP-058, CP-059, CP-060, CP-061 (new) and CP-062 (new).

## P05-T028 decision — 25 November 2026

The user chose to keep the refusal.

- **ApiGateway `33ef230`** adds `compressedRequestBodiesAreRefusedBeforeAnyByteIsReadOrForwarded`. It covers 4 private body routes × `gzip`/`br`/`deflate`/`identity`, and asserts 415 `REQUEST_ENCODING_REFUSED`, no forwarding and a body that is never subscribed.
- **Mutation check:** deleting the refusal line made the test fail with "encoded body was forwarded: gzip". Restoring the line returned 25/25.
- **Records:**
  - the ledger row becomes `deferred_by_existing_scope` with `parked_by_user`, following the precedent for user-parked variants;
  - the plan's blocker reason and `remaining_work` record the decision.
- **Count:** unchanged at 467/128/40.
- **Follow-up:** the Go edge's gzip request decoder was then removed; see the next section.

## XC-T011 and the edge decoder — 25 November 2026

The user chose to remove the Go edge's gzip request decoder and rescope XC-T011. Compressed request bodies are now
unsupported at every Maps layer.

**Code:**

- `httpapi.BoundBody(w, r, limit)` refuses any `Content-Encoding` header with 415 `UNSUPPORTED_MEDIA_TYPE`, from
  headers alone and before reading a byte. That includes `identity` and an empty value, matching ApiGateway's
  `containsKey`. The expanded limit (`ExpandedBytes`, `expandedLimit`) is gone, and `WireBytes` is now `BodyBytes`.
- `httpapi.HasContentEncoding` is the one shared check. It is used by `BoundBody`, the area-editor handler and area
  admission, where `AdmitEditorBody` now refuses before authority as `AdmitSavedBody` already did.
- The area editor's gzip decoder is deleted.
- The relations handler's own encoding check duplicated the shared reader (its mutation survived) and is deleted.
- Contracts: `controls.v1.json` now has `request_bytes_inclusive.body` and `request_content_coding`. In
  `limits.v1.json`, `area_request_bytes` replaces the compressed/uncompressed pair. The contract validator, contract
  test and docs are updated to match.
- No client in the repository sends a compressed request body; this was checked across apps, the e2e suites and scripts.

**Tests:** the gzip cases in the httpapi, areas, identity-contract and metadata-native tests now expect 415 with no
body read. New: `TestEncodedRelationRequestsAreRefusedUnread`. The native compressed-ingress test keeps its name
(`scripts/arearevisions/probe.py` checks it). It now proves a 19,595-byte body that would expand to 10,000,001 bytes
is refused 415 on direct and ingress paths, declared and chunked, in all 48 observations. It also proves zero
identity calls, zero SQL acquires, unchanged persisted state and bounded heap.

**Mutation checks** ([encoding-removal/mutate.py](encoding-removal/mutate.py),
[report](encoding-removal/mutate-report.json)). Each defect was reintroduced, the tests failed, and the restore
passed:

| Mutation | Tests that failed |
|---|---|
| `BoundBody` guard removed | `TestControlsStreamingBodyBoundaries`, `TestEncodedRelationRequestsAreRefusedUnread` |
| Old `identity`/empty leniency | the two above, plus the editor HTTP and area abuse tests |
| Editor guard removed | editor HTTP and area abuse tests |
| Admission guard removed | `TestJavaGuardAreaAdmissionIsHeaderOnlyBeforeAuthority` |

**Native suites** (owned disposable PostGIS):

- `scripts/arearevisions/probe.py` passed (`evidence/P08/revision-runs/20261125T134757.787486Z`).
- `scripts/implementation/probe_metadata_editor.py` failed twice before passing. The two retained first failures are
  `evidence/P10/editor-native-runs/20261125T134959.021762Z` and `…T135104.791881Z`. Both came from compressed test
  variants my first enumeration missed (CP-063). The passing run is the last run in that directory.

**XC-T011:**

- The ledger row is now `deferred_by_existing_scope` with `parked_by_user`, and its 1 November receipt is kept as
  `historical_receipt`. Its expected 413 for a compressed body has no product path.
- STATE keeps the old pass under `historical_execution`.
- OG29's checklist and validation status are reopened.
- Counts are recomputed from the rows: **466/507** scoped, **127/168** delivery, **41** open.

**Receipt integrity (CP-048):**

- The five batch receipts pinned `internal/metadata/http.go`.
- `scripts/testing/bind_receipt_inputs.py` (new, with a foundation test whose refusal mutation went red) rebound
  that input to its exact recorded bytes from git `HEAD`, kept each previous manifest, and refreshed the PLAN digests.
  All five pass `audit_manifest` again ([bind-receipts.json](encoding-removal/bind-receipts.json)).
- Many older receipts pin live source paths that later commits changed. Nothing re-audits them; this is recorded,
  not changed.

**Projections:** `harness/sync_projections.py`, idempotent, writes the outcomes to STATE, CHECKPOINT, the owning
`validation.md` status lines, `REMAINING.json` and this batch's `CHECKPOINT.json`. My earlier reconciliation had not
updated STATE or the validation status lines for the five passes; this fills that gap.

**Older gap:** six ledger passes from earlier batches (P06-T018, P07-T034, P11-T007, P12-T002, P12-T003, P12-T004)
have no STATE entry. They were not added here, because their receipts were not re-audited in this change.
