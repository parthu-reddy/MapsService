# Phase 2: checks in about 3 minutes instead of 10

**Goal.** The same tests, spread over parallel jobs, with every job under 4 minutes including setup.

## Evidence

`ci.py` ran 534 s in run 51019973941: `performance-node` 338, `performance` 72, `go-race` 62, `deploy` 26, `foundation` 12, `proxy-module` 10, all others
under 6 s each. Setup before it took about 80 s. In a local run on 18 December the Node suite's longest single test was 25 s, so its tests split well.
Tests added since then use offer windows of 32 and 40 s; P2.1 gets the hosted times.

## Design

1. **Named groups in `scripts/dev/ci.py`.** Each stage belongs to exactly one group, and `--group NAME` runs one. With no option it still runs everything,
   which is what a developer uses.

   | Group | Stages | Expected with setup |
   | --- | --- | --- |
   | `quick` | repository guard, foundation, map contracts, browser scopes, contracts check, maintenance, deploy | about 1.5 min |
   | `go` | modules, vet, integration compile, race, proxy module, **HTTP contract**, relay admission | about 2.5 min |
   | `web` | API types, web build, end-to-end type check | about 1 min |
   | `performance` | the Python performance suite | about 1.7 min |
   | `performance-node` 1 to 4 | the Node performance suite in four shards | about 2 min each |

   The HTTP contract check reads the file the race tests write (`MAPS_HTTP_EVIDENCE`), so it must stay in the `go` group. Generated-type drift is judged in `web`.
2. **Split `tests/performance/p14-load.test.mjs`** (55 KB, 27 tests) into files by procedure, with the shared fixture in its own module. Tests move, none
   changes. Shards are balanced from recorded times. Inside a shard, tests still run one at a time.
3. **The workflow** runs one job per group, then a `verify` job that passes only when every group **succeeded**. A skipped or cancelled group fails it. It accepts
   both a manual start and a call from another workflow (phase 4 needs that). Each job installs only what its group uses.
4. **Receipts.** No current ledger row pins `ci.py` or the workflow; four pin `p14-load.test.mjs`. Rebind those with the existing ledger tools. Historic bytes stay.

## Groups and shards (P2.2, decided 22 December from the source and a timed local run)

The Node performance suite took 334 s locally: `p14-load` 323, `mixed-public-load` 8, `load` 2, `benchmark` 0.2. P14-T020's three tests alone take 151 s, and its
longest single test 64 s, so no shard can be shorter than that. Check the balance again with the first hosted times.

| File after the split | Tests from `p14-load.test.mjs` (by title prefix) | Seconds | Shard |
| --- | --- | --- | --- |
| `p14-t020-replay.test.mjs` | the two P14-T020 replay tests | 87 | `performance-node-1` |
| `p14-t020-volley.test.mjs` | the P14-T020 volley test | 64 | `performance-node-2` |
| `p14-t017.test.mjs` | P14-T017 | 12 | `performance-node-2` |
| `mixed-public-load`, `load`, `benchmark` (unchanged) | | 11 | `performance-node-2` |
| `p14-t005.test.mjs` | every test without a procedure prefix | 50 | `performance-node-3` |
| `p14-t006.test.mjs` | P14-T006 | 31 | `performance-node-3` |
| `p14-t004.test.mjs` | P14-T004 | 56 | `performance-node-4` |
| `p14-t007.test.mjs` | P14-T007 | 22 | `performance-node-4` |

- The shared fake edge, fixture, cycle and lag setting move to `tests/performance/p14-fixture.mjs`, which is not a test file. Raising `maxLagMs` changes the imported
  profiles, so every split file must get it from there.
- **Each shard is a stage of its own**, so "every stage is in exactly one group" holds. Files are listed per shard by name; a test file in no shard or in two fails a
  test. Inside a shard, files and tests still run one at a time. These tests measure real time and share a runner with nothing.
- **Toolchain versions are not stages of one group.** Every group first checks the version of each tool it uses, and stops if one differs.
- **What each hosted job installs:**

| Group | Needs |
| --- | --- |
| `quick` | Node, npm, Go with modules (two `deploy` tests and one `maintenance` test run it), `apps/web` packages (map tests), `tests/e2e` packages (`test_videos`) |
| `go` | Go with the build cache, PostgreSQL, and Node with the `apps/web` packages: the HTTP contract check loads `ajv` from them |
| `web` | Node, npm, `tools/api-types`, `apps/web` and `tests/e2e` packages |
| `performance` | Python and Node |
| `performance-node-1` to `-4` | Node only |

- **For P2.5:** relay admission and the end-to-end type check are workflow steps, not `ci.py` stages; they go in the `go` and `web` jobs. `pipeline_report.py` looks for
  one step named `Run python3 scripts/dev/ci.py`, so it must learn to add up several jobs in the same change.
- **Missing tools skip tests silently.** `test_videos`, `test_registry`, `test_image_inputs` and `test_national` skip when a package or tool is absent. So the hosted
  result is compared by outcome as well as by name: a test that ran before the split may not be skipped after it.

**Risks.** A test silently left out of every group: the validation compares the full set of test IDs before and after. A suite that relied on another
suite's leftovers: each group must pass alone in a clean checkout.
