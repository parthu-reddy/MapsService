# P14-T004 on Oracle staging: the original 500-rps mixed smoke

Original procedure (phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t004):
- **Precondition:** the declared source mixture is 425 tiles, 50 postal, 20 routes and 5 authenticated writes per
  second, for 60 seconds.
- **Step:** run an open-arrival 500-rps smoke against the actual staging dependencies, and record dropped iterations.
- **Pass:**
  - report the exact mix, the total achieved and attempted rates, the errors, and sampled data and ACL correctness;
  - assess the source's zero-5xx smoke condition honestly. This run alone does not prove soak, availability or any
    other mix.
- **Evidence:** `evidence/P14/P14-T004/manifest.json` and `evidence/P14/P14-T004/500rps-smoke-report.json`.

Declared mixture: `config/operator/production-workload.v1.json` `validation.source_500_rps_smoke` (the same numbers
are in `config/contracts/workloads.v1.json` `source_smoke_rps`). Adopted gates for the smoke:
- `workloads.v1.json` `additional_targets.source_smoke_5xx_max` = 0;
- `dynamic_5xx_timeout_fraction_max_exclusive` = 0.005;
- docs/integration/java-identity-gateway/requirements/GW-05/Requirement/PERFORMANCE-AND-CAPACITY.md: "Correctness/ACL
  errors and lost acknowledged writes must remain zero". 4xx, 429, denial, timeout, cancellation and dropped/unsent
  work are each reported as their own population.

User decisions that carry over from P14-T005 (execution/maps-priority/p14-t005-oracle/README.md):
- 13 Dec 2026: P14 load runs on Oracle staging.
- 14 Dec 2026: signed-in load uses seeded Dev customers, signed in through the Dev OTP lookup. Their Maps writes are
  removed after the run.
- 14 Dec 2026: the generator runs on the VM, in capped shards on the ingress network.
- 14 Dec 2026: every live check is a script, and the same thing is not tested twice.
- Background from the starting session, 16 Dec 2026: close P14-T004 by its original procedure on staging, then commit
  to main and push.

Phases, in dependency order:
1. [Phase1_Controller](Phase1_Controller/plan.md): add the P14-T004 procedure to the P14 controller and generator,
   with ACL probes, write read-back and per-row case ids.
2. [Phase2_LoadUsers](Phase2_LoadUsers/plan.md): ten signed-in load users (481–490) instead of six.
3. [Phase3_Calibration](Phase3_Calibration/plan.md): short bounded runs at the full rate. These are engineering only,
   and they may change only the generator's placement.
4. [Phase4_Smoke](Phase4_Smoke/plan.md): the 60-second smoke of record, its recorder and the ledger.

Decisions: [DECISIONS.md](DECISIONS.md). Progress: [CHECKPOINT.md](CHECKPOINT.md).
