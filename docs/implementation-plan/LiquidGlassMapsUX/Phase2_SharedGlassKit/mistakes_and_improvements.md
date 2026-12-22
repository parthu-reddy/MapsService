# Phase 2: mistakes and improvements

22 December 2026.

## Mistakes

1. **Unit tests passed on a search list that did nothing on an iPhone.** The code cancelled `pointerdown` to keep focus, and jsdom has no
   default actions to lose. WebKit then drops the click of a touch. Only the gallery's WebKit run showed it (CP-131).
2. **A sheet that worked inside one page would have failed on another.** Nine primitives relied on some parent carrying `data-lb-ui`. Render
   every exported component alone, not only where it is used first.
3. **A guard was extended without checking that it ran where it mattered.** New names went into the no-duplicates list, but nothing applied that
   list to Maps. The planted duplicate showed it.
4. **Three behaviours of the sheet were right and unproven.** Planted defects survived until tests were added.
5. **labouffe's design gates were run late.** They live in another repository, so the plan's "design gates" line hid a 300-line limit that
   `Sheet.tsx` had already passed. Run them after the first component, not at the end.
6. **A `cd` through a link made the gates read another clone.** They find the app beside their own folder, by real path. Call them by full path.

## What worked

- Contrast computed over all real map colours changed two values that looked right by eye.
- A planted defect for every package, by the reviewer and not only the builder.
- Comparing tests by file and name, not by count, made the move of eight files safe.

## For the next phases

- Run `glass_gallery.mjs` after any change to the kit: 17 seconds, two engines.
- Bump the pin only to a pushed commit, then `labouffe_ui.py build`, then `npm --prefix apps/web ci`.
