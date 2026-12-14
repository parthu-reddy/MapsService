# P14-T005 on Oracle staging — thirty-minute rated mixed load

Original procedure (phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md#p14-t005):
- **Precondition:** the rated tier, the dynamic operation mix and a representative India release are adopted.
- **Step:** run 30 minutes after a recorded warm-up, with distinct actors and broad geography.
- **Pass:**
  - p50/p95/p99/max and 4xx/429/5xx/timeout counts are recorded per endpoint;
  - the adopted latency and error budgets pass, or stay failed;
  - missing India-sized data, hardware or workload agreement blocks the capacity rating; tiny fixtures never stand in.

Adopted workload: `config/operator/production-workload.v1.json` (`small_pilot`):
- 200 logical tiles/s;
- 20 dynamic requests/s: postal 6, routes 5, search 4, area metadata reads 3, signed-in writes 1, bounded spatial 1;
- 25 concurrent sessions.

Budgets: `config/contracts/workloads.v1.json` `latency_targets`, plus the error budgets in the workload file.

User decisions in chat:
- 13 Dec 2026: "Yes, start P14-T005".
- 14 Dec 2026, the test account: "Yes, seeded Dev customers". Signed-in load uses several seeded Dev customers, signed
  in through the Dev OTP lookup. Their Maps writes are removed after the run.
- 14 Dec 2026, the load path: "Generator on the VM". This is P13-T011's placement, and it replaces the 3 Dec "temp rule
  for my IP" for this procedure.
- 14 Dec 2026: "Yes, enable them first". Turn on the signed-in areas, notes and spatial features on staging before the
  run.
- 14 Dec 2026: "always try to automate testing ... don't test repeatedly same things". Every live check is a script.

Found on 14 Dec 2026, read on the VM and in the source:
- The edge has `MAPS_PRIVATE_AREAS_CONFIG` and `MAPS_PRIVATE_ROUTING_CONFIG` empty, so areas, notes, relations and saved
  routes answer 404.
- The staging database has no postal coverage release, no approved actor and no runtime login for the areas role.
- `privateareas` accepts only mode `synthetic`, and the validator accepts only a `synthetic` coverage release of at most
  64 regions and 10,000 points.

Phases, in dependency order:
1. [Phase1_PrivateAreas](Phase1_PrivateAreas/plan.md)
2. [Phase2_LoadUsers](Phase2_LoadUsers/plan.md)
3. [Phase3_Generator](Phase3_Generator/plan.md)
4. [Phase4_RatedRun](Phase4_RatedRun/plan.md)

Decisions taken during the work: [DECISIONS.md](DECISIONS.md).
