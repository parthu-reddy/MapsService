# OG23 — Detailed validation

**Execution status:** original full procedures remain unrun. Supporting maps/domain native, engine and browser evidence is recorded below; full product/authenticated/distributed/source/device acceptance remains open.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P10-W07 | Approved controls affect pathfinding as advertised; descriptive fields remain data; route/cache exposes control revision and never ignores unsupported required rules | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P10-T036](#p10-t036) — Typed control approval changes pre-pathfinding result | happy_path | P10-W07 |
| [P10-T037](#p10-t037) — Unsupported mandatory routing control fails closed | negative | P10-W07 |
| [P10-T038](#p10-t038) — Control scope direction and profile isolation | boundary | P10-W07 |
| [P10-T039](#p10-t039) — Control validity at timezone and expiry boundary | boundary | P10-W07 |
| [P10-T040](#p10-t040) — Control withdrawal invalidates policy cache | concurrency | P10-W07 |
| [P10-T041](#p10-t041) — Control authorisation and approval race | security | P10-W07 |
| [P10-T042](#p10-t042) — Conflicting or impossible controls have explicit outcome | negative | P10-W07 |
| [P10-T043](#p10-t043) — Graph change invalidates incompatible controls | recovery | P10-W07 |
| [P10-T044](#p10-t044) — Control body and compilation resource limits | negative | P10-W07 |
| [P10-T050](#p10-t050) — Soft preference cannot bypass hard legal restrictions | security | P10-W07 |
| [P10-T051](#p10-t051) — Future departure determines applicable control revision | boundary | P10-W07 |
| [P10-T052](#p10-t052) — Rule expiry during in-flight calculation preserves one context | concurrency | P10-W07 |
| [P10-T056](#p10-t056) — Departure validity does not imply per-edge-time policy | compatibility | P10-W07 |

## Reproducible procedures

<a id="p10-t036"></a>
### P10-T036 — Typed control approval changes pre-pathfinding result

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T036/manifest.json). **Category:** happy_path. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R37, U39.

**Preconditions**

- Feasibility-approved typed rule on two-corridor graph; publisher approval exists.

**Procedure**

1. Calculate baseline; approve the supported rule; recalculate and inspect engine payload.

**Observable pass assertions**

- Rule is compiled/applied before path selection and result changes as independently expected.
- Response records active control revision/profile/graph and compiled payload hash.

**Planned evidence**

- `Planned: evidence/P10/P10-T036/manifest.json`
- `Planned: evidence/P10/P10-T036/policy-pathfinding-proof.json`

<a id="p10-t037"></a>
### P10-T037 — Unsupported mandatory routing control fails closed

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T037/manifest.json). **Category:** negative. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R37, U39.

**Preconditions**

- Selected engine cannot honour a required directed road-cost/polygon/profile control.

**Procedure**

1. Attempt activation and route request requiring that rule.

**Observable pass assertions**

- Capability/activation remains blocked or request rejects the unsupported requirement.
- No successful response silently ignores a required rule or marks R37 complete.
- Required unsupported control returns 422 UNSUPPORTED_ROUTING_CONTROL before engine pathfinding.

**Planned evidence**

- `Planned: evidence/P10/P10-T037/manifest.json`
- `Planned: evidence/P10/P10-T037/unsupported-policy-gate.json`

<a id="p10-t038"></a>
### P10-T038 — Control scope direction and profile isolation

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T038/manifest.json). **Category:** boundary. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R18, R37, U32, U37, U39.

**Preconditions**

- Rule applies to one directed interval and one profile.

**Procedure**

1. Route through it in both directions and across auto/truck/bicycle modes.

**Observable pass assertions**

- Only the declared direction/interval/profile is affected.
- Unaffected modes/directions retain baseline path; partial-edge support must be proved or gated.

**Planned evidence**

- `Planned: evidence/P10/P10-T038/manifest.json`
- `Planned: evidence/P10/P10-T038/policy-scope-matrix.json`

<a id="p10-t039"></a>
### P10-T039 — Control validity at timezone and expiry boundary

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T039/manifest.json). **Category:** boundary. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R37, U39.

**Preconditions**

- Rule has explicit valid interval and departure-time semantics.

**Procedure**

1. Calculate just before/at/after validity boundaries with equivalent timezone offsets.

**Observable pass assertions**

- Activation follows documented interval/time semantics independent of server timezone.
- Expired/future rule never leaks into current-route cache or falsely alters path.
- Control effective interval is [from,to), with explicit departure timezone; one accepted request pins one graph/control set.

**Planned evidence**

- `Planned: evidence/P10/P10-T039/manifest.json`
- `Planned: evidence/P10/P10-T039/policy-time-boundaries.json`

<a id="p10-t040"></a>
### P10-T040 — Control withdrawal invalidates policy cache

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T040/manifest.json). **Category:** concurrency. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R24, R37, U39.

**Preconditions**

- Active rule has warmed route caches and multiple serving instances.

**Procedure**

1. Withdraw while requests run; issue new requests to every instance.

**Observable pass assertions**

- In-flight response retains explicit pinned revision; new responses follow the withdrawal contract.
- No instance silently serves stale policy as current; audit records one logical withdrawal.

**Planned evidence**

- `Planned: evidence/P10/P10-T040/manifest.json`
- `Planned: evidence/P10/P10-T040/control-withdrawal-timeline.json`

<a id="p10-t041"></a>
### P10-T041 — Control authorisation and approval race

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T041/manifest.json). **Category:** security. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R14, R37, U29, U39, U49.

**Preconditions**

- Editor proposes a rule; publisher can approve; concurrent edit changes parameters.

**Procedure**

1. Attempt self-approval/forged role; approve stale revision while editor updates.

**Observable pass assertions**

- Only authorised current revision can activate; stale approval conflicts.
- Compiled payload matches approved parameters exactly and arbitrary metadata cannot bypass approval.

**Planned evidence**

- `Planned: evidence/P10/P10-T041/manifest.json`
- `Planned: evidence/P10/P10-T041/control-approval-race.json`

<a id="p10-t042"></a>
### P10-T042 — Conflicting or impossible controls have explicit outcome

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T042/manifest.json). **Category:** negative. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R37, U39.

**Preconditions**

- Two valid controls conflict or exclude all legal corridors.

**Procedure**

1. Activate per frozen precedence policy; calculate affected route.

**Observable pass assertions**

- Conflict is rejected/resolved by documented policy with audit, never arbitrary map iteration order.
- If all paths are excluded, response is genuine policy-constrained NO_ROUTE with correct revision.
- Conflicting rules are rejected at approval with 409 CONTROL_CONFLICT; approved hard exclusions eliminating every legal path yield typed policy-constrained NO_ROUTE.

**Planned evidence**

- `Planned: evidence/P10/P10-T042/manifest.json`
- `Planned: evidence/P10/P10-T042/policy-conflicts.json`

<a id="p10-t043"></a>
### P10-T043 — Graph change invalidates incompatible controls

**Status:** original acceptance passed on the native engine-built two-graph fixture. [Evidence](../../../evidence/P10/scenarios/P10-T043/nine-resilience/manifest.json). **Category:** recovery. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R18, R32, R37, U37, U39, U48.

**Preconditions**

- G2 changes controlled edge IDs/geometry and a known previous compatible control exists.

**Procedure**

1. Build/activate G2 and retry controlled routes.

**Observable pass assertions**

- Compatibility gate recompiles/reviews rule against G2 or blocks publication.
- Bare G1 edge IDs are not reused and required policy is not silently dropped during upgrade.

**Planned evidence**

- `Planned: evidence/P10/P10-T043/manifest.json`
- `Planned: evidence/P10/P10-T043/policy-graph-compatibility.json`

<a id="p10-t044"></a>
### P10-T044 — Control body and compilation resource limits

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T044/manifest.json). **Category:** negative. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R22, R37, U39, U44.

**Preconditions**

- Polygon-vertex/rule-count/coefficient limits and compile deadline are frozen.

**Procedure**

1. Submit extreme factors, invalid polygons, over-limit rules and expensive compilation.

**Observable pass assertions**

- Malformed/unbounded values fail validation without engine exhaustion or arbitrary code execution.
- Compiler times out/cancels within budget and preserves last valid active control release.
- Invalid finite factors return 422 without silent clamping; non-JSON NaN/infinity input returns 400.

**Planned evidence**

- `Planned: evidence/P10/P10-T044/manifest.json`
- `Planned: evidence/P10/P10-T044/policy-compile-limits.json`

<a id="p10-t050"></a>
### P10-T050 — Soft preference cannot bypass hard legal restrictions

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T050/manifest.json). **Category:** security. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R37, U32, U39.

**Preconditions**

- Two-corridor graph includes hard one-way/access/vehicle restrictions and supported soft preference factors.

**Procedure**

1. Apply strongest allowed preference to a prohibited edge; calculate each affected profile.

**Observable pass assertions**

- Hard legal/profile/vehicle restrictions remain authoritative and prohibited edge is not selected.
- Preference factors remain finite and within the approved range; unsupported semantics block the control.

**Planned evidence**

- `Planned: evidence/P10/P10-T050/manifest.json`
- `Planned: evidence/P10/P10-T050/hard-versus-soft-policy.json`

<a id="p10-t051"></a>
### P10-T051 — Future departure determines applicable control revision

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T051/manifest.json). **Category:** boundary. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R37, U39.

**Preconditions**

- A rule expires after request wall clock but before a future departure time.

**Procedure**

1. Calculate now for departures before/after expiry using equivalent explicit offsets.

**Observable pass assertions**

- Applicable control set follows the frozen departure-time contract, not an accidental current wall clock.
- Response records departure, control revision and temporal assumptions; unsupported future semantics are explicit unavailable.
- Approval/withdrawal state is evaluated at request acceptance; [from,to) validity uses explicit pinned depart_at and timezone, without implied per-edge-time semantics.

**Planned evidence**

- `Planned: evidence/P10/P10-T051/manifest.json`
- `Planned: evidence/P10/P10-T051/future-departure-policy.json`

<a id="p10-t052"></a>
### P10-T052 — Rule expiry during in-flight calculation preserves one context

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T052/manifest.json). **Category:** concurrency. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R32, R37, U39.

**Preconditions**

- A calculation starts just before a rule expires and can be paused until after expiry.

**Procedure**

1. Start/pause the request; cross expiry; resume and issue a new request.

**Observable pass assertions**

- First result consistently uses its pinned rule set and declares that context, or explicitly retries/rejects under contract.
- New calculation uses the post-expiry set; neither result mixes policy revisions within one path.
- Accepted in-flight request returns its labelled pinned graph/control revision; expiry/withdrawal changes newly accepted requests.

**Planned evidence**

- `Planned: evidence/P10/P10-T052/manifest.json`
- `Planned: evidence/P10/P10-T052/inflight-expiry.json`

<a id="p10-t056"></a>
### P10-T056 — Departure validity does not imply per-edge-time policy

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P10/scenarios/P10-T056/manifest.json). **Category:** compatibility. **Stable milestone:** P10. **Work:** P10-W07. **Coverage:** R16, R37, U39.

**Preconditions**

- Control approval state is frozen at request acceptance and explicit depart_at lies near a rule boundary.

**Procedure**

1. Calculate a long route that would encounter controlled edge after expiry; compare requests accepted before/after withdrawal.

**Observable pass assertions**

- Approved/withdrawn revision set is pinned at request acceptance and [from,to) validity is evaluated at explicit pinned depart_at.
- No per-edge arrival-time activation/expiry semantics are advertised without separately approved ADR, engine support and tests.

**Planned evidence**

- `Planned: evidence/P10/P10-T056/manifest.json`
- `Planned: evidence/P10/P10-T056/policy-temporal-semantics.json`

## Participating procedures owned elsewhere

- [P10-T035 — Descriptive fields cannot execute routing policy](../OG22_MetadataEnrichmentAndCorrections/validation.md#p10-t035); primary owner `OG22`. Coordinate inputs and evidence; execute once.
- [XC-T018 — Required control dependency fails before pathfinding](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t018); primary owner `OG30`. Coordinate inputs and evidence; execute once.
- [XC-T019 — Clock shift and timezone at control validity boundary](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t019); primary owner `OG30`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## P10-W07 supporting maps/domain evidence — 22 October 2026

This table links engineering observations, without changing any original scenario
status or declaring a complete original procedure passed.

| Procedure area | Actual supporting evidence | Remaining original boundary |
|---|---|---|
| T036 / T038 | Application SQL approval produces payloads that change the pinned engine's known corridor; reverse and outside-fraction paths retain baseline | Mounted first-party route/control adapters and authenticated product journey |
| T037 / T044 | Unsupported support/point/partial capabilities, exact malformed/decimal/byte/vertex/rule bounds and bounded cancelled/blocked compilation | Original HTTP status/limit matrix and complete workload variants |
| T039 / T051 | Six validity boundaries, equivalent offsets and native future-departure expiry | Full product request/cache contract |
| T040 / T052 / T056 | Two Store instances reread current DB state; barrier-held accepted bytes remain identical after withdrawal | Multi-process serving/cache deployment and actual long in-flight engine/expiry procedures |
| T041 | Current publisher/grant/active authority, self/stale/editor denial and competing edit/approve outcomes | Actual provider/session/MFA and privileged rendered flows |
| T042 / T050 | Conflicting preference approval refused; current native restriction observations; truck-high geometry excludes every low segment; all-corridor exclusion returns native 442 | Product typed policy-constrained NO_ROUTE and complete legal/profile corpus |
| T043 | Current G1 required controls make a G2 request fail closed rather than disappear | Actual graph update/review/operator release procedure |

Focused report:
[`typed-control-runs/20261021T211547.488730Z/report.json`](../../../evidence/P10/typed-control-runs/20261021T211547.488730Z/report.json).
The initial profile-mapping failure and earlier passing scope remain retained.
Seventy fresh foundation browser cells pass at
[`foundation-e2e/20261021T211610.544571Z/report.json`](../../../evidence/P03/foundation-e2e/20261021T211610.544571Z/report.json).
The first sandboxed browser launch aborted before any test; its report remains
separate. No new privileged routing-control UI or physical-device journey is
claimed. Required domain regressions and canonical recording pass. Final integrity is linked through the checkpoint field `typed_control_final_evidence`; [implementation.md](implementation.md) records the exact composition and remaining original scope.


## Combined worker/control/analysis batch — 26 October 2026

- [x] Review existing coverage and exact prerequisite scope; retain first failures.
- [x] Distributed job claim, cancellation/generation and deterministic plan/receipt fences.
- [x] Actual tiny native build, completed retry and database/process restart replay.
- [x] Actual native graph queues feed the catalogue review bridge; explicit review stays separate.
- [x] Native approved exclusion/preference/vehicle controls precede directions and matrix pathfinding; current withdrawal and accepted in-flight policy remain distinct.
- [x] Distinct 25-by-25 matrix measures 1.69 seconds on a shared read-only Linux graph volume, with every original native/path/hash check retained. Host-bind timeout/failures remain historical.
- [x] Shared root/subpath Chromium/Firefox, current CI, eight lifecycle and five packaging cases pass.
- [x] Reconcile 150 canonical proofs with exact earlier manifest/source bytes retained. The final integrity receipt linked in execution state controls the final metadata gate.
- [ ] Full distributed release retention/reconstruction, complete mixed-version migration matrix, general legal/catalogue import and authenticated administration.
- [ ] Approved controls in matching/isochrone computation: currently explicitly unavailable when essential rules cannot be enforced.
- [ ] Full source quality/admission, approved country coverage, DEM/coastline, national resources/builds and original/whole-unit/production acceptance.

Native aggregate: `evidence/P13/combined-integration-runs/20261026T042849.422181Z/report.json`. This is engineering evidence; original scenario/package statuses are unchanged.


## 26 October 35-ready-package engineering continuation

- [x] Complete bounded offline SDK enumeration/import, explicit grouping and
  conservative native/source preference-eligibility adapter; exact current
  inventory native/model checks at
  `evidence/P10/native-enumeration-checks/20261026T114226.685030Z/report.json`.
- [x] Preserve original sample/curve/fraction contracts, unknown restriction
  refusal, all existing authority/approval/native path guards and first failures.
- [x] Pin SDK build, packages, complete original graph, output and tool bytes;
  remove verified successful disposable downloads and exact owned fixtures.
- [ ] National/large/all-source-topology, reviewed source/geographic legality,
  operator deployment, private identity/device and full original/whole-unit
  acceptance remain separate. No completion-only lessons file is due.
