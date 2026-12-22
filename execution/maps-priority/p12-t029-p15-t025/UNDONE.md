# P12-T029 / P15-T025: what is not done

Branch `claude/p12-t029-real-accounts-e8edde`, 22 December. Results and evidence paths are in STATUS.md. Evidence is git-ignored.
Re-run: `python3 scripts/e2e/review_stack.py all` (real accounts), `run-all.sh <W01 build-a report> <log dir>` (fixtures).

1. **Reload loses the saved selection** (product defect, Firefox and WebKit). A reload that interrupts the 5-second session check
   makes the app forget the selected area, route or road. Fix in `apps/web/src/session-controller.ts`: a check aborted by the page
   leaving is not lost access. Add a unit test, rebuild the web app, then run P12-T002 in Firefox. P12-T029 stays open until then.
2. **Person**: screen-reader and readability checklist in
   `phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/HumanResponsibility/screen-reader-checklist.md`.
   P15-T025 stays open until then.
3. **Not run with real accounts**: the `/maps-service/` base path (the stack serves `/` only), and the P05 authorization, revocation,
   metadata-revocation, private-search and hostile-content specs, which were outside this task.
4. **Unproven**: the old 502; what held the Android listener spikes; Firefox keyboard stability was repeated five times on
   18 December only (one matrix run per path since).
5. **Physical devices**: parked by the scope amendment.
