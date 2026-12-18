# Phase 3 checklist

- [ ] Phases 1–2 committed to main; local CI exit 0.
- [ ] Visibility flip approved by the user (if Actions is still refused); secret scan clean; repo made private again after publish.
- [ ] Shipped; running proxy digest equals `deploy/pins/caddy.env`; `caddy list-modules` in the running container shows the module.
- [ ] Preflight recorded; at least 10 minutes after the deploy.
- [ ] Calibration run; checkpoint script passes (or bounds tuned, the tuning recorded, then recalibrated).
- [ ] Run of record; `record.py RUN --check` output kept in the run folder with its sha256.
- [ ] DECISIONS T22 with the verdict, set against T20; recording step per the user's decision.
