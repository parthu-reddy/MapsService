# Core acceptance coverage audit — 27 October 2026

Reviewed **429 core scenarios**, **715 expected-result paragraphs**, **471 procedural steps** and **801 preconditions**. The 36 future rows and conditional P05-T032 are outside this active audit. **No scenario was marked passed and no application test was rerun.**

This is a coverage and closure backlog. Existing bounded/native/rendered fixture assertions are distinguished from missing source admission, actual Java identity, product adapters, physical devices and deployment/capacity/recovery signoff. Each detail preserves its exact original expected result and procedure context.

The lexical source excerpt is a navigation aid within an explicitly reviewed capability. It is not proof of full semantic coverage. Read the complete test and supporting scope; verify complete current inputs before reusing a result.

[Complete machine-readable audit](audit.json) · [Reviewed capability bindings](review-decisions.json)

## Dispositions

| Next work | Scenarios |
| --- | ---: |
| Keep deferred language variants explicit | 3 |
| Extend/reconcile existing bounded coverage | 105 |
| Complete final security/policy/dossier gate | 11 |
| Finish identified implementation | 5 |
| Review existing exact-current evidence first | 47 |
| Resolve original essential prerequisite | 1 |
| Wait for combined Java/product integration | 135 |
| Resolve deployed workload/version/resources | 61 |
| Obtain physical/assistive observations | 16 |
| Resolve source/coverage/DEM review | 45 |

## Next bounded review batch

Review these nine scenarios using the two existing source-intake/postal-graph proofs. The full selected hash audit is linked in `audit.json`; it does not close any scenario automatically. Keep scenarios needing a missing variant open.

`P01-T002`, `P01-T007`, `P01-T009`, `P01-T011`, `P01-T012`, `P01-T014`, `P01-T018`, `P07-T005`, `P07-T006`.

The first seven share `make source-tests`; the last two share `python3 scripts/postalgraph/probe.py`. Those commands are candidate reusable entry points, not instructions to rerun already valid evidence blindly. Source-admission/source parsing or national builds are not needed for this fixture evidence review.

## Findings that affect reuse

- Java identity scenarios retain historical Go/Keycloak results only. The combined trusted principal/session/product path still needs new acceptance.
- The 27 October isochrone expansion/contour-control continuation supersedes older unsupported-isochrone notes. Matching with active controls remains explicitly unavailable.
- The latest 1.69-second 25×25 tiny/shared-volume matrix result is distinct from the older 16.4-second canonical summary and from deployed capacity.
- Physical mobile, source admission, DEM and operator workload/backup/canary gates cannot be closed by local fixtures.
- Missing direct source anchors are explicitly reported; a missing mapping is not proof that no other test exists.

## Owner detail

| Owner | Scenarios | Detailed rows |
| --- | ---: | --- |
| OG02 SourceFeasibilityAndRights | 18 | [OG02 audit](owners/OG02.md) |
| OG03 TechnologyProofAndVersionLock | 2 | [OG03 audit](owners/OG03.md) |
| OG04 EngineeringFoundation | 2 | [OG04 audit](owners/OG04.md) |
| OG05 IdentityAndResourcePermissions | 31 | [OG05 audit](owners/OG05.md) |
| OG06 DataIngestionAndQuality | 2 | [OG06 audit](owners/OG06.md) |
| OG07 UpdatesAndCompatibleRollback | 28 | [OG07 audit](owners/OG07.md) |
| OG08 PublicMapHosting | 19 | [OG08 audit](owners/OG08.md) |
| OG09 MapExperienceAndFeatureInspection | 9 | [OG09 audit](owners/OG09.md) |
| OG10 PrivateOverlays | 3 | [OG10 audit](owners/OG10.md) |
| OG11 PostalBoundaryExplorer | 31 | [OG11 audit](owners/OG11.md) |
| OG12 BoundedSpatialRelations | 8 | [OG12 audit](owners/OG12.md) |
| OG13 CustomAreas | 43 | [OG13 audit](owners/OG13.md) |
| OG14 RoutingAndDirections | 30 | [OG14 audit](owners/OG14.md) |
| OG15 LocationSearchAndPOIs | 26 | [OG15 audit](owners/OG15.md) |
| OG16 TerrainAndHillshade | 3 | [OG16 audit](owners/OG16.md) |
| OG17 BoundedRoutingAnalyses | 17 | [OG17 audit](owners/OG17.md) |
| OG18 SourceLayerStyleAdministration | 4 | [OG18 audit](owners/OG18.md) |
| OG19 GenericMetadataAndTemplates | 22 | [OG19 audit](owners/OG19.md) |
| OG20 RoadSectionIdentityAndBinding | 10 | [OG20 audit](owners/OG20.md) |
| OG21 SavedRoutesAndAnnotations | 4 | [OG21 audit](owners/OG21.md) |
| OG22 MetadataEnrichmentAndCorrections | 7 | [OG22 audit](owners/OG22.md) |
| OG23 TypedRoutingControls | 13 | [OG23 audit](owners/OG23.md) |
| OG24 IntegratedUserJourneys | 5 | [OG24 audit](owners/OG24.md) |
| OG25 ClientAccessibilityAndCompatibility | 6 | [OG25 audit](owners/OG25.md) |
| OG26 VerticalEndToEndAcceptance | 1 | [OG26 audit](owners/OG26.md) |
| OG27 IndependentHostingIntegration | 2 | [OG27 audit](owners/OG27.md) |
| OG28 PerformanceAndCapacity | 24 | [OG28 audit](owners/OG28.md) |
| OG29 SecurityAcceptance | 13 | [OG29 audit](owners/OG29.md) |
| OG30 RecoveryAndResilienceAcceptance | 29 | [OG30 audit](owners/OG30.md) |
| OG31 SourcePrivacyAndGeographicAcceptance | 10 | [OG31 audit](owners/OG31.md) |
| OG32 EvidenceDossierAndRunbookReview | 5 | [OG32 audit](owners/OG32.md) |
| OG33 ProductionReleaseDecision | 2 | [OG33 audit](owners/OG33.md) |

## Verification and limits

Run the reusable verifier against `audit.json`. It checks exact target IDs, every original expected paragraph/precondition/step, source locators/hashes, evidence-file identities and unchanged acceptance state, plus negative controls for omissions and false promotion. It does not execute the product or prove semantic completeness.

```sh
python3 scripts/testing/verify_core_acceptance_audit.py \
  docs/testing/acceptance-audit/2026-10-27/audit.json --negative-controls
```

