# Planned test-scenario coverage and cross-service procedures

**Revision:** 1.8, 19 October 2026. **Procedure definitions:** 545. **Execution:** 16 engineering-contract cases passed; 107 application service tests executed. Actual execution is recorded separately from the stable procedure catalogues.

This generated index connects identified requirements, source requests and work packages to their detailed test procedures. A non-empty mapping establishes traceability; it does not prove that the assertions are sufficient or that the product passes. Read the individual phase validation files and the [fixture/oracle strategy](11-TEST-STRATEGY-AND-FIXTURES.md) before implementation.

Regenerate with `python3 phased-plan/tools/build_scenario_coverage.py`. The [complete machine-readable coverage map](SCENARIO-COVERAGE.json) includes every linked case and input checksum. Tables abbreviate long lists after eight links; the JSON map is complete. Future country/imagery cases remain separate from core launch acceptance.

## Coverage totals

| Item | Planned count |
|---|---|
| requirements | 37 |
| requested feature items | 52 |
| work packages | 104 |
| core work packages | 96 |
| phases | 18 |
| implementation units | 35 |
| planned scenarios | 545 |
| core scenarios | 509 |
| future scenarios | 36 |
| crosscutting scenarios | 28 |
| Passed engineering-contract cases | 16 |
| Application service tests executed | 107 |

## Scenarios by phase

Cross-service XC scenarios belong to P15 for final integration execution and also reference their participating work packages. Each scenario with multiple stated variants requires a run per variant; the scenario count is not the eventual test-run count.

| Phase | Scope | Cases | Category partitions | Detailed procedures |
|---|---|---|---|---|
| P00 / milestone 1 | core | 16 | boundary: 3, data_quality: 3, happy_path: 1, negative: 5, performance: 1, recovery: 1, security: 2 | [OG01](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md) |
| P01 / milestone 2 | core | 18 | concurrency: 2, data_quality: 7, happy_path: 2, negative: 4, recovery: 2, security: 1 | [OG02](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md) |
| P02 / milestone 3 | core | 22 | boundary: 2, compatibility: 3, data_quality: 5, happy_path: 4, negative: 3, performance: 1, recovery: 2, security: 2 | [OG03](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md) |
| P03 / milestone 4 | core | 20 | compatibility: 1, concurrency: 2, data_quality: 1, happy_path: 2, negative: 2, performance: 2, recovery: 5, security: 5 | [OG04](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md) |
| P04 / milestone 5 | core | 27 | boundary: 3, concurrency: 1, data_quality: 9, negative: 8, performance: 1, recovery: 2, security: 3 | [OG06](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md) |
| P05 / milestone 6 | core | 32 | boundary: 1, concurrency: 3, performance: 1, recovery: 5, security: 22 | [OG05](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md) |
| P06 / milestone 7 | core | 33 | boundary: 3, compatibility: 7, concurrency: 2, data_quality: 4, happy_path: 3, negative: 2, performance: 2, recovery: 4, security: 6 | [OG08](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md), [OG09](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md), [OG10](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md), [OG27](../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md) |
| P07 / milestone 8 | core | 39 | boundary: 8, compatibility: 1, concurrency: 3, data_quality: 7, happy_path: 4, negative: 8, performance: 2, recovery: 3, security: 3 | [OG11](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md), [OG12](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md) |
| P08 / milestone 9 | core | 43 | boundary: 6, compatibility: 3, concurrency: 5, data_quality: 4, happy_path: 5, negative: 6, performance: 2, recovery: 5, security: 7 | [OG13](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md) |
| P09 / milestone 10 | core | 30 | boundary: 5, compatibility: 3, concurrency: 2, data_quality: 7, happy_path: 2, negative: 6, performance: 2, recovery: 1, security: 2 | [OG14](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md) |
| P10 / milestone 11 | core | 56 | boundary: 10, compatibility: 6, concurrency: 5, data_quality: 7, happy_path: 5, negative: 9, performance: 1, recovery: 4, security: 9 | [OG19](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md), [OG20](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md), [OG21](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md), [OG22](../../phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/validation.md), [OG23](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md) |
| P11 / milestone 12 | core | 26 | boundary: 4, compatibility: 4, concurrency: 2, data_quality: 6, happy_path: 2, negative: 2, performance: 1, recovery: 2, security: 3 | [OG15](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md) |
| P12 / milestone 13 | core | 36 | boundary: 6, compatibility: 5, concurrency: 2, data_quality: 3, happy_path: 5, negative: 7, recovery: 4, security: 4 | [OG16](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md), [OG17](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md), [OG18](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md), [OG24](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md), [OG25](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md), [OG26](../../phased-plan/06_IntegrationAndAcceptance/OG26_VerticalEndToEndAcceptance/validation.md) |
| P13 / milestone 14 | core | 28 | boundary: 1, compatibility: 5, concurrency: 4, data_quality: 5, happy_path: 1, negative: 4, performance: 1, recovery: 4, security: 3 | [OG07](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md) |
| P14 / milestone 15 | core | 24 | boundary: 1, compatibility: 2, data_quality: 5, performance: 10, recovery: 4, security: 2 | [OG28](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md) |
| P15 / milestone 16 | core | 59 | boundary: 2, compatibility: 5, concurrency: 4, data_quality: 9, negative: 4, performance: 1, recovery: 20, security: 14 | [OG29](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md), [OG30](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md), [OG31](../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md), [OG32](../../phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md), [OG33](../../phased-plan/06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/validation.md) |
| P16 / milestone 17 | future_extension | 18 | boundary: 4, compatibility: 3, concurrency: 1, data_quality: 4, negative: 1, performance: 2, recovery: 1, security: 2 | [OG34](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md) |
| P17 / milestone 18 | future_extension | 18 | boundary: 1, compatibility: 4, concurrency: 1, data_quality: 6, negative: 2, performance: 1, recovery: 1, security: 2 | [OG35](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md) |

## Requirements R01–R37

