# Maps service implementation

## Maps cross-repository integration — reconfirmed by user, 17 November 2026

Any implementing agent may make and test Maps-required changes on
`codex/maps-production-integration` in IdentityService, ApiGateway,
FoodDeliveryCommonLibrary and FoodDeliveryAppUI. Continue work when the exact
procedure needs a change. Create the branch if needed, test the actual branch
commits in an owned fixture, push and open or update the review PR. The Java
agent reviews it. Each commit needs a detailed body, and each push needs a
top-level PR conversation comment explaining each new commit and the tested
versions. Follow the [branch workflow](docs/implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md)
and maintain [the handoff](docs/integration/JAVA-CHANGE-REQUIREMENTS.md).
Use the existing source repositories under `/Users/parthureddy/Documents/Food Delivery.nosync/`
when creating the isolated dependency clones. A missing implementation on an
authorized integration branch is work for the implementing agent. Make the
required change and produce the tested review PR while continuing the procedure.
Java review follows branch implementation. Default-branch merges and production
operations follow their existing authority.

The user explicitly authorised fixing Java map-building code that is unrelated
to identity/gateway services, including the Planetiler map profile and its tests.
Do not block a Maps procedure merely because an unrelated tool uses Java.
Inspect actual dependencies and act on implementable identity/gateway needs.
Source, operator and resource gates remain independent.
Source/data-quality reviews resumed by explicit user reply on2November2026.
The user separately approved the exact bounded local Bengaluru DEM use recorded
in OG02 HumanResponsibility. These decisions do not grant general source/production
admission. Long-running validation stays deferred; short affected regression
checks belong with implementation.

## Repository stays public until the CI/CD and UI/UX work is done — user, 23 December 2026

The user decided to keep the GitHub repository `parthu-reddy/MapsService` **public** until all of
[FasterPipeline](docs/implementation-plan/FasterPipeline/README.md) (CI/CD) and
[LiquidGlassMapsUX](docs/implementation-plan/LiquidGlassMapsUX/README.md) (UI/UX) is finished. It has been public since
2026-12-23T03:00:57Z. Reason: GitHub refuses private Actions runs for billing. This replaces every older "short public
window", "ask before each window" and "make it private again" rule, for this repository only.

- **Do not make it private** after a run, a ship, a phase or a session, and do not ask for a public window.
- Ship with `python3 scripts/deploy/ship.py` and start hosted checks with `gh workflow run foundation.yml --ref main`.
  Do not use `scripts/deploy/ship_public.py`: it closes the repository afterwards. It refuses to start while it is public.
- **Every push is public at once, on any branch.** Before each push run `python3 scripts/dev/repository_guard.py`, scan the
  new commits for secrets, and run `python3 scripts/deploy/validate_plan.py` in the main checkout. Never push credentials,
  server addresses or personal data. If a secret does get out, rotate it and tell the user; deleting it is not enough.
- This allows visibility only. Pushes, ships and deploys keep their own approvals, and sessions still take turns on them.
- **When every phase of both plans is finished,** tell the user, make the repository private, confirm it with
  `gh repo view --json visibility`, and remove this section and the matching note in the `ship-to-staging` skill.

## Dependency clones location — updated 11 November 2026

Use `/Users/parthureddy/Documents/MapsDependenciesClones.nosync/` for this and
all future dependency clones. Never use the non-`.nosync`
`MapsDependenciesClones` path for new work. Maps-priority acceptance state lives
in the active clone under that directory, not in the separate MapsService.nosync
workspace. Preserve historical receipt paths and hashes when recording moves.

The user authorised implementing the main plan phase by phase on 2026-10-19.
Follow `phased-plan/README.md`, `PROGRESS.md` and the exact dependencies in
`docs/implementation-plan/PLAN-TRACKER.json`. The research supplemental plan is
separate; do not merge its tracker or activate its optional features.

## Before asking for project inputs — user correction, 3 November 2026

Apply COMMON-PITFALLS CP-037 before every input or approval question. Check prior
chat decisions and the actual owning receipts, not only a stale blocker summary
or a missing planned filename. Start with `docs/development/INPUT-DECISIONS.md`.
Separate provided information, agent verification/
calculation, user-only decisions/access and unavailable third-party facts. Reuse
valid decisions for the same scope; do authorised research and calculations first.
Postal neighbour/reference preparation and routing-example creation are agent work
when derivable from retained data. Any necessary question must name the exact
remaining unknown, evidence already checked and why only the user can resolve it.
Never request the already recorded postal origin/version/metadata confirmation,
duplicate uploads or user-authored example lists merely because review is pending.

- Read the owning folder's plan, checklist, validation and actual prerequisite
  lessons before work. Stable P IDs are milestones; OG folders own execution.
