# P13-T011 on Oracle staging — build limits protect serving

User decisions, 13 December 2026: "Yes, take P13-T011"; performance tests run on the Oracle VM, never locally;
"On the VM, capped" (the load generator runs on the VM with a CPU cap); "Yes, fix routing first"
(`execution/maps-priority/routing-speed`, shipped first).

Original procedure (phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md#p13-t011):
precondition — a heavy candidate build has explicit CPU/RAM/scratch quotas separate from serving pools; step — exhaust
candidate resources during concurrent rated browsing/routing; pass — the candidate fails/pauses visibly within quota,
active data stays intact, serving interference stays within the adopted bound and no unbounded retry fills disk again.

Workload and budgets are the frozen v8 policy, unchanged
(`evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json`): 200 logical MVT/s + 5 routes/s,
25 actors, 1800 s baseline, ≥ 60 s healthy-build and exhausted-build windows, 60 s recovery, 512 in flight, 2 s
deadline, ≤ 250 ms dispatch lag, p95/p99 map 25/75 ms and route 300/800 ms, ≤ 20 % p95 increase during builds, zero
incorrect/failed/late/unsent work.

Only placement changes (decision D1 in DECISIONS.md): serving is the deployed staging stack on the 4-CPU VM; the
candidate is the same `maps-engine-build` fixture (prepared input and pinned Valhalla 3.9.1 image of
`evidence/P04/engine-regional-runs/20261025T175349.390507Z`) in a container with 1 CPU, 768 MiB, 256 MiB scratch
(16 MiB scratch for the exhaustion stage); the generator is the existing `scripts/performance/mixed-public-load.mjs`
on the pinned Linux Node in a container capped at 0.5 CPU / 256 MiB, reaching Caddy on loopback over HTTPS.

Phases: [Phase1_Harness](Phase1_Harness/plan.md) → [Phase2_RatedRun](Phase2_RatedRun/plan.md).
