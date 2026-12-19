# Phase 3 — the drill of record

After Phase 2 passed its own validation. One run, 1,500 s measured after the 30 s warm-up, six shards of the adopted
220/s mix, three drills at 330 s, 730 s and 1,130 s (K3), each a page-cache drop 15 s before and 480 synchronised hot
public misses with up to three immediate retries (K4). The recorder records it whatever its result: passed or failed, never
hidden and never rerun to obtain a pass without a stated defect fix.

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T017 --seconds 1500
python3 execution/maps-priority/p14-t017-oracle/record.py <RUN> --check
python3 execution/maps-priority/p14-t017-oracle/record.py <RUN>
```

The recording session then updates the ledger row, STATE, the OG28 checklist and PROGRESS from the verdict.
