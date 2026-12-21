# Phase 5 — the drill with one engine replica and no replica policy (21 December 2026)

Decision (DECISIONS, "One engine replica"): Valhalla runs one replica, fixed by `deploy.replicas` in
`deploy/compose.production.json`, which `tests/deploy/test_national_services.py` derives from `CountryEngineSlots` and the
engine's worker threads. The autoscaler, its unit, its policy file, the policy run (`P14-T020P`), the calibration phase
and the drill's Valhalla actions are removed. The drill adds, kills, restores and removes edge replicas only, and samples
Valhalla so a second replica would be seen.

After the deploy that removes `maps-autoscale.service` (deploy-staging skill; `stack.py deploy` removes the
unit and reports `no_replica_policy_unit` and `engine_replicas`):

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T020 --seconds 900
python3 execution/maps-priority/p14-t020-oracle/record.py <DRILL_RUN> --check
```

The controller exits 2 by design (K7). If the connection drops: `p14_oracle.py --procedure P14-T020 --resume <RUN>`.
`autoscale_oscillation` is not applicable while there is one engine replica (user, 21 December 2026). `record.py` derives that
from the code, compose and the run's samples (validation.md, "Variants"), so a drill whose gates all hold can pass.
