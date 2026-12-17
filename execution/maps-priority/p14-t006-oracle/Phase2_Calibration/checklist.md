# Phase 2 checklist

- [ ] Preflight: the P14-T007 session says the VM is clear; no `maps.p14-oracle` containers; the stack is healthy; disk
  and memory headroom recorded.
- [ ] Bounded run (`--seconds 264`) finished; run id recorded here.
- [ ] validation.md items 1–5 hold (read programmatically from the run's files).
- [ ] Measurements recorded: 2.5x dispatch lag and `unsent_generator_late`, host busy per step, guard minimums,
  evidence size and fetch time.
- [ ] Any tooling fix is committed and its affected tests are rerun before the next bounded run (at most three).
