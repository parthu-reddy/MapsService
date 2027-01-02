# Repeatable validation and E2E automation

**Owner reaffirmation — 6 November 2026:** add or extend reusable E2E coverage
for repeatable rendered journeys and browser bugs. This supersedes the temporary
no-new-E2E instruction in the Maps integration takeover. Inspect existing tests
first, retain meaningful unit/contract coverage, and do not repeat a passing
manual journey when its exact-current automated check is available.

### Java-backed local Maps browser check

Reuse `scripts/e2e/maps_session.py` and the pinned `tests/e2e` dependencies.
The default controlled-response suite remains distinct from the real local
Java/Redis/PostgreSQL/gateway/Go/domain journey. With the disposable local stack
and its ordinary HTTPS Quick Tunnel already configured, run:

```bash
python3 scripts/e2e/maps_session.py --origin "$MAPS_PREVIEW_ORIGIN" --live-stack --project chromium-desktop
```

For an independently provisioned review stack, set
`MAPS_LIVE_COMPOSE_PROJECT=maps-review-<id>` before running the same command.
The runner checks the Compose ownership labels and keeps fixture SQL and OTP
reads in the selected project. Leave it unset for `maps-local-identity`.
A review project may use `https://maps-review.test` with a test CA trusted
only inside its disposable browser environment. Certificate verification
remains enabled.

#### One command for the review stack, in all five engine profiles

`scripts/e2e/review_stack.py` prepares everything the live specs need on one owned `maps-review-*` project, runs them
through `maps_session.py --live-stack`, and removes only what it created:

```bash
python3 scripts/e2e/review_stack.py all
```

`up`, `run [--profile P] [--journey J]` and `down` do one step each. It uses the published gateway pin, a verified
IdentityService jar, and the existing `scripts/dev/local_*_fixture.py` scripts. Set `MAPS_LIVE_COMPOSE_PROJECT` for a name other than
`maps-review-live`. Preparation takes about two minutes when the images are present; a missing input is named before
anything starts. Origin `https://localhost:8444`, throwaway certificate, base path `/` only (the server's proxy answers
404 below `/maps-service`).

- **Run only what a change needs.** `run --changed [BASE]` picks journeys from the files changed since `BASE` (default
  `main`); `run --tag postal` picks a feature. A shared or unrecognised file picks every journey and is named. Add
  `--profile chromium-desktop` while developing; run all five profiles once, on the final code.
- **Add a browser test only for an important case** (user, 22 December 2026): a serious failure that only a real browser with
  real accounts can catch, such as private data reaching another account, access after sign-out or revocation, a wrong or
  private download, or a copied link that exposes private data. Check existing suites first; cover the rest with unit tests.
- **Videos for a person to review** are opt-in: `scripts/e2e/videos.py record`, then `index`, writes them with an offline
  `index.html` to `evidence/P15/P15-T025/videos/<run id>/` in the main checkout (git-ignored). They are ordinary runs with the
  ordinary assertions, and each suite, base and browser that already ran is skipped. The real-account suite is filmed only on an
  owned `maps-review-*` stack on `https://localhost`; its throwaway codes are visible, and traces stay off. Never share or
  commit these files. Videos have no sound and do not replace the screen-reader checklist.
- **Every new browser journey gets tags** (user, 22 December 2026). Add it to `JOURNEYS` and `TAGS` in
  `scripts/e2e/review_stack.py`, tagged with every feature it touches, and give a new feature folder a line in `OWNED` in `scripts/e2e/tags.py`.
  `tests/foundation/test_review_stack.py` fails for a test without tags. Every other browser spec is tagged in `SPECS` in
  `scripts/e2e/tags.py`; the two long suites, workflows and compatibility, test by test. `python3 scripts/e2e/tags.py --changed`
  prints the affected tests of every suite with the command for each, and starts nothing. `tests/foundation/test_tags.py` fails
  for a spec without tags, and for a test that uses a feature's own controls without its tag. Five older specs (`OTHER_SPECS`) need their own
  preparation and are still run with `maps_session.py`; tags do not select them.
- **VoiceOver journeys** (P15-T025) live in `tests/e2e/voiceover`, outside `review_stack.py`: they need no account, speak
  aloud and take the keyboard, so CI never runs them. They are tagged in `scripts/e2e/tags.py` like every other spec, which
  names them when a change affects them but suggests only the silent `check`, never `run`. `python3
  scripts/compatibility/voiceover.py check` tests their fixture and page text silently; `run` needs the user's agreement
  to that time; `approve RUN` records the wording after the user has read it. Until then the result is "awaiting approval".
- Each journey runs alone, in its own browser run. `evidence/P12/review-stack/<stamp>-journeys/summary.json` reads
  every result from Playwright's report and links the raw evidence. A failed journey also keeps container states and logs.
- The app offers place search only with a national release attached, and saved routes, relations and analysis only
  without one. The stack's `release-fixture` publishes one synthetic release set that forwards to the stack's own
  search, postal and routing services. Journeys that need both reload between them (`reloadWithRelease`).
- P15-T016 needs one-minute credentials, so `run` restarts IdentityService around it.
- The fixture raises two gateway budgets for one client address (sign-ins an hour, public requests a second), because
  every actor and engine shares it. These runs therefore say nothing about those limits.

