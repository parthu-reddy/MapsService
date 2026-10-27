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
