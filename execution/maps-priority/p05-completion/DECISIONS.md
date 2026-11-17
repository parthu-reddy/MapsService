# P05 authorization on the Java/Go composition

This reviews the nine original P05 procedures that stayed open after
MapsService PR #19. It uses the publisher strength contract supplied by
[IdentityService PR #4](https://github.com/parthu-reddy/IdentityService/pull/4)
and the exact scoped worker operation supplied by
[ApiGateway PR #3](https://github.com/parthu-reddy/ApiGateway/pull/3).
The Java integration branch is `codex/maps-production-integration` in both
repositories. The tested Go source is `380cc2b`.

The fixture's OTP-only publisher could create a normal browser session but
received 404 for the privileged publication. The approved publisher using OTP
and the configured second factor received 200 and the database recorded the
published road note. Anonymous access, the ordinary viewer, separate editors
and revoked-user controls all used the same HTTPS ingress.

The scoped worker executed a real owner job. Only the initiating browser
downloaded the expected area document. A second execute returned the existing
success and left one completion audit. Invalid bearer, mixed browser
credentials and worker downloads were refused. Jobs queued before a grant
revoke and before an initiating Java logout both returned 404 with no result
and no completion audit. The original six shared-actor tests and three
session, CSRF and outage tests ran in separate Chromium groups against the
same stack and databases.

The first rehearsal exposed a browser peer guard rejecting the worker.
The next rehearsal reproduced the worker result and caught an incorrect
test expectation about the export representation. The cleared fixture
attempt ran every original assertion using the final source.
The [verification](VERIFICATION.json) records the exact sources, images,
actor evidence, prior failures and zero owned containers, networks and
volumes after teardown. The [acceptance check](finish.json) closed nine
original procedures.

This is the isolated synthetic review profile. The worker is opt-in.
The Java default-branch reviews and distinct P05-T018/T019/T020 and XC-T021
procedures remain open.

The affected [regression checks](CHECKS.json) passed. These include 15 local
foundation CI stages, 17 native delivery cases, the native database
foundation suite, and [both original P10-T025 variants](P10-REGRESSION.json)
on the same verified images with a fresh publisher fixture. The isolated P10
run refreshes its evidence and adds zero passes to the ledger.
