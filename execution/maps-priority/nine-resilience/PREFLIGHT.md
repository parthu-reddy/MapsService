# Nine resilience procedures — delivery preflight (26 November 2026)

Baseline: MapsService `main` `d80ddfb68`. Frozen ledger 467/507 scoped, 128/168 delivery, 40 open
(`BASELINE-LEDGER.json`, SHA-256 `fed9bf58…0532b`). `acceptance_batch.py --plan` → `preflight_valid` (exit 0).
No source, data-rights, workload-budget, deployment or production readiness is claimed.

## Why these nine

The previous batch rejected P08-T041, XC-T002, P09-T029 and P14-T019 because product pieces were absent. AGENTS.md
says a missing implementation on an authorised branch is work for the implementing agent, so they are ready. Older
"Java-linked composition missing" decisions on P12-T030, P15-T015 and P15-T021 predate the owned combined
Caddy/Java Identity/ApiGateway/Go edge/PostGIS stack. That stack now exists (`p15-t005-derivatives/harness/stack.py`).

| Order | Scenario | Missing product work (verified in source) | Shares |
|---|---|---|---|
| 1 | P08-T041 | No product caller of `access.Store.Dispatch` (`internal/access/mutation.go:114`); no consumer of `spatial.mutation_outbox` | consumer |
| 2 | XC-T002 | Same consumer; delayed/replayed publication events across two edge replicas | consumer, replicas |
| 3 | P09-T029 | Edge mounts only public routing (`internal/edge/routing.go`); editor route calculation is not mounted behind Java | route admission |
| 4 | P14-T019 | `internal/routing/analysis.go` has anonymous per-operation budgets only; no Java-scoped client budgets mounted | route admission |
| 5 | P10-T043 | Needs a G2 graph build/activation with changed controlled edge IDs; compiler already binds graph context | graph tooling |
| 6 | P12-T030 | Harness: restart edge/PostGIS/cache/engine around persisted journeys | journeys |
| 7 | P15-T015 | Two edge replicas + two job workers with readiness/drain deadlines behind Caddy | replicas |
| 8 | P15-T021 | Recorded per-hop deadline/retry/breaker policy; Docker network partition/delay injection | journeys |
| 9 | P15-T012 | Recovery security fence plus lost-revocation/withdrawal reconciliation; isolated restore | journeys |

## Not selected, with the exact reason

| Scenario | Reason |
|---|---|
| P15-T031, XC-T020 | Both preconditions or expectations name an **adopted RPO/RTO**. None is recorded (searched `docs`, `phased-plan`, `contracts`). User decision. |
| P15-T024 | Machine-credential lifecycle needs MC-01 decision D08 (`docs/integration/java-identity-gateway/09-JAVA-AGENT-RESPONSE.md:177`, Pending). |
| P14-T004–T007, T017, T018, T020, T021, T023; P15-T011 | Rated tier, representative workload or budget (G-PRODUCTION-WORKLOAD-BUDGET open). |
| P15-T030 | Needs full core predecessor closure. |
| P15-T020 | Needs an external host/base path and a certificate-renewal environment. |
| P13-T011 | Deferred by the user as MAPS-VAL-001 until remaining Maps procedures finish. |
| P05-T028, XC-T011, P11-T008/T009, XC-T026 | User-scoped deferrals. |
| P13-T025/T028, P15-T007, P12-T029, P15-T025, P15-T001/T002/T008/T023/T026 | Admitted source/QA chain, staging, browser product review or integrated acceptance, as recorded. |

## Pitfalls applied

CP-037 (decisions checked first), CP-046 (meet preconditions on the required composition), CP-048 (no edits to
hashed reports after recording; previous batches' harness files imported unchanged), CP-049 (refusal equals
unknown-ID answer for every authority-loss cause), CP-050 (every oracle asserted).

## Runtime

Owned Compose project `maps-review-javacombined`, fresh volumes, `heavy_concurrency=1`. Previous batches' harness
files are imported, never edited.
