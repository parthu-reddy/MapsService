# Phase 4 checklist

Pitfalls: CP-010, CP-012, CP-038, CP-039, CP-042, CP-104.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P4.1 · Opus** (after P2.9, P3.9): Split `Workspace.tsx` into the hooks of plan §2 with **no visible change**.
      Unit tests first for the camera, selection, location and gesture logic. All existing specs pass unedited. Commit
      alone.
- [x] **P4.2 · Opus** (after P4.1): Build `Shell.tsx` and `navigation.ts`, with the sheet, camera padding, history and
      focus rules. Put today's search, postal, directions, private and Studio panels into sheet levels unchanged. This
      sets the pattern the next packages copy.
- [x] **P4.3 · Sonnet** (after P4.2): `useMapStyle`: switch theme and coverage with `setStyle`, no map rebuild; overlays
      return on `style.load` (CP-012 test).
- [x] **P4.4 · Sonnet** (after P4.2): `ControlCluster` and `KeyboardHelp`, with every shortcut in plan §2.
- [x] **P4.5 · Sonnet** (after P4.3): `LayersSheet`: style, coverage, elevation, roads, POIs, areas, states, highway
      classes.
- [x] **P4.6 · Sonnet** (after P4.2): `useMapGestures` and `WhatsHere`: long-press, right-click, the `P` key, parallel
      address and PIN lookups with skeleton rows.
- [x] **P4.7 · Sonnet** (after P4.2): `PlaceCard` and `InThisView`, with the required disclosures from phase 1.
- [x] **P4.8 · Sonnet** (after P4.4, P4.5, P4.6, P4.7): Delete `workspace.css`, `style.css` and the placeholder
      screen (`Workspace.tsx` went in P4.2). Rename "Atlas" to "labouffe Maps". Keep `:where(.app)` scoping (CP-104).
- [x] **P4.9 · Sonnet** (after P4.8): Finish the older specs only for the main checks in `validation.md`. List the other known failures as not tested. Never weaken an assertion. Typecheck.
- [x] **P4.10 · Sonnet** (after P4.8): Write the `phase4` checks, including `a11y_clean`, `glass_budget` and
      `panels_rehoused`, with planted defects.
- [x] **P4.11 · Sonnet** (after P4.9, P4.10): Run the main checks in `validation.md` that have not passed yet, and one iPhone run. Take the home, place, pin and layers pictures once.
- [x] **P4.12 · Opus** (after P4.11): Review the diff and the pictures; decide the stale place card fault first. Ask the user, then commit, ship through a Sonnet agent, one staging check. `PROGRESS.md` and lessons. Send the user the pictures.

## P4.1, 23 December 2026

`Workspace.tsx` went from 258 to 66 lines. Decisions that need no browser are in `camera`, `selection`, `gestures`, `filters`, `map-release` and
`location`, with 11 new unit tests; 12 of 12 planted defects are caught (one survived until the test for overlapping features was added). No browser
test was edited. On Chromium: map, assets, independent, start-up page, postal, private overlays, terrain, roads (11), saved areas (20), workflows (10) and
area studio (11) pass; map and start-up page also on the iPhone profile.

First failures kept: roads and saved areas were marked failed by "unrelated resources missing" with every test passing, because two suites ran at once and
each removes its own containers. One workflow test ran out of its 35 s under the same load, and passed in 22 s alone. Run Docker suites one at a time.

## P4.2, 23 December 2026

`apps/web/src/shell/` replaces `Workspace.tsx`: `Shell.tsx` (map, search pill, map status), `Levels.tsx` (the sheet and every panel, in its own chunk),
`navigation.ts`, `useNavigation.ts`, `space.ts`, `shell.css`. The pattern the next packages follow:

- A level is a name in `navigation.ts`, a title in `Levels.tsx` and a `<Panel>`. Panels stay mounted; only the current one is shown.
- The browser's history holds level names only, and a reload takes the stack up again. A dialog inside the sheet must stop its own Escape.
- `keepClear` gives the map its free part as MapLibre padding. No panel sets its own padding for the sheet. `madeRoom(event)` tells that move from the visitor's.
- `shell.css` uses package tokens only. The shell is not `.app`: the old page's rules (one hid the last button of any `nav` on phones) do not reach it.
- Startup JavaScript is 379.5 KiB of the 410 KiB budget. Putting the sheet in the first chunk made it 452 KiB, because of the animation library.

