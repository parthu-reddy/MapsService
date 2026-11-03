# OG27 — IndependentHostingIntegration

**Java reuse amendment — 27 October 2026:** the [shared identity/gateway integration plan](../../../docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md) controls authentication and ingress. Reuse Java-owned account/session/gateway capabilities; this owner retains its Maps-specific hosting, security or recovery assertions. New integration evidence is required; historical scoped passes remain historical.

**Type:** work_type. **Scope:** core. **Status:** public maps implementation in progress; full acceptance open. **Milestones:** P06.

## Maps-first execution slice — 20 October 2026

The current tracker policy allows P06-W06 public integration after the verified
P06-W04 maps slice. The original dependency on P06-W05 below remains the full
completion gate; private overlays/login stay deferred. The independent client
in `examples/public-map-client/` consumes public URLs without app imports/API.
Run `python3 scripts/independentmaps/probe.py` and its `--base /maps-service/`
variant. Full T031/T033 and participating scenarios retain their original
private-actor, device, release/source assertions. See
[the consumer and validation contract](../../../docs/development/INDEPENDENT-PUBLIC-CLIENT.md)
and [physical acceptance inputs](HumanResponsibility/human-responsibility.md).

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Own the independent-client/hosting acceptance run after public hosting, common map experience and private overlay hooks exist. Keep one runner; feature owners contribute their assertions.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P06 — Deliver the first complete self-hosted map slice](../../milestones/P06.md)

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P06-W06 | Verify independent MapLibre client integration, viewport, UI z0–22/overzoom, headers/assets, empty/dense tiles and WebGL fallback | HOST/TILE/STYLE/FILTER/MAPCTRL suites pass; authorised second-origin integration uses no app-internal assumptions |

## Exact dependencies

- `P06-W06` depends on `P06-W05`.

### Cross-folder prerequisites

- `P06-W05` — [OG10 / Add private overlay adapter, revision refresh and style-switch reconstruction](../../04_MapAndSpatialFeatures/OG10_PrivateOverlays/plan.md)

### Downstream consumers

- `P12-W02` — [OG16](../../04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/plan.md)
- `P13-W03` — [OG07](../../03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md)

## External gates

- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P06_W06["P06-W06: Verify independent MapLibre client integration, viewport, UI z0–22/overzoom, headers/assets, empty/dense tiles and WebGL fallback"]
    READY -->|Yes| P06_W06
    P06_W06 --> CHECK["Run owned scenarios and participating regressions"]
    CHECK --> PASS{"All applicable assertions have current evidence?"}
    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]
    REPAIR --> CHECK
    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]
```

## Automate repeatable validation

Follow the [shared automation rule](../../../docs/testing/AUTOMATION.md) before validation. Inspect and reuse
existing suites; automate repeatable checks and reproducible failures at the
appropriate test layer, with E2E for rendered user journeys. Run the reusable
command and retain failed/passing evidence, input/build/browser hashes and
screenshots/traces. Do not repeat a known manual browser flow on every turn
when automation can cover it. After a fix, rerun affected tests and required
regressions; keep selective reruns distinct from full-suite evidence. Reserve
manual work for exploration, uncovered visual/physical-device checks and actual
human responsibilities. Never infer physical touch, real-source rights/coverage
or production acceptance from fixtures or emulation. Keep this phase's existing
dependencies, scenario assertions, progress and separate-plan scope intact.

## Validation and evidence

This folder primarily owns **2** scenario procedures in [validation.md](validation.md); **7** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

Use unit/property checks for pure logic, real dependency contract/integration tests for service behaviour, and browser, performance, recovery or security tests where the procedure requires them. L−1/L/L+1 and malformed, missing, denied, stale, concurrent, cancelled and failure cases are retained in the detailed procedures. A missing prerequisite produces a blocked result.

Record exact code/tool/data/config/workload/release identifiers, actor/context, command/actions, expected and actual results, UTC timestamps, raw artifact hashes and limitations. Preserve failed runs. Changed inputs invalidate affected proof; a document or planning validator cannot establish application acceptance.

## Shared design and operations references

- [Source and requirements](../../../docs/implementation-plan/01-SOURCE-REVIEW.md)
- [Architecture and API contracts](../../../docs/implementation-plan/02-ARCHITECTURE-AND-CONTRACTS.md)
- [Data and exact geographic rules](../../../docs/implementation-plan/03-DATA-AND-GEOSPATIAL.md)
- [Validation, observability, security and recovery](../../../docs/implementation-plan/05-VERIFICATION-AND-OPERATIONS.md)
- [Decisions, milestones and original estimates](../../../docs/implementation-plan/06-DECISIONS-RISKS-ESTIMATES.md)
- [Original requested features](../../../docs/implementation-plan/09-REQUESTED-FEATURE-CHECKLIST.md)
- [Independent test oracles and fixtures](../../../docs/implementation-plan/11-TEST-STRATEGY-AND-FIXTURES.md)

## Recovery and closeout

Follow the applicable milestone recovery and rollback guidance before deployment. Preserve immutable revisions, grants, compatible active releases and failed evidence. Record external limitations instead of inventing successful recovery.

Only after this implementation unit is actually implemented and its required validation is complete, create `mistakes_and_improvements.md` in this folder. Record observed mistakes/near misses, causes, impact, fixes, verification, prevention and evidence. If none occurred, state that honestly after completion. Do not pre-create speculative lessons. Milestone context pages do not get separate lessons files.


## Current viewport disposition — 2 November 2026

P06-T033 completed its short fixture measurement/correctness procedure with two
actual native fixed-principal actors and desktop/Android emulation at both paths.
See implementation.md and its canonical receipt. Numerical frame-reference misses
remain visible. Older blanket Java/device checkpoint statements above are
historical; identity/gateway-only ownership and amendment16 control current work.
P06-W06 and OG27 remain unfinished pending their other original gates.
