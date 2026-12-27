# Phase 2: places and the filter on the map

**Goal:** the map shows the places we have, from both sources, and a chosen category leaves only its places.

- **Groups**, one table shared by server and page through the contract: Homes, Food, Health, Shops, Schools, Hotels, Fuel, ATMs and banks, Parks, Transit, Worship, Offices.
  Each lists its OpenStreetMap and Overture kinds. A test fails when a kind with more than 1,000 rows has no group and is not named as left out.
- **Places in view.** New read `places?bbox=&groups=&limit=` in the search service, answered from the merged index, not Nominatim. The index gets its rows sorted by small map cells
  with the group beside each point, so a view reads only its own cells. At most 200 places, the most important first, plus the total. A box wider than about 20 km is refused with `ZOOM_IN`.
- **On the map.** Below zoom 15 without a filter: as today. From zoom 15, or with a filter, a map source holds the places in view. The map's own place icons are then hidden, so no place is
  drawn twice. Labels give way to each other through the map's own collision rules; a chosen place always keeps its label.
- **Moving the map** asks again 250 ms after it stops and drops late answers. Places already there stay until the new ones come: no flicker.
- The national release's `search/pois`, its eight fixed categories and the "Places of interest" switch are deleted. **Corrected while building:** the regional discovery service has a `/api/v1/pois` of its own,
  with its own database, tests and callers. It is another service and stays.
- The filter is in the shared link (`show=homes,food`), as public state like the style.

**Limits:** 95 of 100 answers under 150 ms on the server; the map keeps 55 frames a second with 200 places.
