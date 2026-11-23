# OG04 — Detailed validation

**Parallel tooling, 23 October 2026:** the additive prerequisite-audit CLI passes
six contract tests after a retained path-alias correction; twelve unchanged
maps-verifier/runner tests pass in the initial attempt. Four actual canonical
proofs pass declared input/artifact integrity in 1.077 seconds with shared
hashing. [Commands, hashes, failures and final integrity checks](../../../evidence/P03/prerequisite-audit-development/20261023T084316.651890Z/README.md).
This is supporting P03-W05 tooling; no new product/native/browser execution,
automatic reuse or original scenario/whole-unit acceptance is claimed.

**Execution status:** W01–W06 locally verified in scoped engineering acceptance; P03-T001/T002/T014/T017/T020 also pass current lifecycle acceptance; P03-T003/T004/T005/T006/T007/T009/T011/T012/T013/T015 passed in the stated local scope. Other phase scenarios remain open. The unchanged scenario procedure bodies define required assertions; actual outcomes and scope follow the evidence section.

**Developer feedback tooling (20 October 2026):**
`python3 scripts/testing/run.py` passes the fresh ordinary Go race inventory
and small tooling/type/model checks in 5.95 seconds. The selected root map
command `python3 scripts/testing/run.py --suite map` passes 12 Chromium cases
in 50.67 seconds. Six runner regression tests pass, including failure/timeout
and incomplete browser-report rejection. [Evidence and first failures](../../../evidence/P03/test-runtime-optimization/20261020T095204.254607Z/report.json)
are separate from phase acceptance. The reused five-project 60-case baseline
took 243.96 seconds at subpath; smaller inventory and different base path do
not establish equal-workload acceleration. [Selection guide](../../../docs/testing/FAST-FEEDBACK.md)
retains full CI/native/matrix obligations. No scenario is newly passed by this tooling change.

**Latest continuation:** P03-T016 passes five native hygiene cases; the separate
fresh foundation browser inventory passes 60/60 cells. T018 now passes scoped
native request-telemetry/privacy acceptance. Ready identity/data recovery,
authentication redirects and physical constrained-resource variants
remain open. See the current acceptance section at the end.

## Current scan-volume regression — 21 October 2026

