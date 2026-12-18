# Phase 3 — the step stress of record

Start the stress run only after Phase 2 is complete. validation.md here is committed with every bound fixed, and the
report records its SHA-256. The first `stress` run started after that commit is the run of record (T11), whatever its
outcome.

Before starting, repeat the Phase 2 preflight: the VM is clear, no `maps.p14-oracle` containers, the stack is healthy
and there is headroom. Then:

    caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T006 --seconds 1320

The stage is 1,350 s with the warm-up, plus setup, the read-back and cleanup.
- If the controller dies, resume with `--resume RUN_ID`. The VM side keeps running.
- If the guard trips, it stops the generators at once. The run is recorded as a safety failure (validation.md), never
  rerun silently.

Then:

    python3 execution/maps-priority/p14-t006-oracle/record.py RUN_ID --check
    python3 execution/maps-priority/p14-t006-oracle/record.py RUN_ID

The recorder is the only author of the following:
- the report and manifest;
- the ledger row (`passed`, or `failed_on_staging`);
- `execution/STATE.json`;
- the OG28 checklist and validation status.

PROGRESS.md and the lessons are written after it.
