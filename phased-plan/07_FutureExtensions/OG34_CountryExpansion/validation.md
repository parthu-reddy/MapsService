# OG34 — Detailed validation

**Execution status:** not run. All outcomes are expected future assertions.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P16-W01 | Alphanumeric/leading-zero postal formats and same code in two countries remain distinct | Not run |
| P16-W02 | Core APIs do not assume India bbox, six digits or one country per route | Not run |
| P16-W03 | Country failure cannot corrupt India release; graph format/release compatibility validated | Not run |
| P16-W04 | Source rights and measurements precede real expansion; no “bbox-only” scalability claim | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P16-T001](#p16-t001) — Country-qualified postal identity prevents collisions | compatibility | P16-W01 |
| [P16-T002](#p16-t002) — Alphanumeric leading-zero and formatted postal codes | boundary | P16-W01 |
| [P16-T003](#p16-t003) — Country directory office and geometry availability remain separate | data_quality | P16-W01 |
| [P16-T004](#p16-t004) — Unknown country and unsupported coverage are distinct | negative | P16-W01, P16-W02 |
| [P16-T005](#p16-t005) — Antimeridian polygon and path normalisation | boundary | P16-W02 |
| [P16-T006](#p16-t006) — High latitude and Web Mercator polar limit | boundary | P16-W02 |
| [P16-T007](#p16-t007) — Multiple languages scripts and units retain canonical data | compatibility | P16-W02 |
| [P16-T008](#p16-t008) — Cross-border route admission follows explicit policy | security | P16-W02 |
| [P16-T009](#p16-t009) — Country timezone departure semantics | boundary | P16-W02 |
| [P16-T010](#p16-t010) — New-country missing source rights blocks real activation | data_quality | P16-W04 |
| [P16-T011](#p16-t011) — Country import failure isolates active India | recovery | P16-W03 |
| [P16-T012](#p16-t012) — Country release activation and rollback are scoped | concurrency | P16-W03 |
| [P16-T013](#p16-t013) — Graph format and cross-country binding compatibility | compatibility | P16-W03 |
| [P16-T014](#p16-t014) — Country quotas and capacity budgets prevent national noisy neighbour | performance | P16-W03 |
| [P16-T015](#p16-t015) — Country-specific private ACL and export privacy | security | P16-W03 |
| [P16-T016](#p16-t016) — Administrative code rename and postal ambiguity | data_quality | P16-W01, P16-W04 |
| [P16-T017](#p16-t017) — Regional source freshness and political display policy | data_quality | P16-W04 |
| [P16-T018](#p16-t018) — Planetary capacity plan uses measured component growth | performance | P16-W04 |

## Reproducible procedures

<a id="p16-t001"></a>
### P16-T001 — Country-qualified postal identity prevents collisions

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P16. **Work:** P16-W01. **Coverage:** R02, R26, U03, U48.

**Preconditions**

- Synthetic second country shares postal text with India but has different geometry.

**Procedure**

1. Create/query/search both country-qualified codes and their offices/boundaries.

**Observable pass assertions**

- Logical and release identities stay distinct by country; routes/details/adjacency do not cross-join codes.
- India six-digit validation is never applied globally.

**Planned evidence**

- `Planned: evidence/P16/P16-T001/manifest.json`
- `Planned: evidence/P16/P16-T001/country-qualified-identities.json`

<a id="p16-t002"></a>
### P16-T002 — Alphanumeric leading-zero and formatted postal codes

**Status:** planned / not run. **Category:** boundary. **Stable milestone:** P16. **Work:** P16-W01. **Coverage:** R02, R26, U03, U48.

**Preconditions**

- Second-country validator defines alphanumeric, case/space and leading-zero rules.

**Procedure**

1. Round-trip valid/invalid variants through API/search/import/export.

**Observable pass assertions**

- Canonicalisation follows country policy while preserving meaningful leading zeros.
- Unsupported format fails country-specific validation without numeric coercion.

**Planned evidence**

- `Planned: evidence/P16/P16-T002/manifest.json`
- `Planned: evidence/P16/P16-T002/country-postal-format-corpus.json`

<a id="p16-t003"></a>
### P16-T003 — Country directory office and geometry availability remain separate

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P16. **Work:** P16-W01. **Coverage:** R03, R07, R26, U03, U14, U48.

**Preconditions**

- New country has many offices per code and codes without geometry.

**Procedure**

1. Import/query directory and boundaries independently.

**Observable pass assertions**

- Code/office/feature counts are separately reported and missing geometry is explicit.
- Point offices are not converted into invented authoritative polygons.

**Planned evidence**

- `Planned: evidence/P16/P16-T003/manifest.json`
- `Planned: evidence/P16/P16-T003/country-directory-shapes.json`

<a id="p16-t004"></a>
### P16-T004 — Unknown country and unsupported coverage are distinct

**Status:** planned / not run. **Category:** negative. **Stable milestone:** P16. **Work:** P16-W01, P16-W02. **Coverage:** R02, R26, U03.

**Preconditions**

- Known unsupported country and unknown identifier fixtures exist.

**Procedure**

1. Query capabilities/PIN/search/route for each and for admitted fixture country.

**Observable pass assertions**

- Unknown identifier, known unavailable dataset and out-of-coverage states are explicit.
- Adding code/config alone does not advertise real country coverage.

**Planned evidence**

- `Planned: evidence/P16/P16-T004/manifest.json`
- `Planned: evidence/P16/P16-T004/country-capability-states.json`

<a id="p16-t005"></a>
### P16-T005 — Antimeridian polygon and path normalisation

**Status:** planned / not run. **Category:** boundary. **Stable milestone:** P16. **Work:** P16-W02. **Coverage:** R02, R13, R26, U03, U04, U48.

**Preconditions**

- Synthetic country/area/path crosses +180/-180 with independent expected topology.

**Procedure**

1. Store, query, tile, measure and export crossing shapes/path.

**Observable pass assertions**

- Geometry remains local crossing rather than almost-worldwide span; no duplicate fragments or false adjacency.
- Canonical metric results and display wrapping obey documented precision/normalisation.

**Planned evidence**

- `Planned: evidence/P16/P16-T005/manifest.json`
- `Planned: evidence/P16/P16-T005/antimeridian-fixtures.geojson`

<a id="p16-t006"></a>
### P16-T006 — High latitude and Web Mercator polar limit

**Status:** planned / not run. **Category:** boundary. **Stable milestone:** P16. **Work:** P16-W02. **Coverage:** R04, R26, R34, U03, U04, U11.

**Preconditions**

- High-latitude/polar points inside canonical coverage and rendering limits exist.

**Procedure**

1. Query canonical geometry, tiles and view links near/above supported Mercator latitude.

**Observable pass assertions**

- Canonical coverage is not silently deleted to match display limits.
- Renderer clamps/rejects/falls back explicitly at documented display boundary without NaN tiles or false spatial results.

**Planned evidence**

- `Planned: evidence/P16/P16-T006/manifest.json`
- `Planned: evidence/P16/P16-T006/polar-mercator-tests.json`

<a id="p16-t007"></a>
### P16-T007 — Multiple languages scripts and units retain canonical data

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P16. **Work:** P16-W02. **Coverage:** R26, R30, U03, U04.

**Preconditions**

- Second-country records contain RTL/non-Latin names and unit preferences.

**Procedure**

1. Search/render/edit/export and measure canonical shapes under each locale/unit.

**Observable pass assertions**

- Labels/fonts/direction work for declared supported scripts and fallback is explicit.
- Canonical metres/square-metres/seconds remain stable; display preferences do not alter stored geometry or road limits.

**Planned evidence**

- `Planned: evidence/P16/P16-T007/manifest.json`
- `Planned: evidence/P16/P16-T007/country-language-units.json`

<a id="p16-t008"></a>
### P16-T008 — Cross-border route admission follows explicit policy

**Status:** planned / not run. **Category:** security. **Stable milestone:** P16. **Work:** P16-W02. **Coverage:** R02, R16, R26, U03, U32, U48.

**Preconditions**

- Two country coverage sets share a border and contain enabled/disabled crossing edges.

**Procedure**

1. Route domestic, border-point and cross-border pairs with different policies.

**Observable pass assertions**

- Only admitted countries/crossings/profile rules permit traversal and full-path coverage is checked.
- A shared graph or endpoints alone cannot bypass country source/rights/access gates.

**Planned evidence**

- `Planned: evidence/P16/P16-T008/manifest.json`
- `Planned: evidence/P16/P16-T008/cross-border-route-policy.json`

<a id="p16-t009"></a>
### P16-T009 — Country timezone departure semantics

**Status:** planned / not run. **Category:** boundary. **Stable milestone:** P16. **Work:** P16-W02. **Coverage:** R16, R26, R37, U03, U32, U39.

**Preconditions**

- Fixture route crosses timezone boundary and a timed restriction with explicit offset.

**Procedure**

1. Calculate equivalent instant requests and ambiguous local-time cases.

**Observable pass assertions**

- Equivalent instants choose consistent legal policy; output preserves time interpretation.
- No host timezone/India-only offset assumption; unsupported ambiguity is rejected.

**Planned evidence**

- `Planned: evidence/P16/P16-T009/manifest.json`
- `Planned: evidence/P16/P16-T009/country-timezone-tests.json`

<a id="p16-t010"></a>
### P16-T010 — New-country missing source rights blocks real activation

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P16. **Work:** P16-W04. **Coverage:** R03, R26, U03, U48.

**Preconditions**

- Synthetic contract proof passes but real country rights/originals/quality are absent.

**Procedure**

1. Attempt real-country admission and inspect capability state.

**Observable pass assertions**

- Country remains future/unavailable with explicit source/permission gates.
- Synthetic proof is labelled as contract evidence only, not real deployment coverage.

**Planned evidence**

- `Planned: evidence/P16/P16-T010/manifest.json`
- `Planned: evidence/P16/P16-T010/country-rights-gate.json`

<a id="p16-t011"></a>
### P16-T011 — Country import failure isolates active India

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P16. **Work:** P16-W03. **Coverage:** R03, R24, R26, R32, U02, U03, U48.

**Preconditions**

- India active release and isolated second-country candidate job exist.

**Procedure**

1. Fail new-country parse/build/disk at each checkpoint.

**Observable pass assertions**

- India manifest/services/user state remain unchanged.
- Failed country job is quarantined/resumable in its own namespace and does not erase another country.

**Planned evidence**

- `Planned: evidence/P16/P16-T011/manifest.json`
- `Planned: evidence/P16/P16-T011/country-isolation-drill.json`

<a id="p16-t012"></a>
### P16-T012 — Country release activation and rollback are scoped

**Status:** planned / not run. **Category:** concurrency. **Stable milestone:** P16. **Work:** P16-W03. **Coverage:** R24, R26, R32, U03, U48.

**Preconditions**

- Separate country manifests and shared global catalogue have version checks.

**Procedure**

1. Activate/revert second country while India updates concurrently.

**Observable pass assertions**

- Versioned operations avoid lost updates and only target intended compatible country set.
- Rollback preserves India/user content and identifies old-session asset retention.

**Planned evidence**

- `Planned: evidence/P16/P16-T012/manifest.json`
- `Planned: evidence/P16/P16-T012/country-release-race.json`

<a id="p16-t013"></a>
### P16-T013 — Graph format and cross-country binding compatibility

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P16. **Work:** P16-W03. **Coverage:** R18, R26, R32, U03, U37, U48.

**Preconditions**

- Country graphs use declared engine/format/profile versions and metadata references.

**Procedure**

1. Attempt unsupported format pairing; then activate compatible new country with pinned route/match chain.

**Observable pass assertions**

- Incompatible graphs/bindings fail gate; each request declares exact graph country/release context.
- Bare edge identifier collision across countries cannot transfer records.

**Planned evidence**

- `Planned: evidence/P16/P16-T013/manifest.json`
- `Planned: evidence/P16/P16-T013/country-graph-compatibility.json`

<a id="p16-t014"></a>
### P16-T014 — Country quotas and capacity budgets prevent national noisy neighbour

**Status:** planned / not run. **Category:** performance. **Stable milestone:** P16. **Work:** P16-W03. **Coverage:** R22, R26, U03, U44, U48.

**Preconditions**

- Per-country build/storage/query budgets and India baseline are frozen.

**Procedure**

1. Saturate new-country candidate ingestion and queries during India traffic.

**Observable pass assertions**

- Country budget/429 isolation holds within adopted envelope and India correctness/capacity remains protected.
- Planet-scale cost is measured/planned separately, never extrapolated from bbox change alone.

**Planned evidence**

- `Planned: evidence/P16/P16-T014/manifest.json`
- `Planned: evidence/P16/P16-T014/country-resource-isolation.json`

<a id="p16-t015"></a>
### P16-T015 — Country-specific private ACL and export privacy

**Status:** planned / not run. **Category:** security. **Stable milestone:** P16. **Work:** P16-W03. **Coverage:** R14, R26, U03, U29, U30, U49.

**Preconditions**

- Editor grants apply to one organisation/country resource set.

**Procedure**

1. Attempt cross-country ID/cursor/template/import/export reuse as another editor.

**Observable pass assertions**

- Resource grants stay authoritative regardless country namespace.
- No private search/export/history data is leaked by assuming all editors can access every country.

**Planned evidence**

- `Planned: evidence/P16/P16-T015/manifest.json`
- `Planned: evidence/P16/P16-T015/country-authz-tests.json`

<a id="p16-t016"></a>
### P16-T016 — Administrative code rename and postal ambiguity

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P16. **Work:** P16-W01, P16-W04. **Coverage:** R03, R06, R26, U03, U09, U48.

**Preconditions**

- Country fixture contains same admin names, code renames and historical postal changes.

**Procedure**

1. Filter/search old/new identifiers and compare released source provenance.

**Observable pass assertions**

- Stable code/release references distinguish entities despite duplicate names.
- Rename/history mapping is explicit and cannot silently reassign geometry/metadata.

**Planned evidence**

- `Planned: evidence/P16/P16-T016/manifest.json`
- `Planned: evidence/P16/P16-T016/country-admin-history.json`

<a id="p16-t017"></a>
### P16-T017 — Regional source freshness and political display policy

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P16. **Work:** P16-W04. **Coverage:** R02, R03, R26, U03, U48.

**Preconditions**

- Sources have different update cadences/terms and separate political/product coverage masks.

**Procedure**

1. Draft real-country source/cadence acceptance and evaluate stale/incomplete strata.

**Observable pass assertions**

- Admission specifies authoritative products, rights, update/quality thresholds and geographic limitations.
- One global bbox or source-age timestamp cannot imply every country is equally current/accurate.

**Planned evidence**

- `Planned: evidence/P16/P16-T017/manifest.json`
- `Planned: evidence/P16/P16-T017/country-source-policy.json`

<a id="p16-t018"></a>
### P16-T018 — Planetary capacity plan uses measured component growth

**Status:** planned / not run. **Category:** performance. **Stable milestone:** P16. **Work:** P16-W04. **Coverage:** R22, R26, U03, U44, U48.

**Preconditions**

- Regional build sizes/timing/index amplification/route latency and retained-release cost are measured.

**Procedure**

1. Model multiple-country and planet cases with storage/RAM/scratch/replication/egress estimates and uncertainty.

**Observable pass assertions**

- Plan includes graph partitioning/cross-border strategy, capacity test milestones and realistic unknowns.
- No planet readiness claim is made before real source rights/build/load/recovery proof.

**Planned evidence**

- `Planned: evidence/P16/P16-T018/manifest.json`
- `Planned: evidence/P16/P16-T018/planetary-capacity-plan.json`

## Participating procedures owned elsewhere


## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.
