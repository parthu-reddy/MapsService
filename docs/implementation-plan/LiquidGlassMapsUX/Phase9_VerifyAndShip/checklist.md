# Phase 9 checklist

Pitfalls: CP-009, CP-046, CP-095, CP-102, CP-110, CP-111, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P9.1 · Sonnet** (after P8.10): Record the AUTOMATION.md preflight. Run `liquid_glass_ux.py all` and the existing
      gates from a clean worktree.
- [ ] **P9.2 · Sonnet** (after P9.1): Run the five-project matrix and the session journeys. Keep first failures apart
      from retries. Report failures; do not edit product code to make them pass.
- [ ] **P9.3 · Opus** (after P9.1): List every manifest that pins a changed file and classify it: journey changed, or
      bytes only. Read by hand the 19 manifests whose tests could not be recovered (P1.3 record). Record the list.
- [ ] **P9.4 · Sonnet** (after P9.2, P9.3): Rerun the original procedures whose journey changed, P12-T029 and P15-T025
      included. Report any failure as a defect.
- [ ] **P9.5 · Sonnet** (after P9.3): Rebind the bytes-only receipts with `rebind_ledger.py`. Run its `--check` first
      and keep both outputs.
- [ ] **P9.6 · Opus** (after P9.4, P9.5): Check the receipts, fix real defects, decide on the P14 load receipts, and run
      the acceptance audit. The ledger has not dropped.
- [ ] **P9.7 · Sonnet** (after P9.6): Ship and check staging with the skills. Measure after the deploy and print the
      before-and-after table.
- [ ] **P9.8 · Sonnet** (after P9.7): Record physical-device gaps as open, update the deployment record, and run
      `archive-and-cleanup` when idle.
- [ ] **P9.9 · Opus** (after P9.8): Final review against plan §5, `PROGRESS.md`, lessons to COMMON-PITFALLS, and a
      summary with screenshots for the user.
