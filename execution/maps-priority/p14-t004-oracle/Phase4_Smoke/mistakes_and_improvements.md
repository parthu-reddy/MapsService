# Phase 4 mistakes and improvements (observed, 16 December 2026)

## What happened

The smoke of record, `20261216T035907Z`, ran the source mixture for 60 s from one schedule in ten shards:
- **Attempted:** 30,000 offers at 500/s.
- **Answered:** 345.4/s sent and answered, 341.2/s correct.
- **Dropped:** 9,275 offers, all `unsent_capacity`.
- **Errors:** 5xx 0, timeouts 0, transport 0, other 4xx 0, incorrect 2xx 0.
- **429:** 252, all named: 242 `ROUTING_BUSY`, 10 `AREA_BUSY`.
- **ACL:** 100 of 100 probes correct, 0 breaches.
- **Read-back:** 0 acknowledged writes lost.
- **Host:** 94.9% busy on average across the window.

It failed `no_dropped_iterations` and `source_zero_5xx`. The second fails because a dropped offer has no HTTP status
and cannot count as not-5xx. Every other gate held. The result is recorded as `failed_on_staging`.

## Mistakes

1. **The recorder's manifest did not fit the canonical schema for a failed run.** It added a `failing_gates` field,
   and `audit_manifest` refused the exact field set. Its assertion stopped the recorder before the ledger was
   touched. The audit also certifies only `passed`, so a failed receipt now asserts that the audit's only finding is
   that status, with the gates in the report and the ledger decision. Lesson: run the receipt audit's failed-run
   shape in the recorder design, not only the passed one.
2. **The checklist promised "0 audit errors" for any outcome.** It was written for a pass, and the checklist now
   records the deviation. Write a failure's receipt rules beside the pass's before the run.

## Improvements

- Every number was fixed in validation.md before the run (SHA-256 `816ed235bd2e…` in the report and on disk), so
  the failure could not be argued away afterwards.
- The bounded-run dry-runs in Phase 3 meant the recorder accepted the real smoke on the first `--check`.
- The receipts were scanned for IP addresses, phone numbers and secrets before commit. The only digit runs that
  looked like phone numbers were inside hashes and request ids.
