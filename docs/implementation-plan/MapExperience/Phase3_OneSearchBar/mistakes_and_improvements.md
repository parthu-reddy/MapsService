# Phase 3: mistakes and improvements

Results on 27 December 2026: 6 of 6 defects caught; the visitor journey passes on desktop and iPhone, light and dark.

- **The first letter typed was lost.** The field selected its text one frame after it opened, and that frame could come after the first key: "keerthi" became "eerthi". The text is now selected in the same step
  as the opening. Anything done "a frame later" to a field races with typing.
- **A tool that knows the old shell passed on its own fixture and failed on the page.** `liquid_glass_ux.py phase4` had 22 stale names before this work and still has them; its tests use a small copy of the shell.
  Its rules for glass, panels and the keyboard dialog now follow the new shell. The stale names are left for a separate decision.
- **Components can be tested without a browser.** `tests/map/render.mjs` compiles a component with the page's own bundler and draws it once. "Exactly one field" and "one filled button" take milliseconds there.
- On a phone the open list covers the whole map, as the plan says; the prototype shows the map under it.
- **The first screen has no panel now, and two older rules relied on one.** Both were found by the signed-in journey of phase 5, not by any test of this phase (CP-168):
  - the map slid by half a card when it was built again at sign-in, because a card not measured yet was taken for no card;
  - a reload or a shared link moved the map by half a card, and again at every reload, because the page kept the middle of what the card leaves free and opened without the card.
- **The first load grew past its budget,** 425 KiB of 410, and nothing said so until the budget was looked up. The search code, the saved-places requests and the recent searches now arrive when they are first needed:
  409.6 KiB. Weigh the build whenever a part moves into the first screen.
