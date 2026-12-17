# Phase 2 — candidate calibration (no load)

Only after the VM is clear and the user approved U1 in chat.

```bash
caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T018 --build-calibration --reviewer "<name>"
```

The controller uploads the builder, policies, approval and plan, runs the preflight (B7), runs the candidate alone with
the 5,400 s timeout (detached on the VM, polled every 30 s, deadline 6,600 s) and fetches its lines to
`evidence/P14/P14-T018/calibration/<run>/`. Then, by B8: `candidate_timeout_s` = measured seconds × 1.5 rounded up to
a minute (≤ 5,400), written to `build-plan.json` and committed before Phase 3. If the candidate fails within the caps
(e.g. ENGINE_MEMORY_LIMIT at 4 GiB), that is a finding: the build does not fit the adopted caps, and Phase 3 is not run
until the user decides (raise the caps in the adopted architecture, or another candidate).
