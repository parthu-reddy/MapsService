# Reusable MapsService cleanup

The user authorized disposable cache cleanup and old MapsService Docker fixture
cleanup on 23 October 2026. Run this after a work item or phase when disk space
needs attention, once builds and fixture runners have finished. This is an
on-demand command, with no background schedule.

```sh
python3 scripts/maintenance/cleanup.py --docker
python3 scripts/maintenance/cleanup.py --apply --docker
```

The default is a proposal. Apply removes only the three project-local Go/npm/pip
caches and schema-test `node_modules` installations with retained package files
and lockfiles. It refuses symlinks, paths referenced by canonical proofs, active
builds and mounted paths. Cache misses rebuild or download dependencies; pinned
toolchains, module installations and browser binaries remain.

Docker removal requires a `maps-` name, an explicit MapsService disposable run
label, at least 24 hours of age, absence from recorded active resources and no
current use. It removes stopped disposable containers and unused disposable
networks/volumes without force. It preserves pinned images, shared build caches,
unknown volumes, other projects, original data, uploads and all retained evidence.
No global prune is used. Missing process/Docker access fails closed.

An approved exact list can further restrict filesystem cleanup:

```sh
python3 scripts/maintenance/cleanup.py --apply --docker \
  --approved-report evidence/maintenance/cleanup-audit/20261023T014104.099030Z/report.json
```

Every attempt retains exact commands, removed/skipped paths, sizes, failures and
before/after free-space observations under `evidence/maintenance/cleanup-runs/`.
Free-space changes can include concurrent writes and APFS shared extents; they
are observations rather than guaranteed physical savings. Do not delete those
receipts, original failures, graph bundles or runtime binaries as generic cache.

Safety regression: `python3 -m unittest discover -s tests/maintenance -v`.
