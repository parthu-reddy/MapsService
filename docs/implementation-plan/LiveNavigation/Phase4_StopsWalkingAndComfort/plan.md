# Phase 4: stops, walking and comfort

**Goal:** the trips and conditions Phase 1 left out. The parts do not depend on each other, so they can be built and shipped one at a time.

## Several stops

- Each stop between is an arrival: "Stop 2 reached", then **Continue**, or by itself once you have driven 100 m on.
- The bottom bar shows the next stop, and a press shows the last one. Distances and times come from the legs.
- **Skip this stop** asks for a new route without it. A new route after leaving keeps only the stops not yet reached.

## Walking and cycling

- Walking: a flat map, 20 m to the route instead of 40, turns announced at 40 m and 10 m. The direction of a slow walker is unreliable, so the map keeps its last direction.
- Off the route takes longer to decide (six positions), because positions between buildings jump.
- Cycling: like the car, with the walking distance for "on the route". "Dismount and walk your bicycle" stays, and is spoken.
- **Motorcycle and scooter are not offered** (D6). When RS14 has a checked profile, it uses the bicycle's screen and the car's distances.

## Tunnels and lost signal

- When the signal goes on a road the route follows, the dot moves on by itself at the last speed, for **at most 60 seconds** and never past the next turn. It is drawn
  hollow, with "Position estimated". After that it stops and says so.
- A turn is never spoken as `say_now` from an estimated place.
- The answer does not say where tunnels are, so any gap is treated in the same way.

## Landscape and phone holders

The banner goes to the left third and the map keeps the rest. The page cannot lock the direction on an iPhone. Buttons stay clear of the rounded corners (`safe-area-inset`).

## Battery

The screen, the position and the moving map are the main costs, and only a phone can show how much each takes. Measured on one iPhone and one Android phone: 30 minutes, dark and light, the camera gliding and
jumping once a second. Then decide. The likely savings, in order: jump on straight roads and glide only near turns; draw nothing when standing; load no terrain or extra layers during a trip. If the phone asks to
save power, the page uses the saving form from the start.

## Left alone, on purpose

- **An installed web app:** see the [README](../README.md). Look again if a browser gives installed pages a position while hidden.
- **Offline maps:** the route and turns survive without a connection, but unseen map tiles stay blank.
