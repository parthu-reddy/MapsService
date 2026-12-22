# Phase 2 lessons (local part, 22 December 2026)

The phase is not finished: the calibration, the full run and V2 are open.

- **A changed field had a reader the plan did not name.** The drill's Cloudflare check compared a decoded hash with the
  tile case's hash, which became the compressed one. It would have reported every hot tile as wrong. Before changing what
  a field means, list its readers, not only the readers of the name being deleted.
- **A planted defect survived.** The tool's "size unknown" path was tested only with every size present or every size
  missing. With one tile in two unsized, counting unknown as zero went unnoticed until that case was added.
- **A background shell ignores SIGINT.** The deploy suite started with `&` failed
  `test_contract_fixture_runs_the_production_client_ip_directives` (exit 0, not 130). It passes in the foreground. Run
  signal tests in the foreground.
- **Figures from old runs still come from their rows.** Reports before this change hold no tile sizes, so
  `tile_latency.py` reads the row field for them. A run with neither reports the check cost as `unavailable`.
- **The old P14-T005 run can no longer be re-derived** by the recorder: its report holds no tile sizes. That result was
  already out of date and needs a rerun.
- **A passing test had stopped testing its subject.** "A tile over 2 MiB is still read whole" used a tile of one repeated
  byte. Once tiles came compressed it was a few KiB, and the test passed under a 2 MiB cap. It now uses random bytes,
  and fails under that cap. When an input's encoding changes, rerun the planted defect behind every size test.
- **The fix for that reader was itself broken.** `finish()` was changed to read `ready`, which it does not have. Its
  `except Exception` turned the `NameError` into an `error_kind`, so every P14-T017 drill would have lost its Cloudflare
  check. The test called `cloudflare_check` directly. Review caught it. Test the caller that passes the value, on each
  route into it (`main` and `--resume`), and check edited files for undefined names.
- **A load generator on the measured host can be most of the measurement.** Its check cost about 60 ms of map p95. Measure the generator's own CPU
  before optimising the service.
