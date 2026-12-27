# Phase 2 validation

```bash
go test ./internal/suggest/... ./internal/nationalrelease/...
node --test --test-concurrency=1 tests/map/places-in-view.test.mjs tests/map/filter.test.mjs   # new
python3 scripts/testing/mutate.py tests/map/mutations/places.json --out DIRECTORY
make contracts-check
```

- **Against an independent count:** for 20 boxes the answer equals a plain scan of the source files, in number and ids, for every group.
- At Pai Layout with Homes on, the answer holds Keerthi Redezvour, Vars Silver Spring Apartment and Samhita Vintage, and nothing that is not a home.
- With a filter on, the drawn features are exactly the chosen groups; without one, no place id is drawn twice.
- A late answer for an old view changes nothing.
- **Seen to fail:** drop one cell at the edge of a box; keep the map's own icons on under a filter; accept a late answer. Each must turn a test red.
