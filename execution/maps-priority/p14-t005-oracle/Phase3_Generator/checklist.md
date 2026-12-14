# Phase 3 checklist

- [x] Review the existing tests for mixed-public-load and p13_oracle; map each new assertion to the coverage they
      already have. Coverage maps head `tests/performance/p14-load.test.mjs` and `test_p14_oracle.py`; the shared
      merge, sampler and generator script stay tested once, through `oracle_load` in `test_p13_oracle.py`.
- [x] Mix scheduler: one shared schedule across shards, per-endpoint accounting; tests at the real lengths (CP-112).
      `assignment` over 220 × 1860 offers: six shards partition the single schedule and each user stays with its
      shard. The controller's shard configurations are accepted at 150 s and 1800 s.
- [x] Response validators for each endpoint; tests with recorded real answers.
      `tests/performance/fixtures/p14-live-answers.json` (recorded twice with `--record-answers`, cleanup to 0 each
      time). All 15 endpoints accept the live answers, and a wrong but plausible answer fails each one.
- [x] p14_oracle.py with a bounded `--seconds`; refactor the code shared with P13 and rerun the P13 tests.
      Four bounded 150 s live runs (D22). The last runs found and fixed three generator defects: the body cap, setup
      against `AREA_BUSY`, and the keeper look-ahead. Cleanup left 0 every time. The service itself saturates at the
      full rate, which is Phase 4's subject.
- [x] `mistakes_and_improvements.md` once the phase is done.

Validation (validation.md):
1. `node --test tests/performance/*.test.mjs` (20 pass) and `python3 -m unittest discover -s tests/performance` (62 OK),
   here and in a clean worktree without `evidence/` or `node_modules` (CP-110).
2. Covered by the rated-length partition test in `p14-load.test.mjs`.
3. 21 planted defects killed on their intended tests (`tests/performance/mutations/p14_phase3.json`; reports under
   `evidence/P14/P14-T005/mutations/phase3*`): dropped endpoints, wrong answers counted as correct (tile, postal,
   route, point, search, relation), unreported unsent offers, redaction, scrubbing, evaluator weakening, the body
   cap, setup waiting and the keeper look-ahead.
