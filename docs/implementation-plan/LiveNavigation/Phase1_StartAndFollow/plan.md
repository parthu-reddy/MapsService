# Phase 1: start and follow

**Goal:** press Start on a car route between two places and follow it by eye to the end. No server change, no voice.

## The parts

| New file in `apps/web/src/navigate/` | What it does |
| --- | --- |
| `progress.ts` | Pure. Takes the route and one position; gives the place on the route, the next turn, what is left, and whether you are on the route |
| `trip.ts` | Pure. The states of a trip and what moves it between them |
| `useTrip.ts` | Holds the watch, the screen lock and the page's visibility. The only file that touches the device |
| `useTripCamera.ts` | The camera: following, overview, recentre. Also the car and the route line in two colours |
| `DrivingView.tsx` | The banner, the bottom bar and the buttons. Loaded when Start is pressed, so that the first page load stays as small as now |

Reused: `fixReader` and `askForFix` (`map/location.ts`), `TURN_ICONS`, `stepText`, `routeTime`, the location dot, `keepClear`, the route lines.
`follow` in `useLocation.ts` and the trip must never both watch: Start stops following, and Locate me is hidden during a trip.

## Start

- A **Start** button on the chosen route card, beside Steps: filled, at least 48 px high. Steps stays as it is.
- Offered for a car route between two stops. Walking, cycling and more stops say in Steps that live navigation comes later. Truck is not offered.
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
   keeps a road that crosses itself from jumping ahead. A car that has left the route can come back anywhere, so all of it is then looked at.
2. Take the nearest segment whose direction is within 60° of yours. A place far from where your speed would have brought you counts as less near: 5 m for
   each 100 m. Ignore direction under 2 m/s, where it is unreliable.
3. **On the route:** within 40 m, or 2.5 times the reported accuracy if that is larger, at most 100 m. The car is drawn on the road. Where the phone tells the
   speed, the place moves on by it and is corrected by 40% of the difference, so that a jumping position does not make the car jump.
4. **Off the route:** three positions in a row, over at least 5 seconds, outside that distance or driving the other way. One bad position changes nothing.
5. A position with an accuracy worse than 100 m, or older than 10 s, moves nothing. The last place stays.
6. A car that left the route is back on it after two positions in a row.

These numbers are in `LIMITS` in `progress.ts`. The replayed drives set them. The real drives (N1.11) have not.

**A known limit:** a position cannot tell a flyover from the road under it, or a main road from its service road 10 m away. The page will sometimes be wrong there.

**Time left** is the time of the turns not yet reached, plus the unfinished share of the present one. **Arrival** is now plus that. It is an estimate from
typical speeds, and it is recalculated from where you are, not from when you started.

## States

| State | What you see | How it ends |
| --- | --- | --- |
| `following` | The view above | |
| `waiting` | "Looking for your position", last turn greyed. After 10 s without a good position | A good position |
| `off_route` | "You left the route", with **New route from here**. Before the car has been on it: "Go to the route" and how far | A press, or being back on the route |
| `paused` | On return to a hidden page: "Guidance stops while this page is closed", then `waiting` | A good position |
| `arrived` | "You have arrived", **Done**. Within 30 m of the end, or past the last turn and slower than 2 m/s within 50 m | The press |
| `refused` | Location was turned off for the site. The trip ends and says so | |

In Phase 1 *New route from here* is the ordinary directions request with your position as the first stop. The new route replaces the old one only when it arrives.

## Screen, reload and Back

- The page asks for the screen lock at Start and again each time it becomes visible. If the phone refuses, it says "Keep the screen on yourself".
- The trip is not a level of the sheet and is never written to browser history. Back and Escape ask "End the trip?" with Go on and End. A reload ends the trip.
- **A saved place and signing out:** a trip that is already running to a saved place goes on after a sign-out, in the memory of the page. The stops in Directions are
  cleared as before, so a new route then needs the destination again.
- The map can be built again during a trip (a lost graphics context or a changed style). The trip and its lines must survive that, as directions do today (CP-012).

## For everyone

- **Reduced motion:** the camera jumps instead of gliding, and the map stays flat and north up.
- **Screen readers:** the turn is read out when it changes and again near it, at most twice for each turn. Distances ticking down are not read.
- **Dark mode:** follows the page's present choice. **Contrast** of the banner is at least 7 to 1.
- **Text size** up to 200% keeps the turn and End visible.
- **Logs:** one line at the end of a trip with a random id, the seconds spent in each state and the cause of its end. No position, no route id, no distance.
