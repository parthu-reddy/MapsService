# P12-T029 / P15-T025: what is not done (to finish at the end)

Branch claude/browser-rows-4e0900. Evidence directories are git-ignored and exist only in this worktree. Neither ledger row is
advanced; the ledger, STATE.json and PROGRESS.md were not edited. Re-run everything with `run-all.sh <W01 build-a report> <log dir>`.

## Done (evidence paths in STATUS.md)
- Compatibility: 5 projects x 11 tests, `/` and `/maps-service/`, 55/55 each.
- Workflows (Chromium): 13/13 at both base paths.
- Firefox keyboard test: 5/5 repeats on `/maps-service/`.

## Not done, in suggested order
1. **Independent-client suite**: dense-source test fails (404 for tiles absent from the release manifest -> example client error).
   Decide: absent tile = empty tile, or the archive/pack should list those tiles; then run both base paths and all projects.
2. **P15-T025 evidence gaps**: weak-network journeys, native-script (Kannada, Devanagari) readability, screen-reader checks
   (human), functional ACL assertions across engines.
3. **Real-identity composed journeys on Firefox/WebKit** (`tests/e2e/maps-live` is Chromium only). Workflows are Chromium-only by
   design (CDP); Firefox/WebKit equivalents of the profile and long-session journeys do not exist.
4. **Physical devices**: parked by the scope amendment.
5. **Product question for the owner**: saved routes, relations and analysis are hidden whenever a national release is attached
   (`Workspace.tsx`, `!release&&`), and search/PIN/directions exist only with one. Both cannot be on screen in one session. The
   tests now cover each mode separately; confirm that is the intended product.
6. **Housekeeping**: `execution/STATE.json` still holds the old `native-directions.json` hash; `scripts/compatibility/matrix.py`
   cannot pass `--archive-report` and still points at the retired archive run; compatibility was last run before the
   proxy's fresh-connection change; the 502 cause is unproven (see STATUS.md).
