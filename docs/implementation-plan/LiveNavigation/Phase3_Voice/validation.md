# Phase 3 validation

```bash
python3 scripts/testing/run.py --suite unit --package ./internal/routinggraph/... --package ./internal/routing/... --package ./internal/savedroutes/...
make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
node scripts/navigate/replay.mjs --phase 3
```

## V1. The answer

Go tests on the recorded engine answers of N3.1: the texts arrive unchanged; an empty one is left out; one over 512 bytes makes the answer malformed; an alternative route has its own texts.

## V2. The timing

`replay.mjs --phase 3` over seeded drives at 20, 40 and 80 km/h, on routes with turns 40 m, 150 m and 3 km apart:

| Must hold for every turn of every drive |
| --- |
| `say_now` is spoken once and ends before the turn, counting 14 letters a second |
| `say_ahead` is spoken at most once, and never after `say_now` |
| No sentence for a turn already passed; no two sentences at the same time |
| Muted: none. After unmute: only what still lies ahead |

## V3. The browser's voice

With a fake `speechSynthesis`: the first `speak` happens inside the press; a list with only remote voices gives no speech and the message; a page hidden and shown again speaks the next sentence; a voice that never
ends does not block the one after it.

## V4. Planted defects

A remote voice is accepted; the first speech waits for the position; the old sentence is not cancelled; `say_now` is repeated.

## Not proved here

That a person hears it. Emulated browsers do not show how a phone speaks. N3.9 does, as a person's observation.
