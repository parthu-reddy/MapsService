# Phase 1 validation

```bash
go test ./internal/suggest ./internal/discovery ./internal/nationalrelease ./cmd/maps-suggest-build
python3 scripts/national/suggest_quality.py near internal/suggest/testdata/near.tsv INDEX_DIR PROBE SAMPLE.ndjson BEFORE.ndjson
python3 scripts/testing/mutate.py internal/suggest/near_mutations.json --out DIR
node --test tests/map/*.test.mjs
make contracts-check
```

`near` fails unless: at least 57 of 60 mistyped names have their place in the first three; "keerthi rendezvous" and "kirthi rendezvous" have it first; at most 2 of the 40 made-up names
find anything; and each of the 391 names of `execution/maps-priority/place-search/sample.ndjson` keeps its earlier position or a better one. `BEFORE.ndjson` is what `suggest_quality.py`'s
probe gave for that sample with the index before this change.

**Seen to fail:** the ten planted defects of `near_mutations.json`, among them the second pass switched off and the first letter free. All ten were caught by the named test.

The homes rule on the reviewed sample: at least 95% of `building:apartments` right, 80% of `likely_home`, and 80% of the names left alone. The plan's 95% in both directions cannot be met from
a name and an address: about 18 of 100 names that are left alone look like homes, and telling them would mean guessing.
