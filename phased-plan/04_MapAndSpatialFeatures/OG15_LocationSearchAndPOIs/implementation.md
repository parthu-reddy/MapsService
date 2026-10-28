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
