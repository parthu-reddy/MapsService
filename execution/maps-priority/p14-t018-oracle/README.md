# P14-T018 on Oracle staging — builders and ingestion cannot consume serving capacity invisibly

Original procedure ([OG28 validation](../../../phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md)):
- **Precondition:** production-sized build storage/CPU/RAM requirements and isolation controls are measured.
- **Step:** run an allowed candidate build alongside the serving workload, then resource-exhaust the builder.
- **Pass:**
  - serving interference is bounded by the adopted architecture, and candidate failures leave the active release intact;
  - the capacity/cost report includes scratch peak, indexes, replicas and retained rollback artefacts.
- **Evidence:** `evidence/P14/P14-T018/manifest.json` and `evidence/P14/P14-T018/build-serving-interference.json`.

Inputs taken as given:
- **Adopted same-host caps** (`config/operator/production-workload.v1.json` build_isolation): builder ≤ 1 CPU, ≤ 4 GiB,
  ≤ 20 GiB scratch; free disk ≥ 20%; serving utilisation ≤ 0.7 before a build; p95 increase ≤ 20%; normal 429 = 0;
  5xx/timeouts < 0.005; automatic retries 0; acknowledged writes lost 0.
- **Serving workload:** the adopted small_pilot mix (220/s, six shards, users 481–486), as P14-T005 passed it.
- **Allowed candidate build:** the national basemap through `cmd/maps-national-tiles` (the hash-bound operator path),
  measured on 28 October (8.24 GB prepared cache + 3.35 GB archive, 259 s encode in a 4 GiB / 2 CPU cgroup, no OOM).
  The national Nominatim build needs ~35 GB and 5 h 14 min (H12a) and exceeds the adopted caps, so it is not the candidate.

Phases, in dependency order:
1. [Phase1_Tooling](Phase1_Tooling/plan.md): build drill, policies/approval, preflight, capacity facts, recorder, tests
   and planted defects. No VM.
2. [Phase2_Calibration](Phase2_Calibration/plan.md): the candidate build alone on the VM (no load), which fixes
   `build-plan.json` `candidate_timeout_s` and with it the run's length. **Needs the user's approval U1.**
3. [Phase3_Build](Phase3_Build/plan.md): the run of record: baseline, candidate under load, two exhaustion variants,
   recovery. **Needs a fresh U1 approval** (an approval is valid 24 h).

Tools: [record.py](record.py), [build-plan.json](build-plan.json). Controller: `scripts/performance/p14_oracle.py
--procedure P14-T018`. VM side: `scripts/performance/build_drill.py`, `soak_sampler.py`, two `stress_guard.py`
(serving set; builder label `mapsservice.national.job`).

Decisions: [DECISIONS.md](DECISIONS.md), B1–B10 and U1. Pitfalls applied: CP-108, CP-109, CP-112, CP-113, CP-115, CP-117,
CP-118, CP-119, CP-120.

**VM access.** No run, probe or ssh until the P14-T007 session says the VM is clear.
