# Phase 2 validation

```bash
go test ./internal/routinggraph ./internal/routing ./internal/nationalrelease ./internal/regionalmap   # with the pinned Go, see the skill run-affected-tests
make contracts-check
node --test tests/map/*.test.mjs
node scripts/navigate/replay.mjs
python3 scripts/testing/mutate.py tests/map/mutations/navigate.json --out DIR
python3 scripts/e2e/navigate.py --project webkit-ios-emulated
python3 scripts/dev/repository_guard.py
```

## V1. The direction reaches the engine

Go tests with a fake engine that records what it got. For **each** of the paths (JSON, avoided roads, controlled, nearest open road) the first stop has the heading and no
other stop has one. Refused: −1, 360, 12.5, a heading on the second stop. Two headings give two avoided-roads keys. The log lines hold no heading.

## V2. The page asks little enough

`replay.mjs` counts requests over 200 seeded drives with a fake server:

| Drive | Must hold |
| --- | --- |
| On the route, 25 m noise | At most 1 request in 200 drives |
| One wrong turn | Exactly 1 request, sent within 15 s of leaving |
| Wandering for 10 minutes, the server always answers | Never two requests within 15 s |
| The server always says "busy" for ten minutes | 3 requests, then none without a press |
| Back on the old route before the answer | The answer is dropped |
| Hidden page, standing still, poor position | No request |

### Result, 26 December 2026: requests without a reason

"Before" is a request at each "You left the route". "After" waits 4 s and needs a good position. 200 drives each.

| Drive that stays on its route | Before | After |
| --- | --- | --- |
| Central Bengaluru, a loop, a crossing; 10 and 25 m noise | 0 | 0 |
| The same three; 40 m noise | 1, 6, 7 | 0 |
| The same three; 60 m noise | 36, 61, 45 | 0 |
| Hairpin, roads 40 m apart; 10, 25, 40, 60 m | 0, 27, 46, 84 | 0 |
| Parallel roads 15 m apart; 10, 25, 40, 60 m | 11, 25, 32, 78 | 0 |
| Standing for 14 minutes; 25, 40 m | 0, 36 | 0 |
| Behind a tunnel, 15 s of positions 60 m off that say so | 4 | 0 |
| **Behind a tunnel, the same, but the phone says 15 m** | 66 | **9** |

What remains: a phone that is wrong for longer than about 9 s and does not know it. The cost is one request and a new route from a wrong place; the next one comes after 15 s.
Not seen by any of this: a car on a service road beside its route, which the page takes for the route.

## V3. Planted defects

In `tests/map/mutations/navigate.json`: 32 for this phase, 59 with Phase 1. All are caught.

## V4. Browser

The journey of Phase 1, changed: the new route comes without a press. A second one: no route comes, three requests, Try again. On `webkit-ios-emulated`, light and dark: 8 of 8 passed.

## Not proved here

How often real drivers leave the route, and the load of many drivers. No load test belongs to this phase. The server's own counts after the ship show it.
