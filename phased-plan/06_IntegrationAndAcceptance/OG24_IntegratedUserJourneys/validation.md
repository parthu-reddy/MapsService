# OG24 — Detailed validation

**Execution status:** bounded maps integration verified on 22 October 2026. The full original scenarios below remain planned/not run; their bodies and outcomes are preserved.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P12-W01 | Selection and view round-trip through reload/style swap; links carry no credentials/private payloads | Maps slice verified; full acceptance open |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P12-T001](#p12-t001) — Public self-hosted map survives blocked external vendor network | happy_path | P12-W01, P12-W06 |
| [P12-T002](#p12-t002) — Selection persists across style changes and reload | happy_path | P12-W01, P12-W06 |
| [P12-T003](#p12-t003) — Layer state and public filters survive complete workflows | compatibility | P12-W01, P12-W06 |
| [P12-T004](#p12-t004) — Safe map view links contain approved view state only | security | P12-W01 |
| [P12-T005](#p12-t005) — Deep-link values are bounded and untrusted | negative | P12-W01, P12-W05 |

## Reproducible procedures

<a id="p12-t001"></a>
### P12-T001 — Public self-hosted map survives blocked external vendor network

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T001/manifest.json). **Category:** happy_path. **Stable milestone:** P12. **Work:** P12-W01, P12-W06. **Coverage:** R01, R04, R05, R33, U01, U05, U06, U10.

**Preconditions**

- Complete local map stack and independent network capture are available; external vendor hosts are blocked.

**Procedure**

1. Open clean browser and independent second-origin client; switch styles and browse map.

**Observable pass assertions**

- Usable map, glyphs, sprites, data and attribution load from operator-controlled runtime endpoints.
- No hidden vendor geocoder/font/tile dependency or console retry storm appears.

**Planned evidence**

- `Planned: evidence/P12/P12-T001/manifest.json`
- `Planned: evidence/P12/P12-T001/self-hosted-e2e-network.har`

<a id="p12-t002"></a>
### P12-T002 — Selection persists across style changes and reload

**Status:** passed with the pinned local synthetic archive, two real local identity sessions, native postal PIN, source-backed POI, custom private area, road metadata and saved route across Streets, Dark, active Terrain and reload transitions. [Receipt](../../../evidence/P12/P12-T002/manifest.json). **Category:** happy_path. **Stable milestone:** P12. **Work:** P12-W01, P12-W06. **Coverage:** R05, R10, R15, R17, R34, U10, U15, U26, U31, U36.

**Preconditions**

- PIN, custom area, road metadata, POI and saved-route selections are available.

**Procedure**

1. Select each type; switch streets/dark/terrain, reload and restore approved view state.

**Observable pass assertions**

- Selected stable identity and permitted overlay state remain correct where contract promises persistence.
- No duplicate map listeners/layers or stale source IDs accumulate.

**Evidence**

- [Receipt](../../../evidence/P12/P12-T002/manifest.json)
- [Observations](../../../evidence/P12/P12-T002/selection-style-roundtrip.json)

<a id="p12-t003"></a>
### P12-T003 — Layer state and public filters survive complete workflows

**Status:** passed with the pinned local synthetic archive, two real local identity sessions, synthetic private area fixture, AreaStudio edit return and independent MapLibre client. [Receipt](../../../evidence/P12/P12-T003/manifest.json). **Category:** compatibility. **Stable milestone:** P12. **Work:** P12-W01, P12-W06. **Coverage:** R06, R10, R35, U08, U09, U15.

**Preconditions**

- State/highway/POI/PIN/custom-border filters have decoded-content fixtures.

**Procedure**

1. Toggle filters in varied order; select a PIN/POI and return from edit mode.

**Observable pass assertions**

- UI filter state agrees with rendered/decoded source features and selected admin identifiers.
- Presentation filtering never substitutes for private-resource authorisation.

**Planned evidence**

- `Verified: evidence/P12/P12-T003/manifest.json`
- `Verified: evidence/P12/P12-T003/workflow-filter-state.json`

<a id="p12-t004"></a>
### P12-T004 — Safe map view links contain approved view state only

**Status:** passed with pinned Chromium, real user copy workflow, anonymous and second editor destination reauthorization, frozen URL allowlist and private sharing pause. [Receipt](../../../evidence/P12/P12-T004/manifest.json). **Category:** security. **Stable milestone:** P12. **Work:** P12-W01. **Coverage:** R14, R17, R34, U30, U34, U36.

**Preconditions**

- Public view state and private resource selections exist; URL schema is frozen.

**Procedure**

1. Create/copy/open view links from each selection as anonymous and another editor.

**Observable pass assertions**

- Only approved bounds/zoom/style and safe public identifiers are encoded.
- No session token, raw private geometry, personal search history or private metadata leaks; destination re-authorises resources.

**Planned evidence**

- `Verified: evidence/P12/P12-T004/manifest.json`
- `Verified: evidence/P12/P12-T004/view-link-privacy.json`

<a id="p12-t005"></a>
### P12-T005 — Deep-link values are bounded and untrusted

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T005/manifest.json). **Category:** negative. **Stable milestone:** P12. **Work:** P12-W01, P12-W05. **Coverage:** R23, R34, U11.

**Preconditions**

- View-link parser has coordinate, zoom, style and length allowlists.

**Procedure**

1. Open links with unknown style, script-like text, extreme zoom/bounds and oversized query.

**Observable pass assertions**

- Invalid values are rejected/defaulted safely with no arbitrary fetch or script execution.
- Normal map state remains recoverable and UI zoom never exceeds supported contract.

**Planned evidence**

- `Planned: evidence/P12/P12-T005/manifest.json`
- `Planned: evidence/P12/P12-T005/view-link-validation.json`

## Participating procedures owned elsewhere


## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Scoped maps execution record — 22 October 2026

[Canonical P12-W01 proof](../../../evidence/P12/P12-W01/manifest.json) retains
current commands, input/build/browser/artifact hashes, failure history and exact
predecessor proof versions. See [implementation.md](implementation.md) for the
current root/subpath workflow and shared regression report paths.

The 70 new cells cover release-bound search/PIN/tile selection and filters,
style/reload/links, current-authority saved-path display and permitted notes,
archive/denial/late-response refusal, hostile/stale URLs, and an area reload/new
save that preserves the original. The 740 shared cells cover map/postal/search/
directions/editor/saved-area/metadata/foundation regressions. All five pinned
projects pass at root and subpath where the owning inventory supports them.
Pure parser/path checks include the 2,048-byte L-1/L/L+1 limits; current CI,
actual Go/PostGIS integration and native owner regressions are separate proof.

| Original case | Current supporting engineering evidence | Remaining full-scenario scope |
|---|---|---|
| P12-T001 | Owned endpoint request auditing and external-request blocking in workflow/shared map suites | Complete stack and independent-origin original procedure |
| P12-T002 | Release-bound selection/style/reload and committed private-reference overlays | Terrain, actual road-catalog selection and authenticated product integration |
| P12-T003 | Road/POI/highway/corner presentation with decoded/shared map and editor regressions | Full original filter corpus and authenticated/private procedure |
| P12-T004 | Allowlisted public IDs; private geometry/metadata/query/endpoints omitted; fresh-context public selection | Actual anonymous/other-editor identity and full product reauthorisation |
| P12-T005 | Pure limits and rendered malformed/duplicate/oversized/stale-link recovery | Complete original acceptance environment and all owner variants |

Public workflow bodies replay hash-attributed retained native captures, with a
labelled derived PIN envelope. Private paths/areas use current Go stores and
isolated PostGIS fixed principals. Manual desktop/Android-emulated/iOS-emulated
saved-path screenshots were reviewed against unchanged layout/component hashes;
physical devices remain open. Default saved-route routes are unmounted. No
original scenario is promoted from this scoped supporting evidence.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

Applicable work: J51/J52: incomplete public-reference groups and explicit postal corner values extend the existing bounded-link test. Public query/private payload exclusion and saved-path assertions remain intact.

Current 43-method Node inventory and eight synthetic-workspace cells plus shared
CI/lifecycle/packaging pass; exact commands, input/artifact hashes and retained
first failure are in `evidence/planning/small-agent-64-integration/20261026T025439.802214Z`.
Complete original scenarios below/above remain at their prior outcomes. Final
source/canonical integrity is recorded separately; this adds no native/actual
source/India/device/operator/production or whole-unit acceptance.

## Verified functional regional continuation — 26 October 2026

Nine-item local application batch verified in scope; the existing original
acceptance checkboxes and dependencies remain unchanged. Reuse/selection, exact
commands, source/artifact hashes and first failures are in OG07 implementation.md
and `evidence/P13/regional-functional/20261026T081129.396771Z/report.json`.
Source/private/India/device/operator/production and whole-unit acceptance remain open.


## Original18 checkpoint — 30 October 2026

P12-T002, P12-T003, P12-T004 remain unfinished. Current scoped verification, first failures and exact remaining assertions are in `evidence/acceptance/next18/20261030T040914.109098Z/checkpoint-summary.json` and `reviews/`. A passing component is not a complete original procedure.
