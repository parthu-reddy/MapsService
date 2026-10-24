# Research-report supplemental implementation plan

**Reviewed source:** [maps-deep-research-report.md](../maps-deep-research-report.md), all 319 lines, including its architecture diagram and phase table.  
**Date:** 19 October 2026, Asia/Calcutta. **State:** planning only; implementation not started.

This is a separate supplement to the [original plan](../phased-plan/README.md). Both roots have been internally reorganised with user authorisation; their execution trackers and scope remain separate. [BASELINE-SNAPSHOT.json](BASELINE-SNAPSHOT.json) retains the historical pre-review hashes of 83 files. It is historical evidence, not a claim that current plan paths and bytes are frozen. [REORGANISATION.json](REORGANISATION.json) records authorised moves; validation checks immutable sources, stable IDs and every pre-existing scenario body.

The comparison found **six production contracts needing more explicit implementation coverage**, **seven additional capability/evaluation phases**, and **two optional research/addressing phases**. These are 15 separate feature folders. They are not 15 missing core map products: several report features were deliberately deferred in the baseline. The [comparison audit](REPORT-COMPARISON.md) shows that distinction and identifies what was already covered.

There are **75 supplemental work packages**, **195 planned test scenarios** and **15 distinct flow diagrams**, mirrored in each plan and the [diagram index](FLOW-DIAGRAMS.md). Every scenario has preconditions, actions, observable expected assertions and intended evidence. No application test has been executed by this review.

## Priority and scope

| Folder suffix | Meaning | Effect on the existing baseline |
|---|---|---|
| `P0_Critical` | Resolve before the affected production design/data-plane activation | A concrete production-profile gate; source/legal applicability remains an external fact |
| `P1_Required` | Required implementation evidence when adopting the report's stated production/display profile | Does not block unrelated synthetic/local work; each phase names the exact trigger |
| `P2_Extension` | Additional report-described capability | Gates that capability only; it is not silently added to the first release |
| `P2_Evaluation` | Broader comparative evidence | Run when commissioned or justified by a measured baseline-engine gap |
| `P3_Research` / `P3_Optional` | Optional algorithm research or digital-address feature | No default core-launch dependency |

Priority is an engineering recommendation in response to this review. It is not a finding that every report recommendation is legally required. AWS/EKS, exact version strings, monthly prices, public self-registration and a custom editor are not automatically adopted.

## Production additions — review these first

| ID | Phase / priority | Gap closed | Files |
|---|---|---|---|
| RS01 | Data residency enforcement — **P0 Critical** | Enforce approved placement across origins, processing, caches, backups, telemetry and keys | [Plan](01_ProductionAndSecurity/Phase1_DataResidencyEnforcement_P0_Critical/plan.md) · [Checklist](01_ProductionAndSecurity/Phase1_DataResidencyEnforcement_P0_Critical/checklist.md) · [Validation](01_ProductionAndSecurity/Phase1_DataResidencyEnforcement_P0_Critical/validation.md) |
| RS02 | Production infrastructure — **P1 Required** | Actual IaC/state protection, staged deployment and reconstruction beyond local Compose | [Plan](01_ProductionAndSecurity/Phase2_ProductionInfrastructure_P1_Required/plan.md) · [Checklist](01_ProductionAndSecurity/Phase2_ProductionInfrastructure_P1_Required/checklist.md) · [Validation](01_ProductionAndSecurity/Phase2_ProductionInfrastructure_P1_Required/validation.md) |
| RS03 | Artefact signing — **P1 Required** | Sign and verify exact release digests, builder identity and provenance on execution paths | [Plan](01_ProductionAndSecurity/Phase3_ArtifactSigning_P1_Required/plan.md) · [Checklist](01_ProductionAndSecurity/Phase3_ArtifactSigning_P1_Required/checklist.md) · [Validation](01_ProductionAndSecurity/Phase3_ArtifactSigning_P1_Required/validation.md) |
| RS04 | Security-log governance — **P1 Required** | Implement class-specific retention, protected collection, integrity, holds and incident retrieval | [Plan](01_ProductionAndSecurity/Phase4_SecurityLogGovernance_P1_Required/plan.md) · [Checklist](01_ProductionAndSecurity/Phase4_SecurityLogGovernance_P1_Required/checklist.md) · [Validation](01_ProductionAndSecurity/Phase4_SecurityLogGovernance_P1_Required/validation.md) |
| RS05 | Shared-boundary generalisation — **P1 Required** | Keep adjacent display polygons consistent when simplifying their common border | [Plan](02_MapGeometryAndCoverage/Phase5_SharedBoundaryGeneralisation_P1_Required/plan.md) · [Checklist](02_MapGeometryAndCoverage/Phase5_SharedBoundaryGeneralisation_P1_Required/checklist.md) · [Validation](02_MapGeometryAndCoverage/Phase5_SharedBoundaryGeneralisation_P1_Required/validation.md) |
| RS15 | Detailed tile coverage — **P1 Required** | Prove decoded public detailed-tile content follows the approved India-only display policy | [Plan](02_MapGeometryAndCoverage/Phase15_DetailedTileCoverage_P1_Required/plan.md) · [Checklist](02_MapGeometryAndCoverage/Phase15_DetailedTileCoverage_P1_Required/checklist.md) · [Validation](02_MapGeometryAndCoverage/Phase15_DetailedTileCoverage_P1_Required/validation.md) |

