# Phase 3: ship, calibrate, rerun

- **Ship:** commit Phases 1–2 to main, run `scripts/dev/ci.py` locally, then ship with the `ship-to-staging` skill
  (a Sonnet subagent).
  - The proxy image needs publish-images, which needs GitHub Actions.
  - While Actions is refused for billing, publishing needs the user's yes to make the repo public for the run. Run
    the secret scan first, and make the repo private again straight after.
- **Preflight:** 0 `maps.p14-oracle` containers, at least 15 GB disk and 12 GB MemAvailable. Never the Food Delivery VM.
- **Warm-up:** wait at least 10 minutes after the deploy before the first calibration, so the gateway JIT warm-up
  measured in T20 does not affect it.
- **Calibrate:** `p14_oracle.py --procedure P14-T006 --seconds 264`, then `record.py RUN --check --scaled`.
  - Internal checkpoint (not a frozen gate): from the rows, `PROXY_*_BUSY` headers p95 ≤ 300 ms at the hold.
  - Unexplained fraction below the frozen maximum in every window.
  - 0 explicit refusals at 1x.
  - If the checkpoint misses, tune the Caddyfile bounds (Phase 2 test updated with them) and redeploy with the
    `deploy-staging` skill. No image publish is needed.
- **Run of record:** `--seconds 1320`, then `record.py RUN --check`. Judge it against the unchanged
  `Phase3_StepStress/validation.md`.
- **Recording:** recording the verdict waits on the user's decision about record.py's one-verdict rule.
- **P14-T005:** its bounds clearance is shown by data (peaks 48 and 8). A P14-T005 rerun is not part of this plan.
