# OG30 — Implementation checklist

**27 October2026 scoped continuation:** XC-T018 isolated required-control dependency assertion passes. Backup/PITR and deployed recovery work packages remain planned with exact original dependencies; no full recovery gate has started or passed.

**Historical remaining-work reconciliation — 26 October 2026:** Actual encrypted backup/PITR/environment-region restore with RPO/RTO and full dependency/node/storage/identity/cache/engine/DNS/TLS failure drills are not started; follow the original release/capacity prerequisites.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** local original encrypted-backup/PITR/corruption-fallback procedures pass. Full work packages, protected security-history reconciliation, full environment and deployed recovery remain open.

- [x] Read the current folder, contracts, tracker and actual completed-predecessor lessons for the physical backup batch; full work-package prerequisites remain open.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Actual encrypted backup/PITR/environment-region restore with RPO/RTO and full dependency/node/storage/identity/cache/engine/DNS/TLS failure drills are not started; follow the original release/capacity prerequisites.

Current local result: P15-T009, P15-T010 and P15-T013 pass their complete declared isolated procedures. Actual55-table/domain recovery, explicit RPO/lost writes and complete data-recovery timing are retained in the current implementation record. These passes do not close full work-package or environment/Java recovery.

## Work packages

- [ ] **P15-W02 — Exercise encrypted backups, PITR and environment/region restore**
  - [ ] Acceptance: Restore from actual backup; measured user-state RPO/RTO; integrity and ACL checks pass.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P15-W03 — Execute dependency/node/storage/identity/cache/engine and DNS/TLS/proxy failure drills**
  - [ ] Acceptance: Truthful degradation; no lost acknowledged write/leak; certificate renewal/alerts and redirect/base-path correctness demonstrated.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P15-T009` — Encrypted backup is restorable from actual stored objects; execute all variants.
- [x] `P15-T010` — Point-in-time restore measures acknowledged-write RPO; execute all variants.
- [ ] `P15-T011` — Full environment restore measures RTO; execute all variants.
- [x] `P15-T012` — Restore rechecks ACL and graph metadata binding; execute all variants. **Passed 27 November 2026** on the owned two-edge Java/Go composition; [receipt](../../../evidence/P15/scenarios/P15-T012/nine-resilience/manifest.json), [decisions](../../../execution/maps-priority/nine-resilience/DECISIONS.md). `production_ready=false`.
- [x] `P15-T013` — Corrupted backup and missing WAL segment detected; execute all variants.
- [x] `P15-T014` — Primary database failover and transaction ambiguity; execute all variants.
- [x] `P15-T015` — Node loss drains work without losing acknowledged state; execute all variants. **Passed 26 November 2026** on the owned two-edge Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P15/scenarios/P15-T015/nine-resilience/manifest.json), [decisions](../../../execution/maps-priority/nine-resilience/DECISIONS.md). `production_ready=false`.
- [x] `P15-T016` — Identity outage never disables authorisation; execute all variants.
- [x] `P15-T017` — Cache outage keeps semantics and avoids stampede; execute all variants.
- [x] `P15-T018` — Engine and search outage preserve independent map service; execute all variants.
- [x] `P15-T019` — Object storage graph or archive corruption uses verified rollback; execute all variants.
- [ ] `P15-T020` — DNS TLS proxy base path and certificate renewal; execute all variants.
- [x] `P15-T021` — Network partition deadlines circuit breaker and bounded retries; execute all variants. **Passed 27 November 2026** on the owned two-edge Java/Go composition; [receipt](../../../evidence/P15/scenarios/P15-T021/nine-resilience/manifest.json), [decisions](../../../execution/maps-priority/nine-resilience/DECISIONS.md). `production_ready=false`.
- [ ] `P15-T030` — Final recovery repeats critical journeys with current user edits; execute all variants.
- [ ] `P15-T031` — PITR lost security updates keep protected serving fenced; execute all variants.
- [x] `XC-T002` — Metadata withdrawal across route search and export; execute all variants. **Passed 27 November 2026** on the owned two-edge Java/Go composition; [receipt](../../../evidence/XC/scenarios/XC-T002/nine-resilience/manifest.json), [decisions](../../../execution/maps-priority/nine-resilience/DECISIONS.md). `production_ready=false`.
- [x] `XC-T003` — Lost mutation response followed by revoked replay; execute all variants.
- [x] `XC-T004` — Duplicate and reordered outbox delivery; execute all variants.
- [x] `XC-T005` — Graph switch between calculation and edge binding; execute all variants.
- [x] `XC-T007` — Failed import under live request load; execute all variants.
- [x] `XC-T008` — Competing publishers switch one active manifest; execute all variants.
- [x] `XC-T009` — Source rollback during acknowledged user write; execute all variants.
- [x] `XC-T010` — Identity key rotation with independent public reads; execute all variants. **Passed 25 November 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../evidence/P15/scenarios/XC-T010/next-java-combined-runtime/manifest.json), [decisions](../../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md). `production_ready=false`.
- [x] `XC-T012` — Cache stampede while database capacity is reduced; execute all variants.
- [x] `XC-T014` — Old browser assets survive a new release; execute all variants.
- [x] `XC-T018` — Required control dependency fails before pathfinding; execute all variants.
- [x] `XC-T019` — Clock shift and timezone at control validity boundary; execute all variants.
- [ ] `XC-T020` — Restore user state with identity and graph compatibility; execute all variants.
- [x] `XC-T025` — Cancelled large work recovers worker capacity; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## Original18 checkpoint — 30 October 2026

- [x] Review original criteria and existing coverage for P15-T018, P15-T019, XC-T009; retain scoped source/testing fixes and evidence in `evidence/acceptance/next18/20261030T040914.109098Z`.
- [ ] Complete each original procedure and current required gates; no original checkbox is promoted by this checkpoint.


Current original-18 reconciliation: P15-T018, P15-T019 and XC-T009 now pass their complete declared local procedures. Two exact-inventory rendered Chromium cases verify graph/search/both outages and actual restart/readiness recovery. Actual current PMTiles corruption prevents compiled readiness without changing publication; a separately stored prior compatible set restores useful native services and rendered directions while all 55 user-table hashes survive. XC-T009 reuses the actual three-app/DB/domain/client proof only after exact current Linux arm64 owning binary equality; all 56 user-table hashes survive the acknowledged-write rollback and real database restart. Deployed, Java, source and production gates remain separate. See [implementation record](implementation.md) and the exact current summary above. Batch remains unfinished; five original passes are recorded once.


## 3 November2026 — current independent procedure checkpoint

- [x] Original criteria/dependencies and prior receipts reviewed for P15-T020; complete provided/agent/user-only/unavailable distinctions retained at `evidence/acceptance/independent-nine/20261103T025055.538024Z/reviews/`.
- [ ] Complete the unchanged original acceptance for P15-T020; current prerequisites/deferrals remain in `evidence/acceptance/independent-nine/20261103T025055.538024Z/HANDOFF.md`. No pass or whole-unit completion inferred.

- [x] Scoped engineering evidence — Physical PITR lost area grant and missing history. [Run report](../../../evidence/acceptance/five-hour-maps/20261103T192905Z/physical-lost-grant/report.json).

- [x] Scoped physical PITR checks for acknowledged public-area withdrawal,
  routing-control withdrawal and road metadata binding quarantine. Verified
  independent histories, missing-history fences, native corridor changes and
  exact historical road export in the owned fixture. Original integrated
  procedures remain open.


## Engineering-only code and tests checkpoint — 24 November 2026

- [x] `XC-T002` supporting assertion — **in-process verified; original procedure still open**. Sequential inspection calls re-invoke the current reader; withdrawn values return the non-disclosing 404 instead of handler-cached publication data. [Handoff](../../../execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md).
