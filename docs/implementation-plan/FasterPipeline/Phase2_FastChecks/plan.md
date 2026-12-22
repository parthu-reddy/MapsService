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

**Risks.** A test silently left out of every group: the validation compares the full set of test IDs before and after. A suite that relied on another
suite's leftovers: each group must pass alone in a clean checkout.
