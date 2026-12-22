# Phase 1 validation

```bash
node scripts/testing/ui_inventory.mjs --check docs/implementation-plan/LiquidGlassMapsUX/Phase1_Inventory/interaction-map.json
python3 -m unittest tests/foundation/test_liquid_glass_ux.py
python3 scripts/testing/liquid_glass_ux.py phase1
python3 scripts/dev/repository_guard.py
```

`liquid_glass_ux.py phase1` asserts:

- **inventory_complete:** the set of `(file, element, accessible-name expression)` from the parsed AST of
  `apps/web/src`, plus the set of `(spec, locator kind, literal)` from `tests/e2e`, equals the rows of
  `interaction-map.json`. No row is missing or extra. Every row has a `target` with the right shape.
- **inventory_current:** a fresh generator run reproduces the file byte for byte.
- **acceptance_rows_guarded:** each row owned by a scenario ID has `target != removed`, or it has `reason` with a
  quoted procedure line and the scenario's file and pointer.
- **baseline_present:** `baseline.json` validates against `baseline.schema.json` with the pinned `ajv` in `apps/web` (node helper). It has cold and warm startup for both browsers, five-sample
  latencies, a frame-rate sample, bundle sizes, the source commit and the browser builds.

Each check must be seen failing first, with a planted defect for each (checklist). Paste the red and green output
paths into the checklist.
