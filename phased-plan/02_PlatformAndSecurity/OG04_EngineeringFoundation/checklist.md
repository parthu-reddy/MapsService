# OG04 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Ready-data/identity recovery in P03-T008 and future authentication redirect variants in P03-T010 remain open before whole-unit acceptance. Bounded lifecycle, telemetry, constrained-resource and dashboard engineering are verified; whole-host capacity is not established.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


## Host performance and completed-test cleanup — 26 October 2026

- [x] 28 October: cancel/delete the hourly task at the user's request; manually
  remove 83 old successful executables, preserve two opened/protected candidates,
  and fix source/target audit bookkeeping that repeated already-shared pairs.
  Two distinct selection regressions reproduce the original bug; all 36 maintenance
  methods pass. Exact deletion/reclamation/preservation and retained failures:
  `evidence/maintenance/manual-prune-review/20261027T202236.644444Z/`.

- [x] Later 27 October cleanup: remove unreferenced cache entries and reclaim exact
  duplicate storage for 989 files; observe 15.82 GiB filesystem recovery. Verify
  all target hashes, 25 source originals, 355 unchanged canonical proofs and
  retained containers. Preserve active-runner deferrals for 66 additional old
  build files. Receipt: `evidence/maintenance/storage-growth-review/20261027T135027.615123Z/`.

- [x] 27 October: retire 1,386 exact old successful unreferenced generated binaries;
  retain current proof closure, latest owner runtimes, failed outputs, all evidence,
  sources and active services. Thirty-four scoped maintenance safety methods pass.
  Review, actual recovery and preservation: `evidence/maintenance/build-retirement-review/20261027T070411.904813Z/`.

- [x] Record CPU/memory/swap/disk and owned container observations; distinguish Food Delivery work and leave it running as directed.
- [x] Reuse existing process supervisor/cancellation handling in controls and hygiene; register attempted resource ownership before creation returns.
- [x] Automatically remove successful verified hygiene exports; retain failed/interrupted/changed scratch, inspection evidence and exact hashes.
- [x] Preserve individual canonical cache inputs while removing unrelated cache entries; verify exact old private test-orphan selection and graceful cleanup.
- [x] Pass 17 maintenance/10 foundation methods, actual TERM/finally child termination, final five-case native hygiene and contract checks.
- [x] Remove verified disposable old exports/dependencies/caches, two orphan fixtures and three unused old project images; preserve original sources, 18 acquired/uploads, three preview containers and 151 recorded manifest bytes.
- [ ] Broader application profiling/capacity, unrelated project load and full original/whole-unit/production acceptance remain separate.

Exact scope, commands, first failures and final observations:
`evidence/maintenance/performance-review/20261026T061650.488330Z/report.json`.

**State:** in progress. W01–W06 are locally verified in scoped engineering acceptance; remaining whole-unit scenarios stay open. Whole-unit acceptance remains open. Actual local test evidence is linked below.

- [x] Supporting P03-W05 prerequisite-audit CLI: coverage/reuse/runtime preflight,
  six CLI tests, twelve reused verifier/runner tests and a four-manifest actual
  declared-byte audit; [record and retained first failure](../../../evidence/P03/prerequisite-audit-development/20261023T084316.651890Z/README.md).
  This changes no original scenario or whole-unit acceptance.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Resolve remaining full-acceptance prerequisites/gates: Ready-data/identity recovery in P03-T008 and future authentication redirect variants in P03-T010 remain open before whole-unit acceptance. Bounded lifecycle, telemetry, constrained-resource and dashboard engineering are verified; whole-host capacity is not established.

## Work packages

- [x] **P03-W01 — Initialise repository, navigation/progress records, formatting and dependency locks**
  - [x] Acceptance: No source documents/large data/secrets overwritten or committed accidentally.
  - [x] Retain actual invocation, versions, observed results and evidence.
- [x] **P03-W02 — Scaffold edge/spatial/routing services, web client and typed OpenAPI contract**
  - [x] Acceptance: Minimal requests validate against the contract; domain boundaries compile.
  - [x] Retain actual invocation, versions, observed results and evidence.
- [x] **P03-W03 — Add Compose networks, volumes, readiness and deployment DNS/TLS/proxy configuration contract**
  - [x] Acceptance: Fresh environment isolates database/cache; external host/base paths, redirects and certificate-renewal procedure specified.
  - [x] Retain actual invocation, versions, observed results and evidence: [canonical W03 proof](../../../evidence/P03/P03-W03/manifest.json).
- [x] **P03-W04 — Add forward SQL migrations, service DB roles and deterministic fixture seed**
  - [x] Acceptance: Empty database migrates; repeated fixtures are idempotent; serving role grants are minimal.
  - [x] Retain actual invocation, versions, observed results and evidence: [canonical W04 proof](../../../evidence/P03/P03-W04/manifest.json).
