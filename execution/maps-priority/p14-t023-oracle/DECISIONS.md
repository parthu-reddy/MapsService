# P14-T023 decisions (fixed before the B run)

- **T1. Candidate inputs.** A receipt is judged against the files on disk, never against hashes the submitter states.
  The receipt must bind every file in the required set (the served deploy files, the serving image pins, the workload
  and its generator). A required file it did not bind is `unbound_inputs` and refuses: absence proves nothing.
  `tests/` and `execution/` paths (recorder, decisions, tests) do not apply to what was measured and are ignored.
  Any other recorded path is compared (fail closed).
- **T2. Image pins cover code and migrations.** Go services, the web assets and database migrations ship in pinned
  images, so the pin files are the evidence for "code or DB plan changed".
- **T3. Same command, same harness files as they are now.** B runs P14-T005's procedure through the current runner.
  Harness changes since A are part of the reason A does not apply and are listed in the decision.
- **T4. One run.** The first B run is the run of record. It is not repeated to obtain a pass.
- **T5. Sign-in.** Load users sign in through the existing tooling, which uses `https://labouffe.in` for the Dev OTP
  lookup and identity, as in P14-T005. Nothing is run on the Food Delivery VM.
- **T6. Receipt status (added after run `20261219T113125Z`; no criterion changed).** The receipt says `blocked`, not
  `passed`, when the assertions in validation.md hold but B's own run fails. Accepting P14-T023 on a blocked B gate is
  the coordinator's decision (validation.md 5).
