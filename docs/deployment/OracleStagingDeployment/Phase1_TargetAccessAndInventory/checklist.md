# Phase 1 checklist

- [x] H1 target access provided by the user (host, login user, key path); see HumanResponsibility.
- [x] Key file tightened from 0644 to 0600: SSH refused the key while it was world-readable.
- [x] Login user determined: `ubuntu` works; `opc` is refused by the image.
- [x] Target file written to `.tools/deploy/oracle-staging/target.json`, 0600, `git check-ignore` confirms ignored.
- [x] `scripts/deploy/remote.py` written (target/key guards, batch SSH, structured log).
- [x] `scripts/deploy/inventory.py` written; receipt `evidence/deploy/oracle-staging/inventory/20261201T054053Z.json`, exit 0.
- [x] Guards seen failing: a receipt edited to x86_64 and 1000 KiB fails `--check` with exit 2; a 0644 key gives
      `key_permissions_open`, exit 1.
- [x] `scripts/deploy/validate_plan.py` written, and seen failing on a planted key block and on the planted address.
- [x] Unit tests for `remote.py` guards and `inventory.py` parsing in `tests/deploy/test_host_deploy.py` (one suite with Phase 2).
