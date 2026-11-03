# Reusable MapsService cleanup

The user authorized disposable cache cleanup and old MapsService Docker fixture
cleanup on 23 October 2026, and explicitly requested fixes for persistent host
slowdown and post-test disk growth on 26 October. Completed tests must release
their owned runtime resources and verified disposable scratch. Run the idle
audit/apply after a work item when disk space needs attention, once fixture
runners have finished. The user canceled the hourly Codex cleanup scheduler on
28 October 2026; `mapsservice-safe-disk-cleanup` was deleted from the app.
The guarded coordinator below remains available for explicit manual upkeep.

```sh
python3 scripts/maintenance/cleanup.py --docker
python3 scripts/maintenance/cleanup.py --apply --docker
python3 scripts/maintenance/cleanup.py --docker --completed-scratch
python3 scripts/maintenance/cleanup.py --apply --docker --completed-scratch
```

The default is a proposal. Apply removes disposable entries in the three
project-local Go/npm/pip caches and schema-test `node_modules` installations with
retained package files and lockfiles. Exact proof-referenced cache files and their
parents remain, without protecting unrelated entries in the whole cache. It
refuses unsafe roots, active builds and mounted paths. Cache misses rebuild or
download dependencies; pinned toolchains, module installations and browser
binaries remain. Avoid indiscriminate cache clearing after each small check;
successful owned scratch is removed at its creating runner's completion.

Docker removal requires a `maps-` name, an explicit MapsService disposable run
label, at least 24 hours of age, absence from recorded active resources and no
current use. It removes stopped disposable containers and unused disposable
networks/volumes without force. It preserves pinned images, shared build caches,
unknown volumes, other projects, original data, uploads and all retained evidence.
No global prune is used. Missing process/Docker access fails closed.

The exact `maps-controls-{provider,database}-<10 hex>` fixtures also qualify after
24 hours when their matching private runtime exists, no project runner is active,
and they are absent from recorded active resources. A running/malformed final
receipt, changed label or missing ownership refuses removal. These interrupted
test orphans are stopped gracefully, then removed without force along with their
owned anonymous volume. Intentional previews and unknown volumes remain.

`--completed-scratch` additionally removes only hour-old `image.tar` exports in
timestamped `.tools/P03/repository-hygiene/` runs whose final receipt passed,
whose exact recorded export hash still matches, and whose path is not referenced,
mounted, linked or open. Failed/interrupted/changed exports stay retained. Logs,
inspection results, checksums, original inputs and build artifacts stay intact.
The hygiene runner now removes its successful verified export immediately and
records the cleanup in its receipt. It and the controls runner use the existing
owned process-group supervisor and TERM/INT handling so normal cancellation runs
fixture teardown. SIGKILL/host failure still requires the later idle orphan audit.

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

To retain a newly warmed compiler cache while removing older disposable entries,
add `--keep-cache-since` with a timezone-qualified ISO timestamp. Files modified
at or after that boundary and their parents receive additional protection;
canonical proof references remain protected regardless of age. The option only
restricts removal and does not expand the allowlist. Cache references and their
ancestors are indexed once, avoiding repeated scans of the full proof inventory.
Omit `--docker` when the reviewed proposal authorizes filesystem cleanup only.

Every attempt retains exact commands, removed/skipped paths, sizes, failures and
before/after free-space observations under `evidence/maintenance/cleanup-runs/`.
Free-space changes can include concurrent writes and APFS shared extents; they
are observations rather than guaranteed physical savings. Do not delete those
receipts, original failures, graph bundles or runtime binaries as generic cache.

Safety regression: `python3 -m unittest discover -s tests/maintenance -v`.

## Retire unneeded successful generated builds — 27 October 2026

The user explicitly requested deletion of data not needed now after reviewing
the storage breakdown. This additional on-demand policy removes individual old
generated executables; it does not remove evidence directories or uploaded data.

```sh
python3 scripts/maintenance/retire_builds.py
python3 scripts/maintenance/retire_builds.py --apply --approved-report REVIEWED_REPORT
```

Review the audit's exact `items[].relative_path` list before applying it. Only
24-hour-old regular executables in the named timestamped map/browser/P03–P13
fixture paths qualify. A unique final successful owner receipt must record the
exact current binary hash. Scalar or unknown historical hash fields confer no
deletion authority. Failed, unfinished, ambiguous, changed and recent runs stay.
The latest runtime for each owner stays even when old.

