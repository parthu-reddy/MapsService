# Phase 2: mistakes and improvements

Results on 27 December 2026, on this Mac: 20 boxes equal to a plain scan of the source files (844 places, 47 that stand for a duplicate, 0 differences); 9 of 9 defects caught on the server and 9 of 9 on the page.

- **One layer name stopped the whole map.** The new layer was called `places`, as a layer of the base style is. MapLibre reports that as a map error, and the page treats any map error as a failed map, so it said
  "The map didn't load" over a map that was drawn. The type check, the build and the unit tests all passed. Look at the page once before writing its tests (CP-166).
- **The preview answered in a shape the page refuses.** Its made-up answers had no release headers, so the page dropped them as invalid, showed an empty list and said nothing. The preview now sends the live
  answer's own headers. A stand-in must be checked by the same rules as the real answer.
- **A cut answer must not count as a whole one.** The 200 most important places of a wide view are not all places of a closer one inside it. Moving closer asks again when the answer was cut.
- **The map's credit named one source of two.** Found only beside the prototype. It now says OpenStreetMap and Overture while our places are drawn.
- Every box of the server check was asked of the real local index, so the check after the ship is known to have answers (63 to 3,024 places each).
