# Generated release payload collection

## Owned native graph collection — 30 October 2026

`releases.Store.CollectNative` is a separate engineering operator boundary for
tiny, explicitly owned generated graph/runtime copies. It requires the exact
reviewed retention policy document and hash, a pinned closed ownership catalog,
the configured persistent physical-lease directory and fresh explicit host and
container capacity observations. Effective available space is the minimum of
those observations and the actual target filesystem; the reserve is mandatory.
There is no application endpoint, automatic schedule or public deletion command.

`releasestartup.BuildNativeOwnership` derives graph/runtime ownership from the
existing managed v2 configuration and independently verifies sealed graphs and
runtime pins. The cache must be a separate private 0700 directory with the exact
`.maps-generated-native-cache` marker. Limits are four sets, 64 files and 128 MiB;
unknown files, links, mounts, private/public-role overlap or changed bytes refuse
collection. All nongraph/nonruntime objects remain protected. Original uploads,
source releases, evidence and user data must stay outside this disposable cache.
Existing external engines and analysis workers are not adopted by the collector.

One operator transaction freezes publication, review and saved graph history.
Active, minimum prior, rollback-window, saved graph, shared-file and cooperating
native session/in-flight references protect their files. Cutoff equality retains;
only strictly older replacement times can qualify. Dry-run takes the same whole
selection's exclusive physical locks without changing retirement state. Actual
collection first commits an immutable native-retirement journal, then removes
verified eligible files while keeping durable physical fences. Future lookup,
publication and saved graph references refuse retired identities, including after
database/process restart. Existing manifest payloads and user records are never
rewritten. Partial effects retain their result and fences for explicit retry with
the same catalog and policy; keep both outside the cache, and never replace the
lease directory. A stale decision clock cannot precede a newer rollback event.

The complete tiny native procedure extends the existing release suite:

```sh
python3 scripts/releases/probe.py --native-collector
```

The current procedure receipts and acceptance decision are recorded in
`evidence/P13/physical-collector/20261029T211824.486562Z/`. The earlier sections
below retain their historical component scope and unfinished-work statements.
Local acceptance does not authorize collection of the live India map, expand
inventory limits, admit data rights or establish deployed/production readiness.

28 October 2026. `releases.Store.CollectGenerated` is an unmounted, engineering-only operator operation for a dedicated disposable generated-payload cache. It is not the physical native graph/archive/bundle collector required to finish P13-T026. Production mode refuses. No application endpoint or scheduled cleanup is added.

The trusted host supplies a separate operator connection and an `os.Root` exclusive to immutable generated payload copies. The root must contain `.maps-generated-payloads` with the exact `GeneratedCacheMarker` value, plus at most 128 regular files named `<sha256>.blob`. Do not mark an existing source/upload, native bundle, active release, evidence or user-data directory as this cache. There is no automatic directory discovery or recursive deletion.

A policy explicitly freezes the cutoff, maximum bytes and dry-run selection. Files exactly at or after the cutoff are retained. A complete bounded registry read protects every registered descriptor and payload hash, including unadmitted, rejected and historical artifacts. It deliberately retains more than the active/session window requires. The registry table lock fences new registration through file effects; existing publication cannot expose a deleted registered payload. Normal domain roles retain their existing privileges and cannot obtain this operator lock.

The collector verifies every selected name, regular-file identity, size and complete payload hash before deleting anything. Unknown files, symlinks, corrupt bytes, missing markers, invalid/future policies, oversized inventories and byte limits refuse the sweep. Cancellation stops effects; a filesystem failure can leave an explicitly reported partial deletion, so callers must retain the returned result with the error. Filesystem removal is not a transactional rollback. The host must keep generated objects immutable while collection runs.

Failures emit operation, finite stage/cause, generated run correlation, duration and deleted-file count. Ordinary logs contain no paths, payloads, SQL or arbitrary driver text. Dry-run/eligible/deleted hashes and byte counts belong in the protected run receipt. No registry or user row is deleted or rewritten.

Verification extends the existing release suite:

```sh
python3 scripts/releases/probe.py
```

