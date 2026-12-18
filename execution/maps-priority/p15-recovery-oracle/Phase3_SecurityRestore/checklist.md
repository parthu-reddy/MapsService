# Phase 3 checklist

- [ ] Phase 2 rehearsal validated; `public_paths` committed.
- [ ] User decisions recorded in `docs/development/INPUT-DECISIONS.md`: R1 (objectives file), R4 (reapproval authority and
      path built), R5 (publisher and control actors), R6 (session policy). Any not settled is named in the run's record.
- [ ] Soak session says the VM is clear; no load container; `stack.py verify` passes.
- [ ] The exact live steps run once, in order; RUN recorded here.
- [ ] `record.py RUN` written; the result (passed, failed or blocked), each gate and the measured loss window, restore,
      reconciliation and useful-recovery times copied here.
- [ ] K1 stated: whether the Variant B matrix replayed a live or an expired pre-loss session.
- [ ] Ledger rows P15-T031 and XC-T020 updated by the session that owns the ledger, not by this folder.
