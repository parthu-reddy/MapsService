# Phase 4 — bounded run, then the 30-minute run

1. A bounded engineering run (`--seconds 120`): every endpoint is answered correctly and nothing is left after cleanup.
2. The rated run: 1800 s after a recorded warm-up. The report holds per-endpoint histograms
   (`evidence/P14/P14-T005/rated-load-histograms.json`) and a manifest. Budgets are judged against
   `workloads.v1.json`.
3. Record the result through a `record.py` that re-derives every number from the raw rows. A budget that fails stays
   failed, with its evidence. The capacity rating stays false (synthetic-free national data, but a single
   unprovisioned VM).
