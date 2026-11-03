## Current logging verification — 2 November 2026

The user requested better debugging logs. Trusted response correlation now joins initial admission, backend calls and final live database checks. Fixed-size slow/failure records separate queue/snapshot/eligibility/lease/backend/final-admission/projection/response phases. The owned generator records first failure before cancellations, header/body/verification durations, event-loop delay/utilization, CPU deltas and evidence-writer timing/failure counts. No private payloads, URLs, raw SQL, credentials or exception text enter the new fields. The runbook is `docs/development/TELEMETRY.md`.

Fresh14gateCI passed at `evidence/P03/ci-runs/20261102T065925.527497Z/report.json`; native release authority/durability/restart proof passed at `evidence/P13/releases-native/20261102T065750.185406Z/report.json`. Four affectedGo racepackages and all9pinnedLinuxgenerator methods pass. Two diagnostic first failures remain retained: final-stall histogram sampling and a single final timer occasionally ending below the declared duration. The bounded post-window drain is excluded from workload/latency, and the original complete window is now enforced by the monotonic clock.

Actual current logged load still failed readiness: 592offers,591completed,515correct responses before cancellation, first unsent offer250.622ms late against250ms. It records six DB observations,69flow observations and matching request IDs across those layers; zero evidence-writer failures, actualevent-loop max349.962ms. Admission waits and slow final database checks are observed, but the underlying timing cause remains unresolved. This is a logging-verification pass, not original acceptance. Retained runtime review: `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/correlated-diagnostics-runtime-review.json`.

No new original procedure closed: totals remain396/507scoped passes,57/168delivery complete,111unfinished including47Maps. P13-T011 remains unfinished. P01-T015/P01-T017/XC-T007 were closed earlier in this continuation. The current47-row dependency projection and checkpoint remain linked in CURRENT-RUN.json. Java source/configuration/libraries/services and unrelated providers remain untouched; owned fixtures cleaned and failed evidence retained. Production-ready remainsfalse. No whole-unit completion or lessons file follows.

## Current non-Java checkpoint — 2 November 2026

**No additional original procedure passed in this resumption.** Current totals remain396/507scoped passes and57/168deliveryprocedures complete, with111unfinished:47Maps,61Java/combined and3parkedlanguagevariants. P01-T015,P01-T017 andXC-T007 were already closed in this continuation; P13-T011 is still unfinished.

The current Go changes have native authority/durability/retirement/restart proof and shared CI support; later fixture/Python/JS refinements have explicit current selective checks and verified unchanged executable/source reuse. Bounded initial DB admission keeps final live checks independent; immutable metadata parsing is bounded and isolated from fresh admission/payload checks. Current full load still fails timing criteria. Both backpressure and generator stalls occurred across distinct runs; cause remains unresolved. No failure was promoted and no timing, correctness or interference threshold was relaxed.

A test-window/host-availability question is pending. No quiet state, deployment authority, paid provisioning or permission to stop other services is inferred. Further unchanged retries are stopped while awaiting that context or new diagnostic evidence. The exact failure, next steps and current47-row projection are in `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/CURRENT-RUN.json`. P14-T023 was reclassified against its actual rated-A/changed-B criteria: an applicable passed A run is missing; a generic Java/staging blocker is not added.

The exact existing DEM sample now has a bounded local-use proposal at OG02HumanResponsibility/dem-use-proposal-2026-11-02.md. Its original SHA was rechecked without another parse/download/copy. Technical unknowns, independent reference evidence and source-use decision remain open; no terrain activation/admission/count change.

Java source/configuration/libraries/services, original uploads, unrelated providers and production activation remain untouched. Production-ready staysfalse. Completion-only unit lessons remain uncreated because the whole units are not finished.

## 2 November checkpoint: rated isolation remains unfinished

Counts remain **396/507 scoped passes; 57/168 delivery procedures complete; 111 unfinished (47 Maps, 61 Java/combined, 3 parked language variants)**. P01-T015, P01-T017 and XC-T007 are complete from this continuation. P13-T011 is still open; no failed load is counted as a pass.

The current Go implementation combines initial publication, retention and selected admission in one fresh locked transaction. It retains all descriptor/payload/admission/native-retirement checks, separate publication/candidate revisions, acknowledged read commits and the unconditional final live Lookup. A queued request performs another fresh Lookup before execution. No result is cached between requests. The real native suite verifies one connection, one initial transaction/descriptor batch for the active set, both batches for a distinct retained set, withdrawal/readmission, corruption, cancellation, commit failure and restart. Four database connections are now explicitly warmed and schema-fenced before readiness; actual four-connection startup logs and the full rated run still need verification.

Execution caps remain four DB connections, 32 active release leases and one active native route. Waiting is bounded to 32 release requests/250 ms and four native routes/500 ms. The generator has 512 bounded pending slots to cover its unchanged two-second deadline at 205 requests/s. All earlier 64-slot policies and failed responses remain retained. Rates, all 412,050 required requests, five windows, absolute latency targets and the 20% interference bound are unchanged.

The exact 53,020-byte graph is copied into an owned read-only Linux volume, with all 12 original hashes checked. Only copy permissions change to readable files/directories; host originals remain unchanged. This reduced observed startup probe times, but did not complete load acceptance. Slow-operation timing identifies DB acquisition pressure; the latest readiness failed before a complete baseline. Do not infer success from a stale progress file.

Fresh current Store-native validation: `evidence/P13/releases-native/20261102T022233.119476Z/report.json`. The four affected race-tested packages pass. Shared CI is running; the next action is to inspect its terminal report, then execute the complete current load procedure. The failed executable-reuse attempt is retained: the Store test stayed identical but maps-db changed, so native verification was rerun. Earlier CI's test-message copy-lock error was corrected with selective vet/atomic/tagged checks; raw failed reports remain failed.

Current implementation/evidence decisions: `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/implementation-record.json`. Java is untouched. Source admission, actual India/DEM/reference corpora, Java composition, deployment capacity, independent operator and production gates remain open. No unit-completion lessons file is created.

# OG07 implementation record

## P13-W04 native graph-upgrade integration preflight — 25 October 2026

User-authorised scope: connect two actual tiny engine-built graphs and the
existing immutable native catalogue bridge to the existing durable review queue;
verify compatible split acceptance, realignment refusal/quarantine, explicit
private-draft metadata correction, immutable original history and actual restart.
Read owner plan/checklist/validation, exact P13-W01/P10-W06/P10-W07 and transitive
P10-W02 maps prerequisites, OG01 observed lessons, automation and telemetry.
Applicable pitfalls: CP-001/002/005/006/007/009/018/022/023/025/028/029.
Baseline: `evidence/P10/road-selection-baseline/20261025T062506.533068Z`.
The five selected prerequisite manifests pass exact declared integrity in
`evidence/P03/prerequisite-audits/20261025T062506.533220Z/report.json`.
Existing uncommitted work is preserved; no other chat or subagent is started.

Coverage/reuse review: `TestNativeUpgrade` already owns sixteen queue, split/merge,
ACL, stale revision, quota, SQL isolation, concurrency, rollback and restart
inventories, but its catalogues and observed paths are synthetic. Extend that
suite with one distinct native-engine composition inventory and extend its same
restart process; keep quota/isolation fixtures separate with a dedicated native
principal. Reuse `roadnative.Import`, `roads.ReviewRebinding` and the existing
release admission holder rather than copying domain logic. A separate pure
native-binding test isolates descriptor payload/pin, cancellation, identity and
safe diagnostic failures without another database or browser setup. Existing
road curved-review and source-bridge tests retain their own independent oracles.
Native catalogues must bind exact source/target graph and profile descriptors;
engine checks run before mutation/replay. Current related authority must stay
locked through both replay and effects. History reads and cancellation stay
possible after engine retirement.

Selected gates: focused graphupgrade/roadnative/roads race checks, integration
compile/vet, one resource-capped two-graph build plus the complete existing queue
inventory and actual DB/process restart, safe log/privacy assertions, current
lifecycle-owned CI and packaging, contracts/plan/execution and all-proof integrity.
Expected runtime 10–20 minutes including source/proof hashing, an estimate based
on prior 31-second native composition and 128-second shared gates plus two builds.
No UI source changes: no repeated browser matrix or new rendered journey claim.
Unchanged prerequisites may be reused only at exact full input/artifact closure;
changed historical proofs receive explicit versioned source continuations without
relabeling historical executions. Original/full-unit, actual-source/India,
identity, distributed/operator/device/production acceptance remain separate.

### Native runtime result and retained attempts

The two-engine composition passes all **17** owning queue inventories and actual
database/process restart after physical G1 engine retirement in **48.706 seconds**
(wrapper elapsed). Evidence:
`evidence/P13/rebinding-native/20261025T063650.064202Z/report.json`.
`NewNative` binds immutable native catalogue capabilities and exact decoded
canonical graph/profile descriptor payloads. Arbitrary component labels stay
separate from actual engine graph IDs. Each mutation/replay holds registry
admission and eligibility while rechecking both native engines; source catalogue
and related-road authority stay locked in the routing transaction. Existing
command bytes, duplicate-conflict/stale semantics, domain review rules, limits,
private-draft correction and current source/target histories are preserved.

The native fixture independently expects a one-edge curved G1 selection to become
a two-edge equivalent G2 selection after an actual new intersection. A second
road keeps its endpoints but moves its interior: acceptance refuses with no
partial decision, then explicit quarantine retains original G1 scope. Native
saved path bytes, all section versions, metadata revision hashes and the three
queue decisions recover after real restart and source-engine retirement. The
owner can inspect and cancel pending work after retirement. Coverage/other
component admission remains synthetic; no accepted-source or old-engine replay
claim is added.

First attempts remain separate: `20261025T063351.125761Z` stops in G2 build on
unsorted OSM IDs; sorting entity IDs fixes that fixture. The next native run,
`20261025T063443.629465Z`, exposes a guard response-ordering regression and a worker
fixture missing required road edit authority. Preserve the original assertion:
current authority/integrity belongs before replay, command conflict detection and
expected-revision effects retain their existing order. Correct the worker grants,
not the domain rule. All unchanged sixteen original native inventories pass in
the final 17-group run. Focused current race/compile/vet and required shared gates
are composed in `evidence/P13/native-upgrade-verification/20261025T063641.546048Z/report.json`;
canonical/final status is linked by execution `native_graph_upgrade` /
`native_graph_upgrade_final_evidence`. No UI source/browser journey was changed.

Reusable commands, native ownership and remaining scope are in
[GRAPH-UPGRADE-REVIEWS.md](../../../docs/development/GRAPH-UPGRADE-REVIEWS.md).
This completes the authorised bounded native integration. General graph catalogue
enumeration, broader source/topology, replay of retired engines, actual product/
authenticated review, distributed workers/outbox/catalogue verifier/retention,
full original/source/India/operator/device/production and whole-unit acceptance
remain open. No immediate new human resource or completed-unit lessons are due.

## P13-W03 historical proof reconciliation preflight — 25 October 2026

The next checkpoint requires reconciling historical source closures before live
workspace integration. Read the owner plan/checklist/validation, exact maps
dependencies P13-W01/P09-W01/P06-W06, OG01 completed lessons, AUTOMATION.md,
TELEMETRY.md and relevant current source/evidence. Applicable pitfalls:
CP-005/006/007/008/009/018/023. This is evidence engineering, with no new runtime,
browser, original-scenario or whole-unit acceptance and no new human input.

The immutable baseline is
`evidence/P13/graph-integrity-development/20261025T044220.301653Z/baseline.json`.
It preserves 150 supported canonical proofs, all original/upload/supplement
hashes, scenario/work statuses and active state. The wider supported-proof scan
finds **534** stale input references across **12** files; the preceding execution
validator's **372** findings cover its narrower accepted-status inventory. The
extra references include maps-only proofs and four orchestration scripts. Exact
old source bytes and diffs are retained before recording. Initial evidence-only
snapshot discovery stopped before canonical writes because the old pitfalls
index existed as a baseline plus a later immutable diff. Applying that diff to
an owned copy reproduced its exact original SHA-256. TELEMETRY.md and
RELEASE-POOLS.md are recovered from exact matching Git blobs. No digest is guessed.

Coverage/reuse review: `test_maps_core_review.py` already checks independent
current inputs/historical artifacts, drift, missing files, path containment and
legacy scenario mirrors; `test_prerequisite_audit.py` covers stale artifacts,
source drift, selection/path boundaries, concurrent mutation and immutable
CLI receipts. Reuse these 12 tests and the existing canonical verifier rather
than adding tests that mirror a one-time recording sequence. The existing
graph correction's 28 race methods, native three-adapter proof and 191-method
CI/eight lifecycle/five packaging gates are candidates only until their complete
current source/artifact/child closures are rechecked. No runtime gate is rerun
for evidence/document-only work. Four script diffs change the PostGIS platform
to ARM64; the profile script also records the new adapter subtest/closure. Their
historical executed architecture and scope stay historical: source review and
current native composition do not claim those old commands were re-executed.

Selected checks: 12 existing verifier contracts, full canonical audit including
maps-only proofs, exact selected-prerequisite audit, execution validation,
contracts-check/test, coverage rebuild then plan validation, doctor, Python
syntax and whitespace. Expected 1–3 minutes based on the previous 26-second
execution audit; the larger canonical artifact inventory is measured separately.
The unrelated reorganisation guard's earlier timeout remains explicitly open;
this slice changes neither its implementation nor its deadline. Preserve all
first failures, original scenario outcomes/dependencies and active resources.

### Recorded continuation and retained attempts

[Recording](../../../evidence/P13/graph-integrity-recording/20261025T045108.395556Z/report.json)
passes in **207.109 seconds**, with 98 continuations/534 input references across
the 150-proof supported inventory. The original manifest and every exact prior
source remain artifacts; source-only script review explicitly preserves the
old executed architecture and scope. New graph/pool dependency files are added
where the changed native profile/CI imports require them; no input hashing is
removed. The complete current six-report graph/native/shared closure and native
composition binary match their existing evidence. No runtime command is rerun.

The first [no-write preparation](../../../evidence/P13/graph-integrity-recording/20261025T044652.682622Z/report.json)
passes in 156.166 seconds. Subsequent recorder review retains JSON formatting,
reuses the existing ObservedFiles final stability checks and guards execution/
tracker concurrency before atomic per-file writes. A diagnostic placement edit
then caused an IndentationError before execution; the exact source/error is
`evidence/P13/graph-integrity-development/20261025T044220.301653Z/recorder-syntax-first.json`.
Corrected syntax is checked before invocation. The [wrong-hash control](../../../evidence/P13/graph-integrity-recording/20261025T045035.143207Z/report.json)
deliberately requests apply but refuses in preflight in 4.040 seconds, with all
150 original canonical hashes unchanged. These attempts remain distinct from
the passing recording, not product failures or additional product test passes.

Reusable recorder: `python3 scripts/releasegraph/record.py --baseline <immutable-baseline> --review <exact-reviewed-deltas> --verification <current-graph-report> [--apply]`.
Without apply it prepares/audits only. The current final audit is retained at
`evidence/P13/graph-integrity-final/20261025T045108.395556Z/report.json`.
The complete no-write pass measured 156 seconds and the strengthened recording
207 seconds; budget the independent all-proof audit separately rather than
assuming the narrower 26-second execution validation covers all proofs. No
unchanged runtime gate is repeated, and no whole-unit lessons file is due.

### Independent verification and current boundary

The independent finalizer passes all **150** canonical declared closures, **12**
existing verifier contracts, execution validation with **zero** errors, contracts,
plan, doctor, syntax and whitespace. Its elapsed time is **236.181 seconds**.
All original/upload/supplement bytes, 150 original manifest backups, scenario
records except required input mirrors, work/dependency/status scope, runtime
bytes and active release/resources are preserved. Historical failed execution
validation remains an immutable artifact. The complete proof audit includes
P13-W01/P09-W01/P06-W06 once; no redundant selected prerequisite audit is run.
Final documentation/state pointers and all supported proof mirrors are checked
separately in `evidence/P13/graph-integrity-final/20261025T045108.395556Z/post-record.json`.

The earlier reorganisation guard remains timed out/unverified. No runtime,
browser or original-scenario result is added by this evidence-only unit. Next
is live graph/tile/search rendering through the opt-in workspace. Default
activation, postal/private/identity, source/India/distributed/operator/device/
production and whole-unit acceptance remain open. No new human input or
completed-unit lessons file is due.

## P13-W03 graph-adapter review correction preflight — 25 October 2026

Status: scoped correction verified; original/whole-unit acceptance open.
The current owner review at
`evidence/P13/production-review/20261025T033625Z/review.md` takes precedence over
the earlier browser-seam checkpoint: correct its two P2 findings and P3
cancellation finding before live browser integration. Read owner plan/checklist/
validation, exact P13-W01/P09-W01/P06-W06 records, OG01 observed lessons,
AUTOMATION.md, TELEMETRY.md and current source. Applicable rules:
CP-001/002/005/006/007/009/017/018/020/023/027/028. No new human input is needed.

The fresh prerequisite audit `evidence/P03/prerequisite-audits/20261025T035154.582992Z/report.json`
passes P06-W06 but flags the already changed profile HTTP test in P13-W01 and
P09-W01 historical closures. Those original proofs remain historical, not reused
as current passes. The prior native composition retains its original bytes;
the affected composition will execute fresh after correction. Pre-edit snapshots,
canonical hashes, originals/uploads, scenarios and resources are retained at
`evidence/P13/graph-review-fix-development/20261025T035319.958809Z`.

| Assertion | Existing coverage reviewed | Decision |
| --- | --- | --- |
| Declared graph/profile matches typed live native proof, including re-authored descriptors and later drift | Adapter constructor mismatch table, review overlay, native lease.Check | Extend constructor/dispatch tests; change the supplied probe to return routinggraph.Proof. Keep pool smoke-profile separate from each calculated route profile. |
| Owning method/JSON/media/domain errors survive outage without extra adapter probe | Real DirectionsCandidateHandler and its unavailable/strict-admission test; CP-020 search adapter buffering | Extend adapter tests with the real validator and exact 405/400/415/422/body/Allow comparisons. Buffer once; gate successful data before projection. |
| Cancel/close during capability or operation cannot succeed or leak buffered data | Review overlay and existing closed-adapter test; pool drain barriers | Extend the adapter fixture with deterministic cancellation/close barriers, overflow and final-projection checks. Separate tests diagnose those distinct boundaries. |
| New failure stages carry safe cause, duration and request correlation | Pool diagnostics and telemetry privacy bodies | Add finite graph diagnostics and verify actual failed paths with privacy canaries; retain generic responses. |

Planned regression: focused Go race for releasegraph/releasepool/routing and
integration compile/vet, then the existing owned three-adapter native composition
(90 corpus cases, one tile/search/directions pin and revocation). Current CI,
lifecycle and packaging are required shared gates. Prior measurements suggest
30–90 seconds native and 2–5 minutes shared gates. Frontend sources and browser
journeys do not change; no fresh browser matrix is selected for this server-only
correction and no browser acceptance is added. Preserve the review counterexamples
and all failed attempts. Original/source/India/operator/device/distributed/
production and whole-unit gates remain open. Live browser integration follows
this correction as a separate slice.


### Verified correction and retained attempts

The [final verification](../../../evidence/P13/graph-review-fix-runs/20261025T035928.220583Z/report.json) passes after **185.638 seconds**:
28 selected releasegraph/releasepool/routing race methods, integration compile
and vet, fresh native three-adapter composition in **29.714 seconds**, all
**191** current ordinary Go race methods, **eight** lifecycle and **five**
packaging cases. Native composition retains the 90-case profile certificate,
actual Valhalla/PostGIS directions, Martin/PMTiles/assets and restored
Nominatim/PostGIS search under one pin, plus all-service revocation. Evidence:
[native](../../../evidence/P13/release-composition-runs/20261025T035938.633460Z/report.json), [shared gates](../../../evidence/P13/pool-regressions/20261025T040008.525774Z/report.json),
[CI](../../../evidence/P03/ci-runs/20261025T040102.100683Z/report.json). No browser was run or newly accepted.

`Config.Probe` now returns `routinggraph.Proof`; constructor and every successful
public projection compare its exact graph, pool smoke-profile, ready status and
finite positive canary. Per-mode calculated profile identity remains routing-owned.
A consistently re-authored unrelated profile descriptor is rejected; later proof
drift cannot leak buffered data. The owning handler validates once before the
adapter's extra native check, preserving exact method/JSON/media/domain errors
and Allow during an outage without extra adapter probing. Bounded 64 KiB
readiness and 2 MiB operation buffers retain output until final cancel/close and
identity checks pass; redirects and oversized output are refused.

The [first verification](../../../evidence/P13/graph-review-fix-runs/20261025T035526.410369Z/report.json)
passed before correlation refinement and remains superseded supporting proof.
A composed diagnostic assertion then reproduced different graph-log and
coordinator-response IDs in the [intentional failing regression](../../../evidence/P13/graph-review-fix-runs/20261025T035902.268347Z/report.json).
The coordinator now carries its trusted response ID in a private context value
through readiness callbacks and direct/pinned service calls. The final run
verifies nested log/response equality, native-error privacy, safe stage/cause/
duration and existing transport/credential/drain assertions. The original review
counterexamples remain unchanged. Documentation preparation also retained a
Python interpolation SyntaxError before any writes at
`evidence/P13/graph-review-fix-development/20261025T035319.958809Z/documentation-preparation-failure.json`; corrected before recording.

Reusable command: `python3 scripts/releasegraph/verify.py --native --shared`.
Each attempt retains exact source/build/toolchain hashes, fixture diagnostics and
command outputs. Source/original/upload/scenario/resource preservation and
required plan/contracts/doctor/execution checks are recorded at
`evidence/P13/graph-review-fix-final/20261025T040445.866501Z/report.json`. Historical canonical-integrity findings
remain separately reported; scoped passes do not repair or relabel old proof.
Global execution validation reports 372 historical source-hash mismatches: 69
each for pool HTTP, pool tests, profile HTTP tests, pool diagnostics and readiness
tests, 26 for TELEMETRY.md and one for COMMON-PITFALLS.md. The pool/telemetry
changes add stale references to the earlier profile/index drift; these are not
all pre-existing. Scoped runtime/shared passes do not close that failed global
gate. Reconcile exact historical source continuations before further acceptance.
The additional reorganisation guard exceeded the finalizer's 120-second outer
deadline while its script copies evidence/docs into a disposable tree. No
completed guard report or cause beyond the observed deadline is claimed. Its
first failure and original finalizer snapshot are retained; remaining checks
resume separately without rerunning passing runtime gates. CP-008 records this
repeated wrapper/deadline mistake; a future tooling change must measure the full
copy/validation workload and preserve every guard instead of assuming 120 s.
Canonical predecessor bytes are preserved. No completed-unit lessons file is due.
About 31 GiB was free at preflight. The timed-out guard left this turn's
11 GB disposable copy. Its unique checklist/run marker, trusted temp parent and
creation 0.071 s after the preceding execution output established ownership.
The first removal hit copied read-only module directories; a selective retry
changed permissions only inside that exact owned copy, then removed it. The
receipt `evidence/P13/graph-review-fix-final/20261025T040445.866501Z/owned-guard-scratch-cleanup.json`
retains both attempts and observes 11,059,200,000 additional free bytes, about
30 GiB available afterward. Source and original/upload/canonical preservation
are rechecked. The authorized standard cleanup audit at
`evidence/maintenance/cleanup-runs/20261025T040928.258213Z/report.json` failed
closed because sandbox process inspection was unavailable; no cache or Docker
resource was deleted and no standard cleanup apply was attempted.

The review's two P2 findings and P3 cancellation finding are corrected within
this bounded adapter slice. Next: reconcile historical proof/source integrity
without changing executed scopes, then live three-adapter rendering through the
opt-in workspace. Default product activation, postal/private composition, identity,
source admission/cross-source/India coverage, distributed recovery, operator/
device/production and full original/whole-unit acceptance remain open.

## P13-W03 production-readiness review — 25 October 2026

Historical pre-correction record; see the verified correction above.

The [scoped review](../../../evidence/P13/production-review/20261025T033625Z/review.md)
found two P2 adapter issues: its declared pool profile identity is never compared
to a typed live native proof, and pre-dispatch probing masks the owning method/
JSON/media validation errors during an outage (CP-020 recurrence). A P3 readiness
issue returns success if cancellation happens while capabilities are generated;
the pool's outer context guard limits its current effect. Three separate review
overlay cases reproduce these gaps using the existing adapter fixture and real
routing validator. Existing graph/pool race and five client tests pass. All 179
inputs of the previous combined native report still match. Runtime source and
original scenario states were not changed; findings remain open and production
approval is withheld. See the retained preflight, logs, source snapshots and
hash report for exact selection and limitations.

## P13-W03 combined live native public-stack preflight — 25 October 2026

State: implementation in progress. This is the next bounded continuation after
the public graph adapter and opt-in workspace work: it must warm one immutable
synthetic release manifest with actual Valhalla/PostGIS candidate directions,
actual Martin/tiny PMTiles/assets and actual restored Nominatim/PostGIS search
under the existing release-pool coordinator. It neither admits a source nor
activates the default product, and it cannot establish real cross-source
compatibility, India coverage, identity, distributed recovery, browser/product
mounting or production readiness. No human resource is required for the
self-authored disposable fixture.

Applicable prevention rules: CP-001, CP-002, CP-005, CP-006, CP-007, CP-009,
CP-013, CP-017, CP-018, CP-020, CP-023, CP-026, CP-027 and CP-028. In particular,
the test must preserve the existing candidate handlers' grammar failures, keep
the coordinator's live readiness/drain behavior, record stage/correlation-safe
diagnostics and distinguish a Docker/setup failure from a product result.

### Coverage and runtime preflight

| Proposed assertion | Existing owner/test body reviewed | Decision |
| --- | --- | --- |
| One pool pin names the exact graph, tile and search public URLs | `internal/releasepool/pool_test.go`, `readiness_test.go` and `http.go` cover it with synthetic backends | Extend `internal/releasepool` with one separate native test: only a real three-adapter chain can detect descriptor/handler integration drift. |
| Graph capabilities/directions remain backed by Valhalla, coverage and a certified profile gate | `internal/routing/profile_http_native_integration_test.go` and `internal/releasegraph` own the corpus/candidate contract | Reuse the immutable P09 graph/corpus/coverage bytes and the existing handler; do not create a second routing API or repeat its fault table. |
| Tile bootstrap/TileJSON reaches native Martin and pinned PMTiles/assets | `internal/releasetiles/native_integration_test.go` owns 29-tile, range/encoding and asset fault inventories | Reuse the retained read-only tiny snapshot/assets and make one representative bootstrap/TileJSON request under the common pool pin; retain its broader native transport proof separately. |
| Search reaches a restored native index and PostGIS read model | `internal/releasesearch/native_integration_test.go` owns query/reverse/detail/POI/fault/restart coverage | Reuse the retained sealed index/acquisition bytes and make one independent search request through the common pool; do not duplicate the owner fault/restart matrix. |
| Whole manifest remains a complete compatible descriptor graph | P13-W01 `releases` tests own canonical descriptor/dependency compatibility | Build all 21 descriptors in the isolated fixture and call `releases.Compatible`; non-adapter descriptor payloads are explicitly synthetic fixture records, never source admission evidence. |

The selected incremental run is one Linux/ARM64 integration binary in the
existing pinned Nominatim/PostGIS fixture, alongside one internal-network
Valhalla container and one pinned Martin container. It reuses hash-checked P09
graph/corpus/coverage, P13 tile fixtures and P13 search candidate/acquisition
bytes read-only; all mutable database state is created in the disposable search
container. Expected runtime is roughly 60--150 seconds from the prior 31-second
graph, 36-second search and 15-second tile fixture measurements. The test will
be limited to root hosting first, with no browser run: root/subpath public
transport and workspace path behavior already have distinct current owners, and
no actual browser can prove source admission. A focused ordinary race run and
integration compilation will precede the native command. Automatic retries are
off; retain the first result before any specifically justified correction.

### Focused implementation result

`internal/releasepool/composition_native_integration_test.go` owns the missing
live three-adapter seam. It builds the required complete 21-component manifest,
uses real descriptor payloads for graph, tile and search, and leaves every
non-adapter record explicitly inert and synthetic. One disposable fixture
restores the sealed Nominatim index/read model, stages retained graph coverage,
starts retained Valhalla and Martin/PMTiles/assets on an internal Docker network,
warms one release-pool set, and exercises context, TileJSON, search, capabilities
and certified directions. Hostile cookie/authorization inputs must not project.
Revoking that same set then returns `503` plus `Cache-Control: no-store` for
graph, tiles and search, without fallback.

The first run, [20261025T025247](../../../evidence/P13/release-composition-runs/20261025T025247.728860Z/report.json), stopped before the test because the isolated Nominatim recipe requires its existing owned-fixture environment guards. The next attempts, [025348](../../../evidence/P13/release-composition-runs/20261025T025348.778062Z/report.json), [025439](../../../evidence/P13/release-composition-runs/20261025T025439.489527Z/report.json) and [025554](../../../evidence/P13/release-composition-runs/20261025T025554.156239Z/report.json), retained graph-certificate failures. Safe supervisor and engine probes established the cause: port 8792 is only the supervisor's `healthz`/`readyz` surface, while the immutable pool correctly needs internally supervised Valhalla on port 8002 for `/status` and `/route`. The runner now probes both contracts and passes only the engine endpoint to `routinggraph`. One final fixture-only attempt, [20261025T025947](../../../evidence/P13/release-composition-runs/20261025T025947.987593Z/report.json), then exposed a `404`: the calculate-only profile handler was wired to an adapter whose public contract is `/directions`. The test now reuses the existing `DirectionsCandidateHandler`; no routing grammar or acceptance rule was weakened.

The fresh final [20261025T030051 run](../../../evidence/P13/release-composition-runs/20261025T030051.185520Z/report.json) passes after **28.782 seconds**. It includes focused `releasepool`/`releasegraph` race, integration compile, vet, Linux/ARM64 build, supervisor and engine probes, and `TestNativeReleaseComposition` against actual retained Valhalla/profile-corpus/PostGIS, Martin/PMTiles/assets and restored Nominatim/PostGIS bytes. All owned containers and the internal network were label-verified and removed. This is a bounded native root-hosted proof only: non-adapter manifest records are synthetic, no browser or workspace rendering ran, and it does not establish source admission, cross-source compatibility, India coverage, default product activation, postal/private composition, identity, distributed recovery, device/operator or production acceptance.

Required tracking checks also pass: scenario coverage still has 545 planned cases
with no gaps, the plan validator passes all 75 checks, and `make
contracts-check` passes. The required execution validator still reports its 70
historical-evidence input-drift findings (including the already changed profile
HTTP test and shared pitfall index); historical proofs were not rewritten or
represented as current composition evidence.

## P13-W03 bounded public graph adapter preflight — 25 October 2026

State: implementation and focused ordinary race verification are in progress.
This is an additive, opt-in release-pool component only. It neither publishes a
release nor mounts routing in the default product. Read the current OG07
plan/checklist/validation, P13-W01/P09-W01/P06-W06 prerequisite records,
current release-pool/tile/search adapters, the existing routing candidate
handler and shared automation/telemetry instructions. Applicable prevention
rules: CP-001, CP-002, CP-005, CP-006, CP-007, CP-009, CP-010, CP-012, CP-013,
CP-014, CP-018, CP-023, CP-026 and CP-027. Source admission, corpus/language,
identity/session, default mounting, India/device/operator/distributed and
production acceptance remain explicitly open. No human resource is required for
this self-authored synthetic fixture work.

### Coverage and runtime preflight

| Proposed assertion | Existing coverage and reuse | Decision |
| --- | --- | --- |
| Exact graph/profile/coverage/gate descriptor binding | `releases` owns canonical artifact/dependency validation; tile/search adapters bind their own unrelated roots | Add `internal/releasegraph` constructor tests because graph/profile/candidate-handler binding is a distinct component contract. |
| Live graph plus coverage/profile certificate is rechecked before context and every graph operation | Routing profile/directions native tests own candidate readiness; release-pool tests own whole-set context probing but use a synthetic graph backend | Add the graph adapter probe/dispatch seam; reuse the owning handler instead of creating a second routing API. |
| Only public `/capabilities` and `/directions` are reachable through the graph backend | Routing owns candidate paths; pool owns service namespace and credential stripping | Add boundary tests that reject raw/query/private/unknown paths and preserve the owner method/input responses. |
| Real G1/G2 Valhalla + coverage results survive a release-pool switch and controlled outage/recovery | `scripts/directions/probe.py` owns real candidate graph/coverage/profile construction; existing pool native test owns graph-only switch/recovery | Add a later, separately preflighted combined native fixture that composes the current graph, tile and search adapters. No old replay or synthetic GeoJSON browser run can prove that combination. |

