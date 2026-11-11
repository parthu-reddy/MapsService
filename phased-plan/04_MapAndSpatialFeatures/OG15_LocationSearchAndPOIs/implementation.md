# OG15 — Actual implementation

## P11-W01 inactive local search index — 20 October 2026

The bounded maps engineering slice is verified. P11-W01 and OG15 remain in
progress: admitted sources, G-SEARCH-DATA and original product/scenario gates
are open. W02–W05 are not implemented by this record. No whole-unit lessons
file is due.

This chat selected W01 while another chat implemented P09-W02. Its only exact
W01 prerequisite is P04-W04, whose locally verified acquired-object/reference-
completeness and owned feature projection contract was inspected and reused.
The owner plan/checklist/validation, maps-first tracker, shared automation rule
and OG01's actual lessons were read. OG06 is unfinished and has no whole-unit
lessons file. Work stayed in new search-index files; existing routing, app
handlers, browser, database migrations, source originals, previews and releases
were preserved. The routing chat's current task and next safe action were not
replaced. The checkpoint separately records this parallel maps slice.

Go owns `internal/searchindex` and `cmd/maps-search-index`. Preparation reuses
P04 hashing and bounded XML validation, verifies exact canary identity/name/
coordinates against source features and produces exclusive source/config/plan
files. The current adapter requires synthetic sources and cannot admit an
actual supplied extract. Deterministic plan identity covers exact source,
manifest, OSM config and search config bytes; changed input changes the release.

The reusable native command is:

```sh
python3 scripts/searchindex/probe.py
```

[SEARCH-INDEX.md](../../../docs/development/SEARCH-INDEX.md) describes the
operator commands and constraints. The tested engine is actual Nominatim 5.3.2,
pinned to the native arm64 image digest. Each candidate uses a fresh, separate
PostgreSQL 16 cluster with no application DB mount, credentials, published
ports or network. The upstream image's download/replication startup is bypassed.
An owned shell recipe imports/finalizes/freezes the native index; Python controls
fixtures and records evidence. Application services remain Go/TypeScript.

Sealing probes actual engine status and two native forward/reverse canaries,
adds only the private index's matching source/release marker and writes a real
bounded PostgreSQL dump. Readiness verifies exact inputs and dump bytes, native
database marker/version and canaries, with fixed local DB/HTTP endpoints and
no public fallback. The tested query role is read-only. Product search routes
are unmounted; the native development server is solely an isolated fixture.

[Canonical proof](../../../evidence/P11/P11-W01/manifest.json),
[passing native run](../../../evidence/P11/index-runs/20261020T133550.742465Z/report.json)
and [acceptance receipt](../../../evidence/P11/index-acceptance/20261020T133737.523343Z/receipt.json)
retain exact commands, UTC intervals, hashes, results and limitations. Eight
native inventories and five ordinary Go race methods pass. The
[full local CI](../../../evidence/P03/ci-runs/20261020T132948.606795Z/report.json)
passes 84 ordinary Go methods plus integration compilation, vet, HTTP contracts,
locked modules and client build. Its recorded code inputs still matched when
the scoped proof was recorded. No new browser result is claimed.

Two same-input preparations have identical plans. The first index release is
`sha256:2396430907b564370d5e401f654b059fde26510770d47617787735956f05ac89`.
Its actual 16,894,146-byte snapshot is
`e30aa79b4cfba82ee2fd395716e8ef74f9aa6c2a753c6730f220c6b08f2d9851`.
A changed source name gets an independent release; old queries continue during
new import, wrong-marker faults and real candidate snapshot ENOSPC. Dumps are
hashed actual artifacts, without claiming byte equality between native imports.
Restoring a dump into a new cluster preserves index/snapshot identity and reports
a distinct actual database system identifier. Restart preserves the same cluster
and skips import/schema refresh. Observed native DB stop/start and snapshot
corruption/repair both give unavailable/recovered readiness. No active pointer
is mutated.

Measured container peaks are 412,250,112 bytes for the first candidate,
245,579,776 for the second and 351,404,032 for restore, each below a two-GiB cap.
The two native data directories are 168,159,867 and 168,013,939 bytes; restore is
143,339,636 bytes. Each container has one CPU and 256 PIDs. Snapshot bytes are
limited to 256 MiB; the deliberate scratch failure uses an actual 64 KiB tmpfs.
These are tiny local fixture measurements, not national capacity or whole-host
exhaustion evidence. All owned containers were removed after log/resource
collection; their bundles and failed artifacts remain retained.

## Observed failed runs and corrections

These records stay separate from the complete passing inventory; automatic
retries are not enabled.

- [First run](../../../evidence/P11/index-runs/20261020T132411.474449Z/report.json): the reduced PostgreSQL connection budget left too few locks for native freeze's partition-table transaction. Explicit bounded lock allocation fixes it.
- [Second run](../../../evidence/P11/index-runs/20261020T132507.509005Z/report.json): the upstream image's template cluster reused the same system identifier across otherwise separate containers. Fresh per-candidate `initdb` clusters now make the new-cluster restore assertion meaningful.
- [Third run](../../../evidence/P11/index-runs/20261020T132739.403712Z/report.json): restart performed an unnecessary function refresh and exceeded the short readiness wait. Restart now uses the existing finalized index; the bounded wait is long enough to observe actual recovery.
- [Fourth](../../../evidence/P11/index-runs/20261020T132947.379802Z/report.json) and [fifth](../../../evidence/P11/index-runs/20261020T133214.769929Z/report.json) runs: SIGSTOP fault injection did not produce the intended service outage. Its root cause is unconfirmed; it is not counted as outage coverage. The final test directly observes PostgreSQL stop, failed `pg_isready`, typed unavailable and recovered native status/canaries after restart.

The first [final integrity inventory](../../../evidence/P11/final-checks/20261020T133923.622974Z/report.json)
passed contracts, doctor and execution evidence validation, then found stale
derived scenario-index hashes after the progress update. The planning guard's
disposable copy also omitted the `scripts/` directory needed by a valid existing
routing-document link. Its setup now copies that directory; no validation
assertion is removed or relaxed. The original guard source and failed output
are preserved under `evidence/P11/planning-guard-fix/` and the linked run. Only
derived traceability is regenerated; implementation documents are not rendered
over checked progress.

The [selective retry](../../../evidence/P11/final-checks/20261020T134240.063400Z/report.json)
passes all 75 plan checks and all 22 planning-guard fixtures. The original
final inventory's contract tests/check, doctor and execution-evidence validation
passes remain retained and were not unnecessarily repeated. Active releases and
recorded resources are unchanged, and no owned P11 container remains. After the
P11 record was written, the other chat independently advanced the main checkpoint
from P09-W02 to P09-W03 while preserving this parallel search record.

## Remaining gates and next independent work

Original source/product P11-T001/T022/T023/T025 acceptance stays open, including
admitted-source provenance, independent product PIN/coordinate/routing paths,
checkpointed mid-import interruption, and tile/search release-skew selection.
The embedded auxiliary country data is engine input, not official product
coverage. This work proves neither actual India coverage, source rights,
relevance, exhaustive POIs, production privileges, amd64 compatibility nor a
production web deployment. The supplemental plan remains unactivated.

Source follow-up remains parked in OG02; there is no new human action or resource
request. P11-W02 can use this verified maps slice and P07-W01 for public dispatch
and owned POI/details work under the maps-first graph. Coordinate its eventual
product endpoint composition with the routing owner. Login/session and private
search integration remain deferred.


# P11-W02 — Public search dispatch and owned POI candidate

The owning plan/checklist/validation, maps-first overrides, P11-W01/P07-W01
proof and actual completed OG01 lessons were read. OG06/OG11/OG15 remain
unfinished and have no completed whole-unit lessons. The routing chat owned
P09-W03 and then P09-W04; its main checkpoint and resources remain preserved.
No identity, source follow-up or optional supplemental work is activated.

Go owns `internal/discovery`: explicit coordinate grammar and six-digit text
PIN dispatch, bounded local forward/reverse adaptation, stable typed details,
indexed owned POI/category/bbox/metric-radius queries, encrypted query/release
cursors, deadlines/cancellation and nonqueued request capacity. Migration 0012
adds separate candidate read tables with SELECT grants and no activation or
existing-table mutation. The operator-only builder matches P04 acquired source
bytes/config/projection to a verified W01 snapshot, freezes bounded supported
coverage and preserves occupied candidates. Runtime never reads private or
ingest projections. The engineering handler remains unmounted; `content:`
returns typed unavailable under the deferred private/ACL integration.

`python3 scripts/discovery/probe.py` is the reusable native/API command.
[Current native run](../../../evidence/P11/dispatch-runs/20261020T142850.850673Z/report.json)
passes eight inventories, 30 HTTPS schema observations and both application
and raw native log privacy. The real native index and app use separate DBs in
a network-disabled 2-GiB/one-CPU/256-PID container. Test-only Unix trust permits
an actual non-superuser runtime login and is explicitly not deployment
configuration. Detailed commands, binary/source/config/snapshot/oracle hashes,
resource observations and cleanup are retained.

The standard [database regression](../../../evidence/P03/database-runs/20261020T142510.919619Z/report.json)
passes six inventories against PostgreSQL 18/PostGIS 3.6, including all twelve
migrations, rollback/drift, fixture preservation and service grants. The
[90-method local CI run](../../../evidence/P03/ci-runs/20261020T142647.983061Z/report.json)
passed for its recorded workspace inputs. Subsequent routing edits invalidate
its whole-workspace reuse, while the dedicated discovery/DB inputs remain
unchanged. The completed frozen-source closeout is recorded below.

## Preserved observed failures

- [First import](../../../evidence/P11/dispatch-runs/20261020T142118.669569Z/report.json): the authored test file placed nodes after a way; osm2pgsql rejected it. The fixture was reordered before creating a new acquired object. The failed original bytes remain retained.
- [Radius boundary](../../../evidence/P11/dispatch-runs/20261020T142204.367468Z/report.json): the independent exact-radius value and native geography differed numerically, so a nominal boundary record was excluded. The contract now specifies a 1 mm inclusive numerical allowance; unaltered distances agree within 1 mm and +/-1 cm membership passes.
- [Integration compilation](../../../evidence/P11/dispatch-runs/20261020T142500.318410Z/report.json): adding the blocked-SQL test introduced a duplicate local variable declaration. It was corrected; full integration compilation and native execution passed afterward. The first CI compile failure remains [separate](../../../evidence/P03/ci-runs/20261020T142510.921222Z/report.json).
- [Earlier functional pass](../../../evidence/P11/dispatch-runs/20261020T142646.784512Z/report.json) and [failed privacy review](../../../evidence/P11/dispatch-log-review/20261020T142850.726045Z/report.json): ordinary Go telemetry was clean, but the upstream development server logged full native URLs. The same native application is now started with access logging disabled before its first request; raw engine logs pass explicit canary checks. Earlier bytes and their narrower functional result are preserved.
- [Lifecycle invalidation](../../../evidence/P03/lifecycle-commands/20261020T143040.696145Z/report.json) and [packaging invalidation](../../../evidence/P03/repository-hygiene/20261020T143040.656126Z/report.json): concurrent P09-W04 source edits changed the captured workspace during these runs. Packaging's five functional cases passed, but neither report is accepted as current proof. No assertion was relaxed.

