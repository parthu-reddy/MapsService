# Phase 4 validation

`record.py <run> --check` passes only when all of the following hold:
- row counts equal the offered counts for every endpoint;
- every row is correct;
- the per-endpoint percentiles re-derived from the rows equal the report's;
- the budgets are judged as the report states;
- the warm-up is recorded;
- there are ≥ 25 distinct actors;
- the geography spread meets its minimums (postal circles, search cities, route cities);
- cleanup left 0 rows;
- `engineering_only` is false.

The recorder must refuse a bounded run.
