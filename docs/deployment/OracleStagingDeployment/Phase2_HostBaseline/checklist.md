# Phase 2 checklist

- [x] `config/deploy/oracle-staging.json`: Docker apt key fingerprint, exact package versions (newest version-sorted
      jammy/arm64 on 2026-12-01: docker-ce 5:29.10.1, compose 5.8.1, containerd.io 2.4.2-4), swap 4 GiB, log limits,
      access_mode `tunnel`.
- [x] `scripts/deploy/host_setup.py` steps 1–7 with `--check` and `--reboot-check`, all through `remote.run` (now with
      `root=True` for non-interactive sudo).
- [x] Unit tests `tests/deploy/test_host_deploy.py`: 13 tests, OK. Mutation seen red: forcing `forward_reject_absent`
      to true failed `test_each_defect_fails_its_named_check`; reverted, green.
- [x] First converge (`20261201T064453Z-converge.json`): 13/16 passed. The `rules_persisted` failure was in the check
      (shell `$(…)` stripped the final newline). `input_ports` and `forward_reject_absent` were real: the reload appended
      because of `IPTABLES_RESTORE_NOFLUSH=yes`. Fixed in the script; the first-failure receipt is kept.
- [x] Second converge (`20261201T064553Z`): `changed: [firewall, docker_restart_after_firewall]`, 16/16.
- [x] Third converge (`20261201T064606Z`): `changed: []`, exit 0 (idempotent).
- [x] Reboot (`20261201T064705Z-reboot-check.json`): boot id `d3d4e261…` → `4f043961…`, 16/16.
- [x] Live mutation: appended `-A FORWARD -j REJECT`; `--check` (`20261201T064718Z-check.json`) failed only
      `forward_reject_absent`; converge repaired it; `--check` exit 0.
