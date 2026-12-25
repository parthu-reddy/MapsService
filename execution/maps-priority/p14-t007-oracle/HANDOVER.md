# Handover: eight-hour soak (P14-T007) and 500 requests/s smoke (P14-T004)

Updated 25 December 2026, 13:05 IST. `bc33b143a` is live since 12:49 IST; that ship restarted no service.

**The soak passed.** Run `20261223T225301Z` holds all 15 gates. It is collected, cleaned up and judged; S26 in
[DECISIONS.md](DECISIONS.md) has every gate's result. **The server is free for other sessions.** Nothing of this run is left on it.

## Recorded

The pass is in the ledger: 492 of 507 passed, 15 open. The user asked for the merge and the record on 24 December 2026. Both are on
`main` since the ship of 24 December (`b18a57f7f`). The first attempt stopped on a stale file name in the recorder (S27).

The raw rows are Git-ignored. Copies are in `evidence/P14/P14-T007/generator-runs/20261223T225301Z/` of two worktrees:
`load-and-soak-07436b` (original) and `ux-phase-8-9-finish`. Keep at least one, or archive it, before removing either worktree.

## Valhalla's memory: fixed and live

After the soak's load ended, Valhalla reached its 2,048 MiB limit. The cause is found, and the 3,072 MiB limit (`b18a57f7f`) and the fix (`eb2bf02a8`) are
both live. The fix passed its 40-minute check on the Mac. On the server, memory is flat after 15 hours of light traffic (1,598 MiB held, limit 3,072), which
does not prove it there.
Everything is in [VALHALLA-MEMORY.md](VALHALLA-MEMORY.md), with the one open item: an optional 41-minute server test that needs the user's yes.

## The 41-minute Valhalla test: ready, not run

It puts load on the live site, so **it needs the user's own yes for that run**. Nobody else should be testing on or shipping to the server meanwhile. From
the main checkout, on a charging Mac with the lid open:

    caffeinate -i python3 scripts/performance/valhalla_burst.py --user-approved "<the user's words, date>"

- **Visitors:** directions share Valhalla's two threads, so they may be slower meanwhile. Search and map tiles do not use it.
- **It stops at once if** Valhalla passes 2,304 MiB, its limit is hit, any service restarts or stops, a request fails, directions fail or take over 3 s,
  under 4 GiB of memory or 5 GiB of disk is left on the server, a reading is missing, 45 minutes pass, or the Mac is not heard for 60 s.
- **Clean-up:** the sending ends with its process, and the run folder is removed and checked. If the results cannot be fetched, the script prints a
  `--collect` command; the folder removes itself after 6 hours.
- **Stopping cannot undo one thing:** ending the run closes the connections too, so an unfixed engine would still stall briefly.

| Verdict | Rule, fixed before any run | What it decides |
|---|---|---|
| `fix_holds` | Memory rises under 40 MiB after closing, and the next answer takes under 0.25 s | The burst is gone on the server; close the item |
| `burst_seen` | 80 MiB or more, or 0.5 s or more, or a stop for memory, a limit hit or slow directions while closing | The fix does not work there; look at the live image before any more load |
| `unclear` | Anything between | Nothing; ask the user before another run |
| `stopped_early` | Stopped before closing, or not all requests sent | Nothing about the fix; the reason is in `verdict.json` |

The bounds are scaled from the unfixed engine on the Mac (about 90 MiB and 0.8 s for this many requests), not measured on the server. Memory the engine
already keeps for reuse can hide the rise, so the wait is the stronger sign. A long route by a visitor at that moment could also cause a wait.

**Tested on the Mac only:** 34 tests with made-up readings, and 29 planted defects, each caught (`tests/performance/mutations/valhalla_burst.json`). It has
never spoken to a real Valhalla or the server, so a mistake in the request itself would show as `request_failed` or `server_not_ready` at the start.

## P14-T004: cannot pass on the live release

- No new run of record was made; the earlier failed row stands.
- Bounded 30 s run `20261223T223230Z`: 15,000 requests sent, 6,166 answered 2xx (about 206/s). The proxy refused 8,515 with 503 and
  319 got 429. The four CPUs were 99.3% busy. No wrong answers and no lost writes.
- Failed assertions: `source_zero_5xx`, `dynamic_5xx_timeout_fraction_below_0_005`, `acl_sample_correct`.
- Evidence: `evidence/P14/P14-T004/generator-runs/20261223T223230Z/` (Git-ignored, this worktree only), and E21 in the
  [P14-T004 decisions](../p14-t004-oracle/DECISIONS.md).
- A passing rerun needs the load generator on another host (H28-GEN), which frees about 0.9 core. It probably also needs a larger
  server or less gateway CPU per tile: E20 estimates the services alone need at least 3.3 of the 4 cores.
- Do not repeat it on the current setup.
- Suspected, not verified: fewer answers than the earlier trial (206/s against 408/s) may come from the short window without warm-up and
  a recently restarted gateway.

## Not run

- The full Node test suite.

## Git state

- Worktree `.claude/worktrees/load-and-soak-07436b`, branch `claude/load-and-soak-07436b`, contains `main` as of `bc33b143a`, which
  includes the Valhalla test. Only the notes of 25 December, 13:05 IST are on top of it, not pushed.
- The worktree also has Git-ignored links to pinned tools and data in the main checkout.

## Needs the user's yes

- Pushing, merging into `main`, and any ship, deploy or repository visibility change.
- A load generator on another host, or a larger server, for P14-T004. The separate Food Delivery server must not be used without asking.
- Any further load run, and deleting this worktree or its evidence.