| Requirement | Description | Cases | Sample links |
|---|---|---|---|
| R01 | Operator-controlled map/routing runtime and local assets | 12 | [P02-T001](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t001), [P02-T003](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t003), [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022), [P03-T002](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t002), [P06-T012](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t012), [P06-T014](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t014), [P06-T015](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t015), [P06-T016](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t016); +4 in full JSON map |
| R02 | India-first supported geography with reusable country model | 38 | [P00-T007](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t007), [P01-T012](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t012), [P01-T013](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t013), [P01-T017](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t017), [P03-T013](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t013), [P04-T005](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t005), [P04-T006](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t006), [P04-T012](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t012); +30 in full JSON map |
| R03 | Versioned source provenance, permissions and quality | 63 | [P00-T010](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t010), [P01-T001](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t001), [P01-T002](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t002), [P01-T003](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t003), [P01-T004](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t004), [P01-T005](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t005), [P01-T006](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t006), [P01-T007](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t007); +55 in full JSON map |
| R04 | Static basemap and dynamic MVT delivery through Martin | 28 | [P02-T002](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t002), [P02-T003](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t003), [P06-T001](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t001), [P06-T002](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t002), [P06-T003](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t003), [P06-T004](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t004), [P06-T005](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t005), [P06-T006](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t006); +20 in full JSON map |
| R05 | Streets, dark and terrain views; satellite extension contract | 29 | [P00-T009](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t009), [P01-T015](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t015), [P06-T015](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t015), [P06-T016](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t016), [P06-T017](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t017), [P06-T029](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t029), [P12-T001](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t001), [P12-T002](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t002); +21 in full JSON map |
| R06 | Layer, POI, highway and state filtering | 9 | [P02-T002](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t002), [P06-T001](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t001), [P06-T003](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t003), [P06-T018](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t018), [P06-T019](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t019), [P06-T020](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t020), [P06-T030](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t030), [P12-T003](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t003); +1 in full JSON map |
| R07 | PIN lookup and polygon display | 35 | [P00-T007](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t007), [P00-T010](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t010), [P01-T003](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t003), [P01-T004](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t004), [P01-T011](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t011), [P04-T008](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t008), [P04-T009](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t009), [P04-T012](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t012); +27 in full JSON map |
| R08 | Direct shared-edge neighbours and separate corner classification | 32 | [P00-T005](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t005), [P00-T006](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t006), [P02-T014](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t014), [P02-T015](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t015), [P04-T013](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t013), [P07-T005](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t005), [P07-T006](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t006), [P07-T007](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t007); +24 in full JSON map |
| R09 | Shared-border lengths, precomputation and cache-backed reads | 32 | [P00-T005](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t005), [P02-T014](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t014), [P02-T015](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t015), [P02-T016](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t016), [P04-T014](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t014), [P07-T005](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t005), [P07-T007](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t007), [P07-T008](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t008); +24 in full JSON map |
| R10 | Neighbour explorer with selected polygon and sidebar | 10 | [P07-T001](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t001), [P07-T003](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t003), [P07-T020](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t020), [P07-T021](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t021), [P07-T022](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t022), [P07-T027](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t027), [P07-T028](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t028), [P07-T029](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t029); +2 in full JSON map |
| R11 | Custom Polygon/MultiPolygon drawing, holes and vertex edits | 32 | [P02-T004](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t004), [P02-T005](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t005), [P02-T006](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t006), [P02-T007](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t007), [P08-T001](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t001), [P08-T008](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t008), [P08-T009](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t009), [P08-T011](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t011); +24 in full JSON map |
| R12 | Area names, structured addresses, categories and JSON attributes | 12 | [P08-T001](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t001), [P08-T002](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t002), [P08-T003](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t003), [P08-T004](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t004), [P08-T005](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t005), [P08-T006](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t006), [P08-T007](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t007), [P08-T031](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t031); +4 in full JSON map |
| R13 | Canonical geometry validation and geodesic area | 47 | [P00-T006](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t006), [P00-T016](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t016), [P01-T012](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t012), [P02-T004](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t004), [P02-T005](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t005), [P02-T015](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t015), [P04-T005](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t005), [P04-T006](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t006); +39 in full JSON map |
| R14 | Resource-level authorisation and protected writes | 102 | [P00-T002](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t002), [P03-T006](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t006), [P03-T008](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t008), [P05-T001](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t001), [P05-T002](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t002), [P05-T003](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t003), [P05-T004](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t004), [P05-T005](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t005); +94 in full JSON map |
| R15 | Live custom overlays and point-in-area queries | 21 | [P00-T007](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t007), [P05-T015](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t015), [P05-T021](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t021), [P05-T031](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t031), [P06-T006](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t006), [P06-T027](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t027), [P06-T028](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t028), [P06-T029](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t029); +13 in full JSON map |
| R16 | Route calculation and turn instructions for selected modes | 59 | [P02-T008](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t008), [P02-T017](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t017), [P09-T001](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t001), [P09-T002](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t002), [P09-T003](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t003), [P09-T004](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t004), [P09-T005](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t005), [P09-T006](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t006); +51 in full JSON map |
| R17 | Persistent routes with exact selected path and metadata | 19 | [P02-T013](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t013), [P09-T018](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t018), [P09-T019](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t019), [P10-T010](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t010), [P10-T012](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t012), [P10-T013](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t013), [P10-T028](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t028), [P10-T030](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t030); +11 in full JSON map |
| R18 | Directed road association and graph-version-aware rebinding | 38 | [P01-T014](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t014), [P02-T009](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t009), [P02-T010](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t010), [P02-T011](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t011), [P02-T020](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t020), [P04-T017](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t017), [P04-T018](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t018), [P09-T008](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t008); +30 in full JSON map |
| R19 | Authorised metadata enrichment on overlapping road segments | 28 | [P02-T011](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t011), [P10-T009](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t009), [P10-T014](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t014), [P10-T015](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t015), [P10-T016](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t016), [P10-T017](../../phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/validation.md#p10-t017), [P10-T019](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t019), [P10-T021](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t021); +20 in full JSON map |
| R20 | Arbitrary custom metadata, optional templates, scoped history and provenance | 73 | [P00-T003](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t003), [P00-T004](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t004), [P00-T016](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t016), [P01-T016](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t016), [P02-T011](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t011), [P02-T012](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t012), [P02-T013](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t013), [P02-T021](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t021); +65 in full JSON map |
| R21 | Bounded matching, matrix, isochrone, stop ordering and data-gated route elevation profiling | 25 | [P02-T008](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t008), [P02-T010](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t010), [P09-T004](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t004), [P09-T022](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t022), [P09-T026](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t026), [P12-T009](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t009), [P12-T010](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t010), [P12-T011](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t011); +17 in full JSON map |
| R22 | Measured tile/API/browser performance under concurrency | 69 | [P00-T008](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t008), [P00-T016](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t016), [P02-T016](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t016), [P03-T017](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t017), [P04-T003](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t003), [P04-T023](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t023), [P05-T027](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t027), [P05-T028](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t028); +61 in full JSON map |
| R23 | Secure repeatable deployment and health/readiness | 75 | [P01-T010](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t010), [P02-T001](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t001), [P03-T001](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t001), [P03-T002](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t002), [P03-T004](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t004), [P03-T005](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t005), [P03-T006](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t006), [P03-T007](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t007); +67 in full JSON map |
| R24 | Monitoring, backup, restore and operational runbooks | 69 | [P03-T007](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t007), [P03-T008](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t008), [P03-T012](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t012), [P03-T014](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t014), [P03-T018](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t018), [P03-T019](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t019), [P04-T021](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t021), [P04-T022](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t022); +61 in full JSON map |
| R25 | Resumable evidence-backed development records | 39 | [P00-T001](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t001), [P00-T011](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t011), [P00-T012](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t012), [P00-T013](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t013), [P00-T014](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t014), [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022), [P03-T001](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t001), [P03-T003](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t003); +31 in full JSON map |
| R26 | Global-country expansion without rewriting core domains | 19 | [P00-T009](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t009), [P16-T001](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t001), [P16-T002](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t002), [P16-T003](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t003), [P16-T004](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t004), [P16-T005](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t005), [P16-T006](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t006), [P16-T007](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t007); +11 in full JSON map |
| R27 | Licensed satellite/hybrid activation | 25 | [P00-T009](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t009), [P06-T017](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t017), [P12-T006](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t006), [P12-T007](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t007), [P12-T008](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t008), [P15-T022](../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#p15-t022), [P17-T001](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t001), [P17-T002](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t002); +17 in full JSON map |
| R28 | Basic place/address search and forward/reverse geocoding; advanced prefix autocomplete separately gated | 30 | [P00-T015](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t015), [P05-T016](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t016), [P11-T001](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t001), [P11-T002](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t002), [P11-T003](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t003), [P11-T004](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t004), [P11-T005](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t005), [P11-T006](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t006); +22 in full JSON map |
| R29 | Rich sharing, publication and registered-user creation | 11 | [P00-T002](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t002), [P05-T001](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t001), [P05-T002](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t002), [P05-T004](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t004), [P05-T024](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t024), [P05-T032](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t032), [P08-T031](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t031), [P10-T023](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t023); +3 in full JSON map |
| R30 | Localised names, mobile access and accessible workflows | 27 | [P02-T007](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t007), [P05-T029](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t029), [P06-T015](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t015), [P06-T025](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t025), [P06-T031](../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md#p06-t031), [P06-T033](../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md#p06-t033), [P07-T029](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t029), [P08-T004](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t004); +19 in full JSON map |
| R31 | Traffic-aware ETA and public-transit routing | 4 | [P00-T009](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t009), [P09-T028](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t028), [P12-T031](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t031), [XC-T028](../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#xc-t028) |
| R32 | Coordinated data/graph/tiles and schema updates | 69 | [P01-T006](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t006), [P04-T001](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t001), [P04-T020](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t020), [P04-T021](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t021), [P04-T022](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t022), [P04-T024](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t024), [P04-T026](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t026), [P07-T018](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t018); +61 in full JSON map |
| R33 | Documented versioned hosting assets, independent-client integration, headers and scoped client access | 32 | [P00-T015](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t015), [P03-T004](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t004), [P03-T009](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t009), [P03-T010](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t010), [P05-T013](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t013), [P05-T019](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t019), [P05-T020](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t020), [P06-T007](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t007); +24 in full JSON map |
| R34 | Explicit map controls, current-location consent, coordinate picking, view links and browser matrix | 31 | [P00-T015](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t015), [P06-T022](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t022), [P06-T023](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t023), [P06-T024](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t024), [P06-T025](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t025), [P06-T026](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t026), [P06-T030](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t030), [P06-T031](../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md#p06-t031); +23 in full JSON map |
| R35 | Road/POI feature details and bounded category/location discovery from owned data | 14 | [P00-T015](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t015), [P04-T019](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t019), [P06-T021](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t021), [P11-T014](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t014), [P11-T015](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t015), [P11-T016](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t016), [P11-T017](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t017), [P11-T018](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t018); +6 in full JSON map |
| R36 | Source/layer/style inventory, preview, admission, publish and rollback administration | 12 | [P00-T015](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t015), [P12-T020](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md#p12-t020), [P12-T021](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md#p12-t021), [P12-T022](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md#p12-t022), [P12-T023](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md#p12-t023), [P13-T001](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t001), [P13-T006](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t006), [P13-T028](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t028); +4 in full JSON map |
| R37 | Explicit authorised routing customisation: vehicle/profile limits, polygon exclusions and validated road preference/cost controls | 29 | [P00-T004](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t004), [P02-T017](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t017), [P02-T018](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t018), [P02-T019](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t019), [P02-T020](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t020), [P02-T021](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t021), [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022), [P09-T011](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t011); +21 in full JSON map |

## Requested features U01–U52

The non-audit column excludes P00 scope review and P15 final audit/integration cases. This prevents a generic completeness-audit case, tagged with every feature, from hiding the absence of feature-specific test coverage. Recommendations remain separately identified in the source checklist and hosting audit.

| Request | Feature | All cases / non-audit cases | Non-audit sample links |
|---|---|---|---|
| U01 | Self-hosted mapping/routing with operator-controlled runtime data/assets | 27 / 17 | [P02-T003](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t003), [P03-T002](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t002), [P03-T009](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t009), [P05-T013](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t013), [P05-T019](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t019), [P05-T020](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t020), [P06-T012](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t012), [P06-T014](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t014); +9 in full JSON map |
| U02 | India-first initial deployment and validated Indian data | 28 / 24 | [P01-T001](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t001), [P01-T002](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t002), [P01-T003](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t003), [P01-T005](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t005), [P01-T013](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t013), [P01-T017](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t017), [P01-T018](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t018), [P03-T013](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t013); +16 in full JSON map |
| U03 | Architecture extensible to other countries/global coverage | 20 / 18 | [P16-T001](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t001), [P16-T002](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t002), [P16-T003](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t003), [P16-T004](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t004), [P16-T005](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t005), [P16-T006](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t006), [P16-T007](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t007), [P16-T008](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t008); +10 in full JSON map |
| U04 | WGS84 canonical geometry and Web Mercator tile derivatives | 25 / 23 | [P01-T012](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t012), [P02-T015](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t015), [P04-T005](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t005), [P04-T006](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t006), [P04-T007](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t007), [P04-T012](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t012), [P04-T013](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t013), [P04-T014](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t014); +15 in full JSON map |
| U05 | Martin/PostGIS plus MBTiles/PMTiles serving | 23 / 19 | [P02-T001](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t001), [P02-T002](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t002), [P02-T003](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t003), [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022), [P06-T001](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t001), [P06-T002](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t002), [P06-T004](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t004), [P06-T007](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t007); +11 in full JSON map |
| U06 | Roads, landcover/landuse, water, buildings, labels and POIs | 25 / 22 | [P01-T014](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t014), [P02-T002](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t002), [P04-T017](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t017), [P04-T019](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t019), [P06-T001](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t001), [P06-T002](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t002), [P06-T003](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t003), [P06-T005](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t005); +14 in full JSON map |
| U07 | Static basemap combined with live/dynamic overlays | 8 / 6 | [P06-T006](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t006), [P06-T027](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t027), [P06-T028](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t028), [P06-T029](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t029), [P08-T032](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t032), [P13-T001](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t001) |
| U08 | Filter PINs, custom borders, POIs and highway classes | 7 / 6 | [P06-T018](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t018), [P06-T019](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t019), [P06-T020](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t020), [P06-T030](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t030), [P11-T014](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t014), [P12-T003](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t003) |
| U09 | State/administrative filtering | 7 / 6 | [P01-T013](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t013), [P06-T018](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t018), [P06-T019](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t019), [P06-T020](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t020), [P12-T003](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t003), [P16-T016](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t016) |
| U10 | Standard streets, dark and terrain/topographic views | 16 / 12 | [P01-T015](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t015), [P06-T015](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t015), [P06-T016](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t016), [P06-T017](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t017), [P06-T029](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t029), [P12-T001](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t001), [P12-T002](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t002), [P12-T006](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t006); +4 in full JSON map |
| U11 | Map interaction across UI zoom 0–22 | 18 / 16 | [P06-T005](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t005), [P06-T022](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t022), [P06-T030](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t030), [P06-T031](../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md#p06-t031), [P06-T033](../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md#p06-t033), [P12-T005](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t005), [P12-T025](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t025), [P12-T027](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t027); +8 in full JSON map |
| U12 | Satellite view extensibility and toggle | 24 / 20 | [P06-T017](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t017), [P12-T008](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t008), [P17-T001](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t001), [P17-T002](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t002), [P17-T003](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t003), [P17-T004](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t004), [P17-T005](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t005), [P17-T006](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t006); +12 in full JSON map |
| U13 | DEM/hillshade and future 3D-terrain compatibility | 14 / 10 | [P01-T015](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t015), [P06-T017](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t017), [P12-T006](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t006), [P12-T007](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t007), [P12-T032](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t032), [P12-T033](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t033), [P12-T034](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t034), [P12-T035](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t035); +2 in full JSON map |
| U14 | Ingest postal polygons and state/district data | 41 / 37 | [P01-T001](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t001), [P01-T002](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t002), [P01-T003](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t003), [P01-T004](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t004), [P01-T005](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t005), [P01-T006](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t006), [P01-T007](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t007), [P01-T008](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t008); +29 in full JSON map |
| U15 | Search/click a PIN and display its boundary | 12 / 11 | [P07-T001](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t001), [P07-T002](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t002), [P07-T003](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t003), [P07-T004](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t004), [P07-T025](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t025), [P07-T027](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t027), [P07-T028](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t028), [P07-T029](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t029); +3 in full JSON map |
| U16 | Identify directly connecting border neighbours | 21 / 16 | [P02-T014](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t014), [P04-T013](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t013), [P07-T005](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t005), [P07-T006](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t006), [P07-T007](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t007), [P07-T009](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t009), [P07-T010](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t010), [P07-T011](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t011); +8 in full JSON map |
| U17 | Separate shared-edge versus corner-touch relationships | 7 / 4 | [P07-T006](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t006), [P07-T027](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t027), [P07-T029](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t029), [P07-T033](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t033) |
| U18 | Shared border lengths in metres | 13 / 9 | [P02-T015](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t015), [P04-T014](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t014), [P07-T005](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t005), [P07-T011](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t011), [P07-T012](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t012), [P07-T013](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t013), [P07-T014](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t014), [P07-T027](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t027); +1 in full JSON map |
| U19 | Detect and handle survey gaps/slivers/overlaps | 17 / 12 | [P01-T004](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t004), [P02-T014](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t014), [P02-T015](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t015), [P04-T010](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t010), [P04-T027](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t027), [P07-T007](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t007), [P07-T008](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t008), [P07-T009](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t009); +4 in full JSON map |
| U20 | Precomputed adjacency, cache and database fallback | 17 / 13 | [P02-T016](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t016), [P07-T016](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t016), [P07-T017](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t017), [P07-T018](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t018), [P07-T019](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t019), [P07-T020](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t020), [P07-T031](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t031), [P07-T038](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t038); +5 in full JSON map |
| U21 | JSON/GeoJSON neighbour results with geometry option | 11 / 10 | [P07-T001](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t001), [P07-T003](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t003), [P07-T004](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t004), [P07-T017](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t017), [P07-T020](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t020), [P07-T021](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t021), [P07-T022](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t022), [P07-T023](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t023); +2 in full JSON map |
| U22 | Point lookup for postal/custom areas and address information | 12 / 10 | [P04-T016](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t016), [P07-T026](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t026), [P08-T028](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t028), [P08-T029](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t029), [P11-T002](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t002), [P11-T003](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t003), [P11-T005](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t005), [P11-T006](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t006); +2 in full JSON map |
| U23 | Draw polygons, edit vertices and cut holes | 23 / 21 | [P02-T004](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t004), [P02-T005](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t005), [P02-T006](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t006), [P02-T007](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t007), [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022), [P08-T008](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t008), [P08-T009](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t009), [P08-T017](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t017); +13 in full JSON map |
| U24 | Real-time area preview while drawing | 13 / 11 | [P02-T006](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t006), [P02-T007](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t007), [P04-T014](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t014), [P08-T008](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t008), [P08-T010](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t010), [P08-T034](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t034), [P08-T038](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t038), [P08-T039](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t039); +3 in full JSON map |
| U25 | Validate topology, repair/reject invalid shapes and normalise orientation | 30 / 25 | [P02-T004](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t004), [P02-T005](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t005), [P04-T007](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t007), [P04-T010](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t010), [P04-T011](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t011), [P04-T012](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t012), [P04-T013](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t013), [P04-T015](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t015); +17 in full JSON map |
| U26 | Custom-area create/read/edit/delete and persistence | 27 / 20 | [P05-T017](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t017), [P08-T001](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t001), [P08-T020](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t020), [P08-T021](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t021), [P08-T022](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t022), [P08-T023](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t023), [P08-T024](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t024), [P08-T025](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t025); +12 in full JSON map |
| U27 | Custom area name, structured/formatted address and category | 8 / 6 | [P08-T001](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t001), [P08-T003](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t003), [P08-T004](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t004), [P08-T040](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t040), [P10-T011](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t011), [P11-T007](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t007) |
| U28 | Arbitrary JSON/custom attributes | 44 / 32 | [P01-T016](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t016), [P02-T012](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t012), [P02-T021](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t021), [P05-T028](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t028), [P08-T002](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t002), [P08-T003](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t003), [P08-T004](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t004), [P08-T005](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t005); +24 in full JSON map |
| U29 | Public map plus approved editors/admin roles and protected mutations | 48 / 34 | [P03-T006](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t006), [P05-T001](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t001), [P05-T002](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t002), [P05-T003](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t003), [P05-T004](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t004), [P05-T005](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t005), [P05-T006](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t006), [P05-T007](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t007); +26 in full JSON map |
| U30 | Public/private/role-restricted visibility | 59 / 42 | [P05-T003](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t003), [P05-T004](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t004), [P05-T013](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t013), [P05-T014](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t014), [P05-T015](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t015), [P05-T016](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t016), [P05-T017](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t017), [P05-T018](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t018); +34 in full JSON map |
| U31 | New custom borders appear without rebuilding basemap | 18 / 15 | [P05-T015](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t015), [P05-T021](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t021), [P05-T031](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t031), [P06-T006](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t006), [P06-T027](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t027), [P06-T028](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t028), [P06-T029](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t029), [P08-T025](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t025); +7 in full JSON map |
| U32 | Multi-profile routing: auto/truck/bicycle/pedestrian | 34 / 30 | [P01-T014](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t014), [P02-T008](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t008), [P02-T017](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t017), [P04-T017](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t017), [P04-T018](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t018), [P09-T001](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t001), [P09-T002](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t002), [P09-T004](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t004); +22 in full JSON map |
| U33 | Route polylines, turn-by-turn maneuvers and metrics | 16 / 14 | [P02-T008](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t008), [P09-T003](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t003), [P09-T006](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t006), [P09-T007](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t007), [P09-T009](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t009), [P09-T013](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t013), [P09-T018](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t018), [P09-T019](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t019); +6 in full JSON map |
| U34 | Origin, destination and optional ordered waypoints | 34 / 30 | [P09-T003](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t003), [P09-T004](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t004), [P09-T014](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t014), [P09-T015](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t015), [P09-T016](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t016), [P09-T018](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t018), [P09-T019](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t019), [P09-T020](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t020); +22 in full JSON map |
| U35 | Map matching and road/edge location | 20 / 18 | [P01-T014](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t014), [P02-T008](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t008), [P02-T009](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t009), [P02-T010](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t010), [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022), [P04-T017](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t017), [P04-T018](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t018), [P09-T008](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t008); +10 in full JSON map |
| U36 | Persist metadata for a particular origin-to-destination route | 21 / 14 | [P02-T013](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t013), [P09-T019](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t019), [P10-T010](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t010), [P10-T012](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t012), [P10-T013](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t013), [P10-T028](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t028), [P10-T030](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t030), [P10-T031](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t031); +6 in full JSON map |
| U37 | Bind route metadata to traversed directed graph edges | 35 / 30 | [P02-T009](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t009), [P02-T010](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t010), [P02-T011](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t011), [P02-T020](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t020), [P04-T018](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t018), [P09-T008](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t008), [P09-T024](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t024), [P09-T025](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t025); +22 in full JSON map |
| U38 | Show relevant metadata on future routes using the same road segments | 32 / 24 | [P02-T011](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t011), [P02-T013](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t013), [P10-T008](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t008), [P10-T009](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t009), [P10-T010](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t010), [P10-T014](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t014), [P10-T015](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t015), [P10-T016](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t016); +16 in full JSON map |
| U39 | Explicit supported route customisation/constraints | 30 / 24 | [P02-T017](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t017), [P02-T018](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t018), [P02-T019](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t019), [P02-T020](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t020), [P02-T021](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t021), [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022), [P09-T011](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t011), [P09-T027](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t027); +16 in full JSON map |
| U40 | Time/distance matrices | 9 / 6 | [P02-T008](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t008), [P12-T009](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t009), [P12-T010](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t010), [P12-T011](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t011), [P12-T019](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t019), [P14-T019](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t019) |
| U41 | Reachable isochrones | 7 / 5 | [P12-T012](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t012), [P12-T013](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t013), [P12-T014](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t014), [P12-T019](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t019), [P14-T019](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t019) |
| U42 | Bounded stop-order/optimised-route capability | 5 / 4 | [P12-T017](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t017), [P12-T018](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t018), [P12-T019](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t019), [P14-T019](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t019) |
| U43 | Transit/traffic extensibility described with the routing engine | 5 / 2 | [P09-T028](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t028), [P12-T031](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t031) |
| U44 | Low-latency tiles/queries/routing and smooth map interaction | 66 / 57 | [P02-T016](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t016), [P03-T017](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t017), [P04-T003](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t003), [P04-T023](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t023), [P05-T027](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t027), [P05-T028](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t028), [P06-T005](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t005), [P06-T020](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t020); +49 in full JSON map |
| U45 | End-to-end browser validation and 500-rps mixed-load check | 26 / 12 | [P12-T029](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t029), [P12-T030](../../phased-plan/06_IntegrationAndAcceptance/OG26_VerticalEndToEndAcceptance/validation.md#p12-t030), [P13-T027](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t027), [P14-T001](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t001), [P14-T004](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t004), [P14-T005](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t005), [P14-T006](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t006), [P14-T007](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t007); +4 in full JSON map |
| U46 | Containers, health checks, separated domains and clean interfaces | 62 / 48 | [P01-T010](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t010), [P02-T001](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t001), [P03-T001](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t001), [P03-T002](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t002), [P03-T004](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t004), [P03-T005](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t005), [P03-T006](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t006), [P03-T007](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t007); +40 in full JSON map |
| U47 | Persistent task/progress/decision/test records | 39 / 27 | [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022), [P03-T001](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t001), [P03-T003](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t003), [P03-T011](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t011), [P03-T013](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t013), [P03-T015](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t015), [P03-T016](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t016), [P03-T020](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t020); +19 in full JSON map |
| U48 | Global postal/country and archive expansion path | 69 / 60 | [P01-T006](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t006), [P01-T007](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t007), [P04-T001](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t001), [P04-T020](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t020), [P04-T021](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t021), [P04-T022](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t022), [P04-T024](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t024), [P04-T026](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t026); +52 in full JSON map |
| U49 | Public map with approved editors | 21 / 13 | [P05-T001](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t001), [P05-T002](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t002), [P05-T024](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t024), [P05-T025](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t025), [P05-T032](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t032), [P10-T023](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t023), [P10-T024](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t024), [P10-T041](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md#p10-t041); +5 in full JSON map |
| U50 | Any metadata; construction is just an example | 68 / 53 | [P01-T016](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t016), [P02-T011](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t011), [P02-T012](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t012), [P02-T021](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t021), [P08-T002](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t002), [P08-T003](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t003), [P08-T004](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t004), [P08-T006](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t006); +45 in full JSON map |
| U51 | Route/path elevation profiling, distinct from terrain styling | 7 / 5 | [P12-T032](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t032), [P12-T033](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t033), [P12-T034](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t034), [P12-T035](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t035), [P12-T036](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t036) |
| U52 | Authenticated ad-hoc spatial-touch/relation analysis | 11 / 8 | [P07-T032](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t032), [P07-T033](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t033), [P07-T034](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t034), [P07-T035](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t035), [P07-T036](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t036), [P07-T037](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t037), [P07-T038](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t038), [P07-T039](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t039) |

## Work packages and owner-phase coverage

Every work package must have at least one case in its own phase, in addition to any cross-service cases. Final core P15-W06 dependency closure is checked independently: every core work package must be an ancestor or the final package itself. A case link never overrides a missing dependency or failed external gate.

| Work package | Deliverable | All cases / owner-phase cases | Owner-phase sample links |
|---|---|---|---|
| P00-W01 | Freeze requirement manifest with original-feature checklist, hosting additions and core/future classifications | 3 / 3 | [P00-T001](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t001), [P00-T009](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t009), [P00-T015](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t015) |
| P00-W02 | Record public map + approved editors; define publisher/editor/owner permissions | 1 / 1 | [P00-T002](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t002) |
| P00-W03 | Freeze exact postal, coverage and extensible metadata semantics | 5 / 5 | [P00-T003](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t003), [P00-T004](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t004), [P00-T005](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t005), [P00-T006](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t006), [P00-T007](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t007) |
| P00-W04 | Define workload tiers, payloads, device profile and source-date expectations | 2 / 2 | [P00-T008](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t008), [P00-T016](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t016) |
| P00-W05 | Produce initial ADRs, blocker ledger, task/evidence schema and completion states | 6 / 5 | [P00-T010](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t010), [P00-T011](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t011), [P00-T012](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t012), [P00-T013](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t013), [P00-T014](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/validation.md#p00-t014) |
| P01-W01 | Create source/resource/licence manifest schema and immutable storage convention | 6 / 6 | [P01-T001](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t001), [P01-T002](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t002), [P01-T006](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t006), [P01-T007](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t007), [P01-T009](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t009), [P01-T010](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t010) |
| P01-W02 | Acquire official postal directory/boundary resource and exact metadata/terms | 7 / 7 | [P01-T003](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t003), [P01-T004](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t004), [P01-T005](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t005), [P01-T008](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t008), [P01-T009](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t009), [P01-T011](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t011), [P01-T012](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t012) |
| P01-W03 | Acquire approved coverage/political and administrative data | 3 / 3 | [P01-T005](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t005), [P01-T012](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t012), [P01-T013](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t013) |
| P01-W04 | Admit OSM/auxiliary/DEM samples and define optional metadata import/source intake | 3 / 3 | [P01-T014](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t014), [P01-T015](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t015), [P01-T016](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t016) |
| P01-W05 | Produce feasibility dossier: counts, sample geography, costs and source blockers | 4 / 4 | [P01-T006](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t006), [P01-T011](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t011), [P01-T017](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t017), [P01-T018](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/validation.md#p01-t018) |
| P02-W01 | Resolve dependency versions/digests and local/production architecture matrix | 1 / 1 | [P02-T001](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t001) |
| P02-W02 | Build and render a tiny Planetiler archive through Martin with matching styles | 2 / 2 | [P02-T002](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t002), [P02-T003](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t003) |
| P02-W03 | Exercise Terra Draw adapter against the pinned MapLibre pair | 4 / 4 | [P02-T004](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t004), [P02-T005](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t005), [P02-T006](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t006), [P02-T007](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t007) |
| P02-W04 | Test Valhalla routes, matching, matrix and route-edge extraction on fixtures | 3 / 3 | [P02-T008](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t008), [P02-T009](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t009), [P02-T010](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t010) |
| P02-W05 | Prove extensible metadata and road-section association on parallel-road/flyover/partial-edge fixtures | 4 / 4 | [P02-T011](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t011), [P02-T012](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t012), [P02-T013](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t013), [P02-T021](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t021) |
| P02-W06 | Measure postal exact-topology candidates and small representative spatial queries | 3 / 3 | [P02-T014](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t014), [P02-T015](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t015), [P02-T016](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t016) |
| P02-W07 | Record ADRs, limitations, reproducible commands and version lock | 1 / 1 | [P02-T022](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t022) |
| P02-W08 | Prove explicit original routing controls on known alternate-corridor fixtures using the pinned engine | 6 / 5 | [P02-T017](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t017), [P02-T018](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t018), [P02-T019](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t019), [P02-T020](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t020), [P02-T021](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/validation.md#p02-t021) |
| P03-W01 | Initialise repository, navigation/progress records, formatting and dependency locks | 4 / 3 | [P03-T002](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t002), [P03-T003](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t003), [P03-T016](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t016) |
| P03-W02 | Scaffold edge/spatial/routing services, web client and typed OpenAPI contract | 2 / 2 | [P03-T004](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t004), [P03-T018](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t018) |
| P03-W03 | Add Compose networks, volumes, readiness and deployment DNS/TLS/proxy configuration contract | 8 / 7 | [P03-T002](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t002), [P03-T005](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t005), [P03-T007](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t007), [P03-T008](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t008), [P03-T009](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t009), [P03-T010](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t010), [P03-T019](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t019) |
| P03-W04 | Add forward SQL migrations, service DB roles and deterministic fixture seed | 4 / 4 | [P03-T006](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t006), [P03-T011](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t011), [P03-T012](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t012), [P03-T013](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t013) |
| P03-W05 | Add CI, build/lint/unit/contract checks, dependency/secret scanning and evidence output | 5 / 4 | [P03-T015](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t015), [P03-T016](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t016), [P03-T018](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t018), [P03-T020](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t020) |
| P03-W06 | Implement/document doctor, dev-up/down, migrate, fixtures and validate commands | 7 / 6 | [P03-T001](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t001), [P03-T002](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t002), [P03-T014](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t014), [P03-T017](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t017), [P03-T019](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t019), [P03-T020](../../phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/validation.md#p03-t020) |
| P04-W01 | Implement acquired-object validation, checksums and release-scoped staging | 7 / 7 | [P04-T001](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t001), [P04-T002](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t002), [P04-T003](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t003), [P04-T004](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t004), [P04-T005](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t005), [P04-T006](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t006), [P04-T007](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t007) |
| P04-W02 | Import postal directory, boundaries and coverage with provenance | 7 / 7 | [P04-T005](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t005), [P04-T006](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t006), [P04-T008](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t008), [P04-T009](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t009), [P04-T012](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t012), [P04-T015](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t015), [P04-T016](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t016) |
| P04-W03 | Add quality/repair-review workflow, geometry metrics and stratified review report | 8 / 8 | [P04-T007](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t007), [P04-T010](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t010), [P04-T011](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t011), [P04-T012](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t012), [P04-T013](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t013), [P04-T014](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t014), [P04-T015](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t015), [P04-T027](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t027) |
| P04-W04 | Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset | 3 / 3 | [P04-T017](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t017), [P04-T018](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t018), [P04-T019](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t019) |
| P04-W05 | Add checkpointed jobs, quotas, retry/idempotency and inactive-release cleanup | 5 / 5 | [P04-T020](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t020), [P04-T021](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t021), [P04-T022](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t022), [P04-T023](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t023), [P04-T026](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t026) |
| P04-W06 | Produce admitted source release manifests and compatible dataset pointers | 4 / 3 | [P04-T024](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t024), [P04-T025](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t025), [P04-T027](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/validation.md#p04-t027) |
| P05-W01 | Integrate existing Java IdentityService and ApiGateway with Maps browser sessions and trusted principals | 9 / 8 | [P05-T005](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t005), [P05-T006](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t006), [P05-T007](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t007), [P05-T008](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t008), [P05-T009](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t009), [P05-T010](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t010), [P05-T011](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t011), [P05-T032](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t032) |
| P05-W02 | Map verified Java identities to existing Maps ownership, grants and separate publisher permissions | 6 / 6 | [P05-T001](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t001), [P05-T002](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t002), [P05-T003](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t003), [P05-T004](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t004), [P05-T023](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t023), [P05-T032](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t032) |
| P05-W03 | Integrate gateway identity with protected Maps API, tile, search, export, history, jobs and required machine access | 9 / 9 | [P05-T014](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t014), [P05-T015](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t015), [P05-T016](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t016), [P05-T017](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t017), [P05-T018](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t018), [P05-T019](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t019), [P05-T020](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t020), [P05-T030](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t030); +1 in full JSON map |
| P05-W04 | Compose Java gateway controls with existing Maps audit, CSRF/CORS and operation limits | 7 / 6 | [P05-T012](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t012), [P05-T013](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t013), [P05-T026](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t026), [P05-T027](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t027), [P05-T028](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t028), [P05-T032](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t032) |
| P05-W05 | Verify combined Java identity/gateway and Maps revocation, account state, cache isolation and recovery | 10 / 7 | [P05-T021](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t021), [P05-T022](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t022), [P05-T023](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t023), [P05-T024](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t024), [P05-T025](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t025), [P05-T029](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t029), [P05-T031](../../phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/validation.md#p05-t031) |
| P06-W01 | Implement tile schema/profile and reproducible regional archive build | 4 / 4 | [P06-T001](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t001), [P06-T002](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t002), [P06-T003](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t003), [P06-T005](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t005) |
| P06-W02 | Configure Martin public sources, versioned hosting URLs, ingress, TileJSON, encoding, CORS and cache headers | 14 / 13 | [P06-T003](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t003), [P06-T004](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t004), [P06-T006](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t006), [P06-T007](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t007), [P06-T008](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t008), [P06-T009](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t009), [P06-T010](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t010), [P06-T011](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t011); +5 in full JSON map |
| P06-W03 | Bundle streets/dark styles, fonts, glyphs, sprites and attribution | 3 / 3 | [P06-T015](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t015), [P06-T016](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t016), [P06-T017](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t017) |
| P06-W04 | Implement map shell, filters, feature/POI inspector, navigation/scale/coordinate/location controls and capabilities | 12 / 11 | [P06-T017](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t017), [P06-T018](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t018), [P06-T019](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t019), [P06-T020](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t020), [P06-T021](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t021), [P06-T022](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t022), [P06-T023](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t023), [P06-T024](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t024); +3 in full JSON map |
| P06-W05 | Add private overlay adapter, revision refresh and style-switch reconstruction | 5 / 4 | [P06-T013](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t013), [P06-T027](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t027), [P06-T028](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t028), [P06-T029](../../phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/validation.md#p06-t029) |
| P06-W06 | Verify independent MapLibre client integration, viewport, UI z0–22/overzoom, headers/assets, empty/dense tiles and WebGL fallback | 9 / 7 | [P06-T005](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t005), [P06-T012](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t012), [P06-T022](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t022), [P06-T030](../../phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/validation.md#p06-t030), [P06-T031](../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md#p06-t031), [P06-T032](../../phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/validation.md#p06-t032), [P06-T033](../../phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/validation.md#p06-t033) |
| P07-W01 | Implement code/directory/geometry states and country-qualified APIs | 5 / 5 | [P07-T001](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t001), [P07-T002](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t002), [P07-T003](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t003), [P07-T004](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t004), [P07-T026](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t026) |
| P07-W02 | Build exact relationship graph, corner relations and separate quality diagnostics | 13 / 12 | [P07-T005](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t005), [P07-T006](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t006), [P07-T007](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t007), [P07-T008](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t008), [P07-T009](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t009), [P07-T010](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t010), [P07-T011](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t011), [P07-T012](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t012); +4 in full JSON map |
| P07-W03 | Implement versioned cache/fallback, query bounds and response schemas | 12 / 10 | [P07-T017](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t017), [P07-T018](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t018), [P07-T019](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t019), [P07-T020](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t020), [P07-T021](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t021), [P07-T022](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t022), [P07-T023](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t023), [P07-T024](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t024); +2 in full JSON map |
| P07-W04 | Build select/search/highlight/sidebar neighbour explorer | 3 / 3 | [P07-T027](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t027), [P07-T028](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t028), [P07-T029](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t029) |
| P07-W05 | Review actual India sample pairs and establish production acceptance set | 1 / 1 | [P07-T030](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/validation.md#p07-t030) |
| P07-W06 | Implement authenticated bounded ad-hoc spatial relations and explicit inline neighbour GeoJSON | 10 / 8 | [P07-T032](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t032), [P07-T033](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t033), [P07-T034](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t034), [P07-T035](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t035), [P07-T036](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t036), [P07-T037](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t037), [P07-T038](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t038), [P07-T039](../../phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/validation.md#p07-t039) |
| P08-W01 | Add area/revision/grant schemas and typed name/address/metadata contracts | 10 / 10 | [P08-T001](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t001), [P08-T002](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t002), [P08-T003](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t003), [P08-T004](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t004), [P08-T005](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t005), [P08-T006](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t006), [P08-T007](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t007), [P08-T020](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t020); +2 in full JSON map |
| P08-W02 | Implement server geometry/coverage validation and geodesic metrics | 11 / 11 | [P08-T008](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t008), [P08-T009](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t009), [P08-T010](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t010), [P08-T011](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t011), [P08-T012](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t012), [P08-T013](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t013), [P08-T014](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t014), [P08-T015](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t015); +3 in full JSON map |
| P08-W03 | Implement drawing, edits, undo, import/export and repair preview | 12 / 11 | [P08-T008](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t008), [P08-T009](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t009), [P08-T010](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t010), [P08-T014](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t014), [P08-T018](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t018), [P08-T019](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t019), [P08-T034](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t034), [P08-T035](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t035); +3 in full JSON map |
| P08-W04 | Add CRUD/history, optimistic concurrency, archive/restore and point queries | 16 / 15 | [P08-T020](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t020), [P08-T021](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t021), [P08-T022](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t022), [P08-T023](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t023), [P08-T024](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t024), [P08-T025](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t025), [P08-T026](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t026), [P08-T027](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t027); +7 in full JSON map |
| P08-W05 | Integrate authorised overlays, read-your-write and permission-aware UI | 10 / 9 | [P08-T025](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t025), [P08-T029](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t029), [P08-T031](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t031), [P08-T032](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t032), [P08-T033](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t033), [P08-T035](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t035), [P08-T036](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t036), [P08-T037](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t037); +1 in full JSON map |
| P08-W06 | Run area E2E, mobile/keyboard and complexity/abuse acceptance | 11 / 8 | [P08-T006](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t006), [P08-T007](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t007), [P08-T017](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t017), [P08-T018](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t018), [P08-T036](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t036), [P08-T038](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t038), [P08-T039](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t039), [P08-T043](../../phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/validation.md#p08-t043) |
| P09-W01 | Build versioned graph artefacts and candidate serving pool | 3 / 3 | [P09-T001](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t001), [P09-T002](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t002), [P09-T024](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t024) |
| P09-W02 | Implement bounded first-party routing adapter and capability discovery | 14 / 14 | [P09-T003](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t003), [P09-T004](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t004), [P09-T005](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t005), [P09-T011](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t011), [P09-T018](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t018), [P09-T020](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t020), [P09-T022](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t022), [P09-T023](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t023); +6 in full JSON map |
| P09-W03 | Implement input/snapped/path coverage and no-route states | 5 / 5 | [P09-T013](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t013), [P09-T014](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t014), [P09-T015](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t015), [P09-T016](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t016), [P09-T017](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t017) |
| P09-W04 | Validate auto, truck, bicycle and pedestrian profiles; optional motorcycle separately | 10 / 10 | [P09-T005](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t005), [P09-T006](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t006), [P09-T007](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t007), [P09-T008](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t008), [P09-T009](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t009), [P09-T010](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t010), [P09-T011](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t011), [P09-T012](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t012); +2 in full JSON map |
| P09-W05 | Build route panel, alternatives, instructions, waypoint editing and cancellation | 6 / 6 | [P09-T018](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t018), [P09-T019](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t019), [P09-T020](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t020), [P09-T021](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t021), [P09-T022](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t022), [P09-T028](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t028) |
| P09-W06 | Run reviewed India route corpus and short/long/dense/unreachable measurements | 13 / 12 | [P09-T006](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t006), [P09-T007](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t007), [P09-T008](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t008), [P09-T009](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t009), [P09-T010](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t010), [P09-T012](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t012), [P09-T013](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t013), [P09-T017](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/validation.md#p09-t017); +4 in full JSON map |
| P10-W01 | Implement subject/metadata-record/revision and optional template contracts | 14 / 14 | [P10-T001](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t001), [P10-T002](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t002), [P10-T003](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t003), [P10-T004](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t004), [P10-T005](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t005), [P10-T011](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t011), [P10-T023](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t023), [P10-T027](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t027); +6 in full JSON map |
| P10-W02 | Implement road/section selection, point/interval scopes and graph-release bindings | 11 / 10 | [P10-T008](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t008), [P10-T009](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t009), [P10-T010](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t010), [P10-T013](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t013), [P10-T014](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t014), [P10-T015](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t015), [P10-T016](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t016), [P10-T018](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t018); +2 in full JSON map |
| P10-W03 | Implement editor forms, optional schema builder, history, effective dates and publication | 21 / 19 | [P10-T001](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t001), [P10-T002](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t002), [P10-T003](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t003), [P10-T004](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t004), [P10-T006](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t006), [P10-T007](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t007), [P10-T020](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t020), [P10-T021](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t021); +11 in full JSON map |
| P10-W04 | Implement saved-route identity, immutable path revisions and path-specific annotations | 10 / 8 | [P10-T010](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t010), [P10-T012](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t012), [P10-T013](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t013), [P10-T018](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t018), [P10-T028](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t028), [P10-T030](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t030), [P10-T031](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t031), [P10-T053](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t053) |
| P10-W05 | Enrich route/map responses with permitted matching metadata and generic inspection UI | 18 / 17 | [P10-T006](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t006), [P10-T009](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t009), [P10-T010](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t010), [P10-T011](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t011), [P10-T012](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t012), [P10-T014](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t014), [P10-T015](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t015), [P10-T016](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t016); +9 in full JSON map |
| P10-W06 | Add correction/revocation, graph rebinding and metadata import/export tests | 17 / 13 | [P10-T007](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t007), [P10-T019](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/validation.md#p10-t019), [P10-T020](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t020), [P10-T023](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t023), [P10-T024](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t024), [P10-T025](../../phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/validation.md#p10-t025), [P10-T029](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/validation.md#p10-t029), [P10-T031](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/validation.md#p10-t031); +5 in full JSON map |
| P10-W07 | Integrate typed authorised routing controls, approval/withdrawal and graph/time/profile-scoped compilation | 16 / 14 | [P10-T035](../../phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/validation.md#p10-t035), [P10-T036](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md#p10-t036), [P10-T037](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md#p10-t037), [P10-T038](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md#p10-t038), [P10-T039](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md#p10-t039), [P10-T040](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md#p10-t040), [P10-T041](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md#p10-t041), [P10-T042](../../phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/validation.md#p10-t042); +6 in full JSON map |
| P11-W01 | Build separately managed local geocoder/index release | 4 / 4 | [P11-T001](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t001), [P11-T022](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t022), [P11-T023](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t023), [P11-T025](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t025) |
| P11-W02 | Implement coordinate/PIN/content/place/address dispatch, feature details and bounded category/nearby POI discovery | 16 / 15 | [P11-T002](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t002), [P11-T003](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t003), [P11-T004](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t004), [P11-T005](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t005), [P11-T007](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t007), [P11-T011](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t011), [P11-T012](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t012), [P11-T013](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t013); +7 in full JSON map |
| P11-W03 | Add coverage enforcement, language preferences and source/confidence labels | 9 / 8 | [P11-T004](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t004), [P11-T005](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t005), [P11-T006](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t006), [P11-T007](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t007), [P11-T008](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t008), [P11-T009](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t009), [P11-T010](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t010), [P11-T018](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t018) |
| P11-W04 | Build reviewed multilingual/typo/address corpus and tune relevance | 4 / 3 | [P11-T008](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t008), [P11-T010](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t010), [P11-T021](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t021) |
| P11-W05 | Complete basic suggestion/result selection, cancellation and route-endpoint integration; decide advanced autocomplete separately | 11 / 10 | [P11-T004](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t004), [P11-T013](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t013), [P11-T017](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t017), [P11-T019](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t019), [P11-T020](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t020), [P11-T021](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t021), [P11-T022](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t022), [P11-T024](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/validation.md#p11-t024); +2 in full JSON map |
| P12-W01 | Complete search/POI/PIN/area/metadata/saved-route workflows and safe map-view links | 5 / 5 | [P12-T001](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t001), [P12-T002](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t002), [P12-T003](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t003), [P12-T004](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t004), [P12-T005](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t005) |
| P12-W02 | Add admitted terrain/hillshade assets and honest imagery capability state | 5 / 3 | [P12-T006](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t006), [P12-T007](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t007), [P12-T008](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t008) |
| P12-W03 | Expose bounded matrix, isochrone, matching, stop ordering and data-gated route elevation profiles | 20 / 17 | [P12-T009](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t009), [P12-T010](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t010), [P12-T011](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t011), [P12-T012](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t012), [P12-T013](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t013), [P12-T014](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t014), [P12-T015](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t015), [P12-T016](../../phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/validation.md#p12-t016); +9 in full JSON map |
| P12-W04 | Implement source/layer/style catalogue, candidate preview, admission/publish/revert and job/rebinding review | 6 / 4 | [P12-T020](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md#p12-t020), [P12-T021](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md#p12-t021), [P12-T022](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md#p12-t022), [P12-T023](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/validation.md#p12-t023) |
| P12-W05 | Finish mobile/keyboard/languages, map controls and Chromium/Firefox/WebKit/real-mobile compatibility | 8 / 7 | [P12-T005](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t005), [P12-T024](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t024), [P12-T025](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t025), [P12-T026](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t026), [P12-T027](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t027), [P12-T028](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t028), [P12-T029](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t029) |
| P12-W06 | Run full vertical E2E with real service dependencies and reviewed fixtures | 11 / 10 | [P12-T001](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t001), [P12-T002](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t002), [P12-T003](../../phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/validation.md#p12-t003), [P12-T006](../../phased-plan/04_MapAndSpatialFeatures/OG16_TerrainAndHillshade/validation.md#p12-t006), [P12-T024](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t024), [P12-T025](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t025), [P12-T028](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t028), [P12-T029](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/validation.md#p12-t029); +2 in full JSON map |
| P13-W01 | Implement compatible release-set manifest and atomic active pointer | 10 / 9 | [P13-T001](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t001), [P13-T002](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t002), [P13-T003](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t003), [P13-T004](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t004), [P13-T005](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t005), [P13-T006](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t006), [P13-T015](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t015), [P13-T024](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t024); +1 in full JSON map |
| P13-W02 | Automate candidate builds, QA, freshness checks and source-change reports | 6 / 5 | [P13-T007](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t007), [P13-T008](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t008), [P13-T009](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t009), [P13-T010](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t010), [P13-T011](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t011) |
| P13-W03 | Implement blue/green graph/tile/search pools and client release pinning | 8 / 6 | [P13-T003](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t003), [P13-T012](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t012), [P13-T013](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t013), [P13-T014](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t014), [P13-T015](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t015), [P13-T025](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t025) |
| P13-W04 | Implement section/path rebinding and review queue for graph upgrades | 7 / 5 | [P13-T004](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t004), [P13-T016](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t016), [P13-T017](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t017), [P13-T018](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t018), [P13-T019](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t019) |
| P13-W05 | Add expand/migrate/contract database upgrade and application rollback tests | 6 / 5 | [P13-T014](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t014), [P13-T020](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t020), [P13-T021](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t021), [P13-T022](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t022), [P13-T023](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t023) |
| P13-W06 | Execute update, bad-release rejection and rollback drill | 11 / 8 | [P13-T005](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t005), [P13-T006](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t006), [P13-T022](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t022), [P13-T024](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t024), [P13-T025](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t025), [P13-T026](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t026), [P13-T027](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t027), [P13-T028](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t028) |
| P14-W01 | Freeze benchmark environment, request corpus, mixture and data/version metadata | 6 / 6 | [P14-T001](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t001), [P14-T002](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t002), [P14-T004](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t004), [P14-T005](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t005), [P14-T008](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t008), [P14-T022](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t022) |
| P14-W02 | Run warm/cold/hotspot tests and query-plan/memory profiling | 7 / 7 | [P14-T002](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t002), [P14-T003](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t003), [P14-T010](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t010), [P14-T012](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t012), [P14-T013](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t013), [P14-T017](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t017), [P14-T018](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t018) |
| P14-W03 | Run rated-load, step-stress, recovery and eight-hour soak | 12 / 10 | [P14-T004](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t004), [P14-T005](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t005), [P14-T006](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t006), [P14-T007](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t007), [P14-T008](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t008), [P14-T009](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t009), [P14-T017](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t017), [P14-T019](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t019); +2 in full JSON map |
| P14-W04 | Tune indexes, tile generalisation, caches and bounded batch metadata fetch | 7 / 6 | [P14-T009](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t009), [P14-T010](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t010), [P14-T011](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t011), [P14-T012](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t012), [P14-T013](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t013), [P14-T023](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t023) |
| P14-W05 | Measure real browser viewport/panning/editing across agreed devices/networks | 5 / 5 | [P14-T012](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t012), [P14-T014](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t014), [P14-T015](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t015), [P14-T016](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t016), [P14-T024](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t024) |
| P14-W06 | Establish capacity envelope, autoscale/rate limits and measured regional cost model | 7 / 7 | [P14-T018](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t018), [P14-T019](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t019), [P14-T020](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t020), [P14-T021](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t021), [P14-T022](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t022), [P14-T023](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t023), [P14-T024](../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t024) |
| P15-W01 | Complete threat model, dependency review and API/upload/cache penetration scenarios | 13 / 8 | [P15-T002](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t002), [P15-T003](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t003), [P15-T004](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t004), [P15-T005](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t005), [P15-T006](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t006), [P15-T007](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t007), [P15-T008](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t008), [P15-T024](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t024) |
| P15-W02 | Exercise encrypted backups, PITR and environment/region restore | 9 / 7 | [P15-T009](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t009), [P15-T010](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t010), [P15-T011](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t011), [P15-T012](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t012), [P15-T013](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t013), [P15-T030](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t030), [P15-T031](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t031) |
| P15-W03 | Execute dependency/node/storage/identity/cache/engine and DNS/TLS/proxy failure drills | 23 / 10 | [P15-T011](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t011), [P15-T014](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t014), [P15-T015](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t015), [P15-T016](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t016), [P15-T017](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t017), [P15-T018](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t018), [P15-T019](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t019), [P15-T020](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t020); +2 in full JSON map |
| P15-W04 | Complete source/licence, privacy, metadata-publication and geographic acceptance | 12 / 5 | [P15-T005](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t005), [P15-T008](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t008), [P15-T022](../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#p15-t022), [P15-T023](../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#p15-t023), [P15-T025](../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#p15-t025) |
| P15-W05 | Produce requirement-to-test-to-evidence dossier and rehearse incident runbooks | 5 / 5 | [P15-T001](../../phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md#p15-t001), [P15-T024](../../phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#p15-t024), [P15-T025](../../phased-plan/06_IntegrationAndAcceptance/OG31_SourcePrivacyAndGeographicAcceptance/validation.md#p15-t025), [P15-T026](../../phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md#p15-t026), [P15-T030](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t030) |
| P15-W06 | Prepare production plan, canary, rollback triggers and go-live decision | 2 / 2 | [P15-T027](../../phased-plan/06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/validation.md#p15-t027), [P15-T028](../../phased-plan/06_IntegrationAndAcceptance/OG33_ProductionReleaseDecision/validation.md#p15-t028) |
| P15-W07 | Audit every original requested feature and clarification against contracts, work packages and stored evidence | 5 / 3 | [P15-T001](../../phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md#p15-t001), [P15-T029](../../phased-plan/06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md#p15-t029), [P15-T030](../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#p15-t030) |
| P16-W01 | Add synthetic second-country codes, coverage and source strategy | 5 / 5 | [P16-T001](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t001), [P16-T002](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t002), [P16-T003](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t003), [P16-T004](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t004), [P16-T016](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t016) |
| P16-W02 | Test antimeridian/high-latitude, languages, units and cross-border policy | 6 / 6 | [P16-T004](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t004), [P16-T005](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t005), [P16-T006](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t006), [P16-T007](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t007), [P16-T008](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t008), [P16-T009](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t009) |
| P16-W03 | Rehearse isolated country import/build/release with quotas | 5 / 5 | [P16-T011](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t011), [P16-T012](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t012), [P16-T013](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t013), [P16-T014](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t014), [P16-T015](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t015) |
| P16-W04 | Produce real-country onboarding and planetary capacity plan | 4 / 4 | [P16-T010](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t010), [P16-T016](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t016), [P16-T017](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t017), [P16-T018](../../phased-plan/07_FutureExtensions/OG34_CountryExpansion/validation.md#p16-t018) |
| P17-W01 | Admit imagery product, acquisition dates, coverage, attribution and caching/redistribution terms | 4 / 4 | [P17-T001](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t001), [P17-T002](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t002), [P17-T009](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t009), [P17-T016](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t016) |
| P17-W02 | Generate/validate raster archive or approved COG-serving path | 7 / 7 | [P17-T003](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t003), [P17-T004](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t004), [P17-T005](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t005), [P17-T006](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t006), [P17-T007](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t007), [P17-T013](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t013), [P17-T015](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t015) |
| P17-W03 | Integrate satellite/hybrid styles and compatible road/label overlays | 6 / 6 | [P17-T005](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t005), [P17-T008](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t008), [P17-T009](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t009), [P17-T010](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t010), [P17-T011](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t011), [P17-T017](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t017) |
| P17-W04 | Run visual/performance/cost/residency and rollback acceptance | 10 / 10 | [P17-T002](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t002), [P17-T010](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t010), [P17-T011](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t011), [P17-T012](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t012), [P17-T013](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t013), [P17-T014](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t014), [P17-T015](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t015), [P17-T016](../../phased-plan/07_FutureExtensions/OG35_SatelliteAndHybrid/validation.md#p17-t016); +2 in full JSON map |

## Linkage gaps

No known unmapped R/U/work-package or final core dependency-closure gaps remain in this snapshot.

This statement concerns the enumerated plan. It cannot certify unobserved real data, engine behaviour, legal/source rights, hardware capacity, external integrations or all possible future defects.

## Cross-service scenario index

These cases deliberately combine domains that unit tests can miss. Execute them against real participating services, with deterministic barriers/crash points rather than unreliable sleeps. All current outcomes below are expected assertions, not observed results.

| Scenario | Category | Participating work packages |
|---|---|---|
| [XC-T001](#xc-t001) — Revoked private overlay with warm shared URL | security | P05-W05, P06-W05, P15-W01 |
| [XC-T002](#xc-t002) — Metadata withdrawal across route search and export | concurrency | P10-W06, P13-W06, P15-W03 |
| [XC-T003](#xc-t003) — Lost mutation response followed by revoked replay | concurrency | P05-W05, P08-W04, P10-W04, P15-W03 |
| [XC-T004](#xc-t004) — Duplicate and reordered outbox delivery | recovery | P08-W05, P10-W06, P13-W06, P15-W03 |
| [XC-T005](#xc-t005) — Graph switch between calculation and edge binding | concurrency | P09-W06, P10-W02, P13-W03, P15-W03 |
| [XC-T006](#xc-t006) — Reused edge number points to a different road | data_quality | P10-W06, P13-W04, P15-W04 |
| [XC-T007](#xc-t007) — Failed import under live request load | recovery | P04-W06, P07-W03, P13-W02, P15-W03 |
| [XC-T008](#xc-t008) — Competing publishers switch one active manifest | concurrency | P12-W04, P13-W01, P15-W03 |
| [XC-T009](#xc-t009) — Source rollback during acknowledged user write | recovery | P10-W04, P13-W05, P15-W02 |
| [XC-T010](#xc-t010) — Identity key rotation with independent public reads | recovery | P05-W01, P06-W06, P15-W03 |
| [XC-T011](#xc-t011) — Compressed request crosses uncompressed limit | security | P05-W04, P08-W06, P15-W01 |
| [XC-T012](#xc-t012) — Cache stampede while database capacity is reduced | performance | P07-W03, P14-W03, P15-W03 |
| [XC-T013](#xc-t013) — Reverse proxy host and forwarded header poisoning | security | P03-W03, P06-W02, P15-W01 |
| [XC-T014](#xc-t014) — Old browser assets survive a new release | compatibility | P06-W06, P13-W03, P15-W03 |
| [XC-T015](#xc-t015) — Geocoder country hint versus official product coverage | data_quality | P11-W03, P11-W04, P15-W04 |
| [XC-T016](#xc-t016) — Inside matrix endpoints with outside connecting path | boundary | P12-W03, P12-W06, P15-W04 |
| [XC-T017](#xc-t017) — Elevation void mistaken for zero or bridge road grade | data_quality | P12-W02, P12-W03, P15-W04 |
| [XC-T018](#xc-t018) — Required control dependency fails before pathfinding | recovery | P10-W07, P13-W04, P15-W03 |
| [XC-T019](#xc-t019) — Clock shift and timezone at control validity boundary | boundary | P02-W08, P10-W07, P15-W03 |
| [XC-T020](#xc-t020) — Restore user state with identity and graph compatibility | recovery | P13-W06, P15-W02, P15-W03 |
| [XC-T021](#xc-t021) — Queued job outlives the editor grant | security | P05-W05, P10-W06, P12-W04, P15-W01 |
| [XC-T022](#xc-t022) — Malicious custom data across every representation | security | P10-W03, P10-W05, P11-W02, P15-W01 |
| [XC-T023](#xc-t023) — Final gate catches omitted core validation | negative | P03-W05, P03-W06, P08-W06, P15-W07 |
| [XC-T024](#xc-t024) — Lessons cannot be fabricated during planning | negative | P00-W05, P03-W01, P15-W07 |
| [XC-T025](#xc-t025) — Cancelled large work recovers worker capacity | recovery | P07-W06, P08-W06, P12-W03, P14-W03, P15-W03 |
| [XC-T026](#xc-t026) — Locale change during search editing and style reload | compatibility | P08-W03, P10-W03, P11-W05, P12-W05, P15-W04 |
| [XC-T027](#xc-t027) — Three-metre diagnostic cannot rewrite exact graph | data_quality | P07-W02, P07-W06, P14-W04, P15-W04 |
| [XC-T028](#xc-t028) — Unadmitted extension stays unavailable in core client | negative | P06-W04, P12-W02, P15-W04 |

## Detailed cross-service procedures

<a id="xc-t001"></a>
### XC-T001 — Revoked private overlay with warm shared URL

**Status:** planned / not run. **Category:** security. **Coverage:** R14, R15, R33; U29, U30, U31; P05-W05, P06-W05, P15-W01.

**Preconditions**

- Warm editor A private overlay on two serving replicas, then revoke access and retain stale browser/cache context.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Request the same tile/API/export URL as A and editor B after revocation.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Every new server response checks current grants; no shared cache or replica returns private geometry/attributes.
- Public basemap remains usable and the client clears private sources within the adopted refresh bound.

**Planned evidence**

- `evidence/P15/scenarios/XC-T001/manifest.json`
- `evidence/P15/scenarios/XC-T001/cross-service-trace.json`

<a id="xc-t002"></a>
### XC-T002 — Metadata withdrawal across route search and export

**Status:** planned / not run. **Category:** concurrency. **Coverage:** R19, R20, R32; U28, U38; P10-W06, P13-W06, P15-W03.

**Preconditions**

- Publish a metadata record, prime route enrichment/search/export projections and delay outbox delivery.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Withdraw the record while reads occur across replicas, then replay delayed prior publication events.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- New authorised projections obey the withdrawal/current revision; stale events cannot resurrect published data.
- Historical audit remains retained under policy without leaking through current public responses.

**Planned evidence**

- `evidence/P15/scenarios/XC-T002/manifest.json`
- `evidence/P15/scenarios/XC-T002/cross-service-trace.json`

<a id="xc-t003"></a>
### XC-T003 — Lost mutation response followed by revoked replay

**Status:** planned / not run. **Category:** concurrency. **Coverage:** R14, R17, R25; U26, U36, U47; P05-W05, P08-W04, P10-W04, P15-W03.

**Preconditions**

- Commit one actor-scoped idempotent write, drop the response and revoke the actor before replay.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Retry identical key/body and then a changed body after refreshing authentication state.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- No second resource/revision/domain outbox effect occurs; current authentication/ACL is still enforced before returning stored response data.
- Changed-body reuse is an idempotency conflict when the actor is authorised to perform the operation; unauthorised callers receive denial without prior response leakage.

**Planned evidence**

- `evidence/P15/scenarios/XC-T003/manifest.json`
- `evidence/P15/scenarios/XC-T003/cross-service-trace.json`

<a id="xc-t004"></a>
### XC-T004 — Duplicate and reordered outbox delivery

**Status:** planned / not run. **Category:** recovery. **Coverage:** R15, R19, R32; U31, U38; P08-W05, P10-W06, P13-W06, P15-W03.

**Preconditions**

- Record create/update/withdraw revisions and arrange duplicate events in reverse delivery order.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Crash a worker after effect but before acknowledgement and retry all pending events.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Revision-aware effects are idempotent and converge to committed current state; no duplicate user mutation or older public record wins.
- Outbox backlog/retry/dead-letter state is visible and recoverable.

**Planned evidence**

- `evidence/P15/scenarios/XC-T004/manifest.json`
- `evidence/P15/scenarios/XC-T004/cross-service-trace.json`

<a id="xc-t005"></a>
### XC-T005 — Graph switch between calculation and edge binding

**Status:** planned / not run. **Category:** concurrency. **Coverage:** R16, R18, R32; U33, U37; P09-W06, P10-W02, P13-W03, P15-W03.

**Preconditions**

- Run route calculation on graph G1 and activate G2 before the corresponding edge extraction.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Finish the request and concurrently begin a new route against the active release.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Each route/binding chain stays on one compatible graph or fails explicitly; it never combines G1 geometry with G2 bare edge IDs.
- Response versions identify the pinned graph and current new requests use the admitted G2 pool.

**Planned evidence**

- `evidence/P15/scenarios/XC-T005/manifest.json`
- `evidence/P15/scenarios/XC-T005/cross-service-trace.json`

<a id="xc-t006"></a>
### XC-T006 — Reused edge number points to a different road

**Status:** planned / not run. **Category:** data_quality. **Coverage:** R18, R19, R32; U37, U38; P10-W06, P13-W04, P15-W04.

**Preconditions**

- Use G1 and G2 fixtures where a numeric edge identifier refers to different physical roads.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Activate G2 after attempting road-record rebinding.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Stable subject/anchors and graph version determine association; the old number alone cannot transfer metadata.
- Ambiguous/deleted road associations become review-required and public enrichment remains honest.

**Planned evidence**

- `evidence/P15/scenarios/XC-T006/manifest.json`
- `evidence/P15/scenarios/XC-T006/cross-service-trace.json`

<a id="xc-t007"></a>
### XC-T007 — Failed import under live request load

**Status:** planned / not run. **Category:** recovery. **Coverage:** R03, R07, R24, R32; U14, U20, U45; P04-W06, P07-W03, P13-W02, P15-W03.

**Preconditions**

- Serve admitted release A while candidate B has malformed geometry and a scratch-disk failure.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Run postal/map reads while retrying the candidate import and then cancel it.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- A remains active with stable canonical answers; B cannot partly replace geometry/adjacency or user state.
- Retry/cancellation is bounded, isolated and recorded; no stale-success freshness signal is emitted.

**Planned evidence**

- `evidence/P15/scenarios/XC-T007/manifest.json`
- `evidence/P15/scenarios/XC-T007/cross-service-trace.json`

<a id="xc-t008"></a>
### XC-T008 — Competing publishers switch one active manifest

**Status:** planned / not run. **Category:** concurrency. **Coverage:** R23, R32, R36; U48; P12-W04, P13-W01, P15-W03.

**Preconditions**

- Two authorised publishers prepare different compatible candidates using the same expected active revision.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Commit both activation requests concurrently while readers resolve release URLs.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Exactly one compare-and-swap/serialised transition wins; the loser receives a typed conflict and no mixed manifest.
- Readers/in-flight clients see a complete compatible old or new context.

**Planned evidence**

- `evidence/P15/scenarios/XC-T008/manifest.json`
- `evidence/P15/scenarios/XC-T008/cross-service-trace.json`

<a id="xc-t009"></a>
### XC-T009 — Source rollback during acknowledged user write

**Status:** planned / not run. **Category:** recovery. **Coverage:** R17, R20, R24, R32; U26, U36, U48; P10-W04, P13-W05, P15-W02.

**Preconditions**

- Retain user revisions while changing source/graph release and use overlapping compatible application schema versions.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Acknowledge a user metadata/area write, then roll source and application serving context back.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The acknowledged user revision/grants/history are retained; source rollback does not restore an older application database snapshot.
- Unsupported old-schema access is blocked by the declared compatibility gate.

**Planned evidence**

- `evidence/P15/scenarios/XC-T009/manifest.json`
- `evidence/P15/scenarios/XC-T009/cross-service-trace.json`

<a id="xc-t010"></a>
### XC-T010 — Identity key rotation with independent public reads

**Status:** planned / not run. **Category:** recovery. **Coverage:** R01, R14, R24; U01, U29, U30; P05-W01, P06-W06, P15-W03.

**Preconditions**

- Rotate identity signing keys while public map data is healthy and one identity dependency is temporarily unavailable.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Exercise public tiles and protected mutations with valid, expired and unknown-key sessions.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- No protected operation bypasses identity checks; expiry/unknown key follows declared deny/unavailable contract.
- Independent public reads continue where their own dependencies are healthy.

**Planned evidence**

- `evidence/P15/scenarios/XC-T010/manifest.json`
- `evidence/P15/scenarios/XC-T010/cross-service-trace.json`

<a id="xc-t011"></a>
### XC-T011 — Compressed request crosses uncompressed limit

**Status:** planned / not run. **Category:** security. **Coverage:** R13, R14, R22; U25, U28, U44; P05-W04, P08-W06, P15-W01.

**Preconditions**

- Prepare a small compressed body that expands beyond the configured uncompressed request budget.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Submit it through ingress and directly through the permitted service path in an isolated test environment.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The enforced limit returns 413 PAYLOAD_TOO_LARGE before unbounded parsing/geometry work on every exposed path.
- No partial mutation, outbox effect or worker memory growth persists.

**Planned evidence**

- `evidence/P15/scenarios/XC-T011/manifest.json`
- `evidence/P15/scenarios/XC-T011/cross-service-trace.json`

<a id="xc-t012"></a>
### XC-T012 — Cache stampede while database capacity is reduced

**Status:** planned / not run. **Category:** performance. **Coverage:** R09, R22, R24; U20, U44, U45; P07-W03, P14-W03, P15-W03.

**Preconditions**

- Evict hot keys, slow the database and send the adopted open-arrival burst across diverse postal requests.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Observe single-flight/bounded repopulation, queueing, rejection and recovery.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- No unbounded DB connection amplification; admitted successful answers remain correct.
- 429/503/timeouts/dropped arrivals are reported rather than omitted or replaced with empty results.

**Planned evidence**

- `evidence/P15/scenarios/XC-T012/manifest.json`
- `evidence/P15/scenarios/XC-T012/cross-service-trace.json`

<a id="xc-t013"></a>
### XC-T013 — Reverse proxy host and forwarded header poisoning

**Status:** planned / not run. **Category:** security. **Coverage:** R14, R23, R33; U01, U29; P03-W03, P06-W02, P15-W01.

**Preconditions**

- Use the deployed proxy/base-path fixture and requests with attacker-controlled Host/forwarded headers.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Fetch style/TileJSON/auth redirects and make a protected cookie mutation.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Only trusted proxy configuration determines external URLs/origins; no attacker host/token redirect or CSRF bypass.
- Asset URLs and CORS continue to match the documented public/private integration contract.

**Planned evidence**

- `evidence/P15/scenarios/XC-T013/manifest.json`
- `evidence/P15/scenarios/XC-T013/cross-service-trace.json`

<a id="xc-t014"></a>
### XC-T014 — Old browser assets survive a new release

**Status:** planned / not run. **Category:** compatibility. **Coverage:** R04, R30, R32, R33; U07, U10, U48; P06-W06, P13-W03, P15-W03.

**Preconditions**

- Keep an old browser session/style open while a new tile schema/glyph/sprite release is activated.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Pan, zoom, change style and request previously uncached assets from both old and new sessions.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Each style resolves compatible retained assets/schema and uses its pinned URLs; no silent cross-release source-layer mismatch.
- Retention/rollback policy accounts for the supported client lifetime.

**Planned evidence**

- `evidence/P15/scenarios/XC-T014/manifest.json`
- `evidence/P15/scenarios/XC-T014/cross-service-trace.json`

<a id="xc-t015"></a>
### XC-T015 — Geocoder country hint versus official product coverage

**Status:** planned / not run. **Category:** data_quality. **Coverage:** R02, R28, R35; U02; P11-W03, P11-W04, P15-W04.

**Preconditions**

- Use search/reverse fixtures whose OSM country assignment and product-admitted polygon disagree.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Search by name/country hint and select results as route endpoints.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Official product coverage policy is enforced after engine filtering; hints or a bounding box cannot admit unsupported geography.
- Source/confidence/missing-address information remains explicit.

**Planned evidence**

- `evidence/P15/scenarios/XC-T015/manifest.json`
- `evidence/P15/scenarios/XC-T015/cross-service-trace.json`

<a id="xc-t016"></a>
### XC-T016 — Inside matrix endpoints with outside connecting path

**Status:** planned / not run. **Category:** boundary. **Coverage:** R02, R21; U40, U41; P12-W03, P12-W06, P15-W04.

**Preconditions**

- Use endpoints inside coverage whose only connecting graph path leaves it.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Request matrix and reachability analysis under the advertised covered-only policy.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The implementation proves path/graph admission or keeps the affected capability/cell unavailable; endpoint checks and clipped pictures cannot certify the invariant.
- Unreachable/unknown cells are not fabricated zero costs.

**Planned evidence**

- `evidence/P15/scenarios/XC-T016/manifest.json`
- `evidence/P15/scenarios/XC-T016/cross-service-trace.json`

<a id="xc-t017"></a>
### XC-T017 — Elevation void mistaken for zero or bridge road grade

**Status:** planned / not run. **Category:** data_quality. **Coverage:** R05, R21; U13, U51; P12-W02, P12-W03, P15-W04.

**Preconditions**

- Use flat/ramp/void DEM fixtures with declared datum and a route over a bridge crossing terrain at another level.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Request a sampled profile and terrain display with mixed valid/void coverage.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Sample order/units/source/no-data are explicit; void is not zero metres and terrain does not prove bridge deck elevation.
- No precise slope/safety claim is inferred beyond source resolution and semantics.

**Planned evidence**

- `evidence/P15/scenarios/XC-T017/manifest.json`
- `evidence/P15/scenarios/XC-T017/cross-service-trace.json`

<a id="xc-t018"></a>
### XC-T018 — Required control dependency fails before pathfinding

**Status:** planned / not run. **Category:** recovery. **Coverage:** R16, R37; U32, U39; P10-W07, P13-W04, P15-W03.

**Preconditions**

- Require an active approved control revision but make its required lookup/compilation dependency unavailable.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Calculate routes and compare with a request that has no such dependency requirement.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The controlled request returns typed unavailable/unsupported state rather than silently calculating an uncontrolled path.
- Any independent request result identifies its own valid graph/control context.

**Planned evidence**

- `evidence/P15/scenarios/XC-T018/manifest.json`
- `evidence/P15/scenarios/XC-T018/cross-service-trace.json`

<a id="xc-t019"></a>
### XC-T019 — Clock shift and timezone at control validity boundary

**Status:** planned / not run. **Category:** boundary. **Coverage:** R16, R37; U34, U39; P02-W08, P10-W07, P15-W03.

**Preconditions**

- Freeze acceptance clock, departure offset and controls with adjacent half-open validity windows.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Accept one request before a boundary, shift wall clock/withdraw control and accept another request at the boundary.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Each request uses declared time interpretation and pinned graph/control revision; no random expiry caused by a later clock read.
- New requests use current admission/validity while in-flight output remains labelled with its accepted context.

**Planned evidence**

- `evidence/P15/scenarios/XC-T019/manifest.json`
- `evidence/P15/scenarios/XC-T019/cross-service-trace.json`

<a id="xc-t020"></a>
### XC-T020 — Restore user state with identity and graph compatibility

**Status:** planned / not run. **Category:** recovery. **Coverage:** R14, R18, R24, R32; U30, U37, U48; P13-W06, P15-W02, P15-W03.

**Preconditions**

- Restore actual backup/PITR, required identity keys and admitted artefact manifests into isolated recovery infrastructure with a fresh closed recovery epoch; include a restore point before a revoke/withdrawal in the RPO loss window.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Attempt protected reads/writes and mutable publication/control serving before security reconciliation; then reconcile current authority and independently durable revocations, or exercise unknown-history reapproval while the fence remains closed.
2. Run public/editor/revoked access and saved-road-metadata journeys after restore.
3. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- No restored stale grant/withdrawal opens protected access or mutable publication/control serving. Reconcile current security history and rebuild derived projections before reopening; unknown history requires credential invalidation and affected-resource administrator reapproval while unresolved resources stay fenced. Public immutable basemap serving remains independent.
- Measured acknowledged-write loss and recovery time meet the adopted RPO/RTO or the gate fails explicitly.

**Planned evidence**

- `evidence/P15/scenarios/XC-T020/manifest.json`
- `evidence/P15/scenarios/XC-T020/cross-service-trace.json`

<a id="xc-t021"></a>
### XC-T021 — Queued job outlives the editor grant

**Status:** planned / not run. **Category:** security. **Coverage:** R14, R20, R36; U28, U29, U30; P05-W05, P10-W06, P12-W04, P15-W01.

**Preconditions**

- Queue a metadata/export/publication job while allowed, then revoke its authorising grant before execution/result retrieval.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Run worker and request the job result through ID/list/download paths.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Execution/result access follows the declared current permission policy; no stale queued permission publishes or leaks data.
- Audit identifies actor/job/revision without logging sensitive metadata.

**Planned evidence**

- `evidence/P15/scenarios/XC-T021/manifest.json`
- `evidence/P15/scenarios/XC-T021/cross-service-trace.json`

<a id="xc-t022"></a>
### XC-T022 — Malicious custom data across every representation

**Status:** planned / not run. **Category:** security. **Coverage:** R14, R20, R28, R33; U28, U30, U50; P10-W03, P10-W05, P11-W02, P15-W01.

**Preconditions**

- Save Unicode/prototype-like keys, script/HTML-looking strings and unsafe URL schemes as allowed plain text or rejected typed URLs.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. View map popup, route panel, search, export and independent client projections.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Custom content remains inert/escaped and server projections respect ACL; no arbitrary fetch, HTML execution, query injection or engine option forwarding.
- Values are preserved or rejected by declared type rules without covert construction-specific coercion.

**Planned evidence**

- `evidence/P15/scenarios/XC-T022/manifest.json`
- `evidence/P15/scenarios/XC-T022/cross-service-trace.json`

<a id="xc-t023"></a>
### XC-T023 — Final gate catches omitted core validation

**Status:** planned / not run. **Category:** negative. **Coverage:** R23, R25; U45, U46, U47; P03-W05, P03-W06, P08-W06, P15-W07.

**Preconditions**

- Use an isolated review copy of the task graph, never the accepted tracker.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Remove one CI/area/version-lock prerequisite or mark missing evidence as complete and run final closure review.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The exact orphan/missing evidence is reported and go-live preparation cannot pass.
- Future country/imagery activation is not accidentally promoted to a core prerequisite.

**Planned evidence**

- `evidence/P15/scenarios/XC-T023/manifest.json`
- `evidence/P15/scenarios/XC-T023/cross-service-trace.json`

<a id="xc-t024"></a>
### XC-T024 — Lessons cannot be fabricated during planning

**Status:** planned / not run. **Category:** negative. **Coverage:** R25; U47; P00-W05, P03-W01, P15-W07.

**Preconditions**

- Use isolated validation copies of a planned phase and an actually completed phase evidence record.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Test a premature lessons file, then a properly completed phase missing its required actual lessons handoff.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Planning validation flags premature creation and missing completed-phase closeout respectively.
- No fixture is created as a real project mistakes file; later phase instructions read only actual completed predecessor lessons.

**Planned evidence**

- `evidence/P15/scenarios/XC-T024/manifest.json`
- `evidence/P15/scenarios/XC-T024/cross-service-trace.json`

<a id="xc-t025"></a>
### XC-T025 — Cancelled large work recovers worker capacity

**Status:** planned / not run. **Category:** recovery. **Coverage:** R13, R21, R22, R24; U25, U35, U40, U44, U52; P07-W06, P08-W06, P12-W03, P14-W03, P15-W03.

**Preconditions**

- Admit bounded expensive geometry/trace/matrix work and measure configured in-flight/cancellation limits.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Cancel clients or hit deadlines while ordinary tile/summary traffic continues.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Downstream tasks end within documented bounds and queues/resources recover; no cancelled partial result is published as complete.
- Unrelated workloads retain rated service behaviour or explicit measured shedding.

**Planned evidence**

- `evidence/P15/scenarios/XC-T025/manifest.json`
- `evidence/P15/scenarios/XC-T025/cross-service-trace.json`

<a id="xc-t026"></a>
### XC-T026 — Locale change during search editing and style reload

**Status:** planned / not run. **Category:** compatibility. **Coverage:** R12, R20, R28, R30; U10, U27, U28, U50; P08-W03, P10-W03, P11-W05, P12-W05, P15-W04.

**Preconditions**

- Keep an unsaved Unicode metadata/area draft and active multilingual search with fallback glyphs.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Change locale/style/orientation while an older query response arrives.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Draft values and stable field keys are preserved; stale responses do not replace current selection and accepted glyphs remain legible.
- Language labels never rename stored arbitrary keys or leak private search data.

**Planned evidence**

- `evidence/P15/scenarios/XC-T026/manifest.json`
- `evidence/P15/scenarios/XC-T026/cross-service-trace.json`

<a id="xc-t027"></a>
### XC-T027 — Three-metre diagnostic cannot rewrite exact graph

**Status:** planned / not run. **Category:** data_quality. **Coverage:** R08, R09, R13; U16, U18, U19, U52; P07-W02, P07-W06, P14-W04, P15-W04.

**Preconditions**

- Use exact edge, sub-three-metre gap and slight interior-overlap fixtures with known canonical answer hashes.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Run proximity diagnostics and an optimisation/rebuild, then compare canonical cached/uncached neighbours.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Gaps/overlaps remain distinct from exact shared edges and true lengths; diagnostics cannot contaminate canonical cache.
- A faster but semantically altered algorithm fails acceptance regardless of latency.

**Planned evidence**

- `evidence/P15/scenarios/XC-T027/manifest.json`
- `evidence/P15/scenarios/XC-T027/cross-service-trace.json`

<a id="xc-t028"></a>
### XC-T028 — Unadmitted extension stays unavailable in core client

**Status:** planned / not run. **Category:** negative. **Coverage:** R05, R27, R31; U12, U13, U43; P06-W04, P12-W02, P15-W04.

**Preconditions**

- Serve accepted core map with no admitted satellite/traffic/transit feed and an arbitrary unvalidated mounted file.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Open styles/capabilities/route modes and try direct extension URLs.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Capability states remain explicitly unavailable and no unadmitted source auto-publishes or fabricates live results.
- Core public and editor workflows remain independently usable.

**Planned evidence**

- `evidence/P15/scenarios/XC-T028/manifest.json`
- `evidence/P15/scenarios/XC-T028/cross-service-trace.json`