The selected initial regression is `go test -race` for only
`internal/releasegraph` and `internal/releasepool`, expected below 10 seconds
on the pinned local toolchain. It is intentionally narrower than the existing
native adapters: this first pass is a new pure adapter seam and does not justify
a browser or whole-repository matrix. Before any combined native/browser run,
record its own source/fixture closure, unique risks, required acceptance gates
and measured expected runtime. Preserve its first browser sandbox failure
separately if one occurs; a permitted-host retry is a separate observation.

For the graph adapter's first real-engine proof, extend the existing owned
`scripts/routingprofiles/probe.py` fixture rather than create a duplicate
Valhalla/PostGIS/corpus harness. Its new source closure records the adapter,
release pool and release descriptor packages; it also requires the explicit
native subtest name in retained test output. The new assertion is distinct from
the existing 90 corpus cases: canonical descriptor construction must bind the
live graph/profile/coverage gate, `/capabilities` and `/directions` must reach
the existing candidate handler only after a fresh check, and raw/query/private
paths plus a closed adapter must be refused. Historical profile evidence is not
being reused as a pass because this source closure changed.

Selection is the one owned native profile fixture, including its current
two-package ordinary race test, integration compile, vet, graph build, one
Valhalla service and one disposable PostGIS service. The prior comparable run
took about 43 seconds end-to-end (about 18.5 seconds for native HTTPS); allow
the fixture's bounded 115 seconds. No browser, tile/search adapter, full matrix
or source admission run is selected: those establish different risks and the
combined three-service composition still needs its own preflight. Preserve the
first outcome without automatic retry.

The first native invocation is retained at
[`profile-runs/20261025T023318.085408Z`](../../../evidence/P09/profile-runs/20261025T023318.085408Z/report.json).
It failed before test execution because the current `mapsservice/postgis` pin is
ARM64 while `scripts/routingprofiles/probe.py` still requested `linux/amd64`.
Docker refused container creation; the follow-on absent-container ownership
diagnostic is a consequence, not a second product failure. The same stale
platform argument existed in three sibling routing runners that consume the
same shared pin. All four now request `linux/arm64`, while deliberate AMD64
technology comparisons remain unchanged. This is a fixed, observed setup cause,
so one fresh owned retry of the exact selected fixture is justified and remains
separate from this first evidence.

That retry reached the live candidate subtest and retained a distinct failure at
[`profile-runs/20261025T023516.951863Z`](../../../evidence/P09/profile-runs/20261025T023516.951863Z/report.json):
the direct adapter test omitted the `Content-Type: application/json` header that
the real release client sends, so the unchanged owning directions handler
correctly returned `415 UNSUPPORTED_MEDIA_TYPE`. The request fixture now sends
that contract header. This is a specific test-fixture correction, not a relaxed
handler assertion; one final fresh retry of the same scoped fixture is justified.

### Focused implementation result

`internal/releasegraph` now freezes four canonical graph descriptors and exposes
only the two existing candidate operations. Construction probes the host-owned
candidate handler and rejects a live capability response that is not the exact
synthetic, static-ETA, no-traffic/no-departure, ferry-excluding, certified
four-profile context. Each operation repeats that check before it reaches the
handler, and close permanently fences the instance. The new test is separate
from the tile/search tests because it diagnoses graph/profile/coverage drift
without mutating their independently verified native resources.

Actual command and result:

```sh
GOTOOLCHAIN=local GOTELEMETRY=off GOFLAGS=-mod=readonly \
  GOPATH=$PWD/.tools/go-path GOCACHE=$PWD/.tools/go-cache \
  .tools/go/go1.27.2-darwin-arm64/go/bin/go test -race -count=1 -timeout=90s \
  ./internal/releasegraph ./internal/releasepool
```

The final focused run passed both packages after **3.2 seconds**. The owned
native profile fixture then passed after **31.064 seconds** at
[`profile-runs/20261025T023642.011845Z`](../../../evidence/P09/profile-runs/20261025T023642.011845Z/report.json):
all 90 existing profile-corpus cases and
`P13ReleaseGraphAdapterBindsLiveCandidate` completed against one real Valhalla
graph, PostGIS coverage and a validated profile gate. It verifies descriptor
payload binding, live capability rechecks, a successful directions response,
namespace refusal and close fencing. This is not tile/search composition,
rendered browser, release admission, source or product acceptance.

Documentation coverage regeneration reports 545 planned scenarios and the plan
validator passes all 75 checks. The required
[`execution validation`](../../../execution/VALIDATION.json) is **not** a
whole-workspace pass: it retains 70 pre-existing-evidence integrity findings
because the changed profile HTTP test is an exact input of historical P02–P09
records (and the shared pitfall index is in P02-W01). Those historical proofs
were not rewritten, refreshed or called current. The scoped graph adapter proof
above remains separate; combined native tile/search/browser and original
acceptance stay open.

## P13-W03 public tile transport preflight — 25 October 2026

State: bounded native/client/shared runtime verification passes. Canonical and
final integrity status is linked by `release_transport` /
`release_transport_final_evidence` in execution state.
The user requested independent maps work while the curved-road correction chat
finishes. Read OG07 plan/checklist/validation and prior tile/search/pool records,
exact P13-W01/P09-W01/P06-W06 maps prerequisites and observations, OG01 completed
boundary/oracle lessons, current tracker/progress, shared automation and telemetry.
Applicable CP-001/002/005/006/007/009/018/023. Identity/session, source/corpus/
language and supplement stay deferred/inactive. No human upload is needed.

The actual publicmaps decoder already supports gzip/identity, native archive
ranges and public OPTIONS/CORS. `releasepool.Lease.Serve` strips negotiation,
permits no OPTIONS and drops public transport headers. A direct component pass
therefore does not establish the composed serving contract. The isolated first
regression reproduces the loss on old source; retained source snapshots precede
the fix. New work stays in scratch until the other chat's canonical closeout is
idle; exact destination hashes are checked before integration.

Coverage/reuse: extend the existing pool HTTP/credential/conditional/response
budget method with one distinct transport subtest. Retain original conditions,
revocation, generation, drain, concurrent switch and deadline assertions. Extend
the existing native tile chain at root/subpath using its Martin/archive/assets
fixture and all 29 exact native tile comparisons. Direct publicmaps tests remain
independent; no duplicate database/native graph build or rendered journey is
introduced. Transport failures use finite safe stage/cause logs with fresh
response correlation; request headers and content never enter diagnostics.

Required runtime: fresh affected four-package race inventory plus all three
native tile adapter methods; four existing standalone Chromium client checks
(two per hosting base), current lifecycle-owned CI and packaging. Native is about
20 seconds, selected browser smoke about one minute, lifecycle/CI/packaging about
3–5 minutes from previous runs; final canonical hashing/recording is additional.
No full maps/browser matrix is justified by this transport-only change. Exact
pre-edit prerequisite sources and canonical proofs remain preserved; changed
transport inputs are tested fresh rather than called unchanged reuse. Default
service mounts, production release/admission and full original gates stay open.



### Integration and observed verification

The prior curved-road chat completed before repository mutation. The final
pre-edit baseline is `evidence/P10/road-selection-baseline/20261025T004548.802914Z`.
All three existing destination hashes matched isolated preparation; the new
diagnostic file was absent. The original development reproduction, 299 input
snapshots, compile failure/retry and refined scratch sources remain under
`evidence/P13/transport-development/20261025T003927.789087Z`. The compile failure
was a duplicate test-local archive variable; the correction preserved the old
archive-byte assertion and all native journey checks. Scratch results remain
development evidence, separate from the following current repository execution.

Actual commands:

```sh
GOMAXPROCS=2 python3 scripts/releasetiles/probe.py --transport-baseline evidence/P10/road-selection-baseline/20261025T004548.802914Z
GOMAXPROCS=2 python3 scripts/releasepool/browser.py --project chromium-desktop
GOMAXPROCS=2 python3 scripts/releasepool/browser.py --project chromium-desktop --base /maps-service/
GOMAXPROCS=2 python3 scripts/releasepool/regress.py --job lifecycle --job packaging
```

The [native composition](../../../evidence/P13/tile-adapter-runs/20261025T004609.421120Z/report.json)
passes in **14.557 seconds**: all 17 affected ordinary race methods, three
native adapter inventories/19 parent-subtest events at root/subpath, all 29
exact native tile comparisons for both pins, and vet. Identity/gzip, 304/HEAD
metadata, exact full-release archive ranges/If-Range, native preflight/encoding
refusals and revocation pass without changing the 2 MiB buffer budget. Current
fixture diagnostics retain operation/run/stage/timing and safe error categories;
the pool HTTP regression independently checks safe correlated failure logs.

The first [browser attempt](../../../evidence/P13/pool-browser/20261025T004648.270938Z/report.json)
aborted during Chromium launch with SIGABRT and cleanup EPERM before a journey
ran; one test failed at startup and the next did not run. All 76 artifact/build
files remain hash-bound by the baseline's retained-attempts receipt. Its cause
is unconfirmed. Separate unchanged permitted-host [root](../../../evidence/P13/pool-browser/20261025T004719.115974Z/report.json)
and [subpath](../../../evidence/P13/pool-browser/20261025T004742.995599Z/report.json)
checks pass all four existing rendered journeys, including pixel/old/new release,
conditional, explicit expiry/reload and independent credential-omission checks.
Browser flags/assertions/deadlines and application browser sources are unchanged.

The [current scoped regressions](../../../evidence/P13/pool-regressions/20261025T004801.052101Z/report.json)
pass all eight lifecycle cases, lifecycle-owned CI with 180 ordinary Go race
methods, and five actual packaging inventories. The existing 5-second lock-wait
observation and cancellation/resource deadlines are unchanged. No native/runtime
retry is needed; the first browser launch failure is the only repository retry.
Root/subpath browser durations are 11.935/11.692 seconds. Canonical proof
continuations preserve prior executed source and outcomes rather than counting
them as fresh passes. Final integrity is linked from execution state.

Direct component evidence remains distinct from native composition, standalone
client behavior, full original scenarios and production.
No newly admitted source, default product mount or whole-unit completion is claimed.

## P13-W03 public search adapter — 23 October 2026

State: bounded native adapter verified, independent of the active P10-W04 chat.
Read current OG07 plan/checklist/validation, P13-W01/P09-W01/P06-W06 exact
dependencies and OG07/OG14/OG27 prerequisite observations; read OG15's actual
native-index/restore and discovery observations, completed OG01 lessons, current
tracker/progress, common pitfalls and mandatory automation preflight. Applicable
IDs: CP-001, CP-002, CP-004, CP-005, CP-006, CP-007, CP-009, CP-013, CP-017, CP-018.
No whole-unit lessons are due. Source/corpus/language, identity and supplemental
scope remain deferred. No new human resource is needed for this tiny fixture.

### Coverage and runtime preflight

Reviewed existing discovery handler/query/native/policy tests, searchindex
index/native guards, releasepool tests and releasetiles adapter/native runner.
Reuse the existing release-specific discovery Store, native marker/canary/dump
verification, public projection, query/language/cursor validation and pool
admission/window/drain/privacy semantics. Do not duplicate their implementations.

| Assertion | Existing owner and missing composition | Decision |
| --- | --- | --- |
| Search/POI descriptors bind sealed native index and exact database read model | searchindex verifies dump; discovery pins release/index; pool checks abstract references | Add a bounded read-model fingerprint method and distinct adapter integration case |
| Actual forward/reverse/detail/POI bytes remain pinned across whole-set switch | Existing discovery native journey has no releasepool; pool uses synthetic search | One new real-service switch journey at root/subpath; share native restore and database setup |
| Wrong descriptor/dependency/payload/read model/native marker refuses warm or serving | Existing validators own individual faults | Adapter fault table with owned mutations/restoration; reuse validators |
| Private paths/queries, credentials, cursor crossing, cancellation/close and revocation remain refused | Existing pool and discovery tests own individual contracts | Extend same adapter journey with boundary checks; retain existing ordinary regressions |
| Actual process/DB restart keeps exact binding and old/new result identity | Searchindex owns native restore/restart; discovery owns immutable source projection | Separate recovery invocation over the same owned database and retained expected bindings |

Selection: new adapter native integration/recovery; ordinary discovery,
searchindex, releasepool and releases race methods; vet and integration compile
for the affected packages; required contracts and plan/doc/source-preservation
checks. No web source, rendered user journey, SQL migration or product route
changes: no new browser matrix/full repository suite is selected. Full original
scenarios and product/source/India/operator/device/production gates stay open.

Reuse one exact-byte retained 16.9 MB tiny sealed discovery index and acquired
source after verifying recorded hashes and builder/config provenance. Restore
into one network-disabled, pinned Nominatim container with bounded CPU/memory;
create two read models with explicitly different supported coverage. Reuse setup
and immutable artifacts; isolate each mutable fault. No new national import.
Audit exact prerequisite manifests and record concurrent drift separately from
the narrower current dependencies used here. Do not refresh canonical proofs or
the shared next-action tracker while another chat owns their closeout.

Estimated native restore/test/restart and selected race checks: 2–5 minutes,
based on retained tiny discovery runs of about 45 seconds; this is an estimate,
not a measured speedup. Implementation/evidence work is additional. Record all
commands, hashes, first failures, actual timing and scope before verification.

### Observed attempts and final verification

The [first attempt](../../../evidence/P13/search-adapter-runs/20261023T114427.314832Z/report.json)
stopped before native tests because the old dispatch report's whole `go.mod` and
`go.sum` differed. The historical byte-matched module snapshots show only the
road bridge's protobuf addition. The runner now retains both full module versions
and their exact delta, verifies every other native builder/source/config byte,
and checks the actual index-builder module closure excludes protobuf. No prior
acceptance is relabelled or inferred from matching names. This is CP-006.

The [initial complete run](../../../evidence/P13/search-adapter-runs/20261023T114523.668717Z/report.json)
passed in 54.092 seconds with its earlier fingerprint/probe scope. Review extended
the existing fingerprint test to very fine geometry changes, then changed the
format to explicit complete feature EWKB so binary identity does not depend on
geometry-to-JSON display precision. The fine-coordinate assertion also passed
with the earlier format; no observed coordinate collision is claimed.

That [review run](../../../evidence/P13/search-adapter-runs/20261023T114748.791624Z/report.json)
failed in the subpath malformed-query case: HTTP 503 arrived before expected
422 because the adapter probed native readiness around the existing handler.
The underlying native unavailability cause is unconfirmed. The correction keeps
database binding checks before/after dispatch, preserves unsuccessful owning
handler statuses, and requires a complete current native probe before every
successful response. Forward/reverse retain their own pre-query native probe.
The existing fault test now sets a genuinely wrong native marker and separately
asserts valid search/detail unavailable and malformed-query 400/422. This is
CP-020; it does not relax successful native verification or change timeouts.

The [corrected run](../../../evidence/P13/search-adapter-runs/20261023T115054.485855Z/report.json)
passes the binary fingerprint and full adapter/restart inventory in 44.289 seconds,
plus all 25 selected ordinary race methods, integration compilation and vet.
The [final run](../../../evidence/P13/search-adapter-runs/20261023T115331.300263Z/report.json)
adds the explicit simultaneous native-outage/validation assertions to that same
fault test and passes **both native methods / 16 parent/subtest events** in
**35.758 seconds**, with zero retries/skips/failures. Root and `/maps-service/`
keep old forward/reverse/detail/POI results through a switch to a second actual
database read model with changed supported coverage. Cross-release cursors,
private/unknown paths, caller-controlled native options, descriptor/dependency/
payload/index/read-model faults, close/cancellation and admission refusal pass.
All 999/1000/1001-row and 1 MiB minus/exact/plus-one feature-row budgets pass,
along with coverage and very fine feature-coordinate identity checks.

An independent native binary invocation after actual database/process restart
verifies **two exact read-model bindings and seven exact response-body hashes**.
Both read models use the same restored actual Nominatim snapshot and different
supported coverage; this is not simultaneous serving of distinct native indexes.
All source/fixture hashes, actual pinned engine/database versions, resource caps,
native-log privacy and exact-ID/label owned-container cleanup are retained.

The final run reuses the preceding **25 ordinary race methods**, with zero repeat
executions, only after verifying the complete unchanged four-package dependency
input map, exact command and all retained artifacts. Only the new adapter test
and runner changed; new native integration/recovery, vet and compile run fresh.
Native tests are Linux CGO-disabled integration binaries; the ordinary race
inventory is separately labelled. The different run durations are not an
equal-workload speedup measurement.

The [independent scoped proof](../../../evidence/P13/search-adapter-runs/20261023T115331.300263Z/manifest.json)
does not replace canonical P13-W03 acceptance. The initial
[six-manifest prerequisite audit](../../../evidence/P03/prerequisite-audits/20261023T113758.859948Z/report.json)
retains P13-W01/P09-W01 route/web drift separately; P06-W06 and all three selected
P11 manifests passed their declared-byte checks then. Every existing prerequisite
input actually shared by this new backend matches its immutable manifest copy.
The new Binding file was absent from older closures and is tested fresh here.
No full canonical or whole-product acceptance is inferred from these overlaps.

Host contract and reusable command:
[RELEASE-SEARCH-ADAPTER.md](../../../docs/development/RELEASE-SEARCH-ADAPTER.md).
No application router, web source, installed migration, source original, active
release or shared execution tracker is changed by this slice. Original/full
scenario outcomes stay open. Main-product/browser composition, native namespace/
transport hosting for distinct indexes, distributed retention/reconstruction,
actual source/India/operator/device/production acceptance remain open. No new
human upload or completion-only unit lessons are due.

### Closeout gates and concurrent limitations

The [retained closeout](../../../evidence/P13/search-adapter-closeout/20261023T115643.593212Z/report.json)
passes all 16 contract cases, contract consistency, 75 plan/document checks,
doctor and the final independent adapter proof's full declared-byte integrity
audit. The shared execution validator remains failed on existing route/web
input hashes while P10-W04 is active. Its raw result and exact changed-path
inventory are retained; those are outside this additive backend's source
closure. No global execution pass, proof refresh or original-scenario advancement
is claimed. Source originals, scenario statuses and recorded active resources
are checked separately at this closeout boundary.

Disk was 94% used with about 28 GiB available. The required on-demand cleanup
audit [failed closed](../../../evidence/maintenance/cleanup-runs/20261023T115658.729137Z/report.json)
because process inspection (`ps`) is unavailable in this context. It deleted
zero paths/Docker resources. The adapter runner separately removed only its own
container after exact ID/label verification. Broader disposable-cache cleanup
waits for the other chat's runners to finish and permitted process inspection.
This maintenance limitation does not invalidate the native adapter proof.

## P13-W03 public tile adapter — 23 October 2026

State: bounded native adapter verified, independent concurrent slice. The other
active chat owns P10-W04 native saved paths. This slice adds `internal/releasetiles`
and `scripts/releasetiles`; it does not edit its routing/web files, canonical
proofs, shared execution tracker or active releases. Full original acceptance
and the existing P13-W03 proof retain their earlier scope.

Read OG07 plan/checklist/validation and implementation observations, the current
maps completion review, exact P13-W01/P09-W01/P06-W06 dependencies, OG14/OG27
prerequisite observations, OG01's completed lessons, common pitfalls and the
automation preflight. Other owning units remain unfinished without lessons.
Applicable rules: CP-001, CP-002, CP-004, CP-005, CP-006, CP-007, CP-009, CP-013, CP-017,
CP-018. Reuse the existing publicmaps/mapassets validation and releasepool
admission/retention lifecycle rather than adding competing implementations.

### Coverage and runtime preflight

Existing bodies reviewed: `internal/publicmaps/hosting_test.go`,
`native_integration_test.go`, `internal/mapassets/assets_test.go`, and
`internal/releasepool/pool_test.go`. Existing tests already own archive corruption,
tile hash/XYZ equality, schema metadata, style source restrictions, asset hash,
per-file/bundle limits, conditional semantics, credentials, admission revocation,
drain and window boundaries. Reuse those source/tests unchanged.

New distinct adapter integration assertions:

| Assertion | Existing coverage and gap | Decision |
| --- | --- | --- |
| Six release descriptors bind actual snapshot/schema/bundle bytes and exact dependencies | Release manifest tests use synthetic payloads; publicmaps/mapassets have no release descriptor | New adapter binding case; reuse strict descriptor decoder |
| Every served URL in real TileJSON/style/font/glyph/sprite chains stays on one release and trusted public base | Pool tests use JSON/GeoJSON synthetic adapters | New real-artifact chain case at both hosting prefixes |
| Old native tile/assets remain on their own set through publication, conditional revalidation and source-file changes | Pool tests cover retention abstractly; mapassets tests cover immutability separately | Extend real-artifact chain with switch/revalidation and copied fixture mutation |
| Corrupt/mismatched descriptor, schema, bundle, upstream and cancellation refuse construction without changing active set | Individual validators exist; composition does not | New adapter fault table with isolated copied input only for mutation faults |
| Native Martin bytes agree with decoded retained archive for every declared tile | Existing publicmaps native suite owns full native protocol | New integration compares adapter output to independently extracted MBTiles bytes; no new graph/DB/browser build |

Selected regression: pinned Go race tests for `releasetiles` (integration),
`releasepool`, `publicmaps`, `mapassets`, and `releases`, plus vet/compile on the
new package. Build the existing tiny archive snapshot and asset bundle once
with existing `pack.py`/`build.py`; start one capped pinned Martin container.
Input hashes include those builders, fonts/glyph provenance and all affected
Go package dependencies. Verify exact canonical prerequisite closures before
reuse and after concurrent work; retain drift as unavailable reuse, never a
new pass. No existing browser or whole-product result is counted as fresh.

Expected time: 1–3 minutes for the native scoped run with the installed toolchain
and image (estimate, not a measured speedup). Whole product/browser/SQL matrices
are not required to verify this new unmounted package because existing runtime
sources and user journeys remain unchanged. Full original P13-T003/T013/T025,
production admission, actual source/India/device, search adapters, main client
mounting, distributed retention and PMTiles range/encoding/CORS through the
existing pool HTTP boundary remain open. This slice serves the pool's existing
bounded identity GET/HEAD contract; it does not extend that transport contract.

No new human resources, national build, paid provisioning or whole-unit lessons
are required. Evidence, failures, originals/uploads and active state stay retained.

### Verified execution and remaining scope

The additive Go adapter now binds six exact canonical descriptors to the actual
public snapshot, shared schema and complete asset bundle, then reuses the
existing native/asset decoders. All served TileJSON/style/font/glyph/sprite links
contain the trusted origin/base and one complete release hash. Backend maps are
copied, source bytes are frozen, Close fences an instance, and admission/window/
conditional checks stay owned by the existing pool. Existing application sources
and canonical proofs are unchanged by this chat.

The [first native attempt](../../../evidence/P13/tile-adapter-runs/20261023T111458.514120Z/report.json)
passed three integration methods (19 parent/subtest events) and all 17 selected
ordinary race methods in **19.727 seconds**. It is retained with its narrower
same-payload switch scope. Review strengthened the existing switch journey so
S2 changes actual style bytes as well as URLs, with independent literal old/new
style names. This extends the same clear contract rather than adding another
test. The native fixture reuses tile/font/glyph data; the green style derivative
and its corrected bundle hash are retained separately.

The [current native run](../../../evidence/P13/tile-adapter-runs/20261023T112003.605212Z/report.json)
passes all three integration methods/19 events at root and subpath in
**12.737 seconds**, with no retries, skips or failures. Both pins independently
match all **29 actual Martin tiles** against gzip-decoded retained MBTiles bytes.
Old style bytes and release-aware conditional identity survive a switch to the
changed green style; wrong asset namespaces, live/catalogue/private-query paths
are refused. Descriptor hash/payload/dependency/schema/leaf/archive/upstream and
cancellation faults, current revocation, source mutation, closed readiness and
2 MiB minus/exact/plus-one archive budgets pass. Padded transport-limit fixtures
are structural derivatives, not additional native archive-format acceptance.

All **17 unchanged ordinary race methods** are reused from the first run after
verifying every declared artifact, actual unchanged dependency and exact command.
Only the new runner and adapter integration-test file differ; neither is used by
those four ordinary package inventories. The current native suite and vet run
fresh. No browser, SQL registry/restart or historical product pass is counted as
fresh. The [independent scoped proof](../../../evidence/P13/tile-adapter-runs/20261023T112003.605212Z/manifest.json)
retains both the precise reuse decision and the 48-source/provenance input map.

The [initial broad prerequisite audit](../../../evidence/P03/prerequisite-audits/20261023T110654.893524Z/report.json)
correctly reports route/web input drift from concurrent P10-W04 work. It remains
failed and is not relabelled. All overlapping inputs actually used by this new
backend match the five retained prerequisite manifests; each immutable manifest
snapshot and relevant digest map is retained in the native report. Full canonical
prerequisite integrity/current product acceptance is not inferred from that
narrow overlap. A later main-owner continuation must resolve its own changed
sources and proofs. This chat changes no shared tracker or canonical manifest.

Original source/scenario bytes and recorded active releases/resources match
before/after. No whole-unit lessons are due. Required full original scenarios,
real-source admission, India/device/operator/production, search, product/client
mounting, tile range/encoding/CORS and distributed retention remain open.

At idle, disk usage was 94% with about 29 GiB available. The authorized cleanup
audit [failed closed](../../../evidence/maintenance/cleanup-runs/20261023T111550.751998Z/report.json)
because this context cannot run `ps`; zero files or Docker resources were removed.
The other implementation chat remains active, so cache deletion is deferred
until its runners finish and the ownership/process audit can run. The new runner
removed only its own Martin container after exact ID/label verification.

Reusable command and host integration:
[RELEASE-TILE-ADAPTER.md](../../../docs/development/RELEASE-TILE-ADAPTER.md).

The first [final documentation check](../../../evidence/P13/tile-adapter-closeout/20261023T112443.460542Z/report.json) passed source/artifact/native-fixture integrity and contracts, then rejected an extra unit-root Markdown file. The plan validator permits only plan/checklist/validation, implementation and completion-only lessons there. The independent record is now folded into this existing implementation file; its first bytes remain in that failed receipt. Recheck only the affected plan/docs gate; native source is unchanged. This recurrence is recorded under CP-007.

[Final scoped integrity and corrected documentation checks](../../../evidence/P13/tile-adapter-closeout/20261023T112701.658162Z/report.json) retain the first failure, current artifact/native fixture hashes and the selective planning retry.

## P13-W01 compatible release sets — 22 October 2026

**State:** verified in unmounted engineering scope; full P13-W01/OG07 and all original scenario outcomes remain open.

Read the owning plan/checklist/validation and P13 milestone, exact P04-W05 and
P10-W01 canonical proofs (both exact-current before edits), their owning OG06/OG19
implementation observations, current maps-first checkpoint/policy, contracts and
automation rule. Only OG01 has completed-unit lessons; its boundary/oracle and
environment lessons were read. OG06/OG19 remain open with no whole-unit lessons.
Applicable common pitfalls: CP-001, CP-002, CP-003 (no fixed-array decoding), CP-004,
CP-005, CP-006, CP-007, CP-008, CP-009, CP-015, CP-016. Linked catalogue rejection/bounds/
recording source and evidence were inspected. UI-only pitfalls do not apply to
this unmounted domain.

The Go domain freezes 21 exact required component descriptors and checksummed
bounded payloads, required dependency edges, explicit UTC source skew and evidence,
current distinct publisher review, whole-set CAS publication/revert, withdrawal,
durable actor-scoped receipts/audit/outbox and a complete request snapshot.
Actual serving pools, client pinning, source adapters/native decoders and product
identity/API mounting are separate. Registry payloads here are synthetic fixture
bytes; their descriptors are operator boundary inputs, not real compatibility or
source admission proof. Default mode refuses synthetic artifacts.

### Observed first failure

[First native run](../../../evidence/P13/releases-native/20261022T132330.449190Z/report.json)
failed before preparation because PostgreSQL requires UPDATE privilege for shared
row locks. Migration 0023 now grants UPDATE only on a constant CHECK-constrained
guard. Payload, descriptor and eligibility remain operator-only. Explicit service
SQL denials cover the boundary. This observation is indexed as CP-015. Subsequent
native verification and required regressions are pending.

Original source documents/scenario outcomes, current resources/releases, uploads,
previous proofs and failed attempts are preserved. No human upload is needed for
the synthetic engineering slice. Source/India/operator/production and authenticated
product gates remain open. No whole-unit lessons file is due.

The expanded [16-inventory native attempt](../../../evidence/P13/releases-native/20261022T132635.454330Z/report.json)
passed the application checks, but the schema harness still passed a copied
catalogue environment-variable name. It consequently produced no manifest file
and correctly failed schema validation. The runner now passes the release capture
variable. The failure remains distinct; no schema or restart pass is attributed
to that attempt. The final native command must complete both gates.

### Pre-acceptance review and environment retry

UTC validation originally compared time-location identities. Code review found
that a valid numeric `+00:00` offset can be associated with the local location.
The parser now checks the numeric zone offset; an independent positive/negative
offset assertion and the [exact-current native/schema/restart run](../../../evidence/P13/releases-native/20261022T133430.326609Z/report.json)
pass. Earlier native runs remain scoped historical evidence. This is CP-016.

The [first regression sequence](../../../evidence/P13/release-regressions/20261022T132929.104184Z/report.json)
passed database/jobs/metadata/catalogue/permissions/controls, then hit the known
restricted-context Chromium SIGABRT/EPERM before any foundation check passed.
That launch should have used the documented permitted host path; the first failure
and 69 unexecuted checks remain retained. The selective resume verifies exact
passed-child hashes and reruns the failed browser plus pending lifecycle/packaging
gates through permitted host execution. No product browser pass is attributed to
the failed launch. This recurrence is recorded under CP-009.

## Verified evidence and remaining boundary

The P13-W01 unmounted release-domain engineering slice is verified: 21 required
component descriptors and checksummed bounded payloads; exact dependency and
source-skew gates; distinct current publisher review; atomic whole-set CAS
publish/revert and rejection withdrawal; durable receipts/audit/outbox.

All 16 native inventories, independent schema checks and actual database/process
restart pass, including publisher backend termination before commit, concurrent
publishers, current authority, quotas and service-role isolation. The 23-migration
database, ingestion-job/metadata prerequisites, catalogue, permissions/controls,
161 Go race methods, 70 fresh foundation browser checks, eight lifecycle and
five packaging cases pass. The 850 unchanged feature-browser checks retain their
P12-W05 historical scope; no rendered release publisher journey was added.

[Canonical proof](../../../evidence/P13/P13-W01/manifest.json) and
[OG07 record](implementation.md)
retain exact inputs/artifacts, first failures, selective attempts and
96 versioned predecessor proofs.

Native source/component decoders and registry admission adapters, product identity/
mounting, actual serving pools/client pinning, full original scenarios, source/
India/operator, physical-device and production acceptance remain open. Synthetic
payloads establish checksum/dependency contracts only. Original sources/scenario
outcomes, uploads and active resources/releases remain preserved. No immediate
human upload or whole-unit lessons is due.

Next safe maps work is P13-W03 / OG07 blue/green graph/tile/search serving pools and client release pinning using exact P13-W01/P09-W01/P06-W06 maps prerequisites. Read owner contracts and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further languages/source/corpus follow-up deferred; actual source/operator/physical-device/full original/production gates remain open. No next package is started.

- [Current native report](../../../evidence/P13/releases-native/20261022T133430.326609Z/report.json) retains all 16 inventories, source/SQL/binary/image hashes, bounded owned resource configuration and real restart. The registry contains independently authored synthetic descriptors and actual checksummed fixture bytes, not native decoded source artifacts.
- [Current required regressions](../../../evidence/P13/release-regressions/20261022T133533.943282Z/report.json) retains exact child reports and attempts. `python3 scripts/releases/regress.py --resume <report>` reuses only passed children with exact inputs/artifacts.
- [Acceptance composition](../../../evidence/P13/release-acceptance/20261022T134540.356746Z/receipt.json) preserves 96 prior canonical proofs and three explicit shared-file diffs. Existing migration SQL 0001–0022 and application/UI behavior are unchanged.
- Reusable commands: `make releases-test`; `python3 scripts/releases/regress.py`; `python3 scripts/releases/finalize.py --baseline <absolute baseline>`.

The source registry is a trusted operator interface. A descriptor's matching hashes
cannot prove native schema/engine/asset semantics, source rights or quality. Real
admission adapters must establish that evidence independently. Actual services
are unmounted and retain their previous release state. Artifact admission changes
are operator-only and require rejecting affected sets before withdrawal; readmission
requires fresh review and explicit publication. The domain does not implement
security-state disaster reconciliation or overwrite private user rows.

## P13-W03 blue/green pools and client pinning — 22 October 2026

**State:** maps engineering slice verified; full original/native cross-service/product/production acceptance remains open.