Current canonical proof input/artifact references, execution/checkpoint resources,
Docker bind mounts (including host-mapped paths) and open files are protected.
The tool shares both maintenance locks, refuses active builds or incomplete
inspection, and refreshes process/reference/mount/open-file fences in bounded
batches. It rechecks the successful receipt hash, file identity, age and bytes
before unlinking each exact file. It never recursively removes a directory.
Generated files in unknown/random fixture roots are excluded.

All evidence, failed outputs, original sources/uploads, pinned toolchains,
regional services and other projects remain. Old successful raw reports keep
their recorded hashes; rebuilding a retired historical executable requires the
retained source/toolchain recipe. No current canonical closure is intentionally
retired. Audit/apply/deferred receipts live under
`evidence/maintenance/build-retirement/`. This policy is separate from the
existing hourly coordinator's reviewed allowlists. Report logical removed bytes
and observed filesystem free-space change separately because APFS shares extents.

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

## Additional generated fixture binaries — 25 October 2026

`python3 scripts/maintenance/audit_builds.py` creates an immutable current duplicate
inventory using the same strict allowlist as `reclaim_builds.py`. It excludes
already reclaimed immutable targets except one representative per digest.
The audit now remembers both the source and target of each committed clone.
Remembering targets alone repeatedly proposed the original source and one known
target; two historical 200-file passes repeated all 200 exact path/hash pairs.
Both-end bookkeeping prevents that loop while still detecting a newly created
copy and retaining one available representative when an old source is retired.
The reclaim tool additionally accepts old generated `maps-db`, `maps-edge`,
`maps-spatial`, `maps-routing` and `maps-probe` files in exact
`.tools/dev/test-<10 hex>/{image,operator-image}/` contexts and timestamped
`.tools/P03`–`.tools/P13/<owner>/<timestamp>/` fixture roots. It also includes
`maps-db` in existing hygiene image contexts. Names outside these exact shapes,
P02 previews, evidence, uploads, original data and toolchains stay excluded.

The existing one-hour age, ownership, full hashes, metadata, separate-inode,
open-file, mount, active-resource, atomic replacement and rollback gates remain.
An independent 20-file pilot precedes full application. All 15 native maintenance
safety methods pass, including new exact path/refusal coverage. Logical duplicate
bytes and actual free-space observations are recorded separately.

Process classification now distinguishes two exact loopback P02 `http.server`
preview roots from build jobs, and recognizes bundled Codex/ChatGPT Node kernel/
trusted-worker entrypoints only at their observed temporary location with exact
SHA-256 pins. Unknown/changed runtimes, arbitrary project Node/Python jobs and Go
builds remain busy. Preview processes and data are not stopped or removed. These
exempted P02 trees are outside every deletion/reclamation allowlist; actual open
file and mount checks still apply. A runtime update requires a reviewed pin
change rather than a broad exemption.

## Former hourly upkeep and manual coordinator — 28 October 2026

The Codex heartbeat `mapsservice-safe-disk-cleanup` was created on 26 October
and deleted on 28 October at the user's explicit request. No recurring cleanup
is scheduled by this task. The same guarded tool can still be run manually:

```sh
python3 scripts/maintenance/auto_cleanup.py --apply
```

With at least 25 GiB free, the coordinator records `not_needed` and performs no
cleanup. Below that threshold it checks real runner activity, audits the existing
cache/successful-export/Docker policy, builds an exact reviewed cache proposal,
then applies it. If still low, it audits duplicate builds and retained artifacts
and shares at most 200 verified duplicate files per run with APFS clones. The
existing narrowly owned unused-image policy is the final fallback. All stages
retain their own receipts under `evidence/maintenance/`; the coordinator and its
latest state are under `automatic-cleanup/` and
`.tools/maintenance-auto-state.json` respectively.

The phone and board supervisors are exempt from the busy-build check only when
their exact serving arguments, current registry heartbeat, child PID/parent and
fixed runtime commands match. Stale records, changed children, build commands,
unknown project jobs, missing process visibility and mounts remain guarded. A
newly active runner pauses work at the next guarded boundary. Already committed
safe changes and the original failed/deferred child receipt remain recorded;
later runs retry after the workspace becomes idle.

