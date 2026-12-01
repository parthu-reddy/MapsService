# Phase 5 — mistakes and improvements (tunnel mode, observed 1 December 2026)

- **The rollout script stopped after its first `docker compose exec`** because the script came through `bash -s` and
  `exec` read the rest of it from stdin. Exit 0, nothing applied. `remote.wrapper` now runs a temporary file with
  stdin from `/dev/null`, and a regression test reproduces the original failure (CP-081).
- **The planned tunnel port was already taken on the Mac** by an old local stack. Verify talked to it; only its pinned
  certificate check stopped a false result. The tunnel moved to 9443, and verify refuses a port that is already in
  use (CP-082). The docs written in Phases 1–4 named 8443 and were corrected.
- **Reconfiguration didn't reach the running edge.** Compose doesn't recreate a container when only a mounted file
  changes, so the edge kept the old origin and refused every sign-in with 403. The cause was found from the edge's own
  refusal log and a direct mTLS call to the edge, not by guessing. `up` now hashes the placed configuration and
  force-recreates on change; a second `up` was then shown to restart nothing (CP-080).
- **The guard proof found a gap in verify itself:** with the gateway stopped, verify crashed with a TLS traceback and
  left no receipt. An unreachable hop is now a failed check (status 0) with a receipt. The rerun failed exactly
  `session`, `sign_in` and `revoked_like_unknown` (exit 2). Both new rules were watched failing under mutation.
- **Not done in this phase:** HTTPS hostname mode (needs user decision H5), and the user's own browser sign-in is a
  user observation, not claimed here.
