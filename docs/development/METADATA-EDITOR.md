# Metadata editor and lifecycle — P10-W03

The area studio includes arbitrary metadata and optional template forms for a
selected canonical saved area. The road selector shares the raw-value editor for
a saved matched road section, with its own routing-owned transport. `internal/metadata.Handler` is a bounded
transport requiring a trusted Go identity resolver. Product binaries deliberately
do not mount it while identity/private integration is deferred. The browser test
fixture mounts it inside an owned test binary with a fixed publisher principal;
this demonstrates rendered maps workflows, not login, sessions or production ACL
integration. The road adapter is opt-in; saved-path annotations retain their separate owner.

## Reusable checks

- `python3 scripts/implementation/probe_metadata_editor.py`: owned PostGIS native
  contracts, lifecycle, authority, HTTP limits and actual database/process restart.
- `python3 scripts/implementation/probe_metadata_browser.py`: nine rendered
  workflows across the pinned Chromium, Firefox, WebKit and Android/iOS emulation
  projects. Repeat with `--base /maps-service/` for subpath hosting.
- `python3 scripts/implementation/verify_metadata_editor.py`: both metadata
  matrices and required existing native/browser/CI/packaging regressions.
  `--resume REPORT` only reuses reports whose exact input and artifact hashes match.
- `node --test tests/metadata/client.test.mjs`: independent raw JSON preservation,
  prototype/Unicode/decimal handling, response identity and bounded page checks.

Use the permitted host execution context in
[the macOS browser launch guide](../testing/MACOS-BROWSER-LAUNCH.md). Retries remain
separate runs with retained first failures, traces, screenshots, console/network,
source snapshots, pinned browser revisions and build/image hashes. Emulation does
not establish physical-device or assistive-technology acceptance.

## Mutation and history contract

Create records with the W01 document envelope. Complete `PUT` replacement is an
explicit replacement of custom values, not Merge Patch: omitted keys are removed;
null remains a stored value. The form's Remove field action is explicit. Subject
identity and its canonical area revision cannot be retargeted. Copying to another
subject requires explicitly starting a new record. Raw numeric lexemes are kept
through editing/response hashing; JavaScript Number never rebuilds decimal values.
Unsafe numeric tokens and duplicate decoded keys remain server-validated errors.

Every replacement requires a strong `"metadata:UUID:REVISION"` If-Match and an
actor/operation-scoped Idempotency-Key. Missing/stale preconditions return 428/412;
changed-payload retries return 409. Required change reasons use UTF-8 percent
encoding in `X-Change-Reason`, decode to at most 1,024 bytes, and are never inferred
from role/owner fields. Templates use their own revision ETags and immutable
retirement revisions. New content cannot reference a retired template; history
and lifecycle actions preserve its pinned definition.

Publication requires a current publisher role with MFA plus ownership or explicit
read+publish grants, separately from editor write permission. Publishers also need
current read access to the canonical subject. A content correction immediately
creates a **private draft** and needs fresh publication approval. Publish and
withdraw append immutable snapshots with actor, recorded UTC, reason, exact values
and the pinned template. No historic snapshot is updated or deleted. Generic
resource operations cannot publish metadata without a coherent domain revision.
Migration 0017 adds lifecycle/reason columns and advances the existing deferred
head guard; prior migrations, existing private drafts and active releases remain.

Publishing explicitly approves the entire record projection, subject ID/revision,
sources and pinned template. It does not publish area geometry, name, address or
other private records. Public projection omits the author, reason and history.
There are no field-level ACLs. Put narrower information in a separate private
record. URLs/HTML/scripts/prototype/formula-like text remain inert; neither browser
nor server automatically fetches metadata URLs or interprets routing controls.

