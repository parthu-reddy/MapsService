# Phase 3 — the eight-hour soak of record

Start the soak only after Phase 2 is complete. Before starting, commit this file and `validation.md` with every bound
fixed. The first soak started after that commit is the run of record (S3), whatever its outcome.

    caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T007 --seconds 28800

The controller runs in the background on the Mac.
- If it dies, resume with `--resume RUN_ID`; the VM side keeps running (S9).
- If it stops, retry the resume with back-off. The detached stage finishes on the VM whatever happens to the Mac.

Then:

    python3 execution/maps-priority/p14-t007-oracle/record.py RUN_ID --check
    python3 execution/maps-priority/p14-t007-oracle/record.py RUN_ID

The recorder is the only author of the following:
- the report and manifest;
- the ledger row (passed: 486/507; failed: `failed_on_staging`);
- `execution/STATE.json`;
- the OG28 checklist and validation status.

PROGRESS.md and the lessons are written after it.
