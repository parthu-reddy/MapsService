# Phase 2 validation

- The calibration report has `errors == []`, `build_cleanup == {folder: 0, containers: 0}`, and its build drill shows
  the candidate started once, exited 0 with `status: built`, `activated: false`, under caps cpu.max `100000 100000` and
  memory.max 4,294,967,296, with workspace peak ≤ 20 GiB.
- `p14_oracle.build_seconds()` returns the run length once `candidate_timeout_s` is set, and the controller then
  accepts `--seconds` equal to it.
