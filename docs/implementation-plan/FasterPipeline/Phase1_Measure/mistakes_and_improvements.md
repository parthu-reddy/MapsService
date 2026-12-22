# Phase 1: mistakes and improvements

## The baseline (ship of 22 December 2026, `baseline.json`)

| Part | Time |
| --- | --- |
| Hosted checks | 663 s, of which the Node performance suite 340 s, Python performance 75 s, race tests 65 s, deploy tests 40 s |
| Build and publish images | 304 s; the longest job was the gateway, 153 s |
| Deploy | 368 s |
| Whole ship, from the command to the live check | 1,375 s (22.9 min) |

**The unexplained deploy seconds are explained.** The stages now add up to 100% of the deploy. The public checks took 60 s and the map checks 74 s; neither was
timed before. Secrets were fetched twice, 74 s and 76 s. The web build took no time because its output was already current. 13 services were recreated although no
served code had changed. The targets in the README stand.

## Mistakes

- **Test suites started with a shell `&` failed for no real reason.** Such children ignore SIGINT, and one deploy test needs it. Start parallel suites from Python.
- **A clean clone is not a hosted checkout.** Without `.tools/` five maintenance tests failed; with it they pass. Hosted runs have the folder because the caches live in it.
- **A guess was written down as the cause of an old wrong count.** It was corrected to "could not be reproduced".
- **Editing `stack.py` made three planted-defect specs stale.** `tests/foundation/test_mutation_specs.py` found them; run it after every edit to a script that specs name.
- **The address check refuses to run in a worktree**, because the target file lies outside it. Run it in the main checkout.

## Improvements for later phases

- One generator test failed once in a full local run and passed alone and in the hosted run. The cause is unknown. Watch it when the shards run on GitHub.
- The deploy suite takes 40 s hosted, up from 26 s; the image-input tests added most of it. Its fixtures can be shared further if `quick` becomes the slowest group.
- Sessions that push to one `main` need an agreed order. Messages crossed once here, and the merge had to be tested again.
