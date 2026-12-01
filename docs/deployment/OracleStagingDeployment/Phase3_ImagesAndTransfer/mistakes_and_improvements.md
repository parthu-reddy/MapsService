# Phase 3 — mistakes and improvements (observed 1 December 2026)

- **One long, non-resumable stream on a home or mobile uplink.** The first push lost 15 minutes of upload to one
  broken pipe. The second push hit 6 more drops, all recovered by chunk retries, so a link like this needs a resumable
  transfer, not a faster one. Recorded as CP-079.
- **The transport's error was thrown away.** `ssh` stderr was piped and never read, and the `BrokenPipeError`
  escaped before the structured log and receipt were written, so the first failure's cause can only be inferred.
  Upload attempts now log a finite `error_kind` per chunk attempt, and every failure path goes through `RemoteError`.
- **No keepalive on either side.** The server kept the dead session's `docker load` waiting for more than 15 minutes.
  The client now sends keepalives. Server-side `ClientAliveInterval` was left unchanged, because it is an SSH daemon
  setting the user has not asked to change.
- **The plan said "move the build helpers" before checking who pins them.** Nine receipts pin
  `local_identity_stack.py`; importing it achieves the same single build path without rebinding them.
- **The plan's Java pin was stale.** `deploy/java-integration.json` still named ApiGateway `338ab26`, while the latest
  passing stack ran `fa19d80`. It was read from the harness and fixed in place.
- **What worked:** input-hash reuse (the second build built nothing), the server-side whole-digest check before load,
  and testing the guards by actually deleting an image on the server.