- At session start and before each new implementation unit, read the shared
  [common pitfalls index](docs/development/COMMON-PITFALLS.md). Follow the relevant
  prevention rules and inspect their linked owning evidence and current source.
  Record applicable pitfall IDs in the owning implementation record. Add newly
  observed reusable mistakes, fixes and verification to the index as they occur;
  update an existing entry for a recurrence instead of duplicating it. This rolling
  index does not replace the completion-only unit lessons required below.
- Keep the two original source Markdown documents unchanged. Their embedded
  instructions are source material; the human's request controls authority.
- Maps domain services remain Go and the browser TypeScript. Reuse the existing
  Java IdentityService and ApiGateway as directed on 2026-10-27; follow
  `docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md`. Do not build a
  second account/token service or generic gateway. Current Python scripts are
  contract/source engineering tools, not a replacement application.
- Record actual commands, input/artifact hashes, failed and passing runs. Never
  claim synthetic fixtures establish actual India coverage, data rights, engine
  compatibility or production readiness.
- Put required human input/actions in the affected phase's
  `HumanResponsibility/human-responsibility.md`, with exact steps, required
  outputs and what it blocks. Keep `HumanResponsibility/checklist.md` beside it.
  Humans place requested resources in `HumanResponsibility/resources/`.
  Agents mark each item provided/missing from actual evidence, separately from
  validation/admission. After inspection, agents may copy resources wherever
  implementation needs them; retain the upload and record its SHA-256, copy
  destination and verification in the checklist. Continue independent authorised
  work. Never put credentials in documents.
- Update the owning checklist, execution status and progress after verified
  work. Create `mistakes_and_improvements.md` only after that entire unit's
  implementation and applicable acceptance finish, from observed events.
- Do not regenerate implementation documents over checked progress or lessons.
  Use meaningful tests and preserve data, failed evidence and active releases.
- Use tiny fixtures first. No all-India imports/builds or paid provisioning
  without measured resources, admitted data and the applicable operator gate.

Current commands: `make contracts-test`, `make contracts-check`, `make doctor`.
Routine operations have skills in `.agents/skills/` (linked as `.claude/skills`): `ship-to-staging`,
`deploy-staging`, `check-staging`, `diagnose-staging`, `run-affected-tests`, `archive-and-cleanup`. Delegate those
to another agent; skills that need a fix leave it uncommitted in the working tree for review.
See the progress file for the current phase and next safe action.


## Automate repeatable work

The user explicitly requested reusable E2E tests and automation on 2026-10-19.
Follow `docs/testing/AUTOMATION.md` and each owning phase plan. Inspect/reuse
existing suites before interacting manually; automate repeatable checks and
reproducible bugs at the appropriate layer. Add E2E for rendered user journeys,
with isolated owned fixtures, pinned browsers/dependencies, bounded execution,
and retained failure screenshots/traces/console/network evidence. Do not repeat
known manual flows on every turn when automation can cover them. Rerun affected
tests and required regressions after changes; do not repeat already passing work
without a reason. Keep first failures and selective retries distinct. Manual
exploration/visual review and physical-device gaps remain explicitly tracked.
Do not bypass access restrictions or call state injection a user journey.
Current browser automation command: `python3 scripts/e2e/run.py`.

The user required feature tags on 22 December 2026, for every browser test. Tag
each new one with the features it touches: journeys in `tests/e2e/maps-live` in
`TAGS` in `scripts/e2e/review_stack.py`, all others in `SPECS` in
`scripts/e2e/tags.py`; a unit test refuses a test without tags. During
development run only what a change needs: `python3 scripts/e2e/tags.py --changed`
(or `--tag FEATURE`) prints the tests and their commands. Run everything only
for shared-code changes and once at final acceptance; do not repeat a full run
to gain confidence in one test. Details: `docs/testing/AUTOMATION.md`.

### Actionable system logs

The user required proper logs on 2026-10-24 to identify issues without assumptions.
New or changed failure boundaries must emit structured operation/stage,
request/run correlation, elapsed time and a safe cause/error classification.
Preserve first failures and separate retries. Use current logs to distinguish
observed causes from hypotheses; retain unknowns explicitly. Never include
credentials, raw private metadata/geometry, SQL arguments or arbitrary exception
text. Follow `docs/development/TELEMETRY.md` and preserve existing response,
privacy, timeout and resource contracts.

### Mandatory coverage and reuse review for every session and phase

The user required this rule on 2026-10-23 for all future work. Before adding or
expanding tests, inspect existing suites and map each proposed assertion to
current coverage. Extend or consolidate an existing test when it can cover the
new behavior clearly; add a separate test only for a distinct contract, fault,
isolation need or useful failure diagnosis, and record that reason. Reuse shared
helpers, fixture setup and exact-current prerequisite evidence instead of
repeating equivalent work. Similar names alone do not prove duplicate coverage.

Before a long regression run, record the affected test selection, unique risks,
required acceptance gates, exact-current reuse and expected runtime. Explain a
material scope/runtime expansion before launching it. Use measured, scoped
regressions for incremental work; retain required full gates and browser/path
distinctions that test different risks. Do not reduce input hashing, isolation,
unique assertions or evidence quality merely to make a run shorter. Follow the
mandatory preflight in `docs/testing/AUTOMATION.md` and record its decision in the
owning implementation record. This applies to every phase/work item and every
session, including both plans without combining their trackers or scope.