Verified: 213 map unit tests; 18 of 18 planted defects in `navigation`, `space` and `keepClear` caught; `mapexperience/shell.spec.ts` (4 tests) on
Chromium desktop, Chromium Android and WebKit iPhone emulation; two planted defects (studio Escape, selection lost on a pan) caught in the browser;
screenshots of every level looked at on desktop and phone. Not run: the older browser suites, which still look for the sidebar (P4.9).

First failures kept: the account level was empty where sign-in is unavailable; the Account button was hidden on phones; the other failed runs were
mistakes in the new test. `liquid_glass_plan.py` still reports "P4.1 ticked before P3.9": P3.9 is open and the user started phase 4 knowing it.

## P4.3, 23 December 2026

A theme change restyles the living map: `useMapInstance.ts` reads the style through the same verified assets and calls `setStyle` with `diff:false`,
because only a full replacement fires `style.load`, on which filters and overlays return. The latest theme wins. A map that is still being built, has
failed or has lost its graphics is built again in the chosen theme.

Deviation from the line above: a **coverage** change still builds a new map. Each coverage has its own release, asset checks and bounds.

Verified: type check; 213 map unit tests; the new browser test "a style change keeps the map, the selection and the filters" and two older shell tests
on Chromium desktop and WebKit iPhone emulation. Two planted defects caught in the browser: the map rebuilt on a theme change, and filters not put back.

Not covered: a theme change while a tile request is held. `workspace.spec.ts` has that case ("late tile response…") but still looks for the sidebar, so
P4.9 must bring it back. First failures kept: the first version of the test changed a filter after selecting, which drops the selection by design; on
the phone profile it tapped before the sheet had come to rest.

## P4.4, 23 December 2026

`ControlCluster.tsx` is one glass surface with Locate, Layers, Reset north (while turned), Tilt, Fit India, and on wide screens zoom and Keyboard
shortcuts; MapLibre's own buttons are gone. `shortcuts.ts` decides what `/`, `L`, `G` and `?` mean; they can be switched off in `KeyboardHelp.tsx`.

- Locate flies to the fix and shows a dot in its circle of accuracy. Pressed again, it follows the device until a drag, another move that leaves the fix
  off-centre, Escape on Explore, Clear, a refusal or a change of coverage. Positions are kept only in the marker and the camera.
- A failed request is seen in the same toast as a map failure. "View sharing is paused" is now only read out after a good fix: P4.7 must show the reason
  beside the disabled share button.
- The review removed `interrupt()`: a theme change no longer rebuilds the map, so it no longer cancels a request or stops following.

Verified: type check; 216 map unit tests; the gate, tag and guard tests; startup JavaScript 382.1 of 410 KiB; all shell tests on Chromium desktop and WebKit
iPhone emulation, and after the review the two affected ones again. Defects caught in the browser: the agent's own, and a drag that did not end following.

Not covered in a browser: a fix outside the coverage, and a device heading (both have unit tests of their logic). First failures kept: following ended on a
passing "position unavailable" (fixed); the other failed runs were the test's own assumptions or time-outs while other sessions loaded the Mac.

## P4.5, 23 December 2026

`LayersSheet.tsx` holds the layers level: style, roads, places, my areas and state first, then coverage, elevation and two disclosures. On/off choices are the
package's switches, also in `TerrainControl` and `PrivateAreas`. `map/theme.ts` decides the style: a style in the opened link, else the remembered choice
(`localStorage`), else Auto, which follows the system on the living map. The first map is built in the shown style. Links still name the shown style.

Verified: type checks; 219 map unit tests; the gate, tag and guard tests; startup JavaScript 382.3 of 410 KiB; the shell tests on Chromium desktop and WebKit
iPhone emulation, with the location dot and following kept over a style change; private projections 48 of 48 on Chromium, Firefox and WebKit. Planted
defects caught: a link's style ignored, the first map always built light, and a recalled view taken for a choice.

- **The review's defect got through at first.** The reload check ran after a location fix, which forgets the view, so there was nothing to recall. The check
  moved to where a view is remembered, and then caught it. The slow test is now two.
