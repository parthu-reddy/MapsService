# Phase 6 validation

Written before implementation (1 December 2026). Each check is a script or unit test; no step relies on reading output
by eye.

```bash
make deploy-test                         # unit tests below, plus validate_plan.py
python3 scripts/deploy/pins.py --check   # exit 1 lists every bad or missing pin
python3 scripts/deploy/stack.py images --check
```

Unit tests (`tests/deploy/test_registry.py`):
- **Workflow structure.** The workflow is parsed by a YAML loader (Ruby's Psych through a subprocess; PyYAML is not
  installed). It must hold:
  - the only trigger is `workflow_dispatch`;
  - every `uses:` is pinned to a 40-hex commit SHA;
  - every pushed tag starts with `hyd.ocir.io/axboggo7hxqm/maps/`, and the texts `food-delivery/`, `axekmbadoczl`,
    `env_deployments` and `retention.py` appear nowhere;
  - every image in the table above has a build or mirror job;
  - checkout of a Java repository uses the exact commit from `deploy/java-integration.json`.
- **Registry.** `pins.registry()` accepts exactly `hyd.ocir.io/axboggo7hxqm/maps`; the labouffe tenancy is refused even
  under `maps/`.
- **Pins.** `pins.py` refuses a missing digest, a digest that is not `sha256:` and 64 hex, an empty or `latest` tag,
  an unknown image name and a repository outside `maps/`. Every compose image variable outside `map-data` has exactly
  one pin, and the reference is rendered as `registry/maps/<name>:<tag>@<digest>`.
- **PostGIS inputs.** `deploy/postgis/initdb-postgis.sh` and `update-postgis.sh` have SHA-256 `4d49631c…a4fe8a2` and
  `82856e18…b7d1c1c4`, the bytes recorded in `evidence/P02/postgis-arm64-comparison/.../upstream/`. The Dockerfile
  pins the base digest and package version from `config/toolchain/postgis-native-arm64.json`.
- **Images check.** `images --check` logic, given recorded `docker inspect` output, passes on equal digests and names
  the service on a mismatch or a non-arm64 platform.

On the server, after the first dispatched publish (needs H6a):
- `pins.py --check` exits 0, `stack.py up` pulls by digest, `images --check` exits 0, and `stack.py verify` passes
  13/13 as in Phase 5.

Guard proofs, each watched failing and then reverted:
- in a scratch copy of the workflow, change one tag to `food-delivery/` → the structure test fails;
- set the workflow registry, or `config/deploy/oracle-staging.json`'s `registry`, to `hyd.ocir.io/axekmbadoczl/maps` →
  the structure test and `pins.py --check` fail;
- remove one `_DIGEST` line from a scratch pin → `pins.py --check` fails;
- feed `images --check` a recorded inspect whose digest differs → it fails, naming the service.
