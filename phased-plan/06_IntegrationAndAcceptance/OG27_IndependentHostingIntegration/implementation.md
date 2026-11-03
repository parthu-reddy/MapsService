# OG27 — Independent public client implementation

**20 October 2026: P06-W06 public maps slice verified. Full P06-W06/OG27 and
original scenario acceptance remain in progress.** Next: P07-W01 / OG11 postal
code/directory/geometry states and country-qualified APIs. Login/session/private
overlay work stays deferred under the maps-first schedule.

The owning plan/checklist/validation, original milestone/scenario assertions,
maps-first dependency override, automation rule, public hosting/asset/view
contracts, W01–W04 evidence and OG01's actual lessons were read. OG08/OG09 remain
unfinished without whole-unit lessons. The verified W04 public slice supports
this engineering work; the original W05 dependency still gates full acceptance.

## Implemented public consumer and automation

`examples/public-map-client/` is a standalone TypeScript example importing only
the exact pinned MapLibre package, its CSS and local example CSS. It consumes
operator-supplied public style/TileJSON URLs directly. It uses no application
source, API types, sessions, app resource loader or application API. The existing
worker plugin and package installation are build dependencies only. The reusable
contract is [INDEPENDENT-PUBLIC-CLIENT.md](../../../docs/development/INDEPENDENT-PUBLIC-CLIENT.md).

The client supports streets/dark presentation, road/POI visibility that survives
style reconstruction, finite coordinates, UI zoom 0–22, effective camera values,
native detail ending at 14, navigation/scale/attribution and keyboard/resize.
An empty viewport remains usable; its rendered result and the explicit HTTP
200-empty-MVT observation are separate. Dense mode retains every style layer
and renders exactly the independently authored references `osm:way:600` through
`osm:way:727`. These are 128 coincident boundary features, not representative
urban complexity or actual administrative data.

The runner preserves the original standard/density archives and their hashes.
The density display copy adds only declarations for six empty schema layers,
retaining the original extent and every tile byte. Neither original data nor
Go server validation is relaxed. Independent TLS origins, native Go asset and
public servers, and two bounded labelled Martin fixtures exercise the real
public chain. Fixture listeners/containers are removed with exact ownership
checks; pre-existing resources and inactive releases are preserved.

All runtime map requests omit credentials. A harmless HttpOnly canary arrives
through normal HTML navigation and reaches client assets; actual HTTPS ingress
headers establish that it never accompanies public map requests. This raw
server observation is independent of browser request-header redaction. No
account, private access or authenticated-overlay assertion follows from it.

Resources have observable outage/Retry behavior. Unsupported graphics receive
accessible fallback guidance. Native `WEBGL_lose_context` faults in all five
projects recover through rendered Retry with coordinate input and view retained.
Platform faults and read-only measurements are labelled; normal journeys use
rendered controls. No app-state injection is called an end-to-end journey.

## Actual evidence

- [Canonical public-slice proof](../../../evidence/P06/P06-W06/manifest.json).
- `python3 scripts/independentmaps/probe.py`:
  [40/40 final root cells](../../../evidence/P06/independent-runs/20261020T085237.760815Z/report.json).
- `python3 scripts/independentmaps/probe.py --base /maps-service/`:
  [40/40 final subpath cells](../../../evidence/P06/independent-runs/20261020T085717.373570Z/report.json).
- [Three exact final-build visual reviews](../../../evidence/P06/independent-visual-review/20261020T085617.166741Z/report.json).
- [Acceptance receipt and prior state/documents](../../../evidence/P06/independent-acceptance/20261020T090037.610671Z/receipt.json).
- [Raw viewport observations from ten browser cells](../../../evidence/P06/independent-acceptance/20261020T090037.610671Z/viewport-observations.json).
- [Unchanged predecessor/product-CI hash verification](../../../evidence/P06/independent-acceptance/20261020T090037.610671Z/unchanged-evidence-reuse.json).

Each fresh inventory passes eight tests in Chromium/Firefox/WebKit desktop and
Android/iOS emulation, with zero retries/skips/unexpected/flaky results. Each also
passes six actual Go race regression methods, standalone strict type/build,
reproducible asset bundle checks, locked style/schema validation and 48 HTTPS
hash/MIME/CORS/conditional/denied-path/empty-MVT observations. Existing product
map/CI inputs and prior artifacts were verified unchanged; no new foundation,
identity, ingestion, database or whole-product CI execution is claimed.

Every final viewport-stress cell verifies exact dense membership after delayed
viewport work and convergence back to the standard source. Local execution ceilings of 30 s,
256 requests and 32 outstanding page requests pass. Actual cancellation counts
are retained, including zero in some cells. Raw requestAnimationFrame intervals,
initialization samples/p95 and optional JS heap values are observations rather
than GPU timings. Headless/software/emulated results vary widely and do not
establish the adopted physical mobile ≤33 ms p95 or viewport/network workload.
Missing memory APIs stay null. No physical-device performance pass is claimed.