For the complete controlled-response lifecycle inventory, omit `--origin`.
The runner builds the existing session-app fixture, binds it only to loopback,
starts its own ordinary Quick Tunnel and stops both owned processes afterward.
It requires pinned cloudflared 2026.10.4 in `.tools/cloudflared/2026.10.4/`, or
`MAPS_CLOUDFLARED` pointing at that installed official binary. Root and subpath
have distinct browser contracts:

```bash
python3 scripts/e2e/maps_session.py --project chromium-desktop
python3 scripts/e2e/maps_session.py --base /maps-service/ --project chromium-desktop
```

Both modes keep browser certificate verification enabled and add no email gate.

The live runner requires the exact configured temporary hostname and the
synthetic area and routing fixtures. It uses rendered phone/code controls and
real current Java sessions. The area case imports, saves, reloads and archives
a private area, then checks cross-tab sign-out and continued public rendering.
The routing case calculates a native route, saves the exact selected path,
reloads it with an exact decimal annotation, saves a road interval and inspects
a private road note. It then checks that sign-out closes private reads. The
routing fixture needs selection staging and the operator's pinned native road
catalog. Use `--grep 'real Java sign-in'` for an area-only fixture.

The same live area journey now covers private resource search/document/tile,
My areas, synthetic postal lookup/neighbour/source/directory-only/unknown controls,
and supplemental current-approved spatial relations API assertions. The routing
journey also archives/restores the saved path and checks calculated/saved native
road metadata. The current journey also renders saved-area relation selection and compares two
current private areas, protected name search/details, explicit export generation
and fresh download, artifact-epoch clearing, and synthetic terrain/hillshade with
actual configuration withdrawal/recovery. Earlier API-only receipts keep their
original scope. See docs/integration/java-identity-runtime/LOCAL-FEATURES.md.

After the existing synthetic native-routing fixture is configured, provision the
bounded postal fixture with `python3 scripts/dev/local_postal_fixture.py` using
the pinned Go environment. This runs actual intake/import/graph tools and configures
a separate read-credential volume; it never admits real data. Its recipe and byte
hashes are recorded under `.tools/local-identity/postal-fixture.json`. The explicit
release pin keeps the feature included in subsequent local stack commands. Local
`down` checks ownership and removes the new external postal credential volume.

The local operator editor and road grants are explicit fixture setup after
sign-in. Each case ends its issued session and withdraws its synthetic grant.
The area case archives the saved area. Immutable domain and audit rows remain
until the owned fixture database is removed.

This trusted-HTTPS mode keeps certificate verification enabled. The live spec
never mocks authentication or domain responses. It disables raw auth traces,
video and automatic screenshots to avoid retaining cookies/codes; it saves
masked screenshots and finite operation/status diagnostics instead. Codes stay
only in process memory. All fifteen current fixture/config inputs are frozen before execution.
Exact input hashes, pinned browser version, first failures
and selective reruns remain under `evidence/integration/java-identity/browser/`.
These are local synthetic engineering results, not original acceptance credits,
physical-device proof, real-data admission or Oracle deployment acceptance.

The focused controlled-response resend regression can reuse the same trusted
full-Maps preview without provisioning another browser harness:

```bash
python3 scripts/e2e/maps_session.py --origin "$MAPS_PREVIEW_ORIGIN" --project chromium-desktop --grep 'requesting a new code'
```

Other controlled lifecycle cases use the dedicated session-app fixture and its
private-preview controls. Do not run that entire inventory against the full map
and call fixture mismatches product regressions. In particular, public map view
storage is valid and differs from the minimal harness's empty storage assertion.

FoodDeliveryAppUI already contains `AuthForm`, `useOtpLogin` and
`SessionManagementModal`; inspect and reuse their presentation for future UI
consolidation. Its bearer-token `authApi`/`tokenStore` are a different protocol
from Maps' opaque HttpOnly cookie/CSRF boundary and must not be copied into Maps.
The current narrow Maps entry adapter does not commission a replacement login UI.

**Java identity/gateway reuse — 27 October 2026:** existing Keycloak-specific tests remain historical protocol coverage. For the revised integration, inspect/reuse the Java service suites plus Maps domain/recovery/hosting tests and add combined-path assertions only where missing. OIDC-only callback checks are conditional; the [reuse plan](../implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md) defines retained outcomes. No Java integration pass is inferred from either project independently.

The user requested automation on 2026-10-19: do not repeat work that can be
automated. This applies to agents resuming any phase in either plan. The plans
and their execution trackers remain separate; this rule activates no optional
supplemental feature.

1. Inspect existing tests, helpers, fixtures and current evidence first. Reuse or
   extend the correct suite instead of manually repeating a known browser flow.
2. Turn reproducible bugs and repeatable user journeys into meaningful automated
   tests with independent expected results. Use unit/contract/integration tests
   for their appropriate boundaries and E2E for rendered user journeys. Do not
   write redundant tests merely to increase a count.
3. Use real rendered controls and isolated owned fixtures for browser E2E.
   Do not replace the workflow with application-state injection or direct API/DB
   setup and call that an end-to-end user journey. Native dependency probes remain
   separate, honestly labelled integration evidence.
4. Provide a documented reusable command. Pin dependencies and browser revisions,
   bound time/resources, isolate test state, and preserve unrelated data/releases.
   Keep npm/browser caches within the project; do not repair global caches with
   privileged ownership changes just to run project tests.
5. Keep the original failed attempt, screenshots, trace, console/network logs,
   exact input/build/browser identifiers and outcome. Automatic retries are off
   for acceptance runs. Label selective reruns separately from a fresh full run.
