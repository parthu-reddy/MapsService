# Routing speed — mistakes and improvements (13 December 2026)

Observed events only. Applies to Phase 1–3.

## Mistakes

1. **A held-engine concurrency test deadlocked.** A third request queued behind Check's 2 s gate, the held handlers were
   never released, and `engine.Close` blocked. Fix: two concurrent requests with `sync.Once` cleanup, plus a direct
   pool-level slot-wait test. Run every new Go concurrency test under `timeout`.
2. **A planted defect passed because the test used the constant under test.** A 2 s `stableReuse` passed while the test
   referenced `stableReuse`. Assert the literal value in tests (`time.Second`).
3. **New tests read files CI does not have.** These were the frozen policy under git-ignored `evidence/`, and
   `tests/e2e/node_modules`. foundation-checks 49066294902 failed and the first ship stopped. CP-110 now requires a
   clean-checkout run of the CI suites before pushing.
4. **The VM probe's first run returned status 0 for every request.** It recorded no error class, so the cause
   (`SSLCertVerificationError`) took a second run to find. Record the error class from the first version of a remote probe.

## Improvements kept

- `country_directions` logs once per country request (attempts, avoided edges, duration, kind). It was seen on staging
  after the ship, and it is what P13-T011 uses to attribute route time.
- `route_latency` in `national_services_check.py` measures the frozen budget on the VM through Caddy on every check,
  so a regression is caught by the existing gate rather than by a separate run.
- Staging E2E (`scripts/e2e/staging.py`) checks the rendered route journey with a 3 s ceiling on both projects.