Full private/ACL/product/source/corpus/browser acceptance stays open. Source
effective dates and optional fields remain unknown when absent; relation
geometry is not fabricated. The metric native corpus currently uses one Indian
latitude; the second latitude and full coverage/language/confidence obligations
remain W03/original-scenario work. Missing-native-adapter independence is not
a claim of a new physical-engine outage. No whole-unit lessons file is due.

## Parallel verification harness corrections

The first [frozen-source attempt](../../../evidence/P11/frozen-regressions/20261020T143920.542727Z/report.json)
failed the existing foundation runtime-path checks because `.tools` itself was
a symlink. The corrected copy has a physical, separately owned runtime root.
The subsequent [functional frozen pass](../../../evidence/P11/frozen-regressions/20261020T144053.147401Z/report.json)
used shared package-directory links; `npm ci` followed them and emptied the
workspace's web/type-generator dependency directories. This was a harness
side effect, not a source/lockfile change. Both directories were restored with
their exact lockfiles (53 web and 33 generator packages); all five dependency
inputs referenced by accepted proof match their original hashes. The current
harness copies package bytes privately, rejects shared root dependency symlinks
and verifies unchanged shared MapLibre/AJV/type-generator canaries. Two new
automation tests exercise actual npm-ci cleanup and reject a shared symlink.
The earlier functional report is not accepted as isolation proof.

Canonical recording also rejected changed macOS `.DS_Store` directory metadata.
Only this OS-generated metadata is now excluded; source, test outputs, raw logs
and actual artifacts retain exact hash checks. No application assertion was
removed. The failed recording did not mutate canonical proofs or the checkpoint.

## Verified public maps slice and next independent work

[Canonical proof](../../../evidence/P11/P11-W02/manifest.json),
[acceptance receipt](../../../evidence/P11/dispatch-acceptance/20261020T145145.426657Z/receipt.json)
and [corrected private-copy regression](../../../evidence/P11/frozen-regressions/20261020T144722.101607Z/report.json)
record current discovery/native inputs, six current database inventories,
96 ordinary Go race methods/full CI, eight lifecycle and five packaging
checks in the archived source composition. The shared dependency canaries
remain unchanged; [restoration integrity](../../../evidence/P11/dependency-isolation-repair/20261020T144935.248153Z/report.json)
retains the preceding harness mistake and exact dependency reconciliation.
The new native run's actual container memory peak was 590,684,160 bytes under
a two-GiB cap; that is a tiny-fixture observation, not national capacity.

Only the two existing database test catalogues changed, advancing the count
from eleven to twelve and reserving version thirteen for injected failures.
The recording utility reconstructs their previous bytes and checks the exact
old hashes. Affected canonical proofs are backed up before scoped refresh;
other previously accepted inputs/artifacts remain unchanged. New migration
0012 is additive and changes no existing table, source, active pointer or
private grant. Prior native/browser results remain in their historical scopes.
The first live-workspace regression failures and the frozen harness correction
are retained; they are not converted into successful current-workspace runs.

`python3 scripts/discovery/finalize.py` records the final proof/plan/contract/
source/state checks, including the actual npm-ci isolation regressions. Full
W02/OG15/source/private/product/scenario acceptance stays open. The main routing
checkpoint is preserved; P11-W03 coverage/language/confidence is the next safe
independent search slice. Source follow-up remains parked, no new human action
is requested and no whole-unit lessons file is due.


## P11-W03 — Search coverage, language labels and interpretation

The owning plan/checklist/validation, W02 and P04-W02 prerequisites, maps-first
policy, automation rule and actual OG01 prerequisite lessons were inspected.
OG06/OG15 are unfinished and have no whole-unit lessons. The other active chat
owns P09-W05 routing UI; this work preserves its files, main checkpoint and
resources. Source follow-up stays parked and no new human input is requested.

Go now applies optional bounded language preferences to source-backed feature
labels. Exact language/parent fallback, original-name fallback, deterministic
alternate-name fallback and nonempty typed-ID fallback preserve original names,
addresses, IDs and canonical geometry. Language preference is part of the
normalized POI cursor context. Every feature page has explicit source release
provenance and interpretation: method, unassessed confidence, unverified address,
unresolved ambiguity and full canonical-geometry coverage. Reverse retains the
native nearest-suitable-source semantics and never invents address components.
Only the inactive engineering handler exposes this contract.

Coverage precedes native availability for reverse inputs. Nearby centres must
be covered; bbox queries must intersect coverage. All returned canonical
geometries still must be completely covered. Native tests independently cover
holes, gaps, inclusive edges/corners, adjacent supported-region unions, crossing
lines and polygon interior holes, release isolation, and a real native
reverse candidate outside a narrowly covered input. Independent GeographicLib
oracles check spheroidal radii at 12.98 and 28.6 degrees latitude. Explicit
coordinate/PIN postal ambiguity/coverage states and native independence remain.

Reusable native command: `python3 scripts/discoverypolicy/probe.py`.
[Current native run](../../../evidence/P11/policy-runs/20261020T154607.214563Z/report.json)
passes all twelve inventories, including the eight W02 regressions, with 43
schema-checked HTTPS responses and native/application log-privacy checks. The
network-disabled two-GiB/one-CPU/256-PID native fixture has separate index/app DBs
and a non-superuser read-only runtime. No product route, active pointer, private
read/write, actual India coverage, source rights, reviewed corpus, physical
device or production readiness follows. No browser source changed in this work;
rendered label/selection and endpoint integration remain W05/original acceptance.

Observed attempts remain separate. The
[first native run](../../../evidence/P11/policy-runs/20261020T153720.943277Z/report.json)
found that missing native availability hid an outside-coverage input; coverage
now runs first. The
[second run](../../../evidence/P11/policy-runs/20261020T153949.912629Z/report.json)
failed native sealing with SEARCH_UNAVAILABLE before W03 assertions. Its exact
cause is unconfirmed. Subsequent runs capture forward/reverse canary responses
before sealing; readiness assertions/timeouts are unchanged. The
[earlier functional pass](../../../evidence/P11/policy-runs/20261020T154217.143141Z/report.json)
retains a mislabeled raw `policy.json` field: `reverse_response` contained the
subsequent forward ambiguity response. Actual HTTPS observations and assertions
were correct. The current run preserves reverse and forward responses under
their respective labels; the earlier raw artifacts are unchanged.

The first
[private-copy CI attempt](../../../evidence/P11/frozen-regressions/20261020T154226.213398Z/report.json)
failed the pre-existing supervisor fixture: its child did not print child-ready
before the unchanged 0.8-second timeout, so the termination marker was absent.
The original stdout/stderr remain retained. The same original test passed in a
[separate selective retry](../../../evidence/P11/policy-supervisor-review/20261020T154518.817295Z/report.json).
That timing-sensitive test is unchanged. A
[second private-copy run](../../../evidence/P11/frozen-regressions/20261020T154526.783269Z/report.json)
passed full CI and all eight lifecycle functional cases, then failed its global
unrelated-container preservation snapshot. Its initial IDs include this chat's
fourth native container, whose authorized cleanup occurred during the lifecycle
run. That failure remains failed; no preservation assertion is relaxed. The
fresh run follows native cleanup. Shared regressions and canonical scoped recording are now complete below;
no current whole-workspace pass is claimed.

The fixture's political-display row is added after candidate freeze on the base
release. This is release-isolation evidence; it does not establish pre-freeze
political-source filtering/admission. The builder's product-supported-only rule
remains explicit, with actual-source/original geographic acceptance open. The
third private-copy run likewise retained a failed daemon-wide preservation
snapshot under overlapping disposable fixtures. These reports are not current
preservation passes.


The [final private-copy regression](../../../evidence/P11/frozen-regressions/20261020T155346.407370Z/report.json)
passes full CI (103 ordinary Go race methods), eight actual lifecycle cases and
five packaging cases. All captured discovery/index/postal/ingestion/database/
HTTP inputs match this workspace, and shared dependency canaries are unchanged.
Foreign routing code is certified only at its frozen composition; no current
whole-workspace or new browser acceptance is claimed. Earlier first failures,
selective retries and invalid preservation snapshots remain distinct.

[Canonical W03 proof](../../../evidence/P11/P11-W03/manifest.json) and its
[recording receipt](../../../evidence/P11/policy-acceptance/20261020T155831.976867Z/receipt.json)
retain exact inputs, commands, hashes, native artifacts, original W02 proof and
all failed attempts. W02's eight native/API inventories were rerun on the
expanded owned corpus; its scoped proof is versioned and refreshed without
rewriting the routing owner's proofs. The current native container's measured
memory peak is 599,961,600 bytes under a two-GiB cap. All owned native fixtures
are removed. These are tiny local measurements, not national capacity.

P11-W03's inactive maps/API implementation slice is verified. Full W03/OG15,
actual-source/coverage/relevance, rendered language/selection, private/product
and original scenario acceptance remain open. No whole-unit lessons file is
due. P11-W04 reviewed corpus/relevance work is the next independent search
slice; source follow-up remains parked, with no new human action requested.
The main routing checkpoint, active releases and original source documents
remain preserved. `python3 scripts/discoverypolicy/finalize.py` performs final
proof/plan/contract/source/resource integrity checks after progress is updated.


Final plan/contract/source/repository/doctor checks passed in the
[first closeout inventory](../../../evidence/P11/policy-final-checks/20261020T155934.459311Z/report.json).
That report remains failed for two distinct findings: the global execution
audit's eight concurrent routing-UI hash mismatches (`Workspace.tsx` and
`workspace.css` in P07-W01/W02/W03 and P09-W01), and an existing test runner
fixture's missing first heartbeat before its 0.5-second timeout. The search
proof's own hashes, original source documents, scenario states and active
resources/releases passed their integrity checks. Routing-owned proofs are not
rewritten by this search closeout.

The automation fixture failed again in an
[unchanged selective retry](../../../evidence/P11/policy-automation-selective/20261020T160306.155256Z/report.json).
Its [original source and exact change](../../../evidence/P11/policy-automation-repair/20261020T160418.606147Z/change.json)
are retained: only the test's startup allowance changes from 0.5 to two seconds,
with all timeout, exit-code and stopped-heartbeat assertions retained. No runner
or application implementation changes. A
[fresh eight-method automation inventory](../../../evidence/P11/policy-automation-retry/20261020T160418.661055Z/report.json)
passes after that correction. The first full and selective failures remain
failed. Application/native/regression proof is not unnecessarily rerun for this
test-only timing correction. Full current-workspace acceptance still belongs to
the participating owners; no broader gate is inferred.


