# Nine original P05/P08 procedures after Maps PR #23

Baseline Maps main `64e3c611` (PR #23 merged): 444/507 scoped, 105/168 delivery,
63 open. The frozen baseline ledger is `BASELINE-LEDGER.json`. The original
criteria, dependency edges and per-criterion mapping are in
`execution/CURRENT-BATCH.json` (written by `build_plan.py`). The previous
batch plan is preserved at `../p05-xc-nine/CURRENT-BATCH.json`.

Java heads are unchanged since PR #22: IdentityService `c649c7e` and ApiGateway
`a0078c5` on `codex/maps-production-integration`. The reused harness is
`.tools/p05-complete` (stack, images, browser) from the PR #22 review clone,
renamed to the owned project `maps-review-p0508nine`.

## Composition and shared preconditions (CP-046)

All nine tests run inside the serial `original P05 shared actors` group of
`tests/e2e/maps-live/p05-authorization.spec.ts`. Its `beforeAll` creates and
exercises every actor the P05 precondition names on the same stack: anonymous,
viewer, editor A, editor B, the MFA publisher (OTP-only refused, OTP+password
publishes), the revoked user and the scoped `jobs:execute` worker (executes a
job, refused after grant revoke and after the Java session ends).

P08 needs canonical coverage with a hole and an island. The local stack's
coverage release `…0030` is a plain 75–80°E envelope, so `stack.py` now loads
the self-authored coverage from `tests/fixtures/areas/geometry.json` as release
`91000000-0000-4000-8000-000000000108` and mounts an edge areas config that
selects it. Startup asserts the hole (`west:1:1`) and island regions. P08 areas
use the fixture's `multipart_hole_island` case; each creation checks the
canonical summary against the fixture's independent GeographicLib oracle.

## Targets

| Target | Existing reuse | New on the shared stack |
| --- | --- | --- |
| P05-T023 | Native barrier pattern (`RevocationSerializesBeforeAndAfterSaveAndReplay`) | Operator row-lock barrier on the live database; both orders through Caddy/Gateway/edge; counts, epochs, event order, unknown-ID parity. |
| P05-T031 | P05-T026 replay fixture | Four forced orders (read and replay, each revoke-first and response-first) and new reads after revoke. |
| P05-T024 | P05-T025 public-map oracle | Java Identity `is_active=false` with live sessions; rendered layer clear bound; 401 on four protected calls; public map and tile bytes. |
| P05-T029 + P08-T036 | P06 overlay and studio steps | One real 5-minute idle expiry for two sessions of editor D; private layer/search clear; expired save; same-editor resume; other-account discard; storage and request audit. |
| P05-T030 | P05-T015 Martin and ingress probes | Untrusted client on the ingress network probing edge, Gateway, maps-public and internal service names; host port inspection. |
| P08-T026 | none | Stale and current archive; list/overlay/at-point/history for owner, reader and ungranted B. |
| P08-T032 | P06-T028 studio edit | Hole/island edit in the rendered studio; immediate owner read; B denial; basemap/public tile identity. |
| P08-T033 | P06-T029 held overlay | Held first authorised response in a fresh page; product revoke; authority refresh; DOM observer and pixels. |

## Expected runtime and regressions

Stack startup about 3 minutes; the browser group about 4 minutes plus the
5-minute real idle expiry. Heavy concurrency is 1. Affected regressions: browser
and web type checks, the earlier shared-actor originals (same `beforeAll`), and
the web unit tests touched by the session-controller change.

Relevant pitfalls: CP-001, CP-018, CP-022, CP-037, CP-046, CP-047, CP-048,
CP-049 and CP-050.
