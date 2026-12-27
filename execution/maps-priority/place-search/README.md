# Finding homes and shops by name

Task of 25 December 2026: apartments, societies, layouts and small shops findable by name from the open data already held.
Both sources stay (OpenStreetMap, extract of 18 October 2026; Overture places, release 2026-12-16).

## Before (measured before any change)

Index `.tools/suggest/india-20261223`. Sample `sample.ndjson` (391 places), drawn and scored by
`scripts/national/suggest_quality.py`; queries answered locally by `cmd/maps-suggest-probe`, with the page's limit of 8 and
the city centre as bias. "Found" means a result whose label holds every word of the name, near the place.

| Set, what was typed | n | first 5 | lower | same name elsewhere | not found | with a repeated row |
| --- | --- | --- | --- | --- | --- | --- |
| Homes taken from the sources, full name | 200 | 197 | 0 | 3 | 0 | 22 |
| the same, last word left off | 59 | 53 | 0 | 0 | 6 | 0 |
| Shops taken from the sources, full name | 100 | 91 | 1 | 8 | 0 | 5 |
| Well-known societies, name | 91 | 86 | 0 | 2 | 3 | 24 |
| the same, name and locality | 91 | 18 | 0 | 0 | 73 | 2 |

- The 3 homes "elsewhere" are called `Tower A`, `Tower 1`, `Tower 3`. The 8 shops are chains with one name in many places.
- A repeated row is the same label twice within 600 m: one society mapped as area, building, neighbourhood and Overture place.
- Of the 91 well-known names, 4 have nothing matching in either source near their city (Kumar Sienna, Marvel Zephyr, Sobha
  City Kochi, Sun City Coimbatore). A fifth, "Aparna Cyber Zon", is there as "CyberZon".
- Overture's own residential categories are small: 936 `condominium` and 842 `apartment` of 3,799,386 places. Societies are
  often filed as `historic_site` or `real_estate_service`, and the place card shows that word.

**Live site, 30 requests** (`live-before.tsv`, ten of the well-known names): the type-ahead found all ten by name, and four
with the locality added. The full search (Enter) found five of ten with the locality.

## What the sample cannot show

- The "sources" sets are drawn from the data itself. They measure finding and ranking, not how much of India is missing.
- The well-known list was written from general knowledge; it favours large projects in large cities and is not a random one.
- A match may be something inside or named after the society (a gate, a pharmacy) rather than the society itself.
- Only typed Latin names; no misspellings, no other scripts. Distances are from the city centre, not from a user.
- The full search was run on the live site only (10 names); there is no local Nominatim run here.

## After

Same index, same `sample.ndjson`, new code (`internal/suggest/find.go`). Nothing in the index or the data changed.

| Set, what was typed | n | first 5 | lower | same name elsewhere | not found | with a repeated row |
| --- | --- | --- | --- | --- | --- | --- |
| Homes taken from the sources, full name | 200 | 197 | 0 | 3 | 0 | 6 (was 22) |
| the same, last word left off | 59 | 53 | 0 | 0 | 6 | 0 |
| Shops taken from the sources, full name | 100 | 91 | 1 | 8 | 0 | 5 |
| Well-known societies, name | 91 | 86 | 0 | 2 | 3 | 15 (was 24) |
| the same, name and locality | 91 | **71 (was 18)** | 0 | 1 | 19 (was 73) | 0 |

What changed:

1. **A locality after the name.** Where the typed words leave room, the first words are read as the name and the rest must
   either start words of the second line, or name a suburb, neighbourhood or town within 3 km. At most 4096 rows of the
   name are checked, best first. The full search uses the same rule for its Overture places.
2. **One society, one row.** Rows of one name within 600 m that are all area, building, neighbourhood or an Overture place
   of a home-like kind show once. Stations, shops, parks and roads of the name stay.
3. **The card no longer says "historic site"** for Overture places; monuments from Overture lose the word too.

The ten names checked on the live site all come up with their locality in the local index (four did live).

Weights were not changed: full names already came first. No source was dropped, and no data needs a rebuild or a download.

Time per type-ahead query, measured on this Mac: made-up multi-word queries, the slowest case, 0 to about 100 ms.

## What remains

- 19 of 91 name-and-locality queries still fail: the locality is a road, or a village further than 3 km, or the address
  writes it differently (`Rd` for `Road`, `Bengaluru` for `Bangalore`), or the name is missing or spelled otherwise.
- Words between or before the name (`Whitefield Prestige Shantiniketan`, `X Apartments Sector 5` where the name has no
  `Apartments`) are not handled.
- Full search (Enter) for OpenStreetMap places is Nominatim's and is unchanged.
- 4 of the 91 well-known names are in neither source. How many societies India lacks altogether was not measured.
- Some repeated rows remain (shops listed twice by Overture, other pairs); finer categories are only in the original
  Overture parquet on the archive drive.

