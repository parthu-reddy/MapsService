# Phase 4 — Map shell

**Goal:** replace the three-column workspace with a full-bleed map and floating glass chrome. Every map interaction
that is not search, directions or personal (phases 5–7) moves to its new home here. The search, postal, directions, private and
Studio panels move into sheet levels **unchanged**, and phases 5–7 replace them one by one. The site can ship after this
phase with nothing missing. The old layout, its CSS and the
pre-release placeholder screen are deleted in this phase. Nothing old stays alongside the new.

## 1. Layout

```
┌──────────────────────────────────────────────────────────────┐
│ [≡ Search places, addresses, PIN codes        (avatar)]      │  ← SearchField on glass-float, top-start
│ (Restaurants)(Hospitals)(ATMs)(Petrol)(Pharmacy) →           │  ← Chip row (phase 5 fills it)
│                                                        [◎]   │  ← control cluster, top-end:
│                    full-bleed MapLibre canvas          [◇]   │     Locate · Layers · Compass(when rotated)
│                                                        [⤢]   │     · 3D tilt · (+/− desktop only)
│                                                              │
│ ╭────────────────────────────╮                               │
│ │ ━━  sheet (peek/half/full)  │   ← Sheet: bottom on < 768 px,
│ │ Home · Place · Directions…  │     floating-start card ≥ 768 px
│ ╰────────────────────────────╯           © OpenStreetMap · ⓘ │  ← attribution pill, always visible
└──────────────────────────────────────────────────────────────┘
```

- **Phone (< 768 px):** the search pill sits at the top inside the safe area. The control cluster sits at the
  top-end, below the search pill. The sheet starts at `peek`, showing "Explore nearby" and "In this view". The map
  padding follows the sheet height, so `fitBounds` and `easeTo` never hide content under the sheet.
- **Tablet and desktop (≥ 768 px):** the search pill sits at the top-start, 380 px wide, and the sheet is a
  floating card directly under it. The control cluster sits at the top-end with zoom buttons. Map padding follows
  the card's width.
- **Attribution** stays always visible as a short "© OpenStreetMap" pill (ODbL), and ⓘ expands the full text. Scale
  bar: metric, subtle, shown on desktop and hidden on phones until the map is pinched.
- `env(safe-area-inset-*)` is honoured everywhere. Nothing ever scrolls the page: the document is
  `100dvh`, `overflow: hidden`, and only the sheet's inner region scrolls (avoids CP-038 overflow).

## 2. Component architecture (rewrite of `Workspace.tsx`)

`Workspace.tsx` today is one 251-line component with about 45 `useState`/`useRef` values. **Step one is a split with no
visible change:** the hooks below move out, the old layout stays, and every existing spec passes unedited. Commit it alone.
Only then does the layout change. Split by
responsibility. Behaviour moves, and validators and epochs are kept unchanged:

| New module | Owns (moved from) |
| --- | --- |
| `map/useMapInstance.ts` | MapLibre construction and disposal, `transformRequest`, the error, webglcontext and idle wiring, `RequestEpoch` (the map-construction effect) |
| `map/useMapStyle.ts` | theme and coverage → `map.setStyle(style, {diff:true})`; re-apply filters and overlays on `style.load` (CP-012) |
| `map/useCamera.ts` | `easeTo`/`flyTo` with a 900 ms cap and padding from the sheet; reduced motion → `jumpTo`; view memory and share-link pausing (`view-state.ts`, `publicCamera` logic) |
| `map/useSelection.ts` | tap → `queryRenderedFeatures` → selection plus `feature-state` highlight; rehydrate once from the pinned release; selection persists across moves (README decision 5) |
| `map/useLocation.ts` | locate, coverage check (CP-039), permission revocation, clearing (`clearLocation`, `locate` and the permission effect) |
| `map/useMapGestures.ts` | long-press (500 ms, 8 px slop) and `contextmenu` → dropped pin; keyboard `P` drops a pin at the centre |
| `shell/Shell.tsx` | layout, `Sheet` and the navigation stack, toasts, live regions, skip links |
| `shell/ControlCluster.tsx` | Locate, Layers, Compass, Tilt, Zoom (`IconButton` from `@labouffe/ui`) |
| `shell/LayersSheet.tsx` | style, coverage, elevation, roads, POIs, my areas, state boundaries, highway classes |
| `shell/WhatsHere.tsx` | dropped-pin card: coordinates (lon/lat and lat/lon copy), reverse place, PIN, custom areas, actions |
| `shell/PlaceCard.tsx` | selected tile feature: name, class, address, an "About this data" disclosure (reference, release, source, layer) |
| `shell/InThisView.tsx` | keyboard list of visible features (from `browseFeatures`) |
| `shell/KeyboardHelp.tsx` | `?` overlay: pan, zoom, rotate, tilt, drop pin, search focus (`/`), layers (`L`), locate (`G`), Escape |