The current checkpoint selected W03 under the exact P13-W01/P09-W01/P06-W06
maps prerequisites. All three canonical input/artifact closures were checked
before edits in `evidence/P13/pool-baseline/20261022T150620.451280Z/report.json`.
The owning plan/checklist/validation, actual OG14/OG27 observations, release and
public asset contracts, automation rule and OG01 completed-unit lessons were read.
OG07/OG14/OG27 remain unfinished and have no whole-unit lessons. Applicable
pitfalls: CP-001, CP-002, CP-004, CP-005, CP-006, CP-007, CP-009, CP-013, CP-015,
CP-016, CP-017. Current linked source and owning evidence were inspected. Browser launches
use the permitted host path documented in `docs/testing/MACOS-BROWSER-LAUNCH.md`.

`internal/releasepool` coordinates three explicitly supplied public adapters under
one copied immutable release context. Warm probes are all-or-nothing; request
chains retain one set across publication; old sets have a frozen supported window;
retirement waits for the window and executing leases. Missing/unwarmed sets never
fallback to another release. Four sets, 32 chains per set, bounded request contexts
and 2 MiB buffered responses bound this engineering interface. Current admission
and candidate review revision are checked before projection; readmission cannot
revive an old adapter generation. Private projection is excluded. The standalone
TypeScript example freezes the first pin, omits credentials and requires explicit
renderer recreation on expiry/upgrade.

### Observed harness failures and corrections

- `pool-registry-native/20261022T151155.760147Z` failed before application tests:
  its copied shell command parsed an unquoted regular-expression parenthesis.
  The runner now invokes the test binary directly with structured arguments.
- `pool-registry-native/20261022T151358.695721Z` ran the new lookup inventory before
  the predecessor database seed because Go registered its source file first.
  The lookup now runs as the final explicit subtest of the owned seeded inventory.
  No environment/registry pass is attributed to either failure.
- `pool-browser/20261022T152550.381799Z` stopped at TypeScript compilation. Pinned
  MapLibre's declarations exclude Fetch's `omit` value even though existing public
  adapters and the runtime use it. The example now reuses their narrow boundary
  cast; raw ingress must separately establish actual credential omission.
- `pool-browser/20261022T152649.141868Z` hit the default seven-second assertion
  during initial worker loading. The retained trace has valid style/GeoJSON HTTP
  responses but a still-empty first raster. The new fixture now reuses the
  existing independent-map suite's 20-second initialization allowance. It retains
  the same ready and independent visible-line predicates; this is no performance
  acceptance claim. Current focused/full verification remains required.

Actual bounded native G1/G2 chain checks and current release registry/restart
proof have passed in separate reports. Current source changed during subsequent
review, so final exact-current proof and required regressions still need completion.
Original sources, scenario outcomes, active resources/releases, uploads and prior
proofs remain preserved. No whole-unit lessons file or new human upload is due.

Pre-acceptance review found an early-close/drain hazard: cancellation immediately
released the lease count while a callback could still be running. An operation
guard now keeps it counted through callback return, with a deadline check before
projection. The barrier-controlled regression passes in the current native/race
report; this is CP-017, a review finding rather than a production incident.

### Required CI scan budget recurrence

The first W03 regression sequence passed database/jobs/metadata/catalogue/
permissions/controls and all 70 current foundation browser checks. Its lifecycle
inventory passed seven cases, then nested CI's repository scan exceeded the
unchanged 120-second deadline. The failed parent is
`evidence/P13/pool-regressions/20261022T153138.743570Z/report.json`; the nested
traceback is retained in
`evidence/P03/lifecycle-commands/20261022T153921.029008Z/14.stderr`.
An unchanged complete diagnostic scanned 339,718 candidates with no findings in
138.903 seconds; this is not CI deadline acceptance.

Following CP-008, the guard now uses four bounded POSIX worker processes instead
of threads, with the same serial scanner, input set, batches, maximum file size,
signatures, path rules and deterministic finding order. Unsupported fork platforms
retain the bounded threaded fallback. Dynamic test-module registration makes its
existing independently authored serial/parallel parity fixtures available to fork
workers. All nine Python foundation tests pass; the exact before bytes and diffs
are in `evidence/P13/pool-guard-optimization/20261022T154625.851686Z/report.json`.
The unfinished lifecycle/CI/packaging gates are resumed separately; current nested
runtime verification is required. Passed product/browser/native checks need no
repeat for this tooling-only scheduling correction.

## Verified P13-W03 evidence and remaining boundary

The P13-W03 unmounted engineering coordinator and standalone public client are
verified: complete warmed graph/tile/search adapter sets; immutable bounded
request chains; explicit old-client windows and safe drain/retirement; current
admission/review-generation checks; bounded public projection; release-aware
conditionals and explicit reload/upgrade errors.

All **20 current browser checks** pass at root and `/maps-service/` in five pinned
projects, with mobile settings explicitly emulated. Actual pinned native G1/G2
engines preserve graph/profile identity across a switch. Seventeen durable
registry inventories, schema checks, real database/process restart, eight pool
race methods and all required database/jobs/metadata/catalogue/permission/control,
CI, 70 fresh foundation-browser, eight lifecycle and five packaging gates pass.
Three current desktop/emulated-mobile rasters were reviewed. The 850 unchanged
product feature-browser checks retain their P12-W05 historical scope.

[Canonical proof](../../../evidence/P13/P13-W03/manifest.json) and the
[OG07 record](implementation.md)
retain exact sources, commands/hashes, first failures, selective attempts and the
92 versioned predecessor proofs with exact shared-tooling continuation diffs. No original scenario is marked passed.

Native G1/G2 fixtures use tiny self-authored OSM; coordinator registry/tile/search
and browser style/GeoJSON/route/search adapters are synthetic. Complete native
cross-service/artifact admission, product mounting/identity, distributed retention
and restart reconstruction, full original/source/India/operator/physical-device
and production acceptance remain open. Sources, uploads, user/release state and
active resources remain preserved. No immediate human upload or whole-unit
lessons is due.

Continue P13-W04 / OG07 section/path rebinding and graph-upgrade review queues using exact P13-W01/P10-W06/P10-W07 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further language/source/corpus follow-up deferred. Actual native cross-service integration, source/operator/device/full original/production gates remain open. No next package is started.

Reusable commands are in [RELEASE-POOLS.md](../../../docs/development/RELEASE-POOLS.md).

- [manifest proof](../../../evidence/P13/P13-W03/manifest.json).
- [registry proof](../../../evidence/P13/pool-registry-native/20261022T152932.682524Z/report.json).
- [native proof](../../../evidence/P13/pool-native/20261022T153010.818513Z/report.json).
- [root proof](../../../evidence/P13/pool-browser/20261022T153009.554213Z/report.json).
- [subpath proof](../../../evidence/P13/pool-browser/20261022T153135.620887Z/report.json).
- [regressions proof](../../../evidence/P13/pool-regressions/20261022T154726.404442Z/report.json).
- [visual proof](../../../evidence/P13/pool-visual-review/20261022T153236.038362Z/report.json).


The [current nested CI](../../../evidence/P03/ci-runs/20261022T154907.292141Z/report.json)
passes all 13 commands, 169 top-level Go race methods, nine Python foundation
methods and its full 340,332-candidate repository scan within the unchanged
120-second command budget. The [resumed regression sequence](../../../evidence/P13/pool-regressions/20261022T154726.404442Z/report.json)
reuses seven exact-current passed children and separately passes fresh eight-case
lifecycle/CI and five-case packaging. The earlier timeout remains retained.
The [composition receipt](../../../evidence/P13/pool-acceptance/20261022T155248.365838Z/receipt.json)
versions 92 prior canonical proofs; unchanged application/native/browser behavior
was not rerun for the guard's scheduling-only change. The complete native/compiler
closure is hash-bound through pre-edit source baselines, actual per-run snapshots
and current CI. No omitted dependency is inferred from matching output alone.

## P13-W04 graph-upgrade reviews — 22 October 2026

**State:** unmounted queue engineering verified; full original/native/product/production acceptance remains open.

Read the owning plan/checklist/relevant validation and P13 milestone, current
checkpoint/tracker/maps-first policy, exact P13-W01/P10-W06/P10-W07 canonical
closures and OG07/OG22/OG23 observations, common pitfalls and OG01 completed-unit
lessons. The three prerequisite manifests were exact-current before edits in
`evidence/P13/rebinding-baseline/20261022T160227.780374Z/report.json`. OG07/OG22/
OG23 remain unfinished and have no whole-unit lessons. Applicable pitfalls:
CP-001, CP-002, CP-004, CP-005, CP-006, CP-007, CP-009, CP-015, CP-016. Linked
current road-review/control/release/authority code and actual evidence were read.
UI-specific pitfalls and pool draining do not apply to this unmounted queue.

### Design and review boundary

`internal/graphupgrade` records 1–128 unique current subjects against exact source
and target admitted release reviews, a configured immutable target catalogue and
explicit descriptor-pinned native profile bridges. Every mutation uses the release
service's new `Hold` boundary to retain admission/artifact row locks through the
routing commit; routing receives no spatial/private privileges. The 32-job ledger
and eight-attempt generation/delegation fences are explicit engineering bounds.
Owner seek pagination supports recovery/cancellation discovery; detailed reads
recheck every referenced ACL and distinguish historic pins from current admission.
Stale subject heads are visible and cannot be overwritten.

Explicit road accept/quarantine borrows the outer routing transaction and delegates
to the existing reviewed mapping domain. A decision/audit failure rolls back both
queue and section. Split/merge preserves direction, scope and trace meaning;
deleted/realigned/reused associations stay quarantined on G1. No record follows a
section implicitly; correction produces a draft requiring separate publication.
Saved paths support retained history only, with no engine-replay claim or copied
notes. Typed controls remain bound to their original approvals; target compilation
refuses an incompatible required rule. Fresh revision/withdrawal and distinct
approval remain explicit owning-domain actions. Release publication, product UI,
actual native catalogue import, distributed workers, catalogue review-verifier
integration and scale/retention are not implemented by this queue.

### Observed attempts and corrections

Early compile diagnostics caught incorrect fixture API/type names and embedded
Go literal fields. `evidence/P13/rebinding-build/20261022T160940.014846Z/` retains
the command/diagnostic but lacks an exact initial source snapshot; it is diagnostic
history only, never current application proof. The reusable native runner captures
exact sources before build, and subsequent failed/passing native runs retain them.
The initial native attempt at `rebinding-native/20261022T161021.989278Z` passed the
queue/retry check and refused metadata publication because the publisher lacked
road/section read grants. Correct subject grants isolate the intended review test.

The first database regression at `database-runs/20261022T161445.201584Z` exposed a
hard-coded injected future version colliding with the new real migration 0024.
Future fixture versions/names now derive from the embedded catalogue length;
installed-count expectations remain independently 24. The next build at
`database-runs/20261022T161651.721080Z` caught the test SQL helper's fixed signature.
It now accepts structured arguments. The passing native database retry is
`database-runs/20261022T161712.327076Z`. These test-fixture failures and fixes are
indexed under CP-001; no serving/user state was reset or changed.

The native runner's first input inventory included dependency test files that are
not compiled into the graph-upgrade binary. Its current inventory includes every
production Go/SQL dependency, graph-upgrade tests and actual compiler/config/
schema helpers, with per-run snapshots. The passing final queue run is
`evidence/P13/rebinding-native/20261022T161648.196623Z/report.json`; earlier 15/16-case
passes retain their own pre-review scope. No passed product journey is repeated
for document bookkeeping. Current required regressions are still pending here.

See [the reusable contract](../../../docs/development/GRAPH-UPGRADE-REVIEWS.md).
Original sources/scenario outcomes, uploads and active resources/releases remain
preserved. No immediate human upload or whole-unit lessons is due.

A read-only precomposition audit ran concurrently with lifecycle/CI and failed
when the pinned `maplibre-gl.mjs` path was temporarily absent; the next direct
inspection found it present. The exact removal owner is unconfirmed. The
[diagnostic receipt](../../../evidence/P13/rebinding-preflight/20261022T162726.571846Z/report.json)
is retained under CP-006. Final composition waits for build completion and
requires all exact hashes; this observation cannot excuse persistent drift.

### Verified W04 composition and remaining boundary

P13-W04 unmounted graph-upgrade queue engineering is verified. Jobs pin both
release review generations and trusted catalogue/profile bridges. Explicit road
split/merge/quarantine decisions commit with the queue, audit, receipts and
outbox. Current authority, source revisions, generation/delegation limits and
revoked-input cancellation are enforced. Stored saved paths stay immutable;
control approvals never migrate to G2.

All **16 native inventories**, independent schema checks and actual database/
process restart pass. The 24-migration database and required release/road/saved/
typed-control/jobs/metadata/catalogue/permission/control gates, 170 top-level
Go race methods in current CI, 70 fresh foundation-browser checks, eight lifecycle
and five packaging cases pass. The 850 unchanged feature-browser checks retain
P12-W05 historical scope; no rendered queue/product review journey is claimed.

[Canonical proof](../../../evidence/P13/P13-W04/manifest.json) and
[OG07 record](implementation.md)
retain commands/hashes, first failures, selective attempts and
98 versioned predecessor proofs with exact shared-file diffs.
[Reusable commands](../../../docs/development/GRAPH-UPGRADE-REVIEWS.md) retain the contract.

Release payloads, straight-edge catalogues and route observations are synthetic.
Actual native source/catalogue adapters and retirement/replay, rendered product
identity/review, distributed workers/catalogue verifier/retention, all original
scenarios, source/India/operator/device and production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human upload or whole-unit lessons is due.

Continue P13-W05 / OG07 expand/migrate/contract database upgrade and application rollback tests using exact P13-W01/P03-W04 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains source-admission-gated and P13-W06 waits on its full dependencies. Keep identity/session and further language/source/corpus follow-up deferred. Full original/native source/operator/device/production gates remain open. No next package is started.

- Native/schema/restart: `evidence/P13/rebinding-native/20261022T161648.196623Z/report.json`.
- Current required regressions and CI: `evidence/P13/rebinding-regressions/20261022T161712.161899Z/report.json`.
- Composition receipt: `evidence/P13/rebinding-acceptance/20261022T163153.847800Z/receipt.json`.
- Final integrity report is linked by `execution/STATE.json` and `CHECKPOINT.json`.

Historical reports above retain their original scope and pending-at-that-time
wording. This verified composition supersedes their pending state without erasing
any failed attempt. No full original scenario or whole-unit completion is claimed.


## P13-W05 database upgrade and rollback regression suite — 22 October 2026

**State:** bounded validation engineering verified; full original/product-version/production acceptance remains open.

Read owning plan/checklist/validation, shared automation, checkpoint/tracker,
P13 migration/recovery contracts, exact P13-W01/P03-W04 prerequisites and current
OG07/OG04 implementation observations, plus completed OG01 lessons. OG04 and
OG07 remain unfinished and have no whole-unit lessons. The pre-edit baseline
`evidence/P13/upgrade-baseline/20261022T170856.165124Z/report.json` verifies
all three P13-W01/P03-W04/P13-W04 current input closures. Applicable pitfalls:
CP-001, CP-002, CP-005, CP-006, CP-007, CP-008, CP-009, CP-013 and CP-015.
The current migration runner, service role grants, release CAS/revert and
area/metadata/saved-route authority stores were inspected. Browser/pool-specific
rules have no changed product boundary here.

### Test boundary and independent oracles

The new `make database-upgrade-test` uses the actual forward migration runner
with integration-only SQL fixtures. Installed migrations 0001–0024 remain exact.
Two separate fixture-consumer processes implement explicit old/new SQL shapes;
they are not historical product binaries or APIs. Expansion/backfill/contract
and a compatibility floor belong to this rehearsal only. No production startup
schema guard or distributed drain mechanism is claimed. A two-row checkpoint,
pre-commit advisory barrier, actual process kill, row-lock refusal and immutable
payload/history expectations independently constrain recovery. Contract must
refuse both incomplete backfill and live legacy consumers. Expected SQLSTATEs,
row counts, values and 250-ms lock/one-second statement budgets are authored in
the test; measured refusal allowances are bounded separately.

The second inventory uses real release, validated area, metadata and immutable
saved-route domain APIs. Two independently reviewed synthetic sets are activated;
new content, grants and revocations are acknowledged under the newer set. The
old whole-set pointer is restored through the existing release store. Independent
sorted JSON hashes cover every spatial/routing base table, including grants,
immutable revisions, events, receipts and outbox. Saved path bytes and revoked
access are checked again; idempotent creation cannot add a duplicate event.
Actual database stop/start and fresh processes check rehearsal and user-domain
state after rollback. These fixed-principal/native checks are not product UI.

### Observed first attempts

- `upgrade-native/20261022T171212.297586Z`: all five initial schema inventories
  pass. Actual metadata read correctly refuses a viewer granted only the record;
  the subject area also needs read permission. The fixture now grants both before
  independently revoking record access. This is CP-001 non-target authorization
  setup, not a product access fix.
- `upgrade-native/20261022T171342.334003Z`: the initial schema inventory, actual
  rollback across all 55 user tables and database/rehearsal restart pass. This
  remains a narrower historical inventory; later added independent incomplete-
  backfill and user-domain restart assertions require their own current run.
- `upgrade-native/20261022T171502.914153Z`: the new incomplete-backfill case passes,
  then the following overlap case finds a closed pipe. Restarting the consumer
  inside a subtest registered cleanup at that subtest's end. Restart now occurs
  in the parent test scope, matching its intended overlap lifetime (CP-013).
  The failed attempt stays separate; no semantic/lock assertion was weakened.

No new human input or whole-unit lessons is due. Actual product versions/startup,
distributed consumer inventory/draining, large backfills, native source/India,
operator/physical-device and full original/production acceptance remain open.

### Verified W05 composition and remaining boundary

The P13-W05 validation engineering slice is verified. Six owned SQL-consumer
inventories exercise expansion, bounded checkpoint backfill/kill/retry,
independent current owner/revision checks, unknown-field retention, live-old and
incomplete-backfill contract refusal, lock budgets and unsafe downgrade denial.
Actual release/area/metadata/saved-route stores retain all **55 spatial/routing
base-table hashes**, grants/revocations, immutable history, receipts/outbox and
selected path across synthetic whole-set rollback. Both rehearsal and actual
user-domain state pass real database/process restart.

Current unchanged 24-migration database and 16 release-native inventories,
CI with 170 Go race methods through eight lifecycle cases and five packaging cases pass. Existing **920
browser checks** retain exact P12-W05 historical scope; no new rendered journey
is introduced. First attempts and current evidence stay separate. The canonical
[proof](../../../evidence/P13/P13-W05/manifest.json) and
[OG07 record](implementation.md)
retain input/artifact hashes and 99 versioned predecessor proofs.

SQL versions/floors/contract and backfill policies are test-only rehearsal
fixtures. Installed migrations and application/browser behavior are unchanged.
Actual prior/current product binaries, API/browser mixed-version negotiation,
production startup/contract gates, distributed draining, large backfills and full
original/source/India/operator/device/production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human resource or whole-unit lessons is due.

Continue the maps-core completion review against every remaining tracker implementation and exact prerequisite evidence. P13-W05 bounded upgrade tests are verified; actual product-version/startup/distributed upgrade gates remain open. P13-W02 and P13-W06 remain source-admission/dependency-gated. Identify independent unfinished maps implementation before any next package; do not unlock identity/session until the required recorded maps completion review. Further language/source/corpus follow-up stays deferred. Preserve original scenarios, sources, uploads and active resources/releases.

- Native inventory: `evidence/P13/upgrade-native/20261022T171642.873374Z/report.json`. Six schema inventories plus actual-domain
  rollback and both independent restart processes pass. DDL refusal 264 ms,
  backfill lock refusal 256 ms, independent editor operation 2 ms; these tiny
  engineering measurements establish no rated deployment performance.
- Affected regressions: `evidence/P13/upgrade-regressions/20261022T171738.929375Z/report.json`; current database foundation,
  release domain, CI/lifecycle and packaging pass. See child reports for exact
  commands and top-level race counts; hosted CI was not dispatched.
- Composition: `evidence/P13/upgrade-acceptance/20261022T172300.874259Z/receipt.json` preserves the exact test-only Makefile addition,
  predecessor manifests and historical failures. All original scenario statuses
  remain unchanged; P13-W05 and OG07 remain in progress for full acceptance.
- Reusable command: `make database-upgrade-test`; scope and operator forward-
  recovery guidance: [DATABASE-UPGRADES.md](../../../docs/development/DATABASE-UPGRADES.md).

## Maps completion review — 23 October 2026

The [46-package review](../../../docs/implementation-plan/14-MAPS-COMPLETION-REVIEW.md)
finds unfinished independent maps implementation; it does not unlock identity.
P10-W02 native catalogue/curved-edge/fraction integration is selected next under
exact P10-W01/P02-W05/P09-W04 maps prerequisites. The current catalogue uses two
points per edge; native edge inspection disclaims fraction/durable binding.
Later verified metadata/saved-route/correction/queue domain work is retained,
while its native/product adapters remain open. No implementation or new product
acceptance is performed by this review.

Applicable pitfalls: CP-002 (independent evidence), CP-005/CP-006 (inert baseline,
exact current versus historical proof), CP-007 (current summary and coverage
consistency), CP-009 (scope limits), CP-016 (saved-path timestamp follow-up).
The audit retains every canonical proof byte and original scenario record;
application code, uploads, active releases/resources and full package statuses/
dependencies remain preserved. Source/language/corpus follow-up stays parked.
No new human action or whole-unit lessons file is due. Historical next-action
prose above is superseded by the current review/checkpoint.


## P13-W03 live context readiness — 25 October 2026

Status: implementation/verification in progress. This bounded prerequisite of
main public-client composition addresses a concrete current-source gap: context
issuance checks admission but never re-probes warmed graph/tile/search backends.
No new package/dependency override, source acquisition or identity work is begun.

Read owner plan/checklist/validation, AUTOMATION.md, TELEMETRY.md and the shared
pitfalls index; inspect actual P13-W01, P09-W01 and P06-W06 records and OG01
completed lessons. The four exact canonical prerequisite closures pass in
`evidence/P03/prerequisite-audits/20261025T011222.731276Z/report.json` (8.684 s).
Pre-edit sources/proofs/statuses/resources/uploads are retained in
`evidence/P10/road-selection-baseline/20261025T011222.731165Z` via the existing
baseline tool. Applicable prevention rules: CP-001/002/005/006/007/009/013/017/
018/023/026. OG07 and its unfinished prerequisites have no completion-only lessons.

Coverage/runtime preflight: reviewed existing `pool_test.go` whole-set switch,
HTTP/credential/conditional/projection, admission-generation, cancellation/drain
and concurrent-chain bodies; native graph and tile-chain context/switch bodies;
and the two existing release-client browser journeys. Existing tests prove warm
readiness and final data projection, but not current context readiness. Reuse their
registry/backend/get helpers. The new readiness fault table belongs in a separate
file for diagnosis of post-warm failures in each service, final revocation/review
change/publication integrity, exact no-store context and correlated privacy logs.
Separate barrier/deadline methods own distinct cancellation/drain/resource risks.
Extend the existing native graph journey for actual post-warm engine outage and
recovery; preserve native route identity assertions and all original tests.

Run the new fault inventory against the retained old HTTP implementation first.
Then run affected pool/release race tests, existing native G1/G2 chain proof,
and four existing Chromium standalone-client root/subpath checks. Reuse unchanged
native artifacts, not changed-source results; no new rendered journey is added
because product UI remains unchanged. Expected incremental native/browser work:
roughly 1–3 minutes from prior 15–25 s child measurements, with host variability.
Required current CI/lifecycle/packaging follow (roughly 2–5 minutes). Unchanged
search/tile native decoders and prior browser matrices retain historical scoped
proof; no broad all-feature matrix is justified for this context-only change.
First failures/selective retries stay separate; final full-original/product/
source/India/distributed/operator/device/production acceptance remains open.


Initial current gates passed: native `pool-native/20261025T011459.174613Z`,
root/subpath clients `pool-browser/20261025T011556.908182Z` and
`pool-browser/20261025T011556.780635Z`, and shared
`pool-regressions/20261025T011525.635036Z`. The first sandbox browser launch
`pool-browser/20261025T011525.682107Z` aborted with SIGABRT before a journey;
permitted-host unchanged retries pass. Cause beyond that observation is unknown.

Final source review found that a failed final publication lookup shared the
`publication_changed` label with an observed switch. Separate registry outage,
changed publication and canceled-context classifications before accepting the
new diagnostic boundary. Extend the existing fault table with final lookup and
publication outages; raw error canaries remain private. This runtime/log change
requires a fresh affected native/client/CI interval; retain initial passing proof
as superseded source evidence, not exact-current reuse. No acceptance selection,
request deadline or assertions are reduced.


### Final runtime verification and bounded result

All final current runtime gates pass. New contexts synchronously probe the exact
warmed graph/tiles/search in fixed order using one acquired chain deadline; final
admission/review generation and complete current publication are checked before
issuing service URLs. No-store 503 contains no partial release or fallback.
Probes retain their in-flight count until callbacks return, including cancellation,
and execute outside the manager lock. Registry failure, observed publication
change and canceled context have separate safe classifications; logs use response
correlation, operation/stage and duration without arbitrary errors or payloads.
CP-027 records the observed Warm-versus-current-readiness mistake and prevention.

- `evidence/P13/pool-native/20261025T011813.632160Z/report.json`: 14 existing/new top-level pool/release race methods (57 parent/subtest
  pass events), the ten-case readiness fault table, separate deadline/drain
  barriers and the existing actual G1/G2 native chain pass. Native run elapsed
  6.55 s; its native chain itself took 0.27 s. The controlled transport outage is
  injected; restored probes/routes execute actual pinned Valhalla. The engines
  are not stopped. Retained graph bytes and preexisting containers are verified.
- `evidence/P13/pool-browser/20261025T011822.229414Z/report.json` and `evidence/P13/pool-browser/20261025T011821.317391Z/report.json`: two unchanged existing Chromium journeys per base,
  27.79/27.91 s browser elapsed, zero failures/skips/flakiness. Independent raw
  ingress sees 23 public requests per base with zero public credentials and the
  normal-navigation cookie canary. No new rendered workflow or product mount.
- `evidence/P13/pool-regressions/20261025T011819.844761Z/report.json`: eight lifecycle, current 183-method Go race CI and five packaging
  gates pass. The final regression interval took approximately two minutes.
  Historical broader matrices/native tile/search proofs retain their owning
  scope; none are relabelled exact-current executions of changed context code.

The first old-source regression and sandbox launch failure, initial pre-refinement
passes, all snapshots/hashes and the unchanged host retries stay separately
retained. Reuse the existing recorder/finalizer with `--readiness`; the new mode
validates current native binary/retained graph bytes and exact child inputs/
artifacts, preserves predecessor manifests/source snapshots, and adds the new
readiness test to affected dependency closures. No unique assertion, original
scenario status, deadline or admission requirement is weakened.

Canonical/current final status is linked by `release_readiness` /
`release_readiness_final_evidence` in execution state. Main public-client
map/search/route composition is the next safe P13-W03 slice; this work completes
its bounded live-readiness prerequisite only. Default product activation,
identity/session, further source/corpus/language, distributed retention/recovery,
full original/source/India/operator/device/production and whole-unit acceptance
remain open/deferred. No new human upload or completion-only lessons file is due.
About 34 GiB was free at preflight; no cleanup apply is warranted for this slice.


## P13-W03 main public workspace composition — 25 October 2026

Status: implementation and verification in progress. Reviewed current owner plan,
checklist, scenario procedures, exact P13-W01/P09-W01/P06-W06 records and OG01
completed lessons, AUTOMATION.md, TELEMETRY.md and common pitfalls. The four
canonical prerequisite closures pass in
`evidence/P03/prerequisite-audits/20261025T014214.277942Z/report.json` (6.314 s).
Pre-edit proof/source/upload/resource state is retained in
`evidence/P10/road-selection-baseline/20261025T014220.796015Z`. Applicable
prevention: CP-001/002/005/006/007/009/010/012/013/014/018/023/026/027.
No new external resource or human action is needed for this bounded slice.

Coverage/runtime preflight: read existing release-client browser switch/expiry
journeys, pool native/transport/readiness bodies, workspace map lifecycle, search
source/detail/endpoint and route response/request checks, existing search,
directions, workflow and compatibility journeys. Share the release transport
with the application and inject it into existing public panels; retain default
legacy requests. Add stable native tile bootstrap projection and extend its
existing switch/isolation test. Extend the same release browser fixture/runner
with a workspace mode; separate rendered workspace tests are required because
they exercise actual React search/route controls, asset verification and style
recreation, unlike the standalone demo's service buttons. Reuse immutable
workflow search and native-direction replay with explicit synthetic labelling.

Planned checks: shared transport fault/model tests and current map models;
workspace strict typecheck/build; selected Chromium/Firefox root/subpath
workspace switch, style/retry and expiry/reload journeys; unchanged standalone
Chromium root/subpath journeys; actual native tile adapter root/subpath inventory;
current lifecycle-owned CI and packaging. Reuse exact unchanged native decoder
artifacts, not changed-source test results. Expected incremental browser/native
execution 3–8 minutes, shared gates 2–5 minutes from prior measurements; host
variability remains. No all-feature/five-project matrix is claimed or justified
for the opt-in path. Preserve original scenarios and full product/source/India/
distributed/operator/device/production and whole-unit gates as open.


### Observed workspace attempts

The first model run assumed URL placeholders stayed literal; the pinned URL
implementation percent-encodes braces. Corrected the independent expectation,
retaining the original failed output/snapshot. All 22 current public model cases
pass, including POST/query credentials, concurrent pin selection, cancellation,
malformed context, response skew, bounded decoding and safe network diagnostics.

The first sandbox Chromium launch aborts before any journey (SIGABRT); its cause
beyond that observation is unconfirmed. The permitted-host run then identifies a
synthetic GeoJSON source outside the workspace's pre-existing asset/tile allowlist.
Move the fixture source under its declared public tile prefix; keep the guard.
The expiry fixture also initially advanced its clock before the manager observed
the publication change. Match the existing standalone flow with a real fresh
browser context before clock advancement; keep the retention/window contract.

The immediate response-body recorder misses an empty 503 response. Its forwarding
replacement retains exact bodies but `route.fetch` adds context cookies, caught
by independent ingress after all eight UI cells pass. A fresh empty API context
now forwards the original observed credential-free request bytes/headers; both
browser-header and raw-ingress gates remain required (CP-014 recurrence). One
intermediate attempt also correctly reports input drift after transport logging
was edited during execution; that entire attempt remains failed and is not reused.
The two overlapping standalone attempts time out at the unchanged six-second
button action; no causal claim follows. Keep their traces and retry separately
without changing deadlines. Final scoped receipts below determine acceptance.


### Verified scoped workspace result

The opt-in `VITE_PUBLIC_RELEASE_BASE` entry mounts the real existing public React
workspace/search/directions panels without session/private components. One frozen
shared release client persists across map style and Retry map recreations. The
native tile adapter exposes a stable pinned bootstrap; existing 17-file SHA-256/
MIME verification and all resource/display budgets remain. Search and direction
helpers accept this same client, retaining their existing validation, request
epochs, cancellation and legacy requests when the option is absent. Public
transport supports encoded queries and graph POST with credentials omitted;
release/contract response checks preserve owning domain error messages. Explicit
reload is required to change the selected set and recreates endpoint/route state.
Network failures log only safe stage/cause/correlation/duration.

Final current execution (all zero skipped/flaky/unexpected):

| Proof | Result and measured time |
| --- | --- |
| [Main workspace root](../../../evidence/P13/pool-browser/20261025T015234.240369Z/report.json) | Four Chromium/Firefox journeys; 52.672 s browser; 338 credential-free public requests |
| [Main workspace subpath](../../../evidence/P13/pool-browser/20261025T015431.505813Z/report.json) | Four Chromium/Firefox journeys; 42.935 s browser; 338 credential-free public requests |
| [Standalone root](../../../evidence/P13/pool-browser/20261025T015236.702504Z/report.json) / [subpath](../../../evidence/P13/pool-browser/20261025T015429.973805Z/report.json) | Existing four Chromium journeys; 24.248 / 20.912 s browser, 23 credential-free public requests each |
| [Native tile/bootstrap](../../../evidence/P13/tile-adapter-runs/20261025T015019.522514Z/report.json) | Three native inventories, current affected race methods, both prefixes, exact native tile bytes and revocation; 9.013 s wrapper |
| [Public models](../../../evidence/P13/workspace-development/20261025-composition/report.json) | 22 passed, 0 failed/skipped; 0.148 s final command |
| [Existing style/retry regression](../../../evidence/P06/map-runs/20261025T015431.591241Z/report.json) | One unchanged selected Chromium journey and native asset prerequisites; 17.312 s browser |
| [Current shared gates](../../../evidence/P13/pool-regressions/20261025T015043.416972Z/report.json) | 183 ordinary Go race methods, eight lifecycle and five packaging cases; 157.461 s wrapper |

