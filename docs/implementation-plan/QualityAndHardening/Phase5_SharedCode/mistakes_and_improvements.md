# Phase 5: mistakes and improvements

| What happened | What to do next time |
| --- | --- |
| A Go test file moved, and 17 database runners named it by path. Every test and compiler passed; the review found it. | Before moving a file, search `scripts/` for its path (CP-183). `tests/foundation/test_probe_inputs.py` now fails on a runner that names a file that is gone. |
| A tool that others copy alone, such as `mutate.py`, got an import and broke the tests that copy it. | Before giving a tool an import, search for its name in the tests. |
| Copies that looked alike had different rules: size, depth, repeated names, `null`. | First write the table of rules per reader, then the shared function with those rules as parameters. |

What worked: the shared function first with its own tests and planted defects, then the callers. The copies that stay have their reason in [plan.md](plan.md).
