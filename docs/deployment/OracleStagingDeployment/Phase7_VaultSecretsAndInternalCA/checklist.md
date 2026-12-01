# Phase 7 checklist

- [ ] List every secret the two compose files and `install-secrets.sh` consume, by parsing them (not by hand), and
      map each one to a Vault secret name or to "generated on the VM".
- [ ] `vault_secrets.sh` and `internal_ca.sh`, with tests run in a scratch directory with the OCI CLI faked: a missing
      secret fails closed, modes are 0600/0400, and a rerun changes nothing.
- [ ] H7a provided (Vault, dynamic group, policy, OCI CLI on the VM).
- [ ] First run on the VM; `up` recreates services once (the `applied-generation` change); verify green.
- [ ] Delete the Mac-side secrets and generation code; `make deploy-test` green; `validate_plan.py` green.