6. After a fix, run affected tests and required regressions. Once they pass, do
   not repeat the same manual checks or broaden/repeat suites without changed
   inputs, a failure, a coverage gap or a required acceptance gate.
7. Use manual interaction for initial exploration, visual review that needs human
   judgement, debugging a new gap, or checks automation cannot faithfully cover.
   Record the remaining manual cases explicitly, including physical Android/iOS
   touch tests; viewport/touch emulation does not prove a physical device.
8. A blocked UI tool is an environment finding, not a product failure. Do not
   bypass access restrictions. The user explicitly requested a reusable browser
   E2E suite; it runs isolated test browsers against owned local fixtures, not
   the user's browser session. Real source rights, data coverage, permissions,
   production capacity and deployment approval still need their own evidence.

## Mandatory coverage and runtime preflight

Completed-test resource ownership: every runner must stop/remove its owned
fixtures on success, failure and normal cancellation. Use the existing
`scripts/dev/owned_process.py` supervisor and cancellation handler for bounded
commands; a subprocess timeout alone does not ensure fixture teardown. Preserve
first-failure logs/traces and failed/interrupted build outputs. Successful
verified disposable exports should be removed by their creating runner, retaining
their hashes and inspection results. At an idle work-item boundary follow
`docs/development/CLEANUP.md` for the tested cleanup audit/apply when disk usage
warrants it. Keep previews, source uploads, evidence and pinned tools; never
stop unrelated project work to make a test pass.

The user required this on 2026-10-23 for every future session, phase and work
item. All owners follow this shared rule through the root `AGENTS.md` and their
existing plan references. It applies to either plan without merging their scope
or activating supplemental work.

Before adding, expanding or reorganizing tests:

1. Read the relevant existing test bodies, helpers, fixtures and current evidence.
   Map every proposed assertion to its current owner/test, identifying the actual
   coverage gap. Similar test names or shared UI steps are not sufficient proof
   of duplicate assertions.
2. Prefer extending an existing test when the new assertion belongs to that same
   clear journey or contract. Consolidate proven overlapping coverage and share
   helpers/setup. A separate test is appropriate for a distinct contract, fault,
   isolation requirement or failure diagnosis; record why it is needed. Avoid
   replacing independent checks with one long, fragile scenario.
3. Identify repeated model/native/build/asset prerequisites. Run an equivalent
   prerequisite once per verified input/toolchain/artifact key and reference its
   immutable report where the harness supports safe reuse. Preserve exact
   provenance and per-test mutable-state isolation. A shared fixture must not
   make tests depend on execution order.
4. Record the planned regression inventory, affected source/behavior, distinct
   browser/viewport/hosting-path risks, required full acceptance gates, reuse
   decisions and runtime estimate from available measurements. Choose affected
   tests plus appropriate shared smoke checks for incremental work. Run broader
   matrices when changed risks, unknown/shared impacts or required acceptance
   gates justify them; explain material scope/runtime expansion before launching
   it. Do not automatically multiply every test by every configuration.
5. Preserve all unique boundary, negative, authority, cancellation and recovery
   assertions when merging. Different domains/endpoints can have similar failure
   names but require independent coverage. Do not silently narrow input hashes,
   treat selective proof as full acceptance or omit a required gate for speed.
6. Record the existing tests reviewed, assertion mapping, extend/merge/new-test
   decision and reason, selected commands/reuse, actual elapsed time and retained
   failures in the owning implementation record. State any unmeasured expected
   savings honestly. Keep original scenario procedures/statuses and evidence.

The current [road-selector overlap review](../../evidence/P10/road-selection-development/regression-overlap/report.json)
identifies repeated prerequisites, whole-web fingerprints and overlapping journey
steps. It is a source review, not proof that consolidation has been implemented
or that runtime savings have been measured.

## Proving guards red — 27 November 2026

Use `python3 scripts/testing/mutate.py SPEC --out DIR [NAME ...]` instead of a new
per-batch mutation harness. SPEC is a JSON list of `{name, file, old, new, command,
expect}` entries kept beside the tests (for example
`tests/maintenance/mutations/`). Each distinct command must first pass unmutated.
A mutant counts as `killed` only when the command fails and its output contains
`expect`, the target test (CP-066). Otherwise it is `killed_elsewhere` or
`survived`, and the script exits 1. Keep each `--out` directory as evidence.
Each run plants its defects in disposable copies, several at once, and never edits the checkout, so other work may go on
beside it (CP-113). Generator tests under `tests/performance` and entries marked `alone` run one at a time; keep the machine quiet for those.
`scripts/testing/mutation_verdicts.py` runs every spec, keeps the verdicts in one record and compares two records.

## Live navigation — 26 December 2026

`node scripts/navigate/replay.mjs` drives 200 made-up trips for each case through the page's own trip code in about three seconds, and exits 1 when a promise in
the `validation.md` of Phase 1, 2 or 3 of `docs/implementation-plan/LiveNavigation` is broken. It also counts the requests for new routes, with a made-up service. Run it after
every change of `LIMITS` in `apps/web/src/navigate/progress.ts`, `REROUTE` in `reroute.ts`
or `SPEAK` in `cues.ts`. One part alone: `--part route`, `reroute` or `voice`.
`python3 scripts/e2e/navigate.py` runs the rendered trip on an emulated iPhone, on its own build of the page: no Docker. Pictures stay in its run folder.
No real person's positions belong in either; `tests/map/drive.mjs` makes them.

