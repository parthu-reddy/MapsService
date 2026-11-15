# OG15 — Detailed validation

**Execution status:** P11-W01/W02/W03 inactive synthetic engineering/API, W04 English fixture and W05 public maps UI slices verified. Individually marked original scenarios have their recorded scoped passes, including P11-T007; every unmarked original and full source/product/unit acceptance remains pending.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P11-W01 | No public Nominatim production dependency; import/update/recovery recorded | In progress: eight native inventories / five Go race methods verify the inactive synthetic maps slice; full source/product acceptance open |
| P11-W02 | Deterministic exact parsing; ACL/source/coverage checks; owned indexed POI results bounded and paginated | Inactive public maps candidate verified: eight native / 30 HTTPS, six current database inventories, frozen-source full CI/lifecycle/packaging. Full private/product/source/scenario acceptance open |
| P11-W03 | No unsupported geography admitted; reverse result does not claim exact verified address | Inactive maps/API slice verified: twelve native inventories / 43 HTTPS observations; private-copy full CI (103 Go race methods), eight lifecycle and five packaging checks. Full product/source/corpus/rendered/original acceptance open |
| P11-W04 | Agreed recall/MRR targets pass by geography and language, not only aggregate | English-only fixture engineering verified; 38 self-authored queries / 76 HTTPS measurements plus all 12 prerequisite native inventories. Actual-source and >=1,000 independent judgments remain open; other language work parked |
| P11-W05 | Core submit search/forward/reverse and PIN/name suggestions pass; no advanced prefix claim without suitable local index/corpus | Inactive English maps UI verified: 80 search and 80 directions cells; 270 affected map/postal/foundation cells, native/API inventories and current shared checks pass. Full original/source/private/device/product acceptance remains open |

## Verified W05 maps UI inventory — 21 October 2026

[Canonical proof](../../../evidence/P11/P11-W05/manifest.json) binds the actual
Nominatim/PostGIS/Valhalla fixture composition, frozen source/binary hashes and
pinned five-project root/subpath browser matrices. Eight search procedures cover
same-name second-result selection into real routing; stale success/failure/edit
fences; owned HTTP cancellation and recovery; exact PIN/coordinate states;
reverse/category/manual location; missing/stale/malformed details; outage/empty/
hostile/UTF-8/keyboard recovery; and picking/clear/share-safe reload. Source detail
and uncertainty remain visible, and pixel checks verify the selected marker after
style/retry reconstruction. No source identity is inferred from display tiles.

All 430 browser cells pass with zero skips/flaky/unexpected cases. Fifteen native
search inventories, 44 prerequisite and 76 corpus HTTPS observations, 90 routing
legality cases and three native directions inventories pass. Four search model
methods join ten existing map/directions methods; typecheck, current CI (112
active Go race methods), database, eight lifecycle and five packaging inventories
pass. The four additionally collected historical Go snapshot methods are counted
separately in the CI inventory receipt. First failures and selective retries remain
retained; none are relabelled as a functional pass.

The original raw runs are immutable. Reviewed proof copies omit only incidental
mutable Finder metadata, retaining recorded hashes, observed bytes and all
functional artifacts. W04's historical native-source artifact is bound to its
already retained exact snapshot. These are metadata repairs, with no new historical
native acceptance. Desktop/iOS-emulated visual inspection is bounded; Android's
full-page capture repeats sections with unconfirmed cause. Its screenshot is
retained without claiming clean Android/physical-device visual acceptance.

The corpus is self-authored, sources are synthetic and product endpoints remain
unmounted by default. Source/India/independent relevance, private integration,
original scenarios, actual devices and production gates remain open. Further
languages and source/corpus follow-up stay parked; identity integration is deferred.

## Verified English W04 maps/API inventory — 21 October 2026

Direct user amendment: English only; park further language work and stop after
this item. `python3 scripts/searchquality/probe.py` owns a separate native runner
and re-executes all twelve prerequisite inventories, plus native/English corpus
capture and source/coverage/outage/cancellation checks. The 38 frozen queries
are self-authored engineering fixtures: 12 development and 26 acceptance queries
in two synthetic geographies. All 44 prerequisite and 76 corpus HTTPS observations
are schema checked. No rendered journey or independent judgment is claimed.

| Metric (fixture acceptance split) | Native baseline | English candidate | Target |
|---|---|---|---|
| Exact PIN/coordinate accuracy | 1.00 | 1.00 | 1.00 |
| MRR@5 | 0.5833 | 1.00 | >=0.85 |
| Relevant-set recall@5 | 0.5833 | 1.00 | >=0.95 |
| One-edit typo recall@5 | 0.00 | 1.00 | >=0.80 |
| Negative-control accuracy | 1.00 | 1.00 | 1.00 (fixture gate) |

Both individual English geography strata and the separate development split
pass the declared fixture gates. The aggregate does not substitute for either
stratum. Unknown queries are excluded from relevance denominators. Independent
oracles verify rank-six cutoff, partial relevant-set recall, missing strata,
weak geography, source/corpus drift, duplicate queries/results, malformed typo
labels, canonical dispatch and operational failure handling. Missing real sources
and independent judgments leave full W04/T008/T010 acceptance open.

