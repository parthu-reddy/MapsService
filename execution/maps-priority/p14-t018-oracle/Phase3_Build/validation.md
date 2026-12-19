# Phase 3 validation — gates of the build drill (fixed before any run, CP-117)

`record.py` judges each gate from the run's raw files: the build drill's lines, the response rows, the per-second
sampler, each shard's ACL and read-back blocks, both guards' facts, the preflight, cleanup and capacity facts. The report
records this file's and build-plan.json's SHA-256; a change to either after the run makes it unrecordable. Every number
below is restated in `record.py`.

**Recordable at all:** procedure P14-T018, stage `build`, `seconds == build_seconds()` from the committed plan,
validation and plan SHA-256 unchanged, controller `errors == []`, every controller assertion true.

**Windows** (ms after the shared start): baseline from 30,000 to the candidate's start; each job's window from its start
to its exit line. Latency is offered latency, p95 by nearest rank, judged with ≥ 20 samples in both the window and the
baseline, against workloads.v1.json targets (P14-T017's mapping).

1. **g1_eligible_at_start** — the workspace is on another volume than the databases, with ≥ 20% and
   ≥ 28 GiB free; the data volume ≥ 20% free; serving cores (every role but the generator and
   `other`, which holds the builder) over the baseline ≤ 0.7 × 4.
2. **g2_candidate_built_within_caps** — the candidate started once, exited 0 with `status: built` and `activated: false`,
   workspace peak ≤ 20 GiB, no OOM kill, memory peak ≤ 4 GiB + 16 MiB (`memory.peak` counts file cache and may pass
   the limit by a page; calibration 1, before any run of record), and every cgroup sample showed cpu.max `100000 100000`, cpu.weight `1`
   and memory.max 4,294,967,296.
3. **g3_serving_interference_bounded_during_candidate** — in the candidate's window: every judged endpoint's p95 ≤
   1.2 × its baseline p95 and ≤ its target (at least one endpoint judged); no 429; no incorrect 2xx; any non-200
   < 0.005 per population (tiles, dynamic).
4. **g4_exhaustion_contained** — each variant exited non-zero with its expected code (memory: ENGINE_MEMORY_LIMIT or an
   OOM kill, or CANCELLED_OR_DEADLINE with ≥ 90% of samples at ≥ 95% of the variant's own proved memory.max, B12; disk: JOB_DISK_QUOTA or HOST_RESERVE_REACHED), never activated, and serving in its window met gate 3's
   bounds.
5. **g5_active_release_intact** — release and serving containers identical before and after; no ACL probe answered 2xx;
   six read-back blocks complete with 0 lost.
6. **g6_no_automatic_retry_and_cleaned** — every planned job (candidate + 2) started exactly once and its folder was
   removed; build cleanup `{folder: 0, containers: 0}`; generator cleanup left 0.
7. **g7_guards_held** — neither the serving guard nor the builder guard tripped.
8. **g8_capacity_report_complete** — scratch peak, indexes (maps and Nominatim), replicas and retained rollback
   artefacts all present; price stated as missing (B9).

Verdict: `passed` when all eight hold, else `failed`, recorded either way.
