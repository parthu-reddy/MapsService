# Phase 3 (step stress): mistakes and improvements

Observed 18 December 2026 (DECISIONS T18).

## What the run showed

- The stack saturates at about 1.5x the rated mix on one 4-CPU VM.
- Overload shows up as timeouts (16,913) rather than named refusals (125 429s).
- Recovery took 420 s, against a 120 s budget.
- The gateway's and public service's connection pools stay inflated well after the load falls.

These are the procedure's findings, not tooling faults; a pass needs load-shedding and pool changes in the stack.

## Mistakes

1. **The controller's `soak_samples_complete` count was false on the run of record** while coverage was complete
   (T18). This is the same defect as Phase 1 item 5. It did not change the verdict, which the recorder gives.
