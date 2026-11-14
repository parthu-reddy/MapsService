# PR #17 review preflight

The submitted head is `1f5f93bc17f797033bdf3f0366fcad7435f5a3d4`.
The base is `a878038c698f9de903d4dd4d8435f6095bf9428c`. Preserve the
submitted preflight, finish and Git tree. Restore the verified ledger baseline
before running the current batch guard. CP-006, CP-018, CP-037 and CP-045 apply.

Inspect each original criterion against the submitted runner and actual entry
point. Use the existing native delivery fixture for permission predicates,
epoch and retention checks, worker and person execution, and transactional
audit. Extend it for the distinct missing observations of audit write failure
and credential expiry during a worker transaction. Run the owned database
gate for the additive migration and exact catalogue. Reuse the real Java
browser login helpers and renderer oracle for the session security and outage
checks. Verify the test inventory and only retain bounded, redacted browser
observations. The outage runs on the owned Identity service with a shortened
credential lifetime allowed by the real profile for the fixture.

Start with one heavy native/browser fixture at a time. The native delivery
and database runs each have a bounded integration deadline under three
minutes. Budget up to eight minutes for composed stack startup, Chromium and
cleanup, including the short credential wait. After the new migration changed the catalogue, also check the compiled native
schema-downgrade/recovery harness. Run the shared repository and
hosted checks following ledger reconciliation.
