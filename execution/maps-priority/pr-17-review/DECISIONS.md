# PR #17 backend and original procedure review

Reviewed submitted head `1f5f93bc17f797033bdf3f0366fcad7435f5a3d4`
against `a878038c698f9de903d4dd4d8435f6095bf9428c`. The patch added
runners and reported eight passes. The [submitted finish](submitted-finish.json)
is the result of checking its ledger and declared digests. The runtime claims
below were also traced through the runner and current product paths. The
[submitted Git inventory](submitted-artifacts.git-tree) preserves the original
objects. The review removed shared-state runners from the active tree.

## Backend corrections

- Export job enqueue and completion append a redacted durable receipt in the
  same transaction as the job change. It identifies job, hashed initiating
  actor, exact resource revision and authorization epoch, and event time.
  The runtime role can insert audit events. Review verified it cannot read
  them and that a failed audit write rolls back both enqueue and execution.
- Historical machine execution formerly committed the result in a separate
  transaction ahead of the final credential expiry and quota commit. A worker
  could report a refusal after publishing the result. Its job, resource,
  credential and quota changes are now held inside one outer transaction, and
  the initiating actor must still be active for a public resource. The native
  test expires a real scoped fixture credential during audit insertion and
  observes no result or completion receipt.
- The additive schema migration has the project's exact application schema
  window. Upgrade the database and use binaries that support migration 0033
  together. A binary pinned to schema 0032 will refuse the new schema.
- The native downgrade rehearsal exposed unstructured pool refusal logs and
  a startup stage that hid the schema compatibility cause. Both boundaries
  now report the schema refusal with safe structured correlation. The
  compatible candidate reaches its next known startup boundary.

## Original acceptance review

| Procedure | Result and review finding |
| --- | --- |
| P13-T012 | Open. The submission holds a G1 lease but calls the old route after the switch. There is no long match or route already in flight at cutover. The protected check uses test SQL and its own callback. The real managed serving/retirement path needs a before-cutover request barrier and current protected metadata read across the switch. |
| P15-T004 | Verified in the owned Chromium/Java/Go session-security run. The submitted hostile fetch happened before editor login. Its post-logout probe used the context whose cookie was cleared. The replacement starts with an active editor, captures the real pre-login cookie in another context, and replays the actual signed-out cookie separately. It checks browser enforcement, Gateway CORS headers and an independent persisted-write count. |
| P15-T016 | Open. The submission disconnected the shared edge and fetched an MVT directly. The replacement uses real expiring and revoked credentials during a pause of the owned Identity service, and observes rendered public roads and POIs. Initial post-resume current protected reads returned 200, but a fresh login or protected write then returned 503. Keep the original open until repeated current validation and legitimate login/write recovery are established. |
| P11-T011 | Open. Area and road-note paths supply supporting evidence. The runner omits saved routes, omits the complete shared/revoked matrix and substitutes sign-out for part of the grant coverage. Search review traced area, route and road-note sources, including current parent/canonical checks and separate routing and spatial capabilities. The composed saved-route write and read/search actor matrix is still required. |
| P05-T016 | Open. The runner builds publication through SQL, omits the original machine fixture and compares search IDs as a set. The native authorization boundary filters before LIMIT, rechecks under shared locks, and encrypts and binds cursors to the actor and query. The deployed private summary intentionally excludes published areas. Full original evidence needs applicable public and protected list/search controls together, along with supported publication authority or the exact original approved fixture boundary. |
| XC-T022 | Open. The application page is real, but the alleged five representations are direct browser fetches. The run never opens the actual popup or route panel. Its invalid routing profile and broad status assertions do not show typed URL handling or what the engine received. Keep the useful literal transport and ACL observations as supporting material. |
| XC-T021 | Open. The submitted execute path is a current browser person's request. The job-row dump was not a durable event. The review implements and verifies the audit and worker rollback in the native fixture. The current Java contract still only authorizes explicit person execution. The adopted background service and fresh originating-user decision are required for composed worker acceptance. |
| XC-T001 | Open. The page stayed open while the test polled an HTTP tile, but the reported 104 ms timed only server refusal. The renderer was never observed clearing, and public usability is a literal flag attached to a capabilities fetch. The complete two-replica path still needs a supported revocation and same-page rendered feature disappearance. |

The native permission and migration runs exercise real PostgreSQL and the
existing bounded BFF/machine fixture. The Chromium run uses the actual Java
Gateway, Identity and rebuilt Go edge. Each closure must use a receipt from
that actual scope and match every original precondition, step and assertion.
Production readiness remains false.