Original failed and superseded children remain hash-bound separately by the
baseline's retained-attempts inventory. Current matching input/artifact/build
hashes were checked; earlier passes preceding final transport bytes are not
substituted. The final source models report snapshots current file hashes; the
first model diagnostic did not retain its complete then-new runtime closure and
is not acceptance. Visual inspection of the actual root Chromium screenshot
confirms the existing workspace layout and rendered search point/blue map line;
its retained failure banner follows the injected outage. Screenshots plus the
independent pixel assertions do not establish physical-device or visual-design
acceptance. The earlier body/cookie/fixture/sandbox/action failures stay retained.

No full feature matrix is rerun: this is an opt-in entry with current predecessor
style/retry proof and current shared CI, while older feature matrices preserve
their historical scope through explicit source continuations. Browser map assets
are synthetic; search/directions are immutable historical native response replay.
Actual tile decoder/bootstrap proof remains separate. Combined live native
graph/tile/search rendering, default activation, postal/private composition,
identity/session, distributed retention/recovery, original/source/India/operator/
device/production and whole-unit acceptance remain open. No completion-only
lessons file is created. Next safe work is the combined live native public stack
under this opt-in workspace with exact admitted descriptor/service bindings.

Canonical and final integrity status is linked by `release_workspace` /
`release_workspace_final_evidence` in execution state after recording.


At the idle boundary, the read-only cleanup audit initially fails closed because
the sandbox denies `ps`; no deletions occur. The
[permitted-host audit](../../../evidence/maintenance/cleanup-runs/20261025T020900.237698Z/report.json)
passes, preserves both active containers and performs no deletion. It observes
34,434,981,888 free bytes (about 34 GB); applying cache cleanup is unnecessary.
The [sandbox receipt](../../../evidence/maintenance/cleanup-runs/20261025T020852.156053Z/report.json)
remains separate. No global Docker pruning or evidence/runtime cleanup occurs.

## P13-W03 live native workspace preflight — 25 October 2026

Continue the recorded next action with the existing owned three-adapter fixture.
Exact dependencies remain P13-W01, P09-W01 and P06-W06; their bounded manifests
support this opt-in synthetic engineering slice only. No completed prerequisite
OG07/OG14/OG27 lessons files exist; their current implementation/evidence and
CP-001/002/005/006/007/008/009/010/012/013/014/018/023/026/027/028 were reviewed.
The native composition's immutable graph/corpus/coverage, tile and search bytes
are reused only after their retained hashes match; current live calls are fresh.

Coverage/reuse review: `composition_native_integration_test.go` already proves
one complete manifest, 90-case native profile certificate, actual tile/search/
directions projection and revocation. Extend it with an optional bounded owned
browser listener; retain every native assertion. `workspace.spec.ts` already
proves synthetic blue/green publication, expiry/reload and renderer recreation.
Extract its unchanged forwarding audit and control helpers for reuse. Add one
separate live journey because real MVT/glyph/sprite/asset requests and Nominatim/
Valhalla through the rendered workspace are a distinct missing integration seam.
Independent pixels, search identity, route response pins and server-ingress
credential observations remain required. No state injection is a user journey.

Selection: one live journey in Chromium and Firefox at root and subpath (four
executions), pinned tools/browsers, one worker, no automatic retries, original
per-action/map deadlines. Existing native composition ~30 seconds; estimate each
owned native/browser run at 1–3 minutes, unmeasured until executed. Retain first
failures and isolated retries. Run affected race/compile/vet and required current
CI/lifecycle/packaging; reuse unchanged runtime evidence only with exact closures.
No application runtime edit is intended. Default activation, source/India,
postal/private/identity/distributed/operator/device/production and whole-unit
acceptance remain open. Preserve original sources, canonical proofs and uploads.

### Live rendering results and retained attempts

The first native workspace run,
`evidence/P13/release-composition-runs/20261025T050506.364777Z/report.json`,
failed its host-readiness deadline in 137.569 seconds. The listener returned 200
inside the owned container while Docker reported no published binding on its
internal-only network. The safe topology receipt in
`evidence/P13/live-workspace-development/20261025T050321.481854Z/first-topology-observation.json`
keeps that observation distinct from a product/browser failure. The correction
adds a separately labelled ingress network only to the workspace container,
publishes one exact loopback port and checks Docker's actual binding before
readiness. Engines remain on the owned internal network. CP-028 records this
recurrence; every attempt's label-verified cleanup and native logs are retained.

The existing `scripts/releasecomposition/probe.py` now supports `--workspace`,
`--base /maps-service/` and repeated `--project`. It reuses hash-checked retained
fixture bytes and extends the existing native inventory with an optional capped
listener, preserving all original projection/revocation assertions. The workspace
uses actual Martin MVT/assets/glyphs/sprites, restored Nominatim/PostGIS search
and live Valhalla directions with a fresh 90-case profile certificate per run.
No application runtime, default mount, SQL migration or original source changed.

| Fresh command/selection | Evidence | Outcome |
| --- | --- | --- |
| `python3 scripts/releasecomposition/probe.py --workspace --project chromium-desktop --project firefox-desktop` | `evidence/P13/release-composition-runs/20261025T050742.591117Z/report.json` | Two live journeys, native certificate/composition, race/compile/vet and cleanup pass in 53.649 s; browser 24.409 s. |
| Same command plus `--base /maps-service/` | `evidence/P13/release-composition-runs/20261025T050926.547531Z/report.json` | Two live journeys and owning native gates pass in 46.912 s; browser 18.852 s. |
| `python3 scripts/releasepool/browser.py --workspace --project chromium-desktop` | `evidence/P13/pool-browser/20261025T051023.189049Z/report.json` | Both unchanged synthetic switch/expiry journeys pass; browser 36.521 s. This verifies extracted helpers without relabelling old full-matrix acceptance. |
| `python3 scripts/releasepool/regress.py --job lifecycle --job packaging` | `evidence/P13/pool-regressions/20261025T051022.074973Z/report.json` | Eight lifecycle cases, current Go race CI and five packaging cases pass. |

The new live journey is separate because it owns the missing native browser seam.
It shares the existing forwarding recorder, map/pixel and route-control helpers;
the existing switch/expiry test bodies and native assertions remain intact.
Recorder rows now also retain exact binary base64, byte count and SHA-256. Each
live journey checks street-road pixels, actual search/detail source identity,
rendered route controls and independent requested coordinates, same release
headers/URLs, successful MVT/glyph/sprite requests, style/Retry summary retention,
three-service revocation and restored routing readiness. It uses actual responses
without substituting replay or application state. Four live browser executions
have no skips/flakies/page errors. Independently observed ingress covers **376**
public live requests with zero cookies/authorization and a normal-script canary;
the synthetic regression separately observes 169 credential-free public requests.

Visual inspection of the Chromium final screenshot confirms the purple native
route after Dark/Retry. The route graph and map/search fixtures cover distinct
tiny synthetic places: fitting the graph route moves outside the map fixture's
populated tiles. Initial street rendering is separately pixel-asserted before
routing. No cross-source compatibility, cartographic completeness or broader
visual/device acceptance is inferred from this screenshot or the fixture manifest.

`record_workspace.py` verifies exact current report/artifact/build closures,
selection/counts, unchanged runtime/original/upload/supplement bytes and preserved
pre-edit canonical sources before any writes. Its wrong-root/subpath negative
control refuses with all 150 canonical hashes unchanged; the receipt is
`evidence/P13/live-workspace-development/20261025T050321.481854Z/negative-control.json`.
Historical test-source continuations preserve old manifests/source bytes and
original commands/outcomes. They are evidence maintenance, not rerun acceptance.
Current canonical/final references will be recorded as `release_workspace_live`
and `release_workspace_live_final_evidence` in execution state. The shared
finalizer gets a separate live-workspace key; prior synthetic final evidence stays
preserved. No completed-unit lessons file is created while whole-unit gates stay open.

Next independent maps work remains oldest saved-path history-page restart recovery
and broader native catalogue/correction integration, after exact prerequisite
review. Default activation, postal/private/identity, actual source admission/India,
distributed retention/recovery, operator/device/production and full original/
whole-unit acceptance remain open; further source/corpus/language is deferred.

Recording preparation initially passed without writes in 207.696 seconds at
`evidence/P13/live-workspace-recording/20261025T051257.691627Z/report.json`.
A later pre-write publication attempt was deliberately interrupted to correct
canonical completion-timestamp bookkeeping before mutation. All 150 original
canonical hashes were independently unchanged; its retained receipt is
`evidence/P13/live-workspace-recording/20261025T051631.614061Z/interruption.json`.
The exact executed recorder source is retained as an inert snapshot. The corrected
recorder also retains cancellation outcomes and bounded canonical-audit progress.
This applies CP-006's distinction between historical execution and a current
source/evidence continuation; it invalidates no product/native/browser result.

The corrected [canonical recording](../../../evidence/P13/live-workspace-recording/20261025T051815.012923Z/report.json)
passes in **201.892 seconds**, publishing 98 reviewed continuations. Original
150 manifests/source bytes, all 236 application runtime files, original scenario
statuses, uploads/supplement and active resources remain preserved. Current final
validation is linked by `release_workspace_live_final_evidence` in execution state.

Final verification passes all **150** canonical proof closures, execution, plan,
contracts, repository, doctor, whitespace and all preservation checks at
`evidence/P13/live-workspace-final-checks/20261025T052239.124617Z/report.json`.
The completion-only checklist/record update has a separate `post-record.json`
receipt with current document/state checks; runtime and browser results are
reused without rerun. The earlier reorganisation-guard timeout remains outside
this slice and unverified.

## P13-W03 configured public startup preflight — 25 October 2026

The user selected normal product startup/public-release activation. Exact maps
prerequisites are P13-W01, P09-W01 and P06-W06; their retained scoped proofs,
current constructors and OG07/OG14/OG27 owning records were reviewed. Those units
remain open and have no completion-only lessons. Original dependencies, scenario
states and production/source gates are unchanged. Applicable prevention:
CP-001/002/004/005/006/007/009/013/014/015/017/018/020/023/026/027/028.

Coverage/reuse decision: `TestNativeReleaseComposition` already verifies the
three real adapters, 90-case profile certificate, exact pinned responses and
revocation. Extend its owned fixture with durable `releases.Store` publication
and a separately compiled normal `maps-release` process; keep every predecessor
assertion. Extend the existing live workspace journey to use runtime discovery
and the same actual controls/pixels/credential audit, Chromium and Firefox at
root and subpath. This covers distinct URL/bootstrap behavior without duplicating
the user journey. A separate startup configuration/failure test is justified by
strict local config parsing, all-or-nothing startup and log privacy, contracts
absent from pool and adapter tests. Existing synthetic switch/expiry journeys
remain selected as shared-helper regression. Foundation checks cover the
unconfigured application's preserved fallback after adding runtime discovery.

Implementation: a bounded configured Go host reads the durable admitted active
pointer and exact local descriptors, warms the existing graph/tile/search
adapters, then exposes only public serving and runtime discovery. Startup never
registers, reviews, publishes or migrates data. Current decoders remain synthetic
engineering only; production mode must refuse until actual-source adapters and
admission exist. Configure one release per process initially, retain manager
pin/revocation rules and close owned resources on failed startup/shutdown.

Expected verification: focused race/compile/vet and strict startup faults first;
existing live native fixture/browser journey at both bases (~1 minute each from
53.649/46.912 s predecessors, plus real process startup), unchanged synthetic
helper Chromium checks, selected foundation fallback then current CI/lifecycle/
packaging (~2–3 minutes), final plan/contracts/execution/integrity. No broad
all-feature/browser matrix is justified. Reuse sealed graph/map/search fixture
bytes only after existing full hashes; freshly execute startup/publication/browser
behavior. Preserve first failures, exact before sources and all canonical proofs.

### Configured startup results and retained attempts

`cmd/maps-release` now reads a strict local configuration and the existing durable
`releases.Store` active publication, checks all 21 local descriptor hashes and
compatibility edges, constructs the existing native graph/profile/coverage,
Martin/assets and Nominatim/search adapters, warms the whole set and repeats
live publication/readiness checks before opening its listener. Startup never
imports, migrates, admits or publishes. Its supported mode is explicitly bounded
synthetic engineering; production mode refuses. Secret contents stay in separate
regular files. An optional standalone image recipe and a credential-free example
configuration document the normal command; the foundation image is unchanged.

The ordinary React build now discovers the configured same-origin release at
runtime. No `VITE_PUBLIC_RELEASE_BASE` override is needed. Missing configuration
preserves the foundation UI. Source review caught a recovery gap: Check again
originally rechecked only capabilities. It now retries discovery as well; the
existing live journey includes an explicit synthetic HTTP discovery outage and
recovery through that rendered control, then real native map/search/directions,
style/Retry, current database admission revocation and recovery. It retains one
immutable context and every earlier control, pixel and response assertion.
Only the configured public release namespace is subject to public credential
omission; fallback account/capabilities retain their separate existing contract.
Raw ingress additionally counts bootstrap and retains its normal script-cookie
canary. Startup/discovery failures emit safe correlated stage/cause/duration logs.

Current final runtime proof:

- Root: `evidence/P13/release-composition-runs/20261025T082042.318749Z/report.json`,
  **71.557 s**, two Chromium/Firefox journeys and all native predecessor assertions.
- Subpath: `evidence/P13/release-composition-runs/20261025T082215.004583Z/report.json`,
  **68.896 s**, the same two journeys at `/maps-service/`.
- Both normal compiled processes refuse missing durable publication and a changed
  local descriptor without a listener, restart against the same durable active
  hash/revision, and refuse private/identity/static-directory projections. Each
  startup freshly validates its pinned profile certificate. The two paths observe
  **380** public requests with **zero** credentials; browser retries stay off.
- `python3 scripts/releasestartup/verify.py --shared`:
  `evidence/P13/startup-verification/20261025T082324.174195Z/report.json`,
  **245.212 s**. Five existing public-model methods (extended bootstrap/failure
  assertions), focused race/compile/vet, two existing synthetic Chromium workspace
  journeys, **28** unconfigured Chromium/Firefox root/subpath foundation cells,
  current complete local CI, **eight** lifecycle and **five** packaging cases pass.
  No additional all-feature or physical-device matrix is inferred.
- The final root Chromium `live-workspace.png` was visually inspected: readable
  controls and status, actual tiny native street/selected-route pixels and honest
  synthetic attribution. This is not real-area or device acceptance.

First attempts remain immutable and distinct: `20261025T080710.685821Z` caught a
local config-decoder variable-scope compile error; `20261025T080802.511970Z`
refused the repeated `/public/` URL delimiter (CP-026); `20261025T081104.719744Z`
refused the fixture's undersized idempotency key (CP-001).
`20261025T081251.140090Z` passed native normal-process/refusal/restart checks but
Chromium aborted before page creation with SIGABRT/EPERM observations. Its browser
root cause remains unconfirmed; the unchanged permitted-host retry is separate.
Initial successful root/subpath proofs and an intermediate recovery proof remain
retained, superseded by the final recovery/diagnostic-complete pair above.

The recorder's intentional wrong-path call refuses before any publication:
`evidence/P13/startup-recording/20261025T082902.045785Z/report.json`.
`evidence/P13/startup-control-verification/20261025T082902.045785Z/report.json`
retains its executed source and independently verifies all **150** canonical
proof hashes and all three tracking files unchanged. Canonical continuation and
final plan/contracts/execution/preservation status are linked by execution
`release_startup` / `release_startup_final_evidence`. Exact prior manifests and
sources retain their historical commands, architecture and acceptance scope.

No original scenario or whole work package is promoted. Real-source/production
activation, public postal composition, canonical source/admin/PIN references,
build/catalogue/review-verifier workers, typed-control serving, old-engine replay,
distributed recovery/retention and original/India/operator/device/whole-unit gates
remain open. Login/session/private integration and further source/corpus/language
stay deferred. No new human upload or completion-only lessons file is due.


## Public postal and canonical-feature composition — 26 October 2026 (in progress)

Authority: direct request to finish public postal/canonical-feature integration, reopen source research and measure an actual regional pipeline. Identity/private operations remain deferred. Applicable pitfalls: CP-001/002/005/006/007/009/012/018/023/026/027/028/030; read current index, native startup/composition, postal handler/store/page and discovery binding/UI, and OG01 completed prerequisite lessons. Exact existing maps-slice dependencies remain authoritative.

Coverage/runtime preflight: extend the existing native release composition/startup and existing live root/subpath Chromium/Firefox journey. Postal lookup/geometry/corner/page/state contracts already belong to postal native/explorer suites; this slice adds the missing release-binding, live drift/outage and same-pin rendered composition assertions. Canonical feature inspector reuses discovery validators and transport; no duplicate geocoder. Existing switch/expiry and transport tests stay intact. Run focused Go race tests, four existing live browser journeys (two engines/two bases), selected synthetic workspace regression, current CI/lifecycle/packaging and plan/contracts/doctor integrity gates. Expected native/browser/shared time 6–12 minutes from retained runs; real-region pipeline is separately measured and bounded. Reuse locked binaries/native artifacts only on exact verified identities; mutable stores and attempts stay isolated. Baseline sources, all supported canonical proofs and original scenario states are retained under evidence/P13/public-composition-development/20261025T183550.941477Z

### Verified current result

Normal startup now explicitly selects a postal release, binds its bounded complete read model (metadata, code/office rows, EWKB geometries and completed graph) to coverage/postal/adjacency descriptors and supplies a fourth public adapter. Context issuance, live admission, drift/row quota and retirement/close retain their fences. Existing three-service contexts remain compatible. PIN/coordinate search dispatch uses the same verified postal store; an absent optional store stays explicitly unavailable without a typed-nil interface panic. No private endpoints are mounted.

The normal React build exposes the existing postal explorer and PIN handoff under the same pin. The inspector loads checked canonical source detail explicitly via the existing search API, bounds/cancels stale reads and preserves unknowns. Existing domain/UI validators, graph builder and browser audit helpers are reused. The fixture independently authors three postal polygons and computes all three relationships through the actual exact builder; a meridian-length bound checks its independent shared-edge expectation.

Current root and subpath each pass Chromium/Firefox (four journeys, zero skipped/flaky/unexpected, 753 credential-free public requests). Source detail, PIN-to-boundary, edge/corner states, style/retry restoration, revocation, native startup/refusal/restart, wrong descriptor, fine EWKB drift, excess rows and absent-PIN dispatch pass. Root: evidence/P13/release-composition-runs/20261026T003301.987479Z/report.json (99.690 s); subpath: evidence/P13/release-composition-runs/20261026T003532.848409Z/report.json (108.449 s). Existing synthetic switch/expiry and unconfigured foundation checks, current race CI, eight lifecycle and five packaging cases pass via evidence/P13/startup-verification/20261026T003754.574869Z/report.json (257.364 s). All 18 original retained upload/acquisition files match prior hashes; the supplied CSV/PDF/properties are separately rechecked during final preservation.

Retained first failure: 20261025T184310.681772Z reaches native startup but Chromium aborts at launch with EPERM; it is not a browser journey pass. An authorized outside-sandbox attempt passes separately. Earlier one-Chromium and pre-refinement passes remain at their original source/scope. Static source review caught the optional typed-nil dispatch issue before final matrix execution; the current native inventory explicitly covers absence. No timeout, assertion, original scenario or source gate was relaxed.

Separate real-region and source findings belong to OG06/OG02. Production mode still refuses. Source admission, full cartography/coastline/national/India, private/identity/publishing/review workflows, distributed retention, operator/devices/full original and whole-unit acceptance remain open. No whole-unit lessons file is due. Canonical/final status is linked by execution public_postal_composition / public_postal_composition_final_evidence.


### Postal cursor restart correction

Before canonical closeout, source review found a missed lifecycle contract: `postal.New` creates an ephemeral signing key while `WithCache` explicitly requires a stable key across replicas/restarts. CP-013 applies. The configured host now derives a distinct postal-purpose HMAC key from its existing private root, reuses `WithCache(nil,key)` and clears temporary key material. The existing actual-process startup fixture now obtains page one before shutdown and consumes its opaque corner-page continuation after restart. No source-model binding, cursor TTL, page/response budget or private authority changes. The fresh affected native/browser/shared gates below replace neither the earlier pass nor first failure. The first evidence preparation remains `prepared_not_applied` (123 continuations, 259.129 s); its exact recorder source is retained. A later recorder progress-logging edit had an indentation syntax failure, retained before correction; no canonical write occurred.

The final cursor-corrected matrix and shared gate above pass, including actual page-one/cursor capture before process restart and page-two consumption afterward. Earlier pre-correction passes remain at their original immutable reports. The intentional stale-source recorder control refuses with every one of 150 original canonical manifests unchanged; the reviewed preparation was not applied. Current final native/browser results and current shared reports are accepted only with exact input/artifact hashes. One Chromium desktop screenshot was visually inspected; mobile/assistive/actual-source browser visual acceptance is not claimed.


## Selected source adapter and catalogue review preflight — 26 October 2026

Read OG06/OG07/OG18 plans, checklists and validation, exact tracker dependencies,
current prerequisite implementation/evidence and OG01 completed lessons. CP-001,
CP-002, CP-006, CP-007, CP-018, CP-022, CP-023 and CP-024 apply. No new whole-unit
lessons file is due. Preserve the source-selection registry, originals and all
150 current proofs; baseline is evidence/P12/review-source-baseline/20261026T015635.768026Z/baseline.json.

Coverage review: postal directory contracts already own PIN/name/status/coordinate
limits; native postal import owns offices versus codes versus polygon parts,
provenance, topology rollback and isolation. New source-mapping cases own the
distinct acquired CSV layout, source rows, exact geometry tokens, unknown status,
selected-source sample and hash-before-parser CLI boundary. Reuse the retained
selected Kaggle 0-sample and exact inspector closure; never parse held GeoJSON,
alternate formats or OpenCity. The directory is a separate role and needs one
bounded scan. Existing graph-upgrade inventories own split/quarantine/retained
history and native engines; the catalogue inventory owns generic opaque verifier
refusal. Extend graph-upgrade integration with the real catalogue bridge, current
permissions/admissions before effects and replay, forged hashes, wrong bundle/
target and transaction-held locks. Keep native engine assertions and original
scenario states unchanged. Separate new source unit tests are justified by this
new format and CLI boundary, not duplicate postal-domain behavior.

Selection: pinned Go race/vet for ingestion, graphupgrade, catalogue and new CLI;
existing postal and graph-upgrade native harnesses with owning additions; one
shared CI/lifecycle/packaging selection and final plan/contracts/execution/source
preservation gates. Expected incremental runtime: source mapping <20 s, each
native fixture 1–3 min, shared gates 2–5 min based on retained runs. No browser
code changes; existing rendered journeys remain historical, not re-executed.
Authenticated administration, P13-W02/W06 admitted-source dependencies, national
builds and production remain open. This is maps engineering only.


## Selected-source adapter and actual catalogue review — 26 October 2026

**State:** verified bounded engineering continuation; original work-package and
whole-unit acceptance remain unchanged. `make postal-source-test` and
`make catalogue-upgrade-test` are reusable. Source selection is unchanged.

The explicit Go source adapter reuses the prior selected Kaggle sample with its
exact parser/config/artifact closure. No held/alternate polygon dataset is parsed.
One separate CSV scan of 165,627 records selects 81 offices for nine source
boundaries (14 polygon parts). Independent source-row/geometry/property oracles,
exact numeric tokens, repeated same-PIN identities, unknown statuses, malformed
layout/UTF-8/coordinate/JSON refusal, row-byte boundaries and cancellation pass.
The opt-in importer checks immediate parent hashes with a separate 32 MiB
streaming cap and stores unchanged P01-derived manifests; original-only default,
1 MiB derivatives and geometry quotas remain. All 11 native postal inventories
pass with exact actual geometry/properties/provenance and unchanged serving
sentinels. Coverage is a synthetic engineering fixture, not approved geography.

The actual graph-upgrade/catalogue bridge pins an immutable candidate bundle to
an explicit target admission and hashes actual complete queue pins/decisions.
Current subject authority and source/target admissions guard both effects and
receipt replay. Forged proof/decision/bundle/target, incomplete queue, revoked
related access and rejected target replay refuse. Nested routing reads use one
connection, with subject locks held through catalogue commit. It resolves review
state only; it never publishes, admits a source or makes a road decision. All
18 existing/extended native graph inventories pass, including actual engine
fixtures, exact catalogue candidate/job/review/event/outbox bytes after actual
database/process restart and existing source-engine retirement/history proof.

Evidence:
- Postal: `evidence/P04/postal-source-runs/20261026T021923.422764Z/report.json`
  (31.306 s, including the 11-case native child).
- Graph/review: `evidence/P13/rebinding-native/20261026T021802.584560Z/report.json`;
  exact before/after catalogue snapshot SHA-256
  `94070c9218a83d5bf467c0d898fe82964c5003a6edacebf02f34a7a2cf2c0842`.
- Shared: `evidence/P13/pool-regressions/20261026T022111.418253Z/report.json`;
  222 current Go race methods, eight lifecycle and five packaging cases pass.
- Preservation: `evidence/P04/osm-staging-source-preservation/20261026T022145.031999Z/report.json`;
  all 18 original uploads/acquired files match prior hashes.

The first focused expectations used omission/generic malformed errors instead of
existing null/DUPLICATE_KEY contracts; corrected expectations preserve exact
value/code assertions. The first source reuse reader expected a passed prefix
instead of the inventory's exact non-admitted outcome. The first actual geometry
assertion used one-based instead of existing zero-based ordinals. A parsed-options
namespace was shadowed by an existing Docker argv list after all native checks
passed. A new release fixture collided with immutable existing `g2` artifact IDs.
All failures and original source bytes remain retained. CP-001/002/006 and new
CP-032 record fixes. Concurrent Docker harnesses caused a preservation-inventory
failure when the other owned fixture completed cleanup; final native harnesses
run sequentially with the unchanged preservation assertion.

Safe structured failure logs retain operation, finite stage, run correlation,
elapsed time and cause; source rows/reasons/geometry/locators/SQL/credentials and
arbitrary exception text are absent. The new importer stderr is captured
separately from its unchanged stdout JSON response. CP-023/024/022 apply.

The stale-source recording control refuses before publication and preserves all
150 canonical manifests. Historical runtime commands remain historical; current
scoped evidence is separate. Final reconciliation/validation is recorded by
execution `postal_source_catalogue_review` and its final-evidence key.

Authenticated publisher/session UI, external worker dispatch/build automation,
source rights/version/quality admission, approved geographic coverage, full
coastline/cartography, national resources/builds/India checks, device/operator/
production/full original and whole-unit acceptance remain open. P13-W02/W06
retain original dependencies; identity/private work stays deferred. No new human
action, upload or whole-unit lessons file is requested.


## Small-agent 64-job integration preflight — 26 October 2026

Authority: user requested proper review, completion and the same standards as
primary-authored work. Other source/catalogue chat is idle; its work is preserved.
Read owning plans/checklists/validation, exact maps prerequisites and OG01 actual
lessons. CP-001/002/005/006/007/009/018/023/026/027 apply. All 150 canonical
proofs pass the pre-change audit; original proposal bytes and source snapshots
are retained at `evidence/planning/small-agent-64-integration/20261026T025439.802214Z`.

Coverage/runtime preflight: review all 64 results and all 12 cumulative patches,
extend existing seven map suites, preserve unique prior assertions, and use the
one distinct constructor method. Correct the unconnected-client log fixture,
non-target identity failures, malformed computed key and circular vertex fixture;
clarify documents against actual commands/current evidence. J49 follows the
19-digit discovery OpenAPI/Go contract, narrowing permissive browser link/search
validators while retaining routing's independent ID contract. J64 adds safe finite
context decode/identity diagnostics without changing error, callback, cancellation
or pinning contracts. Detailed assertion mapping/decisions: `preflight.json` beside
the baseline, and the retained original RESULTS.md snapshot.

Selection: all 12 existing non-browser Node model suites once; existing two
workspace journeys on Chromium/Firefox at root/subpath (eight cells); one current
CI/lifecycle/packaging run; final plan/contracts/execution/doctor and canonical
integrity. Expected model/browser/shared time about 5–10 min from existing bounds;
full evidence hashing is measured separately. No new native fixture/import/build
or actual-source acceptance is needed for these client changes. Earlier native
results retain historical scope; no original scenario or work-package status
advances. Failures and corrected reruns remain separate.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J01–J12/J63/J64: constructor and complete public transport/header/decode boundaries; safe context decode/identity diagnostics; example/config field map. All 18 public configuration fields correspond, with private files reviewed by reference only.

Read owning plan/checklist/validation, exact tracker prerequisites and actual OG01
lessons; CP-001/002/005/006/007/009/018/023/026/027 apply. Coverage/preflight,
full submitted diffs, base hashes and primary corrections are retained at
`evidence/planning/small-agent-64-integration/20261026T025439.802214Z`. Most additions extend existing tests; only the distinct release
constructor contract adds a method. No unique prior assertion is weakened.

Current combined Node run passes 43 methods in 0.433 s; eight existing
Chromium/Firefox synthetic-workspace journeys pass across root/subpath
(26.283/21.317 s); current shared CI, eight lifecycle and five packaging cases
pass (84.535 s wrapper). First postal Node resolution failure is preserved at
`checks/models-first`; corrected current run is `checks/models-final`. These
are bounded model/rendered/shared results. Earlier native/browser commands and
source snapshots retain their historical scope; no new actual-source/native
engine/India/device/operator/production/original scenario result is claimed.

All 64 preparation jobs are reviewed: 60 patch jobs integrated with corrections,
J49/J64 implementation findings resolved, J63 correspondence verified and J62
already covered. Final canonical closure/metadata outcome is in the same run
folder and execution `small_agent_64_integration`. Unit/full-original acceptance
remains open; no whole-unit lessons file is due.


## Combined integration preflight — 26 October 2026

The user requested shared integration and testing across four work streams.
See `docs/development/COMBINED-INTEGRATION-2026-10-26.md` for existing-test
assertion mapping, exact dependency/source gates, relevant pitfalls and measured
regression selection. Implementation and acceptance remain in progress.


### Current combined-batch implementation boundaries

Catalogue dispatch now uses a dedicated PostgreSQL session claim, deterministic
plan/evidence-bound receipts, current original delegation and generation guards,
synchronous cancellation/drain, the existing native engine runner and graph
review queue. Selected native build/retry and actual queue tests pass; exact
current final checks are pending. Public analysis startup and prior/current
compiled-process overlap passed native checks before the sandbox Chromium EPERM
launch failure at 20261026T034702.031785Z. Preserve that failure; the affected
browser retry requires the existing authorised outside-sandbox fixture context.

The matrix coverage predicate now checks the exact snap endpoints and entire
original paths together in one GeometryCollection query, retaining source/native
proof and hashing. The distinct 25-by-25 measurement was 7.17 seconds in the
034618 native run; the 3-second target is still open. A newly added typed-control
adapter consumes the existing opaque compiler token and pinned native protobuf
bindings. First positional-literal compile and duplicate-protobuf-registration
failures are retained separately (041018/041451); CP-013 documents the reuse fix.
No full original scenario, source/India/national/operator/production/whole-unit
acceptance is advanced by these supporting checks.

## Functional regional application — nine-item batch, 26 October 2026

The user requested completion of nine functional-map items here. Main owner OG07;
OG06/OG09/OG11/OG14/OG15/OG24/OG25 participate through their existing contracts.
Preflight, coverage/reuse and runtime selection: `docs/development/REGIONAL-FUNCTIONAL-BATCH.md`.
Applied CP-001/002/006/007/009/010/012/013/018/023/026/027/028/030/031/033.

The normal Go maps-release process and ordinary TypeScript workspace now support
an explicit loopback-only `regional_development` configuration. Its immutable
real-source bundle is separate from the synthetic adapters and durable production
admission tables. Production mode still refuses. A read-only development registry
reuses the existing release coordinator, transport, immutable pin and credential
filtering; it cannot publish, edit resources or grant private authority.

All nine functional items are verified in scope: regional startup; real street/dark
tiles/local fonts/bounds; native search and original address fields; native directions;
search-to-route, waypoint edits and cancellation; canonical source/POI inspection;
selected postal integration; owned persistent start/stop/restart/recovery; and
combined native/HTTP/browser verification. The source is the existing 12,035,420-byte
reference-complete Bengaluru pilot, SHA-256
`301c12cfd54b2865143d9d1e2a1f60520706b654148d9ba21ae2cbe4ea8d6ac1`,
bounds 77.55–77.66 E / 12.92–13.04 N. This is a development rectangle, not the whole
city or an authoritative coverage boundary. The original upload is unchanged.

