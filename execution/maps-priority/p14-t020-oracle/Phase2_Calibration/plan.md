# Phase 2 — rehearsal and threshold calibration (VM clear, U2 answered)

Run from the shared checkout after merge (it holds `.tools/node-linux-*`). Preflight: check-staging passes, no
`maps.p14-oracle` containers, at least 12 GB MemAvailable, and no soak or other load run in progress.

1. Deploy (deploy-staging skill). This installs `maps-autoscale.service`; confirm `systemctl is-active` and one
   replica of each service.
2. Rehearse and read the demand:

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T020 --seconds 899
python3 execution/maps-priority/p14-t020-oracle/record.py <RUN> --check
python3 execution/maps-priority/p14-t020-oracle/record.py <RUN> --demand
```

3. Put the printed `up_above` and `down_below` of each service in `config/deploy/scaling-policy.json`, run
   `python3 -m unittest tests.performance.test_p14_t020`, commit, and deploy again.

899 s runs stage `bounded`, so it can never be recorded; every drill action still runs.
