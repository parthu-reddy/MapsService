# Supplemental stage dependencies and implementation ownership

**State:** adopted planning contracts; all execution states remain planned. The supplemental tracker is independent of the original tracker.

## Stage meaning

| Stage | Required meaning |
|---|---|
| design | Interface/policy/schema agreed enough for local work; not full phase closure |
| implementation | Working modules/guards/hooks and isolated integration evidence; not production authority |
| acceptance | Final applicable real-environment/source/security evidence; can remain blocked while design/implementation progress |

A reference to P15 final acceptance, evidence review or release authority names a consumer/gate, not a requirement to finish go-live before starting feature implementation. Baseline APIs/policies still need usable versions at the stage that consumes them. Resolve interfaces early; real environment/source acceptance may remain blocked while independent design and local implementation proceed.

## Production integration flow

```mermaid
flowchart TD
    P["RS01 placement design"] --> D["RS02/03/04 design"]
    D --> H["RS01/03/04 working guards and hooks"]
    H --> I["RS02 environment and deployment integration"]
    I --> A["RS01/03/04 real environment acceptance"]
    A --> R["RS02 production acceptance"]
    R --> F["Applicable combined release dossier"]
```

The chart summarises the exact edges below; it does not require production authority before local module construction.

## Exact stage edges

| From | To | Condition |
|---|---|---|
| `RS01:design` | `RS01:implementation` | `always` |
| `RS01:implementation` | `RS01:acceptance` | `always` |
| `RS02:design` | `RS02:implementation` | `always` |
| `RS02:implementation` | `RS02:acceptance` | `always` |
| `RS03:design` | `RS03:implementation` | `always` |
| `RS03:implementation` | `RS03:acceptance` | `always` |
| `RS04:design` | `RS04:implementation` | `always` |
| `RS04:implementation` | `RS04:acceptance` | `always` |
| `RS05:design` | `RS05:implementation` | `always` |
| `RS05:implementation` | `RS05:acceptance` | `always` |
| `RS06:design` | `RS06:implementation` | `always` |
| `RS06:implementation` | `RS06:acceptance` | `always` |
| `RS07:design` | `RS07:implementation` | `always` |
| `RS07:implementation` | `RS07:acceptance` | `always` |
| `RS08:design` | `RS08:implementation` | `always` |
| `RS08:implementation` | `RS08:acceptance` | `always` |
| `RS09:design` | `RS09:implementation` | `always` |
| `RS09:implementation` | `RS09:acceptance` | `always` |
| `RS10:design` | `RS10:implementation` | `always` |
| `RS10:implementation` | `RS10:acceptance` | `always` |
| `RS11:design` | `RS11:implementation` | `always` |
| `RS11:implementation` | `RS11:acceptance` | `always` |
| `RS12:design` | `RS12:implementation` | `always` |
| `RS12:implementation` | `RS12:acceptance` | `always` |
| `RS13:design` | `RS13:implementation` | `always` |
| `RS13:implementation` | `RS13:acceptance` | `always` |
| `RS14:design` | `RS14:implementation` | `always` |
| `RS14:implementation` | `RS14:acceptance` | `always` |
| `RS15:design` | `RS15:implementation` | `always` |
| `RS15:implementation` | `RS15:acceptance` | `always` |
| `RS01:design` | `RS02:design` | `always` |
| `RS01:design` | `RS03:design` | `always` |
| `RS01:design` | `RS04:design` | `always` |
| `RS01:implementation` | `RS02:implementation` | `always` |
| `RS03:implementation` | `RS02:implementation` | `always` |
| `RS04:implementation` | `RS02:implementation` | `always` |
| `RS02:implementation` | `RS01:acceptance` | `always` |
| `RS02:implementation` | `RS03:acceptance` | `always` |
| `RS02:implementation` | `RS04:acceptance` | `always` |
| `RS01:acceptance` | `RS02:acceptance` | `always` |
| `RS03:acceptance` | `RS02:acceptance` | `always` |
| `RS04:acceptance` | `RS02:acceptance` | `always` |
| `RS05:acceptance` | `RS15:acceptance` | `uses_simplified_shared_polygon_derivatives` |

## Conditional shared-boundary gate

