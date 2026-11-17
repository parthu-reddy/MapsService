# Eight original procedures on the Java/Go composition

The batch started from Maps main `0517e21f` (PR #21 merged) with Java heads
IdentityService `c649c7e` and ApiGateway `a0078c5`. The Java heads are unchanged.
All eight procedures ran once, in the serial shared-actor Chromium group on one
owned Caddy, Java Identity, Java Gateway, Go edge and PostGIS stack. The six
earlier P05 originals in that group passed again as regressions.

| Procedure | Result |
| --- | --- |
| P05-T011 | OTP-only area mutation 404, unchanged after refresh. Wrong password gave 401 and no session. OTP plus password gave 200, and 200 again after refresh. A logged-out strong cookie replay gave 401. |
| P05-T004 | Approved editor (owner) publish 404 with no state or event change. MFA publisher 200, with one `publish` event whose actor hash matches the publisher. The public route projection shows the note but no author, reason or `recorded_at`. |
| P05-T002 | Six forged-claim approval/create attempts were refused. Counts, events, the viewer's role and the viewer's grant were unchanged. |
| P05-T018 | For jobs revoked before and after execution: worker execute, person execute, poll and download returned 404, and the jobs were absent from the list. Rows were unchanged; the owner control succeeded. |
| P05-T019 | Public identifiers were refused on 10 private routes. The worker bearer was refused on 12 out-of-scope operations. The single permitted execute completed. |
| P05-T020 | Old, new and short-lived credentials worked before rotation or expiry. Revoked and expired credentials gave 401. Quota 5 was shared, and a rotation inside an exhausted window got 429. |
| XC-T021 | A job revoked before execution stayed queued. A job completed at grant epoch was not retrievable after revoke. Audit rows contain only the actor hash, job, revision, epoch and event. Edge lines were found by request ID. |
| P05-T026 | Router-dropped committed response, then a same-key retry: 200, same revision and ETag, one event, outbox row and receipt. After revoke, the replay gave 404 with no write. |

**Product defect fixed:** the Java session view never reported MFA
(`internal/identity/java_relay.go`). The new unit test was seen failing without
the fix.

**Test-only corrections (first failures retained):** a rendered selector wait, a
boolean text oracle, and the test's stale revoke revision. The record for run 4
first described the 412 as a replay failure. That was wrong: run 5 diagnostics
showed the retry returned 200.

**P13-T025 stays open:** see the [prerequisite check](P13-T025-BLOCKER.md).
Result: 444/507 scoped, 105/168 delivery, 63 open. The [finish check](finish.json)
exits 2 for that one target.