A source-engineering derivative adds type-qualified original OSM references to
display tags while retaining original source bytes and canonical geometry separately.
All 60 tiles decode independently, and every displayed identity resolves into the
362,317-record canonical index. Three independent source name/coordinate canaries
pass. The existing native graph and sealed Nominatim dump are reused after complete
hash checks. The native source guard, exact edge-walk, geometry/mode/metric checks
are reused. All four modes pass three actual source routes (12 mode canaries).
One pedestrian native alternate fails strict edge-walk verification; its primary
verifies. Development directions explicitly request one verified primary route,
and the browser negotiates that capability. Existing synthetic alternative and
profile-legality assertions remain unchanged. No reviewed India legality claim.

The selected postal source is parsed once for a distinct regional geography,
producing 54 candidate boundaries and 118 matching directory offices through the
existing Go postal-source adapter. Actual office status remains unknown, source
lineage/geometry is retained, and the UI shows `INCOMPLETE_DATASET`; complete
neighbour lists are unavailable. No held alternate polygon input is parsed.
Search results use original source geometry and address tags; unsupported geometry
is explicit. Nearby POIs use a bounded source-node subset, never a completeness
or verified-address claim. English quality and existing language deferrals remain.

Current combined verification passes at
`evidence/P13/regional-functional/20261026T081129.396771Z/report.json`: native/HTTP
canaries, malformed/duplicate/unknown/coverage rejection, independent tile identity
checks, actual graph/search service stop/start, actual application/native restart
with unchanged explicit pin, Chromium/Firefox at root and subpath, existing map
models and focused Go race cases. Browser controls drive the journeys; request
holds/outages are labelled transport faults, not state injection. All first
failures remain separate. Actual commands, runtime hashes, raw responses, screenshots,
console/network journals and source snapshots are retained by the reusable runners.

Observed corrections: the first graph-stage error was refined to mode/canary/path
classification; the initial browser waypoint fixture removed the destination rather
than the inserted stop; forwarding a held cancelled browser request produced an
observed busy response, corrected by aborting that held transport; restart port
probes now allow a released socket's TIME_WAIT without accepting an occupied
listener. Launcher ownership checks use exact process paths and Docker labels,
serialize lifecycle mutation and preserve persistent native resources on stop.
Test-only subpath processes are drained and removed; active default services remain
intentional. Their fixed command is `python3 scripts/regional/run.py start`
(`stop`, `restart`, `status` are also available). URL: http://127.0.0.1:8810/.

Whole-unit/original-scenario completion, source rights/admission, approved official
coverage/coastline/DEM, national builds/capacity, complete cartographic/profile/search
quality, identity/private/publisher journeys, devices/operator and production remain
open. Identity remains deferred pending a refreshed maps completion review. No
completion-only lessons file is created. Required shared regression/final integrity
receipts are linked by execution `regional_functional_batch` when recorded.

### Current browser and legacy continuation

Native/HTTP/data evidence from `20261026T081129.396771Z` is reused for the unchanged
Go/native/data closure. The original synthetic wire `scope` was missing from the
old TypeScript model fixture; the existing startup journey correctly exposed the
regression at `20261026T082457.022776Z`. Both explicit scopes are now accepted;
current original native/browser startup passes at
`evidence/P13/release-composition-runs/20261026T082903.386923Z/report.json`.
Subsequent visual review found the stale recovery banner (CP-034). Per-service
verified recovery now clears it; unrelated success/cancellation/domain errors
do not. All four current regional browser cells, existing models and focused
race pass at `evidence/P13/regional-functional/20261026T083450.283374Z/report.json`.

The exact historical preservation audit passes for 150 proofs/497,695 unique
files in 270.237 s at `evidence/P13/regional-history/20261026T083639.233817Z/report.json`.
It preserves exact earlier source/artifact bytes rather than updating historical
results to new code. The unbounded repeated-hash attempt was interrupted before
canonical writes; all earlier refusals/interrupted data remain retained.

### Final regional bounds and shared-gate correction

The bootstrap bounds omission found during final source review is corrected and
covered through the existing regional HTTP/bootstrap and rendered coordinate
journey. Current full native/HTTP/restart/four-cell browser/model/race proof is
`evidence/P13/regional-functional/20261026T090727.498251Z/report.json`.
The original startup regression after recovery/UI changes passes at
`evidence/P13/release-composition-runs/20261026T091111.081205Z/report.json`.

The first shared gate failed on STATE.json crossing the unchanged 10 MB source
guard after exact historical path preservation. Retain pool-regressions
`20261026T084512.769061Z` and ci-runs `20261026T084600.294463Z`; all other CI
commands passed in that failed aggregate. Whitespace-only compaction preserves
semantic JSON equality and every record/hash/path; separate format receipt:
`evidence/P13/regional-state-format/20261026T090521.306265Z/report.json`.
The retry passes current CI/eight lifecycle/five packaging at
`evidence/P13/pool-regressions/20261026T090521.394162Z/report.json`. Final exact
post-bounds shared checks and cleanup/integrity are recorded separately by
execution `regional_functional_batch.final_evidence`. No original acceptance
or whole-unit state is promoted. CP-006/008/018/023/033/034 apply.

### Idle cleanup

The tested allowlist audits/applies unreferenced Go/npm cache entries at
`evidence/maintenance/cleanup-runs/20261026T091352.105355Z/report.json` and
`20261026T091448.225458Z/report.json`. About 1.2 GB disposable allocation is
removed while both canonical cache proof files and active data/services remain.
The exact successful regional archive removal guard refused an observed open
read handle before deletion; the archive and failed receipt remain. All three
prior previews plus the two intentional native functional-map services remain.
No global prune, data/evidence deletion or other-project mutation occurs.
# 26 October 2026 — dependency-ready engineering continuation

Authority: the user requested all 35 dashboard “Can progress” packages, then
clarified “Finish independent engineering; retain blocked gates.” The captured
dashboard has 35 in-progress packages, 33 with recorded scoped proof. This does
not authorize source admission, physical-device claims or early identity work.
The older maps completion review predates native catalogue, saved paths,
enrichment, controls/jobs, public composition and the regional application.

P13-W03 preflight: reread common pitfalls CP-001/002/006/007/009/017/018/023/027/033,
OG07 plan/checklist/validation, the OG01 observed prerequisite lessons and current
pool/registry/startup source. Existing whole-set switch/drain/readiness cases own
in-flight and candidate isolation. Extend configuration and native startup/lookup
fixtures for durable publication history, exact old-set reconstruction, expiry
without restart extension, admission-generation fences and refusal/cleanup.
A small separate pool case is justified by restart reconstruction, which the
in-memory switch test cannot prove. Reuse native graph/tile/search artifacts and
existing browser journeys; do not rebuild sources or run unrelated feature suites.

Selected checks: affected Go race/compile/vet and configuration cases; existing
native startup composition with old/new sets and actual process restart; current
Chromium/Firefox root/subpath public journeys; shared CI/lifecycle/packaging once
after final changes; contract/plan/execution and exact historical proof integrity.
Estimate 1–2 minutes focused, 3–6 minutes native/browser, 3–6 minutes shared,
4–6 minutes complete historical hashing, excluding cold compilation. Serial native
fixtures, bounded owned processes and retained first failures remain required.
No package/scenario/whole-unit acceptance is promoted by a supporting pass.



## Durable retention — verified bounded continuation

Current root/subpath native/startup and Chromium/Firefox reports are
`evidence/P13/release-composition-runs/20261026T103225.170762Z/report.json` and
`evidence/P13/release-composition-runs/20261026T103500.488571Z/report.json`.
Both pass every retained native HTTP/source/revocation assertion and two rendered
journeys. Startup now warms explicit named complete bundles, permits a prewarmed
candidate only after durable publication, chooses the new active bundle on
restart despite an unusable primary fallback path, and restores all four old
service pins. Repeated actual process restarts cannot renew the window. The
fixture preserves/restores its exact journal timestamps for a bounded expiry
fault; conflicting journal revisions refuse; rejection/readmission requires a
fresh explicit publication. Independent old-source control fails the new restart
contract as expected. Two compiler failures and the sandboxed Chromium
SIGABRT/EPERM launch failure remain separate; no timeout/assertion was relaxed.

The registry reuses the existing immutable publication receipts and singleton
lock order, database time and exact candidate review revision; no SQL migration,
publication mutation or new service credential is needed. Runtime failures emit
safe `release_retention` acquire/retire stage, request/run correlation, duration
and finite journal/context/publication classifications. Retire still waits for
local in-flight callbacks, validates the durable duration and never deletes data.

The two complete manifest identities share exact actual native component bytes;
changed-graph path behavior retains the earlier independent G1/G2 evidence.
Configured bundles remain operator-owned while listed. Artifact GC, national
capacity, deployment routing/physical retention, source/India/private/device/
operator/production and complete original/whole-unit acceptance remain open.
The later road browser change is outside the unmounted public release entry;
these reports retain exact executed source snapshots rather than being relabeled
as fresh executions of later changed input closures. Final current shared checks
and canonical integrity are recorded separately at session closeout.


## 26 October — exact prior/current public application matrix preflight

Extend the existing configured analysis/startup fixture rather than create another
native stack. The prior proof only checked two compiled process contexts while
both used the current web build. P13-W05's affected risk includes the actual prior
web/application bytes. Reuse the exact retained root/subpath compiled product and
web hash inventories from `20261026T003301.987479Z` and `20261026T003532.848409Z`.
Keep them read-only and distinct from current builds. Verify graph/tiles/search/
postal/geometry/neighbour contracts and explicit unavailable/private paths on both
compiled processes, then run the existing live workspace journey against each
actual browser bundle. An explicitly owned fixture-only application selector is
not a product user action or an authentication substitute.

Selection: current plus prior Chromium/Firefox at root/subpath (eight executions
in total), exact source/build/ingress bodies and native admission/restart/analysis
checks. Expected 2–3 minutes per path including owned setup. Preserve all original
assertions and no automatic retries. This expands the earlier two-cell path
because prior browser bytes test a different compatibility risk. Full private
product versions, destructive backfills, deployment topology and operator/source/
device/production acceptance remain separately gated.


Final retention review found a remaining concurrency window between durable
expiry lookup and local retirement. The final correction holds the existing
publication singleton through local in-flight checks and adapter close. A real
publisher blocked by that held retirement transaction is observed in
`pg_blocking_pids`; cancellation leaves the pointer/revision unchanged. The
current/native browser matrix is rerun after this correction, separately from
the preceding passing window/reconstruction checks. Historical canonical proof
preservation ran before this final correction; final validation checks its
unchanged historical closure plus the new current runtime/shared receipts.

The first final-fence attempt `evidence/P13/release-composition-runs/20261026T115856.446840Z/report.json`
passes the observed SQL barrier and zero-effect cancellation, then reaches the
old 90-second workspace setup cap during its repeated real process restarts.
The log records the final retention sequence at 96 seconds; browser assertions
were never reached. Retain this failed attempt. The startup fixture alone now
has a measured 150-second readiness cap (previously 90); product request/drain,
SQL, browser, and overall fixture timeouts are unchanged. Expected total remains
2–3 minutes per path. Rerun both actual prior/current Chromium/Firefox paths,
then current shared lifecycle/CI/packaging once. Unchanged road/SDK/control
journeys reuse their exact historical closures; no extra broad rerun is needed.

The final root/subpath runs pass at
`evidence/P13/release-composition-runs/20261026T120350.346713Z/report.json`
and `evidence/P13/release-composition-runs/20261026T120821.847431Z/report.json`.
Measured total times are 247.007 and 218.983 seconds on this host; startup readiness
was 103.508 and 85.321 seconds. The 150-second startup setup cap is bounded and
all original browser/native assertions remain. Eight current/prior browser cells
pass without skipped/flaky checks. Final shared CI/lifecycle/packaging and all
150 canonical closures are recorded by the ready-35 final receipt.

The final affected shared run
`evidence/P13/pool-regressions/20261026T121323.638759Z/report.json` passes
current CI, eight lifecycle and five packaging cases. No source changed during
that interval. Successful owned disposable packaging exports are removed by the
runner; failures/evidence and active releases remain retained. The idle cleanup
audit separately refused the intentional dashboard supervisor (PID 79753), whose
script/cwd were inspected; it deleted nothing and the dashboard remains running.
Execution-state formatting retains identical JSON values and all records under
the unchanged source-size guard; its equality/hash/size receipt is in the session
final evidence directory. This is formatting, not a regenerated plan or lesson.

The first final-audit receipt is retained at
`evidence/planning/ready-35-final/20261026T115057.330729Z/report.json`.
It correctly refused to label the earlier closed-edge root run exact-current:
that run predates the cancellation connection-release oracle correction in
`internal/roads/templates_native_integration_test.go`. Its exact executed source
snapshot remains in that run's hashed inputs. Like the two ordinary road paths,
this is explicitly retained historical scope. The final closed-edge subpath run
executes the corrected full native/template inventory and the same unchanged
road/browser implementation. All road assertions remain, and this distinction
is recorded in the final receipt instead of repeating unrelated browser work.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 79 to 68. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Admitted-source builds/QA/change reports (W02), the full deployed application/schema/backfill/private-product rollback matrix (W05), physical artifact GC and deployment retention/storage policy, general old-engine replay, authenticated publishing/review and the complete W06 drill remain open.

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

## 27 October 2026 — stopped-session integrity and current application closeout

Full exact-byte preservation checked 210 canonical proofs and rebound 174 historical references without promoting any outcome. Current coverage/execution/contracts/doctor pass; the first plan guard failure was an obsolete physical-only P14-T015 owner-procedure requirement, now recognised only under the explicit exclusion with negative controls. Local current-build native/HTTP/models and five-profile root browser verification are selected next, reusing the existing sealed Bengaluru bundle and bounded services; no subpath/shared gate repetition without an affected path. Expected 3–8 minutes, serial after the metadata fixture. CP-001/006/007/009/018/023/033/037 apply; receipts and failures: `evidence/acceptance/session/20261027T053759.450866Z/`. Final current-session historical closure remains necessary after new edits.


## Next100 public release-response ordering —27October2026

Read current owner plan/checklist/validation, exact dependencies and OG01 lessons; CP-001/002/005/006/007/009/012/014/017/018/023/026/027/033 apply. Extend the existing expiry/reload test with an actual old successful search body retained before publication/expiry, then delivered after explicit page reload and current search/routing. Preserve original search/routing expired-context denials, exact two release pins, immutable responses and raw credential capture. The first run `evidence/P13/pool-browser/20261027T095650.005728Z/report.json` caught a test-only innerText/textContent comparison mismatch; source/index values were equal. Correct the observer representation, add actual Go compile closure with existing go_closure, and rerun the same five-profile case. Selection/reuse/runtime: `evidence/acceptance/session/20261027T093122.960964Z/batch-01-late-response-preflight.json`; retained diagnosis: `evidence/acceptance/session/20261027T093122.960964Z/release-response-first-failure.json`. No private/Java, source/operator or whole-unit/production claim.

The next5/5 browser cells passed but the required raw-ingress guard refused exactlyfive public canary-cookie requests from the newly added route.fetch interception, retained at `evidence/P13/pool-browser/20261027T095839.000325Z/report.json`. The original browser requests were credential-free; Playwright route.fetch used its browser-associated cookie jar. Reuse the established isolated forwarder, retain immediate full body/hash capture and unchanged ingress privacy gate. The acceptance recorder correctly refused this failed parent proof, so P06-T030/count remains open. Actual safe diagnosis: `evidence/acceptance/session/20261027T093122.960964Z/release-response-privacy-first-failure.json`.

## Grouped release procedure continuation — 27 October2026

Inprogress. Mandatorypreflight `evidence/acceptance/session/20261027T093122.960964Z/wave-14-release-preflight.json` reusesexistingCompletePreparedSet/requiredcomponentchecksum/skew/refusal andConcurrentPublishCAS/DurableRetry nativegroups. No newtests; freshnativeproofaftersharedhttpapiinputepoch. Expected35seconds. ExistingfullGo closure/inertsnapshots/2processcompiler/nativecleanup retained. CP002/005/006/017/018/022/026/036 apply. Registered21syntheticcomponentsproveimmutablemanifestcontract, not actualnativeallservicecontents/sourceadmission/Java/operator/productionacceptance. Reviewpool/nativeupgrade separatelybeforefurtheroriginalscenario receipts.

## Grouped graph upgrade/history continuation — 27 October2026

Inprogress. Preflight `evidence/acceptance/session/20261027T093122.960964Z/wave-15-upgrade-preflight.json` mapsexisting18nativegroups/actualtinyG1G2catalogues/review/cancel/retirement/restart to004/016/017/018/019/XC006. ExtendexistingrecoverywithfreshG2calculationandexplicitnewpathrevisionafterphysicalG1retirement; originalhistorymuststayexact. Nootherassertionremoved. FullGo closure/inertsnapshots andcompiler2/-p2, twoauthoredtinybuilds, expected150seconds. CP001/002/005/006/013/017/018/022/023/025/036. Explicitauthoredroadgroupsandsyntheticregisteredsets remainengineeringonly, noactualsource/Javaoperator/productionadmission.

Release/upgradegroupverified: `evidence/P13/releases-native/20261027T150057.713835Z/report.json` currentmanifest/CAS/nativeDBrestart; scopedP13-T001/006receipts. `evidence/P13/rebinding-native/20261027T150411.462716Z/report.json`:18nativegroupswithactualtinyengineG1/G2catalogues, explicitcontinuoussplit/merge/reusedID/realignmentreview, currentACL/admissionfences/idempotency/stalesubject,actualDB/processrestartafterphysicalG1retirement. FreshG2calculationexplicitlyappendsavedpathrevision2whileG1revision1byteexact. ScopedP13-T004/016/017/018/019receipts. XC-T006staysopen: queuefixtureadmitsbutdoesnotactivateG2duringreused-numberprojection. Syntheticregistry/coveragefixturesandexplicitdurablegroupsnotactualsourceadmission; Java/operator/wholeunit/productionremainopen.

## Native pool corruption/canary rollback continuation — 27October2026

Inprogress. Preflight `evidence/acceptance/session/20261027T093122.960964Z/wave-18-pool-preflight.json` extendsoneexistingnativeG1/G2group forphysicalownedcopycorruption andmeasuredG2failure→G1rollback; exactretainedgraphsreused, originalspreserved. Actualnativegraph/status/routespluslabelledsyntheticregistry/tile/searchprotocoladapters. Expected75seconds; compiler2/-p2/fullGo/sourceclosure/inertsnapshots, copiedsmallfaultartifactsretained. CP002/005/006/013/017/018/023/026/036. No source/Java/operator/productiongateclosed.


### Native continuation — 27 October2026
Wave18 native G1/G2 fault drill passes evidence/P13/pool-native/20261027T153527.452158Z/report.json. Owned byte-corrupt graph/source clones and actual503 canary refuse Warm. Verified G1 native route survives; explicit rollback restores G1 route and consistent labelled synthetic tile/search contexts within local3000ms budget. Exact-current archive125540 separately refuses corrupt B with A retained. CP-013: source clone inherited read-only mode; modify only disposable clone then return0444. Next run failed inventory after native passes because checksum local overwrote inventory; actual5 prior IDs all remained. Separate variable names fix cause; strict preservation remains and fresh run passes. Source/operator/Java/full-native-service/whole-unit/production gates remain open.


### Graph-chain and clock wave preflight — 27 October2026
See `evidence/acceptance/session/20261027T093122.960964Z/wave-19-graph-clock-preflight.json`. Existing groups are extended for missing activation/extraction and adjacent-clock assertions. All prior invariants remain. Applicable CP-001/002/005/006/013/018/019/025/040; real native chains and authored reused-number catalogues remain separately labelled. Full source/Java/operator acceptance remains open.


### Graph and adjacent-clock wave result — 27 October2026
Graph native154337 passes all18 groups plus actual database/process restart. An actual SQL G2 activation between G1 native calculation and exact extraction retains the G1 path; the G2 bridge refuses the old proof and new G2 spans differ. The separately authored reused-number catalogue actually activates; wrong-road acceptance refuses, old binding becomes review_required and public enrichment on the new physical road has zero old records. Current proof: `evidence/P13/rebinding-native/20261027T154337.809067Z/report.json`. Typed controls154451 retain26 prior native effects and add3 adjacent-window effects, all29 pass; a committed withdrawal separates frozen before/boundary acceptances, offset canonicalizes, accepted bytes stay identical and current epoch advances. Current proof: `evidence/P10/typed-control-runs/20261027T154451.223623Z/report.json`. Logical clock fixture instants and actual separate expiry are distinguished from host/NTP faults. All source/Java/operator/whole-unit/production gates remain open.


### Final16 shared-wave preflight — 27 October2026
Read current common pitfalls/owning plans and existing native tests; see `evidence/acceptance/session/20261027T093122.960964Z/wave-20-final16-preflight.json` for assertion mapping, commands, runtime and scope. Extend the existing groups and reuse full immutable input closures. CP-001/002/005/006/007/013/017/018/019/022/023/024/025/026/033/036 apply as relevant. Java/source/operator and full original/whole-unit/production gates remain separate.


### Remaining-item wave result — 28 October2026
Release192140 passes native topology/concurrency/interruption and actual database/process restart. B1 shared edge measures1000–1200m; B2 separated polygons measure0. Exact actual PostGIS payload hashes feed the synthetic manifest registry; incompatible B2+A1 refuses and current matching review gates remain. Distinct publishers race while independent readers retain complete21-component manifests. A real trigger holds publication before commit; eight MVCC reads verify all scoped service references and termination leaves pointer/journal/outbox counts exact. First192014 is retained: negative fixtures used obsolete descriptor hashes, and source changes overlapped its input window. The passing run freezes source and retains every original gate. Native-all-service/product/Java/source/operator/production/whole-unit acceptance remains open.


### Browser closeout preflight — 28 October2026
See `evidence/acceptance/session/20261027T093122.960964Z/wave-20-browser-closeout-preflight.json`. Existing suites are extended for distinct retained-asset, actual process restart and independent-origin semantic compatibility risks. Reuse exact075945 archive and verified retained font/sprite bytes. First192434 and passing192550 remain separate. Applicable CP-006/013/014/018/026/033. Java/source/operator/full-unit/production gates remain open.


### 28 October2026 —100 target browser closeout
Standalone193305 root and193404 subpath each pass the full10-cell five-profile pin/expiry inventory. Both old/new sessions pan, zoom and switch style; independent map pixels, changed label schema, real retained local glyph/sprite URLs/bytes, uncached area2, exact conditionals, raw credential-free ingress and explicit expired reload pass. First192434 relative-URL refusal remains; absolute normalization preserves strict release prefix/omit credentials. P13-T013/XC-T014 record these synthetic-source fixture procedures only. CP-006/013/014/018/026/033 apply. Full source/command/artifact/reviewer records: `evidence/acceptance/session/20261027T093122.960964Z`. No Java/source/India/operator/physical/whole-unit/production promotion.


### Remaining168 implementation preflight — 28 October 2026

Read current owner plan/checklist/validation, exact original dependencies, OG01 actual lessons and shared CP-001/002/006/009/013/018/023/033/036. The optimized delivery plan is docs/development/REMAINING-168-PLAN.md; exact coverage/reuse and run selection are in evidence/acceptance/session/20261027T205003.194144Z/gc-preflight.json. Add only the missing bounded generated-payload collection primitive, extending the existing native release fixture. All registered descriptor payloads remain protected conservatively, including candidate/active/prior/rejected sets; no native bundle, original upload, user record or public handler is removed. Full P13-T026 remains open for complete physical bundle reference accounting/deployed policy. One owning native/race/schema/restart run follows the grouped change; no browser rerun is justified by an unmounted file operation.


### Generated payload collection result — 28 October 2026

Implemented the marked, bounded engineering payload-cache collector over a complete registry snapshot. Every registered descriptor/payload remains protected, including all historical/candidate/rejected objects. It uses an operator connection without widening domain grants, validates the entire file inventory before deletion, bounds cutoff/count/bytes and emits safe run/stage/cause/duration diagnostics. No native bundle, original source, user row, public endpoint or scheduled task changes. Details: docs/development/GENERATED-RELEASE-GC.md. Current passing native proof: evidence/P13/releases-native/20261027T210200.435715Z/report.json; all17 required inventories, owning unit race checks, schema verification, actual database/process restart and pre-existing container preservation pass. Runtime22.341 seconds. Three earlier attempts remain retained:205804 (read-only TempDir),205954 (domain table-lock denial),210105 (filesystem timestamp precision). CP-013/015/002 entries record the corrections; none relaxes product permissions or retention. Full P13-T026 stays unchecked: native bundle/shared-reference accounting and deployed policy remain. This is zero newly completed original scenarios;339/507 passed and168 unfinished.

###28October2026 — user-selected rollback retention and reference inventory

User explicitly selected1day/1previous release set; active and in-use releases
always remain protected. Exact policy/hash is in config/operator/release-retention.v1.json
and the current delivery continuation. HR marks provided separately from native/
deployed validation and production deletion. Read owning plan/checklist/P13-T026,
exact W06 dependencies, current CP001/002/006/015/017/018/022/023/033/036 and OG01
lessons. Existing generated-cache collection protects all registered hashes;
existing durable retention and pool drain own session/in-flight safety. Reuse
the publication journal parser/fence, extending the existing native suite with
one distinct minimum-prior/shared-component read inventory. Frozen one-day
cutoff equality and unique prior ordering use independent fixture timestamps.
No unchanged browser run. Expected native campaign40s. Full native ownership/
saved-reference/drain/storage collection remains separate; this inventory does
not authorize filesystem deletion or close P13-T026. Java unchanged.

First development builds retained an unused pgx/access import; ordinary compilation and the tagged native compiler refused them before execution. Fixed imports and the intended explicit blocked-publisher ErrUnavailable assertion. Native `evidence/P13/releases-native/20261028T033858.579157Z/report.json` then refused the auxiliary expected21component count: the existing fixture contains three source families (63descriptors). Inventory correctly retained all families. Correct the oracle to independently aggregate persisted descriptor IDs and require the exact21shared baseline descriptors plus all5expected set references; no current-set-only filtering or weakened shared-reference checks. First attempts retained.

Final current18-inventory reference-plan/session/native suite: `evidence/P13/releases-native/20261028T034358.195325Z/report.json` passes in19.328s, including actual database/process restart and owned cleanup. Shared parser preserves old-session expiry; minimum rollback storage does not renew a browser session. Rejected/changed generations cannot displace the last-good prior, and missing rollback capacity is explicit. Native files/user rows are untouched; P13-T026 remains unfinished pending complete native ownership/saved/session/drain/storage collection. No new scenario receipt or production claim.

Operator invocation follow-up: reuse existing maps-db private DSN/TLS and signal handling, release strict JSON decoder and the same18-case native fixture. Add an inspect-only retention action with exact policy SHA256 and explicit synthetic acknowledgement; no delete flag/service/production path. Extend existing CLI admission tests for strict policy/acknowledgement/no-leak failures and the same native inventory subcase for real command/result comparison and refusal/no effects. Estimated additional native campaign40s; shared CI follows grouped changes. No browser/source/Java change.

Final inspect-only command campaign: evidence/P13/releases-native/20261028T035809.774243Z/report.json passes all18mandatory inventories, actual CLI/native reference equality, hash/acknowledgement refusal with unchanged persisted rows, previous role/publication/GC contracts and database/process restart in18.975s. Shared13-gate CI: evidence/P03/ci-runs/20261028T035852.840275Z/report.json. Preserve CLI first-unit failure (canonical path fixture), native035728tagged compile failure (SQL helper exec shadows os/exec; use explicit import alias), all previous attempts and final retries. No assertion, source guard, product timeout or grant weakened. Full physical GC and P13-T026 remain unfinished;0new original scenarios.


###28October2026 — configured native-file inventory preflight

Continue P13-T026 from the18-case inspect-only retention checkpoint. Read the owner plan/checklist/validation, W06 exact dependencies, OG01 lessons and CP001/002/006/007/009/013/015/017/018/023/033/036. Assertion-to-current-test review and estimated campaign budgets: evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T041537.275051Z/preflight.json. Extend the existing Config/retention CLI and its native fixture; add a distinct physical inventory contract test for shared roles/bundles, complete bounded trees, hashes, secret-overlap/link refusal and measured capacity. Group edits before one native/CI/final campaign. Preserve all existing18native inventories and restart. No browser rerun is justified by an unmounted read-only operator path. Configured files always remain protected; saved/session/runtime/source ownership and atomic file-retirement remain separate, so P13-T026 stays unfinished. No Java change.

Source review caught a file-role path being traversed as a directory, which could
include protected siblings. Require regular-file type before traversal and keep
the new explicit file-role/private-directory refusal in the existing inventory
fault test. Shared-path reuse now rechecks identity/size/mode/time, and root
identity is checked after inspection. These are pre-release source corrections,
not observed production effects. First native attempt041942 failed the fixed
1TiB insufficient-storage test because the shared filesystem reported3TB; CP009
records the exact distinction and correction. No deletion or grant is enabled.

Verified current configured-file inventory: evidence/P13/releases-native/20261028T042300.894055Z/report.json passes18mandatory release inventories, actual optional CLI and database/process restart in21.055s. Shared13-gate CI evidence/P03/ci-runs/20261028T042342.731871Z/report.json passes all three new inventory contract methods and existing tests. 1242 current input/artifact hashes match. Intermediate passing runs preceded additional root-role/exact-reference/capacity-classification assertions; each retains its own source closure. No browser source changed or new browser pass claimed. CP041 now records the source-review role correction. Final source/evidence/plan/contract/cleanup integrity is linked by the delivery handoff. P13-T026 remains incomplete; exclusive ownership, external/unconfigured/source/saved/session/in-flight references, atomic runtime/file retirement and effective deployed storage remain. No Java change or whole-unit lesson file.


###28October2026 — completed native-builder ownership preflight

Read COMMON-PITFALLS and current OG07 plan/checklist/validation, existing builder output/checkpoint/policy source and OG01 prerequisite lessons. Applicable CP001/002/006/013/018/023/033/036/041. Exact coverage/reuse/selection: evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T044913.887822Z/completed-native-output-preflight.json. Verify actual sealed builder outputs with the existing worker lock, manifest/policy/current-checkpoint bindings and complete file hashes. Reuse native kill/resume/retry/corruption fixture and extend its actual CLI inspection; no source reparsing or native rebuild solely for read-only inspection. Full reader drain/shared saved/session/source references and deployed storage/collection remain separate; no deletion or P13-T026 pass is implied.

## 28 October 2026 — completed native output inspection result

`python3 scripts/implementation/probe_engine_jobs.py` passes all10owning native
groups at `evidence/P04/engine-job-runs/20261028T054701.840141Z/report.json` in
33.49seconds. The new CLI checks the exact immutable manifest/policy/checkpoint
and every completed native file under the existing worker lock; actual completed
native output, wrong-manifest refusal and unchanged hashes/mtimes/history pass.
All52current inputs and216artifacts were independently rehashed with zero drift.
The reused kill/resume/corruption/native-route/tmpfs-exhaustion checks remain.
No source is reparsed, native binary executed by inspection, completion rewritten
or file removed. Worker locking does not prove runtime-reader drain. Complete
serving-bundle ownership/shared references/atomic retirement and deployed reserve
remain open; P13-T026 is not passed. CP006/018/023/033/036/041 apply.


## 28 October 2026 — grouped 93-row implementation and test preflight

The exact 93 Maps-side rows are frozen in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/maps93-baseline.json`. Implementation is grouped before test extension and one serial shared campaign. CP-001/002/006/008/013/014/018/023/024/036/041 apply; assertion-to-existing-test mapping, selected commands, runtime budget and source/staging limits are in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/coverage-runtime-preflight.json`. Existing fixture helpers and exact pinned native outputs are reused. New retirement-action concurrency and source-stream faults have distinct failure boundaries; current source-ID/filter/restore assertions are extended in place. No original acceptance is promoted by source changes or this preflight. Results follow after the shared campaign.

## 28 October 2026 — current grouped engineering results

The exact93queue and assertion-to-existing-suite review remain at `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z`.
`engineering-summary.json` independently verifies3,828current source/artifact hashes
with zero drift:100workflow browser cells,20private-overlay cells,26model methods,
18release native inventories with database/process restart, the existing native
G1/G2 pool chain and all13CI gates. Campaign
`evidence/acceptance/maps93/20261028T073833.958572Z/report.json` passes in one serial
shared verification/fix cycle; the release-only exact-closure refresh is
`evidence/acceptance/maps93/20261028T075254.344635Z/report.json` (22.060s).
Pinned browser discovery now freezes complete case identities before execution
and requires exactly-once passed results with zero retries;3distinct foundation
regressions pass within shared CI. First failures and corrected fixture attempts
remain retained. Earlier selective public-map80cells are supporting evidence at
their original source hashes, not a fresh full current map-suite result.

