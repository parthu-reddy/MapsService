# Generated release payload collection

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
