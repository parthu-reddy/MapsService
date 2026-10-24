# RS03 — Detailed validation plan

**Execution status:** not run. All cases specify expected future outcomes.

## Shared fixture and evidence contract

Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.

Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.

## Work-package acceptance

| ID | Required result | Execution |
|---|---|---|
| RS03-W01 | Allowed builders/keys, predicates and revocation rules are explicit | Not run |
| RS03-W02 | A release binds exact digest, inputs, architecture and evidence | Not run |
| RS03-W03 | Unsigned, tampered or wrong-identity content cannot execute | Not run |
| RS03-W04 | Retired trust cannot silently re-enter through caches or rollback | Not run |
| RS03-W05 | Positive verification and failure/rotation variants have stored evidence | Not run |

## Scenario index

| Case | Category | Work packages |
|---|---|---|
| [RS03-T001](#rs03-t001) — Approved signed digest verifies | happy_path | RS03-W01, RS03-W02, RS03-W03 |
| [RS03-T002](#rs03-t002) — Unsigned release is denied | negative | RS03-W03 |
| [RS03-T003](#rs03-t003) — Tampered digest cannot reuse signature | security | RS03-W02, RS03-W03 |
| [RS03-T004](#rs03-t004) — Valid wrong identity is rejected | security | RS03-W01, RS03-W03 |
| [RS03-T005](#rs03-t005) — Mutable tag cannot change after approval | concurrency | RS03-W02, RS03-W03 |
| [RS03-T006](#rs03-t006) — Missing or mismatched provenance fails | data_quality | RS03-W01, RS03-W02, RS03-W03 |
| [RS03-T007](#rs03-t007) — Multi-architecture release checks child digests | compatibility | RS03-W02, RS03-W03 |
| [RS03-T008](#rs03-t008) — Compromised builder revokes cached approval | recovery | RS03-W04 |
| [RS03-T009](#rs03-t009) — Key rotation preserves only intended overlap | boundary | RS03-W01, RS03-W04 |
| [RS03-T010](#rs03-t010) — Verifier or registry outage fails closed | recovery | RS03-W03, RS03-W04 |
| [RS03-T011](#rs03-t011) — Transparency and evidence contain no private canary | security | RS03-W02, RS03-W05 |
| [RS03-T012](#rs03-t012) — Rollback and emergency exception are audited | recovery | RS03-W04, RS03-W05 |

## Reproducible procedures

<a id="rs03-t001"></a>
### RS03-T001 — Approved signed digest verifies

**Category:** happy_path. **Work:** RS03-W01, RS03-W02, RS03-W03. **Result:** planned / not run.

**Preconditions**

- A fixture builder matches the declared trust policy.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Sign and verify a known image digest and manifest.

**Observable pass assertions**

- Verified identity, digest and required predicates exactly match the approved release.

**Planned evidence**

- `evidence/RS03/RS03-T001/manifest.json`
- `evidence/RS03/RS03-T001/observations.json`

<a id="rs03-t002"></a>
### RS03-T002 — Unsigned release is denied

**Category:** negative. **Work:** RS03-W03. **Result:** planned / not run.

**Preconditions**

- A candidate has no signature.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt workflow and direct deployment paths.

**Observable pass assertions**

- Both paths reject execution; no alternate route bypasses verification.

**Planned evidence**

- `evidence/RS03/RS03-T002/manifest.json`
- `evidence/RS03/RS03-T002/observations.json`

<a id="rs03-t003"></a>
### RS03-T003 — Tampered digest cannot reuse signature

**Category:** security. **Work:** RS03-W02, RS03-W03. **Result:** planned / not run.

**Preconditions**

- A valid signature exists for digest A.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Substitute bytes/digest B or mutate the manifest.

**Observable pass assertions**

- The signature cannot authorise B; mismatch blocks activation.

**Planned evidence**

- `evidence/RS03/RS03-T003/manifest.json`
- `evidence/RS03/RS03-T003/observations.json`

<a id="rs03-t004"></a>
### RS03-T004 — Valid wrong identity is rejected

**Category:** security. **Work:** RS03-W01, RS03-W03. **Result:** planned / not run.

**Preconditions**

- An unrelated legitimate signing identity signs the same test artefact.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Verify under the release policy.

**Observable pass assertions**

- Cryptographic validity alone does not pass identity/workflow constraints.

**Planned evidence**

- `evidence/RS03/RS03-T004/manifest.json`
- `evidence/RS03/RS03-T004/observations.json`

<a id="rs03-t005"></a>
### RS03-T005 — Mutable tag cannot change after approval

**Category:** concurrency. **Work:** RS03-W02, RS03-W03. **Result:** planned / not run.

**Preconditions**

- A tag points to A at review and B at deployment.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Move the tag between gates.

**Observable pass assertions**

- Execution uses approved digest A or rejects; it never silently executes B.

**Planned evidence**

- `evidence/RS03/RS03-T005/manifest.json`
- `evidence/RS03/RS03-T005/observations.json`

<a id="rs03-t006"></a>
### RS03-T006 — Missing or mismatched provenance fails

**Category:** data_quality. **Work:** RS03-W01, RS03-W02, RS03-W03. **Result:** planned / not run.

**Preconditions**

- Signature is valid but commit/architecture/predicate is wrong or missing.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt promotion for each variant.

**Observable pass assertions**

- Required provenance is checked; a signature is not a substitute for missing evidence.

**Planned evidence**

- `evidence/RS03/RS03-T006/manifest.json`
- `evidence/RS03/RS03-T006/observations.json`

<a id="rs03-t007"></a>
### RS03-T007 — Multi-architecture release checks child digests

**Category:** compatibility. **Work:** RS03-W02, RS03-W03. **Result:** planned / not run.

**Preconditions**

- A signed image index references permitted and untrusted platform manifests.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Resolve each production architecture.

**Observable pass assertions**

- The selected child and parent linkage satisfy the documented trust policy.

**Planned evidence**

- `evidence/RS03/RS03-T007/manifest.json`
- `evidence/RS03/RS03-T007/observations.json`

<a id="rs03-t008"></a>
### RS03-T008 — Compromised builder revokes cached approval

**Category:** recovery. **Work:** RS03-W04. **Result:** planned / not run.

**Preconditions**

- An exact digest had previously passed a trust-policy revision.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Revoke the builder/key and retry deployment/rollback.

**Observable pass assertions**

- Old verification cache cannot authorise under the new revoked policy.

**Planned evidence**

- `evidence/RS03/RS03-T008/manifest.json`
- `evidence/RS03/RS03-T008/observations.json`

<a id="rs03-t009"></a>
### RS03-T009 — Key rotation preserves only intended overlap

**Category:** boundary. **Work:** RS03-W01, RS03-W04. **Result:** planned / not run.

**Preconditions**

- Old/new trust has a fixed overlap interval and fake clock.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Verify before, at and after retirement.

**Observable pass assertions**

- Accepted trust follows the declared interval; expired key trust is not indefinite.

**Planned evidence**

- `evidence/RS03/RS03-T009/manifest.json`
- `evidence/RS03/RS03-T009/observations.json`

<a id="rs03-t010"></a>
### RS03-T010 — Verifier or registry outage fails closed

**Category:** recovery. **Work:** RS03-W03, RS03-W04. **Result:** planned / not run.

**Preconditions**

- A verifier, trust source or registry is unavailable.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Attempt a new deployment with and without an approved offline bundle.

**Observable pass assertions**

- Only the explicitly supported exact-digest offline path can pass; no general allow-on-error exists.

**Planned evidence**

- `evidence/RS03/RS03-T010/manifest.json`
- `evidence/RS03/RS03-T010/observations.json`

<a id="rs03-t011"></a>
### RS03-T011 — Transparency and evidence contain no private canary

**Category:** security. **Work:** RS03-W02, RS03-W05. **Result:** planned / not run.

**Preconditions**

- Build inputs include a private metadata/source-name canary.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Inspect published attestations, log entries and ordinary verification output.

**Observable pass assertions**

- Sensitive values are excluded or kept in approved private evidence; provenance is minimally sufficient.

**Planned evidence**

- `evidence/RS03/RS03-T011/manifest.json`
- `evidence/RS03/RS03-T011/observations.json`

<a id="rs03-t012"></a>
### RS03-T012 — Rollback and emergency exception are audited

**Category:** recovery. **Work:** RS03-W04, RS03-W05. **Result:** planned / not run.

**Preconditions**

- A prior release and a narrowly authorised exception fixture exist.
- The feature, isolated fixtures and an actual recorded invocation must exist; unavailable required prerequisites are blocked, never passed.

**Actions**

1. Rollback normally; attempt an expired or broader exception.

**Observable pass assertions**

- Rollback still verifies trust; invalid exceptions fail and accepted exceptions record scope, owner and expiry.

**Planned evidence**

- `evidence/RS03/RS03-T012/manifest.json`
- `evidence/RS03/RS03-T012/observations.json`

## Exit decision

All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.
