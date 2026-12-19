# Pass criteria (fixed before the B run)

P14-T023 passes when all of these hold:
1. A's receipt, submitted for B, is refused with `stale_serving_inputs` naming the changed files, and the decision is
   retained with the receipt's SHA-256.
2. An unchanged-input candidate is not refused as stale (no rerun forced): no `stale_*` reason when the evaluated files
   are the ones the receipt bound.
3. The evaluator's guards each fail on a planted defect (`mutations.json`).
4. The workload runs on B with the pins deployed equal to the repository's, and both runs are retained unchanged.
5. B's gate is decided from B's own run only: eligible if the B run passes the P14-T005 re-derivation, otherwise the gate
   stays blocked. Either outcome satisfies "B needs current evidence or the gate remains blocked"; a failed B run is
   reported as failed, and whether P14-T023 is then accepted is the coordinator's decision.

B run judgement: exactly P14-T005's (`record.py --check`: 1,800 s after a 30 s warm-up, the adopted mix, every offer
correct, the `workloads.v1.json` budgets as D24/D25 state, D25 geography, cleanup leaves 0, 15 assertions).

Verification commands:
```bash
python3 -m unittest tests.contract.test_benchmark_evidence
python3 scripts/testing/mutate.py execution/maps-priority/p14-t023-oracle/mutations.json --out evidence/P14/P14-T023/mutations
python3 execution/maps-priority/p14-t023-oracle/record.py --check
```
