# Phase 2 — bounded rehearsal on staging (only after the VM is clear and U2 is answered)

Run from the shared checkout after merge (it holds `.tools/node-linux-*`). Preflight: the check-staging skill passes; no
`maps.p14-oracle` containers; at least 12 GB MemAvailable.

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T020 --seconds 899
python3 execution/maps-priority/p14-t020-oracle/record.py <RUN> --check
```

899 s runs stage `bounded`, so it can never be recorded; every action of the plan still runs. Then run check-staging
again: one healthy replica of each service.
