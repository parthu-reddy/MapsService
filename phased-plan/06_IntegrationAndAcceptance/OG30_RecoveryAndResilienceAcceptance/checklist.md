# OG30 — Implementation checklist

**State:** planned; no application result is claimed.

- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Resolve prerequisite contract, source/permission/environment gates and independent fixtures.

## Work packages

- [ ] **P15-W02 — Exercise encrypted backups, PITR and environment/region restore**
  - [ ] Acceptance: Restore from actual backup; measured user-state RPO/RTO; integrity and ACL checks pass.
  - [ ] Retain actual invocation, versions, observed results and evidence.
- [ ] **P15-W03 — Execute dependency/node/storage/identity/cache/engine and DNS/TLS/proxy failure drills**
  - [ ] Acceptance: Truthful degradation; no lost acknowledged write/leak; certificate renewal/alerts and redirect/base-path correctness demonstrated.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P15-T009` — Encrypted backup is restorable from actual stored objects; execute all variants.
- [ ] `P15-T010` — Point-in-time restore measures acknowledged-write RPO; execute all variants.
- [ ] `P15-T011` — Full environment restore measures RTO; execute all variants.
- [ ] `P15-T012` — Restore rechecks ACL and graph metadata binding; execute all variants.
- [ ] `P15-T013` — Corrupted backup and missing WAL segment detected; execute all variants.
- [ ] `P15-T014` — Primary database failover and transaction ambiguity; execute all variants.
- [ ] `P15-T015` — Node loss drains work without losing acknowledged state; execute all variants.
- [ ] `P15-T016` — Identity outage never disables authorisation; execute all variants.
- [ ] `P15-T017` — Cache outage keeps semantics and avoids stampede; execute all variants.
- [ ] `P15-T018` — Engine and search outage preserve independent map service; execute all variants.
- [ ] `P15-T019` — Object storage graph or archive corruption uses verified rollback; execute all variants.
- [ ] `P15-T020` — DNS TLS proxy base path and certificate renewal; execute all variants.
- [ ] `P15-T021` — Network partition deadlines circuit breaker and bounded retries; execute all variants.
- [ ] `P15-T030` — Final recovery repeats critical journeys with current user edits; execute all variants.
- [ ] `P15-T031` — PITR lost security updates keep protected serving fenced; execute all variants.
- [ ] `XC-T002` — Metadata withdrawal across route search and export; execute all variants.
- [ ] `XC-T003` — Lost mutation response followed by revoked replay; execute all variants.
- [ ] `XC-T004` — Duplicate and reordered outbox delivery; execute all variants.
- [ ] `XC-T005` — Graph switch between calculation and edge binding; execute all variants.
- [ ] `XC-T007` — Failed import under live request load; execute all variants.
- [ ] `XC-T008` — Competing publishers switch one active manifest; execute all variants.
- [ ] `XC-T009` — Source rollback during acknowledged user write; execute all variants.
- [ ] `XC-T010` — Identity key rotation with independent public reads; execute all variants.
- [ ] `XC-T012` — Cache stampede while database capacity is reduced; execute all variants.
- [ ] `XC-T014` — Old browser assets survive a new release; execute all variants.
- [ ] `XC-T018` — Required control dependency fails before pathfinding; execute all variants.
- [ ] `XC-T019` — Clock shift and timezone at control validity boundary; execute all variants.
- [ ] `XC-T020` — Restore user state with identity and graph compatibility; execute all variants.
- [ ] `XC-T025` — Cancelled large work recovers worker capacity; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
