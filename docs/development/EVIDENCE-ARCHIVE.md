# Evidence storage and retrieval

The user requested external archival, removal of unwanted disposable data and
clear organization on3November2026. This preserves proof bytes and results;
no historical test is rerun or accepted again because its files were moved.

## Locations

- Active workspace: `/Users/parthureddy/Documents/MapsService.nosync`.
- Registered external volume: `/Volumes/Parthu`, HFS+, UUID
  `721A2766-2199-3234-8998-980CDEA21479`.
- Archive: `/Volumes/Parthu/MapsService-Archives/MapsService.nosync`.
- Local searchable catalogue: `.tools/evidence-archive/index.sqlite`.
- External catalogue: `index.sqlite` and append-only `catalogue.jsonl` in the
  archive. `ARCHIVE-IDENTITY.json` binds this project to this archive.

Inside the archive, `evidence/` retains the original phase/category/run/file
layout. `objects/` stores checksummed content once; named evidence files are
hard links to it, so the directory structure does not duplicate payload storage.
Small local reports, current canonical manifests, recent runs, active runtime
inputs and selected prerequisite runs remain on the SSD. Original source uploads
and active .tools datasets/builds remain local.

The subsequent user-authorised cold-build transfer also archives old generated
payloads under selected `.tools/` run folders. Current canonical proof references,
actual Docker mounts, open files, serving-config references and the latest owner
generation are protected. Toolchains, working caches, browser installations,
current databases and the regional runtime stay on the SSD. Do not replace these
active directories with external-drive links or move Docker storage. The user
explicitly requires avoiding rebuilds and application/runtime slowdown.

Cold build files retain their original `.tools/phase/owner/run/file` names in the
same catalogue/archive. Small local run metadata remains. Before reusing an old
run, restore its missing compiled files from the archive instead of compiling or
downloading again. The existing restore command also accepts catalogued cold
build paths and preserves executable mode, bytes and timestamps:

```sh
python3 scripts/maintenance/evidence_archive.py restore '.tools/P13/OWNER/RUN/BINARY'
```

This is explicit retrieval of a historical run, not part of normal application
startup. Current canonical proof inputs/artifacts remain local; only evidence
paths have automatic archive resolution in the shared canonical verifier.
The reviewed cold-build plan and per-file durable transfer receipts are under
`evidence/maintenance/external-workspace/20261103T120441.693863Z/`.

Phase guide: P01sources; P03foundation; P04ingestion/builds; P06map/assets;
P07postal; P08areas; P09routing; P10metadata; P11search; P12workflows/terrain;
P13release/recovery; P14performance; P15security/acceptance. `acceptance/` holds
cross-phase campaigns and `maintenance/` holds storage/cleanup receipts.

## Reuse before rerunning

1. Check the owning receipt and the local catalogue before declaring evidence
   missing or asking for it again. Connect the registered drive when needed.
2. The shared canonical byte verifier resolves registered archived evidence and
   still checks the original SHA-256. Arbitrary outside paths and symlinks are
   refused; unknown/missing/corrupt archives never become passing evidence.
3. Open a named archived file directly from the external evidence tree for
   inspection. If an older native tool needs its exact workspace path, restore
   that file explicitly, then reuse its original receipt where inputs match.

```sh
python3 scripts/maintenance/evidence_archive.py status
python3 scripts/maintenance/evidence_archive.py restore 'evidence/P13/category/RUN/file'
```

Restore verifies SHA-256, mode/timestamps and saved extended metadata; a different
existing local file is preserved. It refuses an operation that would exhaust
the SSD. Do not restore the whole archive or rerun an old campaign just to read
one file. No credentials, accounts or network lookup are needed.

## Integrity and cleanup

The reviewed transfer plan pins every source device/inode/size/time fingerprint.
Source hashes, verified external objects, durable external journal and committed
local index all precede SSD removal. Changed source, corruption, archive/path
collision or a wrong/disconnected archive refuses the operation. External
objects and existing evidence are never overwritten to force a match.

The user also requested deletion of unwanted data. Use the existing cleanup and
build-retirement allowlists at an idle boundary; preserve active/pinned data,
original uploads and retained failures. Raw evidence is archived, not casually
deleted. Keep each audit/apply/transfer receipt.

Current transfer plan, tests, exact source snapshots and receipts:
`evidence/maintenance/external-archive/20261103T063300.309386Z/`.

## Repeat at every idle boundary

### One command, and automatic on reconnect (27 November 2026)

```sh
python3 scripts/maintenance/archive_when_mounted.py          # run (default)
python3 scripts/maintenance/archive_when_mounted.py status   # agent, drive, queue
python3 scripts/maintenance/archive_when_mounted.py install  # (re)load the LaunchAgent
```

