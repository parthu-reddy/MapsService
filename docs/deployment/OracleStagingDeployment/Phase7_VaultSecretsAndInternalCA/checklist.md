# Phase 7 checklist

- [x] Secret mapping derived from the two compose files and `install-secrets.sh`: Vault `maps-store-password`,
      `maps-database-password`, `maps-relay-password`, `maps-identity-db-password`, `maps-hmac-secret`,
      `maps-auction-secret`, `maps-client-key-secret`, `maps-relay-aes-key`, and `maps-security-journal-key`.
      `relay-dsn` and `secrets.env` are derived on the VM. The internal CA, leaf keys/certificates, identity signing
      keypair and trust stores are generated on the VM. `origin.{crt,key}` are the separate H8a Cloudflare inputs.
- [x] `vault_secrets.sh` and `internal_ca.sh`, with tests run in a scratch directory with the OCI CLI faked: a failed
      bundle read leaves the previous files untouched, modes are 0600/0400, and reruns change nothing.
- [x] H7a provided (Standard Vault, software AES-256 key, dynamic group, tenancy policy, OCI CLI 3.97.1 on the VM);
      identifiers and the user's successful instance-principal listing are recorded in HumanResponsibility.
- [x] First runs on the VM created all nine Vault secrets and the VM-local CA. OCI CLI 3.97.1 required `--key-id`
      and `oci secrets secret-bundle get`; creation uses a bounded re-query because the create response and immediate
      listing did not reliably return the new ID. `host_setup.py` installs `default-jre-headless` and checks `keytool`.
      Persistent `identity_local` and relay role passwords are reconciled before applications start, and the relay key is
      normalized to Base64URL without changing its 32 bytes. Final rollout run `c65490db7afce413`: 11/11 checks green
      (`evidence/deploy/oracle-staging/stack/20261202T060909Z-up.json`).
- [x] Mac-side generation code and `.tools/deploy/oracle-staging/private` deleted after the green rollout;
      `stack.py secrets --check` run `bb80dc8db261a361` returned `secrets_ok`. `make deploy-test` (58 tests) and
      `validate_plan.py` green.
