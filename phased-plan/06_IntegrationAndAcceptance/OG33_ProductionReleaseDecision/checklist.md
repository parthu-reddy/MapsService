# OG33 — Implementation checklist

**Current remaining work — reconciled 26 October 2026:** Production canary/rollback/go-live decision is not started: full acceptance, concrete admitted release, deployment resources and explicit authority are still required.

Checked entries describe only the work and proof scope explicitly stated. Original unchecked scenario rows still require their complete variants. The [entry-by-entry reconciliation](../../../evidence/planning/checklist-reconciliation/20261026T171641.420963Z/decisions.json) retains every prior unchecked entry and its decision; historical scope notes link to the original acceptance gates that remain open.


**State:** planned; no application result is claimed.

- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Before implementation, resolve the exact original contract/source/permission/environment prerequisites and owned fixtures. Production canary/rollback/go-live decision is not started: full acceptance, concrete admitted release, deployment resources and explicit authority are still required.

## Work packages

- [ ] **P15-W06 — Prepare production plan, canary, rollback triggers and go-live decision**
  - [ ] Acceptance: Concrete release artefacts reviewable; deployment authority and real environment supplied before launch.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P15-T027` — Staging readiness and production canary remain distinct; execute all variants.
- [ ] `P15-T028` — Canary detects ACL correctness and rollback beyond latency; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

<a id="remaining-unit-acceptance"></a>

## Closeout

- [ ] Final whole-unit acceptance review: complete every original/participating regression and recovery variant and resolve all applicable external gates; verified engineering alone does not close this review.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
