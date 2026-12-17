# Phase 3 — the drill of record

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T020 --seconds 900
python3 execution/maps-priority/p14-t020-oracle/record.py <RUN> --check
python3 execution/maps-priority/p14-t020-oracle/record.py <RUN>
```

The controller exits 2 by design (K7). If the controller loses the VM: `p14_oracle.py --procedure P14-T020 --resume <RUN>`.
The drill restores one replica of each service itself; confirm with the check-staging skill.

Record whatever the result. The ledger row stays open unless the verdict is `passed`.
