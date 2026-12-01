# Phase 4 — Configuration, secrets and certificates

**Goal:** generate each secret once, keep it out of Git, place it on the server with the exact owner and mode each
service needs, and reuse it on every redeploy.

## Design (as built on 1 December 2026)

1. **Generate once.** `stack.py configure` creates `.tools/deploy/oracle-staging/private/` (0700, gitignored), holding:
   - `state.json`: seven 256-bit secrets, generated once;
   - `relay-aes-key` and `security-journal-key`;
   - the certificates.

   An existing `state.json` is always reused, and only `stack.py rotate-certificates` replaces the CA and certificates.
   Database-bound passwords are deliberately not rotatable here: changing them needs a matching `ALTER ROLE`, which
   Phase 7 owns.
2. **Certificates.** `stack.certificates` uses the same CA subject model, SANs (`spiffe://maps.local/edge`,
   `spiffe://maps.local/gateway`, `DNS:edge`, `DNS:database`, `DNS:identity,localhost`), extensions, PKCS#12 stores and
   keytool trust store as `local_identity_stack.certificates`, with `certificate_days` (365) from the config.
   - *Changed from reusing the local helper:* it hard-codes 30 days for throwaway stacks, and receipts pin its bytes.
   - **The CA private key, CSRs and `state.json` never leave the Mac.**
3. **Exactly what is sent.** The private files are exactly the set `deploy/install-secrets.sh` places, plus the compose
   secret `database_password`; a unit test parses the script to hold this.
   - `database_password` is owned by uid 999, mode 0400. Postgres reads `POSTGRES_PASSWORD_FILE` after dropping to
     999, so a root-only file would be unreadable on Linux (Docker Desktop on the Mac hides this).
   - Proven on the server in a container: uid 999 reads it, uid 1000 is refused.
4. **Server layout follows compose.** `MAPS_RUNTIME_DIR=/opt/maps/runtime` (with `private/` 0700, `Caddyfile`,
   `compose.env` 0600, `web/`) and `MAPS_REPO_ROOT=/opt/maps/repo` (`deploy/install-secrets.sh`, both compose files,
   `Deployment/identity-service.yml` taken from the pinned Deployment commit). Phase 2's layout was corrected to match:
   it had created `/opt/maps/private`, which compose never reads.
5. **`compose.env`** gives every variable compose requires a non-empty value and names nothing compose doesn't read.
   In tunnel mode, the proxy binds to `127.0.0.1:9443` (HTTPS) and `127.0.0.1:8081` (HTTP), the identity port to
   `127.0.0.1:8446`, and the origin is `https://localhost:9443` (9443, not 8443: an old local stack holds 8443 on the Mac; `tunnel_port` in `config/deploy/oracle-staging.json`). The map-data images stay `unused` until Phase 6.
   HTTPS mode refuses to render until H5 supplies a hostname.
6. **Web app.** Built here with `MAPS_PUBLIC_BASE=/` (the local stack's `web()`), and rebuilt only when the committed
   `apps/web` tree changes.
7. **Placement.** Every managed file goes in one tar with numeric owners and modes. Each managed tree (`repo/deploy`,
   `repo/Deployment`, `runtime/private`, `runtime/web`) is replaced whole, so stale files disappear, and `Caddyfile`
   and `compose.env` are replaced in place. Nothing is sent when the server listing (path, owner, mode, SHA-256)
   already matches.
8. **Certificate expiry:** `configure --check` fails any certificate with 30 or fewer days left (`certificate_renew_days`).

The relay database role and migrations need a running database, so they run in Phase 5's `up`.
