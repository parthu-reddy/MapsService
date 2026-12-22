# Phase 5: restore the per-minute rule

**Goal.** Judge P14-T006 minute by minute again, on a stack that passes with room to spare.

**Start only when** one warm run has every 1x minute on target and a recovered-window p95 of 70 ms or less (Phase 2 or 4).

## Design

1. **Ask the user** which endpoints the rule covers. The plan's proposal: `map` only, with about 12,000 requests a minute. The other endpoints have
   20–300, so a few slow requests decide a bucket; they stay judged over the whole window.
2. **Write the rule before the run.** Change gate 8 in `Phase3_StepStress/validation.md`, `record.py`, its test and its planted defects together, and add
   a decision that replaces T26. The run stores the hash of `validation.md`, so a later change makes the run unusable by design.
3. **Show that it holds, not that it held once.** Three full runs in a row, with nothing changed between them and none left out. The first starts on a
   cold stack after a deploy, which also proves Phase 3. A failure at any point goes back to the phase that owns the cause.

**Why 70 ms.** In the recorded runs, minutes spread so much that the whole window must be at about 65–70 ms for all eight buckets to pass 95% of the
time. If CPU use falls, the spread should shrink too, so recalculate this from the new runs.

**What three runs prove.** That the rule is not failing often. They do not prove a rate: even with one failure in five runs, three in a row pass half
of the time. The 70 ms margin and the estimated risk per minute carry the rest.
