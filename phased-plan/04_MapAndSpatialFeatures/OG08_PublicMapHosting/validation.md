# OG08 — Detailed validation

**Priority — 20 October 2026:** this is the active maps-first work. P06-W01/W02/W03 are locally verified on tiny owned fixtures. Continue with
OG09 P06-W04. Public maps work does not
wait for new login/session development. Follow [the maps-first schedule](../../../docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md);
private overlay/identity integration stays at the end. No new application result
is claimed by this scheduling amendment.


**Execution status:** W01 has eight archive inventories; W02 has ten hosting inventories; W03 has four native Go methods, 43 HTTPS observations per inventory and 40 fresh root/subpath rendered cells. Current CI passes 58 top-level Go race methods. Full scenarios below retain their original integrated preconditions and remain pending. See [actual implementation/evidence](implementation.md).

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P06-W01 | Representative tiles contain expected layers, IDs and geometry | Locally verified on tiny synthetic fixtures; [proof](../../../evidence/P06/P06-W01/manifest.json) |
| P06-W02 | Read-only role; public schema/style agreement; correct 200/206/304 and no private catalogue leakage | Locally verified in bounded native hosting scope; [proof](../../../evidence/P06/P06-W02/manifest.json); W03 supplies style/rendering support |
| P06-W03 | No runtime third-party map/font fetch; required Indian glyph fixtures render | Locally verified for Hindi/Kannada/Latin fixtures, licensed assets and missing-resource recovery; [proof](../../../evidence/P06/P06-W03/manifest.json) |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P06-T001](#p06-t001) — Each agreed basemap layer has decoded fixture content | happy_path | P06-W01 |
| [P06-T002](#p06-t002) — Archive build repeat records reproducible input lineage | data_quality | P06-W01 |
| [P06-T003](#p06-t003) — Tile buffer preserves seam-crossing geometry and labels | boundary | P06-W01, P06-W02 |
| [P06-T004](#p06-t004) — Valid empty tile is renderable rather than mistaken for corruption | boundary | P06-W02 |
| [P06-T005](#p06-t005) — Dense tile preserves mandatory boundaries under declared limits | performance | P06-W01, P06-W06 |
| [P06-T006](#p06-t006) — Dynamic SQL uses current committed data under prepared plans | data_quality | P06-W02 |
| [P06-T007](#p06-t007) — XYZ and TMS addressing cannot invert the map | compatibility | P06-W02 |
| [P06-T008](#p06-t008) — PMTiles byte ranges retain exact immutable offsets | compatibility | P06-W02 |
| [P06-T009](#p06-t009) — Unsatisfiable and malformed ranges follow declared contract | negative | P06-W02 |
| [P06-T010](#p06-t010) — MVT encoding negotiation does not double compress | compatibility | P06-W02 |
| [P06-T011](#p06-t011) — Conditional asset request returns correct 304 identity | compatibility | P06-W02 |
| [P06-T012](#p06-t012) — Independent second-origin client loads complete asset chain | happy_path | P06-W02, P06-W06 |
| [P06-T013](#p06-t013) — Unapproved origin cannot receive private credentialed overlays | security | P06-W02, P06-W05 |
| [P06-T014](#p06-t014) — Public Martin catalogue exposes no private sources or credentials | security | P06-W02 |
| [P06-T015](#p06-t015) — Styles and required Indian scripts render from local assets | compatibility | P06-W03 |
| [P06-T016](#p06-t016) — Missing glyph or sprite shows explicit recoverable failure | recovery | P06-W03 |
| [P06-T017](#p06-t017) — Terrain and imagery capability state is truthful | negative | P06-W03, P06-W04 |
| [P06-T020](#p06-t020) — Equivalent filter order produces equivalent cache identity | concurrency | P06-W02, P06-W04 |
| [P06-T032](#p06-t032) — Archive outage and corrupt candidate do not mutate active bytes | recovery | P06-W02, P06-W06 |

## Reproducible procedures

<a id="p06-t001"></a>
### P06-T001 — Each agreed basemap layer has decoded fixture content

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T001/manifest.json). **Category:** happy_path. **Stable milestone:** P06. **Work:** P06-W01. **Coverage:** R04, R06, U05, U06.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use known roads, water, landuse, buildings, boundary, label and POI fixture IDs at declared zooms.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build regional archive and decode representative tiles.

**Observable pass assertions**

- Expected layers/property types/IDs and zoom behaviour match the published schema; nonempty bytes alone cannot pass.

**Planned evidence**

- `evidence/P06/scenarios/P06-T001/manifest.json`
- `evidence/P06/scenarios/P06-T001/tile-schema-report.json`

<a id="p06-t002"></a>
### P06-T002 — Archive build repeat records reproducible input lineage

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T002/manifest.json). **Category:** data_quality. **Stable milestone:** P06. **Work:** P06-W01. **Coverage:** R03, R04, U05, U06.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use identical OSM/auxiliary/config/toolchain hashes in two isolated builds.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Build twice and compare declared content/determinism policy.

**Observable pass assertions**

- Semantic tiles/manifests are equivalent; any nondeterministic archive bytes are explained; no undeclared latest dependency is introduced.

**Planned evidence**

- `evidence/P06/scenarios/P06-T002/manifest.json`
- `evidence/P06/scenarios/P06-T002/archive-build-lineage.json`

<a id="p06-t003"></a>
### P06-T003 — Tile buffer preserves seam-crossing geometry and labels

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T003/manifest.json). **Category:** boundary. **Stable milestone:** P06. **Work:** P06-W01, P06-W02. **Coverage:** R04, R06, U06.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use a road/polygon/label crossing a tile edge and corner with expected geometry.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request adjacent buffered MVTs and render an edge-spanning viewport.

**Observable pass assertions**

- Candidate selection and clipping buffers agree; no missing seam segment or inappropriate duplicate label/ID artefact appears.

**Planned evidence**

- `evidence/P06/scenarios/P06-T003/manifest.json`
- `evidence/P06/scenarios/P06-T003/tile-seam-report.json`

<a id="p06-t004"></a>
### P06-T004 — Valid empty tile is renderable rather than mistaken for corruption

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T004/manifest.json). **Category:** boundary. **Stable milestone:** P06. **Work:** P06-W02. **Coverage:** R04, U05.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use a known empty tile under the documented 200-empty/204 policy.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request/decode/render it alongside nonempty neighbours.

**Observable pass assertions**

- Empty response conforms to the renderer contract; no minimum compressed byte-size assertion creates a false failure.

**Planned evidence**

- `evidence/P06/scenarios/P06-T004/manifest.json`
- `evidence/P06/scenarios/P06-T004/empty-tile-report.json`

<a id="p06-t005"></a>
### P06-T005 — Dense tile preserves mandatory boundaries under declared limits

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T005/manifest.json). **Category:** performance. **Stable milestone:** P06. **Work:** P06-W01, P06-W06. **Coverage:** R04, R22, U06, U11, U44.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use the profile’s dense urban fixture and record compressed/decoded byte and feature counts.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Render/decode at dense zoom and compare required boundary IDs with oracle.

**Observable pass assertions**

- Generalisation/feature-limit policy is explicit; mandatory features are not silently dropped for speed; budgets are measured.

**Planned evidence**

- `evidence/P06/scenarios/P06-T005/manifest.json`
- `evidence/P06/scenarios/P06-T005/dense-tile-report.json`

<a id="p06-t006"></a>
### P06-T006 — Dynamic SQL uses current committed data under prepared plans

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T006/manifest.json). **Category:** data_quality. **Stable milestone:** P06. **Work:** P06-W02. **Coverage:** R04, R15, U07, U31.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use a table-reading MVT function, prepared connection and committed public fixture update.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request tile before/after commit with correct revision key.

**Observable pass assertions**

- Fresh revision reflects new data; volatility declarations do not freeze table-dependent output as immutable.

**Planned evidence**

- `evidence/P06/scenarios/P06-T006/manifest.json`
- `evidence/P06/scenarios/P06-T006/dynamic-volatility-report.json`

<a id="p06-t007"></a>
### P06-T007 — XYZ and TMS addressing cannot invert the map

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T007/manifest.json). **Category:** compatibility. **Stable milestone:** P06. **Work:** P06-W02. **Coverage:** R04, R33, U05.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use north/south labelled fixture tiles with published scheme metadata.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Render through independent client and query equivalent known addresses.

**Observable pass assertions**

- Declared scheme maps the intended geographic tile; any archive TMS conversion is explicit and no vertical inversion occurs.

**Planned evidence**

- `evidence/P06/scenarios/P06-T007/manifest.json`
- `evidence/P06/scenarios/P06-T007/tile-scheme-report.json`

<a id="p06-t008"></a>
### P06-T008 — PMTiles byte ranges retain exact immutable offsets

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T008/manifest.json). **Category:** compatibility. **Stable milestone:** P06. **Work:** P06-W02. **Coverage:** R04, R33, U05.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use a known PMTiles archive byte oracle with first/middle/end ranges.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request each valid range and compare 206 Content-Range/body/ETag with raw archive bytes.

**Observable pass assertions**

- Ranges match exact offsets; transparent recompression is absent; content length and cache identity are correct.

**Planned evidence**

- `evidence/P06/scenarios/P06-T008/manifest.json`
- `evidence/P06/scenarios/P06-T008/pmtiles-range-report.json`

<a id="p06-t009"></a>
### P06-T009 — Unsatisfiable and malformed ranges follow declared contract

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T009/manifest.json). **Category:** negative. **Stable milestone:** P06. **Work:** P06-W02. **Coverage:** R04, R33, U05.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use a range beyond archive length and malformed/multiple-range forms.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request each and inspect response headers/body.

**Observable pass assertions**

- Unsatisfiable range returns the adopted HTTP range error with correct total length; no arbitrary offsets or full unbounded response are served.

**Planned evidence**

- `evidence/P06/scenarios/P06-T009/manifest.json`
- `evidence/P06/scenarios/P06-T009/pmtiles-range-negative-report.json`

<a id="p06-t010"></a>
### P06-T010 — MVT encoding negotiation does not double compress

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T010/manifest.json). **Category:** compatibility. **Stable milestone:** P06. **Work:** P06-W02. **Coverage:** R04, R33, U05.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use gzip/identity clients and intermediary cache variants.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request/decode identical tile under each supported Accept-Encoding.

**Observable pass assertions**

- Content-Encoding, Vary and bytes agree; each decodes once to equivalent MVT and cached encoding variants do not poison one another.

**Planned evidence**

- `evidence/P06/scenarios/P06-T010/manifest.json`
- `evidence/P06/scenarios/P06-T010/tile-encoding-report.json`

<a id="p06-t011"></a>
### P06-T011 — Conditional asset request returns correct 304 identity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T011/manifest.json). **Category:** compatibility. **Stable milestone:** P06. **Work:** P06-W02. **Coverage:** R04, R33, U05.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use immutable release A style/tile/TileJSON/glyph/sprite URLs and matching ETags.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request normally, then with matching and nonmatching If-None-Match.

**Observable pass assertions**

- Matching assets return proper 304 without incorrect body; changed release is distinct; immutable URL bytes are not overwritten.

**Planned evidence**

- `evidence/P06/scenarios/P06-T011/manifest.json`
- `evidence/P06/scenarios/P06-T011/asset-conditional-report.json`

<a id="p06-t012"></a>
### P06-T012 — Independent second-origin client loads complete asset chain

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T012/manifest.json). **Category:** happy_path. **Stable milestone:** P06. **Work:** P06-W02, P06-W06. **Coverage:** R01, R04, R33, U01, U05.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Serve the minimal client from a configured separate origin without application internals.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Load TileJSON/style/MVT/glyph/sprite URLs through HTTPS ingress.

**Observable pass assertions**

- Map renders with correct content types/CORS/base paths; all required URLs resolve through operator-owned contract.

**Planned evidence**

- `evidence/P06/scenarios/P06-T012/manifest.json`
- `evidence/P06/scenarios/P06-T012/independent-client.har`

<a id="p06-t013"></a>
### P06-T013 — Unapproved origin cannot receive private credentialed overlays

**Status:** passed within the owned local pinned fixture scope. [Acceptance receipt](../../../evidence/P06/scenarios/P06-T013/manifest.json). **Category:** security. **Stable milestone:** P06. **Work:** P06-W02, P06-W05. **Coverage:** R14, R33, U30.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use a hostile-origin client plus a legitimate editor session cookie.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Issue preflight and overlay requests; inspect decoded data and headers.

**Observable pass assertions**

- Private credentialed response is not exposed to the origin; public CORS does not grant private resource access.

**Planned evidence**

- `evidence/P06/scenarios/P06-T013/manifest.json`
- `evidence/P06/scenarios/P06-T013/private-cors-report.json`

<a id="p06-t014"></a>
### P06-T014 — Public Martin catalogue exposes no private sources or credentials

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T014/manifest.json). **Category:** security. **Stable milestone:** P06. **Work:** P06-W02. **Coverage:** R01, R14, R33, U01, U30.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Include private table/source canaries and internal connection URLs in server configuration.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Probe catalogue, guessed source IDs and error paths.

**Observable pass assertions**

- No private source/connection/credential is disclosed; trusted public read views alone are addressable.

**Planned evidence**

- `evidence/P06/scenarios/P06-T014/manifest.json`
- `evidence/P06/scenarios/P06-T014/public-catalogue-security.json`

<a id="p06-t015"></a>
### P06-T015 — Styles and required Indian scripts render from local assets

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T015/manifest.json). **Category:** compatibility. **Stable milestone:** P06. **Work:** P06-W03. **Coverage:** R01, R05, R30, U01, U06, U10.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use agreed Hindi/regional-script, Latin, mixed-script and missing-glyph fixture labels.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Switch streets/dark and inspect glyph/sprite/font network and visible labels.

**Observable pass assertions**

- Required scripts/fallbacks are readable with local licensed assets; dark contrast and attribution remain legible.

**Planned evidence**

- `evidence/P06/scenarios/P06-T015/manifest.json`
- `evidence/P06/scenarios/P06-T015/style-language-report.json`

<a id="p06-t016"></a>
### P06-T016 — Missing glyph or sprite shows explicit recoverable failure

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T016/manifest.json). **Category:** recovery. **Stable milestone:** P06. **Work:** P06-W03. **Coverage:** R01, R05, U01, U10.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Deny one required glyph range or sprite resource in the fixture environment.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Load style, observe error state, restore resource and reload.

**Observable pass assertions**

- Failure is observable and diagnosed; no unapproved vendor fallback occurs; restoration recovers required labels/icons.

**Planned evidence**

- `evidence/P06/scenarios/P06-T016/manifest.json`
- `evidence/P06/scenarios/P06-T016/asset-recovery-report.json`

<a id="p06-t017"></a>
### P06-T017 — Terrain and imagery capability state is truthful

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T017/manifest.json). **Category:** negative. **Stable milestone:** P06. **Work:** P06-W03, P06-W04. **Coverage:** R05, R27, U10, U12, U13.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use capabilities without admitted DEM/imagery and then a separately admitted terrain sample.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inspect view toggles and terrain rendering.

**Observable pass assertions**

- Unavailable views cannot masquerade as usable data; terrain requires actual elevation-derived content and correct attribution.

**Planned evidence**

- `evidence/P06/scenarios/P06-T017/manifest.json`
- `evidence/P06/scenarios/P06-T017/view-capability-report.json`

<a id="p06-t020"></a>
### P06-T020 — Equivalent filter order produces equivalent cache identity

**Status:** passed in the owned local Java/Go/Chromium fixture. [Reviewed evidence](../../../evidence/P06/scenarios/P06-T020/manifest.json). **Category:** concurrency. **Stable milestone:** P06. **Work:** P06-W02, P06-W04. **Coverage:** R06, R22, U08, U09, U44.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Use two query strings expressing the same allowed filter set in different orders.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request concurrently and compare decoded IDs/headers/cache keys.

**Observable pass assertions**

- Results are semantically identical and cache normalization is canonical; unrelated filters do not collide.

**Planned evidence**

- `evidence/P06/scenarios/P06-T020/manifest.json`
- `evidence/P06/scenarios/P06-T020/filter-cache-report.json`

<a id="p06-t032"></a>
### P06-T032 — Archive outage and corrupt candidate do not mutate active bytes

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P06/scenarios/P06-T032/manifest.json). **Category:** recovery. **Stable milestone:** P06. **Work:** P06-W02, P06-W06. **Coverage:** R04, R24, U05, U46.

**Preconditions**

- Use a pinned fixture archive/style release A with hand-authored expected feature IDs, two private-overlay actors and an independent minimal MapLibre client.
- Serve A, deny/corrupt candidate B archive and retain A checksum.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt candidate load/activation; restore compatible prior manifest.

**Observable pass assertions**

- Corruption/outage is explicit; A bytes are unchanged; no partially read candidate is declared healthy.

**Planned evidence**

- `evidence/P06/scenarios/P06-T032/manifest.json`
- `evidence/P06/scenarios/P06-T032/archive-failure-report.json`

## Participating procedures owned elsewhere

- [XC-T013 — Reverse proxy host and forwarded header poisoning](../../06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#xc-t013); primary owner `OG29`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Current W01 supporting execution

`python3 scripts/basemap/probe.py` passes eight native inventories in
`evidence/P06/archive-runs/20261020T044240.680458Z/report.json`. The current CI
report is `evidence/P03/ci-runs/20261020T044246.945418Z/report.json`.
All seven layer memberships, IDs/types/names/zooms, independent point/hole/seam
oracles and repeated builds pass. Dense 127/128-feature tiles preserve every
boundary; 129 rejects the whole candidate. Invalid geometry fails the real
engine. Specific negative reasons and original failures are retained.

These supply W01 native assertions for T001/T002 and supporting portions of
T003/T005. No full P06 scenario is marked passed: independent serving/rendering,
style/client/permission and performance assertions remain open. No browser UI
changed, so existing P02 rendered evidence is reused only for its previous scope.
No actual India/source-rights/national/production acceptance or new human action
is claimed. Continue W02 public hosting, then W03 assets and W04 map UI.

## Current W02 supporting execution

`python3 scripts/publicmaps/probe.py` passes ten native inventories and 67 HTTPS
response observations in
`evidence/P06/hosting-runs/20261020T050556.756757Z/report.json`. Actual pinned
Martin independently reads all 29 MBTiles and PMTiles tiles; public XYZ responses
decode and match originals. Native SQL, read-only/private denials, explicit
catalogue, trusted TLS, exact ranges/416/If-Range, gzip/identity/ETag/304/CORS,
valid empty MVT and snapshot preservation during outage/corruption pass. Current
six-case database regression and local CI pass. Failed first attempts and their
specific causes are retained in the implementation record and canonical proof.

These are native/API assertions, not rendered journeys or complete scenario
passes. W03/W04/OG27 supply local styles/assets, renderer/second-origin/overzoom
and remaining integrated proof; private overlay integration stays deferred. No
actual-source admission, India coverage, physical-device, national-resource or
production acceptance is implied. Next: P06-W03; no new human input is needed.


## Original18 checkpoint — 30 October 2026

P06-T017 remain unfinished. Current scoped verification, first failures and exact remaining assertions are in `evidence/acceptance/next18/20261030T040914.109098Z/checkpoint-summary.json` and `reviews/`. A passing component is not a complete original procedure.
