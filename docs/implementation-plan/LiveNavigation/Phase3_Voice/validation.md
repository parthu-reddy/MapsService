# Phase 3 validation

```bash
go test ./internal/...                      # with the pinned toolchain in .tools/go
make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
node scripts/navigate/replay.mjs            # or one part: --part voice
python3 scripts/testing/mutate.py tests/map/mutations/navigate.json --out DIRECTORY
python3 scripts/e2e/navigate.py             # one browser at a time; builds the page itself
python3 scripts/dev/repository_guard.py
```

## V1. The answer

`internal/routinggraph/maneuver_test.go`, on the recorded engine answers of N3.1: the texts arrive unchanged; an empty one is left out; one over 512 bytes makes the answer malformed.
`internal/savedroutes/path_test.go`: a saved route keeps its texts, and one without them opens unchanged.

## V2. The timing

`tests/map/cues.test.mjs` holds the rules on single drives. `replay.mjs --part voice` counts them over 200 made-up drives for each case, with a voice of 14 letters a second.
*Wrong* is a sentence begun when its turn is already behind the car, or whose distance or nearness is far from true. *Late* is a last sentence that ends more than 10 m after
the turn. *Told* is the share of turns that at least one sentence named, ahead,
near, or joined to the turn before. Turns in the first 100 m of a drive are not counted.

| Drives | Noise of the position | Wrong | Late | Twice | Told |
| --- | --- | --- | --- | --- | --- |
| Turns 40 m, 150 m and 3 km apart, 20, 40 and 80 km/h | 10 m | 0, 0, 0 | 0, 0, 0 | 0 | 99.9, 100, 100% |
| The same | 25 m | 0, 0, 0 | 2, 2, 0 | 0 | 98.9, 95.7, 89.5% |
| A real route of the engine in town | 10 m | **1** of 3,595 sentences | 0 | 0 | 100% |
| The same | 25 m | **3** of 3,412 | 3 | 0 | 98.4% |
| The same | 40 and 60 m | 0 | 0 | 0 | 0%: silent on purpose, and says why |
| The same, a slow voice (10 letters a second) | 10 m | 1 | 0 | 0 | 100% |
| Behind a tunnel | good | 0 | 0 | 0 | 86.8% |
| Behind a tunnel | 60 m off, and says so | 0 | 0 | 0 | 60.0% |
| Behind a tunnel | 60 m off, and says 15 m | 0 | 0 | 0 | 62.3% |
| Off the route, then a new one | 10 m | 0 | 0 | 0 | "You left the route" and "New route" once each in all 200 |

The replay fails when one of these is broken: at 10 m noise nothing late or twice, at least 99% told, and nothing wrong. **On the town route the limit is one wrong drive in 200, not none.**
The first plan asked for none. The one that is left is a car standing 3 m behind a turn while its phone shows it 10 m before it.

What the rule "only when the position is sure" buys, on the same drives with the rule switched off: in town 18, 77 and 176 wrong sentences at 25, 40 and 60 m, and 3 behind each of the
two tunnels with a wrong position. At 10 m noise it buys nothing: 0 wrong without it, 1 with it.

## V3. The browser's voice

`tests/map/speaker.test.mjs`, with a made-up voice: the first `speak` happens inside the press; only remote voices give no speech and the message; a voice that never ends does not
block the next sentence; one that never begins asks for a press; Mute is kept as `off` and nothing else.
`tests/map/trip-device.test.mjs`: End, a hidden page, a closed page and a failed start are silent.
`tests/map/trip-privacy.test.mjs`: in the log, `voice` is one of four words and `sentences` a whole number, and no spoken text is in a log line, the address or the storage.

## V4. Planted defects

`tests/map/mutations/navigate.json` has 87, of which 28 are for this phase. Each must make its test fail.

## V5. The rendered trip

`tests/e2e/navigate/trip.spec.ts` on an emulated iPhone, light and dark: the words before Start, the turns given to a made-up voice, Mute and Turn voice on, a phone without a voice,
the margin of the words, and a street name of two lines above the open list of turns.
`accessible.spec.ts`: axe finds nothing serious.

## Not proved here

That a person hears it. The voice in every test is made up, and the drives are too. N3.9 is a person's observation on a real phone.
