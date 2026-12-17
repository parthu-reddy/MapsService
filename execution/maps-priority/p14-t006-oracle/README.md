# P14-T006 on Oracle staging — step stress, saturation, backpressure and recovery

Original procedure ([OG28 validation](../../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t006)):
- **Precondition:** the baseline rated workload and the safe test-environment limits are frozen.
- **Step:** raise the open arrival rate to saturation, hold it briefly, then return to the baseline.
- **Pass:**
  - queue, in-flight and connection limits stay bounded, and 429/backpressure is explicit;
  - latency and resource use recover to the adopted baseline within the recorded budget;
  - no acknowledged write is lost and no private response is mixed.
- **Evidence:** `evidence/P14/P14-T006/manifest.json` and `evidence/P14/P14-T006/step-stress-recovery.json`.

Inputs taken as given (earlier records):
- **Baseline:** the adopted workload `config/operator/production-workload.v1.json` (small_pilot: 200 logical tiles/s plus
  20 dynamic/s, 25 actors) with the adopted budgets. It passed for 30 minutes as P14-T005 (run 20261215T104510Z).
- **Generator placement:** capped shards on the staging VM, as in P14-T005 and P14-T007. There is no separate generator
  host (H28-GEN), and the Food Delivery VM is never used.
- **Load users:** seeded Dev customers 481–490 (P14-T004 E5).

Phases, in dependency order:
1. [Phase1_Tooling](Phase1_Tooling/plan.md):
   - the stepped schedule in the one generator and the one controller;
   - the safety guard;
   - the recorder;
   - tests and planted defects.
   This phase needs no VM.
2. [Phase2_Calibration](Phase2_Calibration/plan.md): one bounded 264 s run on staging with every step scaled by 1/5. It
   checks the tooling live, measures the guard's headroom and generator lag at 2.5x, and dry-runs the recorder.
3. [Phase3_StepStress](Phase3_StepStress/plan.md): the 1,320 s run of record, recorded by the recorder whatever its
   result.

Tools: [record.py](record.py), the recorder. The controller is `scripts/performance/p14_oracle.py --procedure P14-T006`.

Decisions: [DECISIONS.md](DECISIONS.md), T1–T12. Pitfalls applied: CP-110, CP-112, CP-113, CP-115, CP-117, CP-118,
CP-119, CP-120.

**VM access.** No run, probe or ssh until the P14-T007 eight-hour soak is recorded and its session says the VM is clear.
