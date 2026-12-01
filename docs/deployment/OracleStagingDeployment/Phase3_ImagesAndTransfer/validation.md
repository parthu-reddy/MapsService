# Phase 3 validation

```bash
python3 -m unittest discover -s tests/deploy -v
python3 -m pytest -q tests/foundation/test_production_deploy.py
```

```bash
python3 scripts/deploy/stack.py push --check
```
Exit 0 only if:
- every image ID in `images.json` exists on the server (`docker image inspect --format {{.Id}}` is equal);
- every one reports `linux/arm64`;
- each Java image's recorded commit equals, or descends from, its pin in `deploy/java-integration.json` (`git merge-base --is-ancestor`), and that file names both ApiGateway and IdentityService;
- no ID in `images.json` came from a dirty working tree.

```bash
python3 scripts/deploy/stack.py push --expect-noop
```
Exits 1 if any image would be sent. Run it after a successful push to prove that rerunning does no repeat work.

Guard proof (done 1 December with the Redis image): remove one image on the server; `push --check` must fail naming
it; `push` then sends or pulls exactly that one image.

Resume proof: covered by unit tests (`ResumableUpload`: present chunks skipped, a dropped connection retried and the
chunk sent once, bounded give-up). The live push recovered from 6 real drops (receipt `20261201T074551Z-push.json`).
