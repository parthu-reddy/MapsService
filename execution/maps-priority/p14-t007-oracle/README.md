# P14-T007 on Oracle staging — eight-hour soak

Original procedure ([OG28 validation](../../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t007)):
- **Precondition:** a representative fixed workload, rotating valid actors, and disk and memory budgets exist.
- **Step:** run an eight-hour soak with periodic critical-journey and correctness probes.
- **Pass:**
  - memory, scratch disk, connections, queues and retry state show no unexplained unbounded growth;
  - full-window error, latency and invariant results are preserved;
  - a shorter test cannot be labelled an eight-hour soak.
- **Evidence:** `evidence/P14/P14-T007/manifest.json` and `evidence/P14/P14-T007/eight-hour-soak-report.json`.

Inputs taken as given (user and earlier records):
- The adopted workload `config/operator/production-workload.v1.json` (small_pilot: 200 logical tiles/s plus 20 dynamic/s,
  25 actors), passed for 30 minutes as P14-T005 (run 20261215T104510Z, commit 901fa1dbe).
- Generator placement: on the staging VM in capped shards, exactly as P14-T005 (user, 14 Dec 2026). No separate generator
  host exists ("I don't have 'OCI VM' for now", 16 Dec 2026), and the Mac's link measured 4-27 Mbps (P14-T004 E15).
- Load users: seeded Dev customers 481-486 (user, 14 Dec 2026; P14-T005 D13).

Phases, in dependency order:
1. [Phase1_Tooling](Phase1_Tooling/plan.md): the soak procedure in the one controller and generator, the slow sampler,
   streamed rows, resume after a dead controller, the recorder; tests and planted defects.
2. [Phase2_Calibration](Phase2_Calibration/plan.md): bounded 20-minute runs on staging (three were needed), cut off and resumed on purpose;
   measure evidence size, transfer, read-back time, generator memory and database bytes per write; dry-run the recorder.
3. [Phase3_Soak](Phase3_Soak/plan.md): the eight-hour run of record, recorded by the recorder, whatever its result.

Tools: [record.py](record.py) (the recorder) and [calibrate.py](calibrate.py) (Phase 2 items 1-4 and the measurements).

Decisions: [DECISIONS.md](DECISIONS.md). Pitfalls applied: CP-095, CP-110, CP-112, CP-113, CP-115, CP-117, CP-118.
