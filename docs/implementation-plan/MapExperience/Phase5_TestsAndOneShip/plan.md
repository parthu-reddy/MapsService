# Phase 5: tests and one ship

**Goal:** the main journeys pass for a visitor and for a signed-in user, then everything ships once.

## Where the tests stand (27 December 2026)

| Feature | Unit | Browser, local | Live site |
| --- | --- | --- | --- |
| Search, PIN, directions, steps, offline | yes | yes | Passed, 26 December (32 of 32 journeys) |
| Navigation, new route, voice | yes | yes | Made-up trip, 26 December. **Never on a real phone** |
| Category chips | — | one | One café check, 24 December |
| Copy address | — | — | **None** |
| Saved places: Home, Work, stars | yes | Preview only, with a made-up session and made-up answers (`staging_main_checks.mjs`, `if(preview)`) | **Never by a test**; the user saved and removed Home by hand |
| Private areas, saved routes, road notes, permissions, sign-out | some | yes, real sign-in; last recorded 24 and 25 December | Server answers only, 24 December. **Never in a browser** |

These local passes are older than the latest page changes; the suites this plan touches must run again.

## What is added

A few journeys, not every case. Main things once, plus one iPhone profile.

1. **Visitor:** mistyped home → the right place → Directions. Homes chip → only homes → tap → card → Show all.
2. **Signed in, local with real sign-in:** save Home, reload, find it in the bar, get directions to it, remove it; sign out and see no trace.
3. **Signed in, live:** the same with an owned test account, leaving nothing behind. Needs the user's yes and the account's sign-in at that time.
4. **Real iPhone, by the user:** the same visitor journey and two short trips with voice.

The whole CI (20 stages) runs once on the final version. One deployment, after a separate yes.

## The ship, in order

1. Push the gateway commit and comment on its pull request. Its pin and the index's are already in the Maps commit.
2. Clone the new index into `.tools/suggest/india-20261227` of the shipping checkout and run `national_services.py prepare` there. Never `push` it by hand: the deploy sends it right before the restart (CP-164).
3. Push Maps to `main` and run `ship.py`. It checks, builds the images, and restarts the search service and the gateway together with the page.
