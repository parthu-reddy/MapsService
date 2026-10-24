# OG03 — Human responsibilities and current environment

## Where to provide resources

Put requested device reports, screenshots, recordings or written notes in this
folder's **`resources/`** subfolder. Use [checklist.md](checklist.md) to see what
was already provided and what remains missing; the agent maintains its marks.
The agent may copy supplied resources to the appropriate implementation/test
or evidence location and records the original path, SHA-256 and copy destination
in that checklist. Receipt, validation and readiness to use are separate.

## Docker: resolved

You started Docker. The agent verified server **29.7.2**, Docker Desktop
**4.87.0**, context `desktop-linux`, Linux arm64, 10 engine CPUs and
8,319,504,384 engine memory bytes. These describe Docker's VM, not the host's
total RAM or a production capacity rating.

The real PostGIS/Martin and Valhalla/Planetiler/Martin fixture probes now run.
No Docker repair, reinstall, reset or new permission is currently required.
Earlier failed-launch/socket evidence is preserved. The checksum-pinned Go
SDK is also installed under this project's `.tools/go/`; no system-wide Go
installation is needed for the current experiments.

## Browser: available; no permission action remains

The user's enabled-setting confirmation and screenshot are fulfilled. Native
IAB interaction subsequently worked, and a separately authorised, isolated
Chromium E2E rendered the actual Bengaluru sample. Prior disabled-setting
failures are retained as historical environment evidence; their cause remains
unconfirmed. No toggle repetition, browser-data reset, app restart or full CDP
access is requested. The agent did not change those controls.

Repeatable checks now use `python3 scripts/e2e/run.py` and project-owned test
browsers, fixtures and evidence. This implements the user's explicit automation
request. The agent must extend/reuse that suite rather than repeat manual flows.
A passing desktop or emulated test does not accept a physical-device cell.

## Supported clients: clarified; no platform choice required now

The user clarified on 2026-10-19: **“any device, android or iphone or web browser
just like google maps.”** The product target is the same responsive web map
and editor on Android, iPhone/iPad and desktop browsers. Controls must support
mouse, touch and keyboard. The existing main-plan feature scope and separate
research supplement remain unchanged.

The agent added labelled **Insert midpoint after vertex** and **Remove selected
vertex** controls. Essential vertex changes now have a button/form alternative
to precise dragging or right-click. The buttons have a 44-pixel minimum height.
The desktop keyboard sequence and narrow layout were actually tested.

| Target | Current evidence | Still required |
|---|---|---|
| Desktop web | Native IAB plus Chromium/Firefox/WebKit isolated E2E; current combined cell evidence recorded in the phase | Later full-product compatibility remains separate |
| Android browser | Chromium Android viewport/touch emulation and shared controls passed | Actual Android browser and physical touch input |
| iPhone/iPad browser | iPhone WebKit emulation, drawing/history and shared controls passed | Actual iOS/iPadOS Safari and physical touch input |

This is the existing P02-T007 feasibility input cell and the later P12-W05
browser/mobile acceptance work. It is not a request to choose one platform.
No Android/iOS compatibility pass is inferred from a resized desktop viewport.
The agent has no connected physical-device browser session at present.

### Human participation when physical-device testing is ready

Independent implementation continues. These steps apply when a physical device
and a verified preview connection are available; there is no immediate device
selection task.

1. Use an available Android phone/tablet or iPhone/iPad. Record the device model,
   OS and browser version. Both Android and iOS cells ultimately need evidence in P12; the P02-T007
   precondition needs an actual touch device, not merely emulation.
2. The agent must prepare and verify a way for that device to reach the preview
   before a test begins. The development server currently listens only on the
   Mac's loopback address. `127.0.0.1` on a phone refers to that phone; no phone
   connection or public preview URL has been established yet.
3. Once the agent supplies the verified device preview URL, open it. Tap
   **Multipart with hole**, choose **Part 2 · outer 0**, and tap **Select ring on
   map**. Drag a vertex. Choose a vertex, tap **Insert midpoint after vertex**,
   then **Remove selected vertex**. This deletion path needs no right-click.
   Zoom in through the map controls when proposed vertices would fall inside
   native first/previous-vertex closing targets.
4. Use **Undo**, **Redo**, **Switch style**, edit once more, then **Save and
   reload revision**. Confirm the other component and excluded hole remain.
5. Choose **Part 1 · hole 1** and change a vertex using the longitude/latitude
   form. Confirm Undo restores it. Check portrait/landscape, scrolling, zoom,
   the software keyboard, reachable controls and understandable error feedback.
6. Put the exact operations that worked/failed, device/browser versions and
   any screenshots or recording in `resources/device-testing/android/` or
   `resources/device-testing/ios/` inside this folder. Tell the agent when added. The agent must inspect saved
   geometry and retain evidence before accepting the cell.

**Remaining limitation:** physical-device environment and results are pending,
not permission or a product-platform decision. New-ring drawing and durable part identities are implemented in the candidate;
backend validation remains separately owned implementation work.

## Source inputs: still owned by OG02

The postal and OSM uploads are received. Exact provenance/terms/dates, a
separate directory and DEM remain under OG02; political acquisition is deferred.
No additional raw India upload is requested for current local experiments. Follow the separate
[OG02 instructions](../../OG02_SourceFeasibilityAndRights/HumanResponsibility/human-responsibility.md).
Do not treat successful synthetic engine builds as source admission.


## Current agent-owned checks and previews

- Original historical editor: `http://127.0.0.1:8765/`.
- Updated editor lifecycle: `http://127.0.0.1:8785/`.
- Self-authored cartographic fixture: `http://127.0.0.1:8787/`.
- Tiny actual Bengaluru OSM sample: `http://127.0.0.1:8788/`.

The agent's automated suite covers geometry/identity/history, unfinished edits,
keyboard and touch-emulated controls, rendered cartography and local assets.
Its current runs, failures and exact scope are recorded in the phase's
`implementation.md` and `evidence/P02/e2e/`. Visual script shaping and real
physical-device behaviours remain explicitly assessed separately. Nothing in
this section requests another map upload or device/platform decision.

These loopback URLs refer to this Mac. The agent must prepare and verify a
reachable device URL before asking the human to run the physical steps above.
No phone connection or public deployment has been established. Put requested
reports in this folder's `resources/`; the agent marks receipt separately from
validation in `checklist.md`.
