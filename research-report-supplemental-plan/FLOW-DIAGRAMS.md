# Supplemental flow diagrams

**State:** intended flows only; no runtime or layout claim.

## FD-RS01 — DataResidencyEnforcement

[Phase plan](01_ProductionAndSecurity/Phase1_DataResidencyEnforcement_P0_Critical/plan.md)

```mermaid
flowchart TD
    A["Classify each data path and copy"] --> B["Apply approved placement matrix"]
    B --> C{"Desired and observed locations allowed?"}
    C -->|No or unknown| D["Block detailed-data activation"]
    C -->|Yes| E["Allow reviewed global app access"]
    E --> F["Monitor drift, failover and exception expiry"]
    F --> B
```

## FD-RS02 — ProductionInfrastructure

[Phase plan](01_ProductionAndSecurity/Phase2_ProductionInfrastructure_P1_Required/plan.md)

```mermaid
flowchart TD
    A["Measured target and approved account contract"] --> B["Validate IaC and create reviewable plan"]
    B --> C{"Placement, evidence and authority ready?"}
    C -->|No| D["Keep apply blocked; continue local engineering"]
    C -->|Yes| E["Apply and deploy the verified immutable digest"]
    E --> F{"Readiness and canary pass?"}
    F -->|No| G["Compatible rollback; retain user state"]
    F -->|Yes| H["Record actual resources and release evidence"]
```

## FD-RS03 — ArtifactSigning

[Phase plan](01_ProductionAndSecurity/Phase3_ArtifactSigning_P1_Required/plan.md)

```mermaid
flowchart TD
    A["Build and test exact immutable digest"] --> B["Attach approved signature and provenance"]
    B --> C["Verify digest, identity and release policy"]
    C --> D{"All trust checks pass?"}
    D -->|No| E["Block promotion and execution"]
    D -->|Yes| F["Deploy the same verified digest"]
    G["Trust rotation or revocation"] --> C
```

## FD-RS04 — SecurityLogGovernance

[Phase plan](01_ProductionAndSecurity/Phase4_SecurityLogGovernance_P1_Required/plan.md)

```mermaid
flowchart TD
    A["Current operator and log-class obligations"] --> B["Minimise and redact security events"]
    B --> C["Protected collection with integrity and gap checks"]
    C --> D{"Collector healthy and policy satisfied?"}
    D -->|No| E["Bounded spool or declared sensitive-action block"]
    D -->|Yes| F["Retain by class; audit retrieval and holds"]
    F --> G["Expire only when policy permits"]
```

## FD-RS05 — SharedBoundaryGeneralisation

[Phase plan](02_MapGeometryAndCoverage/Phase5_SharedBoundaryGeneralisation_P1_Required/plan.md)

```mermaid
flowchart TD
    A["Canonical polygon release"] --> B{"Valid display coverage group?"}
    B -->|No| C["Quarantine or measured unsimplified fallback"]
    B -->|Yes| D["Simplify shared arcs consistently by zoom"]
    D --> E["Clip and quantise compatible tile derivatives"]
    E --> F{"Common-edge and visual checks pass?"}
    F -->|No| C
    F -->|Yes| G["Publish display derivative; canonical topology unchanged"]
```

## FD-RS06 — CircleAreas

[Phase plan](02_MapGeometryAndCoverage/Phase6_CircleAreas_P2_Extension/plan.md)

```mermaid
flowchart TD
    A["Circle centre and radius in metres"] --> B["Validate semantic envelope and error policy"]
    B --> C{"Entire circle covered and within bounds?"}
    C -->|No or unproved| D["Reject with useful diagnostic"]
    C -->|Yes| E["Save semantic revision and derived display polygon"]
    E --> F["Edit or export without losing circle identity"]
```

## FD-RS07 — GuidedNavigationAndRerouting

[Phase plan](03_RoutingExtensions/Phase7_GuidedNavigationAndRerouting_P2_Extension/plan.md)

```mermaid
flowchart TD
    A["User starts foreground navigation"] --> B["Validate consent and GPS fix quality"]
    B --> C{"Usable fix?"}
    C -->|No| D["Show poor-signal or permission state"]
    C -->|Yes| E["Match progress on pinned path"]
    E --> F{"Confident off-route and cooldown passed?"}
    F -->|No| B
    F -->|Yes| G["Calculate covered current-policy route"]
    G --> H["Accept only current session generation; new path revision"]
    H --> B
```

## FD-RS08 — AdvancedAutocomplete

[Phase plan](04_SearchAndAddressing/Phase8_AdvancedAutocomplete_P2_Extension/plan.md)

