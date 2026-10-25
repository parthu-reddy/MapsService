# Native ARM64 PostGIS for local development

The local ARM64 fixture default uses `mapsservice/postgis:18.6-3.6.4-arm64`
with an immutable digest in `config/toolchain/stack-images.json`. Compose and
permission/control/delivery/recovery runners select `linux/arm64`. The original
AMD64 candidate remains in the separate technology/production compatibility
matrix. This local change does not approve production or migrate existing data.

The image was assembled from the immutable official PostgreSQL 18.6 Trixie base,
PostGIS package `3.6.4+dfsg-2.pgdg13+1`, and the exact init/update scripts extracted
from the original pinned upstream PostGIS image. Its build and comparison live in
`evidence/P02/postgis-arm64-comparison/20261024T021016.339451Z/`. Both architectures
passed the same tiny metadata/restart/SQL comparison; that does not establish the
cause of earlier statement timeouts or a general performance ratio.

## Verify and restore the tested image

```sh
python3 scripts/dev/native_postgis.py --check-archive
python3 scripts/dev/native_postgis.py --restore
```

The second command checks the complete archive SHA-256 before loading it, then
checks the immutable image ID and ARM64 architecture. Both commands require the
configured local Unix Docker daemon and retain safe stage/command logs under
`evidence/P02/postgis-native-status/`. They never stop a container, touch a volume,
or pull a mutable image tag. The exact archive path/hash and official base/package
provenance are in `config/toolchain/postgis-native-arm64.json`.

The archive is a retained local build artifact under `.tools/P02/postgis-native/`;
keep it with the workspace backup. A different machine needs that exact archive,
or a separately rebuilt and verified image with its new digest admitted explicitly.
The local image name is not a published Docker Hub repository. Restoring the
archive reproduces the tested bits; rebuilding from package repositories is not
claimed to produce an identical image digest.

## Compatibility checks and Docker's badge

```sh
python3 scripts/technology/verify_native_postgis.py
python3 scripts/technology/verify_native_postgis.py --resume REPORT.json
python3 scripts/technology/run_postgis_probe.py --local-native
```

The serial composition uses existing tiny database, authority, metadata, saved-path,
road/area authoring, lifecycle and packaging suites. Resume requires exact current
input/artifact/binary hashes. It preserves first failures, original time/resource
bounds and separate native versus browser outcomes. Its report controls validation
status; changing the default alone does not establish a pass.

Docker continues to display the AMD64 badge on the retained `postgis/postgis`
image. The badge describes that image's architecture and does not disappear when
another image becomes the default. New ordinary local fixtures use the native
`mapsservice/postgis` entry. Explicit AMD64 technology comparison probes still use
the old image deliberately. Do not delete a pinned image to hide the badge, stop
another job's container, or recreate a persistent volume as an architecture fix.
