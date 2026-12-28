# Phase 4: quality gates before any refactor

Model: Sonnet
Review: Opus

## Goal

From here on the code cannot get worse unnoticed, and phases 5 and 6 can show what they gained. The gates come first, because a refactor without them is a matter of opinion.

## 1. Design budget

The two audits moved from `tools/analyse_go.go` to `scripts/dev/design_audit.go` and from `tools/code_audit.py` to `scripts/dev/design_audit.py`. New `scripts/dev/design_budget.py` runs both and compares with `config/design-budget.json`:

| Budget | Start (28 December 2026) | Rule |
| --- | --- | --- |
| Go functions over complexity 30 | 135, by name and value | No new name; no listed one grows |
| Groups of identical Go functions | 24 | No new group; no group grows |
| Extra copies in live Python tools | 54 | Same |
| Go handlers that answer 5xx without a log | 10 files, of which 6 truly silent (phase 5) | Same. A hint, not proof: it sees only helpers named `fail`, so a direct 5xx answer or another name passes unseen |

The file is a **ratchet**: when a count falls, the check asks for the lower number in the same change, so a gain cannot be lost again. The message names the function and what to do. Entries are by package and name, never by line number.

## 2. Static analysis

`staticcheck` for both Go modules, pinned by version and hash like the other tools (decision C). Real findings are fixed; a rule that does not fit is switched off once, with its reason. No style rules.

## 3. Coverage floor

The race run of `ci.py` also writes coverage. `config/design-budget.json` holds a floor per package at today's value, rounded down. A drop of more than one point fails. The aim is not a number: tests are added where phase 6 will change code
(`metadata` 46 %, `releasestartup` 49 %, `savedplaces` 50 %, `areas` 52 %), in phase 6. Measure the extra time; over 20 s, coverage runs only for those packages.

## 4. Fuzz tests

Go's own fuzzing, for code that reads what strangers send: tile addresses, `StrictObject`, map file import, shared links. In CI only the stored examples run (milliseconds). The five are in `internal/areas`, `internal/platform/httpapi`, `internal/publicmaps` (two) and `internal/discovery`. Once per phase each runs for 30 s, four side by side.

## 5. Which recorded checks does a file carry?

New `scripts/testing/receipts_of.py FILE…` reads the acceptance receipts and prints the checks that were recorded with that file, and whether each is still current. A receipt names a file itself, or a copy kept beside it; only the first is lost when the file changes.
Its output for the files of phases 5 and 6 goes to `Phase6_SplitLargeUnits/plan.md` and is **decision D** for the user. 84 checks were already out of date on 27 December.
