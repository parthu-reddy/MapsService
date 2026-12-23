# Phase 1 validation

**Finished. Do not run these again** (user, 23 December 2026). They are the record of what was checked.

```bash
node scripts/testing/ui_inventory.mjs --check docs/implementation-plan/LiquidGlassMapsUX/Phase1_Inventory/interaction-map.json
node --test tests/map/ui-inventory.test.mjs tests/map/ux-baseline.test.mjs
python3 -m unittest tests.foundation.test_liquid_glass_ux
python3 scripts/testing/liquid_glass_ux.py phase1
python3 scripts/dev/repository_guard.py
```

`liquid_glass_ux.py phase1` asserts:

- **inventory_complete:** every UI row of `interaction-map.json`, and every distinct test selector that matches no UI row, has a
  well-formed `target` (`kept`, `removed`, `outside` for selectors of other pages, or `{component, accessible_name}`). A selector that
  matches a UI row takes that row's target. `removed` and `outside` need a `reason`.
- **inventory_current:** `ui_inventory.mjs --check` finds no difference in the generated fields. The hand-made fields live in the same
  file, so the comparison is by row and field, not by byte.
- **acceptance_rows_guarded:** a `removed` row quotes the procedure of each scenario that owns it by test title, or of one scenario
  that owns it by spec file. Every quote must be verbatim text at the given place in that scenario's case.
- **baseline_present:** `baseline.json` validates against `baseline.schema.json` with the pinned `ajv` in `apps/web` (node helper). It has cold and warm startup for both browsers, five-sample
  latencies, a frame-rate sample, bundle sizes, the source commit and the browser builds.

Each check must be seen failing first, with a planted defect for each (checklist). Paste the red and green output
paths into the checklist.
