# OG33 — Implementation checklist

**State:** planned; no application result is claimed.

- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.
- [ ] Resolve prerequisite contract, source/permission/environment gates and independent fixtures.

## Work packages

- [ ] **P15-W06 — Prepare production plan, canary, rollback triggers and go-live decision**
  - [ ] Acceptance: Concrete release artefacts reviewable; deployment authority and real environment supplied before launch.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [ ] `P15-T027` — Staging readiness and production canary remain distinct; execute all variants.
- [ ] `P15-T028` — Canary detects ACL correctness and rollback beyond latency; execute all variants.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
