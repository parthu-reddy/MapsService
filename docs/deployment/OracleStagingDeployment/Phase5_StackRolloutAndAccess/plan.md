# Phase 5 — Stack rollout and access

**Goal:** the user signs in and uses the Maps app from their own machine: first through an SSH tunnel, then (after H5)
on an HTTPS hostname.

## Design

1. `stack.py up` runs, on the server, `docker compose --project-name maps-staging --env-file /opt/maps/runtime/compose.env
   -f compose.production.json -f compose.local-identity.json up --detach --wait`. The compose files are copied from the
   current commit, and their hashes are recorded. The relay database bootstrap (`relay_database` in the local stack) runs
   from the same shared module.
2. **Tunnel mode** (historical: retired in Phase 8, where every check runs through the public hostname). The proxy binds to `127.0.0.1:9443` (9443, not 8443: an old local stack holds 8443 on the Mac; `tunnel_port` in `config/deploy/oracle-staging.json`). `stack.py tunnel` keeps `ssh -N -L 9443:127.0.0.1:9443` open
   (it fails fast if the local port is taken). The user opens `https://localhost:9443`; the proxy certificate comes from
   Caddy's internal CA, the same as the local stack.
3. **Sign-in.** IdentityService sends no SMS. `stack.py otp --phone <number>` reads the current code from the
   identity-cache Redis over SSH. That is the same operator path the local stack uses. The phone number is passed as an
   argument and never logged.
4. **HTTPS mode** (only after H5):
   - Set `access_mode=https` and the hostname, then rerun `host_setup.py` (opens 80/443 and limits `DOCKER-USER` to the
     allowed source CIDRs).
   - `configure` re-renders the origin, and the proxy binds to `0.0.0.0:80/443`.
   - First issue against the Let's Encrypt staging directory, prove the full chain, then remove the `acme_ca` line and
     issue the real certificate once (`REVERSE-PROXY.md` §Certificate renewal).
5. **Contract checks over the production chain (CP-077, CP-062).** `stack.py verify` reuses the existing client in
   `scripts/dev/local_identity_client.py`. It now takes its origin and OTP source as parameters
   (defaults keep the local stack's 8443 and docker lookup); `verify` passes the tunnel origin and `stack.py otp`. The checks are listed in validation.md.
