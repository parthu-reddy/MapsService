# Phase 5: one place for each rule

Model: Opus designs each shared function and its tests (5.1); Sonnet replaces the callers, one row at a time (5.2 to 5.8)
Review: Opus

## Goal

A rule that must be the same everywhere exists once. Every caller changes in the same step, and the old copies are deleted.

| # | Shared unit | Replaces | Watch for |
| --- | --- | --- | --- |
| 1 | `internal/platform/digest`: hex SHA-256 of bytes, text, reader | About 30 private helpers | A test that calculates a hash itself to check the code keeps its own |
| 2 | `httpapi.StrictObject`, with a size limit | About 14 strict JSON readers | They may differ: unknown fields, repeated keys, trailing data, numbers. **Write each one's rules in a table first.** A real difference stays, with its reason |
| 3 | One error answer in `httpapi` that always records the cause of a 5xx | 10 `fail` helpers without a log. Read one by one: **6 were silent**; three log just before they answer, and one only refuses | Done with `httpapi.ServerFault` and one table of log names in place of 70 branches. Public answers stay byte for byte the same |
| 4 | `internal/platform/geodesy`: distance, earth radius 6371008.8 | Go copies of the distance formula | SQL and Valhalla have their own; not touched |
| 5 | `internal/platform/command`: signal, exit code, error line | 8 identical `main` | Exit codes are read by operator scripts |
| 6 | One load gate | `internal/publicmaps/admission.go` and `proxy/admission/admission.go` | Two Go modules, and the proxy image copies only `proxy/`. Compare behaviour first. **Share it only if the rules are equal and no image gets a larger build input**; else keep both and write why |
| 7 | `apps/web/src/net/read-bounded.ts`: read an answer up to a limit | 5 hand-written readers; earth radius in `navigate/progress.ts` | Cancelling, and what a cut-off answer does |
| 8 | `scripts/lib/files.py`: file hash, time stamp, safe write | 54 copies in live tools | A finished one-time recorder whose hash a receipt names is not live |
| — | Remaining groups of the 24 | `begin`, `validEscapes` and others | Same rule: share in the package that owns it. Only alike by chance: note in the budget |

## How

- **No new outside library** is needed: Go's and Python's standard libraries and the packages above cover all rows.
- A shared package may import only the standard library, so it never pulls one domain into another.
- Order: 1, 3, 2, then the rest. Row 3 closes the silent failures and is worth most.
- Per row: characterisation tests on the present behaviour, the shared unit, all callers, delete the copies, lower the budget. A row is finished before the next starts.
