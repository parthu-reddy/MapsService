# Phase 9 validation

```bash
python3 scripts/testing/liquid_glass_ux.py all
make contracts-test && make contracts-check
node --test --test-concurrency=1 tests/map/*.test.mjs
npm --prefix tests/e2e run typecheck
python3 scripts/testing/run.py --suite map --matrix
python3 scripts/testing/run.py --suite foundation --matrix
python3 scripts/testing/run.py --suite independent --matrix
python3 scripts/testing/run.py --suite assets --matrix
python3 scripts/testing/run.py --suite editor --matrix
python3 scripts/e2e/maps_session.py --project chromium-desktop
python3 scripts/e2e/maps_session.py --origin "$MAPS_PREVIEW_ORIGIN" --live-stack --project chromium-desktop
python3 scripts/testing/verify_core_acceptance_audit.py
python3 scripts/testing/acceptance_batch.py --finish
python3 scripts/dev/repository_guard.py
node scripts/testing/ux_baseline.mjs --origin https://maps.labouffe.in --out evidence/ux/liquid-glass/phase9/<ts>/
python3 scripts/testing/liquid_glass_ux.py phase9 --report evidence/ux/liquid-glass/phase9/<ts>/report.json
```

`liquid_glass_ux.py phase9` asserts:

- **all_phases:** it runs every phase subcommand and fails on the first failure, printing the phase and check.
- **matrix_complete:** the Playwright JSON reports (parsed with `scripts/testing/browser_inventory.py`) show every
  planned test × project with a terminal outcome. No test is skipped without a recorded reason. First-attempt
  failures are listed separately from retries.
- **ledger_not_decreased:** the acceptance ledger's passed count is ≥ the count recorded at phase 1 start. Every
  manifest that pins a file changed since phase 1 has a current receipt, or a rebind whose input hashes match the tree.
- **staging_budgets:** the staging report meets `budgets.json`, and the frame floor holds on desktop Chromium.
- **before_after:** the phase 1 and phase 9 staging baselines exist for the same metrics, origin and browsers. The
  script prints the comparison table.
- **gaps_recorded:** the physical-device gaps appear as open items in this folder's checklist and in `PROGRESS.md`.

Seen failing first: a planted skipped test with no reason, a manifest whose pinned hash no longer matches, and a
budget value raised above the measurement.