The passing 17-inventory run is `evidence/P13/releases-native/20261027T210200.435715Z/report.json`; its `native/generated-gc.json` records actual dry-run and orphan removal. Active publication and existing receipts/outbox/user counters remain identical. Domain-role denial, a real competing registration lock, cancellation, exact observed filesystem cutoff, corruption and symlink refusals are included. The three first attempts remain separate at `20261027T205804.176706Z`, `20261027T205954.482670Z` and `20261027T210105.854739Z`.

Still required for full GC: an exact native bundle/file ownership inventory, complete shared graph/style/search/source/rollback/session/saved-reference accounting, publication/drain/retention fences for those files, measured storage reserve and approved deployed retention policy. This cache operation does not establish those outcomes or advance the full scenario.

## Operator policy and current reference planning —28October2026

The user explicitly selected **1day (86400seconds), at least1previous distinct
release set**, with active/in-use releases always protected. The exact provided
policy is `config/operator/release-retention.v1.json`. It is separate from the
600-second engineering browser session window and from production deletion
approval. A set remains within the rollback window at exact cutoff equality;
only strictly older replacement times leave that window. Minimum prior retention
continues even after its day expires. A rejected or changed-generation prior
cannot displace the last-good admitted rollback set; shortage is explicit.

`Store.InspectRetention` is an unmounted read-only planning boundary. It shares
the existing durable publication-journal parser and singleton lock, uses database
time, freezes up to1024sets/4096descriptors and returns all set/component/payload
references in bounded batched reads. It holds the pointer, set and artifact locks
through a trusted bounded inventory callback, so publication/review cannot race
the projection. Active, minimum prior, within-window, unpublished and changed
review generations are retained conservatively. Complete registered reference
families remain visible even when several sets share all21components.

`outside_rollback_policy` is **not deletion eligibility**. Native file ownership,
all saved/session/in-flight references, runtime drain and storage fences must
still be checked before a collector can remove native graph/archive/style/search
files. No native bundle is deleted by InspectRetention, no registry row is
rewritten and no endpoint or schedule is mounted. P13-T026 stays unfinished.

Current owned native proof:
`evidence/P13/releases-native/20261028T034358.195325Z/report.json`.
It retains18required release inventories, actual shared references/corrupt-journal
refusal/current review-generation protection and a publisher blocked through the
inventory callback. The same suite checks actual old-session expiry versus
rollback storage protection, active retirement refusal, durable restart, all
previous publication/retry/role and generated-cache dry/real deletion contracts.
The ordinary decision table covers exact24h equality/one-nanosecond-after,
distinct prior order, rejected prior fallback, rollback shortage and future time.
Earlier build/native oracle failures are retained separately in the owner record.

### Read-only operator invocation

The existing `maps-db` tool accepts a `retention` action. It requires the exact
provided policy hash and `--synthetic`; the latter restricts this engineering
operation to a dedicated development database. Reuse the ordinary verified-TLS
private DSN file. `--local-insecure` is only for the existing isolated fixture.
No DSN belongs in the command line or report. For example, from the repository:

```sh
.tools/go/go1.27.2-darwin-arm64/go/bin/go run ./cmd/maps-db \
  --dsn-file /private/operator/database-dsn \
  --synthetic \
  --retention-policy "$PWD/config/operator/release-retention.v1.json" \
  --policy-sha256 fb5a989d40aef59f63d8fc90256442c99995e07e4b87d8823d99bb66a1b6842b \
  retention > /private/operator/retention-inventory.json
```

The output records the exact policy hash and current inventory. Treat its hashes
as protected operator evidence. Unknown/duplicate/missing/null policy fields,
unsafe preservation flags, changed bytes, symlink/noncanonical paths, absent
acknowledgement and database failures refuse inspection. Errors emit finite
stage/cause, generated correlation and elapsed time without DSN, paths, SQL or raw
driver text. The command has no deletion action, endpoint, schedule or native
filesystem access. `outside_rollback_policy` remains insufficient to delete.


## Configured native-file inventory — 28 October 2026

