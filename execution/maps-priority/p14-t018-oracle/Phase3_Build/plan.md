# Phase 3 — the build drill of record

After Phase 2 and with a fresh U1 approval (valid 24 h). One run of `build_seconds()` measured seconds after the 30 s
warm-up (B2), recorded whatever its result.

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T018 --seconds <build_seconds> --reviewer "<name>"
python3 execution/maps-priority/p14-t018-oracle/record.py <RUN> --check
python3 execution/maps-priority/p14-t018-oracle/record.py <RUN>
```

`<build_seconds>` = `python3 -c "import sys; sys.path.insert(0,'scripts/performance'); import p14_oracle; print(p14_oracle.build_seconds())"`.
The recording session updates the ledger row, STATE, the OG28 checklist and PROGRESS from the verdict.
