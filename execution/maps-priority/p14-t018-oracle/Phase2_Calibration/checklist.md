# Phase 2 checklist

- [x] VM clear; U1 approved by the user in chat (18 Dec 2026, "Go ahead with all").
- [x] Old images retired (`stack.py prune`, 269, current and previous releases kept), Planetiler pin pulled: 61 GB (58%) free;
      the preflight passed (source admitted, engine image present).
- [x] Calibration 1 (18 Dec 2026, 2,679.8 s, workspace peak 11.6 GB, 49.4 GB lowest free): **rejected**,
      `MEMORY_MEASUREMENT_INVALID`, caps never read. No timeout may be fixed from it.
      - **F1 (production defect):** `nationaltiles/run.go` refused any `memory.peak` above the limit. That number counts
        file cache and may pass the limit; it read 4,294,971,392, one page over 4 GiB, with 0 OOM kills. The builder now
        judges memory by the kernel's OOM kills and allows 16 MiB of overshoot.
      - Tooling: `build_drill.py` searched for the builder by the drill's job name, but the container carries its own run
        id, so no cap was read; and `--build-calibration` exited 0 for a rejected build. Both fixed, each seen failing.
- [ ] Calibration run: exit 0, `built`, `activated` false; seconds, memory peak, workspace peak, lowest free recorded here.
- [ ] `candidate_timeout_s` fixed in build-plan.json by B8 and committed; Phase3_Build/validation.md unchanged.
- [ ] Cleanup: work folder 0, builder containers 0.