## P11-W04 English-only relevance slice — 21 October 2026

The user limited this last work item to English, parked further language work,
and directed this chat to stop afterward. Source follow-up remains parked. The
future independent corpus gate is recorded in HumanResponsibility with no
immediate human request. W04 and OG15 full acceptance remain in progress;
no original scenario is promoted or whole-unit lessons file created.

Go now has an immutable operator-built `EnglishIndex` bound to acquired source,
prepared projection and sealed native index identities. An explicitly opted-in
inactive service ranks source names/state context and exact house/street aliases,
plus bounded one-edit digit-free names. Native readiness/canaries remain required;
all fetched source features still use read-only SQL and full canonical-geometry
coverage. Nil retains native ranking; product services remain unmounted. Ranking
preserves uncertainty and source attributes, does not auto-select or grant coverage,
and adds no prefix index, translation, private reads or runtime writes. The policy
and tiny index limits are documented in `docs/development/SEARCH-QUALITY.md`.

The frozen English corpus contains 38 self-authored fixture queries (12 development,
26 acceptance) in two synthetic geographies. Actual first-party HTTPS captures
compare native and tuned ranking, with 76 observations plus 44 prerequisite HTTP
observations. Fifteen native inventories pass, including all twelve W02/W03
regressions and source-context, outside candidate, native-outage and cancellation
checks. Both English geography strata pass exact/MRR/recall/typo/negative targets.
Aggregate native acceptance MRR/recall is 0.5833 and typo recall 0; the English
candidate obtains 1.0 on each fixture metric. These tiny fixture measurements are
not actual India relevance or independent review. Zero independently judged
acceptance queries are supplied; the >=1,000-query actual-source gate stays open.

The offline evaluator rejects duplicate queries/results, source/index/corpus drift,
missing observations and mislabeled typo edits. Independent expected values cover
rank-six cutoffs, partial relevant-set recall, missing/weak strata, canonical PIN
and coordinate values, outages and reviewer metadata. Twenty automation methods
pass, including twelve quality/fixture methods and the eight existing runner and
isolation methods. Existing browser code is unchanged; no new rendered result is
claimed. W05 selection/route integration remains separate and is not started.

First failures and corrections are retained:

- `quality-runs/20261020T235519.186447Z`: a concurrent area migration arrived before
  its test catalogue count was updated; ordinary discovery/index/postal checks
  passed, while the database catalogue correctly failed. Foreign files preserved.
- `quality-runs/20261020T235653.434164Z`: newly added OSM nodes were incorrectly
  appended after a relation. Native osm2pgsql rejected the ordering. Corrected
  the fixture and added an independent order/source-hash regression.
- `quality-runs/20261020T235813.892441Z`: all English capture/context inventories
  passed, but the expanded cafe fixture invalidated the earlier fixed pagination
  expectation. The shared discovery runner also changed during execution, so
  input integrity failed. Added the explicit expanded-fixture expectation and
  isolated the quality runner under `scripts/searchquality/native_probe.py`.
- Fresh `quality-runs/20261021T000224.885395Z` passes all fifteen inventories,
  metrics, schema, privacy, resources, owned cleanup and unchanged-input checks.
- Two private-copy full CI passes are retained. Both accompanying lifecycle runs
  passed all eight functional inventories but failed the final global-container
  preservation assertion when another authorized fixture was removed concurrently.
  Their reports stay failed. The selective regression runner reuses the exact
  passing frozen CI, runs packaging and waits for a stable container inventory
  before retrying the original lifecycle harness without changing any assertion.
  Exact reports and source matching are recorded in the canonical proof.

Reusable commands and canonical evidence:

```sh
python3 scripts/searchquality/probe.py
python3 scripts/searchquality/validate.py --native evidence/P11/quality-runs/20261021T000224.885395Z/report.json
python3 scripts/searchquality/selective_regressions.py --prior evidence/P11/frozen-regressions/20261021T000443.684399Z/report.json
```

[Canonical English proof](../../../evidence/P11/P11-W04/manifest.json) retains
actual commands, source snapshots, hashes, native binary/index/source identities,
first failures and selective retry reports. Exact predecessor manifests are
archived before W02/W03 scoped proof refresh; earlier failed/passing artifacts
remain unchanged. Current shared discovery/database code is compared to the
private copy. Concurrent area/routing implementation is certified only at that
frozen composition. Full product/source/private/physical-device/production and
reviewed English corpus acceptance stay open. This chat starts no next package.


Final W04 recording: `quality-acceptance/20261021T001950.114607Z/receipt.json`.
Native proof: `quality-runs/20261021T000224.885395Z/report.json`.
Current tooling/schema/oracles: `quality-validation/20261021T001920.483329Z/report.json`.
Selective shared regressions: `quality-selective-regressions/20261021T001618.431838Z/report.json`.
The exact frozen full CI has 109 ordinary Go race methods; all eight unchanged
lifecycle and all five packaging cases pass. The first recorder preparation
rejected an ancillary recorder-script hash after an audit-path repair; it wrote
no canonical/shared state. The exact earlier script bytes remain in the frozen
copy, the current recorder was revalidated and the rejection is retained with
the validation record. Runtime/native/evaluator source and responses were unchanged.
This is a proof-context repair, not another product or full-corpus acceptance.


Final audit context repair: `quality-context-repair/20261021T002307.185270Z/receipt.json`
archives the exact preceding W02/W03/W04 manifests and keeps their earlier audit
script bytes. The plan audit found missing OG15 `checklist_path` and
`resources_directory` registrations; these are now present, and the reusable
recorder writes them. The initial audit stays failed. A first metadata repair
also correctly refused two mutable audit-script artifact paths; they now point
to the exact already retained prior script bytes, while current scripts are
independently validated inputs. No runtime, native harness, query corpus,
evaluator, passing observation or original scenario changed in these repairs.
Global plan/execution results retain any concurrent OG13 checklist/database
counter-proof gaps explicitly; scoped English integrity never promotes a failed
global audit. Other source/identity/physical-device/full acceptance gates remain open.

## P11-W05 search and route selection — maps slice verified

The user requested continuation after the English W04 item. The public-map
workspace now has submit search, exact PIN/coordinate dispatch, source-backed
result/details selection, manual/map reverse lookup and the owned nearby category
subset. English-only scope, parked independent corpus/source review and deferred
identity integration remain in force. Default product services keep discovery
candidate endpoints unmounted.

`SearchPanel.tsx` and `discovery.ts` keep request generations and abort controllers,
eight-second browser deadlines, streaming response limits and checked source,
index, coverage, feature and geometry identities. Selection resolves detail again;
changed/missing/malformed details clear selection. Source text stays inert. A
covered canonical Point or an explicitly entered covered coordinate may become a
route endpoint; shapes and PINs have no invented centroid. Stop labels/IDs/releases
move with ordered stops and clear on manual edits. Requested points are shown
separately from the actual routed path endpoints. Advanced autocomplete stays
unavailable, and no query or endpoint is persisted in URLs or browser storage.

Reusable commands are in [SEARCH-UI.md](../../../docs/development/SEARCH-UI.md):
`python3 scripts/searchui/probe.py`, `python3 scripts/searchui/validate.py`, and
`python3 scripts/searchui/regressions.py`. The browser runner reuses pinned native
Nominatim/PostGIS and Valhalla fixtures, all predecessor search inventories, the
English fixture corpus, 90 routing legality cases and real rendered controls.
The two same-name source points are on the verified routing canary. Fixture
controls compile only into the owned integration test binary.

The W05 maps slice is verified below; full original scenario acceptance stays open.
First failures remain in `evidence/P11/ui-runs/`: OSM node ordering, sandboxed
browser launch and internal-network ingress. Directions observer failures remain
in `evidence/P09/directions-browser/20261021T005635.057671Z/` and
`20261021T010530.399974Z/`. A bounded next-body wait alone was insufficient on
Android; the observer now captures at the documented request-finished/body-download
boundary. The selective Android reproduction passes both base paths. Original
assertions and application budgets are unchanged; exact before/after observer
sources are retained in `evidence/P11/ui-capture-review/`.

The run beginning `20261021T011054.358497Z` started recording inputs before a final
category/address display-label edit. Its root source-integrity result is invalid
for final acceptance even if functional cases pass. Final verification must use
frozen current client bytes. Originals, active resources/releases, scenario states
and the other chat's separately verified P08-W02 area work remain preserved. Full
source/corpus, private/product, original scenario and physical-device/production
gates remain open. No new human input or whole-unit lessons file is due.

The frozen run `ui-runs/20261021T012647.798535Z/report.json` passes all fifteen
native search inventories, 44 prerequisite and 76 corpus HTTPS observations,
the unchanged English fixture targets and all 160 search/directions browser
cells. Its child proof also runs all 90 routing legality cases and three native
directions inventories. Final shared regressions pass as recorded below.

Additional retained verification events:

- Automatic approval review exhausted its quota before launching a final run.
  Nothing executed or bypassed. After the user's reset/continuation, the same
  escalated command completed normally; the event receipt remains in
  `evidence/P11/ui-capture-review/approval-quota-interruption.json`.
- `ui-regressions/20261021T013635.176657Z` passed database, exact CI reuse and
  lifecycle, then failed packaging because its own raw Git path listing exceeded
  the unchanged 10 MB source guard. The listing stays at its original path and
  hash, locally excluded like raw browser inventories. Only its exact generated
  filename pattern was added to `.gitignore`. The selective retry reuses the
  matching passes and all five unchanged packaging cases pass, including forced
  raw/secret staging rejection. No guard assertion or application budget changed.
- The policy-context refresh initially refused a historical routing manifest's
  mutable Finder `.DS_Store`. Its recorded old bytes are unavailable; this is
  explicitly retained as an incidental metadata gap. The original manifest and
  currently observed Finder bytes are preserved, and that file is excluded from
  acceptance evidence without replacing any functional observation. The passing
  context receipt is `ui-hygiene-review/20261021T014651.434826Z/report.json`.
- A separate context-staging attempt refused the policy refresh's added optional
  scenario input indexes. It wrote no new baseline or acceptance. Removing only
  indexes absent from the original rows restored every original scenario field
  exactly. Both rejected scripts/logs and the restoration receipt remain under
  `evidence/P11/ui-capture-review/`; no scenario status was promoted.

Final [canonical W05 proof](../../../evidence/P11/P11-W05/manifest.json) was recorded
by `ui-acceptance/20261021T020636.924294Z/receipt.json`. All 430 browser cells pass
(80 search, 80 directions, 120 map, 80 postal and 70 foundation), with zero skipped,
flaky or unexpected cases. Shared regressions are
`ui-regressions/20261021T014301.606990Z/report.json`; current CI passes 112 active
Go race methods plus four separately labelled historical snapshot methods. All
fourteen model methods/typecheck, database, eight lifecycle and five packaging
inventories pass. Existing source/release/resource and original scenario acceptance
remain unchanged. Forty-one affected prior proofs retain their exact earlier
manifests and receive only the supported current composition context.

