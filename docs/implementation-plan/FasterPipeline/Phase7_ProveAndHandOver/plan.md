# Phase 7: prove it on real ships and keep it fast

**Goal.** The next two ordinary ships are measured against the targets, and a slow-down is noticed when it happens.

## Design

1. **The next two ordinary ships in a row** are judged from their receipts with `pipeline_report.py`. None is chosen or dropped, and none is made only to measure. A failed or slow
   ship is reported as it is. Two ships show that the pipeline works, not how steady it is; the budget warnings below watch that from then on.
2. **Budgets in one file,** `config/deploy/pipeline-budgets.json`: checks 4 min, dispatch to pins 5 min, app-only deploy 2.5 min, whole ship 8 min. `ship.py` prints any stage over its
   budget at the end. It warns and does not fail a good deploy.
3. **Guides match the code:** the ship, deploy and diagnose skills, `docs/testing/AUTOMATION.md`, and new pitfalls from what went wrong on the way.
4. **Before and after:** the README's table gets a measured "after" column. Targets that were missed are stated as missed, with the reason.
