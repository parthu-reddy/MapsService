# OG33 — Implementation checklist

**Current remaining work — 3 November 2026:** P15-T027 blocked-launch review and P15-T028 local canary procedure pass. Full P15-W07 prerequisite acceptance, admitted production release, actual environment/authority and production canary remain required.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** in progress; both original scenario procedures pass their declared scope, while full work-package/unit and deployment gates remain open.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Production canary/rollback/go-live decision is not started: full acceptance, concrete admitted release, deployment resources and explicit authority are still required.

## Work packages

- [ ] **P15-W06 — Prepare production plan, canary, rollback triggers and go-live decision**
  - [ ] Acceptance: Concrete release artefacts reviewable; deployment authority and real environment supplied before launch.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P15-T027` — Staging readiness and production canary remain distinct; execute all variants.
- [x] `P15-T028` — Canary detects ACL correctness and rollback beyond latency; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.


## P15-T027 complete in its absent-authority review branch — 3 November 2026

The original explicitly permits a ready-for-review/blocked-launch state without
production authority/environment/secrets/DNS. Executed a read-only staging
preparation dossier review, froze actual current records/configuration/local
canary evidence, and prepared concrete canary/rollback prerequisites and adopted
correctness/latency triggers. Before/after review state isblocked-launch; no
activation was requested/performed. The dossier expressly says staging is not
accepted and production is not validated. Four distinct launch evidence-state
contracts pass, including refusal of missing authority, unresolved gates and
HTTP200/claimed production substitutions. Existing local P15-T028 proof is labelled
historical/local, with no unchanged native/browser rerun or actual deployment
claim. No new approval is needed for this authorised read-only preparation.

Complete criterion review and canonical recording: `evidence/acceptance/pending-maps/20261103T014753.566120Z/reviews/P15-T027.json`
and `evidence/P15/scenarios/P15-T027/manifest.json`. Prepared artifacts:
`evidence/acceptance/pending-maps/20261103T014753.566120Z/launch-review/staging-dossier.json`, `canary-plan.json` and
`go-live-gates.json`. P15-W07 prerequisite audit, fullP15-W06/OG33and actual
staging/deployment/canary/production remain gated. ApplicableCP-005/006/018/037/040;
OG01 completed lessons and current source/canary/production target contracts read.