The recorder also retained two rejected preparation attempts: mutable Finder
metadata in a raw directions report, then a relative baseline path where an
absolute path is required. Neither wrote canonical/shared state. Raw test reports
remain immutable; `scripts/implementation/normalize_incidental_finder.py` verifies
every non-Finder artifact, creates reviewed proof copies and freezes observed
metadata. `ui-finder-context/20261021T020428.498514Z/report.json` records those
copies, and the fresh runtime audit is
`ui-runtime-audit/20261021T020506.928614Z/report.json`. The exact failed commands/logs
are retained under `ui-recording-log/` and bound by the preservation receipt.
The actual native invocations and all functional outcomes, source hashes, browser
statistics and retained failure bytes are unchanged. W04's redundant live source
artifact was separately rebound to its identical retained snapshot by
`ui-snapshot-binding/20261021T015824.851216Z/report.json`.

Visual review `ui-visual-review/20261021T013101.270366Z/report.json` covers current
desktop/Android-emulated/iOS-emulated captures. The Android full-page repetition
has an unconfirmed cause and stays open; no clean full-page or physical-device
acceptance is claimed. Original/full source, judged relevance, private integration,
product and production gates remain open. Next is P08-W03, since the other chat's
P08-W02 maps geometry slice is already verified. No new human input, language work,
source follow-up or whole-unit lessons file is added.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J25–J36/J58: distinct-ID page bounds, exact UTF-8 byte boundary, aggregate geometry count, honest unavailable relation geometry, provenance/uncertainty/label/address/cursor checks and detail drift. Corrected self-matching lexical ID fixtures follow the existing 19-digit API.

Read owning plan/checklist/validation, exact tracker prerequisites and actual OG01
lessons; CP-001/002/005/006/007/009/018/023/026/027 apply. Coverage/preflight,
full submitted diffs, base hashes and primary corrections are retained at
`evidence/planning/small-agent-64-integration/20261026T025439.802214Z`. Most additions extend existing tests; only the distinct release
constructor contract adds a method. No unique prior assertion is weakened.

Current combined Node run passes 43 methods in 0.433 s; eight existing
Chromium/Firefox synthetic-workspace journeys pass across root/subpath
(26.283/21.317 s); current shared CI, eight lifecycle and five packaging cases
pass (84.535 s wrapper). First postal Node resolution failure is preserved at
`checks/models-first`; corrected current run is `checks/models-final`. These
are bounded model/rendered/shared results. Earlier native/browser commands and
source snapshots retain their historical scope; no new actual-source/native
engine/India/device/operator/production/original scenario result is claimed.

All 64 preparation jobs are reviewed: 60 patch jobs integrated with corrections,
J49/J64 implementation findings resolved, J63 correspondence verified and J62
already covered. Final canonical closure/metadata outcome is in the same run
folder and execution `small_agent_64_integration`. Unit/full-original acceptance
remains open; no whole-unit lessons file is due.

## Functional regional application continuation — 26 October 2026

Participating feature work is verified only within the nine-item local Bengaluru
batch. The normal Go server/ordinary workspace uses real regional source data,
exact pins and honest missing/unavailable states. Full original/source/India/device/
identity/operator/production and whole-unit gates remain open.

See OG07 implementation.md, `docs/development/REGIONAL-FUNCTIONAL-BATCH.md` and
`evidence/P13/regional-functional/20261026T081129.396771Z/report.json` for exact
commands, existing coverage/reuse, 12 native source canaries, four rendered
Chromium/Firefox root/subpath cells, restart/outage proof and retained failures.
Applied CP-001/002/006/009/012/013/018/023/026/027/028/030/031/033.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 47 to 42. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Search source/geographic admission, deferred independent actual-source English judgments, private discovery/product grants and full physical-device/original variants remain open. Further languages stay parked; the earlier Android full-page visual duplication is not silently accepted.

Coverage/reuse preflight: reuse existing proof records, frozen before/after
checklists and the unchanged dashboard binary/JS; validate all 909 decisions,
original assertion/checked-history preservation, exact evidence statuses/hashes,
current model/cache/source counts and the three existing checklist/narrow browser
cells. No new test suite, native maps build/import or whole-product rerun is
needed. Selected commands, exact input/output hashes, outcomes and retained
failures are recorded by the reconciliation verification receipt. Original
package/scenario/unit status and maps-first/identity/source/production gates
remain unchanged; no completion-only lessons file is due.

Verification of this reconciliation passes at `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`:
all 909 ledger decisions, original assertion/status/checked-history preservation,
evidence hashes/outcomes, eight existing focused Go race methods and all three
selected checklist/narrow browser cells, contracts-check, repository guard and
whitespace check. Runtime 36.334 seconds (browser 10.847 seconds); no skip, flake
or automatic retry. The exact earlier seven-cell dashboard implementation proof
is reused without relabelling its historical data/bytes. Live source counts are
827 unchecked / 895 checked across 35 owners, with 69 original packages open.
The final documentation/live closure is recorded in `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/report.json`.
Initial apply and scope-note-reference failures remain separate. No original
application scenario, phase, source admission or production gate advances.

## 27 October 2026 — acceptance checkpoint, stopped by user

P11-T002/T003/T012/T014/T015/T018 now have reviewed fixture receipts backed by 12 native inventories and 66 HTTPS observations; candidate mutation is unpublished fixture-only, not source admission. See `evidence/acceptance/session/20261027T033159.374242Z/HANDOFF.md`. Per-row statuses are recorded; final historical-proof/plan/execution integrity checks are pending. CP-001/002/006/009/018/023/033 apply. No unit closeout or completion-only lessons is claimed.

## 27 October 2026 — search stale selection and endpoint acceptance

Read owner plan/checklist/validation and exact maps-first native prerequisites, OG01 lessons and CP-001/002/006/014/018/023/028/033. Extend existing stale request with B selected as route endpoint before releasing late A, existing second-same-name path with share-safe reload, and existing actual transport cancellation with an explicit5s measurement. Reuse exact privacy/link and no-prefix-index journeys. Selected50 root/subpath cells in five profiles share live Nominatim/PostGIS plus current native directions and English synthetic quality prerequisites; reuse only the hash-verified immutable g4 graph. Expected5–9minutes, one worker/current native limits. No unrelated browser matrix, private/Java or actual language/source/India quality claim. Preflight: `evidence/acceptance/session/20261027T053759.450866Z/search-completion-preflight.json`.

First current search run `evidence/P11/ui-runs/20261027T080629.439275Z/report.json` passed the native dispatch/quality cases but failed the existing bounded-category test because this older UI wrapper omitted the shared independent bbox-area oracle added to the owning discovery runner. Reuse `scripts/discovery/bbox_oracle.py` exactly, pin its source and write its three GeographicLib fixtures into the existing acquired mount before native execution. Keep the first missing-fixture failure and area L−1/L/L+1 assertions; no SQL guard, query budget or product code changes.

The next search attempt `evidence/P11/ui-runs/20261027T080749.779657Z/report.json` passed every native search/quality assertion then its child correctly refused a stale historical archive build-wrapper input before any browser case. Thread an explicit `--archive-report` through search/directions wrappers to the child, retain full source/archive hash and evidence-root confinement checks, and use the already-passing current `20261027T075945.870167Z/build-a/report.json`. This mirrors the reviewed asset fixture reuse; it avoids another equivalent archive build and does not relabel old source proof.

### 27 October2026 — actual regional geocoder outage independence

Read owner plan/checklist/T016/T022/T024, exact current regional/search adapter
source and actual OG01 lessons. CP-001/002/006/013/018/020/023/026/027/033 apply.
Reuse existing regional lifecycle automation. The extended drill actually stops
the owned search engine: place/reverse are typed503 SEARCH_UNAVAILABLE, while
PIN/coordinate, postal, map+TileJSON and direct route requests remain successful.
Global readiness remains503 until native status/known-POI probes recover. Full
restart preserves the same regional release/service pin. Current evidence:
`evidence/P13/regional-functional/20261027T122549.806001Z/report.json`.

Two first canary failures are retained:122051 used an assumed tiles/release.json
path (404);122413 used the generic postal release_id query on the stricter
regional pinned lookup (400). Correct existing paths were verified from current
source/live metadata; no application failure or fix is inferred from those setup
errors. T022 is scoped to this real regional HTTP recovery procedure; generic
release-search fixture composition, Java/private/source/geography/operator and
whole-unit/production gates remain separately open.


## 27 October next100 public discovery follow-up

CP-002/006/010/014/039 applied. Native dispatch123011 passes eight groups with full Go closure/inert snapshots, including overlapping node/way/relation101, missing fields, unknown404 and unsupported-property400. P11-T016 recorded only in that synthetic native scope. Regional functional124809 passes five profiles: independent original hospital303924572 is actually rendered at measuredzoom19+, detail and bounded hospital inventory have identical identity/source/release/geometry and explicit incomplete inventory. P11-T017 recorded in regional development scope. Location125326 passes five profiles: denied/timeout/unavailable each followed by actual manual native search/reverse/POI/detail; P11-T026 recorded.

First failures123743,123941,124214,124453 and125107 remain under evidence/P13/phone-preview-checks. Camera animation, viewport-dependent starting zoom and volatile-body lifetime were test-orchestration gaps. Use measured camera progress and the existing immediate isolated raw-body recorder; do not weaken ID/geometry/header/privacy assertions. Clear repeated location status and require enabled control to distinguish each invocation. No admitted source, Java/private, physical hardware or whole-unit completion follows. Exact reviews/preflights in evidence/acceptance/session/20261027T093122.960964Z.

## Native discovery workload continuation — 27October2026

Inprogress. Preflight `evidence/acceptance/session/20261027T093122.960964Z/wave-17-discovery-load-preflight.json` mapsexistingcapacityfake/nativeSQLcancel/strictPOI oracles toseparateactualmixedloadperformancegap. Add1distinctnativegroup tosamefixture(8retained):5queriesperclassdense/empty/typo/reverse/nearby,8HTTPoverloadarrivalsunderactualSQLlock,4handler/2DBcaps,429/cancel/recovery/distributions andboundedhostregionalpubliccanarywhileblocked. Optionalrunnerflagownsone3sbarrierwatcherthreadandjoinsbeforecleanup; noagentdelegation. Expected90seconds; compiler2/-p2, existingfullsourceclosure. CP001/002/005/006/013/018/023/033. Smallauthoreddata/localbudgets only; ratedproduction/source/Java/fullacceptanceremainopen.