## Before a ship — 23 December 2026

`python3 scripts/deploy/preflight.py [--commit REF]` runs the guard, `foundation`, `deploy`, contracts and the address scan on a clean copy of the commit
(default `origin/main`). `ship.py` runs it first. A pass is recorded per commit and reused. It adds to the hosted checks and replaces none.
`ship.py --plan` says what a ship would build, restart and carry, and changes nothing. A ship that would change nothing ends early.
`ship.py --status` shows the running or the last ship and its stage, so no hand-written wait loop is needed (CP-099).
When a ship ends it warns for each stage over `config/deploy/pipeline-budgets.json`; the outcome does not change.

`stack.py verify`, and so every deploy, finds the sign-in screen by following the files the page's scripts name.
After a ship, `node scripts/testing/staging_main_checks.mjs OUT_DIR` checks the main journeys on the live site once (map,
search, place, PIN, directions with its steps and a dragged stop, the same in dark and on an emulated iPhone, and the way to the sign-in form of labouffe.in); nobody signs in.
`--preview` runs the same journeys, and saved places and Studio against a stand-in, on a page that is built but not shipped.

`python3 scripts/testing/pipeline_checks.py phase6 --measure HEAD --after RECORD` proves these. It needs five preflights of one commit,
on a quiet Mac, and a verdict record made with `mutation_verdicts.py collect`. A defect that was not run must be named with `--allow-missing SPEC:NAME`.

## Current reusable suites

### Boundary lookup and real-map cleanup before identity integration — 3 November 2026

Use `python3 scripts/e2e/private_projections.py`, then the distinct
`--base /maps-service/` variant. Optional `--project chromium-desktop` and
`--grep REGEX` select a bounded retry; retain it separately from a full matrix.
The runner reuses pinned Playwright/browsers, the existing static-server/inventory
helpers and the project's guarded MapLibre worker/build transform. The current
14 contracts exercise actual React components with a real MapLibre reference
canvas and explicitly mocked API transport. Earlier eight-contract receipts used
null map arguments and remain historical at that narrower scope. The current
pixel/source assertions prove overlay rendering, style reconstruction and
revocation cleanup on the reference canvas. They do not authenticate through
Java or establish an actual native API/browser/identity composition. Existing
native/rendered product suites remain required at integration.

The original eight contracts cover current-resource denial, account changes,
withdrawn inspection results, delayed-response fencing, exact tab-memory draft
recovery and malformed authority-response refusal. Three additional boundary
contracts use the existing `/api/v1/areas/at-point` API through coordinate search,
reverse lookup and real pointer clicks. They retain every permitted match via
bounded pagination, declare ambiguity, enforce private/no-store and reject
malformed summaries. Three renderer contracts inspect actual source features and
PNG pixels for saved-area, route and road overlays before/after style reloads and
revocation. Validate current resources before redisplaying drafts; a valid
session or a bare HTTP200 is insufficient.
Snapshots, planned/observed inventories, first failures, browser traces and safe
diagnostics are retained under `evidence/P12/private-projections/`. Successful
owned static exports and servers are removed; failed exports remain for diagnosis.

### Reproducible benchmark evidence and source review — 1 November 2026

Run `python3 scripts/performance/probe_benchmark.py --output evidence/P14/benchmark-runs/UNIQUE-RUN` for same-environment reproduction, a declared controlled change and actual correctness/security evidence vetoes. The [procedure](../development/BENCHMARK-EVIDENCE.md) records raw failed/passing runs, exact executed inputs and explicit diagnostic-only eligibility. Use the affected client/verifier tests there; unchanged arrival-generator/native/browser suites can be reused only by exact input/artifact hashes. The same page documents the bounded four-topic source-semantics review; a review pass does not complete its unmet features or final dossier.

### Physical backup, PITR and fallback — 30 October 2026

Use `python3 scripts/recovery/probe.py --output evidence/P15/backup-runs/UNIQUE-RUN`.
The [owning recovery procedure](../development/BACKUP-RECOVERY.md) records the
bounded encrypted-object format, private key handling, exact current prerequisite
reuse, actual domain checkpoints, PostgreSQL base/manifest/WAL verification,
fenced target readiness, corruption/missing-WAL refusal and older verified
fallback. All involved databases are owned local fixtures; no existing database,
Java service or public provider is stopped or modified. Preserve first failures
and all independently hashed checkpoint states. Run shared CI after these native
fixtures finish. Retain every120second command limit. If the full race inventory
cannot finish under a serial execution budget, retain its partial results and
reuse only terminal passing package identities after exact-current source/artifact
checks; execute unfinished packages and unexecuted gates in separately bounded
continuations. Do not increase deadlines or call a composite result a fresh full pass.

### Independent performance diagnostics — 30 October 2026

`node --test --test-concurrency=1 tests/performance/load.test.mjs` validates the
bounded open-arrival generator against actual isolated HTTP stalls, generator
delay, HTTP failures/timeouts and cancellation. Set `MAPS_PERFORMANCE_EVIDENCE`
to a new evidence directory to retain every offered/dispatched/unsent row and
all latency populations before assertions. These are generator correctness
checks; they do not rate Maps capacity.

