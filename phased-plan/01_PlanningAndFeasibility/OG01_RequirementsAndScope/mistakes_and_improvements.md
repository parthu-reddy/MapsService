# OG01 — Observed mistakes and improvements

**Created after actual P00 implementation and 16/16 required contract cases passed.**
Completion: 2026-10-19T05:09:47.626015+00:00. This records an observed implementation mistake, not a
speculative lesson.

## Boundary fixture violated a second limit

- **Observed:** the first P00-T016 run failed while constructing the inclusive
  65,536-byte record example. Three 16,000-byte strings left a final string
  exceeding its independent 16,384-byte bound.
- **Cause:** the total-record boundary fixture did not keep every non-target
  constraint valid. The error was in the expected accepted fixture.
- **Impact:** that contract run was correctly rejected; no service or user data
  was involved. The [failed attempt](../../../evidence/P00/attempts/20261019T050201.252601Z/unittest.log) is preserved.
- **Fix:** use three 16,384-byte strings and compute the remaining field from
  the complete encoded envelope. Keep both record and per-string limits.
- **Verification:** all 16 cases passed, including L−1/L/L+1 for every declared
  limit, real 65,535/65,536/65,537-byte records, depth and field boundaries.
- **Prevention:** when testing one boundary, calculate and assert the complete
  encoded shape and keep all other constraints within their own budgets.

## Observed environment limitation

The memory sysctl probe was denied, Go was absent from PATH and Docker's daemon
socket was unavailable. The doctor records unknown/unavailable explicitly.
Future agents must not infer usable engines, RAM or rated capacity from CLI
presence, CPU architecture or local contract-test success.

## Final verification: parsed-field bytes were classified as request bytes

- **Observed:** the generic limit helper treated every name ending in `_bytes`
  as HTTP 413, including a parsed metadata string's UTF-8 length. The metadata
  field validator used the intended HTTP 422 complexity rule, exposing a
  mismatch in the contract decision model.
- **Cause:** the first generic boundary test repeated that suffix assumption
  instead of freezing independent expected statuses for each limit.
- **Impact:** an incorrect decision-table result; no HTTP service or user data
  had been deployed.
- **Fix:** explicitly identify the three whole-request byte limits; parsed
  strings, arrays and geometry complexity use 422 TOO_COMPLEX.
- **Verification:** added an independent per-limit status table plus actual
  L−1/L/L+1 UTF-8 string values, keys and arrays. All 16 P00 tests and 18
  source-tool regression tests passed. The evidence validator first rejected
  the stale old code proof, and current acceptance was refreshed afterward.
- **Prevention:** derive expected values from the API contract and independent
  fixtures; avoid reproducing the implementation's classification heuristic
  inside its test oracle. Preserve previous runs and canonical proof versions.