- First failures kept: a private road test ran out of 25 s once in Chromium and then passed alone and in the full run (cause not known); the all-browser run
  hit the runner's own 240 s limit; two runs timed out under another session's load.
- Run browser suites only on a quiet Mac: their time limits fail under load.

## P4.10, 23 December 2026

Built before P4.8, side by side with P4.6 and P4.7, because the gate touches no application file. `liquid_glass_ux.py phase4 --report FILE --evidence RUN` has the
eleven checks of validation.md. Sources are parsed by `liquid_glass_source.mjs`, CSS by the module's own tokenizer.

- `--evidence` is a map run directory. It counts only if the run passed and every file of `apps/web/src` and `shell.spec.ts` still has the hash that the run
  recorded, so evidence from older code is refused. `apps/web/index.html` and the shared package are not in those hashes.
- `--report` must come from a clean, committed tree with an unchanged `apps/web`. It does not record what the site served.
- Exceptions: two skip-link names that plan section 5 replaces, and the 2 s period of the location pulse, for which the package has no token. Each fails when
  it no longer applies. The review removed the exceptions for `studio.css`, `roads.css` and `country.css`; P4.8 converts them.

Verified: 82 tests of the gate; the guard. 37 of 37 planted defects caught, run again after the last edit.
On the tree of that day 2 of 11 pass, as expected before P4.8: the old styles, "Atlas", two components and the browser evidence are still missing.

## P4.6, 23 December 2026

A pin drops by long press (touch and pen, 500 ms, 8 px), right-click, `P` or "Drop pin at map centre" and opens the level "What's here": coordinates in both
orders with Copy, directions to and from, and the address and PIN lookups, which run side by side so that one failure never hides the other.

- One gesture drops one pin, also where Android reports its own long press; the click that ends it is no tap. No pin while a directions stop is being picked
  or in the studio. The pin lives in memory only: not in the link, history or storage. It outlives a change of style.
- It replaces "Pick on map", "Reverse lookup", "Reverse on map" and "Find PIN on map". "Postal boundary candidates" in the card stands for the explorer's
  "Postal point candidates" (interaction map updated). "Reverse lookup and nearby places" is now "Nearby places".
- Review: the card had lost the way to select a found place. Its places open in the search level again, with highlight and exact point (`PlaceRequest`).

Verified: types; 225 unit tests; 95 foundation tests and the guard; `shell.spec.ts` on phone 9 of 9, on desktop 8 of 9, where "controls and keyboard" timed
out at load 46 and passed alone; after the review the pin and place tests on both browsers. Planted and caught: a second drop per gesture, a click that still
taps, a card that does not start afresh for a newer pin. Startup JS 383.6 of 410 KiB before the review changes.
Not tested in a browser: signed-in area matches, a coverage change, real phones. Older specs that use the removed controls fail until P4.9.

## P4.7, 23 December 2026

`PlaceCard.tsx` shows name, class and address, then directions and Share; "About this data" holds the rest. `highlight.ts` marks the feature, `uncover.ts` moves the
camera only when the card would cover it, `InThisView.tsx` is the keyboard way to every feature. `ShareView.tsx` copies the link and says why sharing is paused.

The usage limit stopped its agent before the first browser result was read; another session finished it. On the merged tree (P4.6 and P4.7):

- **Two faults that only the phone showed.** Focusing Share raises the sheet, and the sheet's own camera move erased the link just made. The nudge that keeps a feature
  clear of the card emptied the list the visitor had come from, so Escape had nowhere to return to. Both moves are now told apart from the visitor's (`madeRoom`, `uncovered`).
- First failures of the test itself: a longitude compared as text (`77.60799999999995`), and a tap aimed at empty ground that the taller card had moved onto a road.

Verified: types; 231 unit tests; `shell.spec.ts` 10 of 10 on Chromium desktop before the two fixes and 10 of 10 on the iPhone profile across the runs after them.
Chromium after the fixes is covered by the full run of P4.8.

## P4.8, 23 December 2026

`style.css`, `workspace.css` and the placeholder screen are gone. `shell/panels.css` styles the panels until phases 5 to 7 rebuild them, and every stylesheet names
package tokens. `paintPage` puts the package's `.dark` on the document element before the first paint and at every change, so dialogs and the browser's own bar follow.

