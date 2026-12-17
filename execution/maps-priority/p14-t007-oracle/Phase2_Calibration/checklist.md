# Phase 2 checklist

- [x] VM headroom and no other load run active (disk, memory, `docker ps`, `/opt/maps/*/runs`).
- [x] Bounded run started under caffeinate; controller killed in the stage; `--resume` finished it.
- [x] Controller assertions all true (or each failure explained and fixed in tooling, then rerun).
- [x] Measurements recorded in DECISIONS (S13) with the run id.
- [x] `record.py RUN --check --scaled` accepts the run; growth and hourly tables look as designed.
- [x] Phase3_Soak/validation.md numbers completed (database bytes-per-write bound) and committed before the soak.

Runs: 20261217T034122Z (failed item 4), 20261217T041043Z (failed item 4), 20261217T044518Z (items 1-5 hold; one late
offer). Facts from `calibrate.py`: evidence/P14/P14-T007/calibration-<run>.json. Decisions S13, S14, S16 and S17.
