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

An approved exact list can further restrict filesystem cleanup. This argument
expects a proposal containing the exact absolute workspace `root` and
`items[].relative_path`; the audit receipt itself is a different format. Build the
proposal from reviewed `filesystem` entries whose action is `proposed`, retaining
the source audit path and SHA-256 alongside it. For example, the proposal shape is:

```json
{"root":"/absolute/path/to/MapsService.nosync","items":[{"relative_path":".tools/go-cache"}]}
```

```sh
python3 scripts/maintenance/cleanup.py --apply --docker \
  --approved-report <reviewed-exact-path-proposal.json>
```

The cleanup runner still rechecks idle processes, ownership, canonical references,
mounts and its fixed allowlist before removal. A format failure occurs before
mutation and must remain a separate failed receipt.

Every attempt retains exact commands, removed/skipped paths, sizes, failures and
before/after free-space observations under `evidence/maintenance/cleanup-runs/`.
Free-space changes can include concurrent writes and APFS shared extents; they
are observations rather than guaranteed physical savings. Do not delete those
receipts, original failures, graph bundles or runtime binaries as generic cache.

Safety regression: `python3 -m unittest discover -s tests/maintenance -v`.

## Verified duplicate-build storage reclamation — 24 October 2026

The user explicitly requested deletion of unwanted data to recover disk space.
For the identified generated binaries, `reclaim_builds.py` removes redundant
physical storage using independent APFS copy-on-write clones. Required file paths
and byte hashes remain valid. This is an additional narrowly scoped method;
the older cache/Docker cleanup allowlist remains unchanged.

```sh
python3 scripts/maintenance/reclaim_builds.py --audit <verified-duplicate-audit.json>
python3 scripts/maintenance/reclaim_builds.py --audit <verified-duplicate-audit.json> --apply --max-files 20
python3 scripts/maintenance/reclaim_builds.py --audit <remaining-candidates.json> --apply
```

It accepts only old generated executable paths in `.tools/mapexperience/`,
`.tools/directions-browser/` and the hygiene runner's native image context.
Pinned tools, evidence, uploads, credentials, other directories and recent builds
are excluded. Active builds, open files, mounts and checkpoint resources are
checked. Known external computer-use tool providers are not project builds;
project Node jobs remain protected. Symlinks, hard links and non-benign file flags
are refused; macOS UF_TRACKED is preserved.

Every replacement rechecks SHA-256 and stable source/target identities, verifies
mode/owner/group/ACL/xattrs and modification time, creates a distinct clone and
atomically swaps it with the original. The redundant original is unlinked only
after post-swap verification. A failure rolls back using the retained original.
Hard links are not used; later writes to one path stay isolated. The native
maintenance tests cover corruption, races, rollback, metadata and write isolation.

The current pilot/full receipts are
`evidence/maintenance/build-reclaim-runs/20261024T160735.053631Z/report.json` and
`evidence/maintenance/build-reclaim-runs/20261024T160842.948973Z/report.json`.
They reclaim 1,436 duplicate copies, with 17,969,721,344 observed additional free
bytes (about 18 GB). The independent preservation audit under
`evidence/maintenance/build-reclaim-development/20261024T160310.040899Z/`
rehashes all 1,505 audited paths and verifies originals/uploads, unchanged
canonical manifest bytes and active resources. Logical duplicate bytes and
physical free-space observations remain separate. Standard `du` can still count
shared APFS extents more than once; use filesystem free space for actual recovery.
No broader scratch-directory or evidence deletion is authorized by this command.