### Native continuation — 27 October2026
Mixed-load proof evidence/P11/dispatch-runs/20261027T152336.740422Z/report.json passes9 groups, five samples per dense/empty/typo/reverse/nearby class, four429/four client cancels under actualSQL lock, pool2/acquired0 recovery. Concurrent existing regional wholeprobe212.404ms under local3s bound. First missing-import compile failure152217 remains. Local fixture isolation only, not production rated capacity/source/Java/whole-unit acceptance.


### Final16 shared-wave preflight — 27 October2026
Read current common pitfalls/owning plans and existing native tests; see `evidence/acceptance/session/20261027T093122.960964Z/wave-20-final16-preflight.json` for assertion mapping, commands, runtime and scope. Extend the existing groups and reuse full immutable input closures. CP-001/002/005/006/007/013/017/018/019/022/023/024/025/026/033/036 apply as relevant. Java/source/operator and full original/whole-unit/production gates remain separate.


### Remaining-item wave result — 28 October2026
Policy192307 passes all13 native groups. Existing actual nearest-candidate coverage tests were reused without adding a duplicate suite: an inside narrow query returns an actual native outside candidate, which is excluded by result geometry; an independent TLS read remains empty. Hole/gap/whole geometry/border tests retain source uncertainty and explicit outside errors. Synthetic operator candidate coverage is not actual-source/India admission.


## 29 October 2026 — separate national search builder implementation

Read current OG06/OG15 plan/checklist/procedures, exact tracker and OG01 actual lessons; shared CP001/002/006/013/018/023/028/033/041 apply. Reuse existing regional searchindex/enginejobs lifecycle and the tested country supervisor without raising their limits. Preflight evidence/P04/national-search/20261029T010225.531074Z/preflight.json records unique coverage, serial heavy-job policy and expected runtime. Separate Go search policy/recipe/CLI, explicit search-only approval namespace, native PostgreSQL import/index/freeze/source marker/custom dump and hash sealer are implemented. All working DB/scratch remains in its new output under host-readable group20 for aggregate quota accounting. The fixed capability additions are onlyCHOWN/SETUID/SETGID; source/recipe/rootfs remain read-only and the container has no network/published port. The original source is unchanged; a verified disposable worker copy is removed only after successful dump. A raw native index remains pending independent restore/search/source/relevance/coverage admission.

First model compile failed on an unused encoding/json import; retained evidence/P04/national-search/20261029T010225.531074Z/models-first.json. Removing it yields grouped policy/recipe/snapshot/CLI race methods pass in4.394s, plus integration compilation. Three actual native fixtures (success/quota/native-start cancellation) are implemented but intentionally not executed while the approved India routing job runs. Country search approval/build/serving are absent. Native SQL/startup/permissions/snapshot semantics still require those deferred native checks; no complete or production claim. All93original procedures and350/507scoped count remain unchanged; Java unchanged.


## 29 October 2026 — first country graph result and serial search native proof

The approved country attempt finished failed after1195.614s:4,893initial tiles/19,386,624nodes/48,571,048directededges were written, then enhancement segfaulted, nativeexit139. Cgrouppeak4GiB,101,978max events, zerooom/oom_kill. Exact instruction/root cause and any relationship to cap pressure remain unknown; no automatic native retry/resume or accepted graph exists. The native fixedimage lacks a debugger, and core dumps were disabled. Read-only size inventory finds no empty/short/link graph files; it does not establish complete native graph validity. Preserve all failed data and warning lineage. Actual full-source read-only sample preparation and a distinct pinned-format edge-target inspection are bounded diagnostics; independent geometry/access/coverage/production requirements remain unchanged. Detailed outcome: evidence/P04/national-routing/20261029T003143.088100Z/country-first-outcome.json.

Serial tiny native search first run evidence/P04/national-search-native/20261029T011620.487295Z/report.json retains a parent failure at an over-small16MiBrestore fixture bound, while worker import/seal,quota and actualimport-log cancellation passed. The two-source-row dump is18,109,542bytes, cgrouppeak382,611,456bytes, import27s; successful physical DB scratch is removed after native pg_restore-list and SHA verification, failed scratch stays. Restore guard now reuses existing regional256MiBsnapshotbound plus exact independent synthetic-source SHA and <=4rows, preventing a country input. No production worker budget changed. First selective restore lacked group20 at its dropped-capability root entry; the next revealed a reverse-POI-only test assumption and cross-UID signal denial. Preserve each native report and publicfixture response. The exact original line9001 and cafe1 both touch the authored point; P11W03 contract allows a nearby source feature and never certifies a reverse address. A finite two-feature source/name/coordinate oracle retains that requirement. Signal the process as its actualPGowner rather than addingKILLcapability. Final read-only restore evidence/P04/national-search-native/20261029T011853.842890Z/report.json passes in10.023s, distinct database systemID, original source/snapshot unchanged, node1forward/way9001reverse and actualquery-rolewrite denial. No import repeated during the selective corrections. Separate country search admission/resource proposal, original-source relevance, all93original procedures and production remain open.


## 29 October 2026 — bounded diagnosis and experimental native stage isolation

Preserve the original country enhancement139failure and all17.375GiBlogical output. Pinned primary3.9.1source was inspected: it supports end=build/start=enhance and writes/reads the required OSMData dictionaries only at the earlier stopping boundary. The original failed monolithic attempt has no certified resumable dictionary state and is never resumed or modified. Separate-process preparation/enhancement withoneCPUis implemented behind an explicit optional policy field. This is a pressure/state hypothesis, not a confirmed native crash fix. Scoped models/CLIs pass in5.106s; only the new split_successnativecase runs in11.305s and allgraphfileSHAs/manifestmatch the original tiny ordinary graph exactly, with four195mprofile routes still within independently authored190–201mbounds. Newrecipe/binary/policy/resources and concrete31GiBwork/8GiBreserve/90minproposal are prepared; retrydecision is missing and no countryretry starts. Currentfull13CIis running once after source/testimplementation freeze.

Read-only failedgraph diagnosis checks all4893headers/files,48,571,048directededge targets and19,386,624node edge/adminreferences; zeroinvalidreferences found in23.070s. It checks a particular dereference hypothesis and byteidentity, not full native semantics or the faultinginstruction. First target-only19.455sreport remains distinct. Four pure layout/reference tests use independent bitfields plus the existing832bytenative fixture; no graph reconstructed.

Source-only oracle attempt1hit250000retained-nodebound after116.040s. Reducing public samplewindowskeptthebound but attempt2exceeded240swall+5sgrace, without completing a corpus. Bothfailuresremain, with no nationalQApass. Sourceengineer now emits bounded atomic public progress and stops onceall4road/searchwindowsaresatisfied, still recheckingexactoriginalsourcehash andfileidentity. Twelve source/output/binarymodels pass in0.199s; thisfuturecodewasnotusedto relabelthefailednationalpasses. A later fullsource sample attempt needs a new recorded runtimepreflight/grace and remains sample-only.

Searchparentcancellation adds a distinct actualSIGTERMproof after nativeimportlogbarrier: exit130/interrupted, no newcontainersremain and every pre-existingcontainerID remains,9.821s. The runnerreconcilesonlyexactnewfixturepinswhenGo exitsbeforedefers; faileddataremain. ThisextendsRunSearchcontextcancellation ratherthanduplicatingit. Current evidence evidence/P04/national-search/20261029T010225.531074Z/parent-cancellation.json. Wholeunit/original93/productiongates remainunfinished; no completion-onlylessons or Java changes.


Final grouped shared CI `evidence/P03/ci-runs/20261029T012944.902160Z/report.json` passes all13gates; allcurrent542recordedinputhashesmatch. Retain selective actual tiny CLI telemetry failure/canonicalfixture-path retry (`stage-isolation-development/source-telemetry-models.json` and `source-telemetry-canonical-retry.json`); no product symlinkguard relaxed. The corrected originalsource sampler now has a fresh read-only600swall/30scleanupgrace preflight based on the observed240stimeout, oneparserworker andunchanged250000nodebound. Its result remains pending; no failed pass is promoted. Country native retry decision remains pending.


Source-sampler progress correction has an explicit source-only600second/oneparserworker/250000retained-node preflight at `evidence/P04/national-routing/20261029T003143.088100Z/source-oracle-progress-correction/preflight.json`. This replaces no native build approval and no earlier failed result. Exact source code/lock snapshots and raw command output remain beside it. The correction records progress and early termination; it does not claim a complete source scan from a satisfied sample corpus.


## 29 October 2026 — original-source sample lookup correction completed

The600second source callback pass reached240,434,517nodes before ways, then cancelled with finiteCANCELLED_OR_DEADLINE after605.774s; it retained atomic progress and partialpublicpointobservations. Preserve this additionalfailure. Code-owned native ID filters replace callbacks across every original node: four sealed-MVT tile lookups select only96candidateoriginalwayIDs, and independent raw PBF waytags/references plus789originalnodepositions create16public routingcases in19.546s, peak497,975,296bytes. Every expectedcoordinate/tag/distance/wayID is checked against originalPBF, not display/nativegraph geometry. Candidates selectedfromdisplay cannot detectdisplayomissions or establish geographic completeness; actualroutegraph andcanonicaldata are never derivedfromtiles. Preflight/twoindependent nativefiltermodelcases/current14methodpass:evidence/P04/national-routing/20261029T003143.088100Z/indexed-source-samples. OriginalsourceSHA verifiedbefore/after; completecorpus/hashandoriginalexcerptsretained. No country graph/indexQAoradmission has passed.

For search, reuse15alreadyrecordedexactoriginalOSMpoint/name/positioncanaries, includingDelhi/Mumbai/Kolkata/Chennai. Their recordedsourcecanaryhash andall16priorQAinputhashes match; no PBF/display reparse. First reusecheck wronglyexpectedgenericpassedstatus; retained actualpassed_native_archive_semanticsstatusandcorrected metadata-onlyretry. This is a sourceexpectationpool, not an actualNominatimresult/relevance/reverseaddresspass. evidence/P04/national-search/20261029T010225.531074Z/reused-public-source-canaries/report.json. Current sharedGo/web13CIinputs remain unchanged; source engineeringextension runs itsaffected14methods without repeatingnativeworkers/browsers. Retryoperator decision stillmissing.


The final current-metadata check refused `scenario_coverage_report_source_hashes_current` after checkpoint metadata changed. Retain `indexed-source-samples/final-integrity/0.stdout` and first-failure.json. Rebuild only the derived scenario coverage index before the selective plan/guard/whitespace retry, following CP007; original scenarios/acceptance documents remain unchanged. No application/native regression is repeated for this metadata dependency.


## 29 October 2026: national search next-priority preparation

