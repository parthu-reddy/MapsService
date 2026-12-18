# Phase 3 checklist

- [x] Phases 1–2 committed to main; local CI exit 0.
- [x] Visibility flip approved by the user (if Actions is still refused); secret scan clean; repo made private again after publish.
- [x] Shipped; running proxy digest equals `deploy/pins/caddy.env`; `caddy list-modules` in the running container shows the module.
- [x] Preflight recorded; at least 10 minutes after the deploy.
- [x] Calibration run; checkpoint script passes (or bounds tuned, the tuning recorded, then recalibrated).
- [x] Run of record; `record.py RUN --check` output kept in the run folder with its sha256.
- [x] DECISIONS T22 with the verdict, set against T20; recording step per the user's decision.

Result (T22): run 20261218T074538Z fails 2 of 15 gates (baseline and latency_recovered: 1x map p95 101.7 ms and 111.6 ms against 100 ms). The ledger is unchanged, pending the user's decision on record.py's one-verdict rule.
