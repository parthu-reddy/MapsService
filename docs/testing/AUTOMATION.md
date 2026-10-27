# Repeatable validation and E2E automation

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

## Current reusable suites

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