[Canonical English proof](../../../evidence/P11/P11-W04/manifest.json) retains
commands, source snapshots, hashes and failed runs. See
[implementation](implementation.md) for failures/regressions and the
[parked future corpus dependency](HumanResponsibility/human-responsibility.md).
No new whole-unit lessons file is due; W05 and original scenario/product gates
remain unfinished. This chat starts no next work package.

## Verified W03 maps/API inventory — 20 October 2026

Reusable command: `python3 scripts/discoverypolicy/probe.py`.
[Canonical proof](../../../evidence/P11/P11-W03/manifest.json) records all twelve
native inventories, 43 schema-checked HTTPS observations and current scoped
private-copy regressions. The eight W02 native inventories remain exercised.

| Additional inventory | Observed result |
|---|---|
| Language fallback and identity | Kannada/Hindi/English and parent-tag/fallback/unnamed cases preserve source IDs, names, addresses and canonical geometry; malformed/duplicate/oversized preference lists fail |
| Full coverage | Holes/gaps reject crossing lines and polygon interiors; inclusive edges/corners and adjacent supported-region unions pass; outside nearby/bbox queries fail |
| Reverse coverage and uncertainty | A real native candidate outside a covered input is excluded; forward/reverse pages explicitly retain unassessed confidence, unverified address and unresolved ambiguity |
| Metric/cursor context | Independent GeographicLib oracles at two latitudes agree within 1 mm, +/-1 cm radius membership passes and changing normalized language preference invalidates pagination |

Native/application log privacy, read-only runtime, limits, cancellation and
source/index/snapshot identity remain covered by the reused W02 inventory.
The political row mutation is post-freeze release-isolation evidence only;
pre-freeze political-source admission remains outside this result. The owner
implementation retains the initial coverage-order failure, unexplained seal
failure, raw evidence-label correction, original 0.8-second supervisor flake,
selective retry and overlapping-fixture preservation failures. The final serial
CI/lifecycle/packaging run passes without relaxing assertions.

No original P11 scenario is marked passed: admitted sources, independent reviewed
corpus, rendered labels/selection, private ACL and product composition remain
pending. No full workspace, actual India or production pass follows.

## Verified W01 engineering inventory — 20 October 2026

Reusable command: `python3 scripts/searchindex/probe.py`.
[Canonical scoped proof](../../../evidence/P11/P11-W01/manifest.json),
[passing native run](../../../evidence/P11/index-runs/20261020T133550.742465Z/report.json)
and [current scoped CI](../../../evidence/P03/ci-runs/20261020T132948.606795Z/report.json)
retain the actual input/engine/binary/config/dump hashes and assertions.

| Inventory | Actual result |
|---|---|
| Frozen source/config preparation and no-clobber | Two byte-identical plans; changed source gets a distinct release; occupied output is rejected |
| Native import, freeze, forward/reverse and dump | Five nodes/one way import into actual Nominatim; two source-backed canaries pass both directions; native snapshot is sealed |
| Query role, stale and wrong database context | Native mutation attempts are denied; stale release and changed database marker fail explicitly |
| Snapshot scratch ENOSPC | Real `pg_dump` exhausts only the candidate's 64 KiB tmpfs; partial output stays unsealed and last-good queries continue |
| Update and fresh-QA retry | Matching marker is reconciled, native QA reruns and the second release is sealed without changing the first |
| Actual dump restore | Fresh PostgreSQL cluster serves identical source/index/snapshot provenance with a new system identifier |
| Restart and native dependency outage | Container restart preserves its cluster/index; observed DB stop gives typed unavailable; DB restart recovers actual native canaries |
| Snapshot corruption and restoration | Changed dump bytes fail readiness; restoring original bytes recovers it |

