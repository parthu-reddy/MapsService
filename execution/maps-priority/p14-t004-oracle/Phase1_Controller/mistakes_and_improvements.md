# Phase 1 mistakes and improvements (observed, 16 December 2026)

## Mistakes

1. **Shard 0 received no tiles or routes.** The first node run of the ten-shard smoke assigned public offer g to shard
   g mod 10. The 500-slot cycle is divisible by 10, so each cycle position always landed on the same shard. Shard 0
   got only postal offers. Fix: rotate by cycle number (`(g + c) mod count`) when gcd(cycle, count) > 1.
2. **The first rotation broke P13.** Applying rotation unconditionally changed P13-T011's 41-slot, five-shard
   partition (coprime, already even), and its test expecting five actors per shard failed. Fix: rotate only when
   gcd(L, count) > 1; P13's suite passed 7/7 again.
3. **Unknown case kinds were silently accepted.** A `search` case set passed under the p14-t004 profile, whose mix has
   no search. Fix: `validate()` refuses case kinds outside the mix (`invalid_owned_cases`); a test and the
   `extra_case_kinds_accepted` mutation cover it.
4. **The E7 text disagreed with the code.** DECISIONS said 0.5 s × shard index; at that step shard 9's tenth probe
   falls at 60.5 s, outside the window, for 99 probes. The code used 400 ms. The text was corrected before any run.
5. **Two mutation runs overlapped (CP-113 recurrence).** A recorder mutation run was started while the phase-1 run
   was live, judged safe because the specs named different files. `mutate.py`'s start-up `recover()` restored the
   phase-1 run's live mutant and deleted its journal. That run died with `FileNotFoundError` and was void, so it was
   rerun alone (21/21). The source was verified clean afterwards: every `old` snippet present exactly once.
6. **Two recorder mutants survived the first run.** `acl_trusts_generator_verdict` was equivalent, because the
   consistency check already catches a status/verdict disagreement; it was replaced by a mutant that makes the
   verdict the generator's own. `readback_trusts_reported_lost` exposed a real gap: no test had the generator call
   a lower revision correct. That test was added, and the rerun killed 20/20.
7. **Running both performance node files in parallel failed one ACL probe** (the anonymous probe had no status under
   CPU contention). CI runs them with `--test-concurrency=1`; run that way they pass 26/26, and each file alone
   passed four times. Run node suites as CI does before reading a failure as a defect.

## Improvements

- One controller with a procedure table, instead of a second controller; T005's recorder now reads its procedure's
  mix through the same table and still re-derives the passed T005 run.
- The recorder restates every constant it judges by (cycle, ACL clock, quotas, sign-in budget) instead of importing
  the controller's, and a test compares the two, so a drifted controller cannot check itself.
- Validation item 15's "setup's 10 notes" was checked against source before relying on it: every created resource,
  notes included, gets a `spatial.resource_authorities` row (`internal/access/access.go`), which is what cleanup deletes.