The former heartbeat notified only for material recovery, a new failure or an
unresolved critical state. Its deletion does not remove maintenance receipts or
the owned completion/cancellation cleanup performed by individual test runners.
Manual upkeep remains subject to the same process/reference/mount/ownership
checks; cancellation of the scheduler does not authorize deleting required proof.

## Lossless storage sharing for retained run artifacts

The existing APFS hash/metadata/atomic-swap/write-isolation mechanism also accepts
large regular artifacts in exact timestamped `evidence/Pxx`, `planning` or
`maintenance` run paths, and timestamped hygiene `image.tar` exports:

```sh
python3 scripts/maintenance/audit_builds.py --retained-artifacts
python3 scripts/maintenance/reclaim_builds.py --audit REVIEWED_REPORT --apply
```

The audit selects artifacts at least 1 MiB and one hour old, groups exact sizes
and SHA-256 hashes, and excludes already shared immutable targets. Every apply
rechecks path shape, ownership, age, symlinks/hard links, flags, metadata, hashes,
open files, mounts and runner activity. A separate retained-artifact pilot and
the existing native rollback/future-write tests precede the full operation.
Canonical non-timestamped manifest paths, original data/uploads, active regional
bundles and toolchains are outside this extension.

All logical paths and original file bytes remain readable, including failed
evidence. Only a verified redundant physical copy is unlinked after an independent
APFS clone is installed at the same path. Hard links and lossy rewrites are never
used. This can substantially reduce physical disk usage while ordinary `du`
continues counting the same shared extents repeatedly. Report filesystem free
space separately from the audit's logical duplicate total.


The bounded analysis runner now uses the same owned process-group cancellation
helper. It registers container/network/volume creation attempts before creation
and runs owner-checked teardown on normal completion, failure and TERM/INT.
`python3 scripts/analyses/cancellation_probe.py` verifies actual cancellation
during a native test, retained failed evidence and absence of owned labelled
resources without removing pre-existing containers. SIGKILL/power failure still
requires the idle orphan audit.

## 28 October 2026 — installed provider preload guard

