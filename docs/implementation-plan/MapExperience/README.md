# Map experience: find any place, filter the map, one search bar

Written 27 December 2026. Phases 1 to 4 and the local part of phase 5 are built on `claude/map-experience-f71c53`, not shipped; each phase's checklist says what is done. Prototype to click: [mockup.html](mockup.html) (places are real, streets are a sketch).

## What was found (live site `6f2e2de30` and the source data, 27 December 2026)

| Fact | How checked |
| --- | --- |
| "Keerthi Rendezvous" is in Overture as **"Keerthi Redezvour"**, 14 m from the point Google gives. Typed correctly it finds nothing; typed as the source has it, it is first. | `suggest` and `search` on the live site; `overture.ndjson` within 250 m |
| The type-ahead matches exact beginnings only. No code handles spelling. | `git grep` over `internal/suggest`, `internal/nationalrelease` |
| "Keerthi Residency" of Pai Layout is in neither source within 250 m. No change to search can show it. | Both source files |
| The map draws OpenStreetMap places only. None of the 3.8 million kept Overture places is on it. | Map at the point, against the 42 Overture places within 250 m |
| Homes carry wrong kinds: 15,152 `historic_site` and 10,362 `real_estate_service` rows have a home-like name. | Count over `overture.ndjson` |
| Category chips ask Nominatim (OpenStreetMap) for at most 10 places of 8 kinds. The other icons stay on the map. "Cafés" at Pai Layout: "Nothing found". | `SearchLevel.tsx`, `geocoder.go` `POIs`, live page |
| Two search boxes: the pill is a button that opens a sheet with the real field. | `Shell.tsx` `#map-search`, `SearchLevel.tsx` |
| The first panel shows longitude and latitude fields. A place card has five equal buttons. | Live page, phone and desktop |

The files named above are those of `6f2e2de30`; `SearchLevel.tsx` and the national `POIs` no longer exist.

A word-by-word match that allows one wrong letter in words of 4 to 7 letters and two in longer ones, first letter fixed, was tried on all names.
"keerthi rendezvous" matches **one** place, the right one; "jaybheri orange county", "prestige shantinikethan" and "my home booja" also find theirs.
"kirthi rendezvous" does not: `ee` against `i` needs a sound rule (phase 1).

## Design rules

1. **One search bar.** You type where you tap. Suggestions open in the same surface; there is no second field, title or "Search" page.
2. **The map answers.** A category chip filters the map itself: only the chosen kinds stay, with a count and "Show all". Several chips may be on.
3. **One main action.** Directions is the only filled button of a place. Save and Share are small; Copy sits on the address.
4. **Nothing technical first.** Coordinates can be typed in the search bar; their form goes. Keyboard help and tilt move into Layers.
5. **Never a dead end.** No exact match offers the nearest spelling. No place in view offers to look wider.
6. **Say only what we know.** No ratings, photos or opening hours: neither source has them for these places.

Colours, type and glass stay those of `@labouffe/ui`. Touch targets are at least 44 px, text meets WCAG AA in both styles.

## Phases

| Phase | Owns | Needs |
| --- | --- | --- |
| [1 Find any place](Phase1_FindAnyPlace/plan.md) | Spelling, homes named as homes (Go, index) | — |
| [2 Places and filter on the map](Phase2_PlacesAndFilterOnMap/plan.md) | Places in view, both sources (Go, page) | 1 |
| [3 One search bar](Phase3_OneSearchBar/plan.md) | Bar, chips, first screen (page) | 2 for the chips |
| [4 Place card and directions](Phase4_PlaceCardAndDirections/plan.md) | Card, directions start (page) | 3 |
| [5 Tests and one ship](Phase5_TestsAndOneShip/plan.md) | Missing tests, live check, one deployment | 1 to 4 |

All phases are built on one local branch and shipped once. The old layout is deleted, not kept beside the new one.

## Not in this plan

Adding missing places by users, photos, ratings and hours. A missing building such as Keerthi Residency needs a new data source or a way for people to add it: a separate decision.
