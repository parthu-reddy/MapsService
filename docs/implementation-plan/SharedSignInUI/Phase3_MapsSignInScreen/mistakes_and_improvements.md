# Phase 3: mistakes and improvements

Recorded 10 December 2026.

## Mistakes

1. **I edited E2E inputs while the suite ran.** The runner refused the result with `input_drift`, even though all 25 cells passed. Finish every input edit first. Write docs, which are not inputs, while a run is in progress.
2. **A class name collided with the package.** Maps' `.grid` would have broken the session-limit modal's close button. The validator's collision check caught it before any browser run (CP-104).
3. **The validator itself had two bugs, and its first run exposed both:**
   - a selector regex that read `@media(` (no space) as a selector;
   - a copy check that matched the words inside a server-error sentence.
   Both now match their real targets, and each check was seen failing on a planted regression.
4. **The main bundle grew by 148 KB for a screen most visitors never open.** The sheet is now loaded lazily, and the main chunk grows by only 4 KB.
5. **The runner started browsers before the Quick Tunnel name resolved.** Four runs were lost to infrastructure. The runner now waits for the origin to serve. On the final-pin run, the probe waited 77 s through DNS failures and the run then passed 25/25.

## Improvements kept

- `MapsSignIn` is plain TypeScript, so `node --test` exercises the full flow through a fake port. Seven planted defects each failed their own test.
- The 375px containment check covers the narrow-viewport overflow on all five browser projects.
