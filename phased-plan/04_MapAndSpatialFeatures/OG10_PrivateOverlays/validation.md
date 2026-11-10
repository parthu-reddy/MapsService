# OG10 — Detailed validation

**Execution status,7November2026:** all three primary originals pass in their declared synthetic local fixture scope using actual Java sessions and product composition. See execution/ORIGINAL-OVERLAYS-2026-11-07.md and the canonical scenario receipts. Whole-unit participating/final acceptance remains open.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P06-W05 | No cross-user cache leak; saved edits update without full basemap rebuild | Isolated Maps engineering verified; product dependency and full acceptance pending |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P06-T027](#p06-t027) — Private overlay cache is separated by actor revision and grants | security | P06-W05 |
| [P06-T028](#p06-t028) — Committed edit refreshes live overlay without basemap rebuild | happy_path | P06-W05 |
| [P06-T029](#p06-t029) — Style switch reconstructs authorised overlays and selection | recovery | P06-W05 |

## Reproducible procedures

<a id="p06-t027"></a>
### P06-T027 — Private overlay cache is separated by actor revision and grants

**Status:** passed in the original pinned synthetic local fixture scope; see the canonical receipt. **Category:** security. **Stable milestone:** P06. **Work:** P06-W05. **Coverage:** R14, R15, U07, U30, U31.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Prime A’s overlay then request identical XYZ/filter as ungranted B.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Alternate actors and inspect decoded IDs and private cache headers.

**Observable pass assertions**

- B sees no A-private canary; no shared-cache policy or query-role shortcut leaks the feature.

**Planned evidence**

- `evidence/P06/scenarios/P06-T027/manifest.json`
- `evidence/P06/scenarios/P06-T027/private-overlay-cache-report.json`

<a id="p06-t028"></a>
### P06-T028 — Committed edit refreshes live overlay without basemap rebuild

**Status:** passed in the original pinned synthetic local fixture scope; see the canonical receipt. **Category:** happy_path. **Stable milestone:** P06. **Work:** P06-W05. **Coverage:** R15, U07, U31.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Record archive hash and area revision; perform an authorised area update.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Read immediately, refresh overlay revision and reload public map.

**Observable pass assertions**

- Editor reads committed geometry; permitted overlay updates under its new revision and archive bytes/build timestamp remain unchanged.

**Planned evidence**

- `evidence/P06/scenarios/P06-T028/manifest.json`
- `evidence/P06/scenarios/P06-T028/overlay-refresh-report.json`

<a id="p06-t029"></a>
### P06-T029 — Style switch reconstructs authorised overlays and selection

**Status:** passed in the original pinned synthetic local fixture scope; see the canonical receipt. **Category:** recovery. **Stable milestone:** P06. **Work:** P06-W05. **Coverage:** R05, R15, U07, U10, U31.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Display selected postal feature, public filter state and private authorised overlay.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Switch streets/dark repeatedly while an overlay response is pending.

**Observable pass assertions**

- Latest style receives current permitted sources/layers once; filters/selection persist and late responses cannot resurrect revoked/old state.

**Planned evidence**

- `evidence/P06/scenarios/P06-T029/manifest.json`
- `evidence/P06/scenarios/P06-T029/style-switch-report.json`

## Participating procedures owned elsewhere

- [P06-T013 — Unapproved origin cannot receive private credentialed overlays](../OG08_PublicMapHosting/validation.md#p06-t013); primary owner `OG08`. Coordinate inputs and evidence; execute once.
- [XC-T001 — Revoked private overlay with warm shared URL](../../06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#xc-t001); primary owner `OG29`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.