- A deployment without a release shows the shell with a message and "Retry map". Directions and the map controls that need a map are off, and no map is built.
- `credit.ts` folds MapLibre's attribution behind a short name. OpenStreetMap is named only where the full text names it. A phone shows the scale for 3 s after a zoom.
- Review: the message claimed "nothing has been published" for faults and lost connections too, so it now gives no reason. The bar stayed light in the dark. `isCapabilities`
  and its two tests had no caller left and were deleted. Two probe scripts looked for `api/v1/capabilities` in the page's code, which no longer asks for it.

Verified: types; 232 unit tests; 95 foundation tests, the guard and the shared sign-in checks; `shell.spec.ts` 24 of 24 and `foundation.spec.ts` 28 of 28 on Chromium desktop
and WebKit iPhone emulation; the gate 10 of 11 (`frame_floor` needs staging); all pictures looked at. The review's two defects were caught in the browser: the page
not repainted on a theme change, and Retry showing no check in progress. Startup JavaScript was 380.8 of 410 KiB before the review's small changes.

First failures kept: one start-up test ran out of 6 s taking its last picture, after all its assertions, in the first test of a cold browser (cause not known; the unchanged
suite then passed whole). `map-suite.sh` prints the previous run's results when the probe refuses to start, which looked like a pass; compare the evidence folder's time.

Not run: the two probe scripts (compiled only) and the VoiceOver specs. Left for phase 5: buttons in `SearchPanel` ("Select <id>") and `InThisView` ("Inspect <ref>") have
an accessible name that differs from their visible text.

## P4.9 and P4.11, 23 December 2026

Closed with the short list, inside the 15 minutes the user allowed. The page code (`apps/web`) is identical to P4.8, so its iPhone run and pictures stand.

| Main check | Result |
| --- | --- |
| Map loads, layers, place card | passed: `shell.spec.ts` 12 of 12 on Chromium after the helpers moved to `shell.ts`; iPhone 12 of 12 at P4.8 |
| Saved areas | passed, 20 of 20 on Chromium |
| Unit tests | 232 of 232 |
| Search | **not tested in a browser**: `mediagis/nominatim` 5.3 is not on this Mac. Check once on staging after the ship |
| Directions | **not tested in a browser**: not attempted. Check once on staging after the ship |
| Sign-in | **not tested in a browser**: the Keycloak image is not on this Mac. Check once on staging after the ship |

Also passed on Chromium: postal 40, metadata 9, private areas 2, terrain 2, area editor 11, roads 11 (before the last `shell.ts` edit).

Out of date, not a fault: `mapexperience/workspace.spec.ts:31` expects a move to clear the place card. The card stays by design (README decision 5).
Failing and not diagnosed: `compatibility/client.spec.ts:128` (no feature list at 640 px and 1.5 zoom), `workflows/flows.spec.ts:23` (1,990 listeners against 1,922 after six
rebuilds, a slow leak is possible), `areapublication` ("Sign in required to save an area").
Not tested: the rest of those suites, independent, assets, regional, releasepool, real accounts, VoiceOver, other browsers and real phones.

## P4.12: shipped, 23 December 2026

Shipped as `6cd5e1888` with P5.1, P5.2, P6.1, P7.1, P7.2 and P8.4 in one ship: 435 s, of which publish 228 s and deploy 91 s. No data was removed.

- **The ship ended `deploy_failed` although the site was good.** `web_sign_in` read only the entry script, and the page now names the sign-in from the shell's scripts. The check
  follows the named files now (`5bf54f01a`) and `stack.py verify` passes every check.
- `scripts/testing/staging_main_checks.mjs` on the live site: map, search, place, PIN, directions, the sign-in form, dark layers and page errors on desktop, map and search on the
  emulated iPhone, all passed on the second run. The first run failed three times on the script's own mistakes. Nobody signed in: that needs a real phone number.
- `frame_floor`: pan 60.0 fps on hardware graphics, floor 55.
- Open: `ux_baseline.mjs` presses controls of the old page for its search, PIN and directions timings, so those seven fail. Its page loads and frame rates work.
