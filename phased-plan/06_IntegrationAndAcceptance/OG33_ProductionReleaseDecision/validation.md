# OG33 — Detailed validation

**Execution status:** P15-T027 passes its expressly permitted blocked-launch review; P15-T028 passes its declared local canary/rollback procedure. Full work-package/staging/production acceptance remains open.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P15-W06 | Concrete release artefacts reviewable; deployment authority and real environment supplied before launch | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P15-T027](#p15-t027) — Staging readiness and production canary remain distinct | data_quality | P15-W06 |
| [P15-T028](#p15-t028) — Canary detects ACL correctness and rollback beyond latency | recovery | P15-W06 |

## Reproducible procedures

<a id="p15-t027"></a>
### P15-T027 — Staging readiness and production canary remain distinct

**Status:** passed in the original absent-authority blocked-launch review branch; [reviewed evidence](../../../evidence/P15/scenarios/P15-T027/manifest.json). **Category:** data_quality. **Stable milestone:** P15. **Work:** P15-W06. **Coverage:** R23, R24, R25, U45, U46, U47.

**Preconditions**

- Staging dossier exists; production authority/environment/secrets/DNS may still be absent.

**Procedure**

1. Prepare reviewable artefacts, canary plan and triggers; inspect launch state before/after actual authorised activation.

**Observable pass assertions**

- Without deployment authority, state stays ready-for-review/blocked-launch without claiming production success.
- Production validation requires actual authorised canary telemetry/critical journeys; staging pass is separately labelled.

**Planned evidence**

- `Planned: evidence/P15/P15-T027/manifest.json`
- `Planned: evidence/P15/P15-T027/go-live-gates.json`

<a id="p15-t028"></a>
### P15-T028 — Canary detects ACL correctness and rollback beyond latency

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T028/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W06. **Coverage:** R14, R19, R23, R24, R32, U30, U38, U45, U48.

**Preconditions**

- Canary probes include source/release/route/metadata/permission assertions and known rollback set.

**Procedure**

1. Inject incorrect path/private field/stale release as separate canary failures.

**Observable pass assertions**

- Any mandatory correctness/ACL breach stops promotion despite healthy latency/HTTP200.
- Measured rollback restores compatible service and current user data; failure evidence is retained.

**Planned evidence**

- `Planned: evidence/P15/P15-T028/manifest.json`
- `Planned: evidence/P15/P15-T028/canary-correctness-rollback.json`

## Participating procedures owned elsewhere


## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.
