# Phase 2 — mistakes and improvements (observed 1 December 2026)

- **`netfilter-persistent reload` appended instead of replacing** (Oracle sets `IPTABLES_RESTORE_NOFLUSH=yes`). INPUT
  doubled and the FORWARD REJECT stayed. Found by the exact-equality checks on the first converge, not assumed. Fixed by
  a flushing `iptables-restore` plus a Docker restart, and by converging on live drift as well as file drift. Recorded
  as CP-078.
- **One check had a defect of its own:** reading `rules.v4` through `$(cat …)` dropped the final newline, so
  `rules_persisted` failed on a correct file. The probe now sends `base64 -w0 FILE`. This was classified as a check
  defect before anything on the host was changed (CP-009).
- **A plain text sort picked the wrong "newest" Docker version** (29.9.3 sorted after 29.10.1). The config was written
  from a numeric version sort, and `versions_read_from` records how.
- **The plan's firewall design was wrong in one detail:** it said INPUT would open 80/443 in https mode. With the
  userland proxy off, published ports pass through FORWARD (DOCKER-USER), so INPUT stays SSH-only. The plan and tests
  were corrected (a test asserts INPUT never opens 443).
- **The zsh shell has no `PIPESTATUS`;** one exit code printed blank. Capture exit codes without a pipe.
- **What worked:** the guards were seen failing both in unit tests (a forced-true mutant) and on the live host (an
  injected FORWARD REJECT), and the idempotence and reboot proofs ran before the phase was called done.
