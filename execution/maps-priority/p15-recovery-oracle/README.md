# P15 recovery and edge procedures on Oracle staging

Prepared 17 December 2026 while the P14-T007 soak held the Maps VM. **No run has been made and the VM was not contacted.**
The shared trackers (`CURRENT-LEDGER.json`, `execution/STATE.json`, `PROGRESS.md`) are untouched.

| Ledger row | Original procedure ([OG30 validation](../../../phased-plan/06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md)) | Phase | Can it pass on staging today? |
|---|---|---|---|
| P15-T031 | PITR lost security updates keep protected serving fenced | [Phase3](Phase3_SecurityRestore/plan.md) | No: needs R1, R4, R5, R6, R11 |
| XC-T020 | Restore user state with identity and graph compatibility | [Phase3](Phase3_SecurityRestore/plan.md) | No: needs R1, R4, R6 (and R5 for publication/control) |
| P15-T011 | Full environment restore measures RTO | [Phase4](Phase4_EnvironmentRestore/plan.md) | No: needs R3 and a timed run; R1 and R2 are settled; identity backup part blocked (R10) |
| P15-T030 | Final recovery repeats critical journeys with current user edits | [Phase4](Phase4_EnvironmentRestore/plan.md) | No: runs last, after every other core row (its own precondition) |
| P15-T020 | DNS, TLS, proxy base path and certificate renewal | [Phase5](Phase5_EdgeTLS/plan.md) | Probes and renewal: yes. Alert: no (R8). Invalid TLS: needs R9 |

Phases, in dependency order:
1. [Phase1_Tooling](Phase1_Tooling/plan.md) — done: the staging restore steps, the VM probe, the recorder, the edge drill;
   unit tests and 27/27 planted defects killed.
2. [Phase2_Rehearsal](Phase2_Rehearsal/plan.md) — bounded engineering rehearsals on staging. Rehearsal 1 (18 Dec 2026)
   fixed the public paths, measured an 8.6 s restore, fixed three tooling faults and found F9 (journal key). Rehearsal 2
   waits on R11. Not a run of record.
3. [Phase3_SecurityRestore](Phase3_SecurityRestore/plan.md) — the run of record for P15-T031 and XC-T020.
4. [Phase4_EnvironmentRestore](Phase4_EnvironmentRestore/plan.md) — P15-T011, then P15-T030 last.
5. [Phase5_EdgeTLS](Phase5_EdgeTLS/plan.md) — P15-T020. Independent of 2-4; it needs only the VM free.

Tools:
- [`scripts/recovery/staging_restore.py`](../../../scripts/recovery/staging_restore.py): each drill step, one receipt each.
- [`scripts/recovery/drill_vm.py`](../../../scripts/recovery/drill_vm.py): the VM-side probe (seed, revoke, matrix).
- [`record.py`](record.py): the recorder; [`bounds.json`](bounds.json): the frozen bounds.
- [`scripts/deploy/edge_drill.py`](../../../scripts/deploy/edge_drill.py): P15-T020's public probes and judges.

Decisions and evidence: [DECISIONS.md](DECISIONS.md). Pitfalls applied: CP-037 (inputs checked against recorded
decisions first), CP-066 (each mutant's `expect` names its test), CP-113 (mutate.py alone in the checkout), CP-115
(the unit tests feed recorded shapes, so Phase 2 runs every real remote script once before the run of record).
