# Nine original procedures after Maps PR #21

Baseline Maps main `0517e21f` (PR #21 merged): 436/507 scoped, 97/168 delivery,
71 open. The frozen baseline ledger is `BASELINE-LEDGER.json`; the original
criteria and dependency edges are in `execution/CURRENT-BATCH.json`. The
earlier P05 batch plan is preserved at `../p05-completion/CURRENT-BATCH.json`.

Java heads are unchanged since PR #21: IdentityService `c649c7e` and ApiGateway
`a0078c5` on `codex/maps-production-integration` (fetched 17 November 2026).
Go source needs no change for the selected paths. The reused harness is
`.tools/p05-complete` (stack, images, browser), with the shared actor
`beforeAll` from `tests/e2e/maps-live/p05-authorization.spec.ts`.

| Target | Existing proof reused | New assertions on the shared stack |
| --- | --- | --- |
| P05-T011 | Publisher OTP-only 404 / OTP+password 200 publish (beforeAll) | Area mutation before/after MFA; OTP-only refresh; wrong password; strong refresh; logout cookie replay. Session strength and persisted counts as oracles. |
| P05-T004 | Same publish route | Approved editor owner denied; MFA publisher with read+publish publishes; `routing.permission_events` audit; anonymous public-route projection without author or reason. |
| P05-T002 | Forged header probes in P05-T015 (reads only) | Viewer self-grant and create with forged headers, query and body; actor role, grants and counts unchanged. |
| P05-T018 | beforeAll grant-revoked worker 404 | Person execute, poll, list and download for revoked-before-execution and revoked-after-execution jobs. Job rows and audit. |
| P05-T019 | beforeAll mixed-credential refusals | Public identifiers on 10 private routes; worker bearer on 12 out-of-scope operations; one permitted execute. |
| P05-T020 | none | Operator rotation on one client: old, new, revoked, expired and quota exhaustion carried across rotation. |
| XC-T021 | none | Real worker before and after revocation; ID, list and download; persisted state; redacted job audit; edge correlation lines. |
| P05-T026 | Native mutation controls | Playwright router drops the committed response; same-key retry; revoke and replay. Revision, event, outbox and receipt oracles. |
| P13-T025 | n/a | Blocked: [prerequisite check](P13-T025-BLOCKER.md). |

All new tests run in the existing serial shared-actor group. The publisher
tests run first, so they stay within the 5-minute Identity publisher freshness
window and the 5-per-5-minute OTP verify limit (four verifies on the publisher
phone). Expected runtime: about 3 minutes for stack startup and 3–5 minutes for
the browser group. Heavy concurrency is 1.

Affected regressions: browser type check, the six earlier shared-actor
originals (same group, rerun because `beforeAll` changed), and the
`maps-live` session group. No Go, Gateway or Identity source changes, so the
native and Java suites are not re-run.

Relevant pitfalls: CP-001, CP-018, CP-022, CP-033, CP-037, CP-045 and CP-046.
