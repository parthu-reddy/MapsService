# PR #22 backend review preflight

Review against Maps main `0517e21f` and submitted head `0a1eaef`. Preserve
the submitted browser, stack, and failure evidence. Apply CP-001, CP-002,
CP-006, CP-007, CP-045, CP-046 and CP-047.

Trace actual Gateway admission, Java session validation, Go actor and resource
decisions, PostGIS projection and job/audit transactions. The affected review
assertions are the worker and person single-job refusals for an inactive initiating Maps
actor and the expiry/downgrade behavior of the Java session view. Reuse the
existing T019 browser job path and Java session-view regression. Retain the
negative reproduction separately.

Run the full serial shared-actor group and the session/fixation/CSRF/outage
regression group on one owned stack with separate databases and browser
contexts. Check the public release identifier on its owning resource, assert
worker request correlation, and assert the independently calculated edit
receipt. Use the existing Java JARs at IdentityService `c649c7e` and
ApiGateway `a0078c5`. Run affected Go race/compile checks and the native
delivery fixture after teardown. Avoid concurrent heavy Docker fixtures.
Expected combined run time is about three to five minutes per stack.

Verify the release coordinator and deployed route wiring separately. Keep
P13-T025 open unless actual S1/S2 activation, protected replay and pin/rollback
can run together with current Java and Maps grants. Confirm the evidence
validator reports only an evidenced open procedure at the review boundary.