```mermaid
flowchart TD
    A["Choose and version detail display profile"] --> B{"Uses simplified shared polygon derivatives?"}
    B -->|Yes| C["RS05 acceptance required"]
    C --> E["RS15 decoded coverage, quality and performance proof"]
    B -->|No| D["Record evidenced unsimplified applicability decision"]
    D --> E
    B -->|Unknown| X["Block acceptance until profile is known"]
    E --> F["Keep canonical geometry and resource grants independent"]
```

When the predicate is false, record `not_applicable_with_evidence` for this edge and its specific profile. Do not mark RS05 implemented. RS15 still needs decoded-payload, display-quality and capacity acceptance. When true, missing RS05 acceptance blocks RS15. Unknown is not false. Optional capabilities gate only their own activation; they cannot become implicit prerequisites of the six applicable production additions.

## Seventy original-plan integration references

Each row has one explicit role. These references do not copy or transfer the original implementation ownership.

| Supplement | Original work | Relationship | Original owner |
|---|---|---|
| RS01 | `P00-W05` | design_input | [OG01](../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/plan.md) |
| RS01 | `P01-W03` | production_source_gate | [OG02](../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md) |
| RS01 | `P03-W03` | infrastructure_integration | [OG04](../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md) |
| RS01 | `P15-W04` | acceptance_consumer | [OG31](../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md) |
| RS02 | `P03-W03` | platform_contract | [OG04](../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md) |
| RS02 | `P03-W04` | database_contract | [OG04](../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md) |
| RS02 | `P03-W05` | build_pipeline_input | [OG04](../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md) |
| RS02 | `P13-W03` | release_integration | [OG07](../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md) |
| RS02 | `P15-W06` | activation_consumer | [OG33](../phased-plan/06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/plan.md) |
| RS03 | `P02-W01` | version_policy_input | [OG03](../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md) |
| RS03 | `P03-W05` | build_pipeline_input | [OG04](../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md) |
| RS03 | `P13-W01` | release_manifest_integration | [OG07](../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md) |
| RS03 | `P15-W01` | security_acceptance | [OG29](../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/plan.md) |
| RS03 | `P15-W06` | activation_consumer | [OG33](../phased-plan/06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/plan.md) |
| RS04 | `P03-W05` | build_pipeline_input | [OG04](../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/plan.md) |
| RS04 | `P05-W04` | domain_audit_contract | [OG05](../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/plan.md) |
| RS04 | `P15-W01` | security_acceptance | [OG29](../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/plan.md) |
| RS04 | `P15-W04` | policy_acceptance | [OG31](../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md) |
| RS04 | `P15-W05` | dossier_consumer | [OG32](../phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/plan.md) |
| RS05 | `P04-W03` | geometry_input | [OG06](../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md) |
| RS05 | `P06-W01` | tile_build_integration | [OG08](../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md) |
| RS05 | `P06-W06` | independent_client_acceptance | [OG27](../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/plan.md) |
| RS05 | `P07-W02` | canonical_topology_regression | [OG11](../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md) |
| RS05 | `P14-W04` | optimisation_partner | [OG28](../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/plan.md) |
| RS06 | `P02-W03` | editor_interface | [OG03](../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md) |
| RS06 | `P08-W01` | area_model_input | [OG13](../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md) |
| RS06 | `P08-W02` | geometry_validation_integration | [OG13](../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md) |
| RS06 | `P08-W03` | editor_integration | [OG13](../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md) |
| RS06 | `P08-W04` | persistence_integration | [OG13](../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/plan.md) |
| RS07 | `P09-W02` | routing_adapter_input | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS07 | `P09-W05` | route_ui_integration | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS07 | `P09-W06` | india_corpus_acceptance | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS07 | `P10-W04` | saved_path_contract | [OG21](../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/plan.md) |
| RS07 | `P12-W03` | matching_interface | [OG17](../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/plan.md) |
| RS07 | `P12-W05` | browser_acceptance | [OG25](../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/plan.md) |
| RS08 | `P11-W01` | search_index_input | [OG15](../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md) |
| RS08 | `P11-W03` | coverage_language_contract | [OG15](../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md) |
| RS08 | `P11-W04` | relevance_regression | [OG15](../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md) |
| RS08 | `P11-W05` | selection_integration | [OG15](../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md) |
| RS08 | `P12-W01` | workflow_acceptance | [OG24](../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md) |
| RS09 | `P09-W02` | routing_adapter_input | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS09 | `P12-W03` | matrix_contract | [OG17](../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/plan.md) |
| RS09 | `P12-W06` | end_to_end_regression_consumer | [OG26](../phased-plan/06_IntegrationAndAcceptance/OG26_VerticalEndToEndAcceptance/plan.md) |
| RS10 | `P01-W04` | admitted_source_input | [OG02](../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md) |
| RS10 | `P04-W04` | reference_completeness_contract | [OG06](../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md) |
| RS10 | `P04-W05` | checkpoint_integration | [OG06](../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md) |
| RS10 | `P13-W01` | release_manifest_contract | [OG07](../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md) |
| RS10 | `P13-W02` | build_scheduler_integration | [OG07](../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md) |
| RS10 | `P13-W04` | rebinding_integration | [OG07](../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/plan.md) |
| RS11 | `P02-W04` | routing_adapter_reference | [OG03](../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md) |
| RS11 | `P02-W05` | binding_quality_input | [OG03](../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md) |
| RS11 | `P02-W08` | control_capability_input | [OG03](../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md) |
| RS11 | `P09-W06` | reviewed_corpus_acceptance | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS11 | `P14-W01` | workload_measurement_reference | [OG28](../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/plan.md) |
| RS12 | `P02-W04` | engine_interface_reference | [OG03](../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md) |
| RS12 | `P02-W08` | objective_semantics_reference | [OG03](../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/plan.md) |
| RS12 | `P09-W06` | later_dataset_comparison | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS13 | `P07-W01` | postal_identifier_dispatch_contract | [OG11](../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/plan.md) |
| RS13 | `P11-W01` | search_source_integration | [OG15](../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md) |
| RS13 | `P11-W03` | coverage_contract | [OG15](../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/plan.md) |
| RS13 | `P12-W01` | workflow_acceptance | [OG24](../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/plan.md) |
| RS14 | `P09-W02` | routing_adapter_input | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS14 | `P09-W04` | profile_legality_baseline | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS14 | `P09-W06` | reviewed_corpus_acceptance | [OG14](../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/plan.md) |
| RS15 | `P01-W03` | display_mask_source_gate | [OG02](../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/plan.md) |
| RS15 | `P04-W04` | reference_complete_input | [OG06](../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/plan.md) |
| RS15 | `P06-W01` | tile_build_integration | [OG08](../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md) |
| RS15 | `P06-W02` | serving_contract | [OG08](../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/plan.md) |
| RS15 | `P06-W06` | independent_client_acceptance | [OG27](../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/plan.md) |
| RS15 | `P15-W04` | source_acceptance_consumer | [OG31](../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/plan.md) |

## Reuse existing owners

| Shared concern | Original owner | Supplemental responsibility |
|---|---|---|
| Identity and resource grants | OG05; private delivery OG10 | Consume current grants/session epochs; no second permission store |
| Source ledger and accepted imports | OG02 / OG06 | Extend approved placement/provenance checks; no duplicate source authority |
| Graph construction and compatible releases | OG06 / OG07 | Add scoped optional profile/diff adapters; reuse release and rebinding orchestration |
| Release manifest and atomic promotion | OG07 | Add signature/provenance admission and infrastructure hooks; no parallel manifest |
| Canonical postal/custom geometry | OG11 / OG13 | Add display derivatives/circle envelopes, preserving canonical semantics |
| Core routing, saved paths and metadata | OG14 / OG19–OG23 | Add optional navigation/optimisation/profile adapters through explicit contracts |
| Final production evidence and authority | OG29–OG33 | Supply applicable supplement proof to the original release dossier; keep trackers separate |

## Evidence and resume

At every stage store exact artifact/policy/code/config/data/tool/release context, invocation, actual assertions, limitations and status. A stage can be planned, in progress, blocked or accepted only with corresponding evidence. Numeric folders are not dependency order. Lessons remain per actually completed feature; none are pre-created.
