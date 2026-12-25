# Recovery objectives — the draft the user decided on

**Adopted by the user on 20 December 2026:** loss of at most 3900 s and recovery within 14400 s (`config/operator/recovery-objectives.v1.json`), with hourly backups to a bucket outside
the server since 25 December. Recovery of a lost server has not been timed. The text below is the draft of before that decision.

The user declined to adopt an RPO/RTO on 26 November 2026 (`INPUT-DECISIONS.md`). P15-T031, XC-T020, P15-T011 and
P15-T030 cannot pass without one. Their recorder reports the RPO/RTO gate as **blocked** until
`config/operator/recovery-objectives.v1.json` exists with `"status": "adopted"`. This draft is not that file.

## What staging can achieve today (read in source)

- Backups are `pg_dump` snapshots on demand (`stack.py backup`), with no WAL archiving. The data loss is therefore
  everything acknowledged since the last dump.
- Restoring the database is measured in Phase 2; the 3 Dec `restore-check` of 127 tables gives no timing.
- Security history is a separate journal volume (P15-T031 Variant A), but it is on the same VM. A whole-VM loss loses
  it too.

## Options

| Option | RPO | RTO | What it needs |
|---|---|---|---|
| A. Staging as it is | 24 h (one scheduled dump a day) | 4 h, the procedure's proposed bound | A daily dump timer; an off-VM copy (H11a bucket, or the Mac as an interim) |
| B. Near-continuous | 15 min (the existing local PITR drill's engineering bound) | 4 h | WAL archiving on the staging database, with base backups and WAL shipped off the VM. New tooling and a database restart |
| C. Keep declining | — | — | The four procedures stay blocked |

In every option:
- the security reconciliation delay is measured and reported separately from the RTO, as P15-T031 requires;
- the fence stays closed for at least the session policy's window (15 min, DECISIONS R6), and that time counts inside
  the RTO.

## The file to write once adopted

```json
{"schema_version": 1, "status": "adopted", "adopted_by": "user", "adopted_on": "YYYY-MM-DD", "rpo_s": 86400, "rto_s": 14400}
```
