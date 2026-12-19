# P14-T018 decisions

Written 17 December 2026 before any P14-T018 run, with no contact with the staging VM.

- **B1. Candidate build = the national basemap, split encode, within the adopted caps.** Policy = the split-encode
  policy (`config/operator/national-basemap.local.split.policy.json`) with: the published Planetiler pin
  (`internal/nationaltiles/planetiler_pin.go`), the current profile's SHA-256, 1 CPU, 4 GiB (heap 1,536 MiB), 20 GiB
  disk, 12 GiB archive, 8 GiB host reserve. The decoder bounds (`policy.go` DecodePolicy) were checked by decoding all
  three generated policies and approvals with the real Go decoders on 17 December 2026 (all accepted).
- **B2. One run: baseline 600 s → candidate (timeout from Phase 2 + 120 s slack) → exhaust_memory 600 s → exhaust_disk
  600 s → recovery 300 s,** under the rated workload throughout (P14-T007's soak placement and ACL clock). Offsets
  come from `build-plan.json`; its SHA-256 goes in the report.
- **B3. Caps enforced by the builder itself** (`internal/nationaltiles/run.go`): `--cpus`, `--memory`/`--memory-swap`,
  the policy's disk budget via its workspace watcher (JOB_DISK_QUOTA) and host reserve (HOST_RESERVE_REACHED), OOM →
  ENGINE_MEMORY_LIMIT, `--pull never`, network none, read-only. The build drill samples its cgroup every 5 s and proves
  the caps applied (cpu.max `100000 100000`, memory.max 4 GiB).
- **B4. Exhaustion variants:** memory 512 MiB (heap 256 MiB) must fail with ENGINE_MEMORY_LIMIT or an OOM kill; disk
  2 GiB (archive 1 GiB) must fail with JOB_DISK_QUOTA or HOST_RESERVE_REACHED. Neither activates anything, and serving
  stays within B5 bounds during each window.
- **B5. Interference bound:** in each job's window, each endpoint's p95 ≤ 1.2 × its baseline p95 and ≤ its
  workloads.v1.json target (≥ 20 samples in both); no 429 on normal traffic; no incorrect 2xx; unexplained < 0.005 per
  population.
- **B6. No automatic retry, nothing kept.** One start per job; each job's folder removed after it; the run's work
  folder and every builder container gone at cleanup. A candidate is never activated (`activated` false).
- **B7. Eligibility at the start:** data volume ≥ 20% free and ≥ 28 GiB (20 GiB scratch + 8 GiB reserve); serving
  cores (generator and builder excluded) ≤ 0.7 × 4 over the baseline window. The preflight refuses to start when the
  source (`/opt/maps/data/search/source/india.osm.pbf`, SHA-256 ac4a79b5…6c06) or the pinned image is missing; restore
  the source with `national_search.py send`; the image must already be on the VM (`--pull never`).
- **B8. Calibration first.** The candidate, then each variant, no load; the candidate's timeout 5,400 s (the decoder's maximum): its seconds fix
  `candidate_timeout_s` = measured seconds × 1.5, rounded up to a minute, ≤ 5,400. Then the plan is committed before
  the run of record and never edited after it.
- **B9. Capacity/cost report:** scratch peak, archive bytes, builder memory peak and seconds, maps and Nominatim database
  and index bytes, replicas per service, images in use and retained (rollback artefacts), data folders. **Price:** none
  is recorded for the staging host; the report states it as missing (P14-T021 owns the cost envelope) and never
  invents one.
- **B10. Known limit:** the generator shares the VM (H28-GEN), so measured interference includes its own load. Stated
  in the evidence, not hidden; it can only make the bound harder to meet.
- **B11. What run 20261218T170727Z changed (not recordable; gates 3 and 4 failed).** No serving limit changed.
  - The build shared the databases' volume. Their commits waited on it, held row locks past the 250 ms `lock_timeout`, and
    the edge answered `AUTHORITY_UNAVAILABLE`. Probe on the idle VM (`evidence/P14/P14-T018/diagnosis/`): an 8 KiB sync
    takes 0.6 ms (p50), 1,100 ms beside a writer on the same volume, 0.7 ms with the writer on the boot volume. A build's
    workspace is now on its own volume and the preflight refuses any other. A byte-rate limit was not used: on ext4 a
    throttled writer can hold up the journal commit that a database's sync waits for.
  - The builder ran at the serving containers' CPU weight. It now has the lowest (`--cpu-shares 2`, cpu.weight 1).
  - At 1 GiB the memory variant only thrashed its file cache until its deadline. It is now 512 MiB, a JVM that runs out
    of heap is reported as ENGINE_MEMORY_LIMIT, and the calibration runs both variants.
- **B12. What exhausts this build's memory (calibration 3, before the rerun).** An OOM kill cannot be forced within the
  policy's bounds: the recipe works through files, so at 192-256 MiB of heap in 512 MiB it is held at its limit (105 of 108
  samples) and slows until its deadline, and at 128-160 MiB it refuses to start. The procedure asks to resource-exhaust
  the builder, not for a kill. Gate 4 therefore also accepts a variant held at its own proved limit until its deadline.
  This widens my earlier expectation; the serving, activation and cleanup conditions are unchanged.
  Limitation: file cache also fills a healthy build's limit (87% of the candidate's samples), so being at the limit is
  evidence only together with the missed deadline. At 512 MiB the workspace grew by about 25 MiB/s for two minutes and
  then by about 2 MiB/s.
- **B13. Run of record 20261218T202320Z: failed (gates 2, 3 and 4). National builds do not run on the serving host.**
  - B11 removed the failures: no unexplained or incorrect answer in any window, every session kept, the active release,
    containers and written data unchanged, guards held, cleanup complete (gates 1, 5, 6, 7 and 8 pass).
  - Interference is still over the 20% bound on every gated endpoint during the candidate: tiles 76.7 to 108.7 ms (+42%, target
    100), POI search 327.7 to 423.6 ms (+29%, target 400), text search +51%. Both variants were contained, but the same
    bound fails in their windows, so gate 4 fails.
  - The candidate ended on its 4,140 s deadline. Alone it takes 2,731.5 s: at the lowest weight it gets only spare CPU.
  - Cause: CPU. Idle time fell from 31.8% to 10.6% of 4 CPUs, with 4.1% steal and 4.4% iowait. A smaller CPU share would
    lengthen a build that already misses its deadline, and a longer deadline would not reduce the interference.
  - So the adopted default in `config/operator/production-workload.v1.json` applies: a separate build worker. Its exception
    for same-host builds needs this isolation to pass, and it did not. P14-T018 stays open until it runs with the builder
    on its own worker. No gate was changed after the run.
- **U1. User decision (blocks Phase 2 and Phase 3).** `maps-national-tiles` refuses to run without a reviewed approval
  (`DecodeApproval`): schema 1, the policy's SHA-256, the source's SHA-256, source use
  `inactive_local_basemap_development`, `source_use_reviewed` and `resource_limits_authorized` true, a reviewer, a
  review time within 24 h, `production_authorized` false. The controller writes it only with `--reviewer "<name>"`, given
  after the user approves, in chat, running the candidate build on the staging VM with the caps in B1. Each approval is
  valid 24 h, so Phase 3 needs its own.
