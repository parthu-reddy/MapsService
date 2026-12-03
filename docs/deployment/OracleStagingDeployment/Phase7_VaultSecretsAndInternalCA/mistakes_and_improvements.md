# Phase 7 mistakes and improvements

Recorded after the Vault, CA, rollout, and Mac-secret deletion checks completed.

- The first Vault implementation assumed the create response returned an ID and that an immediate name listing would
  find it. OCI CLI 3.97.1 returned neither reliably. Creation now re-queries by name with `--all`, ten bounded attempts,
  and one-second sleeps. The installed CLI also requires `--key-id` and uses `oci secrets secret-bundle get`, not the
  older `oci vault secret get-secret-bundle` spelling.
- The VM lacked `keytool`, so Vault files existed but `internal_ca.sh` exited 127. `host_setup.py` now converges
  `default-jre-headless` and reports a named `keytool` assertion. Stage-specific diagnostics classified the failure
  without printing generated values.
- Existing database volumes retained their old role passwords. The rollout now updates `identity_local` before
  IdentityService starts and retains the idempotent relay-role reconciliation. Passwords travel over stdin, not argv.
- Relay TLS authentication passed while edge still exited: its key was padded standard Base64, but the Go contract
  requires unpadded Base64URL. The VM script now converts the encoding without changing the underlying 32 bytes; the
  fixture decodes and checks those bytes and proves reruns are stable.
- HTTPS refactoring left an unused undefined `state` argument in `up`. Focused rollout coverage exposed it; the
  parameter was removed and every caller updated.

Verification: consecutive `secrets_ok` runs, relay TLS status 0, final compose run `c65490db7afce413` with 11/11
checks, final secrets check `bb80dc8db261a361`, and 58 deployment tests plus plan validation. First-failure receipts
remain under `evidence/deploy/oracle-staging/stack/`.
