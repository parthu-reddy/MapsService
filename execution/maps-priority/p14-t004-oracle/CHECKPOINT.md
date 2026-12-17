# P14-T004 checkpoint

16 December 2026: done; recorded as **failed on staging**. Smoke of record `20261216T035907Z`; the receipt is
`evidence/P14/P14-T004/manifest.json`, and the ledger row is `failed_on_staging` at 485/507. Per E12 the smoke is not
retried until it passes. A future pass needs the service to carry 500/s on this host or a host change. That is a new
procedure decision (generator off the VM, or a larger VM), not a rerun.

16 December 2026, later: the user chose this Mac as the generator host (E15). The measured Mac-to-VM path carries
at most about 27 Mbps against the mix's ~448 Mbps, so H28-LOAD was not requested and nothing was rerun. The run of record
stays failed. The next step needs the user's choice of a host with a fast path (a same-region OCI VM).

16 December 2026, later still: the user has no OCI VM for a separate generator ("I don't have 'OCI VM' for now", E16).
P14-T004 waits on H28-GEN in OG28 HumanResponsibility. No load run is started; the VM is reserved for the P14-T007 soak.

17 December 2026 — the food-VM rerun (E17) is in progress; the next session continues here.
- Done:
  - the user allowed SSH to the Food Delivery VM for this one rerun ("Yes, allow it", 17 Dec);
  - read-only check of that VM: 4 cores, load about 3.0, node and Docker present; Maps port 22 reachable, 443 closed;
  - the path from the food VM to the Maps VM was measured at 1.2-2.6 Gbps against a need of ~0.45 Gbps (E17).
- Not started:
  - the remote-generator placement in p14_oracle.py and oracle_load.py, with tests and planted defects;
  - the H28-LOAD-style OCI rule request for the food VM's /32;
  - the run window;
  - the recording.
- Blocker for the code: the P14-T007 soak session (failed, stopped since 16 Dec 08:46 UTC) left about 400 uncommitted
  lines in oracle_load.py, p14_oracle.py, mixed-public-load.mjs, p14-load.test.mjs and test_p14_oracle.py. Do not
  edit over them or commit them. Either that work is committed first, or the placement is built in a separate worktree
  from HEAD and merged after it.
- Before stopping any Food Delivery container, ask the user again in chat (memory: ask at each use of that VM). Stop
  only the 22 listed in the 16 Dec request (`docker stop`, never rm or down), start exactly that set again, wait for
  healthy, and check labouffe.in.