`main.tsx` collapses to `startup()` (phase 3) → `<SessionProvider><Shell/></SessionProvider>`. The pre-release
"A good map starts with good data" screen, `style.css`, `workspace.css` and the inline `style={{display:'block'}}`
mains are deleted. While the release is unavailable the shell still renders. The map area shows a calm empty
state with a Retry action, driven by `capabilities`.

## 3. Navigation stack in the sheet

A small reducer, `shell/navigation.ts`, unit-tested in `tests/map/navigation.test.mjs`:
`home | results(query) | place(ref) | pin(point) | pin-code(code) | directions(state) | steps(routeId) |
account(section) | studio(tool)`. Rules:

- Push on drill-in, and pop on Back, Escape or swipe-down from `peek`.
- The browser history mirrors the stack (`history.pushState`), so the hardware Back key on Android works. A
  reload restores only the public parts that `viewLink` already shares (README decision 6: private state is never
  put in the URL).
- Opening a level sets the sheet detent (place → `half`, steps → `full`) and moves focus to its heading. Closing
  returns focus to the element that opened it.

## 4. Interactions and how they feel

| Interaction | Behaviour |
| --- | --- |
| Tap a feature | The highlight fades in over 160 ms (`feature-state` line or casing on the hit layer). The place card slides to `half`. The camera eases only if the feature would sit under the sheet. |
| Tap empty map | Dismisses the place card back to `home`. In phones' immersive mode it also hides the chrome; the next tap shows it again. |
| Long-press / right-click | A pin drops with a spring. `navigator.vibrate(10)` fires where supported. The "What's here" card opens. Reverse lookup and PIN at-point load **in parallel**, with skeleton rows. |
| Pan, zoom, rotate | Selection and cards stay. The compass appears when the bearing is not 0. Tapping it eases north-up. |
| Locate | The first press asks for permission and then flies to the fix. The marker pulses within the accuracy circle. The second press follows the heading where available. Escape clears it. Outside coverage it shows a toast with the CP-039 message, and no marker is drawn. |
| Theme | Auto, Light or Dark. The style is swapped with `setStyle(diff)` and the map is not rebuilt. Overlays re-install on `style.load` (CP-012). |
| Coverage switch | Fits India, or the Bengaluru detail region, with `flyTo`. |
| Errors | Map and graphics errors appear as a glass toast with Retry. The visually hidden `role=status` "Map status" region keeps its name for tests and screen readers. |
| Loading | Skeleton rows in cards. A thin top progress shimmer on the search pill appears while any request is in flight for more than 300 ms. Nothing blocks the map. |

## 5. Accessibility (not negotiable)

- Every Phase 1 inventory row with a target in this phase exists with the specified role and name.
- Skip links: "Skip to map", "Skip to search", "Skip to panel".
- The canvas keeps `aria-label="Interactive public map"` and its keyboard help. Every gesture has a keyboard
  equivalent (`P` drop pin, the "In this view" list, the layers sheet).
- `axe-core` finds no serious or critical violation in each captured state (home, place, pin, layers), light and dark.
- Targets are at least 44 × 44 px. Focus rings use the `--color-maps-accent` ring token and are visible on glass.
- Toasts use `role=status`. Errors use `role=alert` only when the user's action failed.

## 6. Performance with glass over WebGL

- At most four `backdrop-filter` surfaces are visible at once: the search pill, the cluster (one surface for the
  group, not one per button), the sheet and one toast.
- The sheet's inner content is solid (package rule), so the blur covers only its header strip and rim.
- Phase 1's frame-rate baseline is the floor. If a pan drops below 55 fps on desktop Chromium, apply
  `.map-moving` (set on `movestart`, cleared on `moveend`) to lower the blur radius to 12 px while moving. It is a
  token value, defined in the package.

## Out of scope

Search behaviour (5), directions (6), account and Studio contents (7), and the cartography itself (8). This phase
places their entry points: the search pill opens `results`, the Directions action opens `directions`, and the avatar opens
`account`. Each level holds today's panel until its phase replaces it. Panels that national mode hides today stay hidden.
