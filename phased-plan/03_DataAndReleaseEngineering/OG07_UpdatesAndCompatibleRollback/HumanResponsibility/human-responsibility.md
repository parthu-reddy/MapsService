# OG07 human responsibilities

No immediate upload or operator action is needed for P13-W01/P13-W03/P13-W04/P13-W05 bounded engineering.
Real release publication remains unavailable until agent-owned component/source
admission and serving integrations are implemented and verified. This checklist
tracks later human gates; it does not ask the user to replace agent implementation.

When real publication is prepared:

1. Complete the existing OG02/OG06 source rights, exact-version quality and source
   admission responsibilities. Preserve their canonical admission receipts; do not
   treat existing uploads or this fixture registry as admission.
2. Review the agent-produced exact release inventory (all 21 component releases,
   descriptor/payload hashes, source UTC times, explicit maximum skew and native
   component compatibility/QA evidence). Record the approved inventory SHA-256,
   review decision, reviewer and UTC date in `resources/release-review.md`.
3. Confirm the target deployment, allowed publication authority, measured resource
   budget and recovery/retention window in `resources/operator-release-approval.md`.
   Keep credentials, tokens, DSNs and keys out of all documents/uploads.

Missing outputs block real admission/publication, production acceptance and the
corresponding W02/W06 operations. They do not block independent synthetic maps
engineering. Agents inspect supplied files, retain originals, record SHA-256 and
any implementation copy path in the adjacent checklist, and assess validation and
admission separately from receipt. No real release can be inferred from a receipt.


## Full deployed version/backfill matrix — still missing

The 26 October current/prior public binary/browser fixture is bounded engineering;
it does not establish the full deployed application/schema/backfill matrix.
No additional action is needed to run the retained tiny fixture. Before the full
operator acceptance, provide `resources/application-version-matrix.json` containing:

1. Exact supported old/new application image/binary and web-build hashes, schema
   versions, deployment topology and intended compatibility/retention window.
2. Representative permitted user-data/backfill fixture IDs/hashes and independently
   expected immutable revision/count/privacy outcomes before and after rollback.
3. Adopted storage/CPU/memory/deadline budgets, migration/backfill size and recovery
   retention capacity, plus the operator's reviewed rollback/contract sequence.
4. Named reviewer, UTC decision and relevant existing source/release admission
   references. Do not include credentials or raw private user data.

Missing evidence blocks deployed-version/backfill/rollback and full P13-W05/whole-
unit acceptance. It does not block the existing isolated current/prior public
engineering checks. Receipt, validation and admission must be recorded separately.

## Responsibility clarification — operator choices versus agent preparation

The operator supplies intended deployment/geography, resource/traffic budget,
retention/session window and supported-version policy. Agents produce the exact
binary/web/source hashes, schema/version inventory, safe representative fixture
IDs, expected count/privacy outcomes and migration/rollback test evidence, then
assemble application-version-matrix.json for review. The operator reviews that
concrete matrix. Do not require a human to reconstruct build hashes or generate
the technical test evidence the agent can prepare. This clarification does not
waive source, workload, deployed-version or production acceptance.


## Agent-prepared version inventory — 28 October 2026

The [candidate version matrix](../../../../docs/development/remaining-168/application-version-matrix.candidate.json) now records the supplied4CPU/24GB/200GB target, exact retained prior/current public binary/web identities, current migration hashes and independent expected user-state/ACL/rollback outcomes. Four retained binaries and20 browser asset files match their recorded hashes. This is technical preparation, not human-provided admission or final-version/deployment acceptance. Review the completed integrated app/schema/backfill matrix and adopt origins, workload, version/retention and recovery budgets before the applicable deployed run. Do not ask the operator to reconstruct the hashes already prepared here.

##28October2026 — concrete retention choice still needed

The agent has asked the operator for the rollback-retention duration and minimum
number of prior release sets. Record the answer here and in the reviewed version
matrix when supplied; do not infer it from the600-second engineering browser
session window. Deployment retention remains null. This choice informs native
bundle/reference GC and its boundary fixtures; no production deletion is
authorized by a test or an unanswered question. Complete source ownership and
reference accounting still require engineering even after the choice arrives.

##28October2026 — retention choice provided

The user explicitly selected “1 — 1 day, 1 previous release set.” Preserve active
and in-use releases regardless of age, retain rollback sets for at least86400
seconds after replacement, and retain at least the most recent distinct prior
release set regardless of age. The provided policy is recorded in
`config/operator/release-retention.v1.json`; its receipt/hash is in the current
delivery continuation. This supersedes the earlier missing-choice note. No new
resource was uploaded/copied. Policy receipt is separate from native ownership/
reference GC validation, deployed capacity/admission and production deletion.

## 28 October 2026 — staging environment unavailable

The user confirmed that no staging environment is available yet. The recorded
4 CPU / 24 GB RAM / 200 GB target is a requested resource budget, not a runnable
environment or measured capacity. No environment or resource was uploaded or
copied; no provisioning is requested by this record.

When an environment is available, provide its nonsecret hostname or project name,
intended regional workload and operator-approved run window in
`resources/staging-target.md`. Agents will prepare and record exact build/source/
schema hashes, fixture IDs, commands, resource measurements and outcomes before
requesting review of the concrete deployed run. Keep credentials, DSNs and keys
out of documents; use the established secret mechanism.

This missing target blocks the applicable deployed load/soak/capacity, full
version/backfill/rollback and backup/PITR/failure-drill acceptance. It does not
block independent local Maps engineering, and does not turn fixture results into
deployed acceptance. Receipt, validation and admission stay separate.


## Local compiled version matrix prepared — 30 October 2026

Agents completed the local original P13-T014/T020/T022 compatibility/recovery
procedures with an18itemdelivery; exact derived application/client/schema identities
and windows are in `docs/development/remaining-168/application-version-matrix.local-native.json`
(workspace-relative). Source snapshots/native/client/API/rollback/restart evidence
is under `evidence/P13/rolling-applications/20261030T031737.016596Z/`.
This supplies agent-generated technical evidence, not a new human upload or
approval request. The default product admits schema31/publiccontract1; derived
protocol2/future-schema fixtures are not deployed artifacts or source admission.
The existing missing staging target, operator deployed matrix/workload adoption,
Java integration and production gates remain separate; the user need not
reconstruct hashes or repeat these completed local procedures.