Valid intervals use `[valid_from, valid_to)` with explicit UTC `Z`, independently
of recorded time. Public lookup selects only the current published revision at an
explicit UTC `at` instant (or the server's current UTC instant). This is not a
historical as-known-at query. Late corrections preserve prior snapshots, and
withdrawal immediately removes the current public projection regardless of time.
Untemplated records require no source or contractor fields; the form identifies
sources as unverified and never equates fixtures with populated India coverage.

## Unmounted transport routes

All routes are under `/api/v1/metadata/` and return `private, no-store`.

| Route | Methods / behavior |
|---|---|
| `records` | POST an area record, private by default |
| `records/{id}` | GET current private snapshot; PUT complete replacement |
| `records/{id}/{revision}` | GET a currently authorized immutable snapshot |
| `records/{id}/history?before=N` | GET bounded history (20 rows) |
| `records/{id}/publish`, `withdraw` | POST `{}` with precondition, key and reason |
| `areas/{id}?after=UUID` | GET permission-filtered record IDs (20 rows) |
| `templates?after=UUID` | POST definition or GET permitted template IDs |
| `templates/{id}` | PUT definition with precondition and key |
| `templates/{id}/{revision}` | GET an immutable permitted definition |
| `templates/{id}/retire` | POST exact definition with precondition and key |
| `public/{id}?at=UTC` | GET the effective approved record projection |

Mutation wire and expanded bodies are each bounded at 65,536 bytes; gzip framing,
CRC/trailer and expanded limits use the shared bounded reader. Parsed complexity
retains W01's independent field/depth/string/key/array limits. Duplicate unknown
query/envelope fields and forged actor/role fields do not select authority.

The UI keeps local drafts and exact retry identity in memory during close,
cancellation, lost acknowledgements and denied reads. Newer local edits fence late
loads. Stale edits require explicit comparison/reload. A denied read clears saved
history/comparison while retaining the local draft and its original mutation
target, so a retry cannot silently become a new record. No private data is added
to shared URLs or web storage. Lifecycle operations act on the saved revision;
unsaved local content remains a draft.

## Road-section authoring continuation — 24 October 2026

`roads.MetadataHandler` uses the same bounded record transport through
`metadata.RecordEditor`, under `/api/v1/road-metadata/`. The routing role owns every
record/read/history/mutation; it receives no spatial template capability. The
road selector enables authoring after an exact matched section is saved or loaded.
The record keeps that section UUID/revision, direction, graph/profile/catalogue
and point/interval/ordered/whole-road scope. Editing a selection clears saved
views and disables mutations until a section is loaded again. The local draft
and original mutation target remain in memory; **New metadata record** explicitly
starts a new subject-bound draft.

Routes mirror record GET/POST/PUT/history/publish/withdraw/public above, with
`sections/{id}?after=UUID` for the bounded record list. Both mutation preconditions
and current section/road authority apply; new writes additionally lock/check the
current section revision and exact trusted catalogue. A trusted `Mutation.Guard`
runs inside the current-authority transaction before both new effects and durable
receipt replay, so a committed command cannot bypass later subject revocation.
The guard is excluded from durable command serialization. History and private reads
require current record and subject access. Current-catalogue failures are explicit;
this adapter does not expose old-graph correction history. Publication approves
the complete record independently of private section geometry/authority. Content
corrections return to private draft. Public projections omit private actor, reason
and recorded time. UTC effective intervals use the existing shared contract.

Migration 0025 appends immutable UTF-8 change reasons (maximum 1,024 bytes) with an
empty default for older revisions; previous documents and migrations are unchanged.
Replacement, publish and withdrawal require a nonempty reason at this adapter.
Reasons participate in the exact mutation identity. Routing templates are
explicitly unavailable: the UI hides schema controls and the adapter refuses
`templates`; metadata cannot borrow spatial-owned templates. Full routing-template
ownership/admission remains open.

Reusable affected gate: `python3 scripts/roadselection/matrix.py --native-bridge
<verified-native-results>`. It runs eight selector journeys per pinned project at
both prefixes and the owning native/restart inventory. Raw serialization assertions
extend `tests/metadata/client.test.mjs`; the ordinary area metadata suite remains
the owner of optional templates and generic value boundaries. Source/India,
physical devices, product identity/mounting and complete original acceptance
remain separate.

After a passed current road matrix, `python3 scripts/roadauthoring/verify.py
--matrix <road-matrix-report>` runs the two affected area-editor matrices and
serial scoped regressions. Its road regression reuses the exact-current root
road/native/restart child instead of launching an equivalent extra fixture. An
optional `--resume <scoped-regression-report>` reuses only recursively current
reports; old shared browser matrices retain their historical scope.

Use `--resume-verification <prior-verification-report>` to reuse already-passing
area matrices after a later native/setup failure. Each parent and browser child
must still have exact current input and artifact hashes. First failures stay
separate; this option does not silently retry or relabel their outcomes.

The 24 October diagnostics continuation is pending current acceptance. Its
permission/control and metadata/area prerequisite failures remain retained;
pre-logging matrices do not prove current shared Go sources. Inspect live
`progress.jsonl`, provider logs and native JSON dependency records before retry.
No timeout or source hash may be changed to count these failures as passes.

After all required gates pass, `scripts/roadauthoring/record.py --help` lists the
strict recording inputs, including current telemetry/privacy proof and the
independent passed logging-unit command within its retained logging report.
Canonical recording requires current road/area matrices, regressions and visual
review, preserves original proofs/source snapshots and promotes only the bounded
maps slice. Then run `scripts/roadauthoring/finalize.py --baseline <baseline>`.
Until then, the pending checkpoint remains authoritative and no whole-unit
lessons or full scenario acceptance is due.
