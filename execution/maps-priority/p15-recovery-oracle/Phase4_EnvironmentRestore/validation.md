# Phase 4 validation

P15-T011 passes only if:
- every restore input in the plan's table is either restored from its off-VM source, with a hash or receipt, or named
  as blocked with its next action;
- after the rebuild, `stack.py verify` and the Phase 3 current-state matrix (`variant_a_reconciled`'s rules) pass;
- the RTO, from the declared incident to the last passing critical journey, is within the adopted RTO (R1).
Container health alone is not recovery. Without adopted objectives the RTO gate is blocked, not passed.

P15-T030 reuses Phase 3's recorder on a run made after predecessor closure. It passes only with every Phase 3 gate
passing.
