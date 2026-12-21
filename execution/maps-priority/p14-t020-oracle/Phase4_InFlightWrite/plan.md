# Phase 4 — in-flight write replay drill

History: the run of 20 December, judged with the policy run. Withdrawn 21 December 2026 with the policy;
Phase5_OneEngineReplica holds the current drill.

Run the drill with the pre-selected 362 s edge kill and the 361.9–362.2 s write volley, then judge it against the
existing policy run `20261219T075900Z` (whose validation remains `Phase3_Drill/validation.md`):

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T020 --seconds 900
python3 execution/maps-priority/p14-t020-oracle/record.py <DRILL_RUN> 20261219T075900Z --check
```

The controller exits 2 by design (K7). If the connection drops: `p14_oracle.py --procedure P14-T020 --resume <RUN>`.
Do not rerun the policy run. Do not edit `Phase3_Drill/validation.md`.
Recording (`record.py` without `--check`) and ledger updates are left to the reviewer.