The human requested completion of nationwide core search next. Owning preflight: `evidence/P04/national-search/20261029T050741.556393Z/preflight.json`. Applicable CP-001/002/006/007/009/018/023/028/033/041: preserve original native/failed proofs, bind actual source identities rather than tile/centroid output, inspect canonical file roles before reading, and keep the country import gated. The existing builder/full recipe, tiny native import/quota/cancel and new-cluster query-role checks are reused by exact hashes. New implementation adds a read-only Go CLI resource/source preflight and a separate original-source native QA command; no country import, serving pointer or UI capability is activated. New assertions extend the existing Go policy/CLI suites; Python adds a distinct source-result identity oracle. One shared CI follows grouped implementation/model verification. Current8country-routing browser cells are reused because no browser/HTTP serving behavior changed. Default32GiBwork+8GiBreserve cannot fit the observed28GiBfree; a separate19GiBcurrent-disk policy is a bounded candidate, not a measured national capacity or approval.

Grouped results:19national Python models and affected Go race packages pass; all13sharedCI gates pass at `evidence/P03/ci-runs/20261029T051426.495649Z/report.json` with 554current input hashes independently rechecked. Both actual preflights rehashed the1,711,013,503byte original and exact recipe. Default32GiBwork+8GiBreserve is short; the19GiBwork+8GiBreserve candidate has no technical preflight blockers. The original policy is unchanged. First new Go fixture failed the existing output-parent overlap guard; inputs/outputs were separated without weakening it. A host-Python inventory then lacked osmium; the selective retry reused `.tools/pyosmium/bin/python` and its pinned parser without installation, rerunning only the failed/unexecuted stages. Native execution/recipe fixture hashes remain unchanged. No country import/restore/serving/PIN completeness or original scenario completion is claimed. Exact pending command, source/native QA tool and operator proposal: `evidence/P04/national-search/20261029T050741.556393Z`.


29October2026 measured continuation: The human approved the19GiBcountry search attempt; it stoppedafter609seconds withJOB_DISK_QUOTA duringnodeimport, beforeindex/snapshot, withnoobservedOOMkill. The human then explicitly approved retirement ofonlyits19.1GiBnonresumablework andone32GiB/4GiBRAM/2CPU/8GiBreserve/90min retryconditionalon40GiBfree. All1,417scratchfiles were hash-audited before that exact retirement; originalsource/logs/failure/exit/approval/pins remain. Read-only AppleVMcachedhandles initially retaineddiskallocation, withnorunningownedbuilderormount. Explicitlyapprovedone-timeDockerrestart thenrestoredall7existingMapscontainers, verifiedsamepin/routewalk,regionalsearch/previewandfreedabout45GiB. The fresh40GiBgatepassed andtheone32GiBretryisrunning. No furtherimport/retry/resourceexpansion orproduction/countrysearchactivationisinferred. Currentauthoritativeprogress: `evidence/P04/national-search/20261029T050741.556393Z/current-summary.json`. No unchanged heavybrowser/native/CIsuite is repeated duringtheimport.


## 29 October 2026 — inactive country-search serving preparation and measured import stop

Applicable CP-001/002/006/007/009/018/023/027/028/041 and coverage review: `evidence/P04/national-search/20261029T050741.556393Z/country-search-serving-preflight.json`. A new Go read-only adapter binds sealed build/dump/recipe/native proof, an independently restored database/source marker and original-source QA before and after queries. Native geometry retains typed OSM identity; a way/relation representative point cannot become a canonical route endpoint. The optional loopback-only composition leaves Bengaluru search unchanged unless a verified country provider is explicitly configured. OSM postcode observations have a separate local response and incomplete-coverage disclosure; they never masquerade as official postal-directory entries or boundaries. Existing nearby POI ownership remains regional. No provider is activated.

The existing country/configuration/discovery suites are extended rather than duplicated. New adapter models cover the distinct source/system/read-only-role fence, native outage, immutable file roles, centroid refusal and safe finite diagnostics. First web compilation rejected the invalid attempt to reuse a PostalCode source-kind enum for OSM observations; its logs are retained. The corrected response is separate from PostalCode, and the grouped affected Go race, Node and web-build retry passes: `serving-models-contract-retry.json` beside the preflight. Synthetic models do not prove a native national index. The actual approved32GiBimport stopped with JOB_DISK_QUOTA after2256seconds while clustering place, before an index/snapshot. Native was still running before supervised cleanup; its captured exit0 is not successful completion. About32.05GiBlogical failed output is retained, with no further retry or deletion authorized. Original input and all7existing containers remain.

Serial required verification preflight: `post-import-regression-preflight.json`, expected about300seconds for the existing8root/subpath Chromium/Firefox journeys and13sharedCIgates. Exact-user private-destination refusal/unchanged stops and explicit public-road success extend the existing country journey. Unchanged native import/restore fixtures and16source route samples are reused by exact hashes. Final historical preservation and metadata/contract integrity follow grouped source verification; no original scenario pass or whole-unit completion is inferred.


First post-import lifecycle invocation was sandbox-refused at the existing ps ownership gate before stopping anything; the host-permitted selective invocation reloads successfully at `evidence/P13/regional-lifecycle/20261029T070417.460920Z`. Browser root then found the existing inherited6000msforwarder cutoff for a country route. Retain all failure artifacts at `evidence/P13/regional-functional/20261029T070430.819385Z`; CP040/018 correction gives only country graph forwarding25000ms, leaving actual18second native/22second UI deadlines/assertions unchanged. Selective failed/unexecuted browser root/subpath and shared CI follow without another app reload.


## 29 October 2026 — grouped source and rendered verification passed

Current source verification:8/8root/subpath Chromium/Firefox cases pass at `evidence/P13/regional-functional/20261029T070724.067619Z/report.json`;13/13sharedCIgates pass at `evidence/P03/ci-runs/20261029T071011.437916Z/report.json` with 558source hashes. Exact requested private-road destination is refused with the clear access message, requested inputs stay unchanged, and the explicitly chosen public destination renders a source-guarded route. Existing interstate, country/regional switching, postal/regional search and both URL bases remain covered. Retain the initial forwarding timeout, sandbox process/browser refusals and selective retries separately. No product deadline/assertion/source-access guard was relaxed. The optional country-search adapter stays inactive because no usable native index exists. Both full-country import quota failures remain; original350/507scoped acceptance and all93Maps procedures are unchanged. Final exact-history and plan/execution/contract/guard checks: `evidence/P04/national-search/20261029T050741.556393Z/final-current-checks/report.json` (pending at record creation).


## 29 October 2026 — resume the 93 Maps procedures

User requested continuation and completion. Preflight/coverage mapping: `evidence/acceptance/maps93/20261029T102726.387626Z/preflight.json`. Read owning plan/checklist/validation, exact P04/P11 prerequisites, completed OG01 lessons, selected source roles and current source. Applicable CP-001/002/006/007/018/023/033/041. Group compact place-source inventory and a separate original PIN-directory adapter before shared verification; existing national basemap/routing and all first failures remain. Actual country source/build admission, original procedure completeness, Java and deployment gates stay explicit. No new national native import starts from the prior exhausted approvals.

Grouped source/model checkpoint: `evidence/acceptance/maps93/20261029T102726.387626Z`. The selected original CSV reuses `ingestion.VisitPostalDirectory`/`PostalOfficeFromRow` rather than a second column parser;165,627distinct rows/19,586PINs are retained. Exactly230invalid coordinate pairs are absent from the read model, with original source row IDs and unknown status preserved; no active-office or polygon claim. The approved compact source pass writes311,001original named nodes/38,113,875bytes and exactly matches prior inventory SHA e89116eb59d47827b4b44f866e3baddba35b3b250c4845e61568b65ee60dad45. Actual read QA passes20original city-ID/name/point cases in1.392s,127,004,920-byte heap. First canonical-temp fixture failures and ten literal punctuation-name refusals remain separate; names are retained and punctuation-only labels get no invented text tokens. Focused adapters/startup and30existing browser models pass. Isolated root/subpath Chromium/Firefox verification follows; no serving or original procedure promotion yet.

Final local result: `evidence/acceptance/maps93/20261029T102726.387626Z/completion-summary.json`. Full12case matrix `evidence/P13/regional-functional/20261029T105038.662053Z/report.json` passed at its retained source closure; after the JSX-only PIN source-label correction, four affected current cells pass at `evidence/P13/regional-functional/20261029T105849.164310Z/report.json`. The current actual binary matches the verified candidate exactly; index.html and every referenced candidate asset match, while19older unreferenced web assets remain retained separately. Active HTTP verifies20original city ID/name/points plus independent110001/560001source-office rows, unknown status/missing geometry, negative queries, regional Canara search and stable pin. Actual local switch: `evidence/P13/regional-lifecycle/20261029T110020.952427Z/report.json`. No source/whole-unit/original procedure is promoted;350/507scoped passes and all93Maps obligations remain.


## 29 October 2026 — actual missing source-detail recovery

Read owning plans/checklists/validation, OG01 lessons and CP-001/002/006/007/018/023/033. Assertion/reuse/runtime preflight: `evidence/acceptance/maps93/inspector-gap-20261029T120527.231480Z/preflight.json`. Extend the existing source/PIN journey and existing discovery stream/privacy model; map actual regional FEATURE_UNAVAILABLE to an explicit source-index unavailable state. Render a real missing typed ID and stale index link, clear any search endpoint, then recover by ordinary search. No fixture response is substituted; absence is not proof of deletion. The complete P06-T021 same-number/deleted-source procedure and source/Java/whole-unit gates stay open. Verification results follow.

Four current Chromium/Firefox root/subpath source/PIN cells pass at `evidence/P13/regional-functional/20261029T120608.132172Z/report.json`; all14sharedCI gates pass at `evidence/P03/ci-runs/20261029T120732.121988Z/report.json`. Actual absent-ID response is404FEATURE_UNAVAILABLE with fixed safe text, stale index clears selection, and ordinary Mumbai search recovers. Bound current source/artifact proof and active binary/referenced-asset comparison: `evidence/acceptance/maps93/inspector-gap-20261029T120527.231480Z/completion-summary.json`. No full P06-T021 promotion or deleted-source claim.


## 30 October 2026 — OG09 original inspector participation

Reviewed OG15 plan/checklist/validation and existing typed-detail/native-discovery/model suites before shared UI/source validation changes. Nullable name/category type and finite source-derived category limits now prevent malformed detail fields reaching the renderer; unknown source names/addresses remain explicit independently of fallback search labels. Existing discovery tests are extended; current native proof passes9groups/55schemaHTTP. OG09 owns the single complete P06-T021 receipt and58cell browser matrix; no OG15 original scenario or sourceadmission is promoted. CP-001/002/006/018/023/033 apply. Commands/hashes/first failures and full limits: `evidence/P06/inspector-acceptance/20261029T223722.133080Z/feature-inspector-report.json`.


## Original18 procedure checkpoint — 30 October 2026

