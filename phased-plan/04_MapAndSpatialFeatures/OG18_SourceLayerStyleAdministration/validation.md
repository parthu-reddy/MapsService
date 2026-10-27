# OG18 — Detailed validation

**Execution status:** P12-W04 unmounted maps/domain engineering verified; supporting variants are recorded in [implementation.md](implementation.md). Full original procedures and authenticated/operator/source/device/production acceptance remain open. The scenario statuses below retain their original scope.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P12-W04 | Authorised lifecycle only; source rights/health/zoom/bounds visible; rejected or private candidates never become public | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P12-T020](#p12-t020) — Catalogue inventory exposes only public-safe source metadata | security | P12-W04 |
| [P12-T021](#p12-t021) — Candidate preview cannot publish invalid or private data | security | P12-W04 |
| [P12-T022](#p12-t022) — Layer style publish and rollback are atomic and audited | concurrency | P12-W04 |
| [P12-T023](#p12-t023) — Catalogue job cancellation and review queue are bounded | recovery | P12-W04 |

## Reproducible procedures

<a id="p12-t020"></a>
### P12-T020 — Catalogue inventory exposes only public-safe source metadata

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T020/manifest.json). **Category:** security. **Stable milestone:** P12. **Work:** P12-W04. **Coverage:** R14, R33, R36, U01, U30, U46.

**Preconditions**

- Public, private and candidate layers have source/health/zoom/bounds/rights metadata.

**Procedure**

1. Enumerate catalogue as anonymous/editor/admin; inspect errors and preview references.

**Observable pass assertions**

- Public inventory contains only admitted public-safe records and accurate capability state.
- Internal DB URLs, filesystem paths, credentials and private candidate existence are not leaked.

**Planned evidence**

- `Planned: evidence/P12/P12-T020/manifest.json`
- `Planned: evidence/P12/P12-T020/catalogue-visibility.json`

<a id="p12-t021"></a>
### P12-T021 — Candidate preview cannot publish invalid or private data

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T021/manifest.json). **Category:** security. **Stable milestone:** P12. **Work:** P12-W04. **Coverage:** R03, R14, R36, U30, U46.

**Preconditions**

- Candidate lacks rights or schema QA; another candidate has private fields.

**Procedure**

1. Preview with authorised operator; attempt direct publish and public tile access.

**Observable pass assertions**

- Preview remains authorised and isolated; required rights/QA/private-data checks block publication.
- No candidate becomes public because file exists or preview succeeds.

**Planned evidence**

- `Planned: evidence/P12/P12-T021/manifest.json`
- `Planned: evidence/P12/P12-T021/candidate-admission-gates.json`

<a id="p12-t022"></a>
### P12-T022 — Layer style publish and rollback are atomic and audited

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T022/manifest.json). **Category:** concurrency. **Stable milestone:** P12. **Work:** P12-W04. **Coverage:** R25, R32, R36, U47, U48.

**Preconditions**

- Valid candidate and prior active release exist; two publishers hold same active revision.

**Procedure**

1. Publish concurrently; interrupt one publisher; revert successful candidate.

**Observable pass assertions**

- One atomic active pointer wins; stale operation conflicts and audit names exact artefacts/actor.
- Rollback restores compatible source/style/glyph/sprite set and does not delete user edits.

**Planned evidence**

- `Planned: evidence/P12/P12-T022/manifest.json`
- `Planned: evidence/P12/P12-T022/catalogue-publish-race.json`

<a id="p12-t023"></a>
### P12-T023 — Catalogue job cancellation and review queue are bounded

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P12/scenarios/P12-T023/manifest.json). **Category:** recovery. **Stable milestone:** P12. **Work:** P12-W04. **Coverage:** R18, R24, R36, U37, U46.

**Preconditions**

- Long-running build/rebinding job has checkpoint and candidate state.

**Procedure**

1. Cancel/restart job; redeliver completion event; inspect review queue and active release.

**Observable pass assertions**

- Cancellation never publishes partial outputs; retries are idempotent with stable job/review identity.
- Active release is untouched and unresolved road bindings remain visibly review-required.

**Planned evidence**

- `Planned: evidence/P12/P12-T023/manifest.json`
- `Planned: evidence/P12/P12-T023/catalogue-job-recovery.json`

## Participating procedures owned elsewhere

- [XC-T008 — Competing publishers switch one active manifest](../../06_IntegrationAndAcceptance/OG30_RecoveryAndResilienceAcceptance/validation.md#xc-t008); primary owner `OG30`. Coordinate inputs and evidence; execute once.
- [XC-T021 — Queued job outlives the editor grant](../../06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#xc-t021); primary owner `OG29`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.


## Supporting selected-source/catalogue verification — 26 October 2026

Eleven native postal cases, eighteen graph/review cases, exact catalogue
candidate/job/review/event/outbox recovery after actual database/process restart,
222 Go race methods, eight lifecycle and five packaging cases pass. Source
mapping uses the selected nine-boundary sample plus 81 actual office rows;
coverage is synthetic and all outputs remain inactive. No new rendered or
authenticated journey, national source admission, whole-unit or production
acceptance is added. Original scenario procedures/statuses remain unchanged.
See implementation.md for preflight, exact commands/hashes and retained failures.


## Combined worker/control/analysis batch — 26 October 2026

- [x] Review existing coverage and exact prerequisite scope; retain first failures.
- [x] Distributed job claim, cancellation/generation and deterministic plan/receipt fences.
- [x] Actual tiny native build, completed retry and database/process restart replay.
- [x] Actual native graph queues feed the catalogue review bridge; explicit review stays separate.
- [x] Native approved exclusion/preference/vehicle controls precede directions and matrix pathfinding; current withdrawal and accepted in-flight policy remain distinct.
- [x] Distinct 25-by-25 matrix measures 1.69 seconds on a shared read-only Linux graph volume, with every original native/path/hash check retained. Host-bind timeout/failures remain historical.
- [x] Shared root/subpath Chromium/Firefox, current CI, eight lifecycle and five packaging cases pass.
- [x] Reconcile 150 canonical proofs with exact earlier manifest/source bytes retained. The final integrity receipt linked in execution state controls the final metadata gate.
- [ ] Full distributed release retention/reconstruction, complete mixed-version migration matrix, general legal/catalogue import and authenticated administration.
- [ ] Approved controls in matching/isochrone computation: currently explicitly unavailable when essential rules cannot be enforced.
- [ ] Full source quality/admission, approved country coverage, DEM/coastline, national resources/builds and original/whole-unit/production acceptance.

Native aggregate: `evidence/P13/combined-integration-runs/20261026T042849.422181Z/report.json`. This is engineering evidence; original scenario/package statuses are unchanged.