The current CUA provider may run with the installed `--import file://.../require-browser-access.mjs` launcher. A busy-guard exemption requires the exact bundled executable/provider, canonical installed plugin/version path, current owner, regular non-symlink file, bounded size and SHA256 `d314c3f98b63d8c23c9989a3ef9c036e5d0e530d6c4a6a01e4d53da451aba815`. Other preloads/arguments remain busy; do not kill the provider or bypass visibility guards. The existing maintenance test method covers both admitted/refused forms;36methods pass. Receipts and preserved-data hashes are in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z`. This changes process classification only, not deletion eligibility or the prior compression hold.


## Automatic cleanup after verified build completion — 29 October 2026

The user requested immediate retirement when replacement builds are generated.
The local `maps-build-watch` service observes native macOS filesystem events for
allowlisted generated binaries and their final owner reports. After a two-second
settle period, it invokes the existing guarded retirement policy. If build/test
activity or a maintenance lock is present, it waits and retries after 15 seconds.
Idle operation launches no model/chat tasks and clears no dependency caches.

```sh
python3 scripts/maintenance/watch_builds.py install
python3 scripts/maintenance/watch_builds.py status
python3 scripts/maintenance/after_build.py
```

The final command is the same reusable build-completion hook, available to a
runner that needs an explicit call. The native watcher also covers existing
runners without editing their source/proof closures. The user LaunchAgent is
`com.mapsservice.build-cleanup`; it starts at login and continues when Codex is
closed. Stop it with `launchctl bootout gui/$(id -u)/com.mapsservice.build-cleanup`.

Completion mode requires a newer **successful, exact-hash-certified executable
with the same owner and filename**, and rechecks that replacement immediately
before unlinking the old executable. This replaces the 24-hour age condition
only for this explicitly authorized mode. Default manual retirement retains its
24-hour rule. The newest runtime, failed/unfinished/unknown runs, active/open/
mounted or proof-referenced binaries remain. Graph datasets, basemap archives,
source uploads, evidence and toolchains are outside executable retirement.
Reports without the required final success/hash fields confer no deletion authority.

Every pass keeps exact audit/apply receipts under
`evidence/maintenance/build-completion/`; installation and isolated native proof
have their own receipts. Deferred passes preserve the queue; failures back off.
The earlier canceled hourly Codex scheduler stays canceled.

Historical first-install status: native automation was implemented/tested; unattended startup waited for macOS Documents-folder access. The user later chose to leave startup disabled. Retained initial OS-gate evidence: `evidence/maintenance/unused-data-cleanup/20261029T024944.135340Z/os-startup-gate.json`.


**Current operator choice — 29 October 2026:** Automatic startup is disabled. The exact LaunchAgent was unloaded, its owned plist removed, and no watcher process remains. Keep manual commands available; do not restart/install/schedule automation without a new explicit request. No Documents permission action is currently required. Disable receipt: `evidence/maintenance/build-watch-disable/20261029T031922.831675Z/report.json`.


## 29October2026: scopedmediaretirementandfailedsearchscratch

Theuserrequestedunnecessaryoldscreenshots/traces/videosremoved. Aconservativeexternalreferenceauditkeptcurrentproof/latest/failure/recentmediaandretiredonly119oldsuccessfulunreferencedPNGfiles:30,418,001logicalbytes,26,894,336observedimmediatefreebytes. Exactreceiptsandsidecars: `evidence/maintenance/media-retirement/20261029T054339.843165Z/apply/report.json`. Originalownerreportsandcurrentcontrolhashesstayedunchanged. EarlierdeepJSONreferencewalkshitsafetycapsanddeletednothing; thefinalboundedrgscanrequirednoexternalrunreferenceforeachcandidatebeforeitsretirement. No globalmediaorevidenceprunewasadded.

Thehumanseparatelyapprovedtheexactnewfailedcountrysearchworkdirectoryoutsideevidence. Its19.1GiB/1,417hash-auditedfileswereretiredwithallsource/failure/log/exit/policy/approvalmarkersretained. Theglobalcleanupallowlistandopen-fileguardwereunchanged. ThisoneexplicitexceptionmeasuredonlyreadonlyAppleVMcacheholders,norunningjobormountandstableoriginalhashes. ImmediatephysicalrecoverywaslimitedbecauseVMhandlesremained; user-approvedcontrolledDockerrestartlaterreleasedthem,restoredall7existingMapscontainersandverifiedsamepin/route/search. Neverinferphysicalrecoveryfromlogicaldeletions,orforcecloseVMhandles/stoprunningmapswithouttheapplicableoperatorinstruction. Receipts: `evidence/P04/national-search/20261029T050741.556393Z`. Automaticcleanupstartupremainsdisabledbyuserchoice.


## 29 October 2026 — exact failed32 search scratch retirement

The user explicitly approved the reviewed failed-search work deletion and one
controlled Docker restart. This is an exception for
`.tools/national/india-search/20261029T-first32-inactive-retry/work` only, not an
expansion of the reusable failed-output deletion allowlist. The same seven
containers were restored with unchanged image/command identities, public release,
route geometry/source walk and Bengaluru search. The standalone preview host
was restored from its unchanged existing binary/configuration.

All 1,444 exact files (34,410,454,910 logical bytes) were hash/identity checked
before unlinking; original upload and root failure/log/pin/exit records remain.
An initial recovery deadline and a later readiness-helper refusal remain retained:
the latter truncated the existing 3,495,203-byte zoom0 tile at an invented1MiB
limit. The independent full-tile hash passed; use the existing8MiB tile bound.
The deletion continuation performed no further Docker restart.

This pass also retired79verified old successful executables and disposable Go/npm
cache entries, and shared422exact duplicates through the existing APFS policy.
All594unique sharing source/target hashes and419current proof-manifest bytes
were independently checked. Report actual filesystem recovery separately from
logical totals. Receipts and fresh39maintenance/19national model checks:
`evidence/maintenance/disk-and-tests-review/20261029T090829.778026Z/`.
Automatic cleanup startup remains disabled; no new import or retry was started.


## User-authorised external evidence archive — 3 November2026

The user explicitly requested archival of evidence not needed on the Mac, deletion
of unwanted disposable data and organization for easy reuse. The verified cold
archive preserves source hashes/metadata, original phase/run names and a local/
external searchable catalogue. Exact bytes are available to canonical verification
without restoring bulk toSSD; native tools can restore individual files explicitly.
See [EVIDENCE-ARCHIVE.md](EVIDENCE-ARCHIVE.md) and `evidence/maintenance/external-archive/20261103T063300.309386Z/HANDOFF.md`.
Original uploads, active datasets/runtime builds, local canonical reports and
current selected prerequisite runs remain preserved. Existing cleanup/retirement
allowlists still apply to deletion; archival does not waive any acceptance gate.
