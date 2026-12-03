# Phase 7 — Secrets from OCI Vault, internal CA on the VM

**Goal:** no production secret exists on a laptop. Following `Deployment/OracleDeployment/fetch_secrets_from_vault.sh`,
the VM reads its secrets from an OCI Vault **in the Maps account** using instance principals. It writes them to
mode-600 files under `/opt/maps/runtime/private`; no API key or `~/.oci/config` is on disk.

**Replaces:** Phase 4's Mac-side generation (`.tools/deploy/oracle-staging/private`, CA key included). Once this phase
passes, the agent deletes those Mac files and the code that generated and sent them (`secrets_state`, `certificates`
and the private part of `place`). The Phase 4 records stay as history.

## Design

1. **Values from Vault:** database passwords, relay password, gateway client-key secret, security-journal key, relay
   AES key, and key-store passwords. `scripts/deploy/vault_secrets.sh` runs on the VM. It is modelled on
   `fetch_secrets_from_vault.sh`: `secret-family` read policy, fail closed on any missing secret, `umask 077`, atomic
   rename.
2. **Internal mTLS CA** (gateway → edge, edge → database): generated **on the VM** once, by
   `scripts/deploy/internal_ca.sh`. The CA key stays in `/opt/maps/runtime/private/ca` (root-only, 0400) and never
   leaves the VM. The CA lives `certificate_ca_days` (3650) and is rotated, with every leaf reissued, once it has
   fewer than 365 + 30 days left, so it always outlives its leaves. Leaf certificates (365 days) and the PKCS#12
   stores are reissued from `stack.py up` when fewer than 30 days remain, when a leaf no longer verifies against the
   current CA, or when a store does not open with the current Vault store password. Every Vault password must be the
   64-hex form the VM generates (it is interpolated into SQL and DSNs); the relay AES key is normalised to 32 bytes
   of unpadded Base64URL from either alphabet.
3. **The cross-server identity certificates** (Phase 10) are issued by the trust the labouffe IdentityService
   deployment uses. They are not part of this CA.
4. `stack.py configure` sends only non-secret files: compose files, `compose.env` without secret values, the web
   build and the Caddyfile. Compose reads secrets from the Vault-written files.
