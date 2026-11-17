# PR #22 backend and acceptance review

Reviewed submitted head `0a1eaef` and the original authorization procedures.
The submitted MFA session-view fix correctly exposes the strength of the
current verified Java decision. Go still authorizes through the live principal
and the Maps role and grant checks. The regression now covers a stronger
decision followed by a weaker current decision.

| Procedures | Backend review |
| --- | --- |
| P05-T002 | The Gateway scrubs client identity headers. Go derives the subject from the Java relay and uses the persisted Maps role, approval, activity and resource owner. Caller headers, query and JSON fields cannot confer a trusted role. |
| P05-T004 and P05-T011 | The routing publication guard requires a current MFA publisher and the applicable record and parent grants. The editor role alone fails. The atomic permission event and published-only projection retain their separate contracts. Java validates the original second-factor freshness across refresh. |
| P05-T018, P05-T019, P05-T020 and XC-T021 | The worker bearer is admitted solely on the exact job POST. Go reserves quota for the scoped client, revalidates the initiating Java relay, then locks the current resource and grant through projection and commit. Status, list and download check the initiating actor and current export authority. Downloads bind the current resource epoch. Job writes and redacted audit are atomic. |
| P05-T026 | The persisted Maps policy checks current authorization under the resource lock before looking up the actor-bound idempotency receipt. Replays receive the original result on current authority. The reviewed test asserts the independently calculated receipt key and the one edit event and outbox row. |

The worker had an information leak after job lookup. A valid worker received
403 for a job whose initiating Maps actor had been deactivated, and 404 for an
unknown job. The initiating Java session still authenticated.
[Negative reproduction](first-failure.json)

Go now returns the same non-disclosing result for current authorization
failures on a single job. The fix covers delegated execution and person status,
download and execute. Worker credential rejection and dependency failures keep
their own status. The composed regression compares error body and status with
an unknown job and checks that the denied job retains no result or completion
audit. The public-identifier control reads its actual published map resource.
The XC-T021 telemetry check requires correlation on each audited worker call.

The submitted acceptance receipt pointed to a superseded digest on eight
procedures. The submitted report and receipts are preserved. The reviewed
plan and ledger use new receipts generated from the reviewed branch and
its independently verified runtime.
[Submitted integrity finding](submitted-integrity.json)

P13-T025 requires actual release activation and rollback in a serving
composition that also replays the protected paths against current grants.
The procedure retains its open status. This review verifies the existing
public-release and private-authorization code boundaries.
[Release wiring review](P13-T025.md)

The reviewed Java/Go run passed 17 Chromium procedures, including the
nine prior P05 regressions. The isolated P10-T025 regression repeated both
variants on the same builds. All 17 native delivery cases and the affected
Go race checks passed. The native suite's first failure expected the former
403. The updated oracle compares the two refusals and restores the fixture
after a failed assertion.
[Regressions](REGRESSIONS.json) · [Native first failure](native-first-failure.json)

The acceptance check validates eight new closures at 444/507 scoped,
105/168 delivery and 63 open. P13-T025 is the sole unfinished target in the
batch.
