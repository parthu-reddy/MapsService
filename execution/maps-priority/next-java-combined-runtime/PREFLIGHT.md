# Combined Java/Go runtime delivery preflight

Baseline Maps `main` and checkout: `48e989682b96666af0fbae63e921098652c7d329`. The frozen ledger is 462/507 scoped, 123/168 delivery, 45 open. No production readiness or source admission is claimed.

The governing target set is the later handoff: P15-T003, XC-T010, XC-T013, P15-T007, P05-T028, P05-T022, P13-T025, P13-T028 and P10-T023. Original objects and dependency edges are copied verbatim from the current ledger and the 24 November engineering plan. Component/in-process checks are supporting evidence only.

## Runtime and reuse decision

- Use one new owned Compose project and subnet, serial heavy execution (`heavy_concurrency=1`), fresh writable database volumes and fresh OTP identities. Do not reuse another run's live containers as evidence.
- Build from Maps source `48e989682b96666af0fbae63e921098652c7d329`, IdentityService `60793156e9688972ea5815dd346cda313b8f36d0`, and ApiGateway `fc27ad5217b5beeb51817ec257f550120220e6f2` on `codex/maps-production-integration`. Java source changes are not planned.
- Reuse the existing shared-actor helpers, real OTP sign-in, persisted SQL oracles, credential injection and rotation helpers from `tests/e2e/maps-live/p05-authorization.spec.ts`; reuse the corrected gateway-overflow body-admission harness and its streamed-area behavior. New coverage is for distinct original route/actor/resource/compression, tenant-cache, release-admin/cache and representation matrices.
- Enumerate mounted protected routes programmatically before claiming P15-T003's “every” requirement. Attribute body refusal to Gateway or Go using edge request IDs and identity/parser/worker event counts; do not infer parsing from a stage label.
- Use retained public artifacts only after verifying `synthetic=true` and `production_admitted=false`; copy only public map assets and non-secret fixture configuration. Never copy credentials or private secrets into evidence.
- Record actual commands, source/config/image/artifact hashes, first failures and selective retries. All runtime reports retain `production_ready=false`.

## Dependencies and remaining work

XC-T010's original identity rotation/outage/public-read procedure is locally executable even though the broader P15-W03 backup/capacity dependencies remain open. P13-T025 and P13-T028 remain blocked by the admitted-source/full-QA dependency chain documented in `P13-BLOCKERS.md`; synthetic releasepool tests cannot replace their original S1/S2 release operations. P15-T007 is blocked by its explicit staging precondition, documented in `P15-T007-BLOCKER.md`; local probes cannot replace staging.

Expected bounded runtime: approximately 10–20 minutes for exact-source image builds and fresh stack initialization, then 15–30 minutes for the serial original-procedure matrices. Heavy concurrency remains 1. Affected Go/web checks and shared contract/doctor gates run once after related changes; affected Java tests run only if Java source changes become necessary.

Applicable pitfalls: CP-001, CP-037, CP-046, CP-055, CP-056, CP-057 and CP-058. No successful run cleans another project's resources; owned fixtures are torn down on success, failure or cancellation and the cleanup receipt is retained.
