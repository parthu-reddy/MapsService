# Metadata editor and lifecycle — P10-W03

The area studio includes arbitrary metadata and optional template forms for a
selected canonical saved area. The road selector shares the raw-value editor for
a saved matched road section, with its own routing-owned transport. `internal/metadata.Handler` is a bounded
transport requiring a trusted Go identity resolver. Product binaries deliberately
do not mount it while identity/private integration is deferred. The browser test
fixture mounts it inside an owned test binary with a fixed publisher principal;
this demonstrates rendered maps workflows, not login, sessions or production ACL
integration. The road adapter is opt-in; saved-path annotations retain their separate owner.

## Current road verification scope — 24 October 2026

The current [OG19 implementation record](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
and [progress checkpoint](../../PROGRESS.md) own the latest results. Bounded
native pagination and mutation/revoke serialization, selected two-editor stale
comparison, and selected Chromium/Firefox root/subpath rendered pagination and
response capture have verified checkpoints. The dated continuation paragraphs
below retain their original scope and pending gates. Full original scenarios,
other browser/device variants, product identity, source/India, operator and
production acceptance remain open. Routing-owned template HTTP/rendered integration
is the current continuation; its recorded status belongs to OG19.

For the bounded native pagination gate, use
`python3 scripts/roadlisting/verify.py --pagination --resume <prior-reports.json>`.
The rendered mode is documented separately below. Reuse still requires exact
current source, artifact, child-report and binary hashes; after test-source
changes, prior browser reports retain the bytes and scope they actually tested.

## Routing-owned templates — 24 October 2026

The opt-in road metadata adapter now exposes its own routing-owned template
create/list/read/revise/retire backend through the existing generic transport.
The road editor reuses the optional schema builder and exact-token typed forms;
template and record revisions keep explicit immutable pins. Retirement refuses
new content, including receipt replay, while saved records/history keep their
original units and field meanings. Strong If-Match, current actor/grants and
bounded JSON validation stay in Go. Invalid routing identifiers/keys map to the
existing safe 400 code; dependency logs retain finite correlated stages without
private values. Product routes remain unmounted.

Run `python3 scripts/roadtemplates/verify.py --http --resume REPORT` for the
selected Chromium/Firefox root/subpath road-template, authoring and recovery
journeys, Chromium area-template smoke at both prefixes, owning native/restart
and scoped regressions. Resume verifies complete source/artifact/binary/child
closures plus exact browser/project/path/grep/count selection. The new isolated
road-template journey uses actual rendered schema and typed controls, drops one
actual committed template reply and retries its exact command, then verifies
precision, type refusal, explicit pin evolution, historical units and retirement.
Injected denied template reads are transport coverage; actual current-grant
revocation belongs to native HTTP/domain evidence. The earlier prepared
unavailable-template UI patch is superseded and must not be applied. Full original,
product/authenticated/source/India/device/operator/production and template-bearing
transfer/correction acceptance remain open.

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

Mutation bodies are bounded at 65,536 bytes by the shared bounded reader, which
refuses any `Content-Encoding` with 415 before reading (compressed request bodies
are unsupported). Parsed complexity
retains W01's independent field/depth/string/key/array limits. Duplicate unknown
query/envelope fields and forged actor/role fields do not select authority.

The UI keeps local drafts and exact retry identity in memory during close,
cancellation, lost acknowledgements and denied reads. Newer local edits fence late
loads. Stale edits require explicit comparison/reload. A denied read clears saved
history/comparison while retaining the local draft and its original mutation
target, so a retry cannot silently become a new record. No private data is added
to shared URLs or web storage. Lifecycle operations act on the saved revision;
unsaved local content remains a draft.

## Routing template domain foundation — 24 October 2026

Migration 0026 adds routing-owned private template heads and immutable definition
revisions, plus exact template revision foreign keys on road metadata revisions.
`roads.Store` implements the shared `metadata.TemplateEditor` capability for
trusted in-process composition. Create/revise/read/list use current routing actor
and resource authority, with append-only retirement and strong edit preconditions.
No spatial template lookup or cross-domain privilege is granted.

Road content admission validates the exact submitted definition and values under
current template permission/head locks before both new writes and receipt replay.
Explicit older definitions remain usable while the template is active. Retirement
blocks new content and replay without changing already admitted documents.
Record/history/publication/enrichment snapshots carry their original definition,
including exact units and raw numeric values, even after retirement or later grant
revocation. Publishing a record includes its admitted schema; it does not publish
the private template resource or expose template author/grant history.

The current road HTTP adapter still receives a nil template backend and the UI
still explains unavailability. The next slice must compose and verify its actual
HTTP/schema-builder controls. Template-bearing imports remain refused by the
existing transfer adapter; portable template transfer and its correction/graph
breadth are separate acceptance work. Domain/native proof establishes no new
rendered template, authenticated product, source/India, device or production result.
Run `python3 scripts/roadtemplates/verify.py` for the bounded domain/restart,
diagnostic and scoped regression gates; `--resume <report.json>` recursively
checks exact current inputs, artifacts and children before reuse. Follow the
[macOS browser launch guide](../testing/MACOS-BROWSER-LAUNCH.md) for this parent,
which runs the existing owned workflow smoke browsers.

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
`templates`; metadata cannot borrow spatial-owned templates. Routing-owned storage/admission has the separate bounded foundation above; its
HTTP/schema-builder integration remains open.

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

At the initial 24 October checkpoint, diagnostics acceptance was pending. Its
permission/control and metadata/area prerequisite failures remain retained;
pre-logging matrices do not prove subsequent shared Go sources. The current
owning implementation record/checkpoint controls acceptance status. Inspect live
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

Road metadata listing continuation (24 October 2026): `PageWhereFor` keeps current
actor, section, road, head/catalogue and visible-record authority on one database
connection through projection and commit. The existing visible-before-limit query,
20-item bound and cursor semantics remain unchanged. Run
`python3 scripts/roadlisting/verify.py --resume <passing-report-with-reports>` for
selected root/subpath Chromium editor journeys plus owning small-pool/concurrent/
cancel-recovery native tests and serial scoped regressions. Resume reuses only
recursively exact-current inputs/artifacts/binaries. Full original pagination,
authority barriers, stale comparison and routing templates remain open.

Road mutation authority continuation (24 October 2026): the existing native editor
inventory covers create, complete replacement, publish and withdraw against current
section revision and section/road/record grants in both transaction orders (30
isolated cases). Test-only commit barriers and exact PostgreSQL blocker PIDs prove
serialization; authority-first denial has no domain/audit/receipt/outbox effects,
and a write-first commit preserves one exact snapshot and refuses later receipt
replay/fresh commands after authority changes. Existing product locks/behavior and
timeouts are unchanged. Record grants do not apply before a new record exists.

Use the same reusable tooling with `--authority`: `python3
scripts/roadlisting/verify.py --authority --resume <report-with-reports>`, followed
by `python3 scripts/roadlisting/record.py --authority --baseline <baseline>
--verification <verification>` and `python3 scripts/roadlisting/finalize.py
--authority --baseline <baseline>`. Native/restart proof and all
recursive current report/artifact/binary checks are retained. No browser is
launched when its exact-current report can be reused. Listing mode keeps its
existing root/subpath selection. The owning checkpoint controls final acceptance;
bounded pagination, explicit stale comparison, routing templates, product identity
and full original/source/device/production gates remain open.


For the selected two-editor road stale-comparison continuation, use
`python3 scripts/roadlisting/verify.py --stale-editor --project firefox-desktop
--resume <prior-reports.json>`. It extends the existing road authoring journey at
both prefixes, observing two real stale 412 writes with the original ETag and a
successful write only after explicit reload. Exact local values/history remain
asserted. `record.py` and `finalize.py` in the same folder accept `--stale-editor`;
recording requires unchanged complete runtime sources and observed preconditions.
The selected pinned engine is recorded explicitly; resume checks engine, hosting
base, journey grep and complete count as well as hashes. Pass `--peer-verification`
to the stale-editor recorder to include a second current engine composition with
the same acceptance gates. Current selected Chromium and Firefox root/subpath
checks pass; earlier Chromium failures remain retained with unknown causes.
Unexecuted projects/full-matrix/device acceptance remain open. Use the documented
macOS host-launch path.

For rendered road list/history pagination, use
`python3 scripts/roadlisting/verify.py --rendered-pagination --project firefox-desktop
--resume <prior-reports.json>`; select `chromium-desktop` separately. This runs the
existing authoring/stale and lost-reply journeys plus the isolated pagination
journey at root and subpath. The latter makes 21 records/21 revisions with real
UI controls, checks exact independent ordering/cursors and page resets, loads the
tail record and oldest immutable history, and retains an unsaved draft/current
head. Its 41 UI writes have a measured bounded 180-second test budget; existing
journeys keep 60 seconds. The whole road inventory now contains nine tests.

After required selected compositions pass, record with
`python3 scripts/roadlisting/record.py --rendered-pagination --baseline <baseline>
--verification <current-report> --peer-verification <other-current-report>` and
finalize with `python3 scripts/roadlisting/finalize.py --rendered-pagination
--baseline <baseline>`. Resume checks engine, prefix, selected journey regex,
complete count, restart and recursively exact current input/artifact hashes.
Recording also requires actual pagination observations and unchanged application
runtime sources. Selected desktop proof does not close other browser/device,
product/identity/source/India or full original/production gates. Recovery captures
current heads, counts and the first bounded history page; oldest-page reads are
explicitly verified by the rendered journey before restart.


The road recorder now observes a clone of each actual browser fetch response,
returns the same original response after handing off the observation, and stores
`raw_body`, UTF-8 byte count and SHA-256 in `road-http.json`. It buffers at most
2 MiB per synthetic response; this observer bound changes no application limit.
The auxiliary parsed body may round numbers; raw text is the precision evidence.
No request is refetched or replayed. Context-level initialization covers reloads
and additional editors; pending observations are drained before teardown/close.
Independent protocol response headers keep the no-store gate. Frame/method/URL/
status multisets preserve duplicate counts, and missing/extra/failed copies fail
the audit. Stream/UTF-8/size, header, drain and inventory failures use correlated
operation/stage/run/request/elapsed diagnostics with fixed safe causes. The
existing road Node model entry point includes distinct recorder stream/identity/
fault contracts. Canonical rendered-pagination recording independently verifies
all three audit files per engine/prefix, raw hashes/byte counts and completeness.
Historical missing bodies remain missing in their immutable original evidence.

The road verifier expands a resumed regression aggregate into individual domain
candidates. Each still requires recursively current inputs/artifacts/binaries;
engine/prefix/journey matching remains mandatory for browser slots. A stale road
child therefore does not force unchanged domain checks to repeat. Corrupt nested
inventory produces a safe correlated diagnostic and individual-check fallback.
