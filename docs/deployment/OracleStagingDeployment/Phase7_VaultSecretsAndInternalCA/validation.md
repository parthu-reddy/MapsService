# Phase 7 validation

```bash
python3 scripts/deploy/stack.py secrets --check
```
Exit 1 unless, on the VM:
- every secret in the mapping exists, is non-empty and has the expected owner and mode;
- the CA key is 0400 root and appears nowhere else (`find / -xdev` for its SHA-256, excluding `/proc`);
- no file on the Mac under `.tools/deploy/` holds a private key (PEM header scan), once the deletion step is done.

Guard proof: rename one Vault secret in the fake OCI fixture, so `vault_secrets.sh` must exit non-zero and leave the
previous files untouched.
