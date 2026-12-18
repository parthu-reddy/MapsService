# Phase 2 validation

Run id: the bounded run in `evidence/P14/P14-T006/generator-runs/`. All of the following must hold, read from the files.

1. `report.json`:
   - `procedure == "P14-T006"`, `stage == "bounded"`, `seconds == 264`;
   - `steps == [[30,1],[60,1],[24,1.5],[24,2],[36,2.5],[120,1]]`;
   - `errors == []`, `cleanup == "removed"`;
   - every controller assertion is true.
2. `report.guard`:
   - `started`, with ≥ 12 services;
   - `tripped == []` and `stopped`;
   - `memory_available_min` and `disk_available_min` are recorded, each above its floor.
3. `report.soak_samples`: `in_window >= 25`, `max_gap_s <= 30`, `errors == 0`.
4. Offers and probes:
   - stage `offered == rows == 84,480`, that is 220 × (30 + 60 + 36 + 48 + 90 + 120);
   - ACL probes == 289 (shards 0–8: 29 each; shard 9: 28), none answered 2xx;
   - the read-back has `lost == 0` and is `complete`.
5. `python3 execution/maps-priority/p14-t006-oracle/record.py RUN --check --scaled` exits 0 and its summary lists all
   15 gates.
6. Recorded in Phase2_Calibration/checklist.md:
   - the 2.5x step's maximum dispatch lag and `unsent_generator_late`;
   - host busy at 2.5x;
   - the guard's lowest memory and disk.
   A non-zero `unsent_generator_late` at 2.5x is reported to the user (H28-GEN) before Phase 3.
