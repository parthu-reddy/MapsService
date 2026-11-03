# OG15 — LocationSearchAndPOIs

**Type:** feature. **Scope:** core. **Status:** P11-W01 inactive synthetic maps engineering, P11-W02 public maps candidate, P11-W03 coverage/language/interpretation, P11-W04 English-only fixture engineering and P11-W05 public maps UI slices verified; source/product/full scenario acceptance remains open. **Milestones:** P11.

## Outcome and ownership

This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.

Keep one discovery work type with separate query modules; basic submit search is independent of supplemental prefix autocomplete.

## Before starting or resuming

Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.

Read the [ownership/index contract](../../README.md) and [machine-readable tracker](../../../docs/implementation-plan/PLAN-TRACKER.json). Folder order is organisational; the exact work-package graph determines execution order.

## Detailed milestone guidance

The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.

- [P11 — Core location search, geocoding and POI discovery](../../milestones/P11.md)

## Current scope amendment — 21 October 2026

The user directed this final work item to English only and parked further
language work. P11-W04 retains its per-geography quality thresholds and independent
review/source requirements, scoped to English. Existing presentation support and
prior evidence are preserved. Complete this item's engineering verification and
stop; do not automatically begin W05 or another work package. See the
[English quality candidate](../../../docs/development/SEARCH-QUALITY.md) and
[parked future corpus dependency](HumanResponsibility/human-responsibility.md).

The user requested continuation on 21 October 2026 after W04 verification.
That request authorises W05 maps implementation and supersedes the earlier
stop for this continuation. English-only scope, parked source review and
deferred identity integration remain unchanged.

## Ordered work and acceptance

| Work ID | Deliverable and ordered work | Acceptance |
|---|---|---|
| P11-W01 | Build separately managed local geocoder/index release | No public Nominatim production dependency; import/update/recovery recorded |
| P11-W02 | Implement coordinate/PIN/content/place/address dispatch, feature details and bounded category/nearby POI discovery | Deterministic exact parsing; ACL/source/coverage checks; owned indexed POI results bounded and paginated |
| P11-W03 | Add coverage enforcement, language preferences and source/confidence labels | No unsupported geography admitted; reverse result does not claim exact verified address |
| P11-W04 | Build reviewed multilingual/typo/address corpus and tune relevance | Agreed recall/MRR targets pass by geography and language, not only aggregate |
| P11-W05 | Complete basic suggestion/result selection, cancellation and route-endpoint integration; decide advanced autocomplete separately | Core submit search/forward/reverse and PIN/name suggestions pass; no advanced prefix claim without suitable local index/corpus |

## Exact dependencies

- `P11-W01` depends on `P04-W04`.
- `P11-W02` depends on `P11-W01`, `P07-W01`, `P05-W05`.
- `P11-W03` depends on `P11-W02`, `P04-W02`.
- `P11-W04` depends on `P11-W03`.
- `P11-W05` depends on `P11-W04`.

### Cross-folder prerequisites

- `P04-W02` — [OG06 / Import postal directory, boundaries and coverage with provenance](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P04-W04` — [OG06 / Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md)
- `P05-W05` — [OG05 / Verify revocation, inactive accounts, cache isolation and session failure UX](../../02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/plan.md)
- `P07-W01` — [OG11 / Implement code/directory/geometry states and country-qualified APIs](../OG11_PostalBoundaryExplorer/plan.md)

### Downstream consumers

- `P12-W01` — [OG24](../../06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md)
- `P15-W04` — [OG31](../../06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md)
- `P15-W07` — [OG32](../../06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/plan.md)

## External gates

- `G-SEARCH-DATA`: Owned search/geocoding/POI inputs admitted; core relevance/coverage/privacy acceptance passes.

Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.

## Flow diagram

```mermaid
flowchart TD
    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}
    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]
    P11_W01["P11-W01: Build separately managed local geocoder/index release"]
    READY -->|Yes| P11_W01
    P11_W02["P11-W02: Implement coordinate/PIN/content/place/address dispatch, feature details and bounded category/nearby POI discovery"]
    P11_W01 --> P11_W02
    P11_W03["P11-W03: Add coverage enforcement, language preferences and source/confidence labels"]
    P11_W02 --> P11_W03
    P11_W04["P11-W04: Build reviewed multilingual/typo/address corpus and tune relevance"]
    P11_W03 --> P11_W04
    P11_W05["P11-W05: Complete basic suggestion/result selection, cancellation and route-endpoint integration; decide advanced autocomplete separately"]
    P11_W04 --> P11_W05
    P11_W05 --> CHECK["Run owned scenarios and participating regressions"]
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

This folder primarily owns **26** scenario procedures in [validation.md](validation.md); **3** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.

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


## 2 November2026 — actual local search acceptance

P11-T001 and P11-T004 passed their complete bounded local originals after separate
user approval of the exact retained OSM/search use and four frozen functional
expectations. Source date/coverage, actual candidate/failed-import isolation and
rendered root/subpath source selection are verified at `evidence/acceptance/local-search-source/20261102T144042.512580Z/local-search-acceptance.json`.
General source/relevance/India/production and full unit/dependency gates stay open;
these local originals do not require a national import or1000-query quality waiver.
