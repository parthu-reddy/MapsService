# Phase 4 validation: P14-T004 acceptance, fixed before the smoke

Fixed 16 December 2026, before any P14-T004 run (CP-117). The controller writes this file's SHA-256 into the run's
`report.json`. `record.py` refuses a run whose `validation_sha256` differs from this file's current SHA-256, so these
numbers cannot move after the run.

`record.py <run>` re-derives each item from the raw response rows and the repository, not from the controller's
summary. The row passes only when every **gate** holds. Items marked **reported** must be present and re-derived, but
have no threshold.

## Run identity
1. **Gate:** `procedure` = `P14-T004`, `stage` = `smoke`, `seconds` = 60, warm-up 0, 10 shards, users 481–490, one
   start instant. `capacity_rated` and `production_ready` are false, and the run is not `engineering_only`. The
   interruption is either none or D24's resumed shape: one `RemoteError` or `TimeoutExpired` during stage `smoke`.
2. **Gate:** the workload file's SHA-256 equals the adopted one in `production-workload.v1.json` `references`. The mix
   equals `validation.source_500_rps_smoke`: map 425, postal 50, route 20, write 5.

## Exact mix and rates (source: "exact mix, total achieved/attempted rates")
3. **Gate:** rows cover offers 0..29,999 exactly once. Each row's kind is the schedule's kind for its offer. Kinds
   total exactly map 25,500, postal 3,000, route 1,200 and write 300. Each public row's `case` is k mod n, and the
   case's endpoint equals the row's.
4. **Reported:** attempted rate = 30,000 / 60 s = 500.0/s. Sent rate = (offers − unsent) / 60. Answered rate = rows
   with an HTTP status / 60. Correct rate = correct rows / 60. Each rate is given in total and per kind.
5. **Gate:** dropped iterations = 0. Dropped iterations are the unsent rows of any reason (`unsent_generator_late`,
   `unsent_capacity`, `unsent_no_session`, `unoffered_after_cancellation`). They are reported by reason.

## Errors (source: "errors"; GW-05: each population separately)
6. **Reported:** per endpoint and in total, the counts of 2xx, 4xx (other than 429), 429, 5xx, timeout, transport and
   unsent. 429 and 4xx are also counted by refusal code. Latency is nearest-rank p50/p95/p99/max of offered latency
   over all 30,000 rows (no warm-up, E3). No latency target is judged: the source sets none for the smoke.
7. **Gate, source zero-5xx (`workloads.v1.json` `source_smoke_5xx_max` = 0):** 5xx = 0 over all 30,000 rows, tiles
   included. **"Assessed honestly"** means a request with no HTTP status cannot be counted as not-5xx. The condition
   is therefore **met** only when 5xx = 0 **and** timeout = 0 **and** transport = 0 **and** dropped = 0. Otherwise it is
   **not met**, and the report names which of these is non-zero.
8. **Gate, `dynamic_5xx_timeout_fraction_max_exclusive` = 0.005:** over the 4,500 non-tile rows, (5xx + timeout) /
   rows < 0.005.
9. **Reported, not a gate:** 429 refusals. The source smoke sets no 429 limit. `normal_traffic_429_max` = 0 belongs
   to build isolation and the rated tier, not to this smoke. Every 429 must carry a declared finite refusal code
   (gate). The count and codes go into the ledger decision text.

## Data correctness (source: "sampled data correctness"; GW-05: correctness errors zero)
10. **Gate:** every 2xx row is correct. Fixed reads equal their readiness capture. Dynamic answers pass the browser's
    own validators (CP-095). Writes return the committed revision and etag. So 0 incorrect 2xx.
11. **Gate:** 0 rows with a 4xx other than 429. A correct request refused as malformed, mismatched or not found is a
    correctness error.

## ACL correctness (source: "sampled ACL correctness"; GW-05: ACL errors zero)
12. **Gate:** exactly 100 ACL probe rows, 10 per shard, inside the 60 s window (E7). Each must match its expectation:
    - `acl_area_get_foreign` 404 `NOT_FOUND`;
    - `acl_note_get_foreign` 404 `NOT_FOUND`;
    - `acl_area_put_foreign` 404 `NOT_FOUND`;
    - `acl_area_get_anonymous` 401.
    Any 2xx is an ACL breach. Any other status, timeout or transport error makes the probe unassessed, and an
    unassessed probe fails the gate too.

## Lost acknowledged writes (GW-05: zero)
13. **Gate:**
    - read-back covered every acknowledged area and note of all ten users, with every read-back answered 200;
    - every acknowledged area was found at its acknowledged revision, or higher only after an unanswered update;
    - every acknowledged note was found at revision 1;
    - every area A was found at revision 1, so no foreign PUT committed.
    Lost = 0. `uncommitted_answer_unknown` is reported.

## Quotas, sessions and side effects
14. **Gate:**
    - every user's writes stayed at or below 40 a minute, measured and probe writes together (E5);
    - setup = 40 rows (4 per user), all correct;
    - every shard kept its session (keeper passes, no failed pass, no secret refusal), with sign-ins within budget.
15. **Gate:**
    - cleanup before and after each left 0 rows in every closure table;
    - the rows deleted after the run are at least the acknowledged creates plus the setup's 30 areas and 10 notes;
    - the active release is unchanged;
    - no serving container restarted.
16. **Reported:**
    - host busy %, per-role cores and the generator's throttling, sampled once a second across the stage;
    - geography observed: tiles from 20 cities, postal from every circle in the 60-PIN sample, routes from ≥ 10
      cities. These minimums are D25's, fixed here before the run (**gate**).

## Verdict
- **Passed:** every gate holds. The ledger row becomes `passed`.
- **Failed:** any gate fails. The ledger row records `failed_on_staging` with the failing gates, and the counts stay.
  A failed smoke is recorded, never retried until it passes (E12).
- The report and the ledger text always say that this 60 s run does not prove soak, availability, capacity or any
  other mix.
