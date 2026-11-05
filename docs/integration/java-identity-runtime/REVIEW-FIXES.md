# Session lifecycle review corrections — 5 November 2026

This bounded follow-up fixes the two reproduced findings from the PR review.
It does not promote an original Maps procedure or establish production acceptance.

## Implementation checklist

- [x] A generation changed by activity/refresh makes the old request unavailable
  (503), without accepting its stale positive Java decision. Actual pending logout,
  missing relay, actor/session mismatch and expiry still deny authority.
- [x] Passive session status never expires the active cookie. A delayed denial for
  an older relay cannot erase the cookie installed by a newer login. Explicit
  logout still invalidates the relay and expires active cookies.
- [x] Logout uses a snapshot CSRF only when that snapshot is authenticated.
  An anonymous sign-in nonce cannot authorize logout; recover the retained relay
  proof through the existing exact-origin endpoint instead.
- [x] Extend existing Go TLS/store fixtures with concurrent activity/status,
  fresh-check recovery and denied-status cookie isolation assertions. Existing
  late-validation/logout, pending logout and CSRF tests remain in the selection.
- [x] Extend the rendered lifecycle suite with failed logout → open/cancel sign-in
  → retry logout. The shared fixture now distinguishes login/relay tokens,
  validates logout proof and observes the denial cookie. Previous equal-token
  fixtures could not expose this fault.

## Validation and reuse

CP-001, CP-009, CP-018, CP-042 and CP-044 apply. The Go concurrency test targets
an independent successful activity transition, not a permissive authority stub.
Browser work adds one distinct rendered recovery journey to the existing two;
run all five existing projects at both URL bases (30 scenarios total).
Only the affected Go identity/edge packages need a new local race run; unchanged
Java/native database suites retain their prior source-specific results. Hosted
CI performs the shared full checks for the new commit.

Local validation results and immutable browser report paths are recorded below
when execution completes. Browser reports use controlled HTTP fixtures, not a
combined deployed Java/gateway/domain/browser environment.

Original-delivery preflight on this clone reports a missing historical receipt
`evidence/acceptance/session/20261027T205003.194144Z/ledger.json`. This scoped
engineering correction makes no original-delivery closure claim and does not
reconstruct or alter that historical receipt.

Initial browser attempts retained their first failures: wrong project selector,
missing clone-local browser cache, then restricted Chromium launch (SIGABRT/EPERM).
The installed pinned browser cache and permitted isolated launcher are reused;
no browser or application security options are weakened.

The first permitted browser run passed eight scenarios before WebKit exposed
a fixture-only header inspection error: Playwright's abbreviated `headers()`
omitted Cookie. Even `allHeaders()` omitted Cookie in the subsequent WebKit interception;
a bounded diagnosis confirmed the cookie existed in its actual jar. The fixture
now reads `context.cookies(requestURL)` for this controlled response decision,
and `allHeaders()` for the logout proof header. The original failure is retained at
`evidence/integration/java-identity/browser/20261104T234923.986009Z/report.json`.

## Verified checks

- `go test -race ./internal/identity ./internal/edge`: passed with pinned Go
  1.27.3, local toolchain, readonly modules and two-process concurrency cap.
- Both new Go regressions fail against the pre-fix relay from `def0e6fc` via
  a temporary Go overlay: stale status incorrectly returns 200, and a denied
  status emits a deletion for the active cookie. The working source passes.
- Web and E2E standalone TypeScript checks: passed.
- Existing browser scope cancellation/fan-out checks: 2 passed.
- Root browser base: 15 passed, including all five existing desktop/emulated
  mobile projects; `evidence/integration/java-identity/browser/20261104T235148.998754Z/report.json`.
- Subpath browser base: 15 passed;
  `evidence/integration/java-identity/browser/20261104T235232.090476Z/report.json`.
- `git diff --check`: passed.

Both reported review findings are corrected with scoped regression coverage.
Prior native/Java/full-suite evidence remains tied to its recorded source
versions; these new results do not relabel it as execution of the new commit.

## Integration review corrections, 5 November 2026

Each defect below was reproduced before its fix. Each regression was then confirmed
by reintroducing the defect in a scratch copy and watching the named test fail.

| Defect | Correction | Regression |
| --- | --- | --- |
| A capabilities flood exhausted the one edge budget, so private session calls got 429. | `server.go` keeps separate capabilities, session and other budgets. | `TestEdgeBudgetsKeepPublicAndResourceFloodsFromSessionWork` |
| Any activity made a concurrent status/read return 503, and the browser cleared private scopes. | Resolve compares the credential, not the generation. Lost activity races reapply. The browser retries one 503/429 and clears on activity only for 401/403. | `TestJavaConcurrent*`, `TestJavaActivityLosingARaceReappliesToTheWinner`, `tests/map/session-controller.test.mjs` |
| After a failed sign-out and reload, no message or retry was shown while the relay stayed active. | Intent-held status publishes the unconfirmed message unless the server reports no relay. | `tests/map/session-controller.test.mjs` |
| Opening sign-in signed out other tabs without revoking anything, and another tab's login did not release a closed tab. | Starting a sign-in stays local. Flag removal makes the tab recheck the server. | `tests/map/session-controller.test.mjs` |
| A relay write failure after Java issued a credential lost both sessions. | The new relay is created first. Failures revoke or queue a revoke for the issued credential. | `TestJavaLogin*` |

`SessionController` moved to `apps/web/src/session-controller.ts` so `node --test`
can load it without JSX; `tests/map` already runs in CI. The earlier decision that a
changed generation invalidates a status snapshot is superseded: only a changed
credential does.

Earlier browser, native and Java results remain tied to the source versions they
recorded. They are not relabelled as runs of this change.
