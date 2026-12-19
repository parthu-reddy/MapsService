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
- [x] Calibration 2 (run 20261218T152720Z): exit 0, `built`, `activated` false; 2,760.9 s; caps read as `100000 100000` and
      4,294,967,296 in all samples; memory peak 4,294,971,392 (the same one page over as calibration 1), 0 OOM kills;
      workspace peak 11,587,535,772 bytes; lowest free 49,443,995,648 bytes; archive 3,346,931,712 bytes.
- [x] `candidate_timeout_s` = 2,760.9 × 1.5 rounded up to a minute = 4,200 (B8); the run of record is
      600 + 4,200 + 120 + 1,200 + 300 = 6,420 s.
- [x] Cleanup: work folder 0, builder containers 0.
- [x] Calibration 3 (run 20261218T191211Z, B11): candidate `built` in 2,731.5 s on the boot volume (2,760.9 s on the data
      volume), caps `100000 100000`, weight 1, 4 GiB in all samples, 0 OOM kills, lowest free 27,813,158,912 bytes; disk
      variant JOB_DISK_QUOTA in 82.7 s. The controller exited 1: the memory variant ended on its deadline, not an OOM.
- [x] Memory variant explored alone (20261218T200835Z, 20261218T200931Z): B12.
- [x] `candidate_timeout_s` = 2,731.5 × 1.5 rounded up to a minute = 4,140; the run of record is 6,360 s.
