# Phase 2 checklist

- [x] Full rated run on the VM; report.json retained under evidence/P13/P13-T011/oracle-runs/.
  - 20261213T094311Z: stopped at baseline (generator duration cap), fixed.
  - 20261213T094627Z: 23/25; route interference +28% caused by a Valhalla CPU-state shift that began before the
    candidate and persisted into recovery (O3). Not passed.
  - 20261213T120407Z (after D8): 24/25; interference passes; readiness failed in the first 14 s after a deploy
    (cold gateway at its 1-CPU cap) → D9. Not passed.
  - 20261213T140345Z (after D9, started 3 min after the deploy): **all 25 assertions pass**; validation.md checks
    hold (passed, not engineering-only, no errors, cleanup removed, baseline ≥ 1800 s and ≥ 369 000 offers, rows = offers
    in every stage).
- [x] Independent review of every assertion; record via the batch tools if all pass. `record.py` re-derived every
      stage from the raw rows and recorded it: ledger 484/507 ([receipt](../../../../evidence/P13/P13-T011/manifest.json)).
- [x] [mistakes_and_improvements.md](../mistakes_and_improvements.md).