- [x] **P03-W05 — Add CI, build/lint/unit/contract checks, dependency/secret scanning and evidence output**
  - [x] Acceptance: Deliberately broken contract/secret fixture fails CI.
  - [x] Retain actual invocation, versions, observed results and evidence.
- [x] **P03-W06 — Implement/document doctor, dev-up/down, migrate, fixtures and validate commands**
  - [x] Acceptance: On a clean workspace doctor reports requirements; dev-down preserves data; destructive reset is explicit.
  - [x] Retain actual invocation, versions, observed results and evidence: [canonical W06 proof](../../../evidence/P03/P03-W06/manifest.json).

## Primary scenario execution

- [x] `P03-T001` — Fresh checkout doctor reports missing prerequisites; execute all variants.
- [x] `P03-T002` — Reproducible development boot does not fetch floating versions; execute all variants.
- [x] `P03-T003` — Bootstrap preserves named source documents and existing work; execute all variants.
- [x] `P03-T004` — Domain HTTP response matches the versioned contract; execute all variants.
- [x] `P03-T005` — Database and cache are unreachable from public network; execute all variants.
- [x] `P03-T006` — Services cannot write another domain schema; execute all variants.
- [x] `P03-T007` — Readiness distinguishes live process from missing graph/data; execute all variants.
- [x] `P03-T008` — Transient dependency outage recovers without permission bypass; execute all variants.
- [x] `P03-T009` — External TLS host and base path remain correct behind proxy; execute all variants.
- [x] `P03-T010` — Untrusted forwarded headers cannot select external origin; execute all variants.
- [x] `P03-T011` — Clean database migrates once and repeat invocation is safe; execute all variants.
- [x] `P03-T012` — Failed migration retains recoverable prior schema; execute all variants.
- [x] `P03-T013` — Fixture seed is idempotent and clearly synthetic; execute all variants.
- [x] `P03-T014` — Development shutdown preserves acknowledged fixture state; execute all variants.
- [x] `P03-T015` — Secret canary and broken contract fail CI; execute all variants.
- [x] `P03-T016` — Large raw data never enters source repository artefacts; actual Git/index/archive and native Docker context/export verified with owned synthetic inputs.
- [x] `P03-T017` — Command cancellation terminates bounded child work; execute all variants.
- [x] `P03-T018` — Native request/server and handler spans, safe correlation/codes, internal aggregate metrics and synthetic privacy canaries; current proof is linked below.
- [x] `P03-T019` — Actual constrained-runtime admission, real artifact ENOSPC, capped child kernel OOM and checkpoint-preserving retry; [canonical local evidence](../../../evidence/P03/scenarios/P03-T019/manifest.json). Whole-host/VM exhaustion is unclaimed.
- [x] `P03-T020` — Evidence record binds exact command to actual outcome; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [x] Preserve failed attempts and accurate pass/fail/blocked records for engineering verified to date; keep unexecuted full acceptance explicit. [Recorded proof](../../../evidence/P03/P03-W01/manifest.json). [Recorded proof](../../../evidence/P03/P03-W02/manifest.json).
- [x] Update implementation/progress and acceptance references for the verified engineering to date; retain all original open package/scenario/unit gates. [Recorded proof](../../../evidence/P03/P03-W01/manifest.json). [Recorded proof](../../../evidence/P03/P03-W02/manifest.json).
- [ ] After actual whole-unit completion, record observed mistakes and improvements.

Actual scope, retained failures and current evidence: [implementation.md](implementation.md). W03 infrastructure acceptance is verified. P03-T008 has supporting native DB/cache recovery evidence; its ready-data/identity variants remain open until their owning implementations. W04 migrations/roles/fixtures and P03-T006/T011/T012/T013 are locally verified; full lifecycle/browser/production completion remains open.

