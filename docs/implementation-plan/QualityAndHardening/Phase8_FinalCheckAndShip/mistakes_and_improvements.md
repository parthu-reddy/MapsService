# Phase 8: mistakes and improvements

| What happened | What to do next time |
| --- | --- |
| A push went out before the result of the deploy tests was read. One of 1,016 had failed, and only the end of the output was kept, so its name is lost. Four later runs passed, one of them under the same load. The cause is not known. | Keep the whole output of a suite, and read it before the push. The ship runs the same suite first, so nothing was deployed on it. |
| A test that timed disk writes failed on the hosted runner and stopped the ship. CI named the test and not the line. | Measure processor time or a count, never the disk (CP-186). CI now names the file and line of a failed Go assertion. |
| GitHub accepted a run and never queued it. It showed no job, which was first read as "every job passed". | An empty list of jobs is no answer: read the state of the run. It happened twice, so `ship.py` now gives up a run that has no job after three minutes and asks for one more. |
| Phase 6's check of the planted defects failed once, because a commit landed while it copied the tree. | Commit first, then run the validators. |
| The phase 6 records were corrected in five places by the review, and its repair of the engine's kill was incomplete. | The separate review was worth it; keep it for every phase. |
| The final review found tests that no gate ran: the ones that hold the tile profile, schema and styles together lay in a folder that CI does not read. | A new test counts when it is seen in a CI run. They are in `tests/foundation` now. |
| It also found that an engine that ends by itself left its children running, and that CI could name the line of a subtest that passed. | Ask of every repair: which other ways lead to the same end? |

What worked: checking a page before the ship on the live site's own data, with private answers from a stand-in.

## Found by running the phase checks once more after the last ship

- **A change of `ship.py` was merged after only its own tests.** `scripts/testing/pipeline_checks.py` reads the stages of `ship()` from the source and refused the new `try` around `publish`; nine of its tests failed. It was never pushed. The second dispatch now lives inside the `publish` stage. Run the whole `tests/deploy` for any change under `scripts/deploy`.
- **A cancelled engine sometimes lived one second too long.** On a busy Mac the signal to the process group reported success and the shell survived it until `WaitDelay` ended: 15 of 200 runs with the code before this plan's last change, 0 of 200 since `native` repeats the signal in `Cancel` too. Why macOS misses it is not known. No planted defect covers this, because the test would catch it only now and then.
- **`TestACancelledEngineLeavesNoQuietChild` failed 2 of 12 runs under load.** Its helper still wrote files while the folder was removed; the test now waits for it. The code was right. Run a new timing test several times side by side before it is accepted.
- **One deploy test fails whenever the suite is started with `&`.** A shell starts such a job with SIGINT ignored, and bash cannot trap an ignored signal, so `test_contract_fixture_runs_the_production_client_ip_directives` saw 0 instead of 130. The test now restores the signal first. This may be the one failure of 1,016 whose name was lost earlier today; that cannot be proven any more.
