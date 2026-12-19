# P14-T023 — a post-tuning load result cannot reuse the old proof

[Plan](plan.md) · [decisions](DECISIONS.md) · [pass criteria](validation.md) ·
receipt `evidence/P14/P14-T023/manifest.json`. **Accepted as passed on 19 December 2026 by the coordinator, with B's
capacity gate blocked** (`accept.py`); the text below is the state before that decision.

## Result (19 December 2026)

| Pass assertion | Result | Evidence (under `evidence/P14/P14-T023/`) |
| --- | --- | --- |
| A is rejected as stale for the changed inputs | refused: `stale_serving_inputs`, `stale_workload_inputs`, `unbound_inputs`; 13 changed files named | `a-submitted-for-b/decision.json` |
| B needs current evidence or the gate remains blocked | B measured; its run did **not** pass, so its receipt is refused (`run_not_passed`) and B's gate stays blocked | `b-rated-run-receipt.json`, `b-submitted/decision.json` |
| Both runs retained | A untouched; B in `evidence/P14/P14-T005/generator-runs/20261219T113125Z/` | receipt `artifacts` |
| No rerun forced when inputs did not change | no `stale_*` reason for A against A's own files, or for B against the current files; eligibility of an unchanged, passing receipt is shown by the contract test | `a-unchanged-inputs/decision.json`, `tests/contract/test_benchmark_evidence.py` |

**A** is P14-T005 run `20261215T104510Z`. Its bound hashes equal the files at `901fa1dbe`, and its pins equal those of
the deploy receipt before it (`20261215T100538Z`). **B** differs in the compose file, eight image pins and four
load-harness files (the decision lists them). The release and asset releases are the same in both.

## B run `20261219T113125Z`

P14-T005's command, unchanged: same mix, cycle, seed and placement; 30 s warm-up and 1,800 s.
402,600 offers, 402,599 sent and all of those correct 2xx; no 4xx, 429, 5xx or timeout. One tile offer (number 297252,
22 minutes in) was never sent: its generator shard was 261 ms late against the 250 ms limit
(`unsent_generator_late`). Controller assertions `all_offered_work_correct` and `every_endpoint_answered_correctly`
are false; the other 13 are true. `record.py` of P14-T005 refuses the run. It was not repeated (T4).

| Endpoint | p95 / p99 ms | Budget p95 / p99 |
| --- | --- | --- |
| map | 78.6 / 148.5 | 100 / 250 |
| postal_neighbours | 62.6 / 123.3 | 120 / 250 |
| area and note reads and writes (worst) | 126.9 / 203.7 | 200 / 500 |
| route_short | 210.7 / 339.9 | 300 / 800 |
| search_text / search_poi | 138.2 / 232.2 · 319.5 / 445.2 | 400 |
| search_reverse | 88.5 / 141.6 | 250 |
| postal_code, postal_point, relation | 52.7 / 112.7 · 89.9 / 159.8 · 106.0 / 171.6 | none adopted |

Every adopted latency budget and the 5xx/timeout fraction is met. These are the controller's per-endpoint figures;
they were not re-derived from raw rows, because the recorder refuses the run first.

Cleanup: every load-user table is at 0 rows, no `maps.p14-oracle` container and no run folder remain on the VM, the 12
stack containers were not restarted, and deployed pins equal the repository's before and after.

## For the coordinator

The original pass wording is met either way: A is rejected as stale, and "B needs current evidence or the gate remains
blocked" holds because B's gate is blocked. What has **not** happened is B passing the rated workload, so B has no
current capacity proof; P14-T005 remains passed for A only. Whether to accept P14-T023 on a blocked B gate, and whether
to authorise another B run, is your decision. The receipt says `blocked`, so `audit_manifest` reports
"Missing passed scoped invocation" for it until the status is decided.

Proposed ledger row decision, if accepted:

> P14-T023: A (P14-T005 run 20261215T104510Z) submitted as B's result is refused as stale by
> `benchmark_evidence.py` (compose, eight image pins and load harness changed). B was measured by the same rated
> workload (run 20261219T113125Z): all latency budgets met and no error response, but one of 402,600 offers was never
> sent by the generator, so B's run fails and its gate stays blocked. No B capacity proof exists. One 4-CPU VM;
> capacity_rated and production_ready false.

## Limitations

- A's receipt never bound the proxy configuration and four other served files, so the evaluator would refuse it as
  `unbound_inputs` even with nothing changed. P14-T005's recorder still binds the old set; only receipts written by this
  folder's `record.py` bind the full set.
- The evaluator compares files on disk. Deployment of the pins is shown by the two images receipts; a hosted file
  changed by hand on the VM would not be seen.
- One 4-CPU VM serves and generates; no edge cache. Sign-in used `https://labouffe.in`, as in P14-T005 (T5).
- Response rows stay local, bound by SHA-256 in `b-rated-run-receipt.json`.