## Failed and superseded attempts retained

Every attempt under `evidence/P06/independent-runs/` remains retained, including
first setup failures, sandbox launch failure, browser failures, selective passes
and superseded complete inventories. They are separate from the two final runs.
The raw commands, input/build/browser hashes, screenshots, traces, console and
network evidence remain available through the canonical artifact inventory.

Initial native startup rejected the one-layer density metadata against the
seven-layer public contract. An early zero-height-extent diagnosis was wrong:
inspection showed a valid stored extent. The final derivative preserves that
extent and adds only empty layer declarations. Initial TypeScript setup also
used a removed `baseUrl` option; the standalone project now uses explicit paths.

Rendered checks found a missing exact select label and a real filter-rebuild
bug: `isStyleLoaded()` was false during `style.load`, so filters were skipped.
The handler now applies filters when layers become available. The controls test
also reused the existing suite's actual compass accessible name after an
incorrect locator failed. The original failed screenshots/traces remain.

The canary experiment showed WebKit hides cookies through both basic and full
browser header APIs while still sending them to client assets. A loopback-IP
experiment alone did not resolve that instrumentation issue. The final oracle
uses raw owned ingress headers, with normal-navigation cookie receipt checked
separately. No cookie jar or application state is injected to produce the flow.

Visual inspection found mobile scale/attribution overlap. Local CSS moves the
scale above wrapped attribution; an independent box-overlap assertion and the
reviewed final mobile capture verify the fix. Superseded screenshots remain.

## Open acceptance and handoff

All original full scenarios retain their prior statuses. T031's authorised
private form/draft assertion, T033's actual mid-tier device/workload/memory
acceptance, complete participating hosting/filter/release procedures and deferred
private overlays/actors remain open. Exact device outputs and missing receipt
status are in [HumanResponsibility](HumanResponsibility/human-responsibility.md).
There is no immediate new user action request or source-follow-up activation.

The original source documents, uploaded data, active-release state, existing
previews, application/identity code, package locks, earlier proof and separate
supplemental plan are preserved. This slice establishes no actual India/source
rights/admission, national resources, production deployment/TLS or production
readiness. W06 and OG27 remain `in_progress` with a separately verified public
maps slice; no whole-unit lessons file is due.

[W06 public-client-slice final integrity checks](../../../evidence/P06/independent-final-checks/20261020T090220.989956Z/report.json) retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.

[W06 public-client-slice final integrity checks](../../../evidence/P06/independent-final-checks/20261020T090311.618974Z/report.json) retain current proof, plan, originals, contract, syntax and repository results. Passing product inventories were not repeated.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 9 to 6. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Protected overlays and actual authenticated second-origin product integration, admitted-source/operator hosting and physical-device/full original acceptance remain open. Independent public consumer/asset/graphics engineering is verified.

Coverage/reuse preflight: reuse existing proof records, frozen before/after
checklists and the unchanged dashboard binary/JS; validate all 909 decisions,
original assertion/checked-history preservation, exact evidence statuses/hashes,
current model/cache/source counts and the three existing checklist/narrow browser
cells. No new test suite, native maps build/import or whole-product rerun is
needed. Selected commands, exact input/output hashes, outcomes and retained
failures are recorded by the reconciliation verification receipt. Original
package/scenario/unit status and maps-first/identity/source/production gates
remain unchanged; no completion-only lessons file is due.

Verification of this reconciliation passes at `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`:
all 909 ledger decisions, original assertion/status/checked-history preservation,
evidence hashes/outcomes, eight existing focused Go race methods and all three
selected checklist/narrow browser cells, contracts-check, repository guard and
whitespace check. Runtime 36.334 seconds (browser 10.847 seconds); no skip, flake
or automatic retry. The exact earlier seven-cell dashboard implementation proof
is reused without relabelling its historical data/bytes. Live source counts are
827 unchecked / 895 checked across 35 owners, with 69 original packages open.
The final documentation/live closure is recorded in `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/report.json`.
Initial apply and scope-note-reference failures remain separate. No original
application scenario, phase, source admission or production gate advances.


## Next100 batch01 —27October2026

Reviewed current owning plan/checklist/validation and OG01 lessons, CP-001/002/006/007/009/018/023/033. Reuse current standard/dense archives via an explicit hash-checked archive-report option, matching other existing runners. Current independent renderer, resource measurements and graphics-fault checks use the full five-profile inventory; no private/Java, hardware, source, deployment, whole-package or production claim. Selection and missing-variant review: `evidence/acceptance/session/20261027T093122.960964Z/batch-01-preflight.json`.