`python3 scripts/performance/probe.py --output evidence/P14/diagnostic-runs/UNIQUE-RUN`
runs those checks and one pinned Chromium case on an owned native public snapshot
and a real rendered PMTiles viewport. Use an unused output basename. The same
viewport runs with all four cold/warm browser-reader and edge-cache combinations.
Logical tile requests, browser HTTP ranges/body bytes, edge hits and origin HTTP
reads/body bytes are reported separately. Browser response-body observations
independently reconcile the edge counters. The browser cache is the explicit
tile-reader memory cache; no browser HTTP-cache or physical disk-cache claim is
made. The origin serves its verified in-memory public snapshot.

`--reuse-prerequisites <prior-report.json>` reuses only completed load/native/build
children after current child-source, tool/version, artifact and binary checks.
The browser, edge cache, counters and native hosting services execute fresh.
First failures, renderer traces/screenshots and raw range diagnostics remain;
successful owned runtime scratch and services are removed. This fixture cannot
establish rated load, full P14 dependencies, source/Java or deployment acceptance.

Editor/map browser suite under `tests/e2e/`:

```sh
python3 scripts/e2e/run.py
```

The runner performs a locked setup/build when needed, owns temporary static
servers, serves the hash-checked recorded archives through its own capped native fixture,
and writes a new immutable run directory under `evidence/P02/e2e/`. See the E2E
README for exact selection/browser commands and acceptance limits. A failed
setup is retained as failed setup; it is not a zero-test green result.

### Native engine job suites

| Command | Makefile target / recipe | Scope and ownership |
| --- | --- | --- |
| `make engine-jobs-test` | `python3 scripts/implementation/probe_engine_jobs.py` | Bounded native engine build and validation jobs (OG06); tiny synthetic baseline. |
| `make engine-regional-jobs-test` | `python3 scripts/implementation/probe_engine_jobs.py --workload regional` | Connected synthetic Valhalla build, recovery, strict failure controls and independent routes (OG06); inactive outputs. |
| `make tile-jobs-test` | `python3 scripts/implementation/probe_engine_jobs.py --workload tiles` | Pinned Planetiler build/recovery and complete decoded-tile checks (OG06); tiny inactive fixtures. |
| `make search-scale-jobs-test` | `python3 scripts/implementation/probe_search_scale.py` | Native Nominatim job recovery plus larger synthetic routing, tile and search measurements (OG06); inactive outputs, no capacity acceptance. |

Current smaller engineering suites remain useful:

```sh
python3 scripts/technology/check_editor_document.py
python3 scripts/implementation/check_routing_candidate.py
```

Plan structure/coverage checks certify document integrity, not application E2E.
No current acceptance count changes simply because this rule was added.

Identity browser inventory: `python3 scripts/e2e/identity.py`, including the
`--base /maps-service/` variant. It reuses the pinned browser package and an
owned real Keycloak/BFF fixture; native protocol faults use `make identity-test`.
See [identity validation scope](../development/IDENTITY.md).


## 29 October 2026 — browser models are a shared CI gate

The shared local/hosted `python3 scripts/dev/ci.py` command now selects all existing
`tests/map/*.test.mjs` files serially as a required gate and hashes their inputs.
It previously ran those models only through regional/Maps93 commands. The shared
CI inventory is now14gates; a historical13-gate pass remains historical. The hosted
workflow calls this same command; it is started by hand or by a publish run, never by a push or pull request.

Actual country browser journeys remain the reusable local command
`python3 scripts/regional/verify.py --stage browser-root --stage browser-subpath`.
It derives country-routing expectations from the exact running configuration,
records the hash and refuses configuration drift; no hidden shell flag is needed.
This suite uses existing local development assets and source guards;
its HTTP503 injection tests rendered error/retry presentation, while actual
provider interruption/restart stays in the native recovery suite. Local native
data/E2E results are separate from hosted CI and full geographic acceptance.

For each reported bug, retain a reproducing failure, extend the owning reusable
test and run affected regressions before describing it as fixed. The current
route-recovery mapping/selection and retained failures are in
`evidence/P09/route-recovery-automation/20261029T093428.015249Z/`.

Selective regional retries accept `--grep` and repeated `--project` arguments.
The exact same selection is passed to discovery and execution; the recorded
planned/actual case identities must agree. Preserve already passing cells only
when their product/test/fixture closure is unchanged and record explicit reuse;
never describe a failed parent as a passed full run.

The main serial Maps93 local campaign also includes the existing
`country-workspace` suite in its default inventory, invoking the real-data root
and subpath command above. Its existing exact archive/data/resource prerequisites
remain required; local country results are not relabelled hosted CI results.
Run affected suites for incremental changes and retain the required complete
campaign at its owning acceptance gate.


## Acceptance batch preflight and completion —29October2026

`execution/CURRENT-BATCH.json` names complete original acceptance procedures and
maps every precondition, step and expected assertion to existing coverage and
remaining checks. Select related dependency-ready work through these procedures,
then share the owning fixtures and expensive gates once after source changes.
Passing a component or a CI suite alone is an internal checkpoint.

```sh
python3 scripts/testing/acceptance_batch.py
# Run affected owning suites / the declared Maps93 selection, then reconcile
# canonical procedure evidence, ledger statuses/counts and owning checklists.
python3 scripts/testing/acceptance_batch.py --finish
```