## The full search and homes inside their societies (26 December 2026, not yet live)

**Gap.** The full search added only Overture places from the index; OpenStreetMap ones were left to Nominatim, which often
finds nothing for a name with a locality. Live at 78.4, 17.4, "Jayabheri Orange County Gachibowli" gave only the club
house gym, and both searches gave only a cafe for "My Home Bhooja Gachibowli".

**Change.** No data, index or web change.

- The full search also takes the index's OpenStreetMap places that the engine's answer lacks. Their cards come from one
  extra engine `/lookup`, the same call that opening them makes, so source and attribution stay the engine's. An id the
  engine does not hold is left out; if the lookup fails, the answer is the engine's and Overture's. Streets
  (`highway:*`) are left to the engine. The share of a full page is unchanged: at most five of ten.
- A home whose whole name was typed comes before a place that is only named after it and stands within 600 m, in both
  searches, unless the further words ask for that place.
- Where a locality finds such a place, the home it is in comes with it, even when the home's own point is just past 3 km
  (My Home Bhooja is 3.04 km from the Gachibowli point, the cafe 2.93 km).
- `Rd` and `Road`, `Bangalore` and `Bengaluru`, match each other in the address line.

**Measured**, same index and sample, first 5 of 8. "Index part" is what the full search takes from the index
(`maps-suggest-probe -search`); the engine's own results are not in it, so these rows are not what the site shows.

| What was typed | n | type-ahead before | after | index part before | after |
| --- | --- | --- | --- | --- | --- |
| Homes from the sources, full name | 200 | 197 | 197 | 43 | 197 |
| Shops from the sources, full name | 100 | 91 | 91 | 70 | 91 |
| Well-known societies, name | 91 | 86 | 86 | 80 | 86 |
| the same, name and locality | 91 | 71 | 73 | 66 | 73 |

No sample query got worse in the type-ahead. 80 made-up four-word queries: median about 1 ms, slowest 21 ms, before and
after. Ten OpenStreetMap ids were opened on the live site (read only); the engine had a card for all ten.

**Not measured:** the merged full search itself (no local Nominatim); the time of the extra lookup on the server.

**Left:** a locality typed before the name; a road or a place more than 3 km off as the locality (17 of 91 still fail);
a suburb that the engine holds as a boundary and the index as a node may appear twice if their points are far apart.

## To repeat

```bash
python3 scripts/national/suggest_quality.py questions execution/maps-priority/place-search/sample.ndjson > questions.ndjson
go run ./cmd/maps-suggest-probe "$PWD/.tools/suggest/india-20261223" < questions.ndjson > answers.ndjson
python3 scripts/national/suggest_quality.py score execution/maps-priority/place-search/sample.ndjson answers.ndjson
```

With `-search` before the index directory, the probe gives the index part of the full search instead.

`sample.ndjson` holds names and points from OpenStreetMap (ODbL, © OpenStreetMap contributors) and Overture Maps.

## Live since 26 December 2026, 14:14 IST (`e8ae100de`)

The same 30 requests to the site, before (`live-before.tsv`) and after (`live-after.tsv`). "Found" is within the first five:

| What was asked | before | after |
| --- | --- | --- |
| Type-ahead, name | 10 of 10 | 10 of 10 |
| Type-ahead, name and locality | 3 of 10 | 10 of 10 |
| Full search, name and locality | 4 of 10 | 10 of 10 |

"Found" also counts something inside or named after the society. For "My Home Bhooja Gachibowli" a cafe, Roast, comes before the society, and the full search
for "Jayabheri Orange County Gachibowli" gives only its club house gym. The section "Before" says four and five of ten; the kept file scores three and four.

## Homes in the full search: live since 26 December 2026, 17:16 IST (`db73cf775`)

The same 30 requests (`live-homes.tsv`) still find ten of ten in every row. What changed is the order, and that the society itself is there:

- "My Home Bhooja Gachibowli": the society is first and the cafe second, in the type-ahead and in the full search.
- "Jayabheri Orange County Gachibowli": the full search gives the society first, then the club house gym.
- "Sobha City Thanisandra": the full search now gives Sobha City, but second. Another society, Sobha Chrysanthemum, is still first.

Time of the full search from one Mac, 26 texts three times, one at a time: median 430 ms before and 425 ms after, 90th percentile 1,020 and 524 ms,
slowest 2,072 and 947 ms. The extra lookup does not show. The slow tail before was probably the network or the caches: do not read it as a gain.

## Mistyped names: built 27 December 2026, not live

The index and the full search also find names spelled almost as typed, and mark them. Results, limits and the gate: `docs/implementation-plan/MapExperience/Phase1_FindAnyPlace/`.
The 391 names of `sample.ndjson` keep their places or move up.
