# Phase 1 — build drill tooling (no VM)

Reuse: the P14 controller and generator, the slow sampler, P14-T006's stress guard (a second instance watches the
builder label), `maps-national-tiles` and its policy/approval decoders unchanged.

1. **Generator:** profile `p14-t018` = P14-T005's mix, six shards, P14-T007's ACL clock and read-back pace; stage
   `build`; up to eight hours.
2. **Controller** (`p14_oracle.py`): procedure P14-T018; `build_policies()`, `build_approval()` (U1), `build_jobs()`,
   `builder_binary()` (cross-compiled linux/arm64 with the pinned Go toolchain of the shared checkout's `.tools`),
   `build_files()`, `build_preflight()` (B7), `capacity_facts()` (B9), `build_cleanup()` (B6), `build_calibration()`
   (B8, `--build-calibration`); evaluate() asserts every job ran and was removed and the builder guard held.
3. **VM side** (`build_drill.py`): starts each job on its offset, never retries, samples its cgroup every 5 s, records
   the builder's one result line (finite codes only), native memory peak, OOM kills and workspace peak, then removes the
   job's folder.
4. **Recorder** (`record.py`): gates 1–8 of Phase3_Build/validation.md from raw files.
5. **Tests and planted defects** (validation.md).