No original scenario is promoted by these engineering checks:350/507scoped core
passes,157unfinished; all93Maps rows still need their complete original procedure
and prerequisites. Java services/config/runtime are unchanged. FullIndia is the
user's first local objective; source/terrain, explicit national worker resource
policy and adequate current-disk capacity remain prerequisites. Staging absence
does not block independent local implementation. See
`docs/data/LOCAL-INDIA-BUILD.md` for the concrete current-disk candidate, preserved
source identities and remaining source/resource work. Production-ready staysfalse.
No whole-unit completion or completion-only lessons file is asserted.

## 29 October 2026 — India inside the feature workspace

User requested India in the existing feature workspace, not only its separate preview. Read owning plans/checklists/validation, W02/W03 prerequisite scope, OG01lessons and CP001/002/006/007/010/012/013/014/018/023/026/033/039. Preflight/assertion mapping: `evidence/P13/country-workspace/20261028T160000.460869Z/preflight.json`. Grouped implementation adds a separately pinned loopback-only country adapter to configured regional startup, explicit public options and safe correlated invalid-request logs. Country default/India-Bengaluru control, full-country camera/coordinates, source-qualified inspection and public-link coverage operands reuse the common workspace. Existing17asset cap, region/native input caps, source admissions and Java remain unchanged. Country canonical detail is explicitly unavailable until its matching index exists; regional service/route/search pins are never represented as country-wide. The country visible-feature list shows first200with total/narrowing disclosure; geometry/tiles remain unchanged.

Extend existing public link, startup config and regional workflow tests; add a distinct country namespace/coverage isolation journey. The first TypeScript filter declaration mismatch is retained; the typed retry passes web/models/affectedGo race. First browser `20261028T162837.030505Z` completed4cases but finalJSONpackaging hit Invalidstringlength. Its parent stays failed, JUnit/screenshots retained. Shared recorder now stores every network JSON by file, preserving bodies/headers/assertions and avoiding inline report duplication. Current `evidence/P13/regional-functional/20261028T163353.962334Z/report.json` passes all8root/subpath Chromium/Firefox journeys with zero skip/flaky/retry. Every observed country tile body matches the independently sealed sorted archive index. Current `evidence/P03/ci-runs/20261028T163913.420950Z/report.json` passes all13gates.

Exact case identities are reconciled in `evidence/P13/country-workspace/20261028T160000.460869Z/case-inventory-reconciliation.json` at unchanged test-source hashes; discovery occurred after this run, so no before-run claim is made. The reusable runner now discovers/verifies the exact inventory before future runs using existing browser_inventory helpers; Python syntax and the same helper/discovery/report mapping are verified without replaying the8unchanged journeys. Current coverage/model/runtime receipts and safe logs are retained.

The single historical preservation `evidence/P13/regional-history/20261028T163339.791683Z/report.json` passes414canonical proofs and rebinds207to exact retained oldbytes in590.128s (592.968s supervisor). This is metadata preservation, not a product replay; do not repeat it for small edits. Source-only reload preserves prior executable/web snapshots and running native graph/search containers. Both8830and8810restored after app closure; primaryworkspace8810is India-enabled, standalone link now reads Featureworkspace. No original procedure/unit is promoted:350/507scoped passes; all93Maps original scenarios/fullnational services remain unfinished. Final integrity and live resource pins are in `evidence/P13/country-workspace/20261028T160000.460869Z/final-checks.json` when present. No completion-only lessons file is due.


## 29 October 2026 — local India routing workspace integration

The user directly requested finishing the next priority: connect the already built country graph to the local workspace. This authorizes the local development provider/composition only, without production publication or a new graph build. Read OG14/OG07/OG09 owning plans, checklists, validation and OG01 observed prerequisite lessons; apply CP001/002/006/007/013/018/023/027/028/033/040/041. Existing national graph, basemap/archive, source corpus and Bengaluru/search/postal data remain. Current preflight/source/proof snapshots: `evidence/P09/country-workspace/20261029T034527.204772Z/preflight.json`.

All30,101,478original OSM ways stream to a fixed-width sorted access-policy index (361,217,808bytes; SHA2569a0f10fe3e2aa88a1e48610d4c47f0c2a83b39ab0ff2c5c0c0ea16b8dd4c7382) in419.475s, peak130,383,872bytes. One worker,600second/512MiBoutput limits hold. SourceSHA is verified before/after. NativeTag callback first used the wrong property and a retained tiny fixture failed; corrected owning field k and independent binary mode/precedence/refusal tests pass. Completed-index receipt preservation is now explicit on repeated failed no-clobber attempts. This index is not a geography or road-law admission.

The Go country provider verifies every completed graph byte/manifest, source index ordering, original-source/QA/corpus bindings and serving configuration before startup; live checks retain file/directory identities. Each returned directed edge must exist in the original source index and pass the existing mode/private/conditional/destination guard. Current graph/profile/access pins identify a new immutable development set; regional data/search/postal pinning remains separate. Geographic bounds are an extract envelope and source-way membership, not complete reachable-country coverage. Native directions preserve existing geometry/metrics/walk/cancellation and source controls.

A separate768MiB/oneCPU/read-only loopback native provider runs at8832. First startup correctly refused because the build recipe has service_limits.status.allow_verbose=false; native tiles were present but the required has_tiles status was omitted. A separate serving configuration changes only that status field totrue, and Go requires semantic equality to the original recipe apart from that one flag. Original graph/recipe bytes remain. The retained first lifecycle/candidate failures are separate from the corrected native/candidate passes. No graph rebuild occurred.

The candidate at18810passed all16exact original four-city/four-profile route bounds and wayIDs plus six malformed/stale/unsupported/outside-extract contracts, and regional search. Live8810was then reloaded to that verified composition; Bengaluru native graph remains available for recovery. UI labels now distinguish India development routing from Bengaluru-only search/postal, with static ETA/no timezone/live traffic/complete legality acceptance.

Existing grouped focused Go race, directions/country models, web build and16source model checks pass. Canonical temporary-path refusal was retained and corrected only in the fixture. The first rendered journey retained an old1.29km regional golden while the country graph/recipe selected1.58km; do not promote that old-golden failure or copy the new observed total into it. For the country graph, check independently summed geodesic geometry under the declared local journey envelope and exact graph pin, while retaining the unchanged regional golden and16exact original four-cityway/metric oracles. Exact root browser failures and the native source comparison remain retained. A later country map reconstruction exceeded the generic7secondexpectation without network errors (all33recordedresponses200); use the existing45secondcountry-map readiness budget, preserving route/product deadlines. The initial selective CLI mistakenly let variadic --project consume the filename; corrected --project=chromium-desktop remains a separate pre-browser retry. Final browser/recovery/shared proof gates are recorded below when verified.

Coverage/reuse: extend the existing directions guard/capability and country/regional browser journeys; add only distinct binary-index/hash/path-identity checks. Reuse the exact completed graph/native QA, country archive/full decode and original corpus. No repeated source scan, graph build or unrelated native/browser suite. Full original93 and complete India legality/long-distance/island/quality/admin/timezone/production gates remain open; Java and automatic cleanup startup remain untouched/deferred.


The final source/index model inventory passes16methods including receipt-preserving no-clobber. The original country index remains bound to its exact executed producer snapshot, while newer parser-version/no-clobber guards are tiny-fixture verified without rescanning the source. The country Chromium selective journey passes32.402s. The first full matrix then found that the new wording “No live traffic or timezone database.” no longer met the existing truthful disclosure contract “No live traffic.”. Restore that exact sentence and separately disclose the missing timezone database; do not weaken its assertion. This is retained at `evidence/P13/regional-functional/20261029T040355.202226Z`. The combined release now names its India-routing/Bengaluru-data scope. Current full root matrix passes4/4 withzero skips/flakes; final subpath/native recovery/shared checks follow.


Final rendered matrix `evidence/P13/regional-functional/20261029T040627.554620Z/report.json` passes8/8cases (4root+4subpath,Chromium+Firefox), zero skips/flakes/automaticretries, in202.992seconds including subpath build/start. It includes actual India tiles, source-backed Mumbai39m route, country/regional display changes, style reconstruction, Bengaliuru search/postal/source details, ordinary route editing/stops, cancellation, failure/retry and exact immutable context.

Actual native country stop/recreate/start passes in12.024s (`evidence/P09/country-workspace/20261029T034527.204772Z/native-recovery/report.json`): no fresh context or route during the outage and no regional routing fallback; existing pinned search remains available; the same country pin, distance and directed walk recover without app reload or graph rebuild. Serving config writes now preserve identical bytes/mtime, so a native restart does not invalidate the sealed input identity. Native peak before stop426,078,208bytes (406.34MiB), all memory max/OOM counters zero under768MiB. Temporary18810verification app is retired; live8810andstandalone8830remain. Shared CI and final recorded-evidence preservation follow; full country legality/coverage and original93acceptance remain open.


## 29 October 2026 — user-observed Delhi–Bengaluru gap addressed

During integration the user correctly noted that PIN/place search and intercity routing did not yet match Bengaluru. Answered that search/postal stay regional and inspected their actual route failure. The composed route failed at the regional3-secondnativeheader/64KiBpayload/1000vertex limits. Direct native route is2148.085km,119,298bytes and16,788vertices. The first long-route probe then caused a confirmed768MiBOOM(exit137); preserve its Docker/native diagnostics and restore the owned provider. First local smoke/browser passes did not establish this long-route envelope and are not promoted.

Country-only limits now allow32,000vertices,2MiBnative/coordinator/client responses and18secondroute budget (12secondheader,22secondUI). Existing regional limits and coordinator2MiBmaximum remain unchanged. Long traces are verified in continuous100km/2000vertex chunks, with boundary-edge fragments merged before whole-leg source checks. Native re-clipping produced an observed one-microdegree/0.111metre endpoint rounding difference in two chunks. Permit at most one1e-6degreequantum and0.16m only at country chunk endpoints; every interior remains exact, and the original route geometry is unchanged. Independent boundary/overflow/default-regional/protobuf hard-rule tests pass. Source-denied edges may be retried under native hard exclusions at most3times/64edges; every returned path still passes the original-source postcondition. An unresolved/unknown/denied path never becomes a display route.

The earlier country index copied the regional any-conditional rule and incorrectly made hgv/motorcycle-only conditionals veto cars. Refine only all452flaggedways from the same originalPBF using nativeIDfilters; preserve the originalv1index and exactproducer. The source-backed mode relevance/override fixture preserves genericaccess:conditional and private/destination denial, adds relevant one-way and truck-size conditionals, and leaves unrelated motorbike/truck restrictions out of car decisions.408recordschange, in11.014s, output361,217,808bytes/SHAeae9fb58f789b8bcf805e41fd26efed795d0d471249f47bd8f31473ea9c3c23e. This is a source-policy correction, not acceptance of unknown time conditions or countryroadlaw.17source/indexmodels pass.

A separate serving-only memory correction lowers four reserved-label capacities to100,000 and enables clear_reserved_memory. Exact semantic comparison permits only those memory fields and verbose status; every graph/build/cost/access input remains unchanged. Runtime cap1536MiB/oneCPU, read-onlygraph, within the existing8GiBDockerVM. Source/access/long-route-budget semantics now identify a distinct profile gate.

The exact public-source Delhi stop(77.21561026,28.62951652) to Bengaluru road stop(77.5857517,12.9235041) passes the composed candidate:2,172,322metres,17,303geometryvertices,4,160source-checkededges,1.086s warm. The initially requested city-center coordinates still refuse rather than traversing source-denied roads; no route is forced. Native/current metadata and controls remain bounded. PIN/place search still has no national index and remains the next separate priority. The final existing browser journey now fills these stops through ordinary controls and requires the route summary plus visible route pixels; current root4/4passes with no skips/flakes. Final subpath/shared/evidence gates follow.

First sharedCI `evidence/P03/ci-runs/20261029T041051.540379Z` passed12of13commands but the unchanged areas abuse vertex/length=false request hit its5secondclientdeadline during the parallel all-package race run. Keep that failure; do not relax its request deadline or assertion. The final fresh CI usesGOMAXPROCS=2 to bound compiler/package concurrency after native/browser work, with the same gates/assertions. No unrelated feature source is changed.


Final current integration gates pass:13sharedCIcommands at `evidence/P03/ci-runs/20261029T044258.589079Z/report.json`; all8rendered root/subpathChromium/Firefoxcases at `evidence/P13/regional-functional/20261029T043748.723842Z/report.json` including an independently asserted visible2,172.32kmDelhi–Bengaluru route. Final liveAPI verifies16exactfour-citysourcecases, sixnegativecontracts andinterstate17,303vertices/4,160edges/2,295independently source-allowedways with geometric length consistency. Current memory-correctednative stop/recreate/start recovers the samepin/route withoutappreload; regional search remains available duringtheoutage. Exact currentresult `evidence/P09/country-workspace/20261029T034527.204772Z/result.json`. Historical source/proof preservation andfinalmetadata integrity follow onceafterallgroupedcodechanges. Original93/statuscounts/productionacceptance remain unchanged.


## 29 October 2026 — remaining native collector source review

Read owning plan/checklist/validation, exact P13-W06 dependencies, OG01 lessons and CP-006/017/018/023/033/036/041. Current implementation boundaries and exact source hashes are recorded at `evidence/acceptance/maps93/inspector-gap-20261029T120527.231480Z/native-gc-source-review.json`. Local drain/retirement and scoped saved-reference inventory are implemented; external engine URLs still have independently managed lifecycle, so adapter close cannot establish physical engine shutdown. Complete managed ownership/durable native reader leases, full physical reference accounting and effective storage/partial-removal handling remain agent implementation work. The payload-cache collector and inspection-only CLI cannot safely substitute for this work. No deletion or new GC acceptance is claimed, and no additional human approval is requested for the inspection.


## 29 October 2026 — configured regional roles and actual operator-private inputs

Read owner plan/checklist/validation, exact P13-W06 dependencies, OG01 lessons and CP-001/002/006/007/017/018/023/033/036/041. Coverage/reuse/runtime preflight: `evidence/P13/native-retention-config/20261029T123447.102595Z/preflight.json`. Reuse existing walker/shared-path/private/capacity fixtures; a separate regional-configuration method isolates the distinct optional component contract, and a separate CLI private-input method verifies the distinct actual operator connection boundary. No browser code or application route changes; no repeated browser matrix.

The inventory now represents every configured regional/country/places/postal file role, retaining strict single-file source roles and shared references. The actual operator DSN can differ from the serving DSN; source review found it was absent from the previous private-file exclusions. The exact previous main/retention call-path overlay fails the new owned-listener preflight contract. Corrected overlap refuses at native_private_files before native hashing and before any connection, with safe structured operation/stage/run/duration/class fields. No actual live credential hashing/exposure is observed or claimed. Explicit/ambient indirect service settings also refuse, with current assertions.

Focused race checks pass; all18native release inventories and database/process restart pass in25.50seconds.14sharedCIgates pass. The later service-file test assertions require only current CLI race/vet/integration compile; retained old test bytes and unchanged production/native CLI byte equality justify unaffected reuse. All current source/artifact hashes are independently checked at `evidence/P13/native-retention-config/20261029T123447.102595Z/bound-current-proof.json`. Full actual country config remains an observed capacity refusal after39,304,783bytes, under unchanged4096file/256MiB/6second limits; no cap is raised and no complete country inventory or P13-T026 pass is claimed.

An attempted help query supplied --help to the existing release runner, which has no argument parser and ignored the token. Its already planned18case gate ran successfully once; retain the exact command and do not replay it merely to relabel the flag. CP-018 prevention is updated. All owned native resources are removed by their runner; only the active maps/providers and proof-needed inputs remain. The duplicate current CLI comparison binary was removed after verified byte equality.


## Cooperating physical readers and owned foreground-child drain — 29 October 2026

Applicable pitfalls: CP-001/002/006/007/013/017/018/023/033/036/041. Read the owning plan, validation, checklist, exact P13-W03/W06 dependencies, prior configured inventory/retirement/saved-reference records and OG01 completed lessons before changes. Full W06/source/operator/deployed prerequisites remain open. Coverage/runtime mapping and original source hashes: `evidence/P13/native-reader-leases/20261029T135111.547950Z/preflight.json`. Existing retirement tests are extended for failed/cancelled drain, retry and once-only Close; distinct filesystem/process contracts live in nativelease tests. No browser assertion changes.

Implemented an unmounted nativelease boundary: canonical single physical file shared flocks, strict separate private control marker/permissions, durable pre-action fence and permanent successful-retirement tombstone. Same physical path shares a fence across Store/process handles; hardlinks/symlinks/corrupt or empty state refuse. A duplicated descriptor remains locked after parent Lease.Close, without explicit LOCK_UN. An actual parent kill leaves its surviving child lease busy; actual action-process kill leaves the synced fence and explicit retry succeeds. No payload is removed. Trusted immutable inputs/local flock/cooperating reader obligations are explicit.

Trusted fixed foreground-child Start holds at most64file leases and passes duplicated fd3up descriptors. Stop sends TERM only to its exact os.Process, waits for reap and retains leases until Wait; context expiry (maximum30seconds) kills that child and refuses success. Uncooperative/daemonized/container engines and arbitrary external URLs remain unowned. No PID adoption, discovery or process-group signalling. Safe finite logs classify start/exit/drain/action/context/integrity failures without file paths/arguments/native errors. The pool's optional Backend.Drain must succeed before Close and retirement action. A failed/cancelled drain retains the local warm tombstone; explicit retry re-drains, and legacy Close runs once only after all drains.

First focused run failed in2.462s: strict canonical command guard refused the owned Go test executable through macOS's temporary alias. Retain focused-first/report.json and exact failed sources; canonicalize only that owned fixture executable. Selective affected retry passes in3.571s. Actual tiny G1/G2/shared-file subprocess integration proves G1drain before action, G2/shared readers remain busy and all bytes unchanged. A deliberate drain-disabled overlay fails the owning contract; drain-control-verification.json verifies the expected first diagnostic rather than labelling the failed test as a product pass.

All14sharedCIgates pass at evidence/P03/ci-runs/20261029T135843.289078Z/report.json (107.662s). A later test-only teardown improvement explicitly reaps a readiness/assertion-failed helper. Current nativelease race3.156s, vet0.167s and integration compile0.883s pass; ci-current-binding.json rehashes the unchangedCIclosure and retains the exact pre-teardown source. No unchanged browser/native engine suite repeated. Actual engine compatibility and configured host activation remain to implement/verify. Current public serving/externally launched engines are unchanged.

P13-T026 remains partial; counts stay351/507scoped,12/168deliverycomplete and92Maps unfinished. Complete physical/source/shared/saved/session references, actual engine supervision, effective host/container reserve and policy-fenced physical collector remain open. No new human input, deletion authority, national budget change, whole-unit lessons or production readiness is inferred. Current queue and next action are in `evidence/P13/native-reader-leases/20261029T135111.547950Z/HANDOFF.md`.


### Actual pinned foreground-engine follow-up —29October2026

After the user requested continuation, inspected existing native.py/actual tinyG1/G2fixture and current routinggraph/native source. `actual-native-preflight.json` maps the distinct actual-engine gap to inherited descriptors, real source route and exact child/lister shutdown. Added one integration test plus --reader-leases selection in the existing runner; no existing graph-chain assertion removed or repeated. Reuse original8tinyG1files and pinned Valhalla image, unchanged hashes/config. One512MiB/oneCPU/no-network/read-only container suffices.

First actual run142711fails after all8descriptor/route checks because an unrelated5sfixtureStopdeadline conflicts with original28sdrain+1sshutdown. Failure/compiledbinary/logs retained, exact owned container cleaned and7preexistingIDs unchanged. Correction documented before retry at native-drain-budget-correction.json: use existing30sAPIcap under40stest/45sprocess/55srunner bounds. No product/native recipe change. Actual retry142807passes in31.313swrapper/28.28stest, with8actual inheritedFds/1,735mroute/28.129sTERM→reap, listener absent, exclusive post-drain fences and all original bytes unchanged. Successful disposable compiled binary removed after exact hash comparison; no graph/evidence/source removal.

Current proof evidence/P13/native-engine-readers/20261029T142807.489305Z/report.json. Tagged nativeleasevet3.356s/integrationcompile2.656s and optional runnerhelp/unknown no-side-effect checks pass. Existing14CIgates and exact-current nativelease race remain bound in ci-current-binding.json; all normal product sources unchanged since thatCIrun. Other native engines, host/container ownership/adoption, configured8810activation/full references/collector/reserve/deployed gates remain unfinished. P13-T026counts unchanged.


## 29 October 2026 — bounded operator drain and live publication guard (in progress)

Read OG07 plan/checklist/validation, exact P13-W03 prerequisites, OG01 completed lessons, automation preflight and relevant CP-001/002/005/006/007/017/018/023/033/036 source/evidence. Preflight and before-edit snapshots: `evidence/P13/operator-drain/20261029T145255.724040Z/preflight.json`. Existing pool tests own cancellation/failed actions/physical readers/Warm races; existing retention fixture owns the durable journal and publication lock. Extend them for independent operator deadlines, guard-context propagation, synchronous post-drain checks, final-guard failure tombstones, a 28-second live callback, actual publisher blocking beyond 20seconds and exact owned connection termination. A separate guard helper is needed for live transaction health; no browser assertions change.

Planned serial checks: focused release/pool/nativelease race (~5seconds), existing18-inventory release/restart fixture with one28-second callback (~65–100seconds),14shared CI gates (~108seconds), exact-byte history and metadata/contracts/environment checks. Retain first failures and selective retries; unchanged rendered/actual Valhalla proofs keep their original scope. No source/production/whole-unit or P13-T026 promotion, provider adoption, import or deletion.

### Native verification and implementation

`WhileRetirableGuard` uses a separate40-second operator bound,6-second eligibility acquisition, one unchanged publication-lock transaction,100msheartbeat and serialized1secondconnection checkpoints. The callback receives the live cancellation context and checkpoint. Pool retirement keeps public sync/request deadlines unchanged; it checks the fence after reader drain, before adapter close/action and after action, and keeps the local running/tombstone fence until final durable guard success. Failed final checks require explicit retry. Checkpoints do not make filesystem effects atomic with lock loss; complete physical/reference/policy fences remain prerequisite to collection. Legacy short `WhileRetirable` compatibility callers stay separate. No endpoint, scheduler, configured engine adoption or physical collector is added.

Focused release/pool/nativelease race passes in6.080seconds at focused-first/report.json beside this work. The pre-change pool overlay fails with the expected independent deadline diagnostic in1.464seconds; old-pool-control/report.json labels it as a negative control. Existing native procedure passes18required inventories plus its existing extra admitted-lookup case and real database/process restart: `evidence/P13/releases-native/20261029T145843.949781Z/report.json`, total47.380seconds. A28.003secondcallback retains the exact connection's publisher row lock beyond20seconds; actual termination cancels the callback in0.106seconds, synchronous checkpoint denies effects, the parent remains usable and a fresh explicit transaction retries. Active/cancelled refusal and exact eight-field redacted diagnostics pass. All7preexistingcontainers survive; creating runner removes both exact-hash successful executables after owned teardown and preserves failed outputs.

First attempts remain:145634compile helper assumed Config on access.Beginner, corrected using the existing DSN helper;145726passed behavior before its telemetry oracle incorrectly required a ninth field copied from a collector. Correct the oracle to eight explicit allowed keys; retain both failures in retained-failures.json. No product deadline or diagnostic privacy requirement was weakened. SharedCI and final metadata checks follow separately.

All14shared CI gates pass: `evidence/P03/ci-runs/20261029T145954.132049Z/report.json` in63.447seconds. Current CI/native input closures match every declared byte after the run. No unchanged browser or actual native-engine workload repeated. Completion summary `evidence/P13/operator-drain/20261029T145255.724040Z/completion-summary.json` binds the current source/native/CI results and retained failures. The next unit is explicit configured host ownership; full physical/reference/collector/reserve and deployed gates remain open. Counts stay351/507scoped,12/168deliverycomplete,156unfinished=92Maps+61Java+3parkedlanguage.

### Final cleanup order and historical integrity

Historical exact-byte preservation passes415canonical proofs with69updated paths at evidence/P13/regional-history/20261029T150156.871764Z/report.json. Prior runs measured~491secondsacross~582kfiles; the initial preflight undercounted this history cost. runtime-preflight-correction.json records the corrected estimate; native47.380seconds/CI63.447secondswere already complete.

An isolated old-finalizer control found successful scratch cleanup preceded final input-closure validation. Move closure validation before cleanup, retain partial removal receipts and finite correlated duration/stage/cause. Current three-case isolated finalizer checks pass: success removes both exact-hash executables; changed input or binary preserves both; safe cleanup diagnostics pass. No native suite repeats for this runner-only continuation. runner-continuation-binding.json binds the exact original native runner snapshot, unchanged current Go/native/product inputs and all currentCIinputs to current runner-cleanup-verification.json. The full native/restart result belongs to its recorded runner bytes.

Final integrity first attempt: coverage and plan pass; execution validator exceeds the240secondharness bound and is retained as exit124 in final-checks/report.json. The final print also attempted relative_to on an already-relative report path after writing the failure receipt; correction affects only the evidence harness. Retry only execution with900secondallowance and run unexecuted contracts/environment/whitespace independently. Do not repeat native/browser/CI/coverage/plan. The timeout is an incomplete integrity check, not a product failure or pass.

Final integrity now passes at `evidence/P13/operator-drain/20261029T145255.724040Z/final-integrity.json`: initial coverage/plan retained, execution-only retry207.775secondspasses after the first240secondtimeout, contracts16/16, doctor/repository/whitespace pass. Current execution reports689613hashrequests/129484unique versions. No accepted work/scenario status or original document changed. Next-host read-only preflight preserves the tested same-Linux-process/filesystem boundary; cross-VM/external-container FD ownership remains unverified. All full host/reference/collector/reserve and P13-T026 gates remain open.


## P13-W03 explicit managed graph host —29October2026

Preflight: `evidence/P13/managed-native-host/20261029T153010.853571Z/preflight.json`. Before edits, reviewed OG07 plan/checklist/validation, exact P13-W03 dependencies, the current handoff, nativelease process/reader tests, startup configuration/inventory tests and existing external-provider composition tests. No complete OG06/OG07 prerequisite lessons file exists; no whole-unit lesson is created. Applicable CP-006/007/018/023/028/033/036/041. Existing raw-reader and external-provider product proofs retain their scopes. New distinct assertions are explicit managed config/pins, exact Linux child socket ownership and configured host lifecycle; strict config tests and existing native-reader runner are extended, with a separately selected native test. No browser contract/assets change, so no new rendered run is planned.

Implementation: optional engineering-only managed_graph v1 selects one fixed foreground Valhalla argv on sealed /data. It refuses retained sets, analysis workers, regional/production mode and external endpoints. Exact release-set/graph/executable pins, complete bounded graph files with native leases, second graph verification under guards, no inherited arbitrary environment, live native canary and exact Linux socket inode/child-FD ownership precede use. Host shutdown fences new requests, waits for exact child reap before close, reports failure and preserves handles for explicit retry. The compiled maps-release drains HTTP before bounded native shutdown and exits nonzero on drain failure. The graph backend receives the same drain callback; no collector or external provider adoption is activated.

Verification preflight: focused three-package race selection about30s, one512MiB/oneCPU/pids128 owned no-network Linux fixture about100s, shared14-gate CI about70s. One historical byte preservation about470s and final execution up to240s are required because startup/native dependency sources occur in canonical proofs. All first failures, input/toolchain/artifact hashes and exact commands are retained. Broader native database/browser suites are reused only in their original scopes, never as new managed product acceptance.

First native attempt `evidence/P13/managed-engine-host/20261029T154224.592360Z/report.json` failed before readiness with native child exit. Independent pinned-image ldd checks in the current preflight directory observe libprime_server.so.0 missing from the isolated environment, and zero missing libraries with fixed LD_LIBRARY_PATH=/usr/local/lib. The recipe adds only this pinned library path. Original first-failure bytes remain; no image/toolchain/source-resource limit changes. Selective native retry follows.

The selective native retry passes in28.62s: `evidence/P13/managed-engine-host/20261029T154333.859992Z/report.json`. All8physical files stay busy while native runs;1735mroute and owned socket pass, normal native drain28.098s, exact same-config restart and cancelled-drain refusal/explicit reap retry pass. Zero input bytes change; owner-checked container teardown and verified successful binary retirement complete. Separate structured-log check validates every failure operation/stage/generated correlation/duration/cause and absence of paths/release IDs/raw native errors. First focused race selection passed before final guard/library/log wiring; required shared CI verifies final ordinary sources. Full composed managed-host late-abort/publication acceptance remains explicitly unfinished; no new original scenario or production pass.

Final ordinary sources pass all14sharedCIgates at `evidence/P03/ci-runs/20261029T154527.556295Z/report.json` in104.131s;590input versions are checked against current files. Native285input versions are also exact-current; no passing native application test is replayed just for metadata. Current summary: `evidence/P13/managed-native-host/20261029T153010.853571Z/completion-summary.json`. Canonical preservation/final metadata follow once after the grouped edits.

Live ownership review found a CP-027 recurrence before final acceptance: the first configured graph passed the URL-based lease.Check directly to releasegraph after a startup-only child-socket check. No external listener takeover is claimed observed. `live-guard-preflight.json` beside the current summary records the source review and affected selection. The final guard checks the exact live child socket before and after every typed native proof; existing releasegraph buffering/final proof keeps successful data withheld on child exit. The same native lifecycle test stops/reaps the real child inside a successful proof callback and verifies a later successful callback is refused without invocation. Only that affected native selection and the current14sharedCIgates rerun; earlier passes/first library failure remain separate.

Initial historical preservation passes at `evidence/P13/regional-history/20261029T154814.831842Z/report.json`:415canonicalproofs/137changed references, actual measured runtime in that report. The subsequent live-guard delta touches sources already removed from historical current-path closures; final execution validation verifies the full closure instead of repeating unchanged history/application tests.

The second shared run `evidence/P03/ci-runs/20261029T155732.914758Z/report.json` retains one existing operator-deadline subcase failure: after_close observed public context remaining -1.313ms. Source review shows its deadline was created correctly but caller scheduling outlived the20msfixture. The existing test now compares the absolute deadline against measured Acquire entry/return plus the unchanged20ms; production deadlines,60msdrain, all fault/retry assertions and40secondoperator bounds are unchanged. CP-008 is extended. Shutdown-fenced HTTP requests also emit generated response/log correlation, fixed stage/cause and duration, verified in the existing host failure test.

A narrow late-source preservation scan snapshots415canonical manifests and finds zero direct edges to the changed retirement fixture; earlier startup/config/owner edges already resolve original retained snapshots. It preserves the exact before-test bytes and reports scope explicitly at `late-source-preservation/report.json` beside the current summary. Required final full execution hashing remains mandatory; no assertion or input hashing is dropped. Actual same-native selection after the final log/test changes passes at `evidence/P13/managed-engine-host/20261029T160136.890370Z/report.json`.

Final native selection `evidence/P13/managed-engine-host/20261029T160136.890370Z/report.json` passes all lifecycle/live-child assertions; drain 28.104s. Final current shared CI `evidence/P03/ci-runs/20261029T160254.494569Z/report.json` passes all14gates in 123.49s. All285native and590CIinput versions match current files. Shutdown refusal diagnostics are separately checked for correlation/stage/cause/privacy. Current summary and next composed-host topology review remain beside the handoff. Final full metadata/contract/environment validation follows; scenario/package statuses and original sources remain unchanged.


## P13-W03 composed managed host —29October2026

Preflight: `evidence/P13/managed-composed-host/20261029T163959.306952Z/preflight.json`. Read OG07 plan/checklist/validation, phased-plan ownership, exact tracker dependencies P13-W01/P09-W01/P06-W06, OG01 observed lessons, automation preflight, current managed-host handoff and source. Applicable CP-001/002/006/007/017/018/023/028/033/036/041. No complete OG06/OG07 unit lesson exists. Existing native composition owns actual certificate/map/search/postal setup; existing startup owns durable synthetic registration/review/publication and external-provider browser/restart coverage. Share durable publication setup and add a distinct selected compiled-process managed lifetime helper. No browser assertion or product source changes are planned.

The Valhalla image will own maps-release and its child, sharing only a labelled owned PostgreSQL socket volume and the owned search network namespace. This preserves fixed loopback search/Unix DB contracts without remote DSN exposure, extra privileges or adopting an external process. The isolated root search-probe role inherits existing www-data read grants; application DB uses www-data. Existing source snapshots/images/corpus are verified and reused; no native source import/build. Selection: one `python3 scripts/releasecomposition/probe.py --managed-startup` (~200seconds plus compile/setup), all14sharedCIgates (~125seconds), one exact historical preservation (~470seconds), final execution (~200seconds)/plan/contracts/doctor. Preserve first compile-cache environment refusal and helper extraction compile failures separately; no global cache permission change. Every actual28second native drain keeps its original recipe. Full P13-T026/reference/reserve/collector/retained/multi-engine/production and scenario counts stay open.

