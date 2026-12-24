# Handover: eight-hour soak (P14-T007) and 500 requests/s smoke (P14-T004)

Updated 25 December 2026, 02:05 IST.

**The soak passed.** Run `20261223T225301Z` holds all 15 gates. It is collected, cleaned up and judged; S26 in
[DECISIONS.md](DECISIONS.md) has every gate's result. **The server is free for other sessions.** Nothing of this run is left on it.

## Recorded

The pass is in the ledger: 492 of 507 passed, 15 open. The user asked for the merge and the record on 24 December 2026. Both are on
`main` since the ship of 24 December (`b18a57f7f`). The first attempt stopped on a stale file name in the recorder (S27).

The raw rows are Git-ignored. Copies are in `evidence/P14/P14-T007/generator-runs/20261223T225301Z/` of two worktrees:
`load-and-soak-07436b` (original) and `ux-phase-8-9-finish`. Keep at least one, or archive it, before removing either worktree.

## Valhalla's memory: fixed and live

After the soak's load ended, Valhalla reached its 2,048 MiB limit. The cause is found, and the 3,072 MiB limit (`b18a57f7f`) and the fix (`eb2bf02a8`) are
both live. The fix passed its 40-minute check on the Mac. On the server, four hours of light traffic show no growth, which does not prove it there.
Everything is in [VALHALLA-MEMORY.md](VALHALLA-MEMORY.md), with the one open item: an optional 41-minute server test that needs the user's yes.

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

- Worktree `.claude/worktrees/load-and-soak-07436b`, branch `claude/load-and-soak-07436b`, level with `main` at `9f42b7ce0` plus the commit of this
  note, which is not pushed.
- The worktree also has Git-ignored links to pinned tools and data in the main checkout.

## Needs the user's yes

- Pushing, merging into `main`, and any ship, deploy or repository visibility change.
- A load generator on another host, or a larger server, for P14-T004. The separate Food Delivery server must not be used without asking.
- Any further load run, and deleting this worktree or its evidence.
