# Phase 2: mistakes and improvements

## Result

| | Before (run 51073303440) | After (runs 51104465313 and 51104474535) |
| --- | --- | --- |
| Hosted checks | 663 s, one job | 157 s and 157 s, eight groups and `verify` |
| Slowest part | Node performance suite, 340 s | `go`, 148 s in both runs |
| Node performance shards | none | 94 to 103 s |

1,218 Python and 204 Node tests ran. Every test recorded before the split ran, or, for seven tests of the old planted-defect runner, the tests named as its replacement. There
are no new skips. The shards need no rebalancing. The next gain would have to come from `go` and `quick` (124 and 137 s).

## Mistakes

- **The first hosted pair had one failure.** A test wanted `502` absent from a line that holds a random ID. It had been flaky since it was written; two runs of one commit
  showed it (CP-133). The hosted log names a failed Python test but not its message, so the cause was found by repeating the test locally.
- **Three planted defects looked caught and were not** (CP-132). Two counted the title of a passing Node test, one a syntax error.
- **"Meets every target" was written before the check had been run.** `same_tests` then showed seven recorded tests missing. Run the phase's own check before writing its result.
- **A reviewed package can take away tests another package has recorded.** P6.5 removed the runner's journal and its tests after `tests-before.json` was made. Such removals now
  need a named replacement.
- **The plan said four receipts could be rebound.** Two of them record failed runs, which the audit never accepts, and one of the others is read by two further receipts. Look at
  a receipt's status and its readers before planning to rebind it.
- **A new test's four planted defects were first "caught" by an error in its own fixture.** Run a new test on the correct code before counting what it catches.

## Improvements for later phases

- Print the failure message of a failed Python test in the hosted log, with private values removed as in the other lines.
- First real ship with the parallel checks, 23 December, `cc3bb479e`: 822 s in all against 1,375 s for the baseline; checks 206 s, publish 300 s, deploy 282 s. `go` was the slowest
  job, 191 s. The ship changed Go files, so part of its compile cache did not apply; this reason is likely, not measured.
- The generator test "every endpoint of the adopted mix", which failed once before the split, passed in all four hosted runs. Its one failure is still unexplained.