First runner preflight `evidence/P13/release-composition-runs/20261029T164247.985132Z/report.json` refused before native setup because the old successful disposable maps-graph executable had already been retired. Rebuild only the current pinned Go supervisor for the selected managed run and record its full source/artifact identity; immutable retained graph/corpus/search/tile inputs remain hash checked and are not rebuilt/imported. No old runtime hash is relabelled current.

First native composition `evidence/P13/release-composition-runs/20261029T164324.105880Z/report.json` retains actual passing late-web and signal-cancel aborts (33.769/33.595seconds), each with released physical leases/unchanged publication, then a process-oracle failure. The Go child was attached to another OS thread: `/proc/<pid>/task/<main>/children` alone cannot enumerate all process children. Aggregate all task children, require one exact executable, and now independently capture/reap that child on both aborts as well. Tighten structured-log value types and add complete compiled command source closure/preexisting-container preservation and success-only exact executable cleanup before the next grouped native run. Full composed rerun is justified by the new abort child identities and changed shared lifecycle oracle; failed outputs remain.

Current native full composition passes in 170.649 seconds: `evidence/P13/release-composition-runs/20261029T164706.998205Z/report.json`. Four compiled-process lifetimes cover late-web refusal (35.007seconds), SIGTERM at the actual map-readiness barrier (33.693seconds), normal serving/drain and exact same-config restart (28.933/28.980second shutdowns). All 12 G4 physical files are independently exclusive-locked only after exact child reap; every hash and durable publication stays identical. Current source closure includes both compiled commands; all322inputs match. Actual graph/profile certificate, tile/assets, restored native search and postal adapters warm; product context/capability/search/geometry reads pass after both starts. The web fixture is intentionally minimal static HTML; no new rendered journey is claimed. Seven pre-existing containers preserved; all 4 owned containers, network and socket volume removed; three successful hash-verified executables retired after full input validation. Three isolated cleanup cases preserve failed/changed builds. Current 14-gate sharedCI follows; full retained/multi-engine/reference/reserve/collector/P13-T026 gates remain open.

All14sharedCIgates pass at `evidence/P03/ci-runs/20261029T165056.870372Z/report.json` in110.418seconds; all591CIinputs are exact-current. Final preservation uses the prior successful full integrity checkpoint plus exact before-edit snapshots to update only changed logical source/canonical-parent edges. One full final execution SHA/stability validation remains mandatory; an additional identical prospective full hash walk would duplicate that work (~470seconds). No unique input hash/assertion/status/original/acceptance gate is dropped.

Final integrity passes at `evidence/P13/managed-composed-host/20261029T163959.306952Z/final-checks/report.json`: plan/coverage,16contract tests, doctor/repository/whitespace and the full execution SHA/stability audit (145.561seconds). Narrow exact preservation scanned415canonical proofs and updated171changed logical-source/parent closures in4.246seconds before the full audit. All75package/354recordedscenario statuses and both original documents are exact. Current native322/CI591input closures remain exact after closure; current8810liveness is recorded separately, without a new product claim. Next-source topology constraints are `evidence/P13/managed-composed-host/20261029T163959.306952Z/next-extension-preflight.json`; fixed sealed /data/tiles/port8002 cannot simply be duplicated for retained engines. Full collector/reference/reserve/source/deployed/Java gates and351/507counts remain unchanged.


## Retained managed runtime isolation preflight — 29 October 2026

Read owning OG07 plan/checklist/validation/current implementation, exact P13-W03 dependencies, current handoff/topology preflight, OG01 observed lessons, automation and telemetry. Applicable CP-001/002/006/007/017/018/023/028/033/036/041. Assertion-to-existing coverage and bounded run selection are frozen at `evidence/P13/managed-retained-host/20261029T170326.823641Z/preflight.json`. Add explicit v2 runtime-file pins and allow only graph-path/listener/IPC relocation of the sealed recipe; retain v1 refusals and original graph hashes. Retained entries share the physical lease store, have distinct bounded ports and independently bind release identities. Concurrent host drain must retain the existing 40 second bound. Separate native G1/G2 process-isolation selection is justified because existing external-engine pool and single-child tests cannot observe this ownership topology. No source import/build, external provider adoption, analysis management, deletion, Java or original scenario promotion.

First focused compile rejected an int passed to the uint16 listener contract; no product test executed at that failed compile. Corrected bounded conversion; releasestartup race passes, and unchanged nativelease/releasepool races also passed separately. First distinct G1/G2 native proof passes at `evidence/P13/managed-retained-engine-host/20261029T170741.035775Z/report.json`: 19 physical files, independent source routes, old-only drain 28.108s, simultaneous drain 28.091s, same-runtime restart and immutable bytes. Later review found the v2 primary would otherwise be skipped after selecting a retained active bundle; add explicit primary warming and refuse a shadowing retained primary key. Expanded the existing compiled composition to two children, unpublished-candidate refusal, durable publication switch, old/current graph reads and reconstruction from the same config. Expected ~180s, same fixture budgets and prior assertions; no browser replay. Earlier G1/G2 proof remains at its exact original input hashes until final current refresh.

Compiled current two-engine composition passes: `evidence/P13/release-composition-runs/20261029T171117.499006Z/report.json` in192.664seconds (native165.122s). Real DB/map/assets/search/postal providers warm before the two-child late-web abort; signal cancellation at the tile barrier reaps the first child. A prewarmed candidate refuses before publication; durable switch permits both exact prior/current URLs, and the same configuration reconstructs both engines after restart through the explicit primary identity. Both15file physical/executable/runtime closures and unchanged post-operation publication are independently checked after all lifetimes. Normal concurrent drains28.126/28.128s; exact all-thread child inventory/reap and endpoint absence pass. Seven pre-existing containers preserved; owned fixture resources and three verified successful executables cleaned. Minimal static HTML remains native integration only. No source/admission/original scenario or deletion acceptance is promoted.

Final exact-current distinct G1/G2 native refresh passes in60.353s at `evidence/P13/managed-retained-engine-host/20261029T171449.172513Z/report.json`:19physical files, isolated28.074s/parallel28.107sdrain and no automatic retries. Current v1 regression passes in31.499s at `evidence/P13/managed-engine-host/20261029T171549.693758Z/report.json`, retaining8graph files and28.101snormal drain, cancellation refusal/reap retry and dead-child denial. Both owned containers and verified executables removed. Current composed324/distinct296/v1 288source inputs match; all7pre-existing containers remain. Shared14gateCI and final integrity follow.

All14current sharedCIgates pass at `evidence/P03/ci-runs/20261029T171639.299496Z/report.json` (112.787scommand time). Exact-current input/artifact binding is retained in `evidence/P13/managed-retained-host/20261029T170326.823641Z/current-proof-binding.json`. The idle cleanup audit initially refused process inventory inside the sandbox and deleted nothing; retain that refusal separately from the process-authorized read-only retry. No indiscriminate warm-cache removal is requested. Final closure preserves only changed historical source/parent edges from exact before-edit snapshots before one mandatory complete execution SHA/stability audit.

Final plan/coverage/contracts/doctor/repository/whitespace and complete execution SHA/stability validation pass at `evidence/P13/managed-retained-host/20261029T170326.823641Z/final-checks/report.json`; full execution audit147.151s,129,972unique file versions/690,589hash requests. All75package/354recorded scenario statuses and both original documents are preserved. The415canonical proofs needed no further old-edge moves because earlier continuations already bound their source snapshots; first compile command/diagnostics remain with an explicit missing transient full-source-snapshot limitation. The separate idle process-authorized read-only audit passes in85.760s; no Docker proposals and no deletion; retain warm caches and optional dependency proposals. Current free-space observation50,827,128,832bytes. Final checkpoint `evidence/P13/managed-retained-host/20261029T170326.823641Z/HANDOFF.md`; counts351/507,12/168delivery complete and156unfinished remain unchanged. No physical collector/deletion, new original scenario, Java, national import/build, whole-unit lesson or production claim.

The final supporting-receipt helper initially refused a relative cleanup path against the absolute workspace; the refusal is retained in `evidence/P13/managed-retained-host/20261029T170326.823641Z/receipt-helper-first-failure.json`. Resolve that receipt against the workspace and independently verify all7supporting hashes. This metadata repair changes no product code or executed test scope; CP-006 records the prevention rule.


## Acceptance-status reconciliation —29October2026

User asked why scoped acceptance stays351/507. Reviewed the original P13-T026 procedure and current owner/checklist/ledger/native summary. CP-006/007/018/037 apply. The latest checkpoint pointer had been updated without reconciling the existing P13-T026 row and an older unchecked prerequisite: they still listed composed managed startup and retained engines as unfinished. Correct the row/component record and checklist from the verified tiny-native evidence; retain the old ledger/checklist bytes and historical queue. Current remaining projection: `evidence/acceptance/maps93/acceptance-status-review/20261029T173037.030381Z/remaining-92-actions.json`. P13-T026 still lacks the original combined dry-run/actual collector cutoff/rollback procedure, complete references and effective capacity; keep its status partial and every acceptance count unchanged. This is metadata reconciliation: no new product tests/assertions or runtime rerun is justified. Receipt: `evidence/acceptance/maps93/acceptance-status-review/20261029T173037.030381Z/report.json`. Future batches should name original acceptance rows and their closure conditions, with completed components and actual blockers shown separately.


## User-required acceptance batch correction —29October2026

The user instructed fixing batching that ended at prerequisite engineering checkpoints. Read the owning OG07 plan/checklist/validation/original P13-T026 and latest source/progress receipts, shared pitfalls and automation; CP-006/007/018/037 apply. Coverage/runtime review is retained at `evidence/planning/acceptance-batching/20261029T173816.474225Z/preflight.json`. Persist original-procedure delivery rules in root AGENTS.md and automation, add a read-only acceptance preflight/finish guard reusing the existing canonical manifest auditor, and wire delivery intent into the existing Maps93 runner. The runner now requires an explicit affected suite selection or a justified full campaign, preserving existing frozen93row engineering scope and all owner-suite boundaries. Nine distinct foundation cases cover lost criteria/dependencies, false CI/component completion, inconsistent counts, missing/corrupt evidence, actual manifest completion, blocked/unfinished state and explicit runner scope. No product/native/browser behavior or acceptance definition is changed.

`execution/CURRENT-BATCH.json` keeps the complete P13-T026 procedure active: physical/source/shared/saved/session/in-flight references, effective host/container capacity, policy-bound collector, and the combined original dry-run/actual cutoff/rollback/data-protection/capacity procedure. It binds the exact original procedure and dependency edges to the frozen delivery ledger. Green component gates cannot finish it. No original count/status is promoted by this workflow fix. Verification is the targeted/new and complete lightweight foundation suite, current preflight, expected exit2 on unfinished completion, affected canonical evidence closure and plan/contracts/repository checks; no unchanged heavy suite is rerun.


## P13-T026 full-procedure collector batch —30October2026

The active batch remains the complete original retention/GC procedure. Read owners/dependencies/prerequisite lessons/shared pitfalls/automation and current physical/ref/retirement source. CP-001/002/006/007/017/018/023/024/033/036/037/041 apply. Exact source/coverage/risk/runtime preflight: `evidence/P13/physical-collector/20261029T211824.486562Z/preflight.json`. Durable publication-lock checkpoints alone cannot make deletion atomic with connection loss: reserve permanent retirement in the database before physical effects, refuse re-publication and future references to the retired native graph, and keep physical fences through deletion/retry. Add a forward schema migration; retain prior migrations/bytes. Implement all remaining reference, effective-capacity and policy-bound collector pieces before one shared native/CI verification. Tiny owned copies only; no current map/source/Java/deployment activation or deletion authority is inferred.

Grouped physical-collector implementation adds forward migration30: immutable native set/graph retirement, publication/readmission/new-saved-reference denial, and a one-connection operator projection of all release/saved/native identities before durable commit. Physical effects follow committed retirement under whole-selection durable file fences; no new source/runtime activates. Owned catalog verifies actual sealed graph IDs, complete graph file lists and runtime graph-directory ownership, retains generic/source objects, and rejects unknown root content/links/mounts. Capacity uses the explicit minimum of fresh host/container/filesystem observations. An optional recent as-of decision can only be at/before database time (at most5minutes old), conservatively delaying eligibility for exact cutoff tests; ordinary public retention time is unchanged. Focused race/compile checks pass during grouping; no acceptance pass yet.

The next existing release-native selection is `python3 scripts/releases/probe.py --native-collector`: original18release inventories/restart plus one distinct complete collector procedure. It uses the already verified immutable G1/G1p/G2/G4 native inputs (~90KB total graph-content bytes) and an additional512MiB/1CPU/128PID/32MiBtmpfs client after the original client finishes. No native build/import or country cap changes. It covers actual three foreground readers, four physical graph copies, exact cutoff -1ns/equality/+1ns via conservative as-of, saved/shared/session retention, capacity refusal, durable denial, actual deletion and rollback/recovery. All labels, owned client cleanup, original hashes and failed receipts remain. This material scope is required by the original procedure and introduced durable-retirement boundary; shared CI remains once after source changes settle.

First grouped native `evidence/P13/releases-native/20261029T214556.858480Z/report.json` retains all original18required inventories/admitted lookup passing, then the new actual physical collector reaches cutoff/busy/session/capacity/deletion boundaries and refuses the rollback stage. The fixture reused a fixed as-of earlier than the new rollback publication, so the journal correctly rejected its future event relative to that decision. Correct the rollback fixture to current DB time and add a distinct finite decision_clock_invalid refusal; save observation receipts incrementally. Seven pre-existing containers are independently preserved; owned clients/stack cleaned, failed executables/logs retained. CP-001/023/036 apply. Full original procedure remains unfinished until the grouped retry completes.

The first complete collector retry `evidence/P13/releases-native/20261029T214945.665528Z/report.json` passed the full physical procedure (four real pinned graph copies, nine files/21,516bytes collected, exact cutoff, saved/shared/session/capacity/rollback and persistent physical recovery). Subsequent grouped guards bind reviewed policy bytes and the configured lease namespace, reject reassigned active paths/unknown files/domain roles, preserve all manifest/artifact/user projections and add actual database/process retirement restart. Focused four-package race passes at `evidence/P13/physical-collector/20261029T211824.486562Z/focused-race.json`.

The current-source physical procedure passes in66.46seconds at `evidence/P13/releases-native/20261029T220537.182791Z/report.json`, but the newly extended recovery client refuses its final evidence write because `/proof` was not mounted. All recovery assertions before that write passed; the report remains failed. Mount the same owned evidence directory in the restarted client. No Go/SQL product change is needed. `restart-receipt-failure-review.json` records why the already cleaned disposable DB must be recreated for a real restart retry; preserve every prior pass/failure and caps. CP-006/018/023/033 apply.

Final source-pinned native physical procedure/restart passes at `evidence/P13/releases-native/20261029T220954.500131Z/report.json`: all18mandatory release inventories plus existing admitted lookup, four real tiny graphs, nine expired files/21,509bytes deleted, exact cutoff/rollback/data-preservation/capacity and both actual database/process recovery cases. New migration30 native database gate passes all six cases at `evidence/P03/database-runs/20261029T221325.889467Z/report.json`; its two successful scratch executables are removed with a separate receipt.

Compiled-host first selection `evidence/P13/release-composition-runs/20261029T221442.160121Z/report.json` refuses in existing race fixture prerequisites before native services launch:10/20ms Warm budgets expired. Preserve it and both old test sources. Warm with the ordinary fixture budget, then target a250ms public operation; explicitly observe real DeadlineExceeded before blocked close/late-output assertions, and let operator drain run300ms while retaining the40s cap and all five guard faults/retries. Five focused repetitions pass12.299s. Product Go/timeouts are unchanged. Native integration executable recompiles byte-identically to the one that passed collection, so dependency-test-only changes do not replay the physical suite; exact before hashes/snapshots and `native-current-binary-binding.json` retain the broader source inventory honestly. Current compiled-host retry and one sharedCI are required. CP-001/006/018/023 apply.

Current compiled managed composition passes at `evidence/P13/release-composition-runs/20261029T221725.417454Z/report.json` in231.763seconds (native177.871s): full tiny DB/map/search/postal host, both runtime-pinned engines, abort/cancellation, durable switch, prior/current reads and same-config restart, exact child reap/physical locks. All7pre-existing containers are preserved; three verified successful compiled scratch files and owned fixtures are removed. The increase from the193s estimate includes current compile/setup and measured native completion; no browser/input/deadline/assertion reduction or automatic retry. All14sharedCIgates run once after this grouped source/test correction, then canonical P13-T026review/ledger and one final complete SHA/stability audit.

All14sharedCIgates pass at `evidence/P03/ci-runs/20261029T222200.692376Z/report.json`. Full original P13-T026was reviewed precondition/step/assertion by assertion against669current-or-exact-snapshotted inputs and985retained artifacts, then the existing scenario recorder passed both read-only and apply checks (1,657unique files). Canonical receipt: `evidence/P13/scenarios/P13-T026/manifest.json`. This adds exactly one scoped original procedure:352/507activecore passed,13/168deliverycomplete,155unfinished=91Maps+61deferredJava+3parkedlanguage. Parent work packages/unit, deployed/country/external/analysis/source/privateJava/production gates remain unfinished. The full acceptance batch stays anchored to its original immutable definition and frozen baseline; complete status is allowed only because all original criteria have verified canonical evidence. One grouped final history/metadata SHA/stability audit follows; no whole-unit lessons are created.

Final closeout passes at `evidence/P13/physical-collector/20261029T211824.486562Z/final-checks/report.json`: acceptance finish guard, plan/contracts/doctor/repository/whitespace and full execution SHA/stability audit227.120s,694,047hashrequests/131,423unique versions. Exact historical preservation scans416canonical proofs, moves204source/parent closures and preserves all original outcomes; only P13-T026status is added. Final metadata does not change the validated work/scenario/human-responsibility projection or any canonical manifest/referenced source. Regenerate coverage after the final STATE metadata hash and recheck plan once; do not repeat the unchanged full audit. Seven pre-existing containers remain,8810returnsHTTP200and48.74GBfilesystem space is available. Successful owned native/database/composed scratch is removed, failed evidence retained, no broad cleanup warranted. `next-batch-candidates.json` pools17original implementation/procedure/browser rows for actual dependency/precondition review; it is not a readiness or acceptance claim.


## P13-T023 complete-procedure delivery — 30 October 2026 (in progress)

Selected the exact original unsafe-downgrade procedure after reviewing all16 candidates and90Maps obligations. P06-T018 needs stable administrative IDs/geometry and full filter composition; private overlays need deferred original Java/session integration; time-dependent routing lacks its engine fixture. P13-W05 exact dependencies remain P13-W01/P03-W04; read their current owner records and OG01 completion lessons. Existing two-process SQL rehearsal and migrator checksum/future-history denial do not establish actual serving-startup safety.

Applicable CP-001/002/005/006/007/009/013/015/018/023/033/037. Full original criteria and assertion mapping: `execution/CURRENT-BATCH.json`; coverage/reuse/risk/runtime decision: `/Users/parthureddy/Documents/MapsService.nosync/evidence/P13/schema-downgrade/20261030T020808.175839Z/preflight.json`. Extend existing database native foundation and domain rollback/restart fixtures; a distinct compiled application experiment is required because fixture consumers cannot demonstrate the actual startup boundary. One derived confined candidate renames the real publication revision column and updates actual application SQL; it is an incompatible test application, not a historical release. Retain original sources/migrations and all candidate source snapshots.

Implement a read-only exact embedded catalogue check, a least-privilege migration-identity view and normal configured serving-startup check before publication/native effects. Unknown/pending/checksum-changed schemas refuse; no auto-migration or inferred compatibility ranges. CLI `maps-db schema-check` is independently available. Operators must drain before incompatible DDL; this does not implement rolling migrations or retroactively protect previously built unguarded binaries.

Run affected native schema identity/privilege/cancellation, compiled baseline/candidate application and operator checks, actual domain state and DB/process restart, required configured native startup smoke and one14gateCI after grouped changes. No UI change/browser expansion is needed for this server-startup boundary. Heavy verification remains serial; preflight estimates1–3minutes for upgrade/native work, about2minutes for configured startup and2minutes forCI; historical audit is separate. Source/Java/deployed/large-backfill/full W05/whole-unit/production gates remain open until their own procedures pass.


### P13-T023 verified complete declared procedure

Canonical `evidence/P13/P13-T023/manifest.json` and
`evidence/P13/schema-downgrade/20261030T020808.175839Z/unsafe-downgrade-report.json`
retain every original criterion, actual command, input/artifact hash and review.
Seven current native foundation groups pass at
`evidence/P13/upgrade-native/20261030T021426.005899Z/report.json`; candidate actual
domain stores preserve56user tables, grants/revocations, history, selected paths,
receipts/outbox and publication/ledger through baseline refusal and real DB restart.
The baseline direct-reader negative control confirms the candidate schema cannot
be interpreted. Compatible candidate compiled application/operator checks pass.

Full native restoration and the rendered Chromium journey pass at
`evidence/P13/release-composition-runs/20261030T022708.001083Z/report.json`
in47.119s, with one12.590s browser cell and zero retries/skips/failures. Actual
compatible process restart serves graph, tiles, search and postal under the same
pin; normalized complete spatial/routing/platform state hashes are unchanged.
The schema-specific fixture branches after initial native startup rather than
replaying unrelated retained-release expiry/switch drills; ordinary default
assertions are intact. All14sharedCIgates pass in77.278s at
`evidence/P03/ci-runs/20261030T022848.274839Z/report.json`.

First failures are preserved in preflight: wrong missing-descriptor cause oracle,
retired supervisor reference, earlier unrelated graph-stage refusal of unconfirmed
cause, isolated compile errors, sandboxed Chromium launch, and stale friendly
message/error-envelope expectations. The final browser retains exact friendly
messages plus independent503/top-level-code/no-store assertions. No product
error contract or case timeout was relaxed.

The normal composition now cleans its3verified successful executables. Current
upgrade cleanup removes559verified owned files (8executables and551copied source
files), retaining inert candidate/source evidence and all failed attempts.
`evidence/P13/upgrade-cleanup/20261030T022848.090277Z/report.json` records
156,997,326logical bytes retired; current13method cleanup tests include distinct
source-inventory refusal and two-stage retained-candidate disposal. Native
fixtures are removed and all7pre-existing containers are preserved. No broad
cleanup, live8810restart, national retry, Java change or production activation
was performed.

P13-T023 adds one original scenario:354/507scoped active-core passes;15/168delivery
complete;153unfinished=89Maps+61deferredJava+3parkedlanguage. W05/OG07 remain
unfinished: exact startup identity checks do not establish compatible rolling
ranges, distributed consumer drain or actual active-user expansion/large backfill.
Continue exact P13-T014/T020/T021 readiness and implementation review using the
complete original criteria, without inventing source/global production blockers
for local independent variants. No whole-unit lessons file is due.

Final metadata-only guard caught stale coverage after completion-reference/timestamp bookkeeping. The original failure and correction are retained at `evidence/P13/schema-downgrade/20261030T020808.175839Z/metadata-order-first-failure.json`; CP-007 now explicitly requires coverage generation after the final state write. Original status/count/canonical SHA results remain unchanged; regenerate/revalidate only the affected derived index.

## P13-T021 active-user backfill delivery — 30 October 2026 (in progress)

Read the owner plan/checklist/validation, current P13-W01/P03-W04 evidence and source, OG01 completion lessons, shared automation and CP-001/002/005/006/007/009/013/015/018/023/024/033/037. The complete original procedure and exact dependencies are frozen in execution/CURRENT-BATCH.json. Coverage/reuse/workload/runtime preflight: `evidence/P13/active-backfill/20261030T024926.829231Z/preflight.json`. Existing five-row SQL consumers remain unchanged; the separate native test is justified by actual area-schema scale, independent full-row checks and concurrent writes through the real area Repository. Reuse existing isolated compose/roles/bootstrap, domain rollback and restart helpers. No browser behavior changes or rendered journey is part of this database recovery procedure.

Adopted local fixture: tiny eight-row seed first, then 65,536 area heads and immutable revision rows; real principal/grant/revoke and editor operations; integration-only additive revision representation/index/insert-update trigger. The 256-row worker commits its UUID checkpoint with data; lock/statement budgets are 250ms/1s. Actual kill occurs after one committed batch and during a second transaction; fresh worker resumes, independently verifies every derived value against authority revision, and no-effect replay preserves original revision/ACL hashes. Read-lock refusal must leave expansion absent and actual store reads usable. A row-held worker refusal must keep its checkpoint and allow independent editing. These budgets/workload establish local recovery semantics, not deployed capacity or old/new product overlap.

Command: `python3 scripts/dbupgrade/probe.py --active-backfill`. Required seven foundation groups, distinct active-user backfill groups, real domain rollback and database/process restart share one owned fixture. Expected native runtime1–3minutes; one shared14gateCI follows grouped source changes, then historical hash integrity and original acceptance review. Heavy suites remain serial. Successful owned outputs are retired by existing receipt-bound cleanup; failed evidence and all original uploads/providers are retained. P13-T014/T020, Java, source, distributed/large deployment/whole-unit/production gates stay open. No staging requirement is invented for P13-T021, whose original text specifies none.


### P13-T021 verified closure — 30 October 2026

The complete original procedure passes: `evidence/P13/P13-T021/manifest.json`;
criterion-by-criterion review: `evidence/P13/active-backfill/20261030T024926.829231Z/reviews/P13-T021.json`.
Native proof: `evidence/P13/upgrade-native/20261030T025056.384381Z/report.json`.
The distinct active-user backfill takes 46.37 seconds on 65,537 initial rows
(including the real draft), with 257 committed batches and 56,295,424 bytes in
the area tables. A killed worker's second batch and cursor both roll back; a
fresh process completes the remaining 65,281 rows. Actual area archive takes
3 ms while another batch holds rows. PostgreSQL per-lock timeout is 250 ms;
complete expansion/backfill refusals take 255/479 ms within the separately
adopted 2-second observation bound. The 1-second statement limit is retained.
Every new value matches independently joined authority revision, original
immutable revisions and ACL hashes remain exact, replay adds no user effect,
future inserts/edits retain the new value and current revoked reads stay denied.
Real DB/process restart repeats full value/checkpoint checks; actual-domain
release rollback/restart preserves every one of the 56 user-table hashes.

All seven foundation groups and three new backfill groups pass, as does one
shared 14-gate CI in 87.885 seconds:
`evidence/P03/ci-runs/20261030T025241.504495Z/report.json`.
The shared CI input closure now hashes every internal SQL embed, including
integration-only fixture SQL outside database/sql. Compilation, module/vet,
ordinary race, model, web/HTTP/contract and source guards remain intact. No
browser flow changed or was repeated. No native failure/retry was necessary;
the completed previous batch's initial preflight refusal is recorded in the new
preflight before replacement. Existing receipt-bound cleanup removed exactly
three successful executables (53,330,590 bytes); its owned database/container
fixtures were removed, and all seven pre-existing containers remain.

Only P13-T021 changes original acceptance: +1 to 355/507 scoped passes,
16/168 delivery complete, 152 unfinished = 88 Maps + 61 deferred Java + 3 parked
language variants. P13-W05 and OG07 remain unfinished. Installed migration files,
normal application behavior, active providers and original sources are unchanged.
The additive schema/worker is an integration-only recovery contract, with fixed
native principals and scale seeding; it proves no historical product version,
Java identity, UI journey, deployed rated capacity, source or production gate.

After the user's batching question, prepared a connected 18-item next-batch plan
across exact P13-T014/T020/T022, with the complete originals and dependency graph:
`evidence/P13/active-backfill/20261030T024926.829231Z/next-batch-18-items.json`.
It groups application ranges, live consumers/drain, active-user expansion,
actual client/API matrix and compatible application rollback before shared gates.
These are planning items, not 18 new passes. Start the next continuation with
exact current preflight, preserve genuine blockers and keep heavy suites serial.

## Connected 18-item application/schema batch — 30 October 2026 (in progress)

The user resumed after limits reset. P13-T021 final integrity passed at `evidence/P13/active-backfill/20261030T024926.829231Z/final-checks/report.json` before new implementation. The prepared18item plan is now active across exact original P13-T014/T020/T022. The current delivery contract freezes every original precondition/step/assertion and dependency in execution/CURRENT-BATCH.json; one work-item ledger is `evidence/P13/rolling-applications/20261030T031737.016596Z/work-items.json`. Current preflight, coverage mapping, serial resource/run estimates and source baselines are beside it.

Re-read common pitfalls, OG07 owning plan/checklist/validation/current implementation and source, P03-W04 foundation source/evidence, actual area/metadata/saved-route HTTP handlers and public release manager/client, P13 exact dependencies, OG01 completed lessons, identity reuse/scope amendments and human-responsibility distinctions. CP-001/002/005/006/007/009/013/015/017/018/023/024/033/037 apply. A global staging/India/Java gate is not invented for these local version/recovery procedures; real deployment, Java sign-in/private user journeys, source admission and the whole W02/W06 drill retain their separate gates.

Related implementation: compiled schema_window.json defaults conservatively to the exact installed catalogue. Reviewed future identities permit only bounded, checksum-pinned additive overlap. Every actual configured spatial pool connection acquires its own shared session consumer lock before checking schema; loss aborts that connection's SQL and every reconnect rechecks. The operator migration transaction serializes on the existing migration lock, then tries exclusive locks for incompatible consumer levels before contract SQL. A connection heartbeat/TTL cannot represent another connection's in-flight work. Existing unguarded binaries or operator DDL outside this runner are not retroactively protected. Runtime and operator failures emit finite stage/cause/run/elapsed diagnostics without SQL/DSNs/private payloads. No installed migration changes.

The confined fixture compiles baseline, expanded and contracted actual domain application artifacts with schema31/32/33windows; actual area-store SQL changes for new representation reads/writes, then contract. Actual original/after-update areas, metadata, saved routes, grant/revoke and immutable histories use existing stores/HTTP adapters under fixed trusted native principals. Public typed prior/current ReleaseClient builds use real Go coordinator HTTP through an owned byte bridge; synthetic dimensional backend responses isolate field/unit/error semantics, not native geography. Clients pin old releases through data activation and new contexts select current. Existing native engine/source validation retains its original scope. A current client now preserves409/426upgrade classification during context creation; the existing Node suite adds that distinct regression. No client path/response/token/ACL contract is relaxed.

Extend the existing upgrade runner/cleanup mechanism, reusing capped PostGIS/roles/bootstrap, actual domain rollback and current-prerequisite helpers. Distinct native actual-connection fence covers two independent SQL connections, exact backend termination, exclusive-contract startup refusal, cancellation and restoration. Actual-app procedure isolates live-consumer and incomplete-backfill refusals, exercises old/new HTTP writes during bounded four-row actual-user backfill, rolls app/data back with full user-table hashes, then drains/kills exact incompatible app processes, contracts and verifies compatible current serving/restart plus old refusal. The earlier65kactual-user backfill kill/checkpoint/lock procedure remains separate; it is not relabeled as an application matrix.

Preflight selects affected unit/model checks during edits; one owned actual-app/native/TypeScript matrix and restart;14sharedCIgates after grouped fixes; current configured-native startup smoke for the changed pool boundary; final historical preservation/acceptance/batch checks. Expected native3–6minutes, CI~2minutes, historical/execution~6minutes. Heavy concurrency1. New internal JSON embed hashes join the existing full Go/SQL CI input closure. New cleanup safety case checks all three source trees before removing any outputs; existing13safety cases remain. First compile/helper-scope and actual fixture oracle/URL errors are retained with exact failed source/run evidence in the preflight; they close no original procedure and are not product permission failures.


### Connected18item verified closure — 30 October 2026

Complete original procedures P13-T014/T020/T022 pass in the stated local scope;
reviews/canonical receipts are linked by
`evidence/P13/rolling-applications/20261030T031737.016596Z/completion-summary.json`.
All18work items have evidence in the delivery ledger beside that summary. Final
native application proof: `evidence/P13/upgrade-native/20261030T034040.700510Z/report.json`.
It compiles actual baseline/expanded/contracted applications with31/32/33schema
windows and changed real area-store SQL. Candidate/current public contracts1/2
are admitted only in copied derived builds; current product defaults remain1.
Actual TypeScript prior/current clients pass5supportedAPIcells and3unsupported
variants over real native HTTP bytes. Their independent field/unit/null/false,
strict version/header/URL and immutable release-pin checks all pass. A separate
retained-request review verifies omit/no-store/no-redirect for every actualv1/v2
SDK request, including the unsupported priorAPI2request.