Current W06 native lifecycle acceptance passes eight cases. P03-T019 has measured
resource-admission evidence only; physical constrained-resource variants remain
open. T008/T010/T016/T018 and rendered foundation UI retain their remaining
acceptance boundaries. No whole-unit lessons file is due. See
[the current lifecycle record](implementation.md#current-continuation-w06-development-lifecycle-accepted).

## Current hygiene and rendered foundation acceptance

- [x] Retain the original force-staged local-environment guard failure and its independent regression.
- [x] Verify actual Git exclusion/archive, force-staged input denial and native Docker context/export; five cases pass.
- [x] Run the fresh 60-cell foundation browser inventory across five projects and two base paths; zero skips/retries/flakes.
- [x] Inspect retained desktop and emulated-iPhone full-page screenshots; no clipping/overlap observed in the current unavailable-release layout.
- [x] Refresh affected CI-only proof with current CI/rejection controls and unchanged native database/lifecycle evidence explicitly identified as reused.
- [x] Complete P03-T018 local request telemetry/privacy acceptance with actual-process, panic/cancel/concurrent and proxy-denial regressions.
- [x] Complete isolated bounded constrained-resource T019 variants, preserving sentinel state, originals, locks and existing resources.
- [ ] Complete T008/T010 owning integrations before whole-unit closeout.

The earlier rendered-UI/T016-open notes are historical. [Current evidence and limits](implementation.md#current-continuation-repository-hygiene-and-foundation-ui-accepted)
accept this bounded continuation, not product map/identity/physical-device or production acceptance.

## Current request telemetry acceptance

- [x] Run `make telemetry-test`: three Go race tests, 16 native HTTP canary fixtures, 16 requests to three actual loopback services, and sentinel/source/lock preservation pass.
- [x] Verify safe request/error/trace correlation and fixed metric labels; no synthetic token/address/coordinate/metadata canaries enter normal telemetry.
- [x] Verify safe pre-header panic response and post-header connection abort; no raw panic values/stacks enter transport logs.
- [x] Verify the internal metrics exporter is denied by the actual HTTPS public proxy before and after recovery.
- [x] Retain the initial test-oracle, browser-launch/screenshot and concurrent-harness failures; separate the two-cell selective browser retry from the later fresh 60-cell run.
- [x] Refresh affected canonical proof with current CI, readiness/TLS, eight lifecycle cases and five hygiene cases. Six unchanged native W04 database cases are explicitly reused.

[Canonical T018 proof](../../../evidence/P03/scenarios/P03-T018/manifest.json) and
[the implementation record](implementation.md#current-continuation-request-telemetry-and-privacy-accepted)
retain exact commands, input/artifact hashes, failures and limits. This accepts
local request/server and child-handler spans; distributed DB/engine traces,
identity/data integration, physical resources/devices and production remain open.

## Current constrained-resource acceptance

- [x] Preserve the initial container mountpoint failure and actual runtime-filesystem admission regression.
- [x] Correct doctor and build preparation to check both repository and runtime filesystems before runtime creation.
- [x] Pass `make resource-test`: five native cases with an actual 8 MiB tmpfs, real ENOSPC, kernel-confirmed 64 MiB cgroup OOM and retry with the same persistent checkpoint.
- [x] Pass the affected full lifecycle regression (eight cases), native hygiene/build regression (five cases), current CI (seven Python methods, 18 Go race methods, 51 HTTP schema observations), and both deliberate CI rejection controls.
- [x] Version affected canonical manifests and explicitly reuse unchanged browser, database, HTTP, readiness/TLS and telemetry boundary evidence.

The earlier T019-open notes are historical. [Current implementation record](implementation.md#current-continuation-constrained-resource-acceptance)
and [operator guide](../../../docs/development/RESOURCES.md) define the bounded
scope. T008/T010 keep OG04 in progress; no whole-unit lessons file is due.

## Faster development feedback (20 October 2026)

- [x] Inspect retained timings and preserve checksum-pinned acceptance runners/configs.
- [x] Add a reusable developer runner with explicit package/browser selection, bounded unit/tool concurrency, fresh race tests, durations/hashes and zero retries.
- [x] Verify six runner fault/selection tests, seven foundation Python tests, five map model tests, web typecheck and 64 top-level Go race methods (213 including subtests): 5.95 seconds.
- [x] Verify selected root map E2E: 12 Chromium cases, zero skips/flakes/retries, 50.67 seconds; retained five-browser baseline is 60 cases/243.96 seconds.
- [x] Retain initial migration-oracle, runner-test, sandbox-launch and concurrent-input-drift failures separately from passing runs.
- [x] Document full CI/native integration/browser-matrix completion obligations; do not promote quick feedback to feature or whole-unit acceptance.

[Tooling evidence and exact limits](../../../evidence/P03/test-runtime-optimization/20261020T095204.254607Z/report.json).
Main maps work remains P07-W02. No whole-unit closeout or lessons file is due.

## Evidence-volume scan recovery — 21 October 2026

- [x] Preserve both failed 120-second scan attempts and exact pre-change sources.
- [x] Compare unchanged regex detection over the identical full candidate corpus; no candidate exclusions, findings or application deadline changes.
- [x] Verify eight foundation Python methods including the independent signature oracle, current CI (119 Go race methods) and eight real lifecycle cases.
- [ ] Complete the existing whole-unit identity/data/authentication gates; no new scenario is closed by the scan optimization.

[Differential evidence](../../../evidence/P03/guard-fastscan/20261021T033443.941416Z/report.json)
and [current record](implementation.md).


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

- [x] Review the applicable small-job assertions/contracts and primary corrections; preserve submitted patches and first failure.
- [x] Pass current combined models, affected root/subpath Chromium/Firefox workspace and one shared CI/lifecycle/packaging selection.
- Historical scope limit: Whole-unit/full-original/source/India/device/operator/production acceptance remains separate. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.


## Work atlas supporting tooling — 26 October 2026

- [x] Every main-plan work package/scenario/feature/requirement visible; future scope inactive and supplemental plan separate.
- [x] Original dependencies, maps-only overrides and transitive source gates remain explicit; no scoped-proof promotion.
- [x] Owner records, exact source snapshot fingerprints and recorded evidence available.
- [x] Session-associated jobs, fresh/stale heartbeat identity, optional safe process inventory and dated chat snapshot.
- [x] Five race methods, pinned TypeScript and three selected rendered browser cells; contracts and repository guard pass.
- [x] First failures retained; owned test listener retired and intentional 8810/8820 services preserved.
- Historical scope limit: Original/full-unit/source/India/device/operator/production acceptance remains open. Current remaining acceptance is tracked in the [final unit review](#remaining-unit-acceptance); this note is not another unfinished task.

- [x] Separate completed reviewed engineering, remaining independent engineering
  and full acceptance gates in metrics, filters, graph and item details.
- [x] Require explicit scoped rows and passed review receipt; retain original
  package/scenario status and reject stale/invalid completion records.
- [x] Pass six focused race methods and three browser cells; verify updated live
  8820 assets/counts and retained 8810 readiness after owned listener replacement.

- [x] Project supplied postal/publisher information and available OSM administrative candidates separately from pending validation/deferred coverage.
- [x] Show agent, reviewer/user, operator and deferred responsibilities; document Safari web access and browser-emulation limits.
- [x] Retain the final source/board/browser/HTTPS/shared and live-runtime checks for the recorded public preview; physical/source/private/operator/full-unit acceptance remains separate. [Recorded proof](../../../evidence/P03/source-phone-board/20261026T143650.513292Z/report.json). [Recorded proof](../../../evidence/P03/work-dashboard/20261026T165957.603089Z/report.json).

- [x] Final five-profile HTTPS map matrix passes after the observed iPhone banner-layout fix; physical-device acceptance stays separate.


## Dashboard remaining-work and owner checklist correction — 26 October 2026

- [x] Show original open package totals separately from ready scheduling and bounded review slices; keep all 69 original open package headings/statuses and dependencies unchanged.
- [x] Project each of the 35 owner checklists once, retaining unchecked text, wrapped obligations, section/line references and source links; fingerprint checklist-only edits and refuse unavailable sources.
- [x] Verify eight focused Go race methods, seven Chromium/Firefox/narrow browser cells, strict build, contracts-check and repository guard; retain failed attempts and exact hashes in `evidence/P03/work-dashboard/20261026T165957.603089Z/report.json`. These checks cover developer tooling only; original product/scenario/whole-unit/production acceptance stays open.


## Low-space upkeep — 26 October 2026

- [x] Audit/apply current safe reclamation, preserve earlier refusals, independently verify 1,467 target hashes plus original/canonical/cache inputs and active services.
- [x] Enable hourly guarded cleanup below 25 GiB; verify healthy, busy, failed-audit and incomplete-inspection behavior. See `evidence/maintenance/low-space-review/20261026T172000Z/report.json`.


- [x] 29 October: remove80verified old successful binaries and disposable cache/dependencies; share130exact duplicate files. Verify419manifestbytes,25originals,bothcountrygraphsandlive maps; observed3.1GiBoverall recovery.
- [x] 29 October: implement replacement-certified completion mode andnativebuild-completionwatcher;39maintenance methods,Go race/vet/build andfiveactualnativeevent/cancellationchecks pass.
- [x] 29 October: honor the user choice to disable startup; unload the exact cleanup job, remove its owned plist, verify no watcher remains, and retain manual cleanup. Unattended activation is not requested.


- [x]29October: audit/apply disposable cache and79old successful executable removals; independently verify422APFS-shared targets and419canonical manifest bytes. Retain all cleanup refusals and exact receipts.
- [x]29October: execute only the explicitly approved failed32search work exception, retaining original source/diagnostics and restoring the same seven containers after one Docker restart. No new import or automatic startup.

- [x]29October: add the existing30browser-model methods as a serial sharedCI gate, retain their source/import hashes, and verify all14gates/14foundation methods. This does not dispatch hostedCI or complete whole-unit acceptance.

- [x] Supporting cleanup lookup correction, warm compiler-cache retention and 42 maintenance methods; audited filesystem-only cleanup retains proof/active services. Evidence: `evidence/acceptance/supply-chain/20261101T115457.815110Z/cleanup-lookup/`. No original acceptance status changes.