All five ordinary Go race methods and full local CI (84 ordinary Go methods,
integration compilation, vet, HTTP contracts, locked modules and web build) pass.
There is no changed browser journey. Original P11-T001 needs admitted sources;
T022 additionally needs independent product coordinate/PIN/routing behavior;
T023's checkpointed mid-import interruption remains open; T025 needs actual
tile/search product release selection. Those full scenario statuses remain
planned. The stopped-worker SIGSTOP injection did not produce its intended
fault and is retained as failed harness evidence; successful outage proof uses
the directly observed native database stop/start. See implementation.md for all
first failures and explicit limits.

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P11-T001](#p11-t001) — Local search release has owned inputs and independent lifecycle | data_quality | P11-W01 |
| [P11-T002](#p11-t002) — Exact coordinate parsing is deterministic | boundary | P11-W02 |
| [P11-T003](#p11-t003) — PIN dispatch preserves leading zeros and known missing geometry | data_quality | P11-W02 |
| [P11-T004](#p11-t004) — Public place and address search selects source-backed result | happy_path | P11-W02, P11-W03, P11-W05 |
| [P11-T005](#p11-t005) — Reverse lookup does not promise verified address | data_quality | P11-W02, P11-W03 |
| [P11-T006](#p11-t006) — Search and reverse coverage apply to result geometry | negative | P11-W03 |
| [P11-T007](#p11-t007) — Boundary ambiguity in area and address lookup | boundary | P11-W02, P11-W03 |
| [P11-T008](#p11-t008) — Multilingual corpus quality is stratified | data_quality | P11-W03, P11-W04 |
| [P11-T009](#p11-t009) — Language preference fallback retains identity | compatibility | P11-W03 |
| [P11-T010](#p11-t010) — Typos and same-name ambiguity avoid silent certainty | data_quality | P11-W03, P11-W04 |
| [P11-T011](#p11-t011) — Private content search applies actor resource grants | security | P11-W02 |
| [P11-T012](#p11-t012) — Malformed and hostile search text stays bounded | security | P11-W02 |
| [P11-T013](#p11-t013) — Location and query privacy in logs and links | security | P11-W02, P11-W05 |
| [P11-T014](#p11-t014) — POI category and area limits are enforced | boundary | P11-W02 |
| [P11-T015](#p11-t015) — POI cursor pagination is stable and duplicate-free | concurrency | P11-W02 |
| [P11-T016](#p11-t016) — Stable public feature details tolerate missing fields | compatibility | P11-W02 |
| [P11-T017](#p11-t017) — Click detail and discovery use owned POI inventory | data_quality | P11-W02, P11-W05 |
| [P11-T018](#p11-t018) — Nearby POI metric radius uses real units | boundary | P11-W02, P11-W03 |
| [P11-T019](#p11-t019) — Search result cancellation and stale response race | concurrency | P11-W05 |
| [P11-T020](#p11-t020) — Selected result preserves route endpoint identity | happy_path | P11-W05 |
| [P11-T021](#p11-t021) — Advanced autocomplete remains independently gated | negative | P11-W04, P11-W05 |
| [P11-T022](#p11-t022) — Geocoder outage degrades truthfully | recovery | P11-W01, P11-W05 |
| [P11-T023](#p11-t023) — Index build interruption preserves serving release | recovery | P11-W01 |
| [P11-T024](#p11-t024) — Concurrent search quotas preserve bounded resources | performance | P11-W02, P11-W05 |
| [P11-T025](#p11-t025) — Search release skew and stale feature selection | compatibility | P11-W01, P11-W02, P11-W05 |
| [P11-T026](#p11-t026) — Denied location permission does not block manual discovery | compatibility | P11-W05 |

## Reproducible procedures

<a id="p11-t001"></a>
### P11-T001 — Local search release has owned inputs and independent lifecycle

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T001/manifest.json). **Category:** data_quality. **Stable milestone:** P11. **Work:** P11-W01. **Coverage:** R03, R28, R32, U01, U46.

**Preconditions**

- Admitted OSM/search source with checksum and last-good index release exist.

**Procedure**

1. Import candidate index; inspect capabilities, query provenance and service egress.

**Observable pass assertions**

- Search response identifies owned index/source release and real coverage.
- No production dependency calls public Nominatim; index import failure cannot mutate last-good release.

**Planned evidence**

- `Planned: evidence/P11/P11-T001/manifest.json`
- `Planned: evidence/P11/P11-T001/search-release-manifest.json`

<a id="p11-t002"></a>
### P11-T002 — Exact coordinate parsing is deterministic

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T002/manifest.json). **Category:** boundary. **Stable milestone:** P11. **Work:** P11-W02. **Coverage:** R02, R28, R34, U04, U22, U34.

**Preconditions**

- Accepted coordinate grammars and longitude/latitude order are documented.

**Procedure**

1. Search asymmetric coordinates, signs, spaces and boundary numeric values; submit ambiguous/swapped/out-of-range values.

**Observable pass assertions**

- Valid exact coordinates resolve with 100% exact grammar interpretation.
- Ambiguous/invalid input receives explicit diagnostic rather than an assumed swapped coordinate.

**Planned evidence**

- `Planned: evidence/P11/P11-T002/manifest.json`
- `Planned: evidence/P11/P11-T002/coordinate-parser-corpus.json`

<a id="p11-t003"></a>
### P11-T003 — PIN dispatch preserves leading zeros and known missing geometry

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T003/manifest.json). **Category:** data_quality. **Stable milestone:** P11. **Work:** P11-W02. **Coverage:** R07, R28, U14, U15, U22.

**Preconditions**

- Directory has known code with geometry, code without geometry and absent code.

**Procedure**

1. Search all three plus whitespace/invalid Indian-format inputs.

**Observable pass assertions**

- Exact PIN is treated as text; known/no-geometry and unknown states differ.
- Search never fabricates a postal polygon from nearest office or generic geocoder results.

**Planned evidence**

- `Planned: evidence/P11/P11-T003/manifest.json`
- `Planned: evidence/P11/P11-T003/pin-search-states.json`

<a id="p11-t004"></a>
### P11-T004 — Public place and address search selects source-backed result

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T004/manifest.json). **Category:** happy_path. **Stable milestone:** P11. **Work:** P11-W02, P11-W03, P11-W05. **Coverage:** R28, U34.

**Preconditions**

- Reviewed places/addresses exist in admitted local index.

**Procedure**

1. Submit exact and partial structured addresses; choose one result.

**Observable pass assertions**

- Result has stable identity, source/date, display label and bounded location/extent.
- Selection centres the map on the selected record rather than an unrelated top result.

**Planned evidence**

- `Planned: evidence/P11/P11-T004/manifest.json`
- `Planned: evidence/P11/P11-T004/forward-search-results.json`

<a id="p11-t005"></a>
### P11-T005 — Reverse lookup does not promise verified address

**Status:** passed within the complete declared local procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T005/manifest.json). **Category:** data_quality. **Stable milestone:** P11. **Work:** P11-W02, P11-W03. **Coverage:** R28, R34, U22, U34.

**Preconditions**

- Point near address, rural unaddressed point and water point have reviewed source truth.

**Procedure**

1. Reverse-geocode all points at supported detail levels.

**Observable pass assertions**

- Result shows actual nearest/containing source semantics and confidence/provenance.
- Unknown address components stay absent; no exact verified delivery address is invented.

**Planned evidence**

- `Planned: evidence/P11/P11-T005/manifest.json`
- `Planned: evidence/P11/P11-T005/reverse-geocoding-corpus.json`

<a id="p11-t006"></a>
### P11-T006 — Search and reverse coverage apply to result geometry

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T006/manifest.json). **Category:** negative. **Stable milestone:** P11. **Work:** P11-W03. **Coverage:** R02, R28, U02, U22.

**Preconditions**

- Query inside admitted region can return nearest result outside it.

**Procedure**

1. Test outside queries and border queries with out-of-coverage candidates.

**Observable pass assertions**

- Unsupported input/candidates are excluded or explicitly labelled under coverage contract.
- Returned result is not admitted solely because input point was covered.

**Planned evidence**

- `Planned: evidence/P11/P11-T006/manifest.json`
- `Planned: evidence/P11/P11-T006/search-coverage-results.json`

<a id="p11-t007"></a>
### P11-T007 — Boundary ambiguity in area and address lookup

**Status:** passed within the complete declared synthetic local Java-backed Chromium procedure; [reviewed evidence](../../../evidence/P11/P11-T007/manifest.json). **Category:** boundary. **Stable milestone:** P11. **Work:** P11-W02, P11-W03. **Coverage:** R07, R12, R28, U22, U27.

**Preconditions**

- Point lies exactly on two postal/custom boundaries with different labels.

**Procedure**

1. Search/reverse/click that point as allowed actors.

**Observable pass assertions**

- Response exposes all permitted boundary matches or declared ambiguity.
- No arbitrary first row is presented as the unique authoritative address.

**Planned evidence**

- `Planned: evidence/P11/P11-T007/manifest.json`
- `Planned: evidence/P11/P11-T007/boundary-ambiguity.json`

<a id="p11-t008"></a>
### P11-T008 — Multilingual corpus quality is stratified

**Status:** planned / not run. **Category:** data_quality. **Stable milestone:** P11. **Work:** P11-W03, P11-W04. **Coverage:** R28, R30, U02.

**Preconditions**

- At least 1,000 independently judged queries span supported languages/geographies and include typo variants.

**Procedure**

1. Compute exact PIN/coordinate accuracy, MRR@5, top-five recall and one-edit typo recall by stratum.

**Observable pass assertions**

- Adopted targets remain visible; proposed targets are 100%, 0.85, 0.95 and 0.80 respectively.
- Weak/missing strata remain failed/blocked; aggregate success cannot conceal an unsupported language/geography.

**Planned evidence**

- `Planned: evidence/P11/P11-T008/manifest.json`
- `Planned: evidence/P11/P11-T008/search-quality-by-stratum.json`

<a id="p11-t009"></a>
### P11-T009 — Language preference fallback retains identity

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P11. **Work:** P11-W03. **Coverage:** R28, R30, U06.

**Preconditions**

- Features have local-language, alternate and missing names; supported glyphs exist.

**Procedure**

1. Query/render with each language preference and absent translation.

**Observable pass assertions**

- Stable feature identity/geometry is unchanged; documented fallback labels render safely.
- Missing name does not create duplicate features or blank inaccessible actions.

**Planned evidence**

- `Planned: evidence/P11/P11-T009/manifest.json`
- `Planned: evidence/P11/P11-T009/language-preference-results.json`

<a id="p11-t010"></a>
### P11-T010 — Typos and same-name ambiguity avoid silent certainty

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T010/manifest.json). **Category:** data_quality. **Stable milestone:** P11. **Work:** P11-W03, P11-W04. **Coverage:** R28, U34.

**Preconditions**

- Corpus includes same-name localities in different states and one-edit misspellings.

**Procedure**

1. Search with/without bounded location/state bias.

**Observable pass assertions**

- Candidates retain state/source context and relevance ordering follows frozen policy.
- A bias is not an admission permission and uncertain result is not auto-selected as certain.

**Planned evidence**

- `Planned: evidence/P11/P11-T010/manifest.json`
- `Planned: evidence/P11/P11-T010/ambiguous-name-results.json`

<a id="p11-t011"></a>
### P11-T011 — Private content search applies actor resource grants

**Status:** passed in the owned local fixture. [Original procedure evidence](../../../evidence/P11/P11-T011/manifest.json). **Category:** security. **Stable milestone:** P11. **Work:** P11-W02. **Coverage:** R14, R20, R28, U28, U29, U30, U49, U50.

**Preconditions**

- Private areas/saved routes/road notes owned by editor A and shared/revoked records exist.

**Procedure**

1. Search names, custom fields and direct IDs as anonymous, viewer, editors A/B and revoked user.

**Observable pass assertions**

- Only explicitly searchable authorised projections return; private names/snippets/counts are not leaked.
- Read/search cache keys cannot transfer A results to B/public.

**Planned evidence**

- `Planned: evidence/P11/P11-T011/manifest.json`
- `Planned: evidence/P11/P11-T011/search-authz-matrix.json`

<a id="p11-t012"></a>
### P11-T012 — Malformed and hostile search text stays bounded

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T012/manifest.json). **Category:** security. **Stable milestone:** P11. **Work:** P11-W02. **Coverage:** R23, R28, U46.

**Preconditions**

- Length/Unicode/tokenisation limits and SQL query parameterisation are configured.

**Procedure**

1. Submit injection strings, wildcard explosions, null bytes, long Unicode text and HTML.

**Observable pass assertions**

- Input is safely rejected or queried as bounded data; no SQL/script execution or stack trace occurs.
- Valid queries remain serviceable and logs do not retain sensitive raw text by default.

**Planned evidence**

- `Planned: evidence/P11/P11-T012/manifest.json`
- `Planned: evidence/P11/P11-T012/hostile-query-results.json`

<a id="p11-t013"></a>
### P11-T013 — Location and query privacy in logs and links

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T013/manifest.json). **Category:** security. **Stable milestone:** P11. **Work:** P11-W02, P11-W05. **Coverage:** R24, R28, R34, U22, U34.

**Preconditions**

- Location/query telemetry and retention policies are frozen.

**Procedure**

1. Perform address/reverse/private-content searches; inspect logs, analytics, errors and shared view links.

**Observable pass assertions**

- Ordinary telemetry lacks raw private address/location/query payloads and tokens.
- View links carry only approved public view state and do not embed private records or search history.

**Planned evidence**

- `Planned: evidence/P11/P11-T013/manifest.json`
- `Planned: evidence/P11/P11-T013/search-privacy-report.json`

<a id="p11-t014"></a>
### P11-T014 — POI category and area limits are enforced

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T014/manifest.json). **Category:** boundary. **Stable milestone:** P11. **Work:** P11-W02. **Coverage:** R22, R35, U08.

**Preconditions**

- Owned POI fixture has categories, dense and sparse regions; radius/bbox/count limits are frozen.

**Procedure**

1. Query valid, unknown and malformed categories; at/over-limit radius/bbox/count.

**Observable pass assertions**

- Supported category query returns only matching owned records within declared geometry.
- Over-limit/invalid requests fail before unbounded scanning and no hidden arbitrary result cap is claimed exhaustive.

**Planned evidence**

- `Planned: evidence/P11/P11-T014/manifest.json`
- `Planned: evidence/P11/P11-T014/poi-query-limits.json`

<a id="p11-t015"></a>
### P11-T015 — POI cursor pagination is stable and duplicate-free

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T015/manifest.json). **Category:** concurrency. **Stable milestone:** P11. **Work:** P11-W02. **Coverage:** R35, U06.

**Preconditions**

- More POIs than page size exist; release-scoped cursor policy is defined.

**Procedure**

1. Fetch all pages while candidate index changes; replay/tamper with cursor.

**Observable pass assertions**

- Pinned-release pages have no duplicate/missing records under frozen ordering.
- Stale/tampered cursor is rejected or explicitly restarted; it does not mix incompatible releases.

**Planned evidence**

- `Planned: evidence/P11/P11-T015/manifest.json`
- `Planned: evidence/P11/P11-T015/poi-pagination.json`

<a id="p11-t016"></a>
### P11-T016 — Stable public feature details tolerate missing fields

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T016/manifest.json). **Category:** compatibility. **Stable milestone:** P11. **Work:** P11-W02. **Coverage:** R03, R35, U06.

**Preconditions**

- OSM node/way/relation IDs overlap numerically; missing optional names/addresses exist.

**Procedure**

1. Fetch detail by source/type/id; request unknown/reti red ID and unsupported properties.

**Observable pass assertions**

- Typed stable identities do not collide and source/release/date is shown.
- Missing optional fields remain unknown; absent feature returns documented not-found without private/internal data.

**Planned evidence**

- `Planned: evidence/P11/P11-T016/manifest.json`
- `Planned: evidence/P11/P11-T016/feature-detail-contract.json`

<a id="p11-t017"></a>
### P11-T017 — Click detail and discovery use owned POI inventory

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T017/manifest.json). **Category:** data_quality. **Stable milestone:** P11. **Work:** P11-W02, P11-W05. **Coverage:** R28, R35, U06.

**Preconditions**

- Tile-rendered POI and canonical detail/discovery records are independently cross-referenced.

**Procedure**

1. Click tile feature, fetch detail and locate it via bounded category discovery.

**Observable pass assertions**

- Feature ID/source/type/release and geometry refer to the same source object.
- Geocoder suggestions are not represented as an exhaustive category inventory.

**Planned evidence**

- `Planned: evidence/P11/P11-T017/manifest.json`
- `Planned: evidence/P11/P11-T017/tile-poi-detail-link.json`

<a id="p11-t018"></a>
### P11-T018 — Nearby POI metric radius uses real units

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T018/manifest.json). **Category:** boundary. **Stable milestone:** P11. **Work:** P11-W02, P11-W03. **Coverage:** R02, R35, U04, U06.

**Preconditions**

- Independent geodesic-distance fixtures exist at two Indian latitudes.

**Procedure**

1. Query just inside/on/outside the adopted metre radius and edge of coverage.

**Observable pass assertions**

- Results obey explicit radius boundary policy and metric distance tolerance.
- Degree distances or Web Mercator distortion are not silently treated as precise metres.

**Planned evidence**

- `Planned: evidence/P11/P11-T018/manifest.json`
- `Planned: evidence/P11/P11-T018/poi-radius-fixtures.json`

<a id="p11-t019"></a>
### P11-T019 — Search result cancellation and stale response race

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T019/manifest.json). **Category:** concurrency. **Stable milestone:** P11. **Work:** P11-W05. **Coverage:** R28, R34, U34.

**Preconditions**

- Responses A/B can be delayed independently.

**Procedure**

1. Type/submit A, submit B, cancel A and release A after B.

**Observable pass assertions**

- Displayed results/selected route endpoint remain B; old result does not hijack map.
- Cancelled work respects backend deadline and no unbounded geocoder queue remains.

**Planned evidence**

- `Planned: evidence/P11/P11-T019/manifest.json`
- `Planned: evidence/P11/P11-T019/search-response-race.json`

<a id="p11-t020"></a>
### P11-T020 — Selected result preserves route endpoint identity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T020/manifest.json). **Category:** happy_path. **Stable milestone:** P11. **Work:** P11-W05. **Coverage:** R16, R28, U33, U34.

**Preconditions**

- Two search results have similar names but distinct canonical locations.

**Procedure**

1. Select second as origin; choose destination and calculate route; reload share-safe view.

**Observable pass assertions**

- Requested endpoint coordinates/label match selected second result and snap is separately visible.
- No current top suggestion silently replaces chosen endpoint.

**Planned evidence**

- `Planned: evidence/P11/P11-T020/manifest.json`
- `Planned: evidence/P11/P11-T020/search-to-route-e2e.json`

<a id="p11-t021"></a>
### P11-T021 — Advanced autocomplete remains independently gated

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T021/manifest.json). **Category:** negative. **Stable milestone:** P11. **Work:** P11-W04, P11-W05. **Coverage:** R28, U34.

**Preconditions**

- Core submit search works but no suitable tested prefix index is admitted.

**Procedure**

1. Inspect capabilities/UI and issue prefix/autocomplete requests.

**Observable pass assertions**

- Core forward/reverse/PIN/name selection remains usable.
- Advanced prefix capability stays disabled/unavailable until its own index/corpus/limits pass, rather than proxying a public service.

**Planned evidence**

- `Planned: evidence/P11/P11-T021/manifest.json`
- `Planned: evidence/P11/P11-T021/autocomplete-capability-gate.json`

<a id="p11-t022"></a>
### P11-T022 — Geocoder outage degrades truthfully

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T022/manifest.json). **Category:** recovery. **Stable milestone:** P11. **Work:** P11-W01, P11-W05. **Coverage:** R23, R24, R28, U01, U46.

**Preconditions**

- Independent PIN/coordinate and routing services are healthy; local geocoder can fail.

**Procedure**

1. Stop geocoder; search/reverse; use direct coordinate/PIN route endpoint; restore index.

**Observable pass assertions**

- Dependency failure is typed unavailable, not empty/no-match.
- Independent coordinate/PIN functions continue; readiness recovers only after index probe succeeds.

**Planned evidence**

- `Planned: evidence/P11/P11-T022/manifest.json`
- `Planned: evidence/P11/P11-T022/search-outage-timeline.json`

<a id="p11-t023"></a>
### P11-T023 — Index build interruption preserves serving release

**Status:** passed within the complete declared local procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T023/manifest.json). **Category:** recovery. **Stable milestone:** P11. **Work:** P11-W01. **Coverage:** R03, R24, R28, R32, U46, U48.

**Preconditions**

- Last-good index serves; candidate import has checkpoints and bounded staging.

**Procedure**

1. Interrupt candidate import and exhaust candidate scratch disk; resume/retry.

**Observable pass assertions**

- Active index/query provenance remain unchanged and acknowledged user content is untouched.
- Retry cleans only own staging and records new candidate QA before activation.

**Planned evidence**

- `Planned: evidence/P11/P11-T023/manifest.json`
- `Planned: evidence/P11/P11-T023/index-import-recovery.json`

<a id="p11-t024"></a>
### P11-T024 — Concurrent search quotas preserve bounded resources

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T024/manifest.json). **Category:** performance. **Stable milestone:** P11. **Work:** P11-W02, P11-W05. **Coverage:** R22, R28, R35, U44.

**Preconditions**

- Search/reverse/POI budgets, quotas and cancellation limits are frozen on recorded data/hardware.

**Procedure**

1. Run mixed dense/empty/typo/nearby queries; exceed concurrency and large-bbox quota.

**Observable pass assertions**

- Latency/error distributions are reported per query class with 429 distinguished from 5xx.
- Connection/worker/CPU bounds recover after load; one expensive query cannot monopolise shared routing resources.

**Planned evidence**

- `Planned: evidence/P11/P11-T024/manifest.json`
- `Planned: evidence/P11/P11-T024/search-load-histograms.json`

<a id="p11-t025"></a>
### P11-T025 — Search release skew and stale feature selection

**Status:** passed within its complete declared local procedure; [reviewed evidence](../../../evidence/P11/P11-T025/manifest.json). **Category:** compatibility. **Stable milestone:** P11. **Work:** P11-W01, P11-W02, P11-W05. **Coverage:** R28, R32, R35, U06, U48.

**Preconditions**

- Search S1 and tiles T2 have documented allowed skew; feature changed/deleted in new release.

**Procedure**

1. Select S1 result while active set changes; fetch detail and route endpoint.

**Observable pass assertions**

- Result provenance remains visible and resolver handles stale/missing identity explicitly.
- No incompatible geometry/ID silently substituted; allowed skew is documented in release set.

**Planned evidence**

- `Planned: evidence/P11/P11-T025/manifest.json`
- `Planned: evidence/P11/P11-T025/search-release-skew.json`

<a id="p11-t026"></a>
### P11-T026 — Denied location permission does not block manual discovery

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P11/scenarios/P11-T026/manifest.json). **Category:** compatibility. **Stable milestone:** P11. **Work:** P11-W05. **Coverage:** R28, R30, R34, R35, U06, U34.

**Preconditions**

- Browser location consent can be denied, timed out or unavailable.

**Procedure**

1. Invoke nearby search with each failure; enter centre manually and continue.

**Observable pass assertions**

- No location tracking starts without consent and failure message offers manual coordinate/map-centre path.
- Manual search/reverse/POI discovery remains usable via keyboard and mobile controls.

**Planned evidence**

- `Planned: evidence/P11/P11-T026/manifest.json`
- `Planned: evidence/P11/P11-T026/location-search-fallback.json`

## Participating procedures owned elsewhere

- [XC-T015 — Geocoder country hint versus official product coverage](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t015); primary owner `OG31`. Coordinate inputs and evidence; execute once.
- [XC-T022 — Malicious custom data across every representation](../../06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#xc-t022); primary owner `OG29`. Coordinate inputs and evidence; execute once.
- [XC-T026 — Locale change during search editing and style reload](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t026); primary owner `OG31`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.


## W02 public candidate native inventory — 20 October 2026

`python3 scripts/discovery/probe.py` invokes actual Go handlers, PostgreSQL 16 /
PostGIS 3.4 and Nominatim 5.3.2 on digest-pinned native arm64, network-disabled,
capped owned fixtures. [Current native proof](../../../evidence/P11/dispatch-runs/20261020T142850.850673Z/report.json)
passes eight inventories and 30 HTTPS observations against the separate
candidate schema, including five deliberately invalid response controls.
The four new ordinary race methods cover exact grammar/UTF-8, strict POI and
crypto cursors, independent dispatch/private denial, and four-slot admission.

| Native inventory | Verified scope |
|---|---|
| Acquired projection/context | Actual P04 OSM validation/staging, sealed W01 identity, independent candidate, occupied ID and source mismatch |
| Exact dispatch | Leading-zero PIN, known/no-geometry/absent states, explicit coordinate order and missing-geocoder independence |
| Native geocoder intersection | Real forward/reverse IDs, exact owned source projection, reverse-input coverage and outside-result filtering |
| Typed details | Colliding numeric node/way/relation IDs, unknown optional fields, unsupported relation geometry and not-found |
| Category pages | Complete frozen fixture traversal, no duplicates, category/bbox/radius limits, tampering/query/release cursor denial |
| Metric radius | Independent GeographicLib distance, +/-1 cm membership and explicit 1 mm inclusive numerical allowance |
| Actual restricted database | Runtime writes/ingest/migration denial, stale index, cancelled and actually lock-blocked SQL with recovered capacity |
| HTTPS/privacy | Hostile bounded text, duplicate/unknown keys and no query/location in ordinary application or native logs |

Postal coverage/read tables are labelled structural fixtures; this run does
not add postal-source admission evidence. Original scenarios remain planned
for their unmet source/product/private/browser/corpus preconditions. No
rendered journey or production acceptance follows. Detailed limits, grammar,
engine configuration and remaining gates are in
[DISCOVERY-CANDIDATE.md](../../../docs/development/DISCOVERY-CANDIDATE.md).


[Canonical W02 proof](../../../evidence/P11/P11-W02/manifest.json) and the
[corrected private-copy shared run](../../../evidence/P11/frozen-regressions/20261020T144722.101607Z/report.json)
record 96 ordinary Go race methods/full CI, eight lifecycle and five
packaging checks in a frozen source composition. Current discovery/database
inputs match that composition; shared dependency canaries stay unchanged.
Foreign in-progress routing code is retained at its recorded snapshot and
does not receive a current whole-workspace acceptance claim.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

Applicable work: J25–J36/J58: distinct-ID page bounds, exact UTF-8 byte boundary, aggregate geometry count, honest unavailable relation geometry, provenance/uncertainty/label/address/cursor checks and detail drift. Corrected self-matching lexical ID fixtures follow the existing 19-digit API.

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


## Compact named settlement/PIN engineering — 29 October 2026

Approved local candidate: `evidence/acceptance/maps93/20261029T102726.387626Z`. The original India file yields311,001named-node points/38,113,875bytes; independent original city examples verify20exact source IDs/names/coordinates. Loaded point/directory check takes1.392s with127,004,920-byte heap. The office lookup retains165,627distinct source rows/19,586PINs, including230unavailable invalid coordinate pairs. It grants no polygon, neighbour, service-status, country completeness, address or production claim.22national models and all14CIgates pass; full12isolated browser cases pass before a visual PIN-label correction. The following four affected cells/current web build and final activation are tracked in the same continuation. Original procedures and package gates stay open.

Final local result: `evidence/acceptance/maps93/20261029T102726.387626Z/completion-summary.json`. Full12case matrix `evidence/P13/regional-functional/20261029T105038.662053Z/report.json` passed at its retained source closure; after the JSX-only PIN source-label correction, four affected current cells pass at `evidence/P13/regional-functional/20261029T105849.164310Z/report.json`. The current actual binary matches the verified candidate exactly; index.html and every referenced candidate asset match, while19older unreferenced web assets remain retained separately. Active HTTP verifies20original city ID/name/points plus independent110001/560001source-office rows, unknown status/missing geometry, negative queries, regional Canara search and stable pin. Actual local switch: `evidence/P13/regional-lifecycle/20261029T110020.952427Z/report.json`. No source/whole-unit/original procedure is promoted;350/507scoped passes and all93Maps obligations remain.


## Original18 checkpoint — 30 October 2026

P11-T001, P11-T004, P11-T005, P11-T007, P11-T010, P11-T023, P11-T025 remain unfinished. Current scoped verification, first failures and exact remaining assertions are in `evidence/acceptance/next18/20261030T040914.109098Z/checkpoint-summary.json` and `reviews/`. A passing component is not a complete original procedure.


Current original-18 reconciliation: P11-T005 and P11-T023 now pass their complete declared local procedures. Actual reverse source fixtures preserve unknown-address/confidence/provenance semantics. The compiled last-good native index serves 63 unchanged queries during an observed candidate import kill, fresh attempt 2 and actual bounded ENOSPC; all 55 user-table hashes remain unchanged. P11-T001/T004 source admission, T007 protected composition, T010 independently judged admitted-source English corpus and T025 full skew chain remain unfinished. No synthetic quality or source admission is claimed. See [implementation record](implementation.md) and the exact current summary above. Batch remains unfinished; five original passes are recorded once.


## P11-T007 execution result — 11 November 2026

**Status:** passed within the complete declared synthetic local procedure;
[canonical manifest](../../../evidence/P11/P11-T007/manifest.json) and
[observed boundary matrix](../../../evidence/P11/P11-T007/boundary-ambiguity.json).

Real Java-backed owner, granted-viewer and anonymous sessions executed exact
coordinate search, reverse lookup and actual MapLibre clicks at 77.62/12.975.
The owner received both custom IDs and both postal codes; the viewer received
only the explicitly granted east custom ID plus public postal ambiguity;anonymous
private access remained denied while public lookup retained declared ambiguity
and `address_verified=false`. No arbitrary first row became a unique authoritative
address. The deliberate 77.620001 east-edge mutation produced the named red at
`boundaries.spec.ts:38`; exact restoration passed with `cleanupErrors=[]`.

Focused Go identity tests and web/E2E typechecks pass. The manifest audit and
`acceptance_batch.py --finish` pass under Python 3.14.6; the default Python 3.9.6
audit failure is retained. Acceptance delta is +1: 411/507 scoped, 72/168
delivery, 96 remaining including 32 Maps originals. This is one pinned Chromium
desktop cell on tiny authored fixtures, not source/India/other-browser/physical-
device/whole-unit/production acceptance.