The same `maps-db retention` action accepts optional `--native-config` and
`--native-config-sha256` arguments. These bind the exact existing serving
configuration; they do not start its services or read its DSN/cursor/control
database files. Add `--storage-reserve-bytes` to require an explicit minimum
filesystem-reported reserve (default 64 MiB). All three options are refused on
other database actions; a native configuration requires its exact SHA-256.

```sh
# Append before the final retention action in the preceding command:
--native-config /private/operator/serving-config.json \
--native-config-sha256 <exact-reviewed-configuration-sha256> \
--storage-reserve-bytes 67108864
```

`releasestartup.InspectNativeFiles` reuses the strict existing Config contract
and runs inside the existing publication/review inventory callback. It walks
only explicit web, descriptor, graph, map, asset, search and profile/control
inputs, including every configured retained bundle. Paths shared by roles or
bundles are hashed once with every reference retained; identical content at
different physical paths still counts separately. `primary_configuration` names
the primary configuration, not a newly inferred release-set identity. Missing
files, symlinks, hardlinks, secret overlap, a directory replacing a file role,
changed identities and nested filesystem mounts refuse the inventory. Explicit
roots on separate filesystems each receive a reserve observation. The trusted
host must keep files immutable; this is not an atomic filesystem snapshot.

Streaming hashes use bounded buffers with cancellation checks. The engineering
limit is 4096 unique files, 256 MiB total bytes, 32 directory levels, a bounded
directory-entry inventory and the unchanged six-second callback deadline. A
limit breach or insufficient observed reserve fails closed with safe stage,
cause, run correlation and duration. Protected receipts contain exact paths,
hashes, sizes and role/bundle references. Ordinary diagnostics exclude them.

Each storage record explicitly says `filesystem_report_not_host_or_quota_admission`.
In the first native attempt, Docker's shared mount reported about 3 TB available
while macOS reported about 11 GiB. A fixed 1 TiB test reserve therefore did not
create an insufficient-capacity condition. The corrected boundary uses a larger
conservative reserve and retains the original failure. Filesystem availability
does not establish underlying host space, Docker quotas or an approved build
budget; effective host/container capacity remains an explicit acceptance gap.

Every inventoried file remains protected and `deletion_authorized` is false.
Unconfigured files, exclusive ownership, external engine storage, saved/user
references, sessions/in-flight work and atomic runtime drain/file retirement
still require implementation and verification. No native files are removed;
P13-T026 and full deployed retention acceptance remain unfinished.

## Local retirement and saved-reference extension — 28 October 2026

`releasepool.Manager.RetireWith` fences local re-warming through adapter close and a bounded trusted action under durable publication authority. A failed action stays fenced for explicit retry; ordinary Retire cannot bypass it. This API itself grants no file-removal authority or external reader drain.

`Store.InspectRetentionWithSavedReferences` adds an operator-only SHARE lock on routing catalogues, saved path revisions and road section revisions through the read callback. It conservatively reports all history, including archived/review-required records, grouped into at most4096graph/profile references. The configured-native CLI uses this inventory; ordinary domain inventory remains unchanged. Actual one-connection and conflicting INSERT/55P03, domain denial, cancellation and unchanged-user-state tests pass. The projection contains no actor/resource IDs, geometry or private metadata and explicitly declares deletion_authorizedfalse.

Exact current release18inventory/restart and native-pool evidence: `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/engineering-summary.json`. Complete exclusive ownership, external/unconfigured runtime readers, all remaining source/session/in-flight references and physical collection remain unfinished; P13-T026 is open.


## Regional and country configuration roles —29October2026

The same read-only inventory accepts engineering and regional_development configurations. It protects shared regional bundles, country map/assets/QA, graph/serving/access/corpus/QA, optional native-search snapshot/QA, compact places and selected postal directory/original-geometry source/index. Original uploads are single-file targets; sibling uploads are not traversed. Shared paths count once with every configured role retained. Existing6second/4096file/256MiB limits and measured caller reserve are unchanged. The current India config correctly hits the byte-capacity gate after39,304,783bytes; it is not a completed country inventory and grants no deletion.

