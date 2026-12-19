# Phase 1 checklist

- [x] Read the five ledger rows, OG30 plan/checklist/validation, AGENTS.md, COMMON-PITFALLS (CP-037, CP-066, CP-113,
      CP-115), INPUT-DECISIONS, Phase 11 backup tooling, the nine-resilience restore harness and the edge recovery code.
- [x] `staging_restore.py`, `drill_vm.py`, `record.py`, `bounds.json`, `edge_drill.py` written.
- [x] Tests: `test_staging_restore.py` (14), `test_p15_recovery_record.py` (7), `test_edge_drill.py` (8). The whole
      `tests/deploy` suite: 298 tests, OK (7 skipped), 17 Dec 2026.
- [x] Planted defects: first run 23/25 killed (`evidence/P15/recovery-oracle/mutations/20261217T-prep/`). Survivors were
      real gaps: no test had 3 of 4 scopes open, and the only leak case was also caught by its status. Both cases
      added; second run 25/25 killed (`.../20261217T-prep-2/`). After the registry fix (lessons) two more mutants were added;
      third run 27/27 killed (`.../20261217T-prep-3/mutations.json`; evidence is git-ignored, so this line is the record).
- [x] The log parser in `SCOPES_SCRIPT` was run locally against sample slog text lines (the edge uses slog's default text
      format, not JSON: no `slog.SetDefault` in `cmd/maps-edge`).
- [x] `mistakes_and_improvements.md` written.