Actual independent40/40 and product15/15 current refreshes pass. Source review then found the independent runner lacked TERM supervision and complete Go dependency closure; reuse shared owned_process and go_closure, preserve the first browser sandbox launch failure, add one real TERM probe and extend the existing pointer-control test. The actual cancellation report `evidence/P06/independent-cancellation/20261027T094433.643269Z/report.json` passes: owned Martin containers and host listeners are absent, pre-existing containers retained. A fresh full40 normal-path refresh is required because runner ownership changed; no narrowed hashing, deadline or assertion. Follow-up selection: `evidence/acceptance/session/20261027T093122.960964Z/batch-01-followup-preflight.json`.


## Original18 procedure checkpoint — 30 October 2026

Targets owned here: **P06-T033**. Reviewed full original preconditions/steps/assertions and exact dependencies against current source and existing suites. Original private-overlay actors and complete dense protected workflow depend on Java/product mount. Current independent public stress does not include every memory/frame/budget assertion; physical hardware variants are excluded by the existing amendment.

Applicable shared pitfalls: CP-001/002/005/006/007/009/018/023/033/037; source roles and original procedures stay unchanged. Coverage/runtime preflight, first failures, exact commands/hashes, host resource snapshot and remaining criteria are retained in `evidence/acceptance/next18/20261030T040914.109098Z`. Heavy suites remain serial. Current measured host pressure (load above150 and approximately13GiBswap at the first snapshot;16GiBphysicalRAM) stopped further heavy execution; it is an environment observation, not proven causation for the earlier native readiness refusal. The cancelled fixture removed only exact owned resources and preserved all7pre-existingcontainers. No new original acceptance pass, whole-unit completion or lessons file is claimed.


## 30 October 2026 — independent viewport measurement gap

Read owner plan/checklist/validation, CP-001/002/006/009/018/023/033/037 and actual
OG01 lessons. The original private two-actor path remains pending other-agent
Java integration. Extend the existing public dense viewport stress test with
actual rendererJS heap samples and frame percentiles; no duplicated native
setup/newscenario or forcedGC. Keep all128requiredIDs and30s/256request/32pending
ceilings. Existing exact-current27Octoberarchive+dense source is reused.
Preflight selection/runtime/limits: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/viewport-preflight.json`.
TwoChromium desktop/emulatedAndroidcells, serial afterterrain, expected<90seconds.
Observed frames/heap are not a physical-device or production SLO guarantee;
unknown memory API and adopted workload gaps remain visible.


### Measured public viewport results

Final2cells pass23.470s total; desktopworkload3.404s/44requests/9peak andAndroid
emulated2.936s/36requests/4peak. Both retain all128authoredfeatureIDs and10real
rendererheap samples: peaks17,597,920/11,672,596bytes. Framep95is83.4/116.7ms.
These observed p95values do not meet33msreference; no frameSLO or unmeasured
GPU/native-memory acceptance is claimed. No forcedGC, feature removal, changed
archive or threshold weakening. FullP06-T033remains unfinished. Exactselection,
source/tool/artifacthashes and all observations: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/viewport-observations.json`.


## 2 November 2026 — P06-T033 short viewport procedure completed

P06-T033 is complete within its original measurement/correctness scope using the
existing actual native Go/PostGIS fixed-principal overlay actors and independent
MapLibre client. The latest identity-only Java boundary allows this fixture work;
actor selection is setup, not Java login evidence. Amendment16 moves physical
hardware variants outside active acceptance. Full P06-W06/OG27 completion and
its P06-W05 dependency remain open for their other original procedures.

All four root/subpath Chromium desktop/Android-emulated cells pass: eight rapid
UI pans, exact128mandatoryboundaryreferences, exact actorA/B rendered UUIDs,
sparse-road recovery, actual cancelled tile requests, queue drained to0, unchanged
30s/256request/32pending ceilings,10JSheap/DOM+renderer/GPU-processRSS samples,
and frame/memory distributions. Profiles record10Mbps/2Mbps/80ms/4xCPU from the
adopted contract. Desktop framep95=66.6/83.3ms misses33msreference; Android
emulation observes16.7ms. These are measured results, not target/capacity or
physical-GPU guarantees. No absolute memory SLO is invented.

The independent optional GeoJSON source promotes its full UUID property after
an observed numeric-ID truncation failure; public diagnostics exclude private
geometry. Four separate default-public-client regression cells pass, with zero
private requests/credentials on public map resources. Failed archive guard,
restricted browser startup and full-ID assertion attempts remain retained.
Two tiny archives were freshly built after an old tooling hash was refused;
no historical archive guard was weakened or country archive changed.

Coverage/preflight, commands, input/artifact hashes, all observations and exact
original review: `evidence/acceptance/viewport-budget/20261102T104614.849820Z/`.
Applicable pitfalls: CP-001/002/005/006/009/010/012/018/023/033/042. Reused all14
sharedCI gates only after checking all673recorded input hashes unchanged; fresh
E2E/standalone compilation and native/browser checks cover changed boundaries.
No whole-unit lessons file or production readiness claim follows.
