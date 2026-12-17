# Phase 3 — the two runs of record

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T020 --seconds 900
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T020P --seconds 1200
python3 execution/maps-priority/p14-t020-oracle/record.py <DRILL_RUN> <POLICY_RUN> --check
python3 execution/maps-priority/p14-t020-oracle/record.py <DRILL_RUN> <POLICY_RUN>
```

The controller exits 2 by design (K7). If the controller loses the VM: `p14_oracle.py --procedure P14-T020 --resume <RUN>`.
The drill stops the policy unit, restores one replica of each service and starts the unit again; confirm with
check-staging and `systemctl is-active maps-autoscale`.

Record whatever the result. The ledger row stays open unless the verdict is `passed`.
