# Map tile latency: every minute at normal load within 100 ms

Written 22 December 2026. **Phases 1 and 2 are done and Phase 4 is not needed.** With the generator's check fixed, map p95 is
15.5 ms: most of the measured latency came from the test itself ([result](Phase2_GeneratorCheckCost/plan.md#result-22-december-2026-run-20261222t072624z)). The analysis below was written before.
**Phase 3's tile goal is also met without a change:** straight after a deploy, no 1x minute after the warm-up is over 25 ms (run `20261222T093741Z`).
The first ten seconds and search still start cold ([status](Phase3_GatewayColdStart/plan.md)).

**Goal.** In P14-T006, every 60 s bucket at 1x (200 tiles/s plus 20 dynamic/s) has `map` p95 ≤ 100 ms: the five baseline minutes and the eight
recovered minutes. The original per-minute recovery rule could then be restored. Until then the user's decision T26 stands: recovery is judged on
the whole recovered window.

## What makes a minute slow

**Most likely cause: a burst of large tiles that repeats every 5.8 s and fills the 4-core host. Most of the extra CPU in that burst is the load
generator checking those tiles, not the service.**

| Finding | Evidence | Status |
| --- | --- | --- |
| Slow tiles come from one part of the test's tile list | The list is walked in city order, 1,169 tiles per lap (5.8 s). The tenth holding Bengaluru and Chennai (cases 117–233) has 63–70% of all misses over 100 ms; 28–32% of its tiles miss. Four to six of the ten tenths stay at or below 0.4%. That tenth sends 57 MB/s, against 10–41 MB/s in the others. | Verified: rows of three runs, recovered window |
| They come when the host is nearly full | Seconds with the host at least 80% busy are 26–29% of the recovered window and hold 77–85% of the misses. Under 70% busy, p95 is 33–40 ms. | Verified: rows joined to the per-second CPU samples |
| The generator causes most of the extra CPU | Each extra MB/s of tiles costs the host 0.037 cores: generator 0.028, public 0.004, proxy 0.002, gateway 0.0015, martin 0.0008. From quiet to 90%-busy seconds the generator rises from about 0.68 to 1.4–1.5 cores. | Verified: regression over the samples of five runs; the same in each |
| About a quarter of the generator's CPU is one check | For each tile it decompresses the body and hashes the result (`mixed-public-load.mjs:283`). That costs at least 3.1 ms per decoded MB: 0.23 cores on average, about twice that in the burst. | Cost per MB verified from `verification_ms`; cores calculated from it |
| Tiles wait for a CPU, not for a limit | Gateway, proxy, public and martin had no CPU throttling in warm 1x traffic. | Throttling verified; that the delay is CPU queueing is **inferred**. Phase 1 measures it |

p95 sits on the target because about 3–6% of tiles miss in most minutes, and p95 allows 5%. A small change in one or two bursts decides the minute:
in the last three runs, removing the worst 1–4 seconds makes every failing warm minute pass.

**The cold minutes are a separate cause.** Run `20261222T011433Z` was the first load after a deploy. Its gateway used 0.81 cores in the first
minute, then 0.65, 0.63, 0.60 and 0.52; warm it uses 0.51. Its p95 went 272, 128, 94, 137, 99 ms. The CPU is verified. That it is Java compiling
its code is inferred (Phase 3).

## The runs

Map p95 in ms. Bold is over 100.

| Run | Baseline minutes | Recovered minutes | Recovered window |
| --- | --- | --- | --- |
| `20261220T134347Z` | **101 118** 90 **119 142** | **101 144 129 146 129 135 115 131** | **129** |
| `20261221T003557Z` | 88 98 **100 110 122** | 96 **117 105 115 115** 95 93 91 | **103** |
| `20261221T010755Z` | 96 87 89 85 **144** | **107 100** 89 70 **115** 84 **102** 80 | 92 |
| `20261221T073448Z` | 93 **107** 85 89 **113** | **115** 87 100 79 100 91 94 96 | 95 |
| `20261222T011433Z` (cold) | **272 128** 94 **137** 99 | 85 98 **106** 76 **121** 88 96 86 | 93 |
| `20261222T015537Z` | **116** 91 65 94 98 | **102** 86 **101** 82 **112** 85 88 90 | 93 |
| `20261222T062317Z` (Phase 1) | 89 71 61 79 75 | 79 86 71 72 84 79 80 83 | 79 |
| `20261222T072624Z` (Phase 2, new generator) | 16 15 16 17 15 | 15 16 16 16 16 14 16 15 | 16 |

A bold 100 is just over (such as 100.2). Run `20261222T015537Z` was added on 22 December from the same tool. It agrees with the others: generator
0.0284 cores per MB/s of tiles, check cost 3.09 ms per decoded MB, a warm minute misses with 22% chance as run and 0% without the check (estimate).
Only its first minute stays over 100 ms without the generator's check and late sends. The findings above were not recalculated with it.

`compare_runs.py` finds no service whose warm CPU explains a slow minute: between runs, recovered-window cores change by at most a few hundredths,
apart from nominatim (0.28 to 0.23 after its query change).

## How much is noise or the generator

- **Pure sampling noise is small.** With 12,000 tiles a minute, random sampling alone moves p95 by about 2 ms.
- **Burst-to-burst variation is large.** Redrawing minutes from a run's own seconds moves p95 by 13–15 ms. In the last three runs a warm minute has a
  23–31% chance of missing, so all eight pass only about 4–13% of the time, although the whole window is at 92–95 ms.
- **Design target:** for all eight to pass 95% of the time, the whole-window p95 must be about **65–70 ms**. Aiming for 99 is not enough.
- **Time the generator itself adds to a request:** its check plus its late sends account for 18–24% of the misses. Without them, failing minutes fall
  from 5 to 2 (`20261221T010755Z`), 3 to 1 (`20261221T073448Z`) and 5 to 4 (the cold run).
- **The generator's CPU cap** (0.3 per shard) explains only 6–7% of misses, comparing capped and uncapped shards in the same second.
- **CPU taken from the service** is the larger generator effect, and it cannot be read from a request's own row. The estimate is under C1.

## Candidate improvements

"Estimate" uses each run's own seconds: lower the host's busy share, then borrow latencies from seconds that were that busy. It reproduces today's
miss rate, but assumes latency depends only on host busy.

| # | Improvement | Evidence | Expected gain | Cost and risk | Plan |
| --- | --- | --- | --- | --- | --- |
| C1 | Generator compares the hash of the compressed tile, already computed for every row, with one captured and decoded at readiness | Verified: 170,934 answers over two runs, 1,168 tiles, one compressed form each; the public service passes stored bytes through (`hosting.go`, `nationalTile`) | Estimate: chance of a slow minute from 23–91% to 0–0.3% in all five runs | Small test-tool change. Changed bytes that decode the same would now count as wrong, which is stricter | Phase 2 |
| C2 | Warm the gateway before a deploy counts as done, or use normal Java compile settings for it | Verified: extra gateway CPU for about four minutes; compile thresholds raised tenfold in ApiGateway's Dockerfile. Cause inferred | Removes the cold minutes only | Slightly longer deploy | Phase 3 |
| C3 | Higher CPU priority for proxy, gateway, public and martin | Verified: no priorities are set in `compose.production.json` | Unknown; takes CPU from searches, routes and the generator | One setting; may slow `search_poi` and `route_short` | Phase 4, first |
| C4 | Keep recent tiles in the public service's memory | Verified: Martin's cache is off and every tile is fetched and hashed again | At most about 0.1–0.2 cores (martin 0.10, public 0.19). Inferred | More memory. The test repeats 1,168 tiles (145 MB), so it would hit almost always; **real users would not** | Phase 4, second |
| C5 | Proxy sends tiles straight to the public service, skipping the gateway | Verified: gateway 0.51 cores, and tiles are 200 of its 220 requests/s | Up to about 0.4 cores. Inferred | Tiles lose the gateway's rate limits and path checks. **Needs the user's decision** | Phase 4, only if chosen |
| C6 | Keep 32 idle connections to Martin instead of 8 | Verified in `hosting.go`: 32 allowed, 8 kept | Small. Inferred | Trivial | Phase 4, with C4 |
| C7 | Smaller tiles for dense cities | Verified: tiles over 400 KB are 7% of requests, 34% of bytes and about a quarter of misses; the largest is 1.1 MB compressed | Helps real users too. Size unknown | New map style limits and a national rebuild, which the user deferred on 19 December | Not planned |
| C8 | Run the generator on another machine | Verified: it uses 0.94 of about 2.9 busy cores | Larger than C1 | Needs a machine; none is available (T12) | Not planned |
| C9 | Shuffle the tile order | Calculated: spread per second falls from 11.8 to 2.4 MB/s | Probably large | Changes the frozen workload and hides bursts that real use can have | Rejected unless the user asks |
| C10 | Raise the tile services' CPU limits | Verified: no throttling in warm 1x traffic | None | – | Rejected |
| C11 | More caching at Cloudflare | Verified: the generator calls the proxy directly, inside the VM | None in this test. Whether Cloudflare caches these tiles today was not checked | – | Out of scope |

## Phases, in order of dependency

| Phase | Delivers | Needs |
| --- | --- | --- |
| [1 Attribution](Phase1_Attribution/plan.md) | The analysis tool, time per hop and CPU waiting, one warm run | Nothing |
| [2 Generator check cost](Phase2_GeneratorCheckCost/plan.md) | C1 | Phase 1's tool and run |
| [3 Gateway cold start](Phase3_GatewayColdStart/plan.md) | C2 | Phase 1's tool |
| [4 Tile serving cost](Phase4_TileServingCost/plan.md) | C3, then C4 and C6, then C5 if chosen. **Skipped if Phase 2 reaches 70 ms** | Phases 1–3 |
| [5 Strict rule](Phase5_StrictRule/plan.md) | The per-minute rule back in P14-T006, proven on three runs | The target reached |

Relevant pitfalls: CP-112, CP-117, CP-124, CP-128 in [COMMON-PITFALLS.md](../../development/COMMON-PITFALLS.md).

## Open questions

**For the user**
1. The original rule covers every endpoint with a target, not only `map`. Most of them have 20–300 requests a minute, so a few slow ones fail a bucket.
   In `20261221T073448Z`, `search_poi`, `route_short`, `area_list` and `area_update` each failed at least one recovered minute; in
   `20261222T011433Z` only `map` did. Should the strict rule cover `map` only, or all? This plan assumes `map` only.
2. If Phase 4 is needed and C3, C4 and C6 are not enough, may tiles skip the gateway (C5)?

**Still unknown**
- How the time between the proxy and the public service divides into the gateway, the links and the generator reading the answer.
- Whether waiting for a CPU causes the slow tiles. It rises with them in every hop (Phase 1).
- Why run `20261222T062317Z` was faster than the four before it.
- Why one burst of the same tiles is slow and the next is not.
- Whether the cold gateway is compiling or doing something else, such as filling memory.
