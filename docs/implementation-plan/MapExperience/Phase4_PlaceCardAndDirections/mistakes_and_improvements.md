# Phase 4: mistakes and improvements

Results on 27 December 2026: 5 of 5 defects caught; card, directions and back pass in the visitor journey.

- **A true sentence became false by itself.** The distance "from the middle of the map" was right when the place was chosen and wrong a second later, when the map had moved there. The plan asked for it. Read a text
  again after everything around it has settled (CP-167).
- **The mark stayed on the map after its card was closed**, in the first version. It now goes with the card, and stays while directions lead from it.
- **A check read a field before it was filled.** "The destination is empty" was the check's own race, not the page's. It now waits for the value.
- "Probably homes" is what the card says for a place whose source files it under another kind and whose name is that of a home. The prototype says "Apartment or housing society", which is more than we know.
- Corrected on 27 December 2026, before the ship: the card named one place with a plural, "Probably homes". It now says "Probably a residential property". Of 708
  sampled names some are single houses, villas or whole societies, so "an apartment building" would be untrue for them.
- Beside a desktop's search bar the card had a second cross. The bar's now closes the card, also by keyboard, and the card's own shows only when the bar names nothing
  or the screen is a phone's. The first form of its test pressed a phone's map before it had settled and failed once; the page had said "The map is still loading".