Actual old and new services read/write during3boundedcheckpointbatches; independent
current-head/authority revision joins show no lost writes. Exact valid stale412
and denied404commands preserve full user-table hashes. Live old connections block
contract; after exact old process SIGKILL/reap, expanded connections still block;
normal expanded service drain permits contract only after full backfill. An
isolated drained-but-incomplete backfill refuses with unchanged schema/history.
Actual consumer native tests additionally prove two independent connections,
exact backend loss, exclusive-fence startup denial, cancelled startup, restored
reconnect and previous-hook execution only after its actual shared lease exists.
After incompatible contract, unsupported app processes refuse before listeners;
compatible current reads/edits and real DB/process restart pass. New candidate
areas/metadata/savedroutes/grants/history survive compatible application/data
rollback and every one of56actual user-table hashes remains exact.

Current normal configured product/native/browser proof:
`evidence/P13/release-composition-runs/20261030T034136.779038Z/report.json`,
75.49seconds including one12.675secondChromiumroot journey, actual native map,
search, route, source/postal, style/Retry and revocation with no public credential
ingress. The current screenshot was inspected: synthetic map/labels/boundaries,
ready status, controls and explicit synthetic attribution remain visible.
One final14gateCI passes in79.614seconds:
`evidence/P03/ci-runs/20261030T034314.944221Z/report.json`.
All14cleanup safety methods pass; actual successful upgrade retirement verifies
1686files (9executables and1677copied tree files), plus3current native fixture
executables. Owned services are cleaned and all7preexistingcontainers preserved.
Failed outputs, sources, original uploads and active8810providers remain.

Retained first native attempts:032716expectedthe original area's`future`key
rather than its actual`new_field`;032831omittedmetadata`records/`URLsegment;
032920passedan emptyBufferbody to Node Response for204. Fixes only correct fixture
oracles/transport. Successful033030and033445checkpoints remain separate. A source
review moved priorAfterConnecthooks after schema protection and added a real
pg_locks hook-order assertion. A final original-criteria review expanded the
initialprotocol1-onlymatrix to actualcandidateprotocol2and strengthened valid
stale/denied effects before acceptance. Earlierpasses are not relabeled current.
All commands/hashes/failures and runtime/reuse decisions are in the preflight.

Only these3originalstatuses advance:358/507scopedpasses,19/168deliverycomplete,
149unfinished=85Maps+61deferredJava+3parkedlanguagevariants. Installed migrations,
original documents and active product/provider state stay unchanged. Derived
builds are not historical shipped releases; public dimensional fixtures are not
native geographic/protocol2/source/deployed admission. Fixed Go private-domain
HTTP is not Java authentication or a rendered private user journey. P13-W05,
full W02/W06/deployed/source/Java/whole-unit/production gates remain open. No unit
completion lessons are due. Next select another dependency-ready connected group
from the exact85remaining projection, sharing its gates across related items.

Final historical preservation: `evidence/P13/regional-history/20261030T035149.526466Z/report.json`; 422canonicalproofs/368affectedrecords, 315.897seconds. First audit034756refused an omitted prior cleanup-test snapshot before any metadata apply. Exact old13methodsource was reconstructed only after SHA256matched the existing canonical P13-T023input, then retained in the baseline; recovery receipt is beside the handoff. The corrected audit changes no historical commands/statuses. CP-006 now explicitly includes changed tests/helpers/runner files in pre-edit baselines. Current native/browser/CI was not rerun for this metadata-only recovery. Final plan/count/batch/hash results: `evidence/P13/rolling-applications/20261030T031737.016596Z/final-checks/report.json`.


## Original 18 acceptance reconciliation — 30 October 2026

Shared current object/outage/index-recovery proof passes; original procedures are owned by OG15/OG30. Exact current Linux arm64 rolling application fixture binary equals the previously executed proof, retaining its 56-table acknowledged user-state and actual restart assertions. Existing retention/journal-clock proof is reused only by exact unchanged compiled product identity; the new corrupt-object drill runs after the original retention drill by default. No P13 whole-unit or production gate is promoted.

Commands, independent criteria reviews, input/artifact hashes and all first failures: `evidence/acceptance/next18/20261030T040914.109098Z/current-acceptance-summary.json`. Current search report `evidence/P11/quality-runs/20261030T042559.381846Z/report.json`; current composed object/outage/candidate proof `evidence/P13/release-composition-runs/20261030T052731.379584Z/report.json`; actual candidate report `evidence/P11/active-index-recovery/20261030T052928.805582Z/report.json`; actual rolling proof `evidence/P13/upgrade-native/20261030T051415.199313Z/report.json`; current shared CI `evidence/P03/ci-runs/20261030T053030.495824Z/report.json` passes 14/14. Canonical receipts snapshot mutable Markdown before these notes; historical input closures are rebound to exact old bytes. CP-001/002/005/006/007/009/018/020/023/033/037 apply. Heavy suites remained serial; existing fixtures/helpers/case inventories were extended or reused. The initial host-pressure interruption and later failures remain retained separately from successful retries. Subsequent current bounded runs passed without changing product limits; no host action is outstanding. Batch counts: +5 originals, 363/507 scoped, 24/168 delivered, 13 of this original 18 remain. No whole-unit completion or completion-only lessons file is due.

## Nine original Maps acceptance procedures — 1 November 2026

The user explicitly requires nine original procedures per delivery, superseding
the earlier flexible single-item delivery boundary. Current targets, complete
original preconditions/steps/assertions, exact dependency edges, before-ledger,
coverage gaps and runtime strategy are frozen in execution/CURRENT-BATCH.json.
Batch record: `evidence/acceptance/maps-nine/20261101T062328.772647Z/preflight.json`.
No count changes at this internal checkpoint. Original Java/source/operator/
deployment variants retain their actual gates, not blanket labels. Java is owned
by another agent; no Java source/configuration/library/service changes occur.

Read the relevant owner plan/checklist/original validation and current source,
OG01 actual completed lessons, shared automation/telemetry and applicable
CP-001/002/005/006/007/008/009/012/014/018/023/024/025/026/027/033/037/040.
Extend existing fixtures/test families; every added case covers a distinct missing
original assertion. Heavy native/browser suites stay serial. Group changes before
one current shared CI/native/browser verification cycle and one historical
preservation audit. All code/helper/test before copies are inert `.snapshot`.

The existing road native fixture now shares one new load/geometry/pool/revocation
case, one before/after actual test-only index comparison, and real scheduled
job success/failure clocks. Its standard enrichment/matching/template/authority
assertions and DB/process restart stay intact. The first attempt observes a
transient acquired pool connection during cancellation release; preserve it at
`evidence/P10/road-runs/20261101T063738.608897Z/report.json`. Wait up to1s for exact
zero acquired connections while retaining the four-connection maximum. The
complete retry `20261101T063816.671891Z/report.json` passes, including restart.
Freshness uses existing durable checkpoints rather than a duplicate scheduler.

Freshness browser preparation correctly refuses a changed external test-source
inventory. Fresh compiling the actual native roads binary yields the exact
executed SHAe78d71b3d82c0c14c6fc67dc0ce4753916e2fd97d3cab208d599e1c781472940;
only a non-owning release-pool test changed. Historical source snapshots and all
artifact checks remain intact. Restricted Chromium launch then fails before the
journey; normal macOS host launch passes one exact rendered freshness case.
These retries are separate from source/test failures and original acceptance.

Remaining internal checks cover independent client sparse/dense/style A/B
measurements and stale-context refusal; analytic DEM adjacent-pixel/void/native
zoom and actual rendered controls; real Nominatim country-code/product-polygon
disagreement with permitted endpoint selection; three real HTTP200canary faults
against native directions plus compatible rollback retaining acknowledged user
state. These do not admit actual sources, rate capacity or close whole units.

## Verified nine-procedure delivery — 1 November 2026

This owner's selected original procedures pass their complete declared local
criteria in the shared nine-procedure delivery. Canonical recording and full
criterion observations are at
`evidence/acceptance/maps-nine/20261101T062328.772647Z/reviews/`; raw/current
reports are named by `proof-registry.json`. Fresh current sharedCIpasses14gates
without retries. No component/test count is counted as an original procedure.

Final road proof `evidence/P10/road-runs/20261101T065823.041223Z/report.json`
adds actual private-document projection and25simultaneous revoke/read/write
clients, alongside24initial clients and dense4097vertex SQL work. Independent
GEOarea/cover, exact repeated MATCHoccurrences, complete metadata values/pages,
current owner/other/anonymous authority and unchanged canonical path/graph-error
oracles are frozen before the real test-only index and compared after it.
The standard road fixture and actual DB/process restart remain intact.

Country native disagreement, root/subpath endpoint journeys and all required
shared native strata pass in `evidence/P11/ui-runs/20261101T065610.245769Z/report.json`.
The first current-quality/UI source mismatch and subsequent wrong subpath test
URL remain failed, with original fixture/test bytes. Source nodes/way absent in
the older UI fixture are reused from existing authored quality fixtures, sorted
by typed entity ID, not substituted by weakening assertions or source admission.

Two exact terrain browser cases pass with all131,072adjacent pixel oracles,
void/no-partialPNG503, nativez15refusal, visible sourceprecision and rendered
terrain/hillshade/style/withdrawal recovery. The cancelled expensive per-pixel
reporting attempt and exact-label failure remain separate. Sparse/dense actual
client A/Band four-tile seam cases pass; measured wire22123bytes and decoded
76159bytes retain separate meanings. Old client proof is refused after actual
style/data changes; capacity_rated remainsfalse.

Three native-direction HTTP200faults are all vetoed; useful compatible native
rollback takes6000.461ms and preserves55actual user-table hashes/grants.
An older host hash correctly refused selective retention reuse, so the full
current native startup/retention/browser/object rollback ran. Later unrelated
road-test inventory changed: newly compiled Linux routing and composition test
executables exactly match those actually executed. Exact historical source
snapshots and both identity receipts are retained; no heavy execution is invented.

All437prior canonical closures pass with178historical path rebindings in435.456s
and607,654unique file hashes. Preserve that exact full audit and audit the nine
new canonical receipts plus changed metadata afterward; no unchanged full scan
or runtime rerun is needed. Full unit/work-package/source/operator/Java/rated/
soak/deployment/production gates stay open. No completion-only lessons file is
created. Java source/configuration/libraries/services remain untouched.


## P13-T011 independent build/serving investigation — 1 November 2026

**Original acceptance remains unfinished; delta0.** Read the owning plan/checklist/validation, exact P13-W02 dependency graph, current shared CP-001/002/005/006/007/009/018/023/033 rules, existing native engine-job quota/cancellation/disk tests and the public release-composition fixture. Prerequisite units remain incomplete and have no completion-only lessons files. The ten exact prepared inputs and retained native profile/tile/search artifacts are reused by hashes; no original source/upload is reparsed, modified or admitted.

Coverage/runtime decision: extend the existing owned compiled-host fixture with `--build-isolation`; reuse its current real Valhalla/Martin/Nominatim/PostGIS setup and user-state hash helper. A distinct helper is needed to measure simultaneous native candidate exhaustion and public open-arrival reads. Existing browser journeys and their assertions are unchanged. This native mode executes zero browsers; the first Chromium launch abort and the prepared-layout setup error are retained separately in `evidence/acceptance/build-isolation/20261101T110324.734768Z/first-failures.json`. Actual retained source is side300/269400elements, not the uninspected default224 named in the initial planning note.

Command: `python3 scripts/releasecomposition/probe.py --startup --build-isolation`. Final current parent: `evidence/P13/release-composition-runs/20261101T111252.035889Z/report.json`; child: `evidence/P13/build-isolation-runs/20261101T111349.152035Z/report.json`. Both pass. The diagnostic offers5requests/second(1native route+4PMTiles ranges), 20seconds each for baseline/healthy/exhausted/recovery, with8in-flight maximum,2sHTTPdeadline and no automatic retry. All400responses(80route/320map), canonical answer/release checks, independent straight-path coordinates and PMTilesmagic pass. Raw per-response JSONL is flushed before later assertions, preserving first-failure evidence. baseline: routep95=96.73ms,mapp95=32.83ms; healthy: routep95=104.96ms,mapp95=35.05ms; exhausted: routep95=98.75ms,mapp95=33.69ms; recovery: routep95=97.82ms,mapp95=34.12ms. The1000ms p95increase/2000ms absolute limits are explicitly local diagnostics, not adopted rated capacity.

Healthy candidate uses1CPU/768MiB, measuredpeak355328000bytes; exhausted candidate peak151838720bytes. Actual16MiBtmpfs reaches0freebytes. Native attempt1 visibly refuses ENGINE_CHECKPOINT_FAILED because the full scratch cannot persist another checkpoint. A separate explicit retry refuses at checkpoint_verify in<1s and never enters native_execution. The first native logs/full-disk measurement and failed archive remain retained; no automatic second attempt or partial candidate publication occurs. All55user-table hashes and the active release remain identical. Successful owned candidate/build scratch is removed after hashes and healthy build manifest are retained; failed outputs and unrelated/pre-existing containers remain.

Original criteria review: `evidence/acceptance/build-isolation/20261101T110324.734768Z/review-current/report.json` passes the diagnostic audit while explicitly returning acceptance_status=unfinished. Originalstep0 requires **rated** concurrent browsing/routing, and expected1 requires the **adopted** interference bound. `config/contracts/workloads.v1.json` is explicitly not_rated and has no local_fixture traffic rates. A5rps diagnostic cannot supply those missing assertions. Exact next input and prepared proposal are in the adjacent human-responsibility records and `evidence/acceptance/build-isolation/20261101T110324.734768Z/build-serving-workload.proposal.json`. This is a workload gate; a local public variant is not blanket-blocked by staging, Java or national source admission.

No original is marked passed and no canonical acceptance receipt is created. Shared14CIgates are reused only after exact complete input/artifact audit at `evidence/acceptance/build-isolation/20261101T110324.734768Z/shared-ci-reuse.json`; fresh focused race/compile/vet/build/native checks pass in the parent. One affected historical canonical proof retains exact old runner bytes and historical commands/results; unchanged proofs are identified rather than fully rerun. No Java source/config/libraries/services, active providers, national build, paid provisioning, full-unit lessons or production admission.


## Delegated production workload decision — 1 November 2026

The user delegated the best production-ready decision after the build-isolation checkpoint. Read owning plans/checklists/validation, exact original criteria, workload/target contracts, shared CP-001/002/006/007/018/023/033 prevention and retained native diagnostic evidence. Existing phase0 operand/source-stretch/capacity-claim tests and benchmark-evidence tests already cover their respective boundaries. A distinct4method policy suite covers target adoption versus rating/provisioning, preserved mixture/environment/reserves, simultaneous relative+absolute latency conditions, and absent/zero/nonfinite populations; these assertions were not in the prior suites. No existing assertions are removed.

Policy:`config/operator/production-workload.v1.json`. Use the existing small-pilot200logicaltileRPS+20mixedAPI RPS target,25sessions,4CPU/24GB/200GB; route5/postal6/search4/area-metadata3/write1/advanced1API RPS. Adopt20percent maximum build-inducedp95increase, with all existing absolutep95/p99targets/error budgets and correctness/ACL/acknowledgement invariants retained. Prefer separate build workers; any same-host job needs measured source/rollback fit,1CPU/4GiB/20GiBmax builder caps,20percent free disk and serving utilization<=70percent. These are eligibility limits, not a claim that actual national builds fit. No funded HA/provisioning is implied.

Rationale: start with the existing planned launch tier, retain endpoint costs and accounting boundaries, measure resource headroom, and avoid a one-second allowance that can overwhelm a300msrouteobjective. External primary rationale is linked inside the policy; the selected20percent threshold is engineering judgment under user delegation, not an external standard. Full representative rated/stress/soak and cold/browser/correctness/Java/source acceptance remain required. Workload-design input is nowprovided; actualcapacity remainsnot_rated. Earlier400request evidence remains a historical localdiagnostic.

Reusable validation:`python3 scripts/performance/production_policy.py --output evidence/UNIQUE/policy.json`; affected tests:`python3 -m unittest discover -s tests/contract -p test_production_policy.py -v`. Shared phase0 and benchmark-evidence regressions reuse their current test ownership. Preflight/results:`evidence/acceptance/production-workload/20261101T112634.372133Z`. No Go/TypeScript/native-runtime change requires another heavy fixture or unchanged fullCIrun; record source/artifact identity and current metadata checks. Original acceptance delta0 until actual rated criteria pass; no completed-unit lessons or production claim.

## Prescribed public-load resource-isolation acceptance — 1 November 2026

User resumed after limits reset. P01-T015was fully accepted separately; current
original targets P13-T011andP01-T017 are frozen before their implementation in
execution/CURRENT-BATCH.json. Applicable CP-001/002/005/006/007/008/009/018/023/
024/026/027/033. Existing tiny native build, quota, actual16MiBENOSPC, explicit
retry refusal,55user-table hashes and active-release invariance are retained.
Extend the existing public-host build-isolation runner to the adopted nominal
public subset:200actual immutable MVT/s+5native route/s,25logical actors,
30minute baseline,60shealthy/60sexhaustion/60srecovery.29knownMVT hashes are
checked independently; every offered response/lag/status/release/bodyhash is
retained. No PMTiles header range is counted as a logical tile. Corrected
immutable-hit latency populations use25/75ms p95/p99; route300/800ms and20percent
relative interference stay unchanged. No rendered browser or full mixed/private/
8hoursoak/country capacity or production rating is inferred.

First native load fails in readiness with64inflight/11bad of129retained responses.
Each live admission resolved21component rows as separate roundtrips. A distinct
wire-budget/freshness regression first fails0batches/21serialreads; protocol batch
passes while keeping every same live shared-lock/byte/admission check. Complete
native release/domain/roles/payload/admission/restart acceptance passes. The next
4392responses include345fixture429s: existing browser ingress caps4096total and
8minutes. Correct the explicitly selected owned load mode to500000requests/
40minutes, leaving ordinarybrowser4096/8min and all product deadlines intact.
Both failed runs remain evidence, not discarded setup.

Uncapped readiness completes6150responses with one routing429; an ordinary
calculation's final capability probe can overlap the next owner calculation.
Serialize the full ordinary operation plus its final proof with one active and
one bounded100mswaiting slot in the releasegraph adapter; native worker itself
stays1active. Independent analysis work is not serialized; its final ordinary
capability check acquires the same bounded gate. No retry is added. Queue
saturation/cancel/deadline/idempotent-release and queuedHTTPcancel/close/noextra
execution tests pass under race. Fourth readiness6150/6150correct,0refusals,
map p95=30.630msmisses strict25ms, route140.265ms. Preserve that failed result.

Replace21statement batch execution with one ordered component query via
unnestWITHORDINALITY and the same kind-sorted shared-row-lock order; no cache,
TTL, eligibility, byte/hash, synthetic or native-retirement check is omitted.
A single-query freshness/drain/error regression and all affected race tests
pass; full native release domain again passes including independent lookup/
payload/roles/recovery. Fifth prescribed native run is separate and ongoing.
Unknown causes remain unknown; observed failures are not production incidents.

Exact commands, before-byte snapshots, policies, first failures and current
native outcomes are retained at
`evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/`.
Heavy native suites remain serial; source dossier preparation is lightweight
and its raw hash/selected test ran at an idle boundary before the next load.
No Java source/configuration/library/runtime/service or protected provider is
changed; all native containers are uniquely owned and cleaned by label.

### Retained load candidates and generator correction

Single orderedSQLcandidate failed subsequentload runs and is reverted to the
correct ordered21queryprotocolbatch. Fullcandidatebytes/tests are retained in
rejected-single-query/. No exact query-planner or host causalclaim is made.
An explicit2CPUapp/database envelope retains4DBconnections,graph1CPU,builder1CPU,
1nativeoperation and1bounded100msordinarywaiter. The batch2CPUreadiness6150/6150
passes(immutabletilep95=21.977ms,route76.715ms). Its baseline subsequently fails
at77,262totalrows: Python generatorlag417.705ms createscatchupburst/31HTTP429s.
Wait snapshot shows1activeprobe/8idleClientRead and no observedlockbacklog;
CPU/memory counters remain retained. GC/scheduling/memorycause is notestablished.

Replace the trafficloop with prescribed205RPSasyncNode mixedgenerator. Reuse
existing open-arrival histogram/monotonic conventions;64pendingbound, streaming
allrawrows and numericlatencyarrays avoid retaininghundredsofthousands ofPython
dictionaries. Late/capacity/cancelled offers areexplicitunsent and neverinvent
response latency. Preserve actualHTTP200wrongbody asfailure,29tilehashes,
5routePOST/s,200actualMVT/s,25actors,credentialomission/2MiB/2s/250msbound.
Two distinct mixed-network/corruption/overload tests plus4existing generator
methods pass; tests/performance/mixed-public-load.test.mjs ownsnewassertions.
No offeredrate,deadline,quota,latencytarget or20percentbound isloosened.
FreshsharedCI14gates pass withoutretry at
`evidence/P03/ci-runs/20261101T144438.720771Z/report.json`.
The eighth serialnativeattempt uses the newgenerator; allpriorfailures remain.


### 1 November2026 continuation: preserve live admission without read commits

OriginalP13-T011 remainsunfinished. Node attempt144853 retained real429backpressure despite ontimeearlydispatch; lateroffers fail/unsent, neverexcluded. SIGINT stopped onlyexactownedparent93420; failedparent144758preservespreexistingcontainers. Resource/wait/SLRU/checkpointdiagnostics at evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/live-baseline-diagnostics. Rowlockcommitflush isinvestigated, not assertedastheonlycause. Same freshreadlocks/identity/admissionchecks nowendCurrent/Lookup/RetentionthroughacknowledgedRollback, avoidingunnecessarydurablecommit of noapplicationwrites. Mutationcommitsemanticsunchanged. ExistingnativeLookuptestextendedinsharedfixture toobserve3realrollbacks/0commits,faultacknowledgementandcapacityrecovery. Test-first150532fails;150710nativecasepasses. FollowCP-006/009/015/018/023/024/033; exactpreflight in ratedevidenceimplementation-record.json. No browser/assertion/rowlock/deadline/sourcegate relaxed. SharedCIandfulloriginalratedrunstillrequired.


### 1 November2026 — prescribed-load checkpoint and independent XC-T007

P13-T011 remainsunfinished after realbackpressure/lateoffers. ReadRollbackcandidate native150710/CI150834 passedcorrectnessbut parent151823/child152001readiness regressed(62failed,19unsent); rejectedandrevertedallfourfiles exactlytobatch/currentcommitimplementation. Parent151140 failed40sgraphstartupbeforeload. FourCPUboundNodeworkersobservedthenended; noattributionofcause. No product/request/startupdeadline orbudgetwasincreased. Failedoutput/commands/sourcebytes remainin rated-build-isolation20261101T132723.322819Z.

OriginalXC-T007 meanwhilecompletedallactualfault/readcriteria; its22candidatefilesrecoveredbyte-exact fromalreadyretained20eventJSON/source/nativeSHA witnesses afterauxiliaryrecorderfailure. Originalcontrollerstatusesstayfailed. Currentledger396/507,57/168,47Mapsremaining; source15/17plusXC007arethreeoriginalsclosedinthiscontinuation. Java untouched.

Nextboundedcandidate changesonlyread-onlyCurrent/Lookup/Retention to SETLOCALsynchronous_commit=off whilekeepingtransactioncommitack,allfresh21reads/sortedFORSHARE/native/revisiongates. No applicationwrites occurinthesemethods; all publisher/userwrite/retirementtransactionsretain theirdefaultdurability. ExtendexistingnativeLookupfixture to observeactualservermodeat3readcommits,normalpublisherbegin/commitmodeon,poolresetandreadcommitfailure/refusal/recovery. Benefitunprovenuntilfullsame205RPSbaseline/build/exhaustion/recoverypasses; revertedcandidateevidenceisnotcurrentproof. Preflight/coverage/runtime/PitfallIDs in implementation-record.json:async_read_preflight. One native/domain/restart suite, onefullCI atGOMAXPROCS2, thenoneheavyload; no browserduplicate.


### 2 November 2026 — controller CPU guard and deferred long validation

User-directed scheduling now follows amendment17: independent non-Java Maps implementation and short affected checks first, long load/stress/soak/capacity runs at final validation, Java owner integration and combined acceptance at the end. P13-T011 remains unfinished and further full retries are deferred now.

Coverage/reuse preflight and exact evidence: `evidence/acceptance/non-java-nine/20261102T072249.346252Z/`. Reused the existing BuildIsolationDiagnostics controller suite; its distinct regression executes the actual healthy/exhausted worker command and actual post-inspection guards against independently pinned CPU5, rejecting CPU3/4/6/unpinned and invalid memory/CPU quotas. First test failed because the existing guard expectedCPU3 although worker/policy/verifier selectCPU5. Changed only that guard toCPU5. Focused4tests and complete43foundationtests pass; all699other declared shared inputs remain exact-current. The two changed paths are explicitly identified, not represented as a freshfullCI. No Go/TypeScript product or Java changes.

New30second controlledHTTPcalibration of the unchanged pinned Linux generator completed6150offers/6000tile-shaped+150route-shaped responses/25actors with zeroerrors/lateoffers. It is not native Maps acceptance. The first diagnostic setup omitted the existing helper import path, then used the image default user against the current mapped-UID output directory. Preserve both failures and the retry; use the same owned UID/GID as the production fixture helper. Verified exports and owned volumes removed; no preexisting containers touched.

One fresh original attempt was justified by this new diagnostic evidence, fixed latent guard and observed empty running-container set. Readiness6150/6150passes, map/routep95=7.816/28.395ms. Baseline stops365.222s at sequence74779:362.498ms dispatchlag>250ms,74761correctanswers plus18cancelledresponses and1unsentoffer. No candidate build was reached; no actual source/Java/production acceptance follows. Raw log/response/resource populations and failed parent remain retained. Rootcauseunknown: no writerfailure/OOM; selected slow-operation logs and the later465.830mseventloop maximum do not identify DB/host/GC cause. Original rates,durations,deadlines,latency,correctness,resource and20percentinterference criteria stay unchanged.

Applicable prevention: CP-001/006/009/018/023/033. Receipt and setup/runtime failures stay distinct. Actual totals stay396/507scopedpasses,57/168deliverycomplete,47Mapsremaining,acceptancedelta0. No whole-unit completion or completion-only lessons file. Exact checkpoint: `evidence/acceptance/non-java-nine/20261102T072249.346252Z/CURRENT-RUN.json`.


## Shared regression fixture cancellation fix — 3 November 2026

The shared regression exposed a test-only deadlock: blockedInitialRegistry wrote
its notification to a full channel before observing request cancellation. The
8-second focused stack identifies the exact send; no production resource/queue
limit changed. The notification now selects on cancellation. Three targeted
race repetitions and the full releasepool race package pass, retaining every
original saturation/final-fence/cancellation assertion. First shared timeouts
and the diagnostic stack remain separate from corrected execution. Historical
proofs retain exact old fixture bytes; canonical bindings changed metadata only.
Evidence: `evidence/acceptance/pending-maps/20261103T014753.566120Z/preflight-hang.stdout`,
`preflight-fixed.stdout`, `releasepool-current.stdout`,
`historical-source-binding.json` and `shared-complete/report.json`.
Applicable CP-001/005/006/018/033/037. No rated-load acceptance or capacity claim;
long validation stays deferred and no Java identity/gateway change occurred.


## 3 November2026 — independent nine prerequisite review

Original targets: P13-T011. No original closed;405/507scoped,66/168delivery,38Maps remain. User explicitly selected Preserve the final-validation order on3November2026. No full load/stress/soak/capacity retry launched. Supplied4CPU/24GB/200GB and adopted workload remain provided and unrated; no funded budget or production-size fit invented.

Evidence: `evidence/acceptance/independent-nine/20261103T025055.538024Z/HANDOFF.md`, per-original `reviews/`, `requirement-feature-audit.json`, `publisher-recheck.json` and `user-order-decision.json`. Before-record snapshots retain exact previous bytes. CP-001/002/006/007/009/018/023/033/037 apply. Coverage review reuses existing source/native/browser/contract suites; no new test or repeated heavy fixture is justified for this record-only work. Current short checks are in `final-checks.json`. IdentityService/ApiGateway/shared-auth code/config/services, source uploads, active releases and original procedures remain unchanged. Whole-unit acceptance and completion-only lessons remain pending.


## 3 November 2026 — authorised final validation and storage continuation

Applicable CP-001/006/009/018/023/033/037. User subsequently authorised the seven independent originals, superseding the earlier long-validation deferral. First startup failure is retained. Safe native/coverage readiness diagnostics extend existing privacy/correlation checks; four affected Go race packages pass. After verified external archival, a manual original retry passed startup/readiness (6,150 operations) but baseline stopped at 139.820 seconds: one unsent generator offer was 302.937 ms late (>250 ms), cancelling 12 pending responses. No candidate build was reached. Writer failure/OOM were not observed; scheduling cause remains unproven. Original policy/assertions unchanged, preexisting resources preserved, owned fixtures cleaned, no automatic retry. Counts remain 405/507 scoped, 66/168 delivery, 38 Maps originals open. See `evidence/acceptance/independent-final/20261103T061658.799916Z/retry-result.json`. Storage organization/restore completed separately; use the archive catalogue before repeating evidence work. No whole-unit completion or completion-only lessons file.


## 3 November 2026 — control isolates the scheduling failure

CP-001/006/009/018/023/033/037. Before further native acceptance, reused the
existing controlled HTTP responder and exact pinned generator for a bounded
180-second diagnostic with numeric GC observations. The first setup copied an
old command with the wrong image UID; corrected to the canonical mapped UID/GID
and retained the setup error. The control stopped at 89.212 seconds on 481.907 ms
generator lateness, without Maps or PostgreSQL. GC maximum 12.789 ms and writer
maximum 9.760 ms do not explain that pause. A diagnostic node:http prototype
also failed (393.565 ms at 20.338 seconds); it is not adopted or presented as an
improvement. Canonical generator/product/policy inputs remain unchanged. The
Mac showed active memory compression/swapping; paired host/idle-guest timer
observation is the next bounded diagnostic. User was asked only to close unused
apps themselves for a quiet window; no other application was stopped. Results
and exact commands: `evidence/acceptance/p13-timing-diagnosis/20261103T072921.385101Z/`.
No original closure or full-run retry follows from either failed control.


## 3 November 2026 — monotonic polling scheduler verification

CP-001/002/006/008/009/018/023/033/037. User closed unused apps; memory pressure
improved and unchanged control passed36,900requests/180s, but full native
readiness still failed at324.051mslate. No unchanged retry is justified. A
diagnostic HTTP-client substitution failed and was rejected. The dedicated
generator now polls its monotonic next due time with setImmediate, yielding
for response I/O while staying runnable on the existing1CPU. It never advances
offers, changes rates/250msguard/2sdeadline/512pending, or hides failures. CPU
usage rises towards its existing cap; serving/build quotas remain separate.
The180spollingcontrol passes36,900/36,900, zero failures/unsent, all25actors;
maxeventloop127.730ms. All5mixedpublic and4openarrival existing Linux checks
pass, including deliberately injected350msstall, writer failures, corruption,
saturation, subdeadline stalls, timeout and cancellation. No new test added;
existing cases cover the changed scheduler. Test-report finalizer used a missing
filename after the5passedchecks; actual load.test.mjs selection corrected and
only4omittedchecks rerun. Raw error/cleanup retained.469historicalmanifests
reviewed;0requiredrebinding. Full current original validation is required next
(~35–40minutes, heavyconcurrency1); no component result closes the original.

Threshold provenance:250mswas an agent-selected engineering measurement guard
under workload delegation; no documented numerical calibration or direct user
selection was found.205RPS means4.878msarrival spacing and250msspans51.25offers.
A guard breach invalidates rated-load proof; it alone is not a Maps functional
failure. User was told this explicitly. The guard is unchanged for this attempt.
Evidence: `evidence/acceptance/p13-timing-diagnosis/20261103T072921.385101Z/`.


## 3 November 2026 — timeboxed diagnosis ends without a confirmed fix

The polling full original failed baseline after194.490s:2362.772mslateoffer,
39,385correctdispatchedresponses, no prior failedresponse; candidate not reached.
IndependentPGobservergap1.294s overlaps the failure, but does not identify cause.
Polling generator recorded1.271saggregateCPUthrottling and no memory-limit/OOM
event; no causal attribution established. User explicitly rejected prolonged
unknown-cause investigations. No more unchanged full retries/controls. The
polling change is reverted to exact prior bytes because it consumed nearly1CPU
and did not establish complete original acceptance. Its executed source,9checks,
control and failedoriginalremainretained; those checks are historical scoped
proof. No original closes:405/507scoped,66/168delivery,38Mapsremain. Next attempt
requires a concrete supported change or suitable demonstrably different measured
environment and a written stop condition. No threshold increase or product-failure
claim from invalid generator load. Final bounded idle multiCPU timer result will
be retained; it is not permission for further indefinite diagnosis.