It runs the planner and the mover below, and nothing else. If `/Volumes/Parthu`
is not the registered archive volume (`721A2766-…`, mounted, writable), nothing
moves. The cold data stays on the SSD, and
`.tools/maintenance/archive-when-mounted/state.json` queues the owed run with its
cause and the first and latest deferral. When the drive is back and a run is
owed, it plans, checks the plan's SHA-256, and moves through `evidence_archive.py
move`. A run is owed when there is a queued deferral, when no run has passed for
24 hours, or when `--force` is given. An empty plan is not moved. A failed
planner probe (Docker, git or lsof) or mover keeps the run queued. Each executed
run writes `evidence/maintenance/archive-when-mounted/<run>/report.json` and the
commands' output.

The LaunchAgent `com.mapsservice.archive-when-mounted` runs it at login, on every
volume mount (`StartOnMount`) and hourly. Its output goes to
`.tools/maintenance/archive-when-mounted/launchd.{stdout,stderr}`, so a
disconnected drive is caught up by script when it returns. Never redo a move by
hand. Clone retirement and `cleanup.py` below stay reviewed steps, because they
need per-item choices.

Tests: `tests/maintenance/test_archive_when_mounted.py`. Guards proved red with
`scripts/testing/mutate.py tests/maintenance/mutations/archive_when_mounted.json`.

### The steps it runs

The 3 November rules are now a tested planner instead of one-off snapshots. Run
it from the active clone against the workspace, review summary.json, then move
the plan with the workspace's own mover (its archive identity binds the
workspace path):

```sh
python3 scripts/maintenance/archive_plan.py --root /Users/parthureddy/Documents/MapsService.nosync \
  --consumer /Users/parthureddy/Documents/MapsDependenciesClones.nosync
cd /Users/parthureddy/Documents/MapsService.nosync
python3 scripts/maintenance/evidence_archive.py move --plan PLAN --plan-sha256 SHA
```

`archive_plan.py` writes `plan.json` and `summary.json` under
`evidence/maintenance/external-archive/<stamp>/` and moves nothing. It plans
only regular single-link files of at least 256 KiB under `evidence/`, or 1 MiB
in an older run directory of a cold `.tools` build root, unchanged for 48 hours.
It keeps on the SSD, counting each reason in the summary:

- git-tracked files;
- STATE, CHECKPOINT and CURRENT-BATCH references, and every canonical manifest;
- `.tools` paths a canonical manifest names (receipt inputs under `evidence/`
  may move, because `review_maps_core.Files` resolves catalogued evidence from
  the archive and still checks the recorded SHA-256);
- Docker mount sources of every container, `.tools` pointer files and the
  active runtime bases;
- targets of symlinks from the dependency clones;
- the newest run of every family, by its UTC run name (directory mtime changes
  when files move, so it is not used);
- files any process holds open, private or credential-like path names, and
  the archive's own receipts.

A failed git, Docker or lsof probe stops the planner rather than producing a
plan from a partial view.

Then retire finished dependency clones with `scripts/maintenance/clone_retire.py`.
Without `--apply` it reports only. A clone is retirable only when it is a
standalone repository with no changes, no stash, no linked worktree, no other
repository borrowing its objects through `objects/info/alternates`, every local
branch on its remote after a fresh fetch, no process using it and no change for
24 hours. `--apply NAME` copies every gitignored file outside reproducible
directories (`.tools`, `node_modules`, build outputs, caches) to
`/Volumes/Parthu/MapsService-Archives/clones/<clone>/<stamp>/`, re-reads each
SHA-256 from the drive into `manifest.json`, then deletes the clone. The receipt
is written after each clone and on failure. Keep base integration clones
(ApiGateway, IdentityService, CommonLibrary, FoodDeliveryAppUI, IdentitySigning)
and non-clone directories unless the user says otherwise.

Finish with `scripts/maintenance/cleanup.py` (audit, then `--apply`). Pass
`--keep-cache-since` a timestamp about a week back so recently used Go and npm
cache entries survive and nothing is rebuilt. Review its Docker proposals
individually: never remove an init container of a running compose project.

First repeat, 25 November 2026: 2,080 files (7.95 GiB) moved
(`evidence/maintenance/external-archive/20261125T163632.740814Z/`), 14 finished
clones retired with 6,742 unique ignored files archived
(`evidence/maintenance/clone-retire/`), and 6.7 GiB of Go cache unused for over
a week removed. SSD free space went from 32 GiB to 51 GiB. The canonical
receipt audit found no error on any moved path, and `make contracts-check`
passed.

### Offloading named non-evidence paths (4 December 2026)

`scripts/maintenance/offload_to_drive.py PATH... [--apply] [--receipt FILE]` moves named files or
folders (stale caches, large downloads, idle build folders) to
`/Volumes/Parthu/Offload/<original absolute path>`. It refuses an unregistered volume, symlinks,
an existing destination and files held open, re-reads every SHA-256 from the drive before deleting
the source, and writes a manifest to `/Volumes/Parthu/Offload/_manifests/`. Restore by copying back
from the same relative path. Tests: `tests/maintenance/test_offload_to_drive.py`.

Second repeat, 4 December 2026: five finished clones retired (receipt
`evidence/maintenance/clone-retire/20261204-apply.json`; the first, next-java-combined-runtime, stopped
on CP-096 and was finished after its manifest reverified 15,580 files), Downloads items and the
clone-folder Maven/Go caches offloaded (`evidence/maintenance/offload/`). SSD free space went from
43 GiB to 66 GiB. Docker Desktop had been quit, so the Docker-dependent steps ran after the user had
it restarted (all 13 local-identity containers came back). `cleanup.py` proposed only the running
stack's `secrets-init` container (kept) and the Go/npm caches (applied with `--keep-cache-since
2026-11-27`); `cleanup_images.py` and `retire_builds.py` found no candidates. The ten review images of
the retired clones were removed by tag (`evidence/maintenance/image-cleanup-runs/20261204-retired-clone-review-images/`),
freeing only ~140 MB because their layers are shared. The retained-artifact sharing pilot refused every
file (`replacement_verification_failed`, `active_workspace_runner`) and changed nothing. The 16 GB Docker
build cache was kept, per the shared-build-cache rule. Final SSD free space: 67 GiB.
