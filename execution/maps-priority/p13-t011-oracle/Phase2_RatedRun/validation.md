# Phase 2 validation

`python3 -c` over `evidence/P13/P13-T011/oracle-runs/<run>/report.json`: `passed` true, `engineering_only` false,
every value in `assertions` true, `errors` empty, `cleanup` "removed"; baseline `elapsed_seconds` ≥ 1800 and
`offered` = 205 × (1800 + the 10 s warm-up, D6) = 371 050; response row counts in each `*-responses.jsonl.gz` equal that stage's `offered`.

`execution/maps-priority/p13-t011-oracle/record.py <run> --check` performs these checks and also re-derives every
stage's row count, correctness, percentiles, absolute budgets and interference from the raw response rows.
