# Phase 4: mistakes and improvements

Written on 23 December 2026, after the ship of `d95e89825`. A second agent closed the phase, because the first one reached its usage limit during the review.

## Result

| | 22 December, baseline | `8080496b7`, two runs | `d95e89825`, one run |
| --- | --- | --- | --- |
| Checks on GitHub | 663 s | 174 s | 160 s |
| Start of the first run to the pins | about 860 s | about 294 s | 207 s |
| Pins to the start of the deploy | 97 s of cleanup, and more | 97 s | 8 s |
| Deploy | 368 s | 280 s | 83 s (phase 5) |
| `ship.py` | 1,375 s | 698 s | 400 s, of which 99 s preflight |

The last ship changed one image. A ship that rebuilds more images takes longer up to the pins.

## Mistakes

- **Adding `checks` to `needs` would not have protected the pins.** With `if: always()`-style conditions a skipped job lets the next one run. The condition itself has to
  ask for `success`; all 4,096 combinations of results were tried (CP-140).
- **The report preferred the wrong checks.** When someone started `foundation-checks` by hand beside a ship, the report took that run's time instead of the checks the ship
  had waited for. Found on the real ship, fixed, and a planted defect now covers it.
- **A changed check broke its own tests' fixture,** which still had the old two-run shape. Changing what a ship looks like means changing the recorded example too.

## Not proven

- `private_again` and the closing rule of `ship_public.py`: only tested here. The first public window after the repository is private again will be the first real use.
- `gateway`, `mirror`, `join` and the 7-day refresh have not run on GitHub. The first publish after 29 December 23:40 UTC runs them.
- The scan checks of `validation.md`: on hold.

## Improvements for later phases

- The preflight (99 s) is now the longest part of a one-image ship before GitHub starts. It could run beside the hosted checks, because `pins` waits for those anyway.
