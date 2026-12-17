# Phase 1 (tooling): mistakes and improvements

Observed 16–17 December 2026. Pitfalls: CP-113, CP-115, CP-117, CP-118, and CP-119 (new).

## Mistakes

1. **The recorder compared a generator with a tuple, so it refused every run.**
   - What happened: its report-versus-rows agreement check could never be equal.
   - How it was caught: the first synthetic-run test, before any live use.
   - Fix: build a tuple on both sides.
2. **Byte series kept the 10% relative tolerance, which hid scratch-disk growth.**
   - What happened: the planted 1,536 MiB growth survived as `byte_series_tolerate_ten_percent`.
   - Fix: byte series now take only the absolute floor (S11).
3. **A planted lock defect hung the suite past `mutate.py`'s 1,200 s timeout, and `mutate.py` crashed.**
   - What happened: the resume test exercised a real wait. The file was restored, but the run reported nothing.
   - Fix: the test now fakes Run, wait_stage, close and fail, and each mutation targets its own test class.
4. **The first placement of the start-stall mutant survived (17 Dec).**
   - What happened: it repeated the O(n) count before `start` was set, where the lag clock cannot see it. The real
     defect ran after `start`.
   - Fix: re-placed after `start` it is killed (161–208 ms against the 60/100 ms bound). A survivor is a placement
     question before it is a test question.
5. **I deleted the surviving mutant's evidence folder (`20261217T065615Z-start`) while clearing failed scaled-window
   attempts.** Only DECISIONS S20 records it now. Clear evidence by exact name, never by a broader sweep.
6. **The full parallel node suite failed once in two runs, on the P14-T004 shard test** (51 offers unsent under CPU
   contention; it passed on the other run). That test is not this unit's; it was reported to the P14-T004 session.

## Improvements

- Every gate has a synthetic scaled run in which that gate alone fails. The scaled mode (`--check --scaled`) lets a
  calibration run go through the same recorder as the soak.
- Run a test at the full real parameter size, not only short windows. The startup stall needed 6.3 M offers to show
  (S19).
