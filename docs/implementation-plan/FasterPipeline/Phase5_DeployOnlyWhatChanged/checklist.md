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
- [x] **P5.3 · Sonnet** (after P5.2): Make one secrets pass per deploy and run the CA key search beside the image pull, in `scripts/deploy/stack.py`. Time its three parts
      separately.
      On staging: Vault 7 s, certificates 0.2 s, search 0.6 s beside the pull, against 56 to 101 s for the two passes before. The old search hashed 132,912 small files: 26 s when the
      server had to read them from disk and 3.8 s when they were in memory, which is why `secrets` varied between 29 and 72 s.
- [x] **P5.4 · Sonnet** (after P5.3): Run the public and map checks a few at a time over reused connections. The result names and rules stay identical.
      On staging: 18 to 32 s together, against 117 s. All 74 checks of the baseline deploy are in every receipt.
- [x] **P5.5 · Opus** (after P5.1, P5.4): Replace the global fingerprint in `scripts/deploy/stack.py` with the per-service one, and delete the old one.
      `scripts/deploy/service_inputs.py`. On staging a Caddyfile change restarted the proxy alone, and an unchanged deploy nothing.
- [x] **P5.6 · Sonnet** (after P5.5): Rewrite the rollout tests in `tests/deploy/test_stack_rollout.py` and `tests/deploy/test_operate.py`: one case per mounted source, each
      naming exactly which services restart. Add the phase 5 checks and planted defects.
      The table is `SOURCES` in `tests/deploy/test_service_inputs.py`; the real rollout script runs there against a fake `docker`. 58 defects planted (`pipeline5*.json`), all caught,
      and all 221 older ones that touch the changed files.
- [x] **P5.7 · Opus** (after P5.6): Review. Follow one app-only deploy, one Caddyfile change, one no-change deploy and one rollback on the server, outside any measurement.
      Commit and record lessons.
      Done on staging on 23 December: first deploy, no change, Caddyfile, rollback of `public` and the return, and the app-only deploy of phase 4's ship (`d95e89825`). All passed in the end, with
      `stack.py status` and `stack.py images` clean after each. Two attempts failed first: `033703Z` (this Mac lost its network) and `034253Z` (the first rollback, a real fault, fixed: CP-137). `pipeline_checks.py phase5` passes all six checks on the receipts `20261223T034111Z`, `034233Z`, `034718Z`, `034843Z`
      and `041407Z` (all `-deploy.json`). App-only took 83 s of the 150 s allowed, no change 42 s of 60 s.
