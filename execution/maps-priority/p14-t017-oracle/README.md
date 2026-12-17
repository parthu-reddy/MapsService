# P14-T017 on Oracle staging — cache failure and stampede do not overwhelm the databases

Original procedure ([OG28 validation](../../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md)):
- **Precondition:** fallback limits and the rate-limited refill strategy are frozen; the cache can fail.
- **Step:** drop the cache and synchronise many hotspot misses during rated traffic.
- **Pass:**
  - equivalent answers stay correct within admission capacity; excess work is shed explicitly;
  - a connection/retry flood cannot collapse the database, and recovery mixes no private and public cache entries.
- **Evidence:** `evidence/P14/P14-T017/manifest.json` and `evidence/P14/P14-T017/cache-stampede-drill.json`.

Inputs taken as given (earlier records):
- **Rated traffic:** the adopted small_pilot workload (`config/operator/production-workload.v1.json`), as P14-T005 passed
  it for 30 minutes (run 20261215T104510Z), six capped shards on the staging VM, users 481–486.
- **No separate generator host** (H28-GEN); the Food Delivery VM is never used.

Phases, in dependency order:
1. [Phase1_Tooling](Phase1_Tooling/plan.md): the drill in the one generator and controller, the VM-side cache drill, the
   recorder, tests and planted defects. No VM.
2. [Phase2_Calibration](Phase2_Calibration/plan.md): one bounded run (600 s measured) with the same three drills at the
   same fractions: checks the tooling live and dry-runs the recorder with `--scaled`.
3. [Phase3_Drill](Phase3_Drill/plan.md): the 1,500 s run of record, recorded whatever its result.

Tools: [record.py](record.py). Controller: `scripts/performance/p14_oracle.py --procedure P14-T017`. VM side scripts:
`scripts/performance/cache_drill.py` (drop + database readings), `soak_sampler.py`, `stress_guard.py` (from P14-T006).

Decisions: [DECISIONS.md](DECISIONS.md), K1–K10. Pitfalls applied: CP-109, CP-112, CP-113, CP-115, CP-117, CP-118,
CP-119, CP-120.

**VM access.** No run, probe or ssh until the P14-T007 session says the VM is clear.
