# Phase 7 checklist

- [x] Secret mapping derived from the two compose files and `install-secrets.sh`: Vault `maps-store-password`,
      `maps-database-password`, `maps-relay-password`, `maps-identity-db-password`, `maps-hmac-secret`,
      `maps-auction-secret`, `maps-client-key-secret`, `maps-relay-aes-key`, and `maps-security-journal-key`.
      `relay-dsn` and `secrets.env` are derived on the VM. The internal CA, leaf keys/certificates, identity signing
      keypair and trust stores are generated on the VM. `origin.{crt,key}` are the separate H8a Cloudflare inputs.
- [x] `vault_secrets.sh` and `internal_ca.sh`, with tests run in a scratch directory with the OCI CLI faked: a failed
      bundle read leaves the previous files untouched, modes are 0600/0400, and reruns change nothing.
- [ ] H7a provided (Vault, dynamic group, policy, OCI CLI on the VM).
- [ ] First run on the VM; `up` recreates services once (the `applied-generation` change); verify green.
- [ ] Delete the Mac-side secrets and generation code; `make deploy-test` green; `validate_plan.py` green.
