# Reviewed India routing corpus

`scripts/national/reviewed_routes.py` provides a separate intake and bounded native
execution path for 200–400 independently reviewed cases. The existing
`verify_routing.py` remains unchanged and keeps its 4–16 public-source-canary
contract. Neither tool installs source admission or a serving certificate.

The current original P09-T030 is still unfinished. An input checker, generated
unit-test corpus or passing native canaries cannot supply independent review,
actual source admission, first-party path coverage, observed server queue depth
or the full original workload acceptance.

## Required reviewed inputs

The owning resource is
`phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/HumanResponsibility/resources/india-route-review-corpus.json`.
Do not put an empty template or generated unit-test cases there as an approval.

The corpus has `schema_version: 1`, scope
`independently_reviewed_india_routes`, `synthetic: false`, exact
`source_sha256`/`graph_manifest_sha256`, `source_manifest` and `review` references,
`budgets`, and `cases`. References contain a workspace-relative `path` and
`sha256`; unsafe paths, missing/changed files and symlinks are refused.

- The source manifest must satisfy the existing P00 four-gate source-admission
  contract and identify India and the exact original source. All original/terms
  and reviewer-artifact hashes join the input closure. Public availability alone
  does not satisfy admission.
- The separate review records status `approved_independent_expectations`, reviewer,
  UTC review time, method `independent_source_reference_review`,
  `expectations_fixed_before_candidate_run: true`, exact source/graph identities,
  `case_set_sha256` and `adopted_budgets`. The commitment hashes the complete case
  array as sorted-key compact UTF-8 JSON. This binds the reviewed expectations;
  a string saying "approved" does not itself establish genuine independence.
- Every case records unique `id`, native `profile` (`auto`, `truck`, `bicycle`,
  `pedestrian`), two `locations` with `lon`/`lat`, `stratum`, `workload`, boolean
  `expected_no_route`, exact collapsed `expected_way_ids`, `min_metres`,
  `max_metres`, and a pinned independent source `reference`. A renamed duplicate
  request does not count as another reviewed case.
- All six strata (`metro`, `rural`, `mountain`, `coast`, `island`, `border`), all
  four profiles and all four workloads (`short`, `long`, `dense`, `unreachable`)
  must exist. No-route cases have empty ways and null distance bounds. These
  labels must be supported by the independent evidence, not merely filled in.
- Budgets record `max_case_ms`, `p95_route_ms`, `max_memory_bytes` and
  `max_run_seconds`, identical to the reviewer's adopted budgets. The bounded
  tool refuses over 10seconds/case, 512MiB native memory or 180seconds/run. A
  workload exceeding those limits needs a separately measured/operator-approved
  procedure; do not enlarge caps or reduce original assertions to force a pass.

Review means establishing expected answers from source/reference evidence before
comparing candidate software results. An agent may prepare source excerpts and
candidate cases; copying the candidate's answers and calling them independent
is not review. The operator/source decisions and the case judgments remain
distinct. Original uploads stay in OG02; no duplicate data upload is required.

## Reusable command

Pass the exact existing graph, policy and corpus paths and SHA-256 values:

```sh
python3 scripts/national/reviewed_routes.py \
  --build GRAPH_DIRECTORY --build-sha256 BUILD_JSON_SHA256 \
  --policy POLICY_JSON --policy-sha256 POLICY_SHA256 \
  --corpus REVIEWED_CORPUS_JSON --corpus-sha256 CORPUS_SHA256 \
  --output UNUSED_EVIDENCE_DIRECTORY --execute
```

Omit `--execute` for intake and graph-integrity checks only. Missing corpus/review
or unadmitted source fails before native execution. `--engineering-only REASON`
instead consumes the unchanged legacy 4–16-case source-canary format and always
retains `original_P09_T030_complete: false`.

Native execution uses the pinned existing Valhalla image and graph, read-only
mounts, network none, one CPU, 512MiB memory, a single worker and bounded cleanup.
It never builds/imports India data, modifies a release or calls public routing.
Only HTTP400 with integer error code442 is classified as disconnected no-route;
unknown/timeout/server/malformed responses remain errors. This follows the
[engine error contract](https://valhalla.github.io/valhalla/api/route/api-reference/)
and the existing Maps route adapter; case/source/legal review remains separate.

Per-case events preserve safe case/run correlation, stage, elapsed time and finite
error classes. Raw native output retains every initial failure. Reports include
route and all-case timing populations, error classes, cgroup memory peak and
serial client queue depth. Engine/server queue depth remains explicitly unknown;
client serialization cannot certify it. Full first-party coverage/legality and
original resource acceptance remain required even after native checks pass.

Run the distinct contract checks with:

```sh
python3 -m unittest discover -s tests/national -p test_reviewed_routes.py -v
```

Tests use explicitly authored disposable data; their 200 rows are not actual
India cases, actual reviewer approval or a P09-T030 acceptance pass.
