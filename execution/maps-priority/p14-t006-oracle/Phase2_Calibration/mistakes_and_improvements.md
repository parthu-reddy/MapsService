# Phase 2 (calibration): mistakes and improvements

Observed 18 December 2026. Pitfalls: CP-117, CP-122.

## Mistakes

1. **Calibration 1 (20261218T002145Z) exposed four tooling defects** (T13–T15). They were fixed, tested and merged
   (e75d43754) before calibration 2. That was within the plan's three bounded runs.
2. **The orchestrating session misread two of calibration 1's results.**
   - It took an unprinted baseline for an empty one. The baseline really missed three targets; the check output now
     prints it (T16, CP-122).
   - It took equal host-busy figures for the generator's in-flight cap limiting the load. The services had saturated
     at 1.5x (T17). Both readings were corrected from the rows before any change.

## Improvements

- A check summary must print every figure a gate judges, so a reader can't mistake a missing figure for an empty one.
