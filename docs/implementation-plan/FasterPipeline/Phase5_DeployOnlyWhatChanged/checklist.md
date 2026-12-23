# Phase 5 checklist

Pitfalls to read first: CP-045, CP-066, CP-100, CP-101, CP-111.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P5.1 · Opus** (after P1.3): Design the per-service fingerprint: what each service mounts and reads, how secrets installed by `secrets-init` reach it, and which
      services must follow another's restart. Write the failure cases the tests must cover.
- [x] **P5.2 · Sonnet** (after P1.5): Share one SSH connection per deploy in `scripts/deploy/remote.py`, with tests for a dropped connection, a stale socket and private
      permissions.
      Built 23 December and tried against a local `sshd`; first real deploy the same day, over one connection opened in 0.5 s and closed cleanly.
      It saved no visible time: 280 s against 282 s, though the deploys differ (the first `secrets` part took 72 s against 35 s, cause unknown). Accepted risks: a silently frozen connection can delay the next
      call by about a minute (keepalives), and if the master dies in the instant between sending a command and confirming it, OpenSSH may connect directly and send it again.
      The second was read from OpenSSH's design and never seen.
- [ ] **P5.3 · Sonnet** (after P5.2): Make one secrets pass per deploy and run the CA key search beside the image pull, in `scripts/deploy/stack.py`. Time its three parts
      separately.
- [ ] **P5.4 · Sonnet** (after P5.3): Run the public and map checks a few at a time over reused connections. The result names and rules stay identical.
- [ ] **P5.5 · Opus** (after P5.1, P5.4): Replace the global fingerprint in `scripts/deploy/stack.py` with the per-service one, and delete the old one.
- [ ] **P5.6 · Sonnet** (after P5.5): Rewrite the rollout tests in `tests/deploy/test_stack_rollout.py` and `tests/deploy/test_operate.py`: one case per mounted source, each
      naming exactly which services restart. Add the phase 5 checks and planted defects.
- [ ] **P5.7 · Opus** (after P5.6): Review. Follow one app-only deploy, one Caddyfile change, one no-change deploy and one rollback on the server, outside any measurement.
      Commit and record lessons.
