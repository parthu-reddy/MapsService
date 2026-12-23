# Phase 6 validation

**Already run; do not repeat** (user, 23 December 2026). Five of the six checks pass. `preflight_quick` missed: median 107.5 s against 75 s. The limit stays at 75 s and the
miss is recorded, not passed. What is left is P6.7: the lessons, and the affected unit tests once if the merge changed them.

```bash
python3 -m unittest tests.deploy.test_preflight tests.deploy.test_ship tests.foundation.test_mutate tests.foundation.test_mutation_specs
python3 scripts/testing/pipeline_checks.py phase6
```

`pipeline_checks.py phase6` asserts:

- **preflight_catches:** in a scratch repository, a forbidden file, a failing `foundation` test and a test that reads an ignored file each stop the ship before any GitHub call.
- **preflight_quick:** the median of five runs on the real commit is 75 s or less.
- **preflight_cleans_up:** no temporary worktree is left after success, failure or an interruption.
- **nothing_to_ship:** a commit that changes only documents ends without a dispatch or a deploy, and a commit that changes one served file does not.
- **same_verdicts:** every planted-defect spec gives the same verdict for each defect as the recorded run before the change.
- **checkout_untouched:** the hash of every tracked file is the same before, during and after a planted-defect run.

Planted defects: run the preflight in the working folder instead of a clean copy; treat a `deploy/` change as a document; let two defects share one copy.
