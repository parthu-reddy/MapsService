# P12-T029 / P15-T025: what is not done (to finish at the end)

State on branch claude/browser-rows-4e0900. Evidence directories are git-ignored and exist only in this worktree
(`evidence/P12/...`, `evidence/P06/...`). Neither ledger row is advanced; the ledger, STATE.json and PROGRESS.md were not edited.

## Done (see STATUS.md for evidence paths)
- Compatibility suite: 5 projects x 11 tests passed at `/` and `/maps-service/`.

## Not done, in suggested order
1. **Independent-client suite** (`scripts/independentmaps/probe.py --archive-report <W01 build-a report>`).
   Chromium: 3 passed, then "dense source renders every one of 128 mandatory boundary references" fails
   (`Dense map ready.` never appears; the page says "A public map resource failed"). Every recorded request was 2xx, the
   console and page errors were empty, so the cause is client-side validation of a response; not isolated.
   The other 46 cells were skipped after it, and the sub-path was not run. Failing run: `evidence/P06/independent-runs/20261218T091126.217064Z/report.json`.
   Also changed here: the stale "empty tile returns 200" check now expects 404 for an absent tile in a static release
   (`hosting.go` answers 404 for tiles the release does not hold); the 200-empty behaviour is the national path.
2. **Workflows suite** (`scripts/implementation/probe_metadata_browser.py --workflows`, 65 tests): cannot run against the current
   client because a national release hides the saved-route, relations and analysis panels (`Workspace.tsx`, `!release&&`),
   and search works only with a national release. Needs a product answer (intended?), then either split the journeys into a
   national half and a private half (second ingress mode without the release set) or change the app.
3. **P15-T025 evidence gaps:** weak-network journeys, native-script (Kannada, Devanagari) readability, screen-reader checks
   (the last two need a human), functional ACL assertions across engines.
4. **Real-identity composed journeys on Firefox/WebKit:** `tests/e2e/maps-live` runs Chromium only.
5. **Physical devices:** parked by the scope amendment.
6. **Flaky-risk to watch:** one Firefox keyboard cell failed twice in full sub-path runs before the Tab-walk helper was fixed
   (first failure `evidence/P12/compatibility-browser/20261218T075437.744660Z`); final runs were clean but the first cause was not
   isolated. Re-run the five-project suite a few times before relying on it.
7. **Housekeeping:** `execution/STATE.json` still records the old `native-directions.json` hash (left alone by instruction);
   record the new hash when trackers may be edited. `scripts/compatibility/matrix.py` cannot pass `--archive-report`, so
   compatibility was run through `probe.py` per base path; the matrix wrapper still points at the retired archive run
   and will fail until its reference is updated. Docker Desktop was started for these runs and quit afterwards.

## How to re-run what passed
```
python3 scripts/compatibility/probe.py --base / --archive-report <abs path to evidence/P06/archive-runs/20261218T070712.220745Z/build-a/report.json>
python3 scripts/compatibility/probe.py --base /maps-service/ --archive-report <same>
```
Needs Docker running and the pinned PostGIS, Martin, Planetiler and Valhalla images (registry login as the pull-only user).
