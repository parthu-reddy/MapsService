# P05/P03 nine — preflight

Baseline main b9d0fb2 (PR #24 merge); ledger 453 scoped / 114 delivery / 54 remaining,
frozen in `BASELINE-LEDGER.json`. Targets: P05-T005..T009, P05-T013, P05-T027,
P03-T008, P03-T010. Per-assertion mapping is in `execution/CURRENT-BATCH.json`.

Ordering deviation (recorded, not hidden): this preflight ran after the Java
verifier diagnostics (IdentityService d964ac8), the Go relay Retry-After and
Java-mode readiness fixes and the test drafts were written, not before them.
No acceptance evidence existed at that point; `acceptance_batch.py` preflight
returned `preflight_valid` against the frozen baseline (`preflight.json`).

Reusable coverage: shared actor beforeAll (P05 shared actors), PR #24 harness
(stack/images/run), browser pacing helpers. Missing before this batch: forged
credential reaching Java, refusal-stage evidence, rotation volume, key-fetch
canary, sentinel volume, accurate relay Retry-After, Java-mode edge readiness.

Selection: one serial fixture run of the P05 shared-actor group, P05-T009
(restarts Identity, last), then the P03 group (stops dependencies). Expected
runtime ~25–40 min. Heavy concurrency 1; first failures retained separately.
