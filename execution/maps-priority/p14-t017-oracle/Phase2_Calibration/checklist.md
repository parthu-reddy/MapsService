# Phase 2 checklist

- [x] K10 answered by the user (18 Dec 2026): no private burst.
- [ ] VM free (no other run on it).
- [x] Calibration 1: `--seconds 600`, run 20261218T115111Z (evidence/P14/P14-T017/generator-runs/). Controller errors none;
      guard never tripped; cleanup 0. Failed assertions: `cache_dropped_before_every_burst` (drill 0's drop of 18 GB of
      cache finished after its burst), `database_readings_complete` (108/111/115 readings, under 120: one reading takes
      over 1 s; 2 reading errors). Databases never near their limits (≤ 11 connections of 100 and 40).
- [x] **Serving finding F1 (production defect):** from the first drop on, 31–61% of rated tiles were shed `503 TILE_BUSY`
      for the rest of the run (35,130 TILE_BUSY + 741 PROXY_TILE_BUSY); tile p50 rose from 9 ms to 315–530 ms; host
      iowait 10–28%. Page cache refilled only to ~2.09 GB (18 GB before). Cause, read on the VM: Martin's cgroup
      `memory.max` is 268,435,456 (compose `mem_limit: 256m`) and was full (file 186 MB). The national basemap is
      3,347,722,240 bytes, and on cgroup v2 Martin's reads are charged to Martin. Before the drop the basemap was cached
      by pages charged outside Martin. After any cache loss (reboot, memory pressure) it cannot be cached again, and
      rated tile traffic is shed with no recovery, while the host had 20.9 GB available.
- [x] Tooling finding: the generator ran 340–500 ms late at each burst instant (80 rated offers unsent, CPU 0.3 per shard).
- [x] Recorder finding: gate 6 accepted named refusals in the steady windows, so a run that never recovered could have
      passed. It now needs rated offers answered 200 outside the impact windows; calibration 1 fails it (dry run, 18 Dec).
- [x] Fixes written (K11): Martin 4096m with a deploy check, drop lead 15 s, one open `psql` session per database, 1 CPU
      per shard. Mutations 8/8 killed (20261218T123124Z).
- [x] Deployed to staging (759053cbf): Martin's `memory.max` reads 4,294,967,296 on the VM.
- [x] Calibration 2: `--seconds 600`, run 20261218T151213Z. **F1 is fixed:** after each cache loss the rated tiles were all
      answered again within about 30 s (p95 66-86 ms), where calibration 1 refused a third until the end. Burst answers all
      correct or shed by name; databases peaked at 11 connections; 138-140 readings per drill, no error; no offer unsent.
      Failed on the measurement (K12), and on latency before the first drill (tile p95 117 ms against 100), where about
      half of the slow seconds fell on a run of the slow sampler or the guard.
- [x] Calibration 3 with K12 (run 20261218T161424Z): every controller assertion true, cleanup 0, eight of nine gates pass.
      Drops 0 ms late, page cache left 19%, 42% and 40%; before the first drill tile p95 50-71 ms and every target met;
      no rated request unanswered in a steady window. Gate 6 missed two latencies in 25 s windows, which only this scaled
      run has (`search_poi` 522 ms of 400 with 33 samples; tiles 119 ms of 100). The run of record judges 265 s windows;
      no limit was changed.
- [x] `python3 execution/maps-priority/p14-t017-oracle/record.py <RUN> --check --scaled` judged every gate (all three runs).
