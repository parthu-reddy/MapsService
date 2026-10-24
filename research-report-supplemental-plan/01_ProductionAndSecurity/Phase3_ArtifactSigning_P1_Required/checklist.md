# RS03 — Implementation checklist

**State:** planned; every application check is not run.

- [ ] Read report comparison, this phase contract and owning baseline work.
- [ ] Read actual available completed-predecessor lessons; do not invent absent files.
- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.

## Work packages

- [ ] **RS03-W01 — Define signing identities and provenance trust policy**
  - [ ] Acceptance: Allowed builders/keys, predicates and revocation rules are explicit.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS03-W02 — Produce signatures and build attestations for immutable releases**
  - [ ] Acceptance: A release binds exact digest, inputs, architecture and evidence.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS03-W03 — Enforce verification in every production execution path**
  - [ ] Acceptance: Unsigned, tampered or wrong-identity content cannot execute.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS03-W04 — Implement trust rotation and recovery controls**
  - [ ] Acceptance: Retired trust cannot silently re-enter through caches or rollback.
  - [ ] Record actual implementation and evidence; preserve failures.
- [ ] **RS03-W05 — Run adversarial supply-chain acceptance**
  - [ ] Acceptance: Positive verification and failure/rotation variants have stored evidence.
  - [ ] Record actual implementation and evidence; preserve failures.

## Scenario execution

- [ ] `RS03-T001` — Approved signed digest verifies; execute all stated variants.
- [ ] `RS03-T002` — Unsigned release is denied; execute all stated variants.
- [ ] `RS03-T003` — Tampered digest cannot reuse signature; execute all stated variants.
- [ ] `RS03-T004` — Valid wrong identity is rejected; execute all stated variants.
- [ ] `RS03-T005` — Mutable tag cannot change after approval; execute all stated variants.
- [ ] `RS03-T006` — Missing or mismatched provenance fails; execute all stated variants.
- [ ] `RS03-T007` — Multi-architecture release checks child digests; execute all stated variants.
- [ ] `RS03-T008` — Compromised builder revokes cached approval; execute all stated variants.
- [ ] `RS03-T009` — Key rotation preserves only intended overlap; execute all stated variants.
- [ ] `RS03-T010` — Verifier or registry outage fails closed; execute all stated variants.
- [ ] `RS03-T011` — Transparency and evidence contain no private canary; execute all stated variants.
- [ ] `RS03-T012` — Rollback and emergency exception are audited; execute all stated variants.

## Closeout

- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.
- [ ] Record pass/fail/blocked results and every external limitation.
- [ ] Decide feature activation with the applicable combined acceptance gate.
- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.