The full-corpus original/optimized scan finds the same zero issues over 139,042
files (2,467,700,831 bytes), taking 85.81 / 33.21 seconds respectively. Necessary
literal prefix prefilters leave the candidate set and complete regex rules intact.
Eight foundation Python methods, current CI (119 Go race methods) and eight
lifecycle cases pass without extending deadlines. [Evidence and limitations](implementation.md).
This refresh supports existing scoped hygiene acceptance; it adds no whole-unit,
source, credential-audit or production acceptance.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P03-W01 | No source documents/large data/secrets overwritten or committed accidentally | Locally verified; [canonical proof](../../../evidence/P03/P03-W01/manifest.json) |
| P03-W02 | Minimal requests validate against the contract; domain boundaries compile | Locally verified; [canonical proof](../../../evidence/P03/P03-W02/manifest.json) |
| P03-W03 | Fresh environment isolates database/cache; external host/base paths, redirects and certificate-renewal procedure specified | Locally verified; [canonical proof](../../../evidence/P03/P03-W03/manifest.json) |
| P03-W04 | Empty database migrates; repeated fixtures are idempotent; serving role grants are minimal | Locally verified; [canonical proof](../../../evidence/P03/P03-W04/manifest.json) |
| P03-W05 | Deliberately broken contract/secret fixture fails CI | Locally verified; [canonical proof](../../../evidence/P03/P03-W05/manifest.json) |
| P03-W06 | On a clean workspace doctor reports requirements; dev-down preserves data; destructive reset is explicit | Locally verified; [canonical W06 proof](../../../evidence/P03/P03-W06/manifest.json) |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P03-T001](#p03-t001) — Fresh checkout doctor reports missing prerequisites | negative | P03-W06 |
| [P03-T002](#p03-t002) — Reproducible development boot does not fetch floating versions | happy_path | P03-W01, P03-W03, P03-W06 |
| [P03-T003](#p03-t003) — Bootstrap preserves named source documents and existing work | recovery | P03-W01 |
| [P03-T004](#p03-t004) — Domain HTTP response matches the versioned contract | happy_path | P03-W02 |
| [P03-T005](#p03-t005) — Database and cache are unreachable from public network | security | P03-W03 |
| [P03-T006](#p03-t006) — Services cannot write another domain schema | security | P03-W04 |
| [P03-T007](#p03-t007) — Readiness distinguishes live process from missing graph/data | negative | P03-W03 |
| [P03-T008](#p03-t008) — Transient dependency outage recovers without permission bypass | recovery | P03-W03 |
| [P03-T009](#p03-t009) — External TLS host and base path remain correct behind proxy | compatibility | P03-W03 |
| [P03-T010](#p03-t010) — Untrusted forwarded headers cannot select external origin | security | P03-W03 |
| [P03-T011](#p03-t011) — Clean database migrates once and repeat invocation is safe | concurrency | P03-W04 |
| [P03-T012](#p03-t012) — Failed migration retains recoverable prior schema | recovery | P03-W04 |
| [P03-T013](#p03-t013) — Fixture seed is idempotent and clearly synthetic | concurrency | P03-W04 |
| [P03-T014](#p03-t014) — Development shutdown preserves acknowledged fixture state | recovery | P03-W06 |
| [P03-T015](#p03-t015) — Secret canary and broken contract fail CI | security | P03-W05 |
| [P03-T016](#p03-t016) — Large raw data never enters source repository artefacts | performance | P03-W01, P03-W05 |
| [P03-T017](#p03-t017) — Command cancellation terminates bounded child work | recovery | P03-W06 |
| [P03-T018](#p03-t018) — Logs and traces retain correlation without raw personal data | security | P03-W02, P03-W05 |
| [P03-T019](#p03-t019) — Insufficient disk or memory fails bootstrap without erasure | performance | P03-W03, P03-W06 |
| [P03-T020](#p03-t020) — Evidence record binds exact command to actual outcome | data_quality | P03-W05, P03-W06 |

## Reproducible procedures

<a id="p03-t001"></a>
### P03-T001 — Fresh checkout doctor reports missing prerequisites

**Status:** passed in scoped isolated local lifecycle acceptance; [canonical evidence](../../../evidence/P03/scenarios/P03-T001/manifest.json). **Category:** negative. **Stable milestone:** P03. **Work:** P03-W06. **Coverage:** R23, R25, U46, U47.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Remove one required tool from an isolated command path.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run the actual implemented doctor entry point.

**Observable pass assertions**

- It identifies the missing tool/version and safe remediation with nonzero failure; no runtime-ready claim is produced.

**Planned evidence**

- `evidence/P03/scenarios/P03-T001/manifest.json`
- `evidence/P03/scenarios/P03-T001/doctor-output.txt`

<a id="p03-t002"></a>
### P03-T002 — Reproducible development boot does not fetch floating versions

**Status:** passed in scoped isolated local lifecycle acceptance; [canonical evidence](../../../evidence/P03/scenarios/P03-T002/manifest.json). **Category:** happy_path. **Stable milestone:** P03. **Work:** P03-W01, P03-W03, P03-W06. **Coverage:** R01, R23, U01, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use a clean environment with dependency lockfiles and image digests.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Bootstrap and boot the documented development stack.

**Observable pass assertions**

- Resolved versions match the lock; required services become ready only after their dependencies/data checks.

**Planned evidence**

- `evidence/P03/scenarios/P03-T002/manifest.json`
- `evidence/P03/scenarios/P03-T002/fresh-boot-report.json`

<a id="p03-t003"></a>
### P03-T003 — Bootstrap preserves named source documents and existing work

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P03. **Work:** P03-W01. **Coverage:** R25, U47.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Create checksummed source files, an unrelated untracked file and the sentinel volume.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run initialisation twice using the documented commands.

**Observable pass assertions**

- Existing bytes and unrelated work are unchanged; no force overwrite or destructive reset occurs.

**Planned evidence**

- `evidence/P03/scenarios/P03-T003/manifest.json`
- `evidence/P03/scenarios/P03-T003/preservation-report.json`

<a id="p03-t004"></a>
### P03-T004 — Domain HTTP response matches the versioned contract

**Status:** planned / not run. **Category:** happy_path. **Stable milestone:** P03. **Work:** P03-W02. **Coverage:** R23, R33, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use a minimal valid and a malformed request fixture for each scaffolded service.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Call the exposed first-party contract and compare response schema/error envelope.

**Observable pass assertions**

- Valid response conforms; malformed input returns the documented typed error without stack traces/internal URLs.

**Planned evidence**

- `evidence/P03/scenarios/P03-T004/manifest.json`
- `evidence/P03/scenarios/P03-T004/openapi-conformance-report.json`

<a id="p03-t005"></a>
### P03-T005 — Database and cache are unreachable from public network

**Status:** planned / not run. **Category:** security. **Stable milestone:** P03. **Work:** P03-W03. **Coverage:** R23, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Start normal ingress and test from an external-network fixture container.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Probe database/cache/internal service ports and permitted ingress routes.

**Observable pass assertions**

- Only deliberately public ingress is reachable; optional debugging binds to localhost and cannot expose private service APIs.

**Planned evidence**

- `evidence/P03/scenarios/P03-T005/manifest.json`
- `evidence/P03/scenarios/P03-T005/network-isolation-report.json`

<a id="p03-t006"></a>
### P03-T006 — Services cannot write another domain schema

**Status:** passed in isolated local database integration; [canonical evidence](../../../evidence/P03/scenarios/P03-T006/manifest.json). **Category:** security. **Stable milestone:** P03. **Work:** P03-W04. **Coverage:** R14, R23, U29, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use spatial, routing and Martin public read-role credentials in isolated fixtures.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Attempt intended operations and forbidden cross-schema/private-table writes/reads.

**Observable pass assertions**

- Required operations succeed; forbidden reads/writes are denied by grants and public Martin cannot see private tables.

**Planned evidence**

- `evidence/P03/scenarios/P03-T006/manifest.json`
- `evidence/P03/scenarios/P03-T006/db-role-grant-report.json`

<a id="p03-t007"></a>
### P03-T007 — Readiness distinguishes live process from missing graph/data

**Status:** planned / not run. **Category:** negative. **Stable milestone:** P03. **Work:** P03-W03. **Coverage:** R23, R24, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Start a live routing process without its usable graph and spatial service without accepted data.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Check liveness/readiness and corresponding user endpoint.

**Observable pass assertions**

- Liveness may succeed; readiness is false and requests return explicit unavailable rather than no-route/empty success.

**Planned evidence**

- `evidence/P03/scenarios/P03-T007/manifest.json`
- `evidence/P03/scenarios/P03-T007/readiness-state-report.json`

<a id="p03-t008"></a>
### P03-T008 — Transient dependency outage recovers without permission bypass

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P03/scenarios/P03-T008/p05-p03-nine/manifest.json). **Category:** recovery. **Stable milestone:** P03. **Work:** P03-W03. **Coverage:** R14, R23, R24, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use a ready stack and temporarily stop identity/database in the isolated environment.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Observe readiness/request errors; restore dependencies.

**Observable pass assertions**

- Affected work fails safely; checks remain enforced; readiness recovers without manual data deletion.

**Planned evidence**

- `evidence/P03/scenarios/P03-T008/manifest.json`
- `evidence/P03/scenarios/P03-T008/dependency-recovery-report.json`

<a id="p03-t009"></a>
### P03-T009 — External TLS host and base path remain correct behind proxy

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P03. **Work:** P03-W03. **Coverage:** R23, R33, U01, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use an external HTTPS hostname and /maps-service proxy prefix in a local test TLS fixture.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Load contract/assets and inspect redirects, generated URLs and websocket/event URLs if used.

**Observable pass assertions**

- No mixed content, loop or internal hostname leak occurs; external prefix/protocol are retained.

**Planned evidence**

- `evidence/P03/scenarios/P03-T009/manifest.json`
- `evidence/P03/scenarios/P03-T009/proxy-basepath-report.json`

<a id="p03-t010"></a>
### P03-T010 — Untrusted forwarded headers cannot select external origin

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P03/scenarios/P03-T010/p05-p03-nine/manifest.json). **Category:** security. **Stable milestone:** P03. **Work:** P03-W03. **Coverage:** R23, R33, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use an untrusted client with forged Host/X-Forwarded-Host/Proto.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Request generated asset URLs and authentication redirects.

**Observable pass assertions**

- Only trusted proxy headers/configured origins are used; attacker origin is rejected and no credential redirect is generated.

**Planned evidence**

- `evidence/P03/scenarios/P03-T010/manifest.json`
- `evidence/P03/scenarios/P03-T010/proxy-header-security-report.json`

<a id="p03-t011"></a>
### P03-T011 — Clean database migrates once and repeat invocation is safe

**Status:** passed in isolated local database integration; [canonical evidence](../../../evidence/P03/scenarios/P03-T011/manifest.json). **Category:** concurrency. **Stable milestone:** P03. **Work:** P03-W04. **Coverage:** R23, R25, U46, U47.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Start an empty database and run two migration invocations concurrently.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inspect applied versions, locks and schema after both finish.

**Observable pass assertions**

- Each migration applies once or a safe lock/conflict is reported; no half-applied duplicate schema appears.

**Planned evidence**

- `evidence/P03/scenarios/P03-T011/manifest.json`
- `evidence/P03/scenarios/P03-T011/migration-concurrency-report.json`

<a id="p03-t012"></a>
### P03-T012 — Failed migration retains recoverable prior schema

**Status:** passed in isolated local database integration; [canonical evidence](../../../evidence/P03/scenarios/P03-T012/manifest.json). **Category:** recovery. **Stable milestone:** P03. **Work:** P03-W04. **Coverage:** R23, R24, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use a migration with an intentionally failing transactional step in isolated data.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Apply it; inspect version table/data; follow documented recovery.

**Observable pass assertions**

- Failure is recorded; prior valid data/schema remain usable or the service stays safely not-ready; no destructive down reset is assumed.

**Planned evidence**

- `evidence/P03/scenarios/P03-T012/manifest.json`
- `evidence/P03/scenarios/P03-T012/migration-failure-report.json`

<a id="p03-t013"></a>
### P03-T013 — Fixture seed is idempotent and clearly synthetic

**Status:** passed in isolated local database integration; [canonical evidence](../../../evidence/P03/scenarios/P03-T013/manifest.json). **Category:** concurrency. **Stable milestone:** P03. **Work:** P03-W04. **Coverage:** R02, R25, U02, U47.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use the deterministic synthetic fixture seed with a known object count/hash.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Seed twice and compare canonical IDs/counts/content.

**Observable pass assertions**

- No duplicates appear; exact expected state is stable; source labels do not imply real India acceptance.

**Planned evidence**

- `evidence/P03/scenarios/P03-T013/manifest.json`
- `evidence/P03/scenarios/P03-T013/fixture-repeat-report.json`

<a id="p03-t014"></a>
### P03-T014 — Development shutdown preserves acknowledged fixture state

**Status:** passed in scoped isolated local lifecycle acceptance; [canonical evidence](../../../evidence/P03/scenarios/P03-T014/manifest.json). **Category:** recovery. **Stable milestone:** P03. **Work:** P03-W06. **Coverage:** R23, R24, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Write an acknowledged sentinel area fixture.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run ordinary dev-down/up and inspect persisted state.

**Observable pass assertions**

- Area/revision survive and no volume removal occurs; destructive reset requires a distinct explicit command.

**Planned evidence**

- `evidence/P03/scenarios/P03-T014/manifest.json`
- `evidence/P03/scenarios/P03-T014/restart-persistence-report.json`

<a id="p03-t015"></a>
### P03-T015 — Secret canary and broken contract fail CI

**Status:** planned / not run. **Category:** security. **Stable milestone:** P03. **Work:** P03-W05. **Coverage:** R23, R25, U46, U47.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use an isolated branch with a synthetic nonproduction secret canary and separately a contract-breaking response fixture.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run the implemented CI checks for each injected defect.

**Observable pass assertions**

- Each defect fails its intended gate with redacted actionable output; no actual secret is printed.

**Planned evidence**

- `evidence/P03/scenarios/P03-T015/manifest.json`
- `evidence/P03/scenarios/P03-T015/ci-negative-report.json`

<a id="p03-t016"></a>
### P03-T016 — Large raw data never enters source repository artefacts

**Status:** passed in local synthetic Git/archive/native-build acceptance; [canonical evidence](../../../evidence/P03/scenarios/P03-T016/manifest.json). **Category:** performance. **Stable milestone:** P03. **Work:** P03-W01, P03-W05. **Coverage:** R03, R25, U47.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Place a synthetic large PBF/archive and secret file in intended data directories.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inspect ignore rules/build contexts and run repository hygiene checks.

**Observable pass assertions**

- Raw data/secrets are excluded from commits/build uploads; small manifests retain checksums/locations.

**Planned evidence**

- `evidence/P03/scenarios/P03-T016/manifest.json`
- `evidence/P03/scenarios/P03-T016/repository-hygiene-report.json`

<a id="p03-t017"></a>
### P03-T017 — Command cancellation terminates bounded child work

**Status:** passed in scoped isolated local lifecycle acceptance; [canonical evidence](../../../evidence/P03/scenarios/P03-T017/manifest.json). **Category:** recovery. **Stable milestone:** P03. **Work:** P03-W06. **Coverage:** R22, R23, U44, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Run a long fixture job with tracked child workers and DB connections.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Cancel the documented command and inspect child processes/locks.

**Observable pass assertions**

- Children stop within the adopted deadline; staging status records interruption; acknowledged serving data are retained.

**Planned evidence**

- `evidence/P03/scenarios/P03-T017/manifest.json`
- `evidence/P03/scenarios/P03-T017/command-cancellation-report.json`

<a id="p03-t018"></a>
### P03-T018 — Logs and traces retain correlation without raw personal data

**Status:** passed in scoped local native request/server and child-handler trace, metric and privacy-canary acceptance; [canonical proof](../../../evidence/P03/scenarios/P03-T018/manifest.json). **Category:** security. **Stable milestone:** P03. **Work:** P03-W02, P03-W05. **Coverage:** R24, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Use request fixtures containing synthetic token, address, coordinates and metadata canaries.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Call success/error paths and inspect structured logs/metrics/traces.

**Observable pass assertions**

- Correlation IDs and safe failure codes exist; sensitive canaries are absent from normal logs and metric labels.

**Planned evidence**

- `evidence/P03/scenarios/P03-T018/manifest.json`
- `evidence/P03/scenarios/P03-T018/telemetry-redaction-report.json`

<a id="p03-t019"></a>
### P03-T019 — Insufficient disk or memory fails bootstrap without erasure

**Status:** passed in isolated bounded native acceptance; [canonical evidence](../../../evidence/P03/scenarios/P03-T019/manifest.json). Actual constrained-runtime admission, artifact ENOSPC, capped synthetic child kernel OOM and checkpoint-preserving retry pass. Host/evidence-disk and whole-VM exhaustion are unclaimed. **Category:** performance. **Stable milestone:** P03. **Work:** P03-W03, P03-W06. **Coverage:** R23, R24, U46.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Constrain the isolated build/volume below the documented minimum.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Run doctor/bootstrap and observe resource failure.

**Observable pass assertions**

- Failure names resource requirements; partial work is resumable; sentinel data and lockfiles are unchanged.

**Planned evidence**

- `evidence/P03/scenarios/P03-T019/manifest.json`
- `evidence/P03/scenarios/P03-T019/resource-admission-report.json`

<a id="p03-t020"></a>
### P03-T020 — Evidence record binds exact command to actual outcome

**Status:** passed in scoped isolated local lifecycle acceptance; [canonical evidence](../../../evidence/P03/scenarios/P03-T020/manifest.json). **Category:** data_quality. **Stable milestone:** P03. **Work:** P03-W05, P03-W06. **Coverage:** R25, U47.

**Preconditions**

- Use an isolated fresh checkout/environment and record the platform, toolchain and image digests; preserve an independent sentinel user-data volume.
- Run one intentionally failed fixture check followed by its corrected rerun.
- The phase implementation and a concrete recorded command or manual procedure must exist; missing tooling, credentials or required actual source is blocked, never passed.

**Procedure**

1. Inspect both evidence indices, environment/digests, raw output and tracker status.

**Observable pass assertions**

- Failed history remains; no missing command is labelled pass; the successful rerun references its own actual output.

**Planned evidence**

- `evidence/P03/scenarios/P03-T020/manifest.json`
- `evidence/P03/scenarios/P03-T020/evidence-history-report.json`

## Participating procedures owned elsewhere

- [XC-T013 — Reverse proxy host and forwarded header poisoning](../../06_IntegrationAndAcceptance/OG29_SecurityAcceptance/validation.md#xc-t013); primary owner `OG29`. Coordinate inputs and evidence; execute once.
- [XC-T023 — Final gate catches omitted core validation](../../06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md#xc-t023); primary owner `OG32`. Coordinate inputs and evidence; execute once.
- [XC-T024 — Lessons cannot be fabricated during planning](../../06_IntegrationAndAcceptance/OG32_EvidenceDossierAndRunbookReview/validation.md#xc-t024); primary owner `OG32`. Coordinate inputs and evidence; execute once.

## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

## Actual foundation evidence

[Current implementation record](implementation.md) links 47 HTTP responses, four top-level first-party Go tests, exact JSON Schema and negative controls, idempotent bootstrap/sentinel preservation, pinned client builds, six-service private network and nested-base transport checks. P03-T003/T004/T005/T007/T009/T015 are recorded passed; other full scenario variants, browser, migration/lifecycle and production acceptance remain open. No previous planned scenario body is replaced by a supporting probe.

## Actual HTTPS, isolation and negative-readiness continuation

[Local TLS and restart report](../../../evidence/P03/tls-recovery/20261019T105907.283534Z/report.json) supplies P03-T005/T007/T009 acceptance with the actual first-party lifecycle observations in the current foundation run. Public-client DNS and direct-IP attempts are denied; TLS checks a trusted public CA certificate and SAN, rejects an untrusted CA/wrong SNI and returns 421 for spoofed Host. Prefix/assets/API and both redirect stages are inspected without hiding redirects. Database/cache restart preserves a stored fixture and an independent sentinel.

P03-T008 is **not passed**: the missing-release stack stays safely unavailable, but a ready identity/data stack does not yet exist. P03-T010 future authentication redirects remain pending too. The preceding run left W03 open. The current continuation below supersedes that work-package gate; this historical run supplies no rendered UI evidence.

## Current readiness continuation and task boundary

[Current implementation](implementation.md#current-continuation-w03-infrastructure-accepted)
records 13 top-level Go tests, 50 real HTTP contract responses, authenticated
native DB/cache outage recovery, bad-credential denial and refreshed TLS/network
proof. P03-T005/T007/T009 remain passed on current inputs. P03-T008 records
supporting infrastructure evidence only; ready-data/identity and permission
recovery variants are still open, as are future P03-T010 authentication redirects.

W03's stated infrastructure acceptance is locally verified. The later source and
identity implementations depend on W03 through the exact tracker graph, so
their unimplemented full integration scenarios are not extra W03 prerequisites.
W04 migrations/roles/fixtures is next. Whole-unit acceptance, physical-device,
rendered foundation UI and production evidence remain separate and unfinished.

## Current database continuation and acceptance

The preceding W04-next note is historical. [Current implementation](implementation.md#current-continuation-w04-migrations-roles-and-fixtures-accepted)
records W04 acceptance from six real database integration cases, **15 ordinary
top-level Go race tests** and **50 actual HTTP schema checks** in local CI.
P03-T006/T011/T012/T013 pass with independent authenticated service credentials,
two concurrent migration CLI processes, transaction rollback and frozen synthetic
fixture oracles. P03-T015 proof was refreshed after adding CI compilation of
integration-tagged sources. Original failed compile output and earlier proof
versions remain preserved. These are local dependency checks, not rendered E2E.

W06 complete lifecycle remains next. DB lock/query cancellation is supporting
evidence for its eventual broader P03-T017; that scenario is not marked passed.
No new evidence closes ready identity/data recovery, future auth redirects,
foundation browser acceptance, physical touch or production gates. No applicable
whole-unit lessons file is due yet.

## Current lifecycle continuation and acceptance

[Current implementation](implementation.md#current-continuation-w06-development-lifecycle-accepted)
records eight native cases, five foundation Python tests, 15 ordinary top-level
Go race tests and 50 actual HTTP schema observations in local CI. W06 and
P03-T001/T002/T014/T017/T020 are locally verified. Both CI rejection controls
were refreshed against that actual observation file. The corrected native run
is a distinct fresh integration run; the first failed run remains preserved.

Cancellation stops the command in 1.1115 seconds and releases its actual
PostgreSQL connection in 1.7785 seconds, within the 10-second budget. An
acknowledged area retains its revision and exact geometry across shutdown/
restart and cancellation. No existing preview, original document or lockfile
changed; the independent volume remained intact. Native DB/HTTP checks are not
rendered browser E2E. No interface changed in this work item.

P03-T019 deliberately raises the required disk/RAM budgets above measured
availability and observes pre-mutation rejection. Physical constrained-volume/
VM-exhaustion variants remain unrun. P03-T008/T010/T016/T018, rendered foundation
UI and whole-unit acceptance remain open. No premature unit lessons file exists.

## Current hygiene and foundation browser acceptance

The preceding T016/rendered-foundation-UI open notes are historical.
[Current implementation](implementation.md#current-continuation-repository-hygiene-and-foundation-ui-accepted)
records five passing native hygiene cases and a fresh **60/60** foundation
browser inventory: six cases × two base paths × five browser/emulation projects.
No skips, automatic retries or flaky results occurred in that final run.

The force-staged local-environment guard bug was corrected; a later native
export assertion omitted Docker's empty `dev/console` placeholder and its oracle
was corrected. Both failures remain preserved. The browser sandbox-launch
failure and subsequent WebKit keyboard-oracle failure also remain intact.
Selective Chromium/WebKit runs are supporting evidence, not substitutes for
the final complete inventory. WebKit's observed link-inclusive keyboard command
is Alt+Tab; the rendered retry produces a second real Go response.

UI recovery faults are explicit synthetic HTTP substitutions, followed by the
rendered retry against the actual owned edge. No browser state or application
data is injected. Desktop and emulated-iPhone screenshots were visually reviewed;
physical input, complete accessibility, actual maps/data/identity and production
acceptance remain outside this foundation result. The Node fixture is not an
additional production proxy/TLS acceptance run.

Current CI passes six foundation Python tests, 15 ordinary top-level Go race
tests and 50 actual HTTP schema observations. Both deliberate CI defects reject.
Seventeen canonical manifests were versioned/refreshed for the repository
guard/test, targeted raw-browser-report Git ignore and recorder. The final source
guard's oversized raw report finding is retained; the report stays local with
manifest hashes and the five native hygiene cases passed again. Six prior native database and eight prior native lifecycle cases
are explicitly reused unchanged, not counted as new executions. T018, T008/T010
owning integrations and physical T019 variants remain open; OG04 stays in progress.

## Current P03-T018 acceptance and regression boundary

`make telemetry-test` passes three ordinary Go race tests with 16 HTTP canary
fixtures, then checks 16 HTTP requests against real edge/spatial/routing
processes in a fresh copied workspace. It preserves an independent labelled
volume, original source documents and locks. The output contains generated
request/trace/span IDs, parent-span relationships, fixed operations/methods,
status and safe codes; token/address/coordinate/metadata canaries are absent
from logs, span records and metric labels. Panic/cancellation, implicit/final/
informational responses, flush/partial-abort semantics, concurrent correlation,
unknown labels and metrics method/query rejection are covered.

Current CI passes six Python methods, 18 ordinary top-level Go race methods and
51 actual HTTP schema observations (50 foundation cases plus one explicitly
injected synthetic panic endpoint). Both deliberate CI defects reject. Actual
TLS/private-network/recovery, authenticated dependency outage/recovery, eight
lifecycle cases and five native hygiene cases pass. Six unchanged W04 native
database cases are reused with current compilation/race checks, not rerun.

The current fresh foundation inventory passes 60/60 browser/base-path cells
with zero skips/flakes/automatic retries. Its earlier launch and screenshot
failures, a two-cell selective retry and the initial lifecycle inventory failure
remain distinct. Exact paths, commands and causes are in the
[owning record](implementation.md#current-continuation-request-telemetry-and-privacy-accepted).

T018 accepts current local request/server and child-handler spans and finite
internal metrics. It does not claim distributed edge-to-domain-to-DB/engine
propagation, remote collector operation, future identity privacy or production
acceptance. T008/T010 and constrained-resource T019 variants remain open.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

Applicable work: J57: add links to later bounded engineering guides while retaining historical scaffold statements. Complete shared CI/lifecycle/packaging is current; no foundation full-original acceptance is promoted.

Current 43-method Node inventory and eight synthetic-workspace cells plus shared
CI/lifecycle/packaging pass; exact commands, input/artifact hashes and retained
first failure are in `evidence/planning/small-agent-64-integration/20261026T025439.802214Z`.
Complete original scenarios below/above remain at their prior outcomes. Final
source/canonical integrity is recorded separately; this adds no native/actual
source/India/device/operator/production or whole-unit acceptance.


## Work atlas supporting verification — 26 October 2026

Five focused Go race tests and all three selected browser cells (Chromium/Firefox
desktop and Chromium narrow) pass with source/type/build/contracts/repository
checks. Exact commands, hashes, scope and first failures: `evidence/P03/work-dashboard/20261026T100248.367287Z/report.json`.
Explicit missing-process/stale-instance regression: `evidence/P03/dashboard-heartbeat-tests/20261026T095511.322237Z/report.json`.
This is developer-tool verification only; original scenario procedures/statuses
and full-unit/product acceptance are unchanged. See implementation.md and
docs/development/WORK-DASHBOARD.md for coverage/reuse and session limits.

Reviewed-engineering board correction: six Go race methods and all three browser
cells pass at `evidence/P03/work-dashboard/20261026T123952.405426Z/report.json`.
Includes 35/0/35 metrics, filters and per-item results/gates/evidence; original
inventory/dependencies/scenarios/job/read-only and narrow-layout assertions stay.
Invalid/pending/duplicate/unknown/stale/promoted/incomplete review records refuse;
review-only source edits refresh cached snapshots. Live service/asset/preservation
receipt: `evidence/P03/work-dashboard-review/20261026T123706.640352Z/`.
No original product/scenario/source/device/production acceptance is promoted.

Source/phone continuation: recheck provided postal publisher/distributor records,
explicit source-review versus deferred labels and current responsibility split.
Use existing model/freshness/HTTP and three dashboard browser cells. The temporary
HTTPS regional journey uses direct real browser transport in Chromium/Firefox,
Pixel, WebKit iPhone and tablet emulation with exact asset MIME/hash/release pins.
Record the controlled outage separately; first replay/direct-recorder failures
remain in phone-preview-checks. Physical GPS/Safari/VoiceOver stay open. The
source-phone-board receipt binds final runtime, tests, logs and documents.

Final source-stable board: `evidence/P03/work-dashboard/20261026T153308.869034Z/report.json`
passes all seven focused race methods and three browser cells (zero skips/flakes),
plus strict build/contracts/repository checks. Final HTTPS map:
`evidence/P13/phone-preview-checks/20261026T152707.364258Z/report.json` passes
all five desktop/emulated profiles. Current shared Go/native proof and the precise
later two-file web-layout delta are recorded in implementation.md. Final live/
source/state/historical integrity receipt is under evidence/P03/source-phone-board/.


## Remaining-work and checklist visibility correction — 26 October 2026

Final scoped verifier: `evidence/P03/work-dashboard/20261026T165957.603089Z/report.json` passes eight focused race methods and
seven rendered cells (three distinct desktop journeys on Chromium/Firefox and
Chromium narrow), strict TypeScript/build, contracts-check and repository guard.
No skips, flaky results or automatic retries. Prior launch, deadline, actionability
and source-drift failures remain separate in the owning implementation record.
Original scenario/package states and all source/device/operator/production gates
are unchanged. Checklist counts are raw source entries, not unique features or
inferred implementation completion; inactive collections are released/rebuilt.


## Verified low-space upkeep and automation — 26 October 2026

The user explicitly requested current reclamation and recurring maintenance.
Cache cleanup removes ~1.6 GiB of unreferenced Go/npm entries, keeping canonical
cache inputs. APFS sharing independently verifies 1,467 reclaimed target hashes;
all logical paths and failed/passing evidence bytes remain intact. Observed free
space rises from about 9.2 GiB to 29.2 GiB; physical observations and the
audit's logical duplicate totals are recorded separately. Both the generated
binary and retained-artifact pilots pass. Initial busy-runner and subsequent
process-visibility deferrals and metadata-difference refusals stay retained.

The exact phone/board supervisors require fresh registry and child-parent/command
identity before being exempted from build checks. Unknown or changed jobs remain
guarded. The coordinator stops when a real runner appears or inspection becomes
unavailable, retains already committed results and retries on a later safe run.
Native maintenance safety tests cover failed audit admission, healthy/busy no-op,
partial cleanup deferral, incomplete visibility, APFS metadata/rollback and future
write isolation. No application or original scenario/whole-unit acceptance changes.

The active hourly Codex heartbeat `mapsservice-safe-disk-cleanup` invokes
`python3 scripts/maintenance/auto_cleanup.py --apply`. It starts cleanup below
25 GiB, caps scheduled APFS sharing at 200 files, preserves sources/toolchains/
active services/evidence/other projects and stays quiet for non-actionable checks.
The healthy end-to-end invocation records not_needed and launches no cleanup.
Local scheduled runs require the Mac and app to remain available, as confirmed
by official scheduling documentation. Current receipts, source hashes, automation
configuration, protected manifest/original checks and service checks:
`evidence/maintenance/low-space-review/20261026T172000Z/report.json`.

**Scoped cleanup continuation, 1 November 2026:** 42 maintenance methods pass after one-pass cache/ancestor lookup and retention-only timestamp protection. Read-only audit34.34s; final filesystem-only cleanup68.64s; first interrupted/refused attempts retained. See implementation record and `evidence/acceptance/supply-chain/20261101T115457.815110Z/cleanup-lookup/`. Existing whole-unit/original acceptance stays unchanged.
