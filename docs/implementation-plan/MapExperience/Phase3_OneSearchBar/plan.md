# Phase 3: one search bar

**Goal:** search is one field. The first screen is the map, the bar and the chips.

- The pill holds the field itself (`SearchField` of `@labouffe/ui`). On focus its icon becomes Back and Directions and Account step aside; suggestions, recent searches, Home and Work open in the
  same surface. The `results` level, its title and its field are deleted.
- **Phone:** the open list covers the map down to the keyboard. **Desktop:** it hangs from the bar at 380 px and the map stays usable.
- Enter opens the highlighted or first suggestion when it matches; otherwise it lists the results in the same place and pins them on the map.
- **Chips** sit under the bar on a phone and beside it on desktop. "More" opens the other groups.
- **First screen:** no panel. The Explore form goes: a coordinate can be typed in the bar, "In this view" moves to the keyboard help, Share to the account menu.
- **Controls:** Layers and Where am I, and zoom on desktop. Tilt and keyboard help move into Layers. The compass shows only when the map is turned.
- Keys: `/` focuses the bar, arrows and Enter choose, Escape closes. The skip link still lands on the field. A screen reader hears the number of suggestions.
- The press-and-hold hint shows once, after the first place was opened, not on the first screen.
