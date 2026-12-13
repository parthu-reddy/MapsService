# Phase 2 checklist

- [ ] Full rated run on the VM; report.json retained under evidence/P13/P13-T011/oracle-runs/.
  - 20261213T094311Z: stopped at baseline (generator duration cap), fixed.
  - 20261213T094627Z: 23/25; route interference +28% caused by a Valhalla CPU-state shift that began before the
    candidate and persisted into recovery (O3). Not passed.
  - 20261213T120407Z (after D8): 24/25; interference passes; readiness failed in the first 14 s after a deploy
    (cold gateway at its 1-CPU cap) → D9. Not passed.
- [ ] Independent review of every assertion; record via the batch tools if all pass.
- [ ] mistakes_and_improvements.md.
