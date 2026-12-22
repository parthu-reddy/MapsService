# Phase 1 checklist

Pitfalls to read first: CP-009, CP-010, CP-037, CP-042, CP-095, CP-110, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P1.1 · Sonnet** (ready): Write `scripts/testing/ui_inventory.mjs` with Vite's `parseSync`: every interactive
      element in `apps/web/src/**/*.tsx`, and every locator literal in the specs and fixtures. Output is sorted and
      byte-stable. Unit tests in `tests/foundation/test_liquid_glass_ux.py`, on small fixture files.
- [ ] **P1.2 · Sonnet** (after P1.1): Join the acceptance manifests to scenario IDs and spec titles, and list the
      manifests that pin any other file this plan changes. Generate `interaction-map.json` with empty targets.
- [ ] **P1.3 · Opus** (after P1.2): Fill every row's `target` from plan §1. Quote the original procedure for each
      acceptance-owned row. Search the scenario texts for a clear-selection-on-move rule, and list the required
      disclosures with their owners. Record the commands and results here.
- [ ] **P1.4 · Sonnet** (after P1.1): Write `scripts/testing/liquid_glass_ux.py` with the four `phase1` checks and their
      tests. Add a `scripts/testing/mutate.py` spec that plants the defects in validation.md; every one must be killed
      by its named check.
- [ ] **P1.5 · Sonnet** (ready): Write `scripts/testing/ux_baseline.mjs` and `baseline.schema.json`, and pin `axe-core`
      in `tests/e2e`. Try it on a local build first.
- [ ] **P1.6 · Sonnet** (after P1.5): Record the baseline against `https://maps.labouffe.in`: cold and warm, Chromium
      and WebKit, five samples. First confirm that nothing else is measuring or shipping there. Keep the report under
      `evidence/ux/liquid-glass/phase1/`.
- [ ] **P1.7 · Opus** (after P1.3, P1.4, P1.6): Review, run the phase gate, commit with the ledger count at the start,
      update `PROGRESS.md`, write `mistakes_and_improvements.md`.