Targets owned here: **P11-T001, P11-T004, P11-T005, P11-T007, P11-T010, P11-T023, P11-T025**. Current real Nominatim/PostGIS/HTTPS verification passes18distinctnativegroups, all38existingcorpusqueries and exact142input/213artifacthashchecks. Two actual place=town nodes in different fixture states, one-edit/state-qualified ranking, addressed/unaddressed/pond reverse and malformed native identity refusal are covered. Native country reference fallback without an OSM ID now yields no invented owned feature. All source/corpus judgments remain explicitly self-authored; source admission and independent English quality remain open. The older wrapper now uses the existing bbox-area oracle, actual source closure, cancellation supervision, unique owned teardown and verified successful executable retirement. Affected current composed/native and shared CI gates remain unfinished.

Applicable shared pitfalls: CP-001/002/005/006/007/009/018/023/033/037; source roles and original procedures stay unchanged. Coverage/runtime preflight, first failures, exact commands/hashes, host resource snapshot and remaining criteria are retained in `evidence/acceptance/next18/20261030T040914.109098Z`. Heavy suites remain serial. Current measured host pressure (load above150 and approximately13GiBswap at the first snapshot;16GiBphysicalRAM) stopped further heavy execution; it is an environment observation, not proven causation for the earlier native readiness refusal. The cancelled fixture removed only exact owned resources and preserved all7pre-existingcontainers. No new original acceptance pass, whole-unit completion or lessons file is claimed.


## Original 18 acceptance reconciliation — 30 October 2026

P11-T005 and P11-T023 now pass their complete declared local procedures. Actual reverse source fixtures preserve unknown-address/confidence/provenance semantics. The compiled last-good native index serves 63 unchanged queries during an observed candidate import kill, fresh attempt 2 and actual bounded ENOSPC; all 55 user-table hashes remain unchanged. P11-T001/T004 source admission, T007 protected composition, T010 independently judged admitted-source English corpus and T025 full skew chain remain unfinished. No synthetic quality or source admission is claimed.

Commands, independent criteria reviews, input/artifact hashes and all first failures: `evidence/acceptance/next18/20261030T040914.109098Z/current-acceptance-summary.json`. Current search report `evidence/P11/quality-runs/20261030T042559.381846Z/report.json`; current composed object/outage/candidate proof `evidence/P13/release-composition-runs/20261030T052731.379584Z/report.json`; actual candidate report `evidence/P11/active-index-recovery/20261030T052928.805582Z/report.json`; actual rolling proof `evidence/P13/upgrade-native/20261030T051415.199313Z/report.json`; current shared CI `evidence/P03/ci-runs/20261030T053030.495824Z/report.json` passes 14/14. Canonical receipts snapshot mutable Markdown before these notes; historical input closures are rebound to exact old bytes. CP-001/002/005/006/007/009/018/020/023/033/037 apply. Heavy suites remained serial; existing fixtures/helpers/case inventories were extended or reused. The initial host-pressure interruption and later failures remain retained separately from successful retries. Subsequent current bounded runs passed without changing product limits; no host action is outstanding. Batch counts: +5 originals, 363/507 scoped, 24/168 delivered, 13 of this original 18 remain. No whole-unit completion or completion-only lessons file is due.


## 30 October 2026 — P11-T025 full skew continuation preflight

Read owning plan/checklist/validation, original complete criterion/dependencies, existing inspector/model stale/cancel/source checks, release composition/binding helpers and OG01 lessons; CP-001/002/005/006/007/009/018/023/029/033/037/040 apply. Resume scope and exact before-edit source snapshots: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z`. Extend the current release composition with two actual separate Nominatim/PostGIS namespace snapshots S1/S2, source XML changed/deleted identities and an explicit 86400second skew review bound to manifest. The actual retained T2native archive source SHA equals S2 source bytes; no rebuilding unchanged tiles/graph is needed. Each adapter binds actual index/read-model provenance. The rendered focused journey holds an actual S1 detail request while S2 publishes, verifies retained detail+endpoint, explicit stale/missing refusals on reload, then an ordinary fresh S2 selection. No response substitution or state injection. Native services are local fixtures; no source/admission, private Java or production scope is advanced. Source-only build/DB model gates share fixtures; one Chromiumroot journey and final14gateCI follow, serial heavy execution. Two sequential tiny imports expected<2min plus composedbrowser~2min; worst live envelopes2x2GiBsearch+512MiBgraph+256MiBMartin within existing8GiBDockerVM.


## Original18 complete procedure review — 30 October 2026

P11-T025 now passes: Complete declared local permitted search/tiles skew procedure on two actual separately imported/sealed/restored native Nominatim/PostGIS indexes: immutable S1 changed/deleted source bytes, T2 archive independently bound to exact S2source SHA, explicit86400secondskew review bound by manifest hash and actual adapter compatibility. Real rendered S1 detail request spans active publication switch and retains original source/index/geometry/endpoint; fresh S2 client explicitly refuses changed-index and absent deleted identities, and ordinary fresh S2 search selects exact new source coordinates. Native read models, retained graph/tile adapters, real release pool, pin headers/credential stripping and graceful peer cleanup pass;1exactChromiumcase/112credentialfreepublicrequests/14CIgates. Synthetic source review is honest; no source/India/privateJava/production admission. Exact criteria/hash review: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z/reviews/P11-T025.json`; canonical: `evidence/P11/P11-T025/manifest.json`. All first failures remain retained; no unique assertion, public time/capability/source/production gate was weakened. SharedCI14/14: `evidence/P03/ci-runs/20261030T070120.534035Z/report.json`. Current count365/507scoped,26/168deliverycomplete,142unfinished=78Maps+61Java+3language. The original18batch has7complete/11unfinished. CP-001/002/005/006/007/009/016/018/023/029/033/037/040; no whole-unit completion or completion-only lessons file is due.


## 30 October 2026 — remaining actual-source review preparation

The source owner completed bounded read-model/original-PBF consistency review
without importing or activating another index: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/source-review/report.json`.
362,317feature rows,48,045independent original-point/tag comparisons and32draft
structured-address review candidates are source engineering support. P11-T001/
T004 source/index admission and actual structured-address browser acceptance
remain unfinished. The32candidates are not independently judged corpus queries;
no P11-T010quality count or source admission advances. Java changes are owned by
another agent; exact required output is the detailed Java handoff.


### Native address observations — 30 October 2026

The read-only existing local native index answered64source-derived requests in
6.630seconds.32exact house/street requests retained22expectedsourceIDs and10empty
responses;32street-only queries did not return the particular addressID. These
are unjudged observations, not a recall score or permission to replace an ID.
The native search source/dump were rehashed after queries and remain unchanged.
No source/index publication, actual admission, Java operation or original
procedure closure occurred. Exact responses and expectedIDs:
`evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/source-review/native-addresses/report.json`.


## Next nine readiness and coverage review — 1 November 2026

Batch: `evidence/acceptance/maps-next-nine/20261101T073038.306428Z/batch-preflight-plan.json`. Full original procedures and exact dependency edges are frozen in `execution/CURRENT-BATCH.json`; preflight passed. CP-001/002/006/007/009/018/023 apply. Existing search native same-name/state/one-edit cases already cover ordering, identity, caller-bias refusal and uncertainty. The new single rendered case covers the distinct missing no-auto-selection journey and displayed source/state context; reuses existing search helpers and native fixture, one Chromium project only. Existing body/area abuse tests cover byte boundaries and compression; extend the native area suite only for actual ingress/direct-service, complete persisted-state invariance, pre-identity/pre-SQL refusal and retained heap observations. Preserve source snapshots before edits. Native suites remain serial, expected 2–8 minutes each; one shared CI after grouped edits. No rated/soak, current Java authority or operator deployment pass follows. Other selected originals require criterion-specific readiness review before execution; structural preflight is not proof that prerequisites are satisfied.


## Next-nine criterion checkpoint — 1 November 2026

Five original passes are recorded: P11-T010/P15-T006/P15-T017/XC-T004/XC-T011. The nine-target delivery is still unfinished: P14-T019/XC-T022/P15-T015/P15-T021 require the actual other-agent Java contract and protected composition, as specifically evidenced in `evidence/acceptance/maps-next-nine/20261101T073038.306428Z/remaining-four.json`. There is no blanket actual-source/staging/physical-device hold on the verified local procedures. Complete per-criterion review, current source/artifact/native/browser identities, all first failures, selective compile and historical preservation are in `evidence/acceptance/maps-next-nine/20261101T073038.306428Z/HANDOFF.md`. Counts387/507,48/168delivery,56Mapsremaining; no whole-unit or production acceptance. Shared gates use one exact scoped integration-compile refresh after the final integration-only assertion, not an unchanged full rerun. No unit lessons file is due.


## Resumed source review / actual bounded DEM — 2 November2026

Targets owned here: P11-T001, P11-T004. User explicitly resumed source reviews;
identity/gateway work and long validation remain deferred. Current source-role
selection, original data and first failures are retained.

Still unfinished: P11-T001 — Existing actual Bengaluru12MB source/index receipts are supplied, but exact OSM/search source-use/admission decision remains missing. This local original does not require a new national import. Actual current lifecycle validation remains after that source gate.; P11-T004 — Admitted local search source and independent case-specific place/structured-address expectations are absent. Three actual place canaries do not close full exact/partial structured-address selection. No extra1000-query/national requirement is invented for this original..

Actual source/quality review, exact commands/tool/input/artifact hashes and
complete criterion reviews: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z`. CP-001/002/005/006/007/009/012/018/023/033/040/042/043 apply. Existing fixture/oracles were
extended, not weakened; no alternate postal parse, duplicate upload, national
build or source-manifest production promotion occurred. Shared14CIgates are an
exact-current composite:73passingracepackages before the retained120stimeout,
only unfinishedreleasepool rerun, then four remaininggates.74testpackages and
20no-default-testpackages accounted. All first failures remain distinct.

Full work-package/unit/dependency/source/operator/identity/production gates stay
open. Do not create completion-only lessons before full unit acceptance.


## 2 November2026 — approved actual local search continuation

All six remaining source originals remain in scope: P01-T013/P15-T022, P07-T030,
P09-T030 and P11-T001/P11-T004. This unit is currently executing the two local
search originals. The exact user replies separately approve the retained local
OSM/index use and the four frozen source-backed place/address expectations.
Decisions are in HumanResponsibility/resources/local-search-source-use-decision-2026-11-02.json
and local-search-case-review-decision-2026-11-02.json; no application role/grant,
national/production admission or separate1000-query quality acceptance follows.

Complete original criteria/dependencies, existing test/assertion mapping, source
and resource identities, failed attempts and current affected verification:
`evidence/acceptance/local-search-source/20261102T144042.512580Z/implementation-preflight.json`.
CP-001/002/006/007/018/020/023/028/033/037 apply. Existing synthetic index gates
and native engine helpers remain unchanged. One source-gated actual-case journey
extends the existing regional E2E suite at root/subpath, reusing its recorder.

