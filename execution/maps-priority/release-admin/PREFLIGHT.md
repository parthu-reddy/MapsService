# Next delivery batch — selection review (27 November 2026)

Baseline: MapsService `main` `601723f3e`. Ledger `execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json`:
476/507 scoped, 31 open. The batch is **not frozen yet**: `execution/CURRENT-BATCH.json` still points at the completed
nine-resilience batch, and no preflight has run. Five user decisions (below) change the target set, so the plan is
frozen once they are answered. No acceptance count changed.

Pitfalls applied: CP-037 (decisions and receipts read before asking), CP-046 (each precondition on the composition it
names), CP-063 (structural search of every mount and route table).

## Ready without a user decision (verified in source)

| Scenario | Original requirement | Verified state of the product | Work that remains (agent work) |
|---|---|---|---|
| P13-T028 | Anonymous/editor/publisher/admin distinguish build, approve, activate, rollback; call admin job and release endpoints directly; forge role/header/manifest paths; untrusted input cannot select an arbitrary source | `releases.Store` Prepare/Review/Switch (`internal/releases/store.go:242,276,320`) and `catalogue.Store` Create/Enqueue/StepJob/ResolveReview/Review/Switch (`internal/catalogue/store.go`, `jobs.go`) enforce editor/publisher/MFA/owner-separation, but **no product caller exists** (`grep` for `.Prepare(`/`.Switch(`: tests only). The store comment says it "mounts no product endpoint"; `catalogue/http.go` says mutations "wait for the identity integration stage". The edge mounts neither, and ApiGateway `MapsRoutes.java` (`fd96fe6`) has no release or catalogue route. Architecture contract line 192 requires "protected release/QA endpoints … explicit admin permission". | Mount both behind `JavaAdapter.Guard` on the edge; add the private routes to ApiGateway on `codex/maps-production-integration` with a PR; drill on one fresh owned stack with the MFA publisher from `p15-t005-derivatives/harness/stack.py` |
| P13-T025 | Warm public/private caches for S1; revoke a grant while S2 activates; switch; same URLs/IDs with several actors and old cache keys | Same missing activation path. On the owned stack nothing serving reads `platform.release_active`: `cmd/maps-public` serves one fixed verified snapshot (`publicmaps.New`), and `releasestartup` (the only reader of `releases.Current`) needs a synthetic engineering snapshot and is not in the combined composition. Private overlay responses are `private, no-store` (`internal/areas/overlay.go:88`), so the private cache is the browser renderer (CP-037, 14 Nov note). | After P13-T028's mount: make the advertised public release URL follow the active release (architecture table: "activate a different release URL"), carry release and authorisation revision in cache identity, and drill S1→S2→rollback with a revocation during activation, observing the warmed renderer |

## Excluded, with the evidenced blocker

| Scenario | Blocker (evidence) | Who can resolve |
|---|---|---|
| P15-T024 | Precondition: "scoped machine credentials **if offered**". Maps has only the internal export worker credential (`spatial.machine_credentials`, scope `jobs:execute`, `internal/delivery/jobs.go:280-300`), seeded by SQL; no issue/rotate/revoke product path. Whether Maps offers scoped external machine credentials is a product decision (D08 still "Pending", `09-JAVA-AGENT-RESPONSE.md:177`). | User (question 1) |
| P15-T007 | Precondition: deployed **to staging**. No recorded decision makes the owned Compose stack staging. | User (question 2) |
| P12-T029 | Precondition: "real-dependency **staging**" and a permitted independent origin. Same as P15-T007. | User (question 2) |
| P15-T008 | Precondition: production log/trace/metric retention/access policy **adopted**. `docs/development/TELEMETRY.md:134` says stderr follows "the operator's terminal/file retention policy"; none is adopted. | User (question 3) |
| P15-T023 | Precondition: operator **adopted** publication/retention/moderation policy (gate `G-PUBLICATION-RETENTION`). None recorded. | User (question 4) |
| P15-T002 | `evidence/acceptance/supply-chain/20261104T021906.680631Z-p15-t002/review.json`: `launch_eligible=false`, 95 mandatory findings, no exception policy, and no immutable AMD64 production image set. | User (question 5: exception policy or rebuild effort) |
| P15-T025 | Requires a supported-**language** matrix and native-script glyph coverage; language variants are parked (INPUT-DECISIONS, 28 Oct). | User (parked) |
| P15-T031, XC-T020 | Adopted RPO/RTO; the user said "Not now" (26 Nov). | User |
| P05-T028, XC-T011 | Compressed bodies refused (25 Nov decision). | User-scoped |
| P11-T008, P11-T009, XC-T026 | Language work parked. | User-scoped |
| P14-T004–T007, T017, T018, T020, T021; P15-T011 | Each names a rated tier, rated traffic, production-sized measurement or a min/max scale plan (`G-PRODUCTION-WORKLOAD-BUDGET` open). | Workload budget |
| P14-T023 | Needs a passed rated/soak run on version A first. | Follows P14-T005/T007 |
| P15-T020 | External host/base path and certificate-renewal environment. | Environment |
| P15-T026 | A designated operator who did not author the recovery script must execute the runbook: a human, not the agent. | Human operator |
| P15-T001, P15-T030 | Need every core row mapped to executed evidence / full core predecessor closure. | Final gates |
| P13-T011 | Deferred as MAPS-VAL-001 until the remaining procedures finish. | User-scoped |

## Questions sent to the user (27 November 2026)

1. P15-T024: does Maps offer scoped machine credentials to external clients, or only the internal export worker?
2. Does a fresh owned combined Caddy/Java Identity/ApiGateway/Go/PostGIS stack count as "staging" for P15-T007 and P12-T029?
3. P15-T008: draft a telemetry retention/access policy for the user to adopt, or keep it open?
4. P15-T023: draft a publication/moderation/correction/retention policy for adoption, or keep it open?
5. P15-T002: keep it open (launch vetoed), or attempt rebuilding and rescanning the images?

Without positive answers this batch is two targets, not nine. The count is not padded.

## User answers — 27 November 2026 (recorded in `docs/development/INPUT-DECISIONS.md`)

| Question | Answer | Effect on selection |
|---|---|---|
| 1. P15-T024 | "No, internal only" | **Ready.** Independent-origin public hosting/quota plus rotation and revocation of the internal export worker credential. Missing product work: no rotate/revoke path exists for `spatial.machine_credentials` (rows are seeded by SQL). Build no external credential API. |
| 2. P15-T007, P12-T029 | "No, keep them open" | Stay blocked until a real staging deployment exists. |
| 3. P15-T008 | "Draft telemetry policy" | Draft written (`docs/development/TELEMETRY-RETENTION-POLICY-DRAFT.md`). Blocked until the user adopts it. |
| 4. P15-T023 | "Draft moderation policy" | Draft written (`docs/development/PUBLICATION-MODERATION-POLICY-DRAFT.md`). Blocked until the user adopts it. |
| 5. P15-T002 | "Rebuild and rescan" | Agent work: newer or minimal base images, rescan, report what remains. Closes only if the findings are resolved, never by waiver. Also needs an immutable AMD64 set with tested architecture support. |

Resulting targets: **P13-T028, P13-T025, P15-T024** ready, and **P15-T002** attempted (it may stay open on upstream
findings). That is four, not nine. No other open procedure is ready.
