# Phase 1 checklist

- [x] The cases first: `internal/suggest/testdata/near.tsv`, 60 mistyped names with their place and 40 made-up names. Three cases were corrected afterwards; see `mistakes_and_improvements.md`
- [x] Word section in the builder and reader; `Recipe()` changes, so an old index is refused
- [x] Second pass in `find`, used by `Suggest` and `Places` alike
- [x] `match` in the contract, the server and the page's checks together
- [x] Housing words, agent words and the reviewed sample (293 rows, read one by one by the building agent, not by a second person)
- [x] India index built on this Mac: 1,216,144,014 bytes (+0.8%), 65 s of build, 4.6 GB at most. Phase 2 changes the format again, so this is not the index to ship
- [x] Time and size measured on this Mac
- [ ] Time and memory on the Oracle server: not measured
- [x] `mistakes_and_improvements.md`