Native retention now protects the actual command operator DSN, explicit/environment private connection files and existing home-derived defaults in addition to serving DSN/key/control inputs. Overlap or an alias into public roots refuses before native hashing and before a database connection. Indirect service-selected connection settings refuse this native inspection; use a fully declared operator URL file. No private names/contents enter inventory logs. Existing bootstrap/migration and application serving are unchanged.

Current proof and exact reuse: `evidence/P13/native-retention-config/20261029T123447.102595Z/bound-current-proof.json`. The previous CLI call path fails the new owned-listener preflight contract; the corrected path has zero connection attempts on overlap.14sharedCIgates and18native/restart cases pass, with only later CLI test assertions refreshed selectively and an exact native/current CLI binary hash comparison. Source/ownership/external drain/full physical collector and production acceptance remain open.

## Cooperating physical readers and owned child drain — 29 October 2026

`internal/nativelease` adds an unmounted local engineering primitive. A trusted
host explicitly prepares a separate private control directory (0700), with
`.maps-native-reader-leases` (0600) containing exactly
`maps-native-reader-leases-v1\n`, then calls `nativelease.Open`. Do not put this
marker in a source, upload, evidence or active payload directory. Keep this
control directory and its lock inodes persistent; never unlink or replace them.

`Acquire` holds a nonblocking shared flock for one canonical physical regular
file. Keys derive from its full physical path, so shared release references use
one fence and identical content at different paths remains distinct. Symlinks,
hardlinks, malformed/empty state, changed control roots and unsafe control-file
permissions refuse. This covers cooperating local processes on a filesystem with
the tested flock semantics. It does not enumerate directory trees or discover
unregistered readers. Payload immutability and the complete file list remain
trusted host obligations.

`Store.Start` starts only the supplied trusted foreground command, holding at
most64explicit physical files. It passes duplicated lease descriptors at
fd3upward; the child must preserve them for its whole reading lifetime. Parent
close or crash cannot release a descriptor still inherited by a surviving child.
An engine that closes these descriptors needs its own verified supervisor; tiny
Go-child proof does not certify other engines. The separately measured pinned
Valhalla result below covers its tiny foreground service only.
The API neither adopts a PID nor treats an external URL as owned. Resource caps,
fixed commands and source admission still belong to the host.

`Process.Stop` requests TERM on the exact child and waits for its actual reap.
The caller deadline, capped at30seconds, kills only that child on expiry and
returns failure; parent leases remain until Wait completes. Inherited descendant
leases independently keep retirement busy. It does not signal a stale PID or
infer that a daemon/container has stopped. Failure diagnostics include finite
operation/stage/cause, generated run correlation and duration, without paths,
arguments, payloads or native error text.

`Backend.Drain` lets the release pool wait for a verified owned-reader stop
before legacy adapter Close and any RetireWith action. Failed/cancelled drains
retain the local warm fence and are explicitly retryable. Legacy Close runs once
after all drains succeed. `nativelease.Retire` additionally obtains the physical
exclusive lock and syncs a pre-action fence. A failed/crashed action keeps that
fence across Store/process restart; successful retirement permanently refuses new
readers at that path. A new generation needs a new physical path. Its callback
must honor its deadline (also capped at30seconds).

These APIs do not authorize deletion. Publication, active/rollback/session/saved
references, full ownership, effective reserve and an approved collection policy
must independently fence any eventual collector. Current public serving and its
externally launched providers do not use this new boundary. P13-T026 remains
unfinished, including actual engine supervision, complete reference registration,
physical collection and deployed acceptance. Reusable local checks are
`go test -race -count=1 ./internal/nativelease ./internal/releasepool`, also included
in the existing shared CI command. Current scoped evidence starts at
`evidence/P13/native-reader-leases/20261029T135111.547950Z/preflight.json`.