Observed real startup cleanup panic: a failed *RegionalDevelopment constructor
was assigned into a non-nil interface. Preserve native-first/application.log;
only assign the interface after success. The actual negative startup check now
returns the structured native_graph failure without a panic. Current local
source metadata also carries its reviewed lineage date and real coverage bounds;
old manifests retain an explicitly unknown date.

The read-only graph answered inside its isolated network while host publishing
was unreachable. The diagnostic is retained. The new local transport bridge
forwards actual native GET/POST body bytes; all native engines use network none.
Broad bank-name searches also exposed an invalid harness assumption about a
particular branch staying in every50-result cutoff. Preserve the failed response;
last-good invariance now uses three exact source IDs/native DB identity, with
forward-name canaries separately source-centred. No relevance score is invented.

Execution remains in progress here; no new original or whole-unit pass is claimed
until the original procedure review and required shared checks finish.


## Original local search acceptance completed — 2 November2026

**P11-T001 and P11-T004 passed: +2 originals,402/507scoped passes,63/168delivery
originals complete;105unfinished including41Maps.** Canonical records are
`evidence/P11/scenarios/P11-T001/manifest.json` and `P11-T004/manifest.json`.
The four other requested source originals remain visibly unfinished in
`evidence/acceptance/local-search-source/20261102T144042.512580Z/CURRENT-RUN.json`.

Fresh12MBcandidate import completed130.17s under2GiB/1CPU; observed peak1,312,563,200
bytes. The separately truncated32byte owned candidate failed natively, while
last-good native system ID/placex observations and three pinned typed source
records stayed unchanged. Readonly inputs, disjoint native writable storage and
network-none/default-route absence are evidenced. Actual Go capabilities expose
owned index/source identities, real local footprint and18October2026lineage date.

Four separately user-reviewed cases pass via ordinary rendered controls at root
and/maps-service/Chromium: two complete browser journeys, eight path/case
assertion groups, zero skips/flakes/unexpected failures. Exact source geometries,
labels/date, explicit selection and displayed camera centres are checked. The
first same-name hospital is deliberately not silently selected. A real camera
clamp bug shifted its valid southern-edge location by~0.006116degrees: the
actual-regional camera now clamps centre coordinates, preserving its supported
footprint and keeping synthetic/national constraints unchanged. Out-of-coverage
centre rejection also passes. CP-039 applies alongside prior pitfall IDs.

Shared14gates are a source-verified composite: fresh all-map model tests,27race
methods across4actual default importers,5integration-tag package compilation,
vet, HTTP contracts, locked types/web build, E2E compiler, repository guard and
doctor; unchanged foundation/module/other terminal package proof is reused by
hashes. The first integration-only vet-selection refusal is retained separately;
test imports now affect their tests without propagating as production changes.

First startup panic, internal-network host reachability, bank-name cutoff,
zero-test filter, response-body recorder failure, intermittent native transport
and edge-centering failure all remain distinct with source snapshots. The
completed actual native lifecycle is reused after exact data/native/Go hash
checks; controller/transport/browser versions are explicitly archived and
refreshed. No failed enclosing run is called wholly passed. Existing recorder
bodies are reused instead of late browser response reads (CP-014).

Exact source/approval/commands/artifact identities and complete original reviews:
`evidence/acceptance/local-search-source/20261102T144042.512580Z/local-search-acceptance.json`, `reviews/`,
`shared-current/shared-checks.json` and `edge-selection-fix/report.json`. The
successful runner removed its owned copied bundle/index/web/binary scratch and
all native fixtures; failures/source uploads/index originals/evidence remain.
No whole-unit lessons or global source/production admission are created.


## Boundary consumer and real-map cleanup — 3 November 2026

Completed the independent Maps boundary lookup consumer using the existing
permission-aware areas/at-point API. Coordinate search, reverse lookup and actual
map clicks supply explicit points; repeated identical points get new request
epochs. All permitted matches remain separate, bounded pagination is explicit
and no first row is presented as a unique address. Names are loaded only after
explicit selection and current-resource checks; the existing summary API still
omits private documents/names/geometry. Private results are cleared on query,
account or authority changes; cancelled/stale responses cannot restore them.
The consumer checks strict string IDs/revisions/continuations, a64KiB response
budget and private/no-store. Public URL/view state is unchanged.

Extended the existing owned browser fixture with a real pinned MapLibre canvas
and the existing guarded worker transform, retaining mocked API transport.
Source-feature and independent PNG pixel assertions cover area/route/road
overlays before/after repeated style reconstruction and revocation; private
sources cannot reappear on another style load. Earlier null-map results remain
historical. See `evidence/acceptance/boundary-map-workflows/20261103T123840.865864Z/CURRENT-RUN.json` for current root/subpath browser inventory,
affected67distinctclientmodels, backend race/contract checks and visual review.
The native at-point/ACL proof is reused only at its explicitly verified owning
source/artifact scope; later diagnostics changes have separate current checks.

Read owner plans/checklists/validation, OG01 actual boundary/oracle lessons and
CP-001/002/006/007/012/014/018/023/033/037/042/044 before implementation. Coverage
selection and exact dependencies are preserved in the delivery preflight. Both
requested Maps items are completed only after their final verification; actual
Java-derived ingress/native-browser composition and full original P11-T007,
P12-T002 and XC-T022 assertions remain pending. No whole-unit closeout,
completion-only lessons, source admission or production readiness is claimed.

## 4 November 2026 — paired postal and permitted area lookup (in progress)

P11-T007 requires point search, reverse and map click with distinct postal and custom coverage results. Read the current OG15 plan, checklist, procedure and exact P11-W02/W03 predecessors, including the existing native postal lookup and protected area point evidence. CP-001, CP-002, CP-006, CP-018, CP-023 and CP-044 apply. The [preflight](../../../evidence/acceptance/five-hour-maps/20261103T192905Z/paired-boundary-preflight.json) maps current and new coverage. Use the existing postal API and current area authority adapter.

### Paired exact public postal and protected custom-area lookup verified on 4 November 2026

Browser selection, reverse and map click passed with separate results. Stale replies, inconsistent and incomplete postal results, and public availability after sign-out were covered. A targeted native postal explorer and owned PostGIS handler passed separately. The integrated actor variants of P11-T007 remain open. [Run report](../../../evidence/P07/explorer-fixture-runs/20261103T210717.530709Z/report.json).


## P11-T007 original boundary ambiguity completed — 11 November 2026

Resumed batch `20261107T122753.264618Z-maps-boundary-ambiguity` in the permanent
`/Users/parthureddy/Documents/MapsDependenciesClones.nosync/MapsService` clone.
The `.nosync` clone root is mandatory for future work; the non-`.nosync` path is
not used. MapsService.nosync supplied only the pinned cloudflared 2026.10.4 and
Playwright browser binaries. Read the owner procedures and applied
CP-001/002/006/009/010/012/014/018/023/033/037/042/044/045. Existing live-runner,
search/postal/map-click, grant and logout helpers were extended; the single new
P11-T007 case covers the distinct real-Java owner/granted-viewer/anonymous
exact-shared-boundary contract. Heavy execution stayed serial at one Chromium
cell, with one semantic red/restored cycle and no broad browser/native rebuild.

The map-data profile services were started without stack down/up. Targeted proxy,
spatial and edge recreation repaired observed stale clone mounts/origin while
preserving prepared volumes/secrets. The pinned basemap, session and synthetic
OTP probes returned 200. Maps-only image
`maps-local-identity-maps:p11-t007-empty-body` has image ID
`sha256:34128efd9ae138891895d6c8fc1848c317b0e1a37feb6db4272ac2de06c4c8f7`;
Java source/images were unchanged.

Map-click coordinates are normalized to 12 decimal places before lookups so
MapLibre projection noise cannot move an exact shared edge; native geometry and
semantic match assertions are unchanged. Bodyless Java lifecycle POSTs now use
a one-byte bounded empty-body check when transport ContentLength is unknown;
non-empty bodies remain rejected. `TestJavaLogoutAcceptsUnknownLengthOnlyWhenEmpty`
covers both outcomes. Focused commands passed:

```sh
npm --prefix apps/web run typecheck
npm --prefix tests/e2e run typecheck
GOTOOLCHAIN=local GOTELEMETRY=off GOFLAGS=-mod=readonly .tools/go/go1.27.3-darwin-arm64/go/bin/go test ./internal/identity -count=1
```

The original browser command and all source/input/artifact hashes are frozen in
`evidence/P11/P11-T007/manifest.json` and
`execution/maps-priority/20261107T122753.264618Z/stack-recovery-20261110.json`.
The manifest audit initially failed under default Python 3.9.6 because
`hashlib.file_digest` is unavailable; Python 3.14.6 rerun returned `errors=[]`.
All earlier OTP, projection, stale-mount and cleanup failures remain retained.

First green: `evidence/integration/java-identity/browser/20261110T235446.913304Z/report.json`.
Intentional red: `20261110T235634.761947Z/report.json`; moving the east authored
west edge from 77.62 to 77.620001 made the named exact-shared-boundary assertion
receive one of two permitted custom IDs. Restored green:
`20261110T235745.921918Z/report.json`; restored test SHA-256 is
`0d3f677e5d718b9a5112bb909443f3bb96bc687de3521d272271d249d7076d63`, all stages
passed, `cleanupErrors=[]`, and no semantic mutation or raw authentication remains.

`python3.14 scripts/testing/acceptance_batch.py --finish` passed with one target,
`batch_complete=true`, and net +1. Counts are 411/507 scoped, 72/168 delivery,
96 remaining including 32 Maps originals. This closes only P11-T007's declared
synthetic local procedure. Source admission, actual India coverage, other-browser,
physical-device, whole OG15 and production acceptance remain open; no
completion-only unit lessons file is due.

Final standard checks first ran as `make contracts-test && make contracts-check &&
make doctor`; default Python 3.9.6 stopped `contracts-test` at P00-T012 because
`hashlib.file_digest` is unavailable. The retained receipt is
`evidence/P00/runs/20261111T011509.320354Z/run.json`, SHA-256
`01c774768437aebf00fc8fc267eb86ba56969d439fbf741960584d752bccd1be`.
A temporary `.tools` shim mapped `python3` to `/opt/homebrew/bin/python3.14`
(3.14.6), prepended only for the same three `make` commands, and was removed
afterward. The retry passed all three: contract receipt
`evidence/P00/runs/20261111T023435.986058Z/run.json`, SHA-256
`25ef4da367570c3c6840f9b43583f439f4b932d2e481c70f2a4ef4e22f56a80c`;
doctor receipt `evidence/P03/lifecycle-commands/20261111T023436.353868Z/report.json`,
SHA-256 `aef1585741657baf0c88a364efb68770b44fb61ff99bb881c6c11a639f9367fa`.
The failed default-Python run is not promoted to a pass.
