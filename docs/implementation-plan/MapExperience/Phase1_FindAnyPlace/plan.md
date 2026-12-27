# Phase 1: find any place

**Goal:** a name typed with a common mistake finds the place, and a home is called a home.

- **Spelling, only when needed.** `view.find` in `internal/suggest/find.go` first answers as today. When it leaves room, or when it read the last words as a locality, a second pass
  (`near.go`) matches word by word: 0 wrong letters up to 3 letters, 1 up to 7, 2 from 8 on; swapped neighbours count as one; the first letter, or the first sound, must agree.
- **Finding candidates without reading all rows.** The index holds a *word section*: every Latin word of every name once, by the first letter and the length of its sound. A typed word is
  compared with that bucket, so nothing within the limits is missed. The word that has the fewest rows is read, and the other words are checked on those rows.
  *Changed while building:* the plan had a table of every word with one letter left out. It would have been about ten times larger, and would have missed most words with two mistakes.
  There are only 849,535 distinct words, which makes comparing them cheap.
- **Sound rule**, for this pass only: `ee`→`i`, `oo`→`u`, `th`→`t`, doubled letters once (which covers `aa`→`a`). "Kirthi" then meets "Keerthi".
- **Order.** A name spelled as typed comes first. Near names are ordered by the usual score divided by one more than their wrong letters, and a name with no other word counts for more.
  A near name that has every typed word goes before a place that was only found by its address, where its score is better. *Changed while building:* "fewer wrong letters first" put a place
  240 km away before the one in view.
- `match` is `exact` or `near` on every suggestion. A search result carries `match: "near"` or nothing. Near results take no other result's room.
- **Homes** (`cmd/maps-suggest-build/homes.go`, word lists in `homes.json`). Two levels, for Overture `historic_site` and `real_estate_service` only:
  - `building:apartments`: a housing word and no agent word.
  - `overture:likely_home`: no such word, but it reads like a building: 2 to 5 Latin words, no website, no agent or other telling word, and an address with a number or one that
    repeats the name. *Added while building:* "Keerthi Redezvour", the place this plan began with, has no housing word, so the planned rule missed it. The page must say "Probably homes" for these.
- The index format changes in place. There is no reader for the old one.

**Limits:** near matches add at most 30 ms at the 95th percentile and 25% to the index in memory. The Oracle server was not measured; the Mac's numbers are in `mistakes_and_improvements.md`.
