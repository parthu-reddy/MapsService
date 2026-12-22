# Phase 6 — Directions

**Goal:** getting directions feels like asking a friend. Pick a destination, see the route at once, compare options,
and drag to adjust. Today the user types longitude and latitude into 2–16 rows, presses Calculate, and reads plain
instruction text with no turn icons or road names.

## Backend (Go, contract rewritten in place)

### 6.1 Expose what the engine already returns

Valhalla's JSON route answer, which Go already reads, carries a numeric `type`, `street_names` and
`roundabout_exit_count` for each maneuver. The `Maneuver` struct in `internal/routinggraph/route.go:54` keeps only the
instruction, distance, time and shape indexes. Use the enum in `internal/nativevalhalla/enginepb/directions.pb.go` only as
the list of possible `type` values. Add to each
maneuver:

- `type`: a stable string enum mapped from the engine enum (`start`, `destination`, `continue`, `slight_right`,
  `right`, `sharp_right`, `u_turn_right`, the left equivalents, `ramp_*`, `exit_*`, `stay_*`, `merge*`,
  `roundabout_enter`, `roundabout_exit`, `ferry_enter`, `ferry_exit`, and others). An unknown engine value maps to
  `continue` and is logged with `error_kind:"unknown_maneuver_type"`. It is never passed through raw.
- `street_names`: ≤ 4 names, each ≤ 256 bytes.
- `roundabout_exit_count` where the engine provides it.

Add to each route a `summary` with `via`: up to two street names covering the longest distance, computed in Go from
the maneuvers. Update `checkDirections` (`apps/web/src/map/directions.ts`) and the routing contracts
(`contracts/openapi/routing-directions-candidate-v1.json`, `routing-candidate-v1.json`) in the same change.

### 6.2 Alternatives on the country graph (measured, then decided)

`routinggraph` already asks for 2 alternates on two-stop routes (`directions.go:126-128`). Country scope turns them off in
three places: the client sends `alternatives:false`, the server refuses `true` (`internal/nationalrelease/routes.go:59`), and
its capabilities say `alternatives_supported:false` (`:38`). Source-policy retries also drop alternates on purpose, and a test
holds that. Measure on the Oracle host, one engine replica, the country graph with alternates on the corpus pairs
(p50/p95 latency, worker memory, `TOO_COMPLEX` rate):

- If p95 ≤ 4 s and the per-request budget holds, enable alternatives for country scope. Change the client, the
  refusal, the capability and the answer's flag (`routes.go:99`) together. A retried request still returns one route.
- Otherwise keep one route and record the measurement. The UI handles both shapes from capabilities, and does not
  depend on the decision.

### 6.2b Endpoints that are not on a public road

On 22 December, three of six plausible Bengaluru pairs were refused on the live site: two with `ROUTE_ACCESS_REJECTED` (an endpoint
on a private road) and one with `NO_NEARBY_ROAD`. One was a pair of mapped address points. Today the user is asked to try another
point. With one-tap directions from a place or a dropped pin, that would be a common dead end. Before the client work, measure how
often it happens over the search corpus, find where the endpoint is chosen and which rule refuses it, and propose a fix that keeps
access restrictions honest, for example routing to the nearest public road and saying so. P6.3 decides.

### 6.3 Latency for "live" adjustment

Dragging a stop re-requests the route. Record the corpus p95 for country and regional scope (from phase 1). The
client re-requests on drag end, not during the drag, so the server sees no extra load. No server change unless the
measured p95 exceeds 4 s. If it does, profile the engine call before changing anything.

## Client

### 6.4 Directions level

- **Entry points:** Directions on a place card (destination set), long-press "Directions to here" or "from here",
  or the search pill's route button. The origin defaults to **Your location** when permission is already granted.
  Otherwise the origin field is focused with suggestions (phase 5 omnibox in "pick a stop" mode).
- **Stops:** "From" and "To" rows with a swap button and "Add stop" (up to 16, per the server limit). Rows are
  reordered by dragging a handle, with arrow-key equivalents. Each stop is a draggable pin on the map. Dropping it
  updates the stop and recalculates. Coordinates are still accepted typed into a stop field.
- **Mode:** a `SegmentedControl` for Car, Bike and Walk, plus "More" for Truck (dimensions sheet with the existing
  validation and limits) and Avoid ferries. Unavailable modes from capabilities are shown disabled, with the reason
  in their accessible description.
- **Auto-calculate:** a route is requested as soon as the stops are complete and valid. A request already in flight
  is cancelled by a newer one (`RequestEpoch`). The capability check happens once in `startup()` (phase 3), so it no
  longer adds a round trip. There is no Calculate button. "Try again" appears only after a failure.
- **Route cards:** for each route, the duration in large type, the distance, the `via` summary and "Typical time ·
  no live traffic". The live-traffic disclosure comes from `eta_model:"static_model"` and stays honest. The selected
  route is drawn in the accent colour with a soft casing and glow. Alternatives are grey and tappable on the map.
  The camera fits the selected route with padding for the sheet.
- **Steps level:** turn icons from `type` (lucide icons mapped in one table), the instruction, street name and
  distance. Tapping a step eases the camera to it and shows the step dot. The previous and next step can be reached
  with the arrow keys.
- **Save route** (signed in): the existing saved-routes behaviour (`SavedRoutePanel`) becomes a Save action on the
  route card, plus "Your routes" in the account section (phase 7). The required saved-path and selection semantics
  are unchanged.
- **Road notes** on the route (signed in, private road inspection) move from the sidebar to a "Road details" action
  on the steps level. Their privacy behaviour is unchanged (`onPrivateFocus`, link pausing).

### 6.5 Map drawing

- Line layers are installed once and reconciled on `style.load` (CP-012). Their colours come from tokens. Those are
  read in JS through `getComputedStyle` on the shell root, so the map line and the UI accent never drift apart.
- Pins: origin, destination and numbered intermediate stops use `mapMarker` tones from the package.

## Out of scope

Turn-by-turn navigation with live GPS following. That needs continuous location (`watchPosition`), which the current
privacy design deliberately avoids. If wanted, it is a separate plan. Analyses (matrix, isochrones, optimise, match)
stay in Studio as they are (phase 7).