The actual pinned Valhalla check is selectable with
`python3 scripts/releasepool/native.py --reader-leases`. It verifies all8inherited
lock descriptors after real readiness and the independent1,735mroute, refuses
exclusive retirement while running, then observes exact child reap/listener
absence and unchanged bytes after TERM. The immutable recipe declares28sdrain
plus1sshutdown; an initial unrelated5sfixture deadline refused and was retained.
The corrected test uses the unchanged30sAPIcap and observes28.129sdrain. The
512MiB/oneCPU/no-network read-only owned container is removed by exact label;
all7preexisting containers remain and the successful compiled test is retired.
Current actual proof: `evidence/P13/native-engine-readers/20261029T142807.489305Z/report.json`.
The optional runner parser rejects unknown arguments without starting work.
Actual engine/parent-crash, source and configured hosting distinctions remain
explicit; this does not activate the supervisor in8810or grant physical deletion.


## Bounded operator drain and live publication fence —29October2026

`Store.WhileRetirableGuard` supplies a context and synchronous checkpoint under one durable publication transaction. Eligibility acquisition remains6seconds; the operator operation is capped at40seconds, independently of normal public request deadlines. A100msheartbeat and1secondbounded same-transaction checkpoints cancel the callback on observed connection loss. The pool uses that context and checks the fence after reader drain and before close/action. It holds the local retirement-running/tombstone fence until the complete durable guard succeeds; failure remains explicitly retryable. Legacy short callbacks do not certify native lifecycle ownership.

An actual tiny database callback holds its publication fence for28.003seconds, with an independently observed competing publisher blocked by the exact guard PID after21seconds. Exact owned connection termination cancels the callback in0.106seconds; no subsequent effect executes, the parent stays usable and a new explicit guarded transaction recovers. Existing native/restart gates and focused race/negative controls pass. Current evidence starts at `evidence/P13/operator-drain/20261029T145255.724040Z/`.

These checkpoints do not make filesystem deletion atomic with a database connection disappearing during an effect. Persistent physical-reader/retirement fences, complete references and ownership, effective reserve and policy-bound collection remain required. Configured external providers and public8810serving are not adopted or restarted. P13-T026, configured host integration and deployed acceptance remain open.


## Explicit managed graph host —29October2026

`managed_graph` is an optional strict engineering startup configuration. Version1 supports one foreground Valhalla3.9.1 inside the same Linux host/image/filesystem, the existing sealed `/data` recipe and `http://127.0.0.1:8002`. Supply `version:1`, a dedicated marked `lease_directory`, exact `release_set_sha256`, `graph_release`, canonical `executable` ending in valhalla_service, and its `executable_sha256`. There is no command/argument/environment array or PID/URL adoption. The fixed argv is `/data/valhalla.json 1`; fixed library search uses `/usr/local/lib` as required by the pinned image. The operator must keep the binary, image/libraries and sealed inputs immutable. No directory is automatically marked or created.

Production/regional mode, retained sets, analysis workers and external graph endpoints refuse this v1 managed option. It verifies the sealed graph, leases every graph file including manifest/source/profile/config, verifies again under those guards and checks actual native readiness plus the live child's own Linux listening socket inode. An occupied endpoint refuses before launch. It neither adopts current8810providers nor claims cross-VM/macOS Docker FD inheritance.

The graph backend uses the same bounded native drain callback as Host.Shutdown. The compiled host first drains HTTP. New requests are fenced during shutdown; native errors are returned and logged before roots/database cleanup. A cancelled stop can kill only the exact child and returns refusal; an explicit retry confirms reap before releasing cleanup handles. Lease/control files and graph bytes are retained.

Reusable selected check: `python3 scripts/releasepool/native.py --managed-host`. Actual tiny proof: `evidence/P13/managed-engine-host/20261029T154333.859992Z/report.json` (eight files, independent1735mroute,28.098sdrain, listener ownership, restart, cancellation refusal/reap retry and unchanged inputs). The original first native exit and independent library diagnosis are retained in `evidence/P13/managed-native-host/20261029T153010.853571Z/`. Full database+map+search configured managed-host startup/late-abort acceptance, retained/multi-engine ownership, complete physical/user/session references, effective reserve, collector and P13-T026 remain open.