Preflight binds the complete original procedure and exact dependency edges to a
frozen before-ledger. Completion checks the actual current scenario status and
reuses the existing canonical manifest validator for every input/artifact hash.
It also checks ledger counts against original scenario statuses. The command is
read-only and grants no source admission or deletion authority. Exit0 is a valid
preflight or a fully evidenced completed batch; exit2 explicitly means unfinished,
including evidenced blockers; exit1 means invalid control/evidence. Preflight
success is not delivery completion. Runtime tests are not invoked by this guard.

`scripts/testing/maps93.py` now requires the current batch by default, or an
explicit `--engineering-only REASON` for a bounded investigation/selective retry.
Execution requires explicit affected `--suite` values, or `--all-suites REASON`
for a required full campaign; it no longer defaults to an unchanged full rerun.
Its existing result remains an engineering verification report and records
`batch_complete:false`; the separate finish check follows canonical acceptance
review. This prevents a local suite result from becoming an implicit delivery
claim. Its frozen93row cohort remains historical; current remaining projections
and original acceptance counts are separate. Nine foundation contract cases
cover refusal/unfinished/complete states and the existing manifest hash audit.


## Native dependency stops — 30 October 2026

`python3 scripts/releasecomposition/probe.py --startup --outages --project chromium-desktop` adds one distinct rendered dependency-fault case to the existing native workspace fixture. It uses run-labelled owned graph pause and exact native-search PID/start-time stop with actual listener failure verification; map pixels/PINcontrols and exact fetched tile/geometry bytes must remain available while route/search are stopped separately/together, followed by real probes/recovery. The control path is test infrastructure, not an application endpoint or user-state injection. Three foundation fault-controller tests verify lost acknowledgement/probe failure cleanup and owner/command refusal. Current full run remains unfinished under observed host resource pressure. Follow the existing macOS host launch instructions; preserve all first failures and never infer typed failures from a paused PID alone.


## Original temporal and search-skew procedures — 30 October 2026

`python3 scripts/routingprofiles/probe.py --temporal` extends the existing90case profile fixture with an actual tiny authored timezone/conditional-road native boundary and frozen static-only public time contract. Source/build/zone hashes,12native observations across2engineTZs and3GoTZ public contexts are retained. It does not activate public departure-time capability. Successful owned executables are retired only after exact hash/link validation; failures remain.

