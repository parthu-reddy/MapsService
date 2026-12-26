# Phase 2 validation

```bash
python3 scripts/testing/run.py --suite unit --package ./internal/routinggraph/... --package ./internal/nationalrelease/... --package ./internal/routing/...
make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
node scripts/navigate/replay.mjs --phase 2
```

## V1. The direction reaches the engine

Go tests with a fake engine that records what it got. For **each** of the paths (JSON, avoided roads, controlled, nearest open road) the first stop has the heading and no
other stop has one. Refused: −1, 360, 12.5, a heading on the second stop. Two headings give two avoided-roads keys. The log lines hold no heading.

## V2. The page asks little enough

`replay.mjs --phase 2` counts requests over 200 seeded drives with a fake server:

| Drive | Must hold |
| --- | --- |
| On the route, 25 m noise | At most 1 request in 200 drives |
| One wrong turn | Exactly 1 request, sent within 15 s of leaving |
| Wandering for 10 minutes, the server always answers | Never two requests within 15 s |
| The server always says "busy" | 3 requests, then none without a press |
| Back on the old route before the answer | The answer is dropped |
| Hidden page, standing still, poor position | No request |

## V3. Planted defects

The heading is lost on the avoided-roads path; the wait is missing after "busy"; an answer for an old position is used; a request is sent while hidden.

## V4. Browser

The journey of Phase 1, changed: the new route comes without a press. One run on `webkit-ios-emulated`.

## Not proved here

How often real drivers leave the route, and the load of many drivers. No load test belongs to this phase. The server's own counts after the ship show it.
