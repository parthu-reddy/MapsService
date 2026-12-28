# Phase 8: final check and ship

Model: Haiku runs and waits; Sonnet writes the records
Review: Opus, new context, over the whole difference since `2c3823209`

1. All validators of phases 1 to 7 again, on the final code. The full CI once.
2. Opus reads the whole difference for what single reviews cannot see: two shared units for one rule, a gate that nobody runs, a limit raised quietly, a record that says more than was measured.
3. A scan of everything that goes to the public repository: no secret, address, key path or private note.
4. One ship with `ship.py` after the user's yes, then all `--live` checks and `check-staging`.
5. Records: checklists, the README's findings with "fixed in …" or "open, because …", new entries in `docs/development/COMMON-PITFALLS.md`, and the list of recorded checks that are out of date.

Earlier phases may have shipped on their own. Nothing is shipped twice.