Final live ownership guard checks the exact foreground child socket before and after every typed native proof; a stopped child cannot acquire authority from a replacement URL/canary response. Current actual-child exit/cancel/restart proof: `evidence/P13/managed-engine-host/20261029T160136.890370Z/report.json`. Shutdown-fenced requests retain generated response/log correlation and finite stage/cause. No full managed product or native collector acceptance follows.


## Composed single-engine host —29October2026

Use `python3 scripts/releasecomposition/probe.py --managed-startup` for the distinct same-Linux compiled host/native child selection. It reuses hash-verified tiny graph/corpus/tile/search snapshots, compiles current pinned Go commands and shares only its labelled PostgreSQL socket volume and search network namespace. The fixture preserves fixed local search protocols; its isolated root native-probe DB role inherits existing read grants, while the application maps DB uses www-data. No Docker socket or credentials enter the fixture or evidence.

The actual tiny composition passes all real backend warmups, late-web failure, startup signal cancellation at the tile barrier, normal shutdown and same-config restart. Independent per-thread child inventory/reap, complete 12 file lease/hash checks, native listener absence and unchanged publication remain required. Normal drains measure 28.933/28.980 seconds under the unchanged 40 second parent bound. The runner validates its complete source closure before retiring three successful executables and checks all seven pre-existing containers remain. First failures stay separate. Current proof: `evidence/P13/release-composition-runs/20261029T164706.998205Z/report.json`.

This uses minimal static fixture HTML; existing browser scopes are preserved and no rendered acceptance is inferred. Only the direct Valhalla child is managed: Martin/Nominatim/PostgreSQL and existing8810providers remain external. v1 retained/multi-engine/analysis management, complete physical references, effective reserve and physical collection remain unfinished. This proof does not authorize deletion or finish P13-T026.


## Managed retained graph runtime isolation —29October2026

Engineering `managed_graph.version:2` adds required canonical `runtime_file` and
exact `runtime_sha256`. The separately supplied immutable runtime JSON is compared
with the entire sealed graph recipe. Only the known `/data` file fields may move
to `graph_directory`; the listener must be loopback at one of ports18002–18005,
and six IPC endpoints have the corresponding `/tmp/maps-managed-<port>-...`
names. Costing, actions, other fields, numeric values and the original28sdrain
stay equal. Duplicated/trailing JSON, changed limits and unbound bytes refuse.
The host never rewrites sealed graph files or creates a runtime file for an
operator. Original graph/source/config hashes retain their original identity.

Each retained managed entry binds its map key to its own exact release-set hash.
All managed entries use the same persistent physical lease directory and distinct
runtime files/ports. The explicit v2 primary hash must not also appear in retained;
startup reconstructs that primary as a retained bundle after publication switches
to another configured entry. Runtime files and the executable join every sealed
graph file in inherited physical leases; read-only inventory reports the runtime
role. Shared physical paths stay protected until every child reaps. Host-wide drain
starts every child concurrently under the unchanged40soperator bound, retaining
all failures before cleanup. v1 remains compatible and single-engine only.

Reusable distinct native selection:
`python3 scripts/releasepool/native.py --managed-retained`. It runs two different
sealed tiny G1/G2 graphs in one namespace and independently verifies geography,
refused runtime mutation, old-only drain, shared executable locks, same-runtime
restart and concurrent reap. The existing composed selection
`python3 scripts/releasecomposition/probe.py --managed-startup` now exercises two
independent runtime pins over deliberately shared G4 bytes, actual provider warm,
late abort/cancel, unpublished-candidate refusal, durable switch, both release URLs,
and reconstruction/shutdown from the same config. These are native integration
checks with minimal static HTML; no browser journey is inferred.

Current implementation/verification ledger: `evidence/P13/managed-retained-host/20261029T170326.823641Z/preflight.json`.
Analysis workers, Martin/Nominatim/PostgreSQL and existing8810providers remain
external/protected. Complete reference registration, source/user/session policy,
effective capacity, safe physical collection and deployed P13-T026/production
acceptance remain unfinished. No configuration or test authorizes deletion.