RS01 expands the existing placement recommendation; RS02 expands the existing infrastructure outline; RS04 expands the existing logging/retention acceptance. Those areas were not wholly absent. RS03 and RS05 add explicit contracts/tests that were absent. RS15 closes a narrower tile-payload admission gap; the existing routing/area coverage checks remain useful.

## Additional report capabilities and evaluation

| ID | Feature / priority | Activation boundary | Files |
|---|---|---|---|
| RS06 | Circle areas — P2 Extension | Centre+radius semantics, distinct from arbitrary polygon drawing | [Plan](02_MapGeometryAndCoverage/Phase6_CircleAreas_P2_Extension/plan.md) · [Checklist](02_MapGeometryAndCoverage/Phase6_CircleAreas_P2_Extension/checklist.md) · [Validation](02_MapGeometryAndCoverage/Phase6_CircleAreas_P2_Extension/validation.md) |
| RS07 | Guided navigation and rerouting — P2 Extension | Foreground browser navigation only; no implied native/background/voice app | [Plan](03_RoutingExtensions/Phase7_GuidedNavigationAndRerouting_P2_Extension/plan.md) · [Checklist](03_RoutingExtensions/Phase7_GuidedNavigationAndRerouting_P2_Extension/checklist.md) · [Validation](03_RoutingExtensions/Phase7_GuidedNavigationAndRerouting_P2_Extension/validation.md) |
| RS08 | Advanced autocomplete — P2 Extension | Owned prefix/typo index and positive quality evidence, separate from core submit search | [Plan](04_SearchAndAddressing/Phase8_AdvancedAutocomplete_P2_Extension/plan.md) · [Checklist](04_SearchAndAddressing/Phase8_AdvancedAutocomplete_P2_Extension/checklist.md) · [Validation](04_SearchAndAddressing/Phase8_AdvancedAutocomplete_P2_Extension/validation.md) |
| RS09 | Bounded stop optimisation — P2 Extension | Exact small-instance contract and labelled 11–50-stop heuristic; no fleet/time-window product | [Plan](03_RoutingExtensions/Phase9_BoundedStopOptimisation_P2_Extension/plan.md) · [Checklist](03_RoutingExtensions/Phase9_BoundedStopOptimisation_P2_Extension/checklist.md) · [Validation](03_RoutingExtensions/Phase9_BoundedStopOptimisation_P2_Extension/validation.md) |
| RS10 | Incremental OSM updates — P2 Extension | Sequence/checkpoint continuity only if diff replication is chosen | [Plan](05_DataUpdates/Phase10_IncrementalOSMUpdates_P2_Extension/plan.md) · [Checklist](05_DataUpdates/Phase10_IncrementalOSMUpdates_P2_Extension/checklist.md) · [Validation](05_DataUpdates/Phase10_IncrementalOSMUpdates_P2_Extension/validation.md) |
| RS11 | Routing-engine comparison — P2 Evaluation | Controlled three-engine research; no automatic replacement | [Plan](06_EvaluationAndResearch/Phase11_RoutingEngineComparison_P2_Evaluation/plan.md) · [Checklist](06_EvaluationAndResearch/Phase11_RoutingEngineComparison_P2_Evaluation/checklist.md) · [Validation](06_EvaluationAndResearch/Phase11_RoutingEngineComparison_P2_Evaluation/validation.md) |
| RS14 | Two-wheeler routing profiles — P2 Extension | Independent motorcycle/scooter capability and India restriction proof | [Plan](03_RoutingExtensions/Phase14_TwoWheelerRoutingProfiles_P2_Extension/plan.md) · [Checklist](03_RoutingExtensions/Phase14_TwoWheelerRoutingProfiles_P2_Extension/checklist.md) · [Validation](03_RoutingExtensions/Phase14_TwoWheelerRoutingProfiles_P2_Extension/validation.md) |

## Optional research and addressing

