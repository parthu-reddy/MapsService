# P12-T029 / P15-T025: what is not done

Branch `claude/p12-t029-real-accounts-e8edde`, 22 December. Results and evidence paths are in STATUS.md. Evidence is git-ignored.
Re-run: `python3 scripts/e2e/review_stack.py all` (real accounts), `run-all.sh <W01 build-a report> <log dir>` (fixtures).

1. **Unexplained WebKit miss**: P12-T002 once found no saved-area overlay after switching to Dark. Not reproduced; see STATUS.md. If it
   returns, keep the run's video and compare what `useSavedAreas.tsx` drew.
2. **Graphics-memory check**: fixed on `claude/p12-t029-memory-check`, ready to merge. It reads macOS footprint, caught all six
   planted leaks (2 to 6 MB per cycle) and passed one clean Android and one clean desktop run. Watch the next ordinary runs for false alarms: only
   three clean Android runs and one desktop run exist (STATUS.md).
3. **Person**: screen-reader and readability checklist in
   `phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/HumanResponsibility/screen-reader-checklist.md`.
   P15-T025 stays open until then.
4. **Not filmed**: workflows and compatibility at `/maps-service/` outside Chromium desktop (user, 22 December: skip the eight repeats).
   They last passed there on 19 December, before the reload fix. To add them: `scripts/e2e/videos.py record`.
5. **Not run with real accounts**: the `/maps-service/` base path (the stack serves `/` only), and the P05 authorization, revocation,
   metadata-revocation, private-search and hostile-content specs, which were outside this task.
6. **Unproven**: the old 502; what held the Android listener spikes; Firefox keyboard stability was repeated five times on
   18 December only (one matrix run per path since).
7. **Physical devices**: parked by the scope amendment.
