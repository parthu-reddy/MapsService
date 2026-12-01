# Phase 1 validation

All commands run from the repository root; each must exit 0.

```bash
python3 scripts/deploy/inventory.py --check evidence/deploy/oracle-staging/inventory/20261201T054053Z.json
```
Asserts every need in `inventory.NEEDS` against the recorded facts (exit 2 names the failed needs).

```bash
python3 scripts/deploy/inventory.py
```
Re-measures the live host (read-only) and writes a new receipt. Run it only when the host may have changed. Otherwise
reuse the receipt above.

```bash
python3 scripts/deploy/validate_plan.py
```
Asserts:
1. Every `Phase*` folder under `docs/deployment/OracleStagingDeployment/` holds exactly `plan.md`, `checklist.md` and
   `validation.md` (plus optional `HumanResponsibility/` and, after completion only, `mistakes_and_improvements.md`).
2. Every `HumanResponsibility/` folder holds `human-responsibility.md` and `checklist.md`.
3. No file tracked by Git or staged (`git ls-files -co --exclude-standard`) contains a PEM private-key header or the
   target's `host` value read from the gitignored target file.
4. The target file is ignored by Git and has mode 0600, and the key it names has no group/other permission bits.

Guard proof (done 1 December 2026; repeat after changing the validator): plant a file holding a private-key header, and
separately one holding the host value, in an untracked path; the validator exits 1 and names the file; remove it.