`python3 scripts/releasecomposition/probe.py --workspace --search-skew --project chromium-desktop` imports/seals two separate real owned Nominatim/PostGIS snapshots, binds actual S2source bytes to the retained T2archive and documents allowed skew by manifest/review SHA. It runs one pinned-discovery rendered source/detail/endpoint journey while the real registry active set switches. `--reuse-skew-inputs <retained-report.json>` permits exact complete sealed candidate/acquisition reuse after an application/fixture failure; read models, native DB namespaces, adapters and browser execute fresh. Failed/extra/missing/skipped/retried browser cases cannot pass. Default live composition explicitly excludes this opt-in case, avoiding a skipped gated test in its completed inventory. Full original criteria and scope reviews: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z/reviews/`. Heavy execution remains serial. No actual source, Java, deployed or production acceptance follows from these synthetic fixtures.


## 30 October 2026 — optional elevation transport and rendered controls

Reuse `python3 scripts/mapexperience/probe.py --terrain --project firefox-desktop`
and the distinct `--base /maps-service/ --project chromium-desktop` selection,
with explicit current `--archive-report evidence/P06/archive-runs/20261027T075945.870167Z/build-a/report.json`.
The owning Go renderer emits actual synthetic height tiles through its admission
callback/HTTP fence. The ordinary main workspace renders hillshade/3Dterrain,
restores styles, overzooms without new source precision and removes unavailable
elevation while Streets remains usable. Exact browser inventory, source/build/
network/pixel/visual evidence and owned cleanup are retained.
See `docs/development/TERRAIN-TRANSPORT.md` for wire/capacity/privacy/activation
contracts. Default product sources and the existing actual DEM remain unmounted.
These cases are independent Maps engineering and cannot complete source/Java
original variants. Reuse original raster/COG pixel proof without repeating its
unchanged conversion.

## Native long-route metadata profile — 1 November 2026

`python3 scripts/directions/probe.py --native-only --metadata-profile --reuse-graph .tools/P09/directions/20261028T025259.685803Z/g4`
reuses the existing owned Valhalla/PostGIS setup and exact verified sealed graph.
The opt-in selection executes the native legality prerequisite plus a16stop
repeated route, dense approved interval metadata, separately retained native
transport/calculation/trace/enrichment timing, actual bounded driver-call counts,
and complete signed HTTP pagination with exact record/occurrence/value oracles.
It does not run or relabel the ordinary directions/browser/recovery inventory.
No rated capacity or Java/source/deployed acceptance is inferred. Retain failures,
all input/artifact hashes and the per-run owned cleanup receipts.

For a retained profile that passed native assertions but failed only the ordinary
schema inventory, `python3 scripts/performance/verify_route_metadata.py
--native-report <report.json> --schema-baseline <exact-pre-schema-source-folder>
--output <new-evidence-directory>` verifies every native input/artifact/graph/
binary, independently recomputes allowed interval occurrences and native timing,
then selectively executes the two-response schema contract and six negative
controls. The parent stays failed; explicit prior source snapshots are required
for the two schema-selection tooling changes. This path cannot reuse failed
native assertions or drifted product/test inputs.

## Nine-procedure Maps delivery batch — 1 November 2026

The current user instruction requires nine original acceptance procedures per
batch, preserving full criteria, exact dependency edges and honest blockers.
Internal source/test checkpoints cannot complete that delivery. Current IDs and
preflight are recorded in `execution/CURRENT-BATCH.json`.

`python3 scripts/implementation/probe_roads.py --performance` extends the existing
owned PostGIS/road suite with24concurrent actor/read/write/dense-geometry work,
explicit four-connection saturation and bounded cancellation recovery, an actual
covering-index/ANALYZE comparison against frozen GEO/ROUTE/MATCH/META/AUTHZ oracles,
and real timer-scheduled job success/parser-failure clocks. The default inventory
and full DB/process restart remain mandatory. Extra diagnostic time is a distinct
90second test budget, not a relaxed product deadline or capacity rating.

`python3 scripts/freshness/probe.py --roads-report <report> --output <new-dir>`
checks exact retained source/artifact/checkpoint bytes and renders the ordinary
read-only dashboard. A changed non-owning Go test may be retained only with its
exact inert prior bytes plus a fresh Linux test binary byte-identical to the one
that actually executed; changed owning code/binaries require a new native run.

`python3 scripts/independentmaps/probe.py --project chromium-desktop --grep
'dense sparse zoom|decoded four-tile corner' --archive-report <exact-report>`
shares the existing sparse/dense immutable archives and native Martin/HTTPS
fixture. It preserves four-tile seam pixels/IDs and records actual sparse/streets
and dense/dark A/Bbody/network-byte/zoom/usable-time/renderer-heap measurements.
`python3 scripts/performance/review_client.py --report <report> --output <new-dir>`
checks raw identity and every context dimension; earlier client evidence is
refused after the real style/data change. Current evidence is only eligible for
review; capacity remains unapproved without full original prerequisites.

The terrain suite's distinct second case checks every131,072pixel in adjoining
height tiles, derived from independent analytic source coordinates, plus actual
void503/no-partial-PNG and native overzoom404 alongside rendered controls.
Aggregate mismatches instead of creating a Playwright assertion event per pixel;
this preserves every pixel while bounding reporting work.

The search suite adds actual country-hinted native Nominatim versus independent
product-footprint assertions and a rendered permitted route-endpoint journey.
The native release object-rollback fixture adds three separate HTTP200canary
faults against actual directions: changed path coordinate, inserted private field
and stale release. Mandatory exact correctness probes veto promotion despite
healthy status; compatible native rollback preserves acknowledged user tables.
These are owned fixtures, not Java identity, actual-source or production claims.


### Failed import during normal public postal/MVT reads — 1 November2026

`python3 scripts/releasecomposition/probe.py --startup --failed-import` selectsoneownednativefixturewiththecurrentcompiledGo host andGo acquired-GeoJSONjobcommand. SameimmutablemalformedBexercisesactualdedicatedtmpfsENOSPC,nativeSQLrollback,retry,SQLblockedSIGTERM and8attemptquota whilepublicApostal/detail/geometry/adjacency/MVTanswers and55usertablehashes remaincanonical. No Java/sourceadmission/deployment/browserjourney is claimed. Fixtures/sourcehashes/firstfailures are retained; the existingownedprocess supervisor boundscommands andparentcleanup preservespreexistingcontainers.

`python3 scripts/testing/review_failed_import.py --parent evidence/P13/release-composition-runs/20261101T153322.281589Z/report.json --output evidence/acceptance/UNIQUE-REVIEW` independentlyauditsalloriginalruntimewitnesses. The retained firstparent/child failedonlyafterrequiredobservations onoptionalreason/exportmetadata. Everyoriginalassertion isstillchecked, all20nativeevents/sourcealreadyretained, andall22candidatefilebytes MUSTmatch their recordednativeSHA256beforeacceptance. Unknownruntimefailuresneverwaived; a greenstatusorHTTP200cannotreplacebody/authority/version/statechecks. Failedreceiptsstayfailed; no unexecuted correctedcontroller rerun isclaimed. Nineauditmethods livein tests/foundation/test_failed_import_review.py.


## Route save and Maps admission checks — 3 November 2026

The existing private-projection runner now includes three distinct rendered
route-save contracts: delayed acknowledgement after account change, uncertain
same-account retry across offline loss, and clearing on sign-out/offline account
change. They reuse actual SaveSelection and Session components with explicitly
mocked API transport. Run just these checks with
`python3 scripts/e2e/private_projections.py --grep 'route save'`; the full runner
covers all 17 contracts in three pinned desktop browsers, with root and subpath
runs kept distinct. Existing 14 map/projection contracts still use the real
MapLibre reference canvas; save-form checks do not need a canvas. No actual Java
login, integrated native save, fleet quota or full acceptance is claimed.

The Maps admission boundary uses its existing Controls primitive. The new
`internal/mapadmission` test package adds operation/alias budgets, explicit
anonymous versus trusted namespaces, canonical request refusals, authority
failure privacy, resolver capacity/deadline recovery, slot release before engine
work, network/cardinality bounds and invalid-policy/public independence checks.
Actual owned HTTP-server checks remain separate from trusted fixture principals.
The exact-current shared HTTP/routing packages are reused after the isolated
ForceQuery fix, with first failures and selective retry retained in
`evidence/acceptance/save-admission/20261103T135708.239102Z/native-checks.json`.


## Current private-area overlay fault coverage — 3 November 2026

The existing private-projection suite also mounts the actual My areas overlay
against its explicitly mocked API transport. Four distinct contracts cover a
queued viewport refresh plus revocation, account/effect cancellation with a
late old response, selected committed revisions through style replacement, and
the existing session validation deadline with explicit recovery. Source-feature
and actual PNG pixel checks verify visibility; two layer IDs are checked for
unique reconstruction. Fixture access-completion counters are observations of
the awaited controller call, not injected product state. Use
`python3 scripts/e2e/private_projections.py --grep 'private overlay'` for these
four checks; the complete suite now has21 contracts per browser/path. Root and
subpath, Chromium/Firefox/WebKit and first failures remain distinct.

Coverage/reuse/runtime and actual result: `evidence/acceptance/overlay-refresh/20261103T150047.313889Z/HANDOFF.md`.
Native ACL/edit/archive proof remains separately owned by OG10; this browser
fixture does not complete the actual Java-derived original product composition.


## Saved-area direct-failure and exact recovery coverage — 3 November 2026

Four new contracts extend the existing private-projection fixture: direct denied
read clears loaded draft/map, unauthenticated/missing/unavailable/malformed/wrong-ID
reads stay hidden, uncertain denied updates require current access before exact
command retry, and an offline account change discards the old command. Existing
saved-area revocation/map-style, metadata-draft and route-save recovery contracts
are affected regressions. Use
`python3 scripts/e2e/private_projections.py --grep 'saved area|real map area|metadata draft|route save hides'`
at root and `/maps-service/`; no unchanged full suite is required. The API
transport is explicit mock and the map uses actual pinned MapLibre pixels.

The existing savedareas injected401 contract now checks session access before
its one keyed retry. An interrupted safe check remains hidden and may be
explicitly checked a second time. The native fixture supplies the existing fixed
principal for saved-area as well as workflow sessions; owned ingress forwards it.
Use the existing `scripts/areasaved/probe.py` selected command in
`evidence/acceptance/saved-area-recovery/20261103T151609.687409Z/coverage-runtime-preflight.json`. It uses real isolated PostGIS/native
receipts and the retained tiny archive; no actual Java authentication is inferred.
Failed attempts, safe diagnostics and scoped final results remain distinct.


## Direct metadata failure and owner recovery — 3 November 2026

Two new shared component contracts cover immediate direct-denial hiding and an
offline switch of the hidden draft owner. Existing metadata draft/actor checks
and saved-area direct-denial/retry checks are the affected regression set. Use
`python3 scripts/e2e/private_projections.py --grep 'metadata direct denied|metadata offline account|metadata draft|metadata actor|saved area direct denied|saved area denied uncertain'`
at root and subpath. Keep the direct cleanup assertion within500ms in this
isolated mock fixture so the existing5second session poll cannot mask it. Await
the safe refused-reopen diagnostic before changing mock access or reopening again.

The existing native metadata late-load/denied-read case now exercises hidden
exact draft fields, refused current resource checks, hidden denied PUT and the
same body/key after recovery using the owned PostGIS/fixed-principal composition.
Use the selected existing runner command in `evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/coverage-runtime-preflight.json`.
No duplicate suite or actual Java login is claimed. Preserve first failures,
safe check versus mutation retries, current input hashes and owned cleanup.


## Saved-route denial and keyed recovery — 3 November 2026

Four new private-projection contracts cover immediate denied-edit cleanup, exact
command recovery through changed current revision, offline/late-ack actor fences
and401/403/404creation denials with successful retry-to-loaded-path composition.
The shared save fixture now renders actual SaveSelection and SavedRoutePanel,
observing the same receipt callback composition as Workspace. API transport is
explicit mock; owning route pixels use real pinned MapLibre. Selected existing
route scope/actor/style, creation loss/actor and metadata controls are regressions.
Use the final selection command recorded in `evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/coverage-runtime-preflight.json`;
no unchanged complete suite is rerun just to inflate counts.

The existing native workflow denied/late-path case adds an explicit denied name
edit, fresh resource check, same key/body/ETag retry, persisted revision/name and
unchanged path JSON. Its owned workflow fixture now composes the existing native
savedroutes.Handler instead of read-only transport, using the same fixed principal
and bounded Selections. This does not mount a product/private Java endpoint or
supply actual login. Reuse the current tiny archive; no new map/image build.
Preserve first404fixture refusal and final native persistence evidence separately.

The existing workflow model suite adds one transport-specific contract. Its loader
substitutes only the fixed same-origin Vite base for Node model execution; it
asserts finite denial status, no raw-server text leak and resource-bound receipt.
Ordinary field assignments remain compatible with the pinned Node strip-only
loader. The browser compiler and model execution are separate required checks.

## 3 December 2026 — the deployment suite is a shared CI gate

`python3 scripts/dev/ci.py` now ends with a `deploy` stage that runs `tests/deploy` through
`scripts/dev/unittest_outcomes.py`. Before this the suite ran only by hand (`make deploy-test`), so the two
util-linux `flock` tests in `tests/deploy/test_stack_rollout.py` had never run anywhere automated: macOS has no
`flock` and skipped them. They now skip only off Linux, by name, and fail on a Linux host without `flock`. The hosted
log prints one `{"stage": "deploy", "tests": {...}}` line with each test id and its outcome (ok, skipped, failed,
error); failure text stays in the local evidence folder. The stage sets `MAPS_DEPLOY_TARGET` to a path that does not
exist, so no test can load the private target and reach the VM. `make deploy-test` also runs
`scripts/deploy/validate_plan.py`, which needs that private target; CI does not run it.
