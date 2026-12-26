# Phase 1: mistakes and improvements

Written 26 December 2026, after the build and before any real trip. Add what the two real trips show (N1.11).

## Mistakes

- **The first limits were guesses, and the made-up drives showed it.** A trip ended up to 86 m too early with 25 m of noise. Arrival is now 30 m (50 m when slow) and
  the band of the road is 2.5 times the accuracy.
- **A hidden page turned from "paused" into "waiting"**, because the clock went on. A test found it.
- **"You left the route" was said to a car that had never been on it.** It now says "Go to the route."
- **"Beta" could not be read on Start**: a general rule for small text made it grey on green. The axe check looked only at the driving view, so nothing failed. A picture
  showed it. The contrast of the label is now tested.
- **End and Recentre were 50 and 44 px high although the stylesheet said 52.** The shared button writes its size on the element itself, which wins. Measure the drawn button.
- **With text of twice the size the bar covered the car.** The camera used a share of the screen. It now measures the banner and the bar.
- **"Whole route" put the route too low**, with the car under the scale: MapLibre adds the padding of one call to the padding it already has.
- **New texts broke the wording rule** (whole sentences, 130 characters at most). Run `tests/map/comfort.test.mjs` as soon as texts are written.

## Mistakes in the browser test

- The development server does not serve the map's worker file, so the test uses a build, which takes about 2 s.
- The first answer to a failed arrival ("the car jumped too far") was not the cause. The made-up new route ran straight through the blocks. Reproduce before explaining.
- A real phone goes on telling its position while the car stands. A test that stops telling it never arrives.

## Known limits

- Roads 15 m apart, and with 25 m of noise roads 40 m apart, cannot be told apart: in the hairpin case 27 of 200 made-up drives said "You left the route" wrongly.
- After a stretch without positions the page needs up to 5 s, and two positions, to find a car that is somewhere else on the route.
- Emulation proves nothing about a real phone: its GPS, the screen lock, heat, battery, or reading in sunlight.

## For the next phases

- Tune `LIMITS` only with `scripts/navigate/replay.mjs`, and then with what the real trips show.
- `tests/e2e/navigate/fixture.ts` answers everything the page asks for. Phases 2 and 3 can use it as it is.
