# P14-T023: a post-tuning load result cannot reuse the old proof

Original procedure (phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t023):
- **Precondition:** a rated or soak run passed on version A; tuning then changed code, DB plan or cache configuration to B.
- **Steps:** submit the A evidence as the B final capacity result; run the impacted final workload on B and retain both runs.
- **Pass:** A is rejected as stale for the changed inputs; B needs current evidence or the gate remains blocked. No rerun
  is forced when input hashes and applicability genuinely did not change.

Versions:
- **A:** P14-T005 rated run `20261215T104510Z`, receipt `evidence/P14/P14-T005/manifest.json` (`passed`).
- **B:** the repository's serving files and the images deployed on Oracle staging at the time of this work.

Steps:
1. Extend the owning evaluator `scripts/performance/benchmark_evidence.py` with a `p14_rated_capacity` scope that judges a
   real run receipt against the candidate's files on disk. Contract tests, and each new guard shown failing on a planted
   defect (`scripts/testing/mutate.py`).
2. Submit A's real receipt for B and retain the decision. Retain the unchanged-input decision too.
3. Check the VM is healthy and idle and the pins deployed are the repository's.
4. Run P14-T005's rated command unchanged: `python3 scripts/performance/p14_oracle.py --procedure P14-T005 --seconds 1800`.
5. Judge B with the existing re-derivation (`p14-t005-oracle/record.py <run> --check`), write B's run receipt, submit it
   to the evaluator, and write the P14-T023 receipt. `CURRENT-LEDGER.json`, `STATE.json` and `PROGRESS.md` are not edited.
