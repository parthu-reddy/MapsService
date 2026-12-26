# Phase 4 validation

```bash
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix apps/web run build && npm --prefix tests/e2e run typecheck
python3 scripts/dev/repository_guard.py
node scripts/navigate/replay.mjs --phase 4
```

## V1. Replayed trips

200 seeded trips for each row:

| Trip | Must hold |
| --- | --- |
| Three stops, a wrong turn after the first | The new route asks for stops 2 and 3 only. Each arrival is said once, in order |
| A route that passes stop 3 on the way to stop 2 | Stop 3 is not said early |
| Skip | One request, without that stop |
| Walking, 15 m noise, stopping often | "Left the route" wrongly in at most 1 of 200 |
| 45 s without a position on a straight road | The dot goes on, hollow, and is within 100 m when the position returns |
| 120 s without a position | It stops after 60 s, says so, and never passes a turn |
| A turn inside the gap | No `say_now` |

## V2. Layout, as a program

A browser script measures the driving view at 390×844, 844×390, 320×568 and 1280×800, with text at 100% and 200%, light and dark. It fails when the banner, End or the time left is cut off or covered, when a button is under 48 px, or when
the page scrolls sideways. In the dark and with the forced low-power form, the same.

## V3. Planted defects

The estimate passes a turn; the estimate never stops; a reached stop is sent again; walking uses the car's distance.

## V4. Battery record

`battery.json` beside this file: phone, system version, minutes, percent before and after, and the form used. A script checks that all eight runs are there, that each lasted at least 25 minutes, and prints percent for each hour. **It sets no pass
mark:** the user decides from the numbers.