| ID | Feature / priority | Reason it remains optional | Files |
|---|---|---|---|
| RS12 | Algorithm reference benchmarks — P3 Research | Report research breadth; a toy algorithm laboratory is not needed to ship a proved existing engine | [Plan](06_EvaluationAndResearch/Phase12_AlgorithmReferenceBenchmarks_P3_Research/plan.md) · [Checklist](06_EvaluationAndResearch/Phase12_AlgorithmReferenceBenchmarks_P3_Research/checklist.md) · [Validation](06_EvaluationAndResearch/Phase12_AlgorithmReferenceBenchmarks_P3_Research/validation.md) |
| RS13 | DIGIPIN lookup — P3 Optional | Explicit optional digital-address layer; never a substitute for official postal polygons | [Plan](04_SearchAndAddressing/Phase13_DIGIPINLookup_P3_Optional/plan.md) · [Checklist](04_SearchAndAddressing/Phase13_DIGIPINLookup_P3_Optional/checklist.md) · [Validation](04_SearchAndAddressing/Phase13_DIGIPINLookup_P3_Optional/validation.md) |

## Category organisation

The 15 feature folders are grouped under `01_ProductionAndSecurity`, `02_MapGeometryAndCoverage`, `03_RoutingExtensions`, `04_SearchAndAddressing`, `05_DataUpdates` and `06_EvaluationAndResearch`. Each feature retains its priority suffix and its three planning files. No feature is merged with the original plan.

The [stage and ownership contract](DEPENDENCIES-AND-OWNERSHIP.md) defines 45 design/implementation/acceptance nodes, 43 edges and 70 typed references to original work. The [incorporated crosscheck](CROSSCHECK.md) explains the corrected contracts and 15 new scenario procedures. All 180 prior scenarios retain their original bodies.

## Dependency and combined acceptance contract

Numbering identifies folders, not required execution order. Resolve interface/design work early beside the named existing work packages; do not wait until the entire original plan is implemented before considering these contracts.

- RS01 placement policy supports signing/logging and production infrastructure.
- RS03 signing and RS04 log governance can be developed independently after RS01 policy and their baseline foundations; RS02 production activation then integrates their gates.
- RS05 shared-boundary derivatives precede RS15's combined detailed-tile proof where simplified polygon layers are used.
- Other extensions depend on their stated baseline interfaces and can remain explicitly unactivated.

The original plan keeps its own dependency graph. Its P14 proof-freshness correction is recorded there; this supplement does not merge or replace that graph. When adopting this report production profile, the release dossier must evaluate **baseline acceptance AND all applicable RS01/RS02/RS03/RS04/RS05/RS15 evidence AND the gates of any explicitly activated optional feature**. Passing the original plan validator alone does not prove the new contracts. A capability-specific trigger can be inapplicable only with a documented reason, such as keeping a proved unsimplified display path instead of introducing simplification; it cannot silently be counted as implemented.

Current data-source, rights, legal-entity, hardware/budget, independent security and deployment-authority gates remain open. A technical region/logging/signature test cannot close them automatically. The report's numerical targets and exact technology/provider examples remain proposals until tested/adopted. Phase effort envelopes overlap baseline work and must not simply be added to the original 62–108 engineer-week milestone estimate.

## Files, tests and lessons

Each phase has exactly `plan.md`, `checklist.md` and `validation.md` while planned. Only after its entire implementation and required validation finish, create `mistakes_and_improvements.md` from actual observed events. Before later work, read actual available completed-predecessor lessons.

[SUPPLEMENTAL-PLAN.json](SUPPLEMENTAL-PLAN.json) contains phase contracts, baseline references, dependencies, all 75 work packages and all 195 scenarios. [VALIDATION-REPORT.json](VALIDATION-REPORT.json) and [DIAGRAM-VALIDATION.json](DIAGRAM-VALIDATION.json) report planning checks and Mermaid syntax only. Both source documents remain unchanged. Original and supplemental IDs and pre-existing scenario bodies are verified against preserved hashes; authorised path and contract edits are recorded separately.

Run only from this workspace:

```sh
python3 research-report-supplemental-plan/tools/build_documents.py
node research-report-supplemental-plan/tools/validate_diagrams.mjs --module-dir /absolute/path/node_modules --write-report
python3 research-report-supplemental-plan/tools/validate_supplement.py --write-report
```

The builder renders supplemental phase files only. Mermaid/jsdom are caller-supplied temporary tooling; neither command installs application dependencies. No command implements, deploys or tests the maps application. Read [REFERENCES.md](REFERENCES.md) for the limited primary-source checks supporting this review.


## Automate repeatable validation

The user requires automation of repeatable work. Follow the [shared execution rule](../docs/testing/AUTOMATION.md): reuse existing suites, add meaningful regression/E2E coverage, preserve original failures, and use manual browser interaction for exploration and coverage gaps. This execution policy does not merge the two plans or activate optional scope.
