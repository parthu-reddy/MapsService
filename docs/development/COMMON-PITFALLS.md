# Common pitfalls

Last updated: 24 October 2026. This rolling index shares observed mistakes across
implementation units and sessions. It is not a unit-completion or acceptance claim.

## Read and maintain this index

At session start and before a new implementation unit, scan the table, then read
the relevant entries, linked owning records and current source. Record applicable
IDs in that unit's implementation record, with any relevant prevention checks or
remaining gaps. Follow the owning plan and exact dependencies as usual.

When a reusable mistake occurs, record the observation, cause, impact, fix and
verification in the owning implementation record. Add a concise entry here before
handoff; include the date, evidence and prevention rule. For a recurrence, extend
the existing entry with the new evidence. Preserve first failures and earlier
records. Keep credentials, personal data and raw private payloads out of this index.
Create `mistakes_and_improvements.md` only after the entire owning unit and its
required acceptance finish, as required by [AGENTS.md](../../AGENTS.md).

These files are the handoff for sessions using the same checkout. Other checkouts
need the updated files too. This index does not broadcast chat history or prove
that an agent has read it. Each entry distinguishes existing automated coverage
from prevention that still depends on following the instructions.

| ID | Relevant work | Prevention rule |
| --- | --- | --- |
| [CP-001](#cp-001-isolate-the-boundary-being-tested) | Limits and fixtures | Keep every non-target constraint valid. |
| [CP-002](#cp-002-use-independent-test-expectations) | Tests and contracts | Derive expected results independently from the implementation. |
| [CP-003](#cp-003-check-json-array-length-explicitly) | Go JSON decoding | Check exact array length before converting to a fixed array. |
| [CP-004](#cp-004-withdraw-active-state-when-admission-is-revoked) | Publication and revocation | Clear active state atomically; re-admission must not republish. |
| [CP-005](#cp-005-keep-source-snapshots-inert) | Evidence snapshots | Use `.snapshot` suffixes so build discovery cannot compile copies. |
| [CP-006](#cp-006-separate-current-inputs-from-historical-artifacts) | Evidence recording | Include the full input closure and preserve historical bytes. |
| [CP-007](#cp-007-refresh-tracking-and-coverage-in-order) | Plan and execution metadata | Populate responsibility references and rebuild coverage before validation. |
| [CP-008](#cp-008-measure-tooling-within-its-real-deadline) | Repository guards and CI | Measure the complete run; preserve policy when optimizing. |
| [CP-009](#cp-009-distinguish-environment-failures-from-product-results) | Setup, browsers and capacity | Record unavailable checks honestly and retain separate retries. |
| [CP-010](#cp-010-keep-accessible-targets-and-dom-identities-unambiguous) | Keyboard and browser tests | Use exact accessible names and unique DOM IDs. |
| [CP-011](#cp-011-initialize-selection-fields-before-allowing-edits) | Stateful forms and geometry editors | Initialize backing values before exposing editable controls. |
| [CP-012](#cp-012-reconcile-deferred-map-overlays-after-style-readiness) | Map rendering and recovery | Retain pending redraws and verify visible pixels as well as retained data. |
| [CP-013](#cp-013-inspect-pinned-dependency-lifecycle-before-duplicating-it) | Dependency integration and observers | Reuse existing lifecycle ownership and test predecessor state restoration. |
| [CP-014](#cp-014-capture-volatile-response-bodies-before-auxiliary-reads) | Browser evidence recorders | Begin body capture immediately; preserve independent header/privacy checks and first failures. |
| [CP-015](#cp-015-grant-only-the-row-lock-capability-needed) | PostgreSQL immutable registries | Account for row-lock privileges without granting payload/admission mutation. |
| [CP-016](#cp-016-compare-time-offsets-rather-than-location-identities) | UTC source clocks | Validate the numeric offset, not a parsed time.Location pointer. |
| [CP-017](#cp-017-keep-executing-operations-counted-during-drain) | Pool drain and cancellation | Release the in-flight count only after callbacks finish. |
| [CP-018](#cp-018-review-existing-coverage-and-runtime-before-expanding-tests) | All tests and phases | Map existing assertions, reuse shared prerequisites and justify run scope first. |
| [CP-019](#cp-019-compare-the-complete-calculation-snapshot) | Calculation identity and retry | Check intentionally excluded snapshot fields explicitly. |
| [CP-020](#cp-020-preserve-validation-errors-without-unnecessary-native-probes) | Adapter validation and readiness | Preserve owning validation errors; require full readiness before successful projection. |
| [CP-021](#cp-021-apply-path-pins-to-removal-as-well-as-editing) | Version-bound deletion | Check the target path/version on removal, including retained objects. |
| [CP-022](#cp-022-recheck-related-authority-before-receipt-replay) | Related-resource retries | Run current subject guards before both replay and new effects. |
| [CP-023](#cp-023-log-actionable-safe-failure-context) | Failure diagnosis | Log operation/stage, correlation, duration and safe cause; distinguish evidence from hypotheses. |

## CP-001: Isolate the boundary being tested

**OG19 road-authoring recurrence, 24 October 2026:** the new editor HTTP extension
used the preceding inspection test's section after that test intentionally
advanced its revision. Creating metadata pinned to revision 1 correctly returned
412. The [retained first native/browser attempt](../../evidence/P10/road-runs/20261024T002449.000836Z/report.json)
keeps this failure separate from the existing canvas screenshot action timeout.
Create a separately owned section for the editor contract; preserve the inspection
revision-staleness assertion and the editor's strict current-revision guard.
Current passing verification belongs in the OG19 implementation record.


**OG22 section-inspection recurrence, 23 October 2026:** the first new selection
HTTP assertion reused route metadata whose explicit validity ended on 22 October,
so a fresh 23 October inspection correctly returned no matching publications.
The [retained first run](../../evidence/P10/road-runs/20261023T170917.087147Z/report.json)
keeps that fixture failure separate from the browser startup failure. Seed
independent evergreen fixture publications for the selection contract; retain
existing exclusive-effective-end tests and do not extend expired record dates.
The [next native attempt](../../evidence/P10/road-runs/20261023T171207.971964Z/report.json)
verified the new authority barrier but caught its fixture leaving B's road read
grant active before an unchanged predecessor denial. Restore the prior grant
state before returning; retain the original denial assertion.


**OG20 breadth-catalogue recurrence, 23 October 2026:** the first durable fixture
attempt inserted a separate partial catalogue per road under the same graph and
profile, violating the existing registry primary key. The [failed inventory](../../evidence/P10/road-runs/20261023T082327.140244Z/report.json)
is retained. Inspect the owning schema first; combine fixture roads under one
trusted graph/profile catalogue and reuse it for each independent selection.
The correction changes fixture assembly, with no schema/uniqueness relaxation.

**Observed, 19 October 2026:** a supposed valid 65,536-byte record exceeded an
independent per-string limit. The fixture was invalid before it reached the
intended boundary. **Prevention:** compute the complete encoded shape, assert
non-target constraints, and test limit minus one, limit, and limit plus one.

**Evidence and coverage:** [OG01's observation, fix and verification](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/mistakes_and_improvements.md#boundary-fixture-violated-a-second-limit)
and [P00 contract tests](../../tests/contract/test_phase0_contracts.py).
Existing boundary tests cover their declared limits; new fixtures still need
independent review of all constraints.

**OG25 platform-fixture recurrence, 22 October 2026:** the legacy granted-location
test used a native Playwright override without declaring a timestamp. Firefox
delivered a synthetic fix 86,398,621 ms ahead of the page clock, correctly rejected
by the new freshness rule. For the granted-fix contract, keep permission,
coordinates, uncertainty and receipt time valid; isolate stale/future timestamps
in their own cases. [Raw payload observation and exact fixture correction](../../evidence/P12/compatibility-location-platform/20261022T075015.264400Z/report.json)
retain the failure. The fixture supplies an explicit receipt timestamp after the
native permission/coordinate response and logs the raw timestamp separately.
This does not certify real browser/device timestamp behavior or establish the
cause of the observed clock discrepancy; current verification remains required.

**OG07 migration-fixture recurrence, 22 October 2026:** after adding migration
0024, the database inventory's hard-coded future/injected version also remained
24. Its unknown-history insertion collided with the real ledger row. Derive
injected/cancelled/unknown versions and names from `len(migrations)+1`; retain
an independent expected installed migration count. Parameterize the test SQL
through a variadic helper, and compile the changed helper before native execution.
The [first database failure](../../evidence/P03/database-runs/20261022T161445.201584Z/report.json),
[helper compilation failure](../../evidence/P03/database-runs/20261022T161651.721080Z/report.json)
and [passing database retry](../../evidence/P03/database-runs/20261022T161712.327076Z/report.json)
remain distinct. A preceding queue fixture also omitted the publisher's road/section
read grants; the [retained native failure](../../evidence/P13/rebinding-native/20261022T161021.989278Z/report.json)
correctly refused publication. Keep non-target current permissions valid when
testing independent binding/publication behavior.

**OG07 upgrade-rehearsal recurrence, 22 October 2026:** the actual metadata
rollback fixture granted the viewer record access but omitted its referenced
area read grant. The [first native attempt](../../evidence/P13/upgrade-native/20261022T171212.297586Z/report.json)
correctly refused the read. Grant both current subject and record access before
testing independent record revocation/rollback. Keep authorization setup valid
without bypassing the owning domain read rules.

**OG20 native-bridge seed recurrence, 23 October 2026:** the new restart seed
used a Point in the existing LineString-only engineering fixture column. Native
catalogue persistence and matching had passed before the seed was refused.
Inspect the existing fixture SQL type before constructing a recovery seed;
keep non-target schema constraints valid. The [first failure](../../evidence/P10/road-runs/20261023T020011.315047Z/report.json)
is retained; the seed now uses the existing LineString fixture contract. No
application schema or matching assertion is relaxed.

**OG20 fault-response recurrence, 23 October 2026:** the invalid-catalogue/stale-pin
browser assertions passed, but the new common audit rejected an injected error
response because its fixture omitted `Cache-Control: private, no-store`. The
[retained failure](../../evidence/P10/road-selection-browser/20261023T032635.301792Z/report.json)
keeps those outcomes distinct. Keep non-target transport headers valid when
injecting a targeted status/body failure; actual handler header assertions remain
independent. The correction preserves no-store checks rather than skipping the
injected response.

## CP-002: Use independent test expectations

**Observed, 19 October 2026:** a generic `_bytes` classification incorrectly gave
parsed-field limits HTTP 413, and its test repeated the same assumption.
**Prevention:** derive expected statuses and values from the contract or a separate
hand-computed oracle. Include malformed and adverse cases; avoid copying the
production decision rule into the expected result.

**Evidence and coverage:** [OG01's classification correction](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/mistakes_and_improvements.md#final-verification-parsed-field-bytes-were-classified-as-request-bytes)
records the independent status table and passing regressions. These tests cover
the corrected contract cases; they cannot establish independence of future tests.

**OG25 raster-oracle follow-up, 22 October 2026:** a recovery check recognized
only the canonical teal line, but the restored drawing editor correctly painted
its blue outline above it. Inspect the failure raster and pinned styling before
equating an absent colour with absent geometry. The corrected recovery check
recognizes both explicit outline colours; the original import/resize failure
has neither. [Exact old predicate, raster observations and adjustment](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
remain retained. The unchanged import/resize predicate still guards its original bug.

**OG25 DPR follow-up:** matching a canvas's CSS width to its backing width can
pass with both values still at the old size. Compare both dimensions against
the actual container at the requested viewport. The [retained samples and exact
stronger predicate](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
expose this self-consistency error. The new full matrix must verify the stronger
condition before resize acceptance is claimed.

The enlarged-layout case also needs to await container/backing readiness after
CSS zoom before its next UI action. A late resize clears the previous view's
feature list by design; accepting an old ready label before the observer runs
is insufficient. [The 43-pass subpath failure and passing focused readiness
check](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
retain the unchanged feature assertion and deadline. Full-matrix verification
after that test-only readiness change remains required.

**OG21 private-cookie oracle recurrence, 23 October 2026:** WebKit completed the
actual save/name/reload journey but Playwright's reported request headers omitted
the fixture canary. That observation alone cannot prove a missing wire cookie.
The [retained matrix failure](../../evidence/P09/directions-runs/20261023T110659.443597Z/report.json)
keeps all assertions and diagnostics. Observe a boolean at the actual owned
server ingress independently of the browser protocol; never infer receipt from
`credentials` configuration or inject a cookie header to obtain a pass. The
fixture-only response header exposes no cookie value, changes no requests and
does not establish real account/session acceptance. Full current verification
belongs to OG21; public credential-omission checks remain independent.

## CP-003: Check JSON array length explicitly

**Observed, 22 October 2026:** pre-acceptance review found that decoding catalogue
bounds into a Go fixed array could discard surplus coordinates.
**Prevention:** validate exact cardinality before conversion; also reject missing,
non-finite, out-of-order and out-of-range coordinates as the contract requires.

**Evidence and coverage:** the [OG18 implementation record](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design)
records the correction. `TestBundleStrictSafeDescriptor` in
[bundle_test.go](../../internal/catalogue/bundle_test.go) rejects three- and
five-coordinate bounds. This is catalogue coverage, not a repository-wide decoder audit.

## CP-004: Withdraw active state when admission is revoked

**Observed, 22 October 2026:** pre-acceptance review found that an active rejected
catalogue candidate could reappear when re-admitted if its active pointer survived.
**Prevention:** atomically withdraw active state with rejection. Re-admission must
require a separate authorized publication with current revision checks. Verify
public reads throughout rejection, re-admission and explicit republication.

**Evidence and coverage:** [OG18's correction](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design)
and [native integration assertions](../../internal/catalogue/native_integration_test.go)
cover the catalogue domain. The [passing native report](../../evidence/P12/catalogue-native/20261022T032024.697049Z/report.json)
does not establish authenticated product mounting or operator deployment.

## CP-005: Keep source snapshots inert

**Observed, 22 October 2026:** two baseline Go copies kept `.go` suffixes, so
recursive `go test ./...` and vet discovered an incomplete package in evidence.
**Prevention:** save copied source as `filename.go.snapshot`, with exact byte
hashes. Inspect how build/test discovery treats evidence before adding snapshots.
Keep original bytes and record any relocation; do not weaken build discovery to
hide an accidental package.

**Evidence and coverage:** [OG18's failed CI and fix](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design)
and the [hash-verified relocation receipt](../../evidence/P12/catalogue-baseline-relocation/20261022T034202.223701Z/report.json).
Recursive Go checks exposed this occurrence. There is no dedicated automatic
repository-wide rule enforcing snapshot suffixes; the naming rule requires care.

## CP-006: Separate current inputs from historical artifacts

**OG22 recorder-self-input recurrence, 24 October 2026:** the changed recorder
registered its own hash only after predecessor comparisons, so the first
[preparation attempt](../../evidence/P10/live-enrichment-acceptance/20261023T191151.051950Z/failure.json)
refused its own input as untested after 41 prepared continuations. No canonical
writes had started; all 151 baseline manifest bytes remain unchanged. Pin the
executing recorder's starting source before comparisons and verify the same hash
before publication. Preserve the failure/source/partial copies. Actual complete
recording plus independent manifest/final audits are the relevant acceptance;
no extra test merely mirrors the order of assignments.
Matrix adapters must also resolve and validate the owning child run clocks before
long artifact audits. The [retained second preparation failure](../../evidence/P10/live-enrichment-acceptance/20261023T191928.277098Z/failure.json)
found that the selector matrix has no top-level start time. Use the earliest
accepted native-child timestamp; do not infer a clock from directory names.


**OG22 shallow-resume recurrence, 23 October 2026:** the saved-selection runner
checked a native workflow parent's declared hashes but did not follow its browser
child, so a changed child test source could still be offered as current reuse.
Final recursive recording would refuse it; no canonical proof was admitted.
Reuse the existing `verify_metadata_editor.current` recursive verifier in addition
to all existing parent/artifact/native-binary checks. [Failing-before-fix tests](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/reuse-before-fix.json)
and [current nine-test proof](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/tooling.json)
retain child-source/artifact refusal and the independent native-binary hash gate.
Extend the existing runner suite; include the shared verifier in runner inputs.


**OG22 documentation-recording recurrence, 23 October 2026:** a late edit and
restoration of the CP-010 verification note overlapped canonical recording. The
new W05 proof captured the intermediate documentation digest. The independent
[final audit](../../evidence/P10/live-enrichment-final-checks/20261023T153224.899105Z/report.json)
correctly refused it; all runtime/default-HTTP checks passed separately. Freeze
shared documentation through recording. Retain exact original/intermediate bytes,
version affected proofs explicitly and rerun current integrity gates. Do not
replace an input digest silently or relabel the failed audit as passing.


**OG07 search-adapter recurrence, 23 October 2026:** the
[first provenance attempt](../../evidence/P13/search-adapter-runs/20261023T114427.314832Z/report.json)
found changed whole module files while reusing a sealed native index. Compare
byte-matched historical snapshots and the exact delta; inspect the builder's
actual module closure before treating an addition as unrelated. The
[final record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-search-adapter--23-october-2026)
retains all old/current hashes and proves the added protobuf module is absent
from the index-builder closure. This permits reuse of unchanged sealed bytes,
not reuse of changed application acceptance or omission of module-file hashes.

**OG07 concurrent adapter observation, 23 October 2026:** the
[broad prerequisite audit](../../evidence/P03/prerequisite-audits/20261023T110654.893524Z/report.json)
correctly found route/web drift while an independent backend slice was being
implemented. Keep that full audit failed; do not refresh another chat's proofs
or call an overlapping-input check full canonical reuse. The
[adapter record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-tile-adapter--23-october-2026)
retains immutable prerequisite copies, exact unchanged backend inputs and a
separate current proof. Reuse only the unchanged, assertion-mapped regression
scope, with its actual command/artifact hashes; leave original gates open.

**OG04 prerequisite-audit recurrence, 23 October 2026:** the first CLI regression
resolved its output under macOS `/private/var` but retained an unresolved `/var`
temporary root when composing the display reference. The JSON was written, then
the relative-path operation failed. Resolve the root and output before both
containment and relative-path composition. The [first source/failure and focused
six-test retry](../../evidence/P03/prerequisite-audit-development/20261023T084316.651890Z/README.md)
are retained. This affects report composition, not product acceptance or the
existing canonical hashing verifier.

**Observed, 22 October 2026:** recorder preflights caught an omitted Makefile input
and an old manifest that used a mutable bootstrap source file as a historical
artifact. **Prevention:** include build targets, schemas and helpers in the actual
input closure. Snapshot historical artifacts and retain their original hashes;
do not replace old hashes with current bytes. For an intentional change, preserve
the prior proof and record the exact diff, validation and scope of its continuation.

**Evidence and coverage:** [OG18's recorder observations](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design)
and [the continuation receipt](../../evidence/P12/catalogue-acceptance/20261022T035958.985933Z/receipt.json).
[Evidence validation](../../tools/phase0_contracts.py) catches declared hash drift;
it cannot discover every omitted dependency. Review the closure before recording.

**OG25 follow-up, 22 October 2026:** an orchestration command supplied a
non-existent report timestamp instead of resolving the actual produced path.
No child validation ran. Resolve evidence paths from actual output/filesystem
state, and make missing/invalid paths produce a retained failed report.
[The setup failure and exact prior driver](../../evidence/P12/compatibility-validation/20261022T043805.660820Z/report.json)
remain preserved; later driver attempts use the observed path.


**OG25 closeout recurrence:** recorder preflight caught additive scenario input
bookkeeping and two parent-relative historical artifact names. Accept only an
exact absent-to-present input hash matching the existing canonical manifest;
keep every other original scenario field and active resource exact. Resolve
and bound artifact paths before composing canonical project-relative paths.
[The first preflight](../../evidence/P12/compatibility-record-preflight/20261022T111443.663149Z/report.json),
[path preflight](../../evidence/P12/compatibility-record-preflight/20261022T120245.301338Z/report.json)
and [passing composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json)
are separate. These are evidence-tooling corrections; repeat integrity checks,
not unchanged product tests.

**OG07 harness follow-up, 22 October 2026:** the expanded native release inventory
passed, but its copied runner still supplied the catalogue capture environment
name. The required native manifest file was absent, so schema checking failed.
Verify every renamed adapter's capture configuration and actual output path before
composing evidence. [The retained attempt](../../evidence/P13/releases-native/20261022T132635.454330Z/report.json)
keeps the 16 application passes separate from the missing schema/restart proof.

**OG07 pool harness recurrence, 22 October 2026:** a copied runner put a regular
expression in a shell command and an independently registered test ran before its
seed. Invoke tools with structured arguments and make fixture dependencies
explicit in the owning inventory. [The retained failures and corrections](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#observed-harness-failures-and-corrections)
keep setup failures distinct from application/restart proof.

**OG07 concurrent-preflight observation, 22 October 2026:** a read-only hash audit
ran while lifecycle/CI builds were active and encountered a missing pinned
`maplibre-gl.mjs`; the same path existed on the next inspection. Inspect exact
closure hashes after dependency installation/build activity settles, rather than
interpreting a transient missing file as permanent product drift. The
[diagnostic receipt](../../evidence/P13/rebinding-preflight/20261022T162726.571846Z/report.json)
records the failed audit and the subsequent presence check. The exact removal
owner is unconfirmed. Current post-build composition must still verify every
hash; no artifact or acceptance check is waived.

**Maps review schema recurrence, 23 October 2026:** a new integrity auditor
required the work-package `input_sha256` mirror on legacy scenario records, whose
schema instead stores evidence path/run ID. The [first audit](../../evidence/planning/maps-core-review/20261023T011340.800422Z/audit/report.json)
verified every declared canonical digest but falsely rejected 20 missing optional
mirrors. Inspect each record shape and reuse its schema rules before generalizing
an evidence adapter. The correction keeps mandatory canonical digest checks,
requires work-package mirrors and validates scenario mirrors when present;
`test_legacy_scenario_proof_does_not_require_optional_mirror` covers both allowed
legacy records and actual mismatches. Failed and corrected full audits remain
separate; no product acceptance changes.

**OG20 resource-snapshot recurrence, 23 October 2026:** all 30 root road-selector
assertions passed, but the wrapper's unchanged all-container preservation check
failed while a concurrent required lifecycle run removed its own six fixtures.
The [failed browser report](../../evidence/P10/road-selection-browser/20261023T033627.029692Z/report.json)
and [exact six-ID owner reconciliation](../../evidence/P10/road-selection-development/20261023-resource-concurrency/report.json)
remain distinct. Each missing ID matches the lifecycle's owner-checked reset;
active and independent resources remain. Do not weaken the preservation check
or relabel this report passed. Run global before/after resource assertions after
other fixture runners settle, with a separate fresh serial matrix. Local
application/test independence does not imply global inventory independence.

**OG20 resume-map review, 23 October 2026:** before resuming an absent-image
setup, source review found that appending a second `--resume` would replace the
fresh-native/partial-browser reuse map. The [exact former source and correction](../../evidence/P10/road-selection-development/resume-composition/report.json)
are retained. Merge child report maps, then pass one resume argument to each
runner; require each reused child's current inputs/artifacts. This was corrected
before any redundant lifecycle/CI run, not an observed repeated product test.

**OG21 transitive-closure recurrence, 23 October 2026:** static native input lists
omitted packages introduced by integration-test imports. Even unchanged declared
hashes could then permit stale compilation reuse. Discover each actual project
closure with the pinned Go tool and integration tags; retain explicit fixture/
schema/migration/tool/binary hashes too. [The owning audit](../../evidence/P10/saved-edit-development/20261023T124900Z/closure-audit.json)
compares additional routing bytes with the immutable baseline. A historical run
can only gain a provenance supplement when those extra pre-execution bytes are
independently proven unchanged; otherwise rerun it. Expanded native declarations
are under verification; this does not grant missing product/scenario acceptance.

## CP-007: Refresh tracking and coverage in order

**OG07 unit-record layout recurrence, 23 October 2026:** the
[first tile-adapter documentation check](../../evidence/P13/tile-adapter-closeout/20261023T112443.460542Z/report.json)
rejected an extra unit-root Markdown record. The owner root has an explicit
file allowlist. Fold additive execution notes into its existing implementation
record and retain the failed record snapshot; do not widen the validator merely
to admit a new filename. Inspect the current plan validator before placing new
unit documentation, then rerun the affected documentation gate.

**Observed, 22 October 2026:** final validation caught missing OG18 responsibility
checklist/resources references. The targeted repair then changed the implementation
record before regenerating scenario coverage, causing a second plan failure.
**Prevention:** verify that declared responsibility paths exist; finish document
edits, rebuild scenario coverage, then run plan and execution validation. Do not
change hashed inputs during a check or relabel a failed attempt as passed.

**Evidence and coverage:** [OG18's metadata repair](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design),
[the retained repair failure](../../evidence/P12/catalogue-tracking-repair/20261022T040721.717632Z/report.json)
and [the passing final checks](../../evidence/P12/catalogue-final-checks/20261022T040853.492139Z/report.json).
[Plan validation](../../phased-plan/tools/validate_plan.py) and
[execution validation](../../tools/validate_execution.py) cover their declared
metadata and evidence consistency rules.

**Maps review recurrence, 23 October 2026:** OG07's P13-W05 implementation record
and canonical proof were verified, but its validation summary still said “Not
run.” Earlier owner next-action prose also named domain work already implemented
by later slices. Before selecting work, reconcile the latest source/proof with
both summary tables and historical notes. Correct only the current supporting
summary; preserve full original scenario procedures and outcomes. The
[46-package review](../implementation-plan/14-MAPS-COMPLETION-REVIEW.md) and
[retained baseline](../../evidence/planning/maps-core-review/20261023T011340.800422Z/before/phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md.snapshot)
record the stale row and its scoped correction. Plan/execution/evidence checks
verify bookkeeping integrity; they do not execute the missing product gates.

**Maps review link-order recurrence, 23 October 2026:** planning validation
ran while the complete proof audit was still generating its linked Markdown
report. The JSON running report existed, but the Markdown target did not, so
`local_markdown_links_resolve` correctly failed. Wait for every linked artifact
before dependent validation. The [failed plan output](../../evidence/planning/maps-core-review/20261023T011340.800422Z/validation/plan.stdout)
remains immutable; after the audit report exists, rerun derived coverage/plan and
record a separate final composition. Passing contract/execution/product evidence
needs no repetition for this link-order correction. The
[final receipt](../../evidence/planning/maps-core-review/20261023T011340.800422Z/validation-final/report.json)
binds exact review-reference/document diffs to the complete audit; it does not
promote any product acceptance.

## CP-008: Measure tooling within its real deadline

**OG22 complete-corpus scanner trial, 24 October 2026:** after a 120-second CI
scanner timeout, a four-by-512 dispatch trial preserved every policy and matched
all findings across 467,099 files / 11,190,916,156 bytes with equal full corpus
hashes before/after. It measured 87.864 seconds versus the original four-by-64
83.643 seconds, so the trial and test expansion were restored byte-for-byte.
[Full individual hashes, findings, timing and restoration](../../evidence/P03/repository-hygiene/20261023T185246.522450Z-scanner-parity/restoration-receipt.json)
retain the unchanged-input comparison; old-then-new warm-cache timings are no
portable speed claim. The first sequential corpus-hashing measurement timed out
and remains failed. Do not ship an assumed optimization without measured benefit.
CI now reuses the existing owned-process supervisor so a timed-out scan terminates
its fork group and retains a failed report/output; the 120-second command and
240-second CI limits stay unchanged. Only four workers confirmed by exact
cwd/start time/process group were cleaned up; unrelated processes were preserved.
Fresh full lifecycle/CI/packaging remain mandatory. The current full retry passes
all eight lifecycle, 178 race CI and five packaging cases; see [scoped report](../../evidence/P10/saved-selection-regressions/20261023T190252.285056Z/report.json). Scanner dispatch and the 120/240-second gates remain unchanged.


**OG22 lifecycle-wrapper recurrence, 23 October 2026:** the
[retained seven-case/partial-CI run](../../evidence/P03/lifecycle-commands/20261023T180646.233144Z/report.json)
was stopped by the test wrapper at 210 seconds, shorter than the CLI's existing
240-second CI allowance. Share that unchanged inner allowance as a constant;
derive the outer supervisor's 270 seconds with bounded cleanup/evidence time.
Keep the inner CI/individual command/scanner deadlines and all eight native
assertions unchanged. Partial 178-method/54-HTTP output is not completed CI proof;
require fresh full lifecycle/CI and packaging. The owning OG04/OG22 records retain
the current result and scope. No timing-policy or production acceptance follows.


**OG22 workflow-total observation, 23 October 2026:** the scoped subpath saved-
path workflow reached its unchanged 35-second total deadline during the final
public-link map readiness check. Its initial map readiness took 13.14 seconds;
the final check completed in 6.59 seconds around teardown, both within their
individual 25-second map bounds. The [retained failed run](../../evidence/P12/workflow-browser/20261023T173927.707151Z/report.json)
and [trace timing diagnostic](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/workflow-timeout-diagnostic.json)
retain prior path/note/style/reload/privacy assertions and the screenshot. No
isolated application deadline failure or cause is established. Keep both
budgets/assertions and first failure; require an unchanged focused retry and a
separate complete current subpath gate before acceptance. A second full attempt
again hit the total cap; the focused case passed unchanged. Owner/source review
found this multi-navigation case inherited the primitive-suite 35-second default,
while the owner procedures contain no 35-second whole-journey SLO. The
[bounded test-budget review](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/workflow-budget-review.json)
retains a 60-second case-only experiment with byte-proven identical assertions.
That experiment then encountered an independent six-second request deadline;
the [restoration receipt](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/workflow-budget-restoration.json)
reverts it exactly. The final case cap stays 35 seconds; map/action/navigation/
request limits remain unchanged. A broader host sample observed concurrent
unrelated Java tests using substantial CPU; no root cause is proved. Resume the
required current subpath gate after capacity settles, preserving all attempts.
The process audit found no leftovers from this task; older unrelated browser
processes were preserved. OG22/OG24 own current results.


**Observed, 22 October 2026:** the complete repository guard repeatedly exceeded
CI's fixed 120-second deadline over roughly 290,000 candidates, even though a
standalone scan passed. **Prevention:** measure the complete workload in its actual
execution context. Optimize redundant work or use bounded concurrency while
preserving the candidate set, signatures, limits and finding order. A passing
standalone measurement does not prove nested CI reliability or a speedup.

**Evidence and coverage:** [OG18's timeout and optimization record](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design).
[Guard tests](../../tests/foundation/test_repository_guard.py) compare policy
results and cover ordering, duplicates, chunk boundaries, symlinks and missing
paths. They do not prove a runtime budget; complete timed runs supply that evidence.

**OG19 road screenshot recurrence, 24 October 2026:** the first complete
[road-authoring matrix](../../evidence/P10/road-selection-matrix/20261024T003839.773395Z/report.json)
stopped before authoring when a second canvas element capture waited six seconds
for stable layout. Earlier diagnostics include the same action failure and a
separate passing capture. Scroll the stable **Public map** region, then capture
a centered visible canvas clip up to 450 CSS pixels per side after map readiness. Preserve the same
orange-pixel predicate, minimum visible dimensions, CSS-pixel scale, disabled
animations, action/test deadlines and retained first traces. No renderer state
is injected and no colour assertion is relaxed. Current affected verification
belongs to OG19.

**OG25 screenshot recurrence, 22 October 2026:** the Android-emulated
compatibility inventory passed ten tests, then a tall full-page routine audit
capture exceeded its existing six-second screenshot budget after the final
case's assertions. Keep diagnostic/failure evidence; use bounded viewport
captures for routine review instead of repeatedly rasterizing an entire tall,
high-DPR page. [The timeout and capture-only diff](../../evidence/P12/compatibility-capture-adjustment/20261022T050027.744566Z/report.json)
are retained. Assertions and failure traces/screenshots/video are unchanged;
current matrix verification is still required.

**OG25 raster follow-up:** a new element capture later exceeded the same
six-second action budget while waiting for stable high-DPR layout. The retained
[capture-only diff and failed run](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
switch raster/review captures to CSS-pixel scale with animations disabled. This
reduces capture work without changing renderer/backing-store DPR assertions,
visible-geometry predicates or test deadlines. Current verification remains required.

**OG25 action-timeout observation:** a later unchanged search inventory passed
29 cases, then an Android button click waited six seconds for stable layout
before sending a search request. No pageerror occurred. High host load and
memory compression were observed, but do not establish the cause. A read-only
path inventory found no leftover repository/pinned-browser executable; no
unrelated process was stopped. [The trace pointer and aggregate observations](../../evidence/P12/compatibility-host-pressure/20261022T101353.902502Z/report.json)
remain retained. Diagnose and selectively rerun the unchanged failed action
before restarting its incomplete full gate; do not weaken action/semantic
assertions or infer a product failure from host pressure alone.

**CP-008 OG07 recurrence, 22 October 2026:** at 339,718 candidates the four-thread
scan exceeded nested CI's unchanged 120-second deadline; a complete unchanged
run took 138.903 seconds. The guard retains its exact serial policy and ordered
four-by-64 batching, using four POSIX worker processes to permit independent filesystem/scanner
work, with a threaded fallback elsewhere. [The retained failure, diagnostic,
source diffs and parity checks](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#required-ci-scan-budget-recurrence)
remain separate from current nested lifecycle/CI runtime proof. A diagnostic pass
outside the fixed CI budget is never promoted to CI acceptance. The [current
nested CI](../../evidence/P03/ci-runs/20261022T154907.292141Z/report.json) subsequently
passes its complete 340,332-candidate scan within that unchanged command budget,
with independent parity tests and fresh lifecycle/packaging verification. This
is current local engineering evidence, not a permanent runtime guarantee.

## CP-009: Distinguish environment failures from product results

**OG22 section-inspection recurrence, 23 October 2026:** pinned Chromium aborted
at sandbox launch with SIGABRT/EPERM before an application journey. The
[failed browser report](../../evidence/P10/road-selection-browser/20261023T171034.662731Z/report.json)
retains zero expected executions and 29 skipped cells. A separately permitted
owned-browser run is required; do not relabel startup failure or skipped cases as
product acceptance. Native fixture failures in the same wrapper remain independent.


**OG22 persisted-inspection recurrence, 23 October 2026:** the
[first current browser attempt](../../evidence/P09/directions-browser/20261023T161151.109861Z/report.json)
aborted Chromium with SIGABRT/EPERM before reaching the application. Its native
checks and browser setup remain separate from rendered acceptance. Preserve the
failed parent/trace and use the authorized owned-fixture execution permission;
never change browser security flags or count unrun cases as passing. The current
OG22 implementation record owns the separately permitted verification result.


**OG07 cleanup observation, 23 October 2026:** an authorized dry-run cleanup
[failed closed](../../evidence/maintenance/cleanup-runs/20261023T111550.751998Z/report.json)
because this context could not run `ps`. Zero resources were removed. Missing
process visibility must not be interpreted as an idle workspace; defer cache
deletion while another implementation runner is active. This is independent of
the adapter's passing native checks, not a product test failure.

**Observed, 19 and 22 October 2026:** early probes could not establish usable Go,
Docker or memory capacity; a later browser launch failed before any cell passed.
**Prevention:** report unavailable or blocked checks explicitly. CLI presence is
not engine readiness. A launch failure is not a completed product test. Use an
authorized supported execution path, preserve the first failure and label retries
separately. Do not bypass access restrictions or infer physical-device, source,
India-coverage or production acceptance from local fixtures.

**Evidence and coverage:** [OG01's environment findings](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/mistakes_and_improvements.md#observed-environment-limitation)
and [OG18's browser failure/retry record](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design).
The [automation policy](../testing/AUTOMATION.md) defines reporting and retry
requirements. These are evidence interpretation rules, not an automatic guarantee
that every environment or acceptance claim is correct.

**Recurrence, 22 October 2026 (OG25):** a pinned-browser launch and a process-group
cleanup test failed with macOS EPERM; one native five-second request timed out;
a later matrix was interrupted by a necessary desktop app shutdown. Keep each
failure/cancellation and its exact scope. Reconcile labelled resources and process
state before resuming. [OG25's current observations](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/implementation.md#observed-first-attempts)
and [shutdown reconciliation](../../evidence/P12/compatibility-resume/20261022T043559.795328Z/report.json)
retain evidence. An unchanged subsequent native pass does not erase a timeout.

**Later OG25 interruption:** completed compatibility (110), workflow (70) and
map (120) inventories remained on disk, but owner processes were absent and
Docker was stopped during a partial postal run. Preserve original running bytes,
mark only incomplete attempts cancelled, restart the local dependency, verify
exact fixture labels before disposal and resume completed children through hash
checks. [The reconciliation and partial artifacts](../../evidence/P12/compatibility-resume/20261022T093225.166108Z/report.json)
record the exact scope. No termination cause or incomplete postal pass is inferred.

**OG07 recurrence, 22 October 2026:** the first foundation regression was
launched in the restricted context despite the documented host-launch rule.
Chromium aborted before any check passed (SIGABRT/kill EPERM); 69 checks were
unexecuted. [The retained failed browser report](../../evidence/P03/foundation-e2e/20261022T133336.639823Z/report.json)
is separate from the permitted host retry. Follow
[the existing launch rule](../testing/MACOS-BROWSER-LAUNCH.md) before launching
owned browsers; do not repeat a known environment failure.

**OG20 host/load and dependency follow-up, 23 October 2026:** the first full
race command retained area-HTTP deadline/busy and release-pool 10 ms acquisition
failures during concurrent host workload. Both unchanged focused checks passed;
the complete current CI then passed with explicit `GOMAXPROCS=2`. No application,
assertion or deadline changed for the retry, and host pressure is an observation,
not a proved root cause. [The failed CI](../../evidence/P03/ci-runs/20261023T020757.333722Z/report.json),
[focused pass and retry control](../../evidence/P10/native-road-ci-diagnostics/20261023T021332.503774Z/report.json)
and [bounded-concurrency full CI](../../evidence/P03/ci-runs/20261023T021416.179237Z/report.json)
remain separate. A later permission setup found its pinned provider image absent
before any native case; [that setup failure](../../evidence/P05/permission-runs/20261023T021757.664004Z/report.json)
is retained, and only the configured immutable digest was restored. Inventory
images before native setup; keep dependency recovery separate from product proof.

**OG19 provider-startup recurrence, 24 October 2026:** two owned permission
setups passed ordinary race/vet checks, but the unchanged pinned Keycloak was
still initializing its database when the 75-second discovery budget expired.
[First failure](../../evidence/P05/permission-runs/20261024T011327.452663Z/report.json)
and [separate retry](../../evidence/P05/permission-runs/20261024T011549.271968Z/report.json)
retain logs and cleanup. No native permission inventory ran. Later observed Java
build load and low disk space are possible contributors, not a proven cause.
Diagnose the current host/owned fixture, continue independent gates and reuse
only recursively exact-current completed evidence; do not erase failures,
increase acceptance deadlines or relabel unrun cases as passing.

**OG20 startup-budget observation, 23 October 2026:** the first full road-selector
matrix passed 18 desktop cases, then Android emulation was still checking map
resources after the new test's default seven-second expectation. The
[retained run](../../evidence/P10/road-selection-browser/20261023T033015.093429Z/report.json)
has no page error. Existing workspace/saved-area/compatibility suites use an
explicit 25-second map-readiness budget; the new fixture now uses that same bound.
This changes a newly introduced fixture inconsistency, not application/network
request deadlines. A focused retry and separate full matrix are still required.

**OG20 WebKit workflow observation, 23 October 2026:** a shared hostile-link
navigation case passed its feature assertions but the page-error audit recorded
a session access-control event. All captured anonymous auth replies were 200;
current refresh code catches fetch failures. The [diagnostic and unchanged focused
retry](../../evidence/P10/road-selection-development/workflow-navigation/report.json)
retain exact source and both attempts. The cause remains unconfirmed. Do not
filter the page-error message or change deferred identity code based on one
browser event; diagnose, selectively retry unchanged assertions, then require a
separate full gate. A selective pass does not erase the first failed full run.

**OG20 search dependency observation, 23 October 2026:** the shared search gate
stopped before tests because its pinned Nominatim image was absent. The [original
setup failure](../../evidence/P11/ui-runs/20261023T043902.974668Z/report.json)
and [restoration receipt](../../evidence/P10/road-selection-development/20261023-wire/nominatim-restoration.json)
remain separate. The first pull specified amd64 from assumption; inspecting the
actual runner established arm64, then the corrected pull and installed metadata
matched its unchanged digest. Inspect each dependency's current runner/pin and
platform before restoring it; do not generalize the PostGIS fixture architecture
to another engine or count dependency restoration as application acceptance.

**OG20 shared teardown observation, 23 October 2026:** the area editor's repeated
style/teardown case timed out waiting for a stable visible style-switch button,
before its first resource sample. Do not infer a leak from that failure or
weaken the existing click/heap/listener/worker assertions. The
[retained first attempt, unchanged focused retry and source](../../evidence/P10/road-selection-development/area-teardown/report.json)
remain separate; the focused eight-cycle check and a separate fresh 50-case root
matrix passed unchanged. Continue remaining required gates independently;
focused success does not replace full-matrix evidence or prove a root cause.

**OG21 environment recurrence, 23 October 2026 (CP-009):** after an interruption,
Docker's Unix socket was absent, and the first native setup stopped before
execution. Starting the installed Docker Desktop through its supported CLI
required reviewed host-log access. A later browser attempt passed native save
transport but Chromium aborted at launch under the workspace sandbox. Keep the
normal browser sandbox enabled and use the reviewed isolated test-runner
invocation; do not weaken browser settings or count native passes as browser
acceptance. Both first failures remain at
[Docker setup](../../evidence/P09/directions-runs/20261023T105933.493048Z/report.json)
and [browser launch](../../evidence/P09/directions-runs/20261023T110100.169723Z/report.json).
The [focused root/subpath retry](../../evidence/P09/directions-runs/20261023T110242.923452Z/report.json)
passes eight Chromium executions plus actual restart; it precedes the final
staging-boundary refinements and retains diagnostic scope. Full current gates
remain recorded by OG21. No Docker settings or browser security flags changed.


**OG21 launch/resource-audit recurrence, 23 October 2026:** the first focused
parent passed native HTTP, then Chromium terminated before page creation with
SIGABRT and an EPERM cleanup diagnostic under the default process sandbox.
Its child also found fixtures removed by a concurrently finishing owned native
suite. [The complete failed parent](../../evidence/P09/directions-runs/20261023T124928.452830Z/report.json)
is retained as setup failure. The reviewed, sequential
[focused continuation](../../evidence/P09/directions-runs/20261023T125149.477313Z/report.json)
passes six browser cases and restart. The separate
[current full matrix](../../evidence/P09/directions-runs/20261023T125625.545474Z/report.json)
passes 100 cases. Use supported reviewed process access for owned test browsers,
and avoid overlapping resource-mutating fixture parents whose audits require a
stable unrelated-resource inventory. Do not disable browser security or weaken
a missing-resource assertion to obtain a pass.

## CP-010: Keep accessible targets and DOM identities unambiguous

**OG22 separate-inspector recurrence, 23 October 2026:** the existing private
workflow selected the sole inspection button inside Saved routes. Adding separate
public-road and private-note panels made that ancestor-wide locator ambiguous.
The [retained workflow failure](../../evidence/P12/workflow-browser/20261023T162142.465438Z/report.json)
correctly refused both matches. Scope the existing journey to the exact
**Saved path notes** region; keep both independently labelled panels and every
privacy/reload/link assertion. Do not select the first button to conceal ambiguity.
The owning OG22 continuation retains the affected root/subpath verification.


**OG22 sibling-key recurrence, 23 October 2026:** the live inspector used the
same React sibling key as the save-selection form. Repeated alternative switches
left four save-name controls in the DOM; the unchanged exact accessible-name
assertion correctly refused the journey. Namespace keys by component as well as
selection identity. Preserve the [first rendered failure](../../evidence/P09/directions-browser/20261023T151003.557864Z/report.json)
and rerun affected alternative-switch/save and inspector journeys; do not select
the first duplicate to obtain a pass. The [current 20-execution root/subpath matrix](../../evidence/P09/directions-runs/20261023T151110.492595Z/report.json) passes with distinct component keys and unchanged exact-name assertions.


**Observed, 22 October 2026:** the first OG25 keyboard browser test matched both
“Skip to map” and “Skip to map tools” because it used a partial accessible name.
Review also found the new map region repeated the existing main element's ID.
**Prevention:** choose exact accessible names for distinct controls and inspect
existing DOM IDs before adding anchor targets. Check focus after activating a
shortcut through actual keyboard input; a locator match alone is insufficient.

**Evidence and coverage:** [the retained selector failure](../../evidence/P12/compatibility-browser/20261022T042215.963993Z/report.json)
and [OG25's correction and selective verification](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/implementation.md#observed-first-attempts).
The keyboard test now uses the exact link name, a unique `map-viewport` target,
Tab/Enter and a focused-region assertion. This covers these shortcuts, not every
DOM ID or accessible name throughout the repository.

**OG25 follow-up, 22 October 2026:** forward Tab at Firefox's last page control
can leave subsequent simulated key events at the document boundary instead of
wrapping through browser chrome. Choose the standard traversal direction to the
actual target and retain the visited focus sequence on failure. Do not inject
focus and call it keyboard navigation. [Retained failure and exact prior helper](../../evidence/P12/compatibility-focus-adjustment/20261022T043928.925124Z/report.json)
remain separate from the focused verification.

**Existing-helper convention, 22 October 2026:** inspect browser-specific helpers
before creating another keyboard driver. OG25 initially missed the existing
saved-area suite's native WebKit Option/Alt+Tab convention for including links
and buttons under default macOS keyboard preferences. The driver now reuses that
key sequence with the same assertions, rather than injecting focus or changing
browser preferences. [Exact prior helper and correction scope](../../evidence/P12/compatibility-focus-adjustment/20261022T044625.954507Z/report.json)
remain retained; [the existing convention](../../tests/e2e/savedareas/acceptance.spec.ts)
is the owning source.

**OG20 native-select observation, 23 October 2026:** ArrowDown, and a later
ArrowDown/Enter attempt, did not commit the reverse option in the pinned macOS
headless native dropdown. The first fixture then submitted two forward intervals,
correctly refused as discontinuous; a stronger backing-value assertion exposed
the uncommitted control before submission. [Original full attempt](../../evidence/P10/road-selection-browser/20261023T032340.511770Z/report.json)
and [focused diagnostic](../../evidence/P10/road-selection-browser/20261023T032514.150455Z/report.json)
remain separate. Use the browser driver's rendered `selectOption` operation for
portable native selection, assert its backing direction/fractions, and test
keyboard activation on actual buttons independently. Do not label a keyboard
event sent as a successful control change or a physical-device accessibility pass.

## CP-011: Initialize selection fields before allowing edits

**Observed, 22 October 2026:** an OG25 Android-emulated keyboard journey edited an
imported area's longitude while the selected ring's latitude was still empty.
A deferred effect then initialized both values after submission, overwriting the
new edit and returning “Enter longitude and latitude.” **Prevention:** keep
controls disabled until the backing selection exists and synchronize its initial
values before the form can receive user input. A deferred initialization must
not overwrite the first edit. Test immediate keyboard input through the actual
rendered controls, rather than masking the race with a fixed delay.

**Evidence and fix under verification:** [the original 33-pass matrix failure](../../evidence/P12/compatibility-browser/20261022T044908.071014Z/report.json)
and [exact source before/diff](../../evidence/P12/compatibility-coordinate-initialization/20261022T045517.985802Z/report.json).
AreaStudio now disables vertex controls without a selected ring and initializes
coordinate text in its layout effect. The unchanged failed Android journey and
remaining current matrix/regressions must pass before this fix is accepted.
This finding does not establish a repository-wide form audit.


**Current bounded verification, 22 October 2026:** the
[full compatibility matrix](../../evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json)
and [all 16 affected gates](../../evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json)
pass in the [920-cell composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
Earlier failures remain retained. This establishes the stated fixture/client
correction, not a repository-wide audit, physical-device or full product acceptance.

## CP-012: Reconcile deferred map overlays after style readiness

**Observed, 22 October 2026:** the area draft survived import/resize in React,
but its polygon could remain invisible. The renderer update returned early while
`isStyleLoaded()` was temporarily false and never retried. Data-retention
assertions and an immediate post-style screenshot missed the absent overlay.
**Prevention:** retain the latest pending render and reconcile it when the exact
map instance becomes ready. Dispose readiness listeners with their instance,
avoid repeated updates on every idle, and preserve unfinished drawing. Verify
both underlying draft values and settled visible geometry after resize/style/
graphics recovery.

**Evidence and fix under verification:** [the independent raster failure](../../evidence/P12/compatibility-browser/20261022T051710.780833Z/report.json)
records three focused passes and an Android-emulated canvas with zero canonical
line pixels throughout the 15-second check. The screenshot was inspected.
[Exact source before/diff and diagnosis](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
retain the original bytes. The fix defers draft redraw to idle and separately
reconciles repair previews after style readiness. Current focused and full
regressions remain required; no physical-device or general renderer audit is claimed.

**Recovery follow-up:** the reconciliation-only retry passed its desktop raster
assertions but caught an asynchronous drawing-adapter error during real context
loss. Current pinned MapLibre destroys the style in its target-phase loss
handler; the adapter had a queued animation-frame write to a removed source.
Stop/unregister the adapter in the canvas capture phase before source destruction,
then restart it after restored-style readiness. Dispose that exact listener on
renderer cleanup. [The failed recovery audit and retained first fix](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
remain separate from the next verification. Keep the no-pageerror assertion;
visible geometry alone cannot establish clean recovery.


**Current bounded verification, 22 October 2026:** the
[full compatibility matrix](../../evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json)
and [all 16 affected gates](../../evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json)
pass in the [920-cell composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
Earlier failures remain retained. This establishes the stated fixture/client
correction, not a repository-wide audit, physical-device or full product acceptance.

## CP-013: Inspect pinned dependency lifecycle before duplicating it

**OG20 topology recurrence, 23 October 2026:** the first native breadth run
assumed car `/locate` retained one-way opposites and a source loop remained one
physical native edge. Its [retained output/topology](../../evidence/P10/native-road-runs/20261023T082125.349473Z/report.json)
shows omitted opposites and a two-edge loop. Inspect actual pinned engine output
before asserting its representation. Catalogue-only locate now requests one-way
topology; routing/path options keep strict one-way enforcement. Native checks
require genuine `NO_ROUTE` for illegal reverse traversal and verify the actual
directed cycle. Independent Go fixtures cover a single closed physical edge;
do not label them native-engine proof. The pinned [locate serializer](https://github.com/valhalla/valhalla/blob/3.9.1/src/tyr/locate_serializer.cc)
serializes correlated edges, rather than enumerating the whole graph.

**Observed, 22 October 2026:** a custom container ResizeObserver duplicated
MapLibre 6.15's existing observer. Its initial unconditional `resize()` emitted
`movestart` despite unchanged dimensions, clearing a selected public tile before
style-recreation rehydration. All 110 new compatibility cells had passed, but the
unchanged predecessor workflow exposed the regression.
**Prevention:** inspect the installed, pinned dependency's current source and
lifecycle before adding another owner. Reuse its initial-event guard, throttling
and teardown. Run predecessor restoration/state-preservation tests in addition
to new feature checks; a new suite's pass does not establish integration safety.

**Evidence and correction under verification:** [the unchanged failed workflow](../../evidence/P12/workflow-browser/20261022T060239.734404Z/report.json)
and [exact previous helper/client source and pinned implementation](../../evidence/P12/compatibility-resize-regression/20261022T060542.922219Z/report.json).
The duplicate helper is removed; both renderers explicitly use native
`trackResize:true`. Current typed/location checks pass. The same unchanged
workflow and a new current full matrix/regression composition remain required.
No physical-device or broad dependency audit is claimed.


**Current bounded verification, 22 October 2026:** the
[full compatibility matrix](../../evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json)
and [all 16 affected gates](../../evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json)
pass in the [920-cell composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
Earlier failures remain retained. This establishes the stated fixture/client
correction, not a repository-wide audit, physical-device or full product acceptance.

**OG07 standalone-client recurrence, 22 October 2026:** the first example missed
the existing public adapter's narrow Fetch `omit` type boundary and its rendered
fixture defaulted to seven seconds despite the independent client's established
20-second initialization allowance. Inspect the pinned declarations/runtime and
existing helper before creating another adapter. Raw ingress and visible-raster
assertions remain required; initialization allowance establishes no performance
acceptance. [The retained attempts and correction](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#observed-harness-failures-and-corrections)
are separate from the final full inventories.

**OG07 test-process lifetime follow-up, 22 October 2026:** a restarted legacy
consumer was registered for cleanup inside a short subtest, so it was closed
before the following overlap case. Scope resource ownership/cleanup to the full
intended use, including fixture consumers spanning subtests. The [retained
failure](../../evidence/P13/upgrade-native/20261022T171502.914153Z/report.json)
and [owning correction](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#observed-first-attempts)
remain separate from current verification. No lifetime or semantic assertion is
relaxed to accommodate a fixture cleanup error.

**OG20 Node harness observation, 23 October 2026:** a new client error class used
TypeScript parameter properties, which the pinned Node strip-only loader rejects.
The [first model invocation](../../evidence/P10/road-selection-development/20261023-wire/model-first.stderr)
is retained; explicit property declaration/assignment follows the existing client
pattern and the [three model checks](../../evidence/P10/road-selection-development/20261023-wire/model-corrected.stdout)
pass. Inspect both browser compilation and the actual pinned Node loader when
adding shared test code; type-check success alone does not prove loader support.

## CP-014: Observe current bodies independently of protocol retention

**Observed, 22 October 2026:** the native directions response after stop
reordering returned HTTP 200 and the UI reached ready, but Chromium reported
`ERR_ABORTED` and its protocol body was no longer retrievable. The recorder
started at the response event but awaited an auxiliary header query before
starting JSON retrieval. Both unchanged focused root/subpath retries passed;
the capture failure is intermittent, not an inferred routing defect.
**Prevention:** inspect the pinned recorder's actual body-read lifecycle. An
earlier API call may still wait for request completion. Observe the current
browser response stream without replacing it, and perform header/privacy
checks independently. Keep capture errors visible and require the same route,
geometry/order, native cancellation and credential assertions. Do not replay an
old body as a current response or turn a missing capture into a pass.

**Evidence and correction under verification:** [the first failed capture](../../evidence/P09/directions-browser/20261022T094839.352339Z/report.json)
and [exact pre-edit source/diff and unchanged focused passes](../../evidence/P12/compatibility-directions-capture/20261022T095037.277208Z/report.json).
Full current search/directions verification is required; an earlier body-read
start is not a guarantee that every browser capture succeeds.

**Observed recurrence:** the immediate-read version passed six cases before the
bicycle route lost its protocol body at HTTP 200/ready. Pinned Playwright still
waits for request completion before requesting protocol bytes, so calling it
earlier does not capture the stream earlier. The next recorder observes a clone
of the exact current browser fetch response and returns the original unchanged.
It neither refetches nor replays data. Protocol header/privacy and native
cancellation assertions remain required. [The recurrence and pinned source](../../evidence/P12/compatibility-directions-capture/20261022T100035.252897Z/report.json)
are retained; selective and full verification remain distinct.


**Current bounded verification, 22 October 2026:** the
[full compatibility matrix](../../evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json)
and [all 16 affected gates](../../evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json)
pass in the [920-cell composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
Earlier failures remain retained. This establishes the stated fixture/client
correction, not a repository-wide audit, physical-device or full product acceptance.

## CP-015: Grant only the row-lock capability needed

**Observed, 22 October 2026:** the first OG07 native prepare failed because
`SELECT ... FOR SHARE` on the immutable artifact registry requires an UPDATE
privilege in PostgreSQL. A SELECT grant alone was insufficient. **Prevention:**
exercise actual least-privilege row locks. Where the application must lock an
operator-owned immutable row, grant UPDATE only on a constant, CHECK-constrained
guard column; retain denial tests for payload, identity and admission updates.

**Evidence:** [the initial native failure](../../evidence/P13/releases-native/20261022T132330.449190Z/report.json)
retains the exact database diagnostic and input snapshots. The [OG07 record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
records the correction and subsequent verification. This is a PostgreSQL capability
rule and does not authorize new application writes to operator admission state.

## CP-016: Compare time offsets rather than location identities

**Observed, 22 October 2026:** OG07 code review found that checking
`parsed.Location() == time.UTC` could reject a valid `+00:00` timestamp depending
on the host's local timezone. Go may associate a parsed numeric offset with the
local location. **Prevention:** validate the numeric UTC offset from `Zone()`;
keep source timestamps distinct and compare actual instants for allowed skew.

**Evidence and coverage:** [OG07's record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
records the pre-acceptance correction; [descriptor tests](../../internal/releases/manifest_test.go)
accept explicit `+00:00` and reject nonzero offsets. The
[current native proof](../../evidence/P13/releases-native/20261022T133430.326609Z/report.json)
retains the corrected source, race tests, 16 native inventories, schema and restart.
This is scoped parser proof, not a general source-date quality review.

## CP-017: Keep executing operations counted during drain

**Observed during OG07 review, 22 October 2026:** the first pool coordinator
could decrement a lease's in-flight count as soon as Close cancelled its context,
even if a backend callback was still executing. Retirement could then close that
backend before its callback returned. This was a code-review finding before
acceptance, not an observed production incident. **Prevention:** cancellation
signals work to stop; it does not prove work has stopped. Keep an operation guard
until the callback returns, then release the drain count. Enforce the deadline
again before projecting buffered bytes.

**Evidence and coverage:** [OG07's implementation record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
and `TestCloseWaitsForHandlerAndDeadlineCannotProject` in
[the pool tests](../../internal/releasepool/pool_test.go) retain a barrier-controlled
callback, concurrent Close and a late-write refusal. The
[current native/race run](../../evidence/P13/pool-native/20261022T153010.818513Z/report.json)
passes. This verifies local coordinator behavior; it does not prove distributed
process termination or allow callbacks to ignore their context indefinitely.

## CP-018: Review existing coverage and runtime before expanding tests

**Observed during OG20 rendered selection, 23 October 2026:** adding one panel
to the shared workspace invalidated every whole-web suite fingerprint. The
resulting serial five-configuration/two-base inventory repeated model/race/build/
asset prerequisites and overlapping journey steps across feature suites. The
run exceeded two hours with retained setup/browser retries before its broad
scope was explained. The user required a permanent rule for all future sessions
and phases: inspect existing test bodies before adding tests, extend or merge
appropriate coverage, and justify distinct tests and long regression selection.

**Prevention:** apply the mandatory [coverage/runtime preflight](../testing/AUTOMATION.md#mandatory-coverage-and-runtime-preflight)
and root `AGENTS.md`. Map assertions, reuse verified immutable prerequisites,
preserve isolated state and unique fault/domain/browser/path risks, and record
selection, required full gates, expected and actual runtime in the owner record.
Explain material scope/runtime expansion before dispatch. Do not replace exact
provenance or full acceptance with selective checks merely to save time.

**Evidence and limits:** the [source review](../../evidence/P10/road-selection-development/regression-overlap/report.json)
and [OG20 record](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/implementation.md#regression-overlap-review-requested-during-validation)
identify repeated prerequisites and overlapping keyboard/public-link steps.
No consolidation or speedup is yet implemented or measured; similar names alone
do not prove tests redundant. The in-flight inventory retains its original
assertions, attempts and scope. The rule is documented for every phase and session.

## CP-019: Compare the complete calculation snapshot

**Observed in OG21 review, 23 October 2026:** native direction IDs intentionally
exclude calculation time. Expired-staging save recovery originally compared set,
direction ID and alternative only; a different calculation timestamp could
therefore match a prior operation's geometry identity. This was a pre-acceptance
code-review finding, not a production incident.

**Prevention:** read the owning identity definition and distinguish geometric/
content identity from a complete calculation snapshot. Carry the exact native
UTC timestamp as an explicit reference pin and compare its literal value before
durable same-key replay. Do not round nanoseconds through JavaScript Date,
recalculate on retry or infer complete equality from a hash that excludes fields.

**Evidence:** [OG21 review and correction](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md#calculation-timestamp-pin-found-during-final-review),
[existing selection contract test](../../internal/savedroutes/selection_test.go)
and [independent native restart oracle](../../internal/routing/saved_selection_native_integration_test.go).
The existing tests were extended to refuse a changed time under the same key;
no separate suite was added. The owner retains earlier source-invalidated runs
and records current native/browser/restart verification separately.

## CP-020: Preserve validation errors without unnecessary native probes

**Observed in OG07, 23 October 2026:** a malformed-query adapter case returned
native-unavailable 503 before its owning handler's expected 422. The adapter
wrapped the existing validating handler with repeated full native probes. The
[failed native run](../../evidence/P13/search-adapter-runs/20261023T114748.791624Z/report.json)
is retained; the underlying native unavailability cause is unconfirmed.

**Prevention:** let the owning handler validate its grammar. Preserve unsuccessful
public statuses without an unnecessary native readiness probe, while retaining
read-model/context guards and a complete native proof before every successful
data projection. Do not remove successful-response admission/integrity checks
or hide the failure by changing expected statuses or adding automatic retries.

**Verification:** the same existing adapter fault test now sets a genuinely wrong
native marker, checks valid search/detail unavailable, and independently checks
malformed queries still return 400/422. The
[current native run](../../evidence/P13/search-adapter-runs/20261023T115331.300263Z/report.json)
passes at root/subpath and after actual database/process restart. Its
[owner record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-search-adapter--23-october-2026)
retains first failures and exact regression reuse. No original/product or rated
native-availability acceptance follows from this bounded engineering correction.


## CP-021: Apply path pins to removal as well as editing

**Observed in OG21 review, 23 October 2026:** annotation editing checked its
original path revision, but removal could append a tombstone for an old path
using the route's current revision. The UI exposes current-path edits, so an old
annotation ID must not become an implicit historical-edit capability. This was
found before acceptance, not in production.

**Prevention:** inspect creation, update and removal independently. A current
route precondition does not prove an object belongs to its selected path. Check
both pins inside the same authorized transaction. Durable same-command replay
remains governed by its original receipt and current authority; it must not
create a second effect.

**Evidence:** [OG21's current record](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md#live-path-replacement-and-annotations--23-october-2026-in-progress)
and the existing `ChangedReversedAndIdenticalRecalculationNeverCarryNotes` case
in [native tests](../../internal/savedroutes/native_integration_test.go) retain
old-note removal refusal and unchanged history. The initial current
[native/domain/restart run](../../evidence/P10/saved-route-runs/20261023T124936.958360Z/report.json)
passes; the live HTTP/browser/restart continuation remains under verification.


**OG21 manifest-size recurrence, 23 October 2026:** the canonical proof grew to
10,333,492 bytes after preserving every input and versioned artifact. The final
repository guard correctly refused it at its unchanged 10,000,000-byte candidate
limit. Preserve the exact original bytes in a hash-checked lossless archive,
compact JSON whitespace only, and prove parsed equality before adding the
explicit archival/review receipt. Never drop input or artifact hashes, ignore
the canonical proof, or raise the packaging limit to conceal this growth.
[The retained final failure](../../evidence/P10/saved-selection-final-checks/20261023T143345.600415Z/report.json)
and [lossless compaction closeout](../../evidence/P10/saved-edit-closeout/20261023T143800Z/report.json)
remain separate. This is a recording correction; accepted runtime assertions
retain their scope.

## CP-022: Recheck related authority before receipt replay

**Observed in OG19 review, 24 October 2026:** the new road editor initially put
section/road/current-catalogue validation in the mutation effect. Shared durable
replay intentionally skips that effect, while rechecking only the primary record
and actor. A successful command could therefore replay its receipt after related
road permission was revoked. No new domain write occurred, but the subject gate
was missing. The first full matrix was stopped for the fix; the
[review and exact interruption receipt](../../evidence/P10/road-authoring-development/20261024T001942.700413Z/matrix-interruption.json)
retain its narrower scope.

**Prevention/fix:** put read-only related-resource validation in trusted
`Mutation.Guard`, which runs in the same locked authority transaction before
receipt lookup/replay and before a new effect. Keep guards out of serialized
command bytes so older durable identities remain valid. Never put the guard in
request JSON or use an unlocked browser read as authorization.

The existing native road HTTP inventory now commits an editor-owned record,
revokes related road access, and checks identical-key replay plus fresh-create
refusal. A separate pure access contract pins pre-guard command bytes. Actual
current passing runtime/regression proof belongs to the OG19 implementation
record; this entry does not establish all-domain retry auditing or full product
acceptance.

## CP-023: Log actionable safe failure context

**Observed, OG19, 24 October 2026:** shared metadata setup returned only
`VALIDATION_UNAVAILABLE`; the [retained database log](../../evidence/P10/contract-runs/20261024T012430.860715Z/database-logs.stdout)
identified a geography measurement statement timeout. Provider failures similarly
required reading multiple command files to locate incomplete startup. The user
required proper system logging so diagnosis does not depend on assumptions.

**Prevention and fix:** new or changed failure boundaries record code-owned
operation/stage, request/run correlation, duration and safe error classification.
Area validation now emits correlated JSON with allowlisted SQLSTATE and context
state, preserving generic responses and all existing timeouts. Shared fixture
stage/readiness diagnostics retain live run IDs, stage times, attempts and safe
last-error categories. Never log raw SQL/arguments, private values, credentials,
arbitrary exceptions or panic stacks. Host load/free space are observations,
not proof of causality. Extend the existing telemetry privacy/fault test; separate
small readiness tests are justified by polling/deadline and retained-stage contracts
outside HTTP coverage. [Telemetry guidance](TELEMETRY.md#dependency-failure-diagnostics)
and the [OG19 record](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
own current verification; this index itself is not a passing test.
