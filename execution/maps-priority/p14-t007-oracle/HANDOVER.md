# Handover: eight-hour soak (P14-T007) and 500 requests/s smoke (P14-T004)

Updated 24 December 2026, 13:10 IST.

**The soak passed.** Run `20261223T225301Z` holds all 15 gates. It is collected, cleaned up and judged; S26 in
[DECISIONS.md](DECISIONS.md) has every gate's result. **The server is free for other sessions.** Nothing of this run is left on it.

## Next step: record the pass in the ledger

The owner of `CURRENT-LEDGER.json` (the "Remaining work beyond current session" session) does this once, in one checkout. It has not been run.

1. The checkout needs this branch's recorder and validation file: `main` has older versions. Merge `refs/heads/claude/load-and-soak-07436b`
   first, if the user agrees.
2. In that checkout's root, copy the run's evidence, which Git ignores:

   ```bash
   cp -Rcn /Users/parthureddy/Documents/MapsService.nosync/.claude/worktrees/load-and-soak-07436b/evidence/P14/P14-T007/generator-runs/20261223T225301Z evidence/P14/P14-T007/generator-runs/
   ```

3. Record it, without `--check`:

   ```bash
   python3 execution/maps-priority/p14-t007-oracle/record.py 20261223T225301Z
   ```

It writes the report, manifest, ledger row, `execution/STATE.json` and the OG28 checklist and validation status. It refuses a second time.
Do not edit [Phase3_Soak/validation.md](Phase3_Soak/validation.md) before then: the recorder compares its hash.

**Do not remove this worktree** before the run is recorded and its evidence kept elsewhere. The raw rows (884 MB) exist only in its
Git-ignored `evidence/` folder; the server's copy is gone.

## Watch: Valhalla's memory

It rose about 5.8 MiB an hour from hour 2 to hour 8 and peaked at 1,858 of 2,048 MiB. That is inside the gate, but it had not levelled off.
The cause is not known. If it kept rising under this load, it would reach its limit after about 40 more hours and routing would restart.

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

- The whole recorder test file after commit `94ed53678` (only its new test class was run), and the full Node test suite.
- `record.py` without `--check`.

## Git state

- Worktree `.claude/worktrees/load-and-soak-07436b`, branch `claude/load-and-soak-07436b`, based on `f549916ce`. Nothing is pushed.
- The worktree also has Git-ignored links to pinned tools and data in the main checkout.

## Needs the user's yes

- Pushing or merging this branch, and any ship, deploy or repository visibility change.
- A load generator on another host, or a larger server, for P14-T004. The separate Food Delivery server must not be used without asking.
- Any further load run, and deleting this worktree or its evidence.