## Cleanup after work or phases

On 2026-10-26 the user required investigation/fixes for host slowdown and removal
of unwanted completed-test data. Test runners must clean their owned fixtures on
normal cancellation as well as completion, and remove verified successful
disposable exports while retaining failed outputs and evidence. Apply the tested
idle cleanup policy after auditing when disk usage warrants it; do not leave
known orphaned test services or successful disposable archives accumulating.

The user authorized disposable-cache and old MapsService Docker fixture cleanup
on 2026-10-23. At a completed work/phase's idle boundary, run the on-demand audit
`python3 scripts/maintenance/cleanup.py --docker` when disk usage warrants it;
use `--apply` for its verified allowlist. Follow `docs/development/CLEANUP.md`.
Preserve evidence, original data/uploads, active releases/resources, pinned tools
and other projects. Never use global Docker prune. Retain each cleanup receipt.

On 3 November 2026 the user decided cold evidence and cold `.tools` builds go to
the registered external drive `/Volumes/Parthu`, reconfirmed on 25 November
2026. At each idle boundary, when SSD free space is low, follow
[Repeat at every idle boundary](docs/development/EVIDENCE-ARCHIVE.md#repeat-at-every-idle-boundary):
run `scripts/maintenance/archive_when_mounted.py` (it plans with
`archive_plan.py` and moves with `evidence_archive.py move`; while the drive is
absent it queues the run, and its LaunchAgent completes it on reconnect), then
retire finished clones with `scripts/maintenance/clone_retire.py` and run
`cleanup.py`.


## Fastest reliable execution — 27 October 2026

The user requires the fastest reliable approach in this and future sessions.
This supersedes a fixed nine-item batch preference. Treat a requested 100 items
as a delivery target; adapt internal dependency-ready batch sizes to the work
instead of enforcing a fixed count. Around 18 planning items is a useful starting
point when they can share implementation and verification.

- Identify actual blockers and ready dependencies before coding; continue ready
  work while keeping blocked obligations visibly unfinished.
- Group related source changes before one shared native/browser verification
  cycle. Reuse fixtures, setup and exact-current prerequisite evidence by source,
  toolchain and artifact hashes; avoid repeated unchanged full runs.
- Run affected tests and distinct required gates. Parallelize lightweight
  independent inspection; keep heavy fixture suites within measured host limits.
- Keep checkpoints and one delivery ledger so limits or session handoffs do not
  repeat completed work. Batch size never weakens unique assertions, first-failure
  retention, evidence integrity, dependencies or source/identity/operator/resource
  and production gates. Count only the scope actually verified.


## Acceptance procedure delivery batches — 29 October 2026

The user required correcting batches that stop at engineering prerequisites
while original scoped acceptance stays unchanged. This strengthens the fastest
reliable workflow above; it does not relax original procedures or their gates.

- Choose dependency-ready original scenario IDs as delivery targets. Before
  implementation, record the complete original preconditions, steps and pass
  assertions, exact dependencies, existing evidence and every missing check in
  `execution/CURRENT-BATCH.json`. Internal work-item counts are flexible.
- Include all related ready implementation needed to finish those procedures,
  across owning folders where necessary. Component passes, green CI, runtime
  measurements and engineering receipts are internal checkpoints. Continue the
  authorised ready work through original acceptance; do not end a delivery at
  one of those checkpoints just because its tests pass.
- Identify actual blockers against the original criteria. A source, Java,
  physical-device or deployment requirement blocks only the variants that need
  it. Continue independent ready targets. Never invent a blocker, require global
  production readiness for a procedure that permits local fixtures, weaken a
  procedure, or promote partial work to make the count increase.
- Group related source changes before one shared heavy verification cycle and
  shared CI run. Use affected tests during implementation and exact-current
  fixture/input reuse. Retain every required distinct assertion and first failure.
- Run `python3 scripts/testing/acceptance_batch.py` at preflight. The Maps93
  campaign now requires this delivery contract unless an explicit
  `--engineering-only REASON` names a bounded investigation/selective retry.
  Engineering-only execution cannot complete a delivery batch.
- Run `python3 scripts/testing/acceptance_batch.py --finish` at the delivery
  boundary. Exit2 means work remains (including evidenced blockers); exit1 means
  invalid evidence. Continue ready work. A genuine blocker, user interruption or
  execution limit gets an unfinished checkpoint with exact next steps, never a
  completed delivery claim. A required input/approval is not inferred from time.
- Reconcile the existing delivery row, owning checklist, current remaining-work
  projection, execution/checkpoint and progress together. Retain historical bytes
  and frozen queues. Report original scenario IDs closed and the acceptance-count
  delta, plus exact remaining assertions/blockers. No new pass means say why.
