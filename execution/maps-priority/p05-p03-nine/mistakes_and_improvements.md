# maps-p05-p03-nine — mistakes and improvements

Observed during this batch. First-failure evidence is in `first-failure.json`.

## Mistakes

1. **Late preflight.** `acceptance_batch.py` preflight and `CURRENT-BATCH.json` were written after the Java and Go fixes and the test drafts, not before implementation. No evidence existed yet, but the procedure ordering was not followed. Recorded in `PREFLIGHT.md`.
2. **Unvetted `npx tsc`.** While type-checking, `npx tsc` downloaded and ran an unrelated npm package, `tsc@2.0.4`, which only printed a deprecation notice. Use `tests/e2e/node_modules/.bin/tsc` only.
3. **Budget over the harness cap.** Run 1 set `P0508_BUDGET=3000` against a 1200 maximum, so no test ran. Read the runner's bounds first.
4. **Fixture tool access.** The tool had its capabilities dropped and so could not read the owned secrets, and the test hid its stderr (CP-054).
5. **Restore from mutated state.** Re-signing the forged claims could never restore a session (CP-055).
6. **Grouping against limits.** The Gateway sign-in budget and the Java session limit were not counted before grouping, and the `beforeAll` seeds were not idempotent (CP-056).
7. **Assertion defects.** A redirect check used `status >= 300`, and a leak check included the owner's own read.
8. **Stale incremental build.** After `git stash pop`, Maven reused stale classes and showed the fix as red. A plain rerun was green. Confirm the source state before interpreting a red result.

## Improvements kept

- The Java refusal-stage log line lets every forged-credential 401 be attributed to the exact verifier check.
- Each destructive credential variant gets a fresh actor, and the end state is asserted fail-closed.
- Real defects found by the composed run: duplicate `Access-Control-Allow-Origin`, over-broad public preflight methods, Retry-After always 1, and Java-mode edge readiness always 503.
- An attempted removal of `PUT` from `globalcors` was caught by an existing Gateway test before it reached the fixture.
