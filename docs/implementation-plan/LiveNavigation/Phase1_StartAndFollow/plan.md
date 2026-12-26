# Phase 1: start and follow

**Goal:** press Start on a car route between two places and follow it by eye to the end. No server change, no voice.

## The parts

| New file in `apps/web/src/navigate/` | What it does |
| --- | --- |
| `progress.ts` | Pure. Takes the route and one position; gives the place on the route, the next turn, what is left, and whether you are on the route |
| `trip.ts` | Pure. The states of a trip and what moves it between them |
| `useTrip.ts` | Holds the watch, the screen lock and the page's visibility. The only file that touches the browser |
| `useTripCamera.ts` | The camera: following, overview, recentre |
| `DrivingView.tsx` | The banner, the bottom bar and the buttons. Loaded when Start is pressed, so that the first page load stays as small as now |

Reused: `fixReader` and `askForFix` (`map/location.ts`), `TURN_ICONS`, `stepText`, `routeTime`, the location dot, `keepClear`, the route lines.
`follow` in `useLocation.ts` and the trip must never both watch: Start stops following, and Locate me is hidden during a trip.

## Start

- A **Start** button on the chosen route card, beside Steps: filled, at least 48 px high. Steps stays as it is.
- Offered for a car route between two stops. Walking, cycling and more stops say "Coming later" in Steps until Phase 4. Truck is not offered.
- The press asks for the position in the same way as a directions stop, so an old position is refused. It must be the press itself that asks
  for the screen lock and, from Phase 3, for speech.
- **If you are more than 100 m from the route,** the page does not start. It says how far away the route is and offers **Route from here**, which changes
  the first stop to your position and asks for a route. It starts only after another press on Start.
- The first time, the safety and privacy words of the [README](../README.md) are shown with **Start** and **Not now**. That they were seen is the only thing stored.

## The driving view

It covers the map and hides the search field, the sheet and the map buttons. From top to bottom:

1. **Banner:** the turn icon, the distance to the turn, the street or instruction in large type; under it "Then" and the turn after it, when that is
   within 200 m of the first. Exits of a roundabout show their number when the answer has one.
2. **Map:** tilted 50°, turned the way you are going, with you in the lower third. The road behind you is grey.
3. **Side buttons:** Overview, and Recentre when you have moved the map. From Phase 3, Mute.
4. **Bottom bar:** arrival time, time left, distance left, the words **no live traffic**, and **End**.

Distances in the banner are rounded for reading: 50 m steps under 500 m, 100 m under 1 km, then 0.1 km. Pressing the banner opens the list of turns.

## Where you are on the route

For each good position:

1. Look only at the shape from 50 m behind the last place to 500 m ahead, or further after a gap in the signal. This is quick on a 32,000-point route, and it
   keeps a road that crosses itself from jumping ahead.
2. Take the nearest segment whose direction is within 60° of yours. Ignore direction under 2 m/s, where it is unreliable.
3. **On the route:** within 40 m, or 1.5 times the reported accuracy if that is larger, at most 100 m. The dot is drawn on the road.
4. **Off the route:** three positions in a row, over at least 5 seconds, outside that distance or driving the other way. One bad position changes nothing.
5. A position with an accuracy worse than 100 m moves nothing. The last place stays.

Progress never goes back by more than 50 m. These numbers are first guesses: the replayed drives and then the real drives set them.

**A known limit:** a position cannot tell a flyover from the road under it, or a main road from its service road 10 m away. The page will sometimes be wrong there.

**Time left** is the time of the turns not yet reached, plus the unfinished share of the present one. **Arrival** is now plus that. It is an estimate from
typical speeds, and it is recalculated from where you are, not from when you started.

## States

| State | What you see | How it ends |
| --- | --- | --- |
| `following` | The view above | |
| `waiting` | "Looking for your position", last turn greyed. After 10 s without a good position | A good position |
| `off_route` | "You left the route", with **New route from here** | A press, or being back on the route |
| `paused` | On return to a hidden page: "Guidance stops while this page is closed", then `waiting` | A good position |
| `arrived` | "You have arrived", **Done**. Within 40 m of the end, or past the last turn and slower than 2 m/s within 80 m | The press |
| `refused` | Location was turned off for the site. The trip ends and says so | |

In Phase 1 *New route from here* is the ordinary directions request with your position as the first stop. The new route replaces the old one only when it arrives.

## Screen, reload and Back

- The page asks for the screen lock at Start and again each time it becomes visible. If the phone refuses, it says "Keep the screen on yourself".
- The trip is not a level of the sheet and is never written to browser history. Back asks "End the trip?" with End and Continue. A reload ends the trip.
- The map can be built again during a trip (a lost graphics context or a changed style). The trip and its lines must survive that, as directions do today (CP-012).

## For everyone

- **Reduced motion:** the camera jumps instead of gliding, and the map stays flat and north up.
- **Screen readers:** the turn is read out when it changes and again near it, at most twice for each turn. Distances ticking down are not read.
- **Dark mode:** follows the page's present choice. **Contrast** of the banner is at least 7 to 1.
- **Text size** up to 200% keeps the turn and End visible.
- **Logs:** one line at the end of a trip with a random id, the seconds spent in each state and the cause of its end. No position, no route id, no distance.
