# OG30 — Detailed validation

Current local physical recovery: P15-T009, P15-T010 and P15-T013 pass their complete declared isolated procedures. Full environment, current security-history, Java and work-package recovery remain open; see the canonical receipts and implementation record.

**27 October2026 scoped continuation:** XC-T018 isolated required-control dependency assertion passes. Backup/PITR and deployed recovery work packages remain planned with exact original dependencies; no full recovery gate has started or passed.

**Execution status:** not run. All outcomes are expected future assertions.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P15-W02 | Restore from actual backup; measured user-state RPO/RTO; integrity and ACL checks pass | Not run |
| P15-W03 | Truthful degradation; no lost acknowledged write/leak; certificate renewal/alerts and redirect/base-path correctness demonstrated | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P15-T009](#p15-t009) — Encrypted backup is restorable from actual stored objects | recovery | P15-W02 |
| [P15-T010](#p15-t010) — Point-in-time restore measures acknowledged-write RPO | recovery | P15-W02 |
| [P15-T011](#p15-t011) — Full environment restore measures RTO | recovery | P15-W02, P15-W03 |
| [P15-T012](#p15-t012) — Restore rechecks ACL and graph metadata binding | security | P15-W02 |
| [P15-T013](#p15-t013) — Corrupted backup and missing WAL segment detected | negative | P15-W02 |
| [P15-T014](#p15-t014) — Primary database failover and transaction ambiguity | recovery | P15-W03 |
| [P15-T015](#p15-t015) — Node loss drains work without losing acknowledged state | recovery | P15-W03 |
| [P15-T016](#p15-t016) — Identity outage never disables authorisation | security | P15-W03 |
| [P15-T017](#p15-t017) — Cache outage keeps semantics and avoids stampede | recovery | P15-W03 |
| [P15-T018](#p15-t018) — Engine and search outage preserve independent map service | recovery | P15-W03 |
| [P15-T019](#p15-t019) — Object storage graph or archive corruption uses verified rollback | recovery | P15-W03 |
| [P15-T020](#p15-t020) — DNS TLS proxy base path and certificate renewal | compatibility | P15-W03 |
| [P15-T021](#p15-t021) — Network partition deadlines circuit breaker and bounded retries | recovery | P15-W03 |
| [P15-T030](#p15-t030) — Final recovery repeats critical journeys with current user edits | recovery | P15-W02, P15-W05, P15-W07 |
| [P15-T031](#p15-t031) — PITR lost security updates keep protected serving fenced | recovery | P15-W02, P15-W03 |
| [XC-T002](#xc-t002) — Metadata withdrawal across route search and export | concurrency | P10-W06, P13-W06, P15-W03 |
| [XC-T003](#xc-t003) — Lost mutation response followed by revoked replay | concurrency | P05-W05, P08-W04, P10-W04, P15-W03 |
| [XC-T004](#xc-t004) — Duplicate and reordered outbox delivery | recovery | P08-W05, P10-W06, P13-W06, P15-W03 |
| [XC-T005](#xc-t005) — Graph switch between calculation and edge binding | concurrency | P09-W06, P10-W02, P13-W03, P15-W03 |
| [XC-T007](#xc-t007) — Failed import under live request load | recovery | P04-W06, P07-W03, P13-W02, P15-W03 |
| [XC-T008](#xc-t008) — Competing publishers switch one active manifest | concurrency | P12-W04, P13-W01, P15-W03 |
| [XC-T009](#xc-t009) — Source rollback during acknowledged user write | recovery | P10-W04, P13-W05, P15-W02 |
| [XC-T010](#xc-t010) — Identity key rotation with independent public reads | recovery | P05-W01, P06-W06, P15-W03 |
| [XC-T012](#xc-t012) — Cache stampede while database capacity is reduced | performance | P07-W03, P14-W03, P15-W03 |
| [XC-T014](#xc-t014) — Old browser assets survive a new release | compatibility | P06-W06, P13-W03, P15-W03 |
| [XC-T018](#xc-t018) — Required control dependency fails before pathfinding | recovery | P10-W07, P13-W04, P15-W03 |
| [XC-T019](#xc-t019) — Clock shift and timezone at control validity boundary | boundary | P02-W08, P10-W07, P15-W03 |
| [XC-T020](#xc-t020) — Restore user state with identity and graph compatibility | recovery | P13-W06, P15-W02, P15-W03 |
| [XC-T025](#xc-t025) — Cancelled large work recovers worker capacity | recovery | P07-W06, P08-W06, P12-W03, P14-W03, P15-W03 |

## Reproducible procedures

<a id="p15-t009"></a>
### P15-T009 — Encrypted backup is restorable from actual stored objects

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T009/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W02. **Coverage:** R17, R20, R24, U26, U36, U50.

**Preconditions**

- A real encrypted backup plus WAL/keys and independently seeded user-state checkpoints exist.

**Procedure**

1. Restore into isolated environment using saved backup objects and approved key recovery.

**Observable pass assertions**

- Areas, routes, metadata, revisions, grants and audit integrity match expected checkpoint.
- Backup configuration or successful snapshot job alone cannot pass; encryption/key access and actual restore are demonstrated.

**Planned evidence**

- `Planned: evidence/P15/P15-T009/manifest.json`
- `Planned: evidence/P15/P15-T009/backup-restore-integrity.json`

<a id="p15-t010"></a>
### P15-T010 — Point-in-time restore measures acknowledged-write RPO

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T010/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W02. **Coverage:** R20, R24, U26, U36, U50.

**Preconditions**

- Acknowledged writes have timestamps; WAL/PITR target and RPO≤15min proposal or adopted replacement exist.

**Procedure**

1. Choose recovery point across snapshot/WAL boundaries; restore and compare acknowledgements.

**Observable pass assertions**

- Actual latest recovered write and lost acknowledged window are measured and reported.
- RPO passes only against adopted bound; no silently assumed zero loss or invented completion timestamp.

**Planned evidence**

- `Planned: evidence/P15/P15-T010/manifest.json`
- `Planned: evidence/P15/P15-T010/pitr-rpo-report.json`

<a id="p15-t011"></a>
### P15-T011 — Full environment restore measures RTO

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W02, P15-W03. **Coverage:** R23, R24, U45, U46.

**Preconditions**

- Clean isolated environment, object manifests, DNS/secrets/config/identity backups and recovery access exist.

**Procedure**

1. Restore dependencies and compatible data/graph/assets; run public/editor critical journeys from declared incident start.

**Observable pass assertions**

- RTO includes useful service/data/ACL recovery, not just container start; proposed≤4h or adopted bound is assessed.
- Missing keys/object/identity recovery remains a failed/blocked gate with explicit next action.

**Planned evidence**

- `Planned: evidence/P15/P15-T011/manifest.json`
- `Planned: evidence/P15/P15-T011/environment-rto-timeline.json`

<a id="p15-t012"></a>
### P15-T012 — Restore rechecks ACL and graph metadata binding

**Status:** original acceptance passed on the owned two-edge Java/Go composition. [Evidence](../../../evidence/P15/scenarios/P15-T012/nine-resilience/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P15-W02. **Coverage:** R14, R18, R19, R20, R24, U30, U37, U38, U50.

**Preconditions**

- Backup spans grant revocation, published withdrawal and graph-binding updates.

**Procedure**

1. Restore selected point; run public/editor map/route/history/export tests and inspect release context.
2. Before protected responses resume, apply the recovery security fence and lost-revocation/withdrawal reconciliation in P15-T031; include a restore point predating a lost security update.

**Observable pass assertions**

- Recovered data is internally consistent and no previously revoked/private record becomes current public data unintentionally.
- Bindings refer to restored compatible graph or explicitly require review; restore is not passed before these checks.
- PITR success/RPO compliance never authorises stale grants: protected serving remains fenced until durable security tombstones/current identity authority and effective withdrawals are reconciled, or administrator reapproval establishes safe resource scope as specified in P15-T031.

**Planned evidence**

- `Planned: evidence/P15/P15-T012/manifest.json`
- `Planned: evidence/P15/P15-T012/restore-acl-binding-report.json`

<a id="p15-t013"></a>
### P15-T013 — Corrupted backup and missing WAL segment detected

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T013/manifest.json). **Category:** negative. **Stable milestone:** P15. **Work:** P15-W02. **Coverage:** R23, R24, U46.

**Preconditions**

- One backup object is corrupted and required WAL segment is missing; older verified recovery option exists.

**Procedure**

1. Run checksum/recovery validation and documented fallback.

**Observable pass assertions**

- Corrupt/incomplete restore is detected and cannot be marked healthy.
- Fallback reports honest achievable RPO/RTO and preserves forensic failure evidence; no silent partial database activation.

**Planned evidence**

- `Planned: evidence/P15/P15-T013/manifest.json`
- `Planned: evidence/P15/P15-T013/backup-corruption-drill.json`

<a id="p15-t014"></a>
### P15-T014 — Primary database failover and transaction ambiguity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T014/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W03. **Coverage:** R14, R20, R23, R24, U26, U29, U36, U46, U50.

**Preconditions**

- Permitted staging primary failure; idempotent writes and durability policy are frozen.

**Procedure**

1. Kill primary during commits; retry same keyed writes after failover.

**Observable pass assertions**

- Acknowledged state meets adopted durability/RPO contract and ambiguous requests reconcile to one logical result.
- No duplicate records/revisions/audit effects or unauthorised fallback occurs; failover timeline is measured.

**Planned evidence**

- `Planned: evidence/P15/P15-T014/manifest.json`
- `Planned: evidence/P15/P15-T014/database-failover-drill.json`

<a id="p15-t015"></a>
### P15-T015 — Node loss drains work without losing acknowledged state

**Status:** original acceptance passed on the owned two-edge Java/Go composition. [Evidence](../../../evidence/P15/scenarios/P15-T015/nine-resilience/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W03. **Coverage:** R23, R24, U45, U46.

**Preconditions**

- Multiple API/worker instances and recorded readiness/drain deadlines exist.

**Procedure**

1. Terminate serving node during route/read/write/job operations.

**Observable pass assertions**

- Retried safe/idempotent operations converge and acknowledged user state is preserved.
- Unready replacement receives no traffic; bounded in-flight failure is reported truthfully.

**Planned evidence**

- `Planned: evidence/P15/P15-T015/manifest.json`
- `Planned: evidence/P15/P15-T015/node-loss-drill.json`

<a id="p15-t016"></a>
### P15-T016 — Identity outage never disables authorisation

**Status:** passed in the owned local fixture. [Original procedure evidence](../../../evidence/P15/P15-T016/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P15-W03. **Coverage:** R14, R23, R24, U29, U30, U49.

**Preconditions**

- Identity/JWKS service can be stopped under frozen cached-key/session policy.

**Procedure**

1. Exercise anonymous public map, existing sessions, new login and expired/revoked token scenarios during outage.

**Observable pass assertions**

- Only explicitly valid cached identity policy is used; no request gains permissions because IdP is down.
- New/expired sessions get truthful unavailable/unauthorised state and map continues if independent.

**Planned evidence**

- `Planned: evidence/P15/P15-T016/manifest.json`
- `Planned: evidence/P15/P15-T016/identity-outage-drill.json`

<a id="p15-t017"></a>
### P15-T017 — Cache outage keeps semantics and avoids stampede

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T017/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W03. **Coverage:** R09, R14, R24, U20, U30, U44.

**Preconditions**

- Cache fallback capacity and authorisation epoch behaviour are frozen.

**Procedure**

1. Stop cache under traffic, revoke grant and refill cache after restart.

**Observable pass assertions**

- Neighbour/metadata semantics remain equivalent within admitted load and no revoked data returns.
- Fallback and refill are bounded; overload sheds explicit 429/503 rather than taking down DB.

**Planned evidence**

- `Planned: evidence/P15/P15-T017/manifest.json`
- `Planned: evidence/P15/P15-T017/cache-outage-drill.json`

<a id="p15-t018"></a>
### P15-T018 — Engine and search outage preserve independent map service

**Status:** passed within the complete declared local procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T018/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W03. **Coverage:** R16, R23, R24, R28, U01, U32, U46.

**Preconditions**

- Map/postal APIs are healthy; routing/search pools can fail separately.

**Procedure**

1. Stop one pool at a time and both together; browse map/PIN and attempt affected operations.

**Observable pass assertions**

- Affected operation returns typed unavailable, distinct from no-route/no-match.
- Independent features remain available within declared design; readiness recovers only after real data probes.

**Planned evidence**

- `Planned: evidence/P15/P15-T018/manifest.json`
- `Planned: evidence/P15/P15-T018/domain-outage-drill.json`

<a id="p15-t019"></a>
### P15-T019 — Object storage graph or archive corruption uses verified rollback

**Status:** passed within the complete declared local procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T019/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W03. **Coverage:** R04, R16, R24, R32, U01, U05, U32, U48.

**Preconditions**

- Active and prior compatible object manifests with checksum verification exist.

**Procedure**

1. Deny/corrupt graph/archive object in test environment; invoke rollback runbook.

**Observable pass assertions**

- Corrupt object is not served as ready and prior verified compatible set restores critical functions.
- User data/grants remain current; repair does not mix graph/style generations.

**Planned evidence**

- `Planned: evidence/P15/P15-T019/manifest.json`
- `Planned: evidence/P15/P15-T019/object-storage-drill.json`

<a id="p15-t020"></a>
### P15-T020 — DNS TLS proxy base path and certificate renewal

**Status:** planned / not run. **Category:** compatibility. **Stable milestone:** P15. **Work:** P15-W03. **Coverage:** R23, R24, R33, U01, U46.

**Preconditions**

- External host/base path/HTTPS forwarding and certificate renewal environment exist.

**Procedure**

1. Exercise redirects, conditional/range assets, API callbacks and renewal/expiry alert drill behind real proxy.

**Observable pass assertions**

- Generated URLs use correct public protocol/host/path with no mixed content or open redirect.
- Renewal/recovery and alert are demonstrated; invalid TLS does not fall back to insecure protected traffic.

**Planned evidence**

- `Planned: evidence/P15/P15-T020/manifest.json`
- `Planned: evidence/P15/P15-T020/dns-tls-proxy-drill.json`

<a id="p15-t021"></a>
### P15-T021 — Network partition deadlines circuit breaker and bounded retries

**Status:** original acceptance passed on the owned two-edge Java/Go composition. [Evidence](../../../evidence/P15/scenarios/P15-T021/nine-resilience/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W03. **Coverage:** R23, R24, U45, U46.

**Preconditions**

- Per-hop deadlines/retry/circuit-breaker policy and partition injection exist.

**Procedure**

1. Partition API from DB/engine/identity; delay/recover links while requests run.

**Observable pass assertions**

- Retries are bounded/jittered and writes use idempotency; queues/resources remain bounded.
- Partition never creates successful empty answers, duplicate writes or broad authorisation fallback.

**Planned evidence**

- `Planned: evidence/P15/P15-T021/manifest.json`
- `Planned: evidence/P15/P15-T021/partition-retry-report.json`

<a id="p15-t030"></a>
### P15-T030 — Final recovery repeats critical journeys with current user edits

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W02, P15-W05, P15-W07. **Coverage:** R14, R17, R20, R24, R32, U26, U30, U36, U45, U48, U50.

**Preconditions**

- Latest user edits/grants/withdrawals exist after last data publication; full core predecessor closure is available.

**Procedure**

1. Run final restore/rollback drill and verify critical public/editor journeys plus requirement evidence closure.

**Observable pass assertions**

- All acknowledged state and ACL/current-publication invariants meet adopted recovery contract.
- P15 closeout waits for required predecessor work and real lessons; no speculative mistakes file or fabricated pass is created.

**Planned evidence**

- `Planned: evidence/P15/P15-T030/manifest.json`
- `Planned: evidence/P15/P15-T030/final-recovery-and-closure.json`

<a id="p15-t031"></a>
### P15-T031 — PITR lost security updates keep protected serving fenced

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P15. **Work:** P15-W02, P15-W03. **Coverage:** R14, R19, R20, R23, R24, R32, R37, U29, U30, U38, U39, U49, U50.

**Preconditions**

- An isolated recovery drill has database backup/PITR point T0, an acknowledged grant revocation, publication withdrawal and routing-control withdrawal at T1, then loss at T2. T1 is within the adopted RPO lost-write window, so restoring T0 legitimately omits the security updates.
- Variant A retains an independently durable security tombstone/authorisation journal and current identity-provider authority beyond T0. Variant B deliberately makes all or part of that current history unavailable. Pre-loss browser sessions, scoped machine credentials, warmed private caches and queued projection jobs exist.
- Recovery ingress/domain controls can fence protected and policy-dependent serving while allowing verified public immutable map assets to remain available. Required security history sources, administrator reapproval process and session/key invalidation procedures are defined.

**Procedure**

1. Seed private records/grants/publications and a known routing-control path, perform and acknowledge the T1 revocation/withdrawals, then restore only the T0 database. Record the missing security updates and the achieved data RPO separately.
2. Keep protected API/tile/search/export/history/route-metadata and affected policy-dependent route responses fenced. Replay pre-loss sessions/keys and warm-cache URLs before security reconciliation; probe the independent public immutable map.
3. For Variant A, reconcile independently durable revocation/publication/control tombstones and current identity authority against restored resource revisions. Rebuild effective ACL/authorisation epochs, public projections and approved control-withdrawal state; invalidate pre-loss sessions/keys and stale caches/queued results under the recovery policy.
4. Repeat authorisation and two-corridor control tests using old and fresh identities. Release the fence only after effective revocations/withdrawals, session/key invalidation and current resource authorisation are independently verified for the affected serving scope.
5. For Variant B, withhold a required tombstone/history source or introduce an unprovable gap. Attempt automated fence removal and then perform explicit administrator reapproval of affected resources/scopes using established current authority. Leave unprovable resources fenced.

**Observable pass assertions**

- A database restore within its permitted RPO is not considered proof of current security state. Until reconciliation completes, pre-loss sessions/keys and recovered stale grants cannot yield protected data or revive withdrawn public metadata/controls; responses are typed unavailable/denied under the documented fence.
- Verified public immutable map assets may continue serving independently. This exception cannot include private overlays, withdrawn metadata, sensitive catalogue entries or a route result that silently uses a stale required control state.
- Variant A applies durable tombstones/current identity authority idempotently and monotonically: revoked grants stay revoked, withdrawn publications stay absent, withdrawn controls are rebuilt/rechecked as withdrawn, and effective authorisation epochs reflect the reconciled state across all instances, caches and queued jobs.
- Pre-loss sessions and affected credentials/keys are invalidated according to the recovery security policy; successful login alone cannot revive a restored stale resource grant. Current grants are checked again before each newly released protected response projection.
- Only independently verified affected scopes can reopen after the fence. Repeating reconciliation produces no duplicate state changes or resurrection, and old cache/queued responses cannot publish data under an earlier authorisation epoch.
- Variant B cannot infer safety from the absence of a revocation in the restored database or from an RPO target. Missing/unprovable security history requires explicit administrator resource/scope reapproval using current authority; all unresolved resources remain fenced and stale grants are never reopened automatically.
- Evidence records the exact lost security updates, recovery point, independent reconciliation authorities/tombstone checksums, session/key invalidation, scope-specific fence timing and denied/allowed probes. Data RPO/RTO and the security-reconciliation delay remain separate measured results; no application pass is claimed during planning.

**Planned evidence**

- `Planned: evidence/P15/P15-T031/manifest.json`
- `Planned: evidence/P15/P15-T031/security-fence-reconciliation-timeline.json`
- `Planned: evidence/P15/P15-T031/lost-update-and-tombstone-comparison.json`
- `Planned: evidence/P15/P15-T031/restored-authz-control-probes.json`

<a id="xc-t002"></a>
### XC-T002 — Metadata withdrawal across route search and export

**Status:** original acceptance passed on the owned two-edge Java/Go composition. [Evidence](../../../evidence/XC/scenarios/XC-T002/nine-resilience/manifest.json). **Category:** concurrency. **Stable milestone:** P15. **Work:** P10-W06, P13-W06, P15-W03. **Coverage:** R19, R20, R32, U28, U38.

**Preconditions**

- Publish a metadata record, prime route enrichment/search/export projections and delay outbox delivery.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Withdraw the record while reads occur across replicas, then replay delayed prior publication events.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- New authorised projections obey the withdrawal/current revision; stale events cannot resurrect published data.
- Historical audit remains retained under policy without leaking through current public responses.

**Planned evidence**

- `evidence/P15/scenarios/XC-T002/manifest.json`
- `evidence/P15/scenarios/XC-T002/cross-service-trace.json`

<a id="xc-t003"></a>
### XC-T003 — Lost mutation response followed by revoked replay

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T003/manifest.json). **Category:** concurrency. **Stable milestone:** P15. **Work:** P05-W05, P08-W04, P10-W04, P15-W03. **Coverage:** R14, R17, R25, U26, U36, U47.

**Preconditions**

- Commit one actor-scoped idempotent write, drop the response and revoke the actor before replay.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Retry identical key/body and then a changed body after refreshing authentication state.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- No second resource/revision/domain outbox effect occurs; current authentication/ACL is still enforced before returning stored response data.
- Changed-body reuse is an idempotency conflict when the actor is authorised to perform the operation; unauthorised callers receive denial without prior response leakage.

**Planned evidence**

- `evidence/P15/scenarios/XC-T003/manifest.json`
- `evidence/P15/scenarios/XC-T003/cross-service-trace.json`

<a id="xc-t004"></a>
### XC-T004 — Duplicate and reordered outbox delivery

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T004/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P08-W05, P10-W06, P13-W06, P15-W03. **Coverage:** R15, R19, R32, U31, U38.

**Preconditions**

- Record create/update/withdraw revisions and arrange duplicate events in reverse delivery order.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Crash a worker after effect but before acknowledgement and retry all pending events.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Revision-aware effects are idempotent and converge to committed current state; no duplicate user mutation or older public record wins.
- Outbox backlog/retry/dead-letter state is visible and recoverable.

**Planned evidence**

- `evidence/P15/scenarios/XC-T004/manifest.json`
- `evidence/P15/scenarios/XC-T004/cross-service-trace.json`

<a id="xc-t005"></a>
### XC-T005 — Graph switch between calculation and edge binding

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T005/manifest.json). **Category:** concurrency. **Stable milestone:** P15. **Work:** P09-W06, P10-W02, P13-W03, P15-W03. **Coverage:** R16, R18, R32, U33, U37.

**Preconditions**

- Run route calculation on graph G1 and activate G2 before the corresponding edge extraction.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Finish the request and concurrently begin a new route against the active release.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Each route/binding chain stays on one compatible graph or fails explicitly; it never combines G1 geometry with G2 bare edge IDs.
- Response versions identify the pinned graph and current new requests use the admitted G2 pool.

**Planned evidence**

- `evidence/P15/scenarios/XC-T005/manifest.json`
- `evidence/P15/scenarios/XC-T005/cross-service-trace.json`

<a id="xc-t007"></a>
### XC-T007 — Failed import under live request load

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T007/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P04-W06, P07-W03, P13-W02, P15-W03. **Coverage:** R03, R07, R24, R32, U14, U20, U45.

**Preconditions**

- Serve admitted release A while candidate B has malformed geometry and a scratch-disk failure.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Run postal/map reads while retrying the candidate import and then cancel it.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- A remains active with stable canonical answers; B cannot partly replace geometry/adjacency or user state.
- Retry/cancellation is bounded, isolated and recorded; no stale-success freshness signal is emitted.

**Planned evidence**

- `evidence/P15/scenarios/XC-T007/manifest.json`
- `evidence/P15/scenarios/XC-T007/cross-service-trace.json`

<a id="xc-t008"></a>
### XC-T008 — Competing publishers switch one active manifest

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T008/manifest.json). **Category:** concurrency. **Stable milestone:** P15. **Work:** P12-W04, P13-W01, P15-W03. **Coverage:** R23, R32, R36, U48.

**Preconditions**

- Two authorised publishers prepare different compatible candidates using the same expected active revision.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Commit both activation requests concurrently while readers resolve release URLs.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Exactly one compare-and-swap/serialised transition wins; the loser receives a typed conflict and no mixed manifest.
- Readers/in-flight clients see a complete compatible old or new context.

**Planned evidence**

- `evidence/P15/scenarios/XC-T008/manifest.json`
- `evidence/P15/scenarios/XC-T008/cross-service-trace.json`

<a id="xc-t009"></a>
### XC-T009 — Source rollback during acknowledged user write

**Status:** passed within the complete declared local procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T009/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P10-W04, P13-W05, P15-W02. **Coverage:** R17, R20, R24, R32, U26, U36, U48.

**Preconditions**

- Retain user revisions while changing source/graph release and use overlapping compatible application schema versions.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Acknowledge a user metadata/area write, then roll source and application serving context back.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The acknowledged user revision/grants/history are retained; source rollback does not restore an older application database snapshot.
- Unsupported old-schema access is blocked by the declared compatibility gate.

**Planned evidence**

- `evidence/P15/scenarios/XC-T009/manifest.json`
- `evidence/P15/scenarios/XC-T009/cross-service-trace.json`

<a id="xc-t010"></a>
### XC-T010 — Identity key rotation with independent public reads

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P15/scenarios/XC-T010/next-java-combined-runtime/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P05-W01, P06-W06, P15-W03. **Coverage:** R01, R14, R24, U01, U29, U30.

**Preconditions**

- Rotate identity signing keys while public map data is healthy and one identity dependency is temporarily unavailable.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Exercise public tiles and protected mutations with valid, expired and unknown-key sessions.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- No protected operation bypasses identity checks; expiry/unknown key follows declared deny/unavailable contract.
- Independent public reads continue where their own dependencies are healthy.

**Planned evidence**

- `evidence/P15/scenarios/XC-T010/manifest.json`
- `evidence/P15/scenarios/XC-T010/cross-service-trace.json`

<a id="xc-t012"></a>
### XC-T012 — Cache stampede while database capacity is reduced

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T012/manifest.json). **Category:** performance. **Stable milestone:** P15. **Work:** P07-W03, P14-W03, P15-W03. **Coverage:** R09, R22, R24, U20, U44, U45.

**Preconditions**

- Evict hot keys, slow the database and send the adopted open-arrival burst across diverse postal requests.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Observe single-flight/bounded repopulation, queueing, rejection and recovery.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- No unbounded DB connection amplification; admitted successful answers remain correct.
- 429/503/timeouts/dropped arrivals are reported rather than omitted or replaced with empty results.

**Planned evidence**

- `evidence/P15/scenarios/XC-T012/manifest.json`
- `evidence/P15/scenarios/XC-T012/cross-service-trace.json`

<a id="xc-t014"></a>
### XC-T014 — Old browser assets survive a new release

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T014/manifest.json). **Category:** compatibility. **Stable milestone:** P15. **Work:** P06-W06, P13-W03, P15-W03. **Coverage:** R04, R30, R32, R33, U07, U10, U48.

**Preconditions**

- Keep an old browser session/style open while a new tile schema/glyph/sprite release is activated.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Pan, zoom, change style and request previously uncached assets from both old and new sessions.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Each style resolves compatible retained assets/schema and uses its pinned URLs; no silent cross-release source-layer mismatch.
- Retention/rollback policy accounts for the supported client lifetime.

**Planned evidence**

- `evidence/P15/scenarios/XC-T014/manifest.json`
- `evidence/P15/scenarios/XC-T014/cross-service-trace.json`

<a id="xc-t018"></a>
### XC-T018 — Required control dependency fails before pathfinding

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T018/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P10-W07, P13-W04, P15-W03. **Coverage:** R16, R37, U32, U39.

**Preconditions**

- Require an active approved control revision but make its required lookup/compilation dependency unavailable.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Calculate routes and compare with a request that has no such dependency requirement.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The controlled request returns typed unavailable/unsupported state rather than silently calculating an uncontrolled path.
- Any independent request result identifies its own valid graph/control context.

**Planned evidence**

- `evidence/P15/scenarios/XC-T018/manifest.json`
- `evidence/P15/scenarios/XC-T018/cross-service-trace.json`

<a id="xc-t019"></a>
### XC-T019 — Clock shift and timezone at control validity boundary

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T019/manifest.json). **Category:** boundary. **Stable milestone:** P15. **Work:** P02-W08, P10-W07, P15-W03. **Coverage:** R16, R37, U34, U39.

**Preconditions**

- Freeze acceptance clock, departure offset and controls with adjacent half-open validity windows.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Accept one request before a boundary, shift wall clock/withdraw control and accept another request at the boundary.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Each request uses declared time interpretation and pinned graph/control revision; no random expiry caused by a later clock read.
- New requests use current admission/validity while in-flight output remains labelled with its accepted context.

**Planned evidence**

- `evidence/P15/scenarios/XC-T019/manifest.json`
- `evidence/P15/scenarios/XC-T019/cross-service-trace.json`

<a id="xc-t020"></a>
### XC-T020 — Restore user state with identity and graph compatibility

**Status:** planned / not run. **Category:** recovery. **Stable milestone:** P15. **Work:** P13-W06, P15-W02, P15-W03. **Coverage:** R14, R18, R24, R32, U30, U37, U48.

**Preconditions**

- Restore actual backup/PITR, required identity keys and admitted artefact manifests into isolated recovery infrastructure with a fresh closed recovery epoch; include a restore point before a revoke/withdrawal in the RPO loss window.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Attempt protected reads/writes and mutable publication/control serving before security reconciliation; then reconcile current authority and independently durable revocations, or exercise unknown-history reapproval while the fence remains closed.
2. Run public/editor/revoked access and saved-road-metadata journeys after restore.
3. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- No restored stale grant/withdrawal opens protected access or mutable publication/control serving. Reconcile current security history and rebuild derived projections before reopening; unknown history requires credential invalidation and affected-resource administrator reapproval while unresolved resources stay fenced. Public immutable basemap serving remains independent.
- Measured acknowledged-write loss and recovery time meet the adopted RPO/RTO or the gate fails explicitly.

**Planned evidence**

- `evidence/P15/scenarios/XC-T020/manifest.json`
- `evidence/P15/scenarios/XC-T020/cross-service-trace.json`

<a id="xc-t025"></a>
### XC-T025 — Cancelled large work recovers worker capacity

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/XC-T025/manifest.json). **Category:** recovery. **Stable milestone:** P15. **Work:** P07-W06, P08-W06, P12-W03, P14-W03, P15-W03. **Coverage:** R13, R21, R22, R24, U25, U35, U40, U44, U52.

**Preconditions**

- Admit bounded expensive geometry/trace/matrix work and measure configured in-flight/cancellation limits.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Cancel clients or hit deadlines while ordinary tile/summary traffic continues.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Downstream tasks end within documented bounds and queues/resources recover; no cancelled partial result is published as complete.
- Unrelated workloads retain rated service behaviour or explicit measured shedding.

**Planned evidence**

- `evidence/P15/scenarios/XC-T025/manifest.json`
- `evidence/P15/scenarios/XC-T025/cross-service-trace.json`

## Participating procedures owned elsewhere


## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.


## Original18 checkpoint — 30 October 2026

P15-T018, P15-T019, XC-T009 remain unfinished. Current scoped verification, first failures and exact remaining assertions are in `evidence/acceptance/next18/20261030T040914.109098Z/checkpoint-summary.json` and `reviews/`. A passing component is not a complete original procedure.


Current original-18 reconciliation: P15-T018, P15-T019 and XC-T009 now pass their complete declared local procedures. Two exact-inventory rendered Chromium cases verify graph/search/both outages and actual restart/readiness recovery. Actual current PMTiles corruption prevents compiled readiness without changing publication; a separately stored prior compatible set restores useful native services and rendered directions while all 55 user-table hashes survive. XC-T009 reuses the actual three-app/DB/domain/client proof only after exact current Linux arm64 owning binary equality; all 56 user-table hashes survive the acknowledged-write rollback and real database restart. Deployed, Java, source and production gates remain separate. See [implementation record](implementation.md) and the exact current summary above. Batch remains unfinished; five original passes are recorded once.