```mermaid
flowchart TD
    A["Typed or IME-completed query"] --> B["Exact PIN or coordinate dispatch"]
    B --> C["Bounded prefix query against owned index"]
    C --> D["Current coverage and authorised projection"]
    D --> E{"Response still matches query generation?"}
    E -->|No| F["Discard obsolete result"]
    E -->|Yes| G["Accessible ranked suggestions"]
    H["Prefix index unavailable"] --> I["Explicit fallback to core submit search"]
```

## FD-RS09 — BoundedStopOptimisation

[Phase plan](03_RoutingExtensions/Phase9_BoundedStopOptimisation_P2_Extension/plan.md)

```mermaid
flowchart TD
    A["Bounded stops and frozen objective"] --> B["Build directed compatible legal matrix"]
    B --> C{"Small exact range?"}
    C -->|Yes| D["Exact dynamic programming"]
    C -->|No, at most 50| E["Time-bounded labelled heuristic"]
    D --> F["Validate resulting covered path legs"]
    E --> F
    F --> G["Return method, objective, feasibility and new path revision"]
```

## FD-RS10 — IncrementalOSMUpdates

[Phase plan](05_DataUpdates/Phase10_IncrementalOSMUpdates_P2_Extension/plan.md)

```mermaid
flowchart TD
    A["Verified snapshot and compatible replication state"] --> B["Acquire next ordered diff"]
    B --> C{"Continuous and verified chain?"}
    C -->|No| D["Stop catch-up; resnapshot safely"]
    C -->|Yes| E["Apply in inactive state with checkpoint"]
    E --> F["Rebuild and QA graph, tiles, search and bindings"]
    F --> G["Activate compatible manifest only"]
```

## FD-RS11 — RoutingEngineComparison

[Phase plan](06_EvaluationAndResearch/Phase11_RoutingEngineComparison_P2_Evaluation/plan.md)

```mermaid
flowchart TD
    A["Same source sample, corpus and machine class"] --> B["Build pinned candidate engines"]
    B --> C{"Required legality and capabilities pass?"}
    C -->|No| D["Record unsupported or failing candidate"]
    C -->|Yes| E["Measure latency, resources and update cost"]
    E --> F["Compare with explicit objective differences"]
    F --> G["ADR only; production switch requires separate proof"]
```

## FD-RS12 — AlgorithmReferenceBenchmarks

[Phase plan](06_EvaluationAndResearch/Phase12_AlgorithmReferenceBenchmarks_P3_Research/plan.md)

```mermaid
flowchart TD
    A["Known directed weighted fixtures"] --> B["Independent exact tiny-graph oracle"]
    B --> C["Run equivalent supported algorithm variants"]
    C --> D{"Legality and objective agree?"}
    D -->|No| E["Reject result and preserve failing seed"]
    D -->|Yes| F["Measure preprocessing, customisation and query costs"]
    F --> G["Research conclusion; no automatic production adoption"]
```

## FD-RS13 — DIGIPINLookup

[Phase plan](04_SearchAndAddressing/Phase13_DIGIPINLookup_P3_Optional/plan.md)

```mermaid
flowchart TD
    A["Explicit DIGIPIN or coordinate input"] --> B["Validate pinned official format and extent"]
    B --> C["Local encode or decode"]
    C --> D["Apply independent platform coverage policy"]
    D --> E{"Supported and permitted?"}
    E -->|No| F["Typed invalid or out-of-coverage state"]
    E -->|Yes| G["Show labelled digital cell reference; postal PIN stays separate"]
```

## FD-RS14 — TwoWheelerRoutingProfiles

[Phase plan](03_RoutingExtensions/Phase14_TwoWheelerRoutingProfiles_P2_Extension/plan.md)

```mermaid
flowchart TD
    A["Explicit motorcycle or scooter request"] --> B{"Pinned capability and reviewed profile available?"}
    B -->|No| C["Unsupported mode; no silent fallback"]
    B -->|Yes| D["Apply legal profile, controls and coverage"]
    D --> E["Calculate and identify exact mode/profile revision"]
    E --> F["Save new path revision if accepted"]
```

## FD-RS15 — DetailedTileCoverage

[Phase plan](02_MapGeometryAndCoverage/Phase15_DetailedTileCoverage_P1_Required/plan.md)

```mermaid
flowchart TD
    A["Reference-complete buffered source"] --> B["Classify coarse context and detailed layers"]
    B --> C["Build detailed display within approved coverage"]
    C --> D["Serve immutable archive or admitted dynamic source"]
    D --> E{"Decoded border, hole and direct-client checks pass?"}
    E -->|No| F["Reject candidate; keep active release"]
    E -->|Yes| G["Publish declared India-detail profile"]
```
