# Phase 3 — generator for the adopted mix

- Extend `scripts/performance/mixed-public-load.mjs` into a generator driven by a declared mix, covering tiles, postal
  (identity, neighbours, at-point), routes, search (text, reverse, POI), area metadata reads, signed-in writes and
  relations. Keep P13-T011's two-population mode working through the same code path; there is no second generator.
- Geography: postal from a seeded sample over all postal circles; search from `config/deploy/national-search-corpus.json`;
  routes from the national route cases plus seeded short urban pairs in many cities; tiles from many city centres.
  Every input is drawn reproducibly from a recorded seed.
- Correctness for each answer:
  - fixed reads (tiles, postal identity) must equal the expected answer captured at readiness;
  - dynamic answers must pass the browser's own validators (CP-095), with the same release header;
  - writes must return the committed revision;
  - refusals are counted by code.
- Per endpoint: p50/p95/p99/max and counts of 2xx, 4xx, 429, 5xx and timeouts, plus dropped/unsent counts (P14-T008).
- `scripts/performance/p14_oracle.py` reuses P13's VM machinery: shards, one shared schedule, warm-up, sampler,
  active-data and cleanup. It moves shared code into one module instead of copying it.
