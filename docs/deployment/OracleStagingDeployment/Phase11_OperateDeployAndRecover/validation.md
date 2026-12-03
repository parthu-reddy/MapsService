# Phase 11 validation

```bash
python3 -m unittest discover -s tests/deploy -v
python3 scripts/deploy/stack.py deploy --expect-noop
```
Exits 1 unless every changing stage (`configure`, `pull`, `up`) reports `reused`, every check passes, 0 images are
pulled (new image IDs) and 0 containers are recreated (compared by container ID before and after).

```bash
python3 scripts/deploy/stack.py backup
python3 scripts/deploy/stack.py restore-check latest
```
`restore-check` exits 0 only if the restored scratch database has the same schema version and per-table row counts as
the live one, the backup SHA-256 files verify, and the scratch container and volume are gone afterwards
(`docker ps -a`/`docker volume ls` filtered by its project label are empty).

```bash
python3 scripts/deploy/stack.py reboot-check
```
Exit 0 only if `host_setup.py --check`, `stack.py status --check` and `stack.py verify` all pass after the reboot.

Until H11a exists, the same restore path is drilled from a dump that stays on the VM:
```bash
python3 scripts/deploy/stack.py backup --local
python3 scripts/deploy/stack.py restore-check latest --local
```

Guard proof: change one byte of a copied backup; `restore-check` must fail on the checksum before restoring.
Unit guards: `tests/deploy/mutations/phase11.json` (`python3 scripts/testing/mutate.py`).

```bash
python3 scripts/deploy/stack.py images --check
python3 scripts/deploy/stack.py reconcile
```
`images --check` fails, naming the service, when any running container's digest differs from its pin. `reconcile`
exits 1 on any undeclared or missing service or image drift, and changes nothing without `--apply`.

Guard proof (deploy gates): add a `0.0.0.0:5432` publish to a scratch compose copy; the deploy must refuse before
contacting the VM (`test_operate.Gates`).
