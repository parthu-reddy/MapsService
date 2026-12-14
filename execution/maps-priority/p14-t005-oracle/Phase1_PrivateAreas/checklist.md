# Phase 1 checklist

- [x] Read the edge wiring, `privateareas`, the validator, schema 0009 and the staging env/DB state (14 Dec 2026).
- [x] `area_coverage.py build`: cells from the retained postal build; unit tests on cell splitting and snapping.
      Build 20261214T015451Z on the pinned image: 425 cells, every proof true (receipt
      `evidence/deploy/area-coverage/20261214T020132Z-build.json`; manifest `config/deploy/area-coverage.json`).
      `selftest` forces deep splits of a fixture through the same SQL on the VM (`20261214T015445Z-selftest.json`).
      `tests/deploy/test_area_coverage.py` 15 tests. Decisions D6, D7, D11.
- [x] Validator: frozen cell coverage, kind from config; Go tests cover inside, outside, across a cell seam,
      a straddle of the coast and the kind mismatch. Planted defects go red.
      Subtests `TestAdmittedCoverageCoversAcrossCellSeams`, `TestCoverageKindMustMatchConfig`, `TestCoverageCellBound` of
      `TestNativeAreaGeometry`, plus unit tests `TestCoverageCellCandidates` and `TestPreflightBounds`. Native suites pass
      on the VM (`evidence/P08/geometry-oracle/20261214T015653Z-1b826a`). 7 Go defects killed
      (`evidence/P14-T005/phase1-mutations/go-20261214T015307Z`, `go-20261214T015724Z`). Decisions D8, D9, D12.
- [x] `stack.py` `areas_runtime` login, `vault_secrets.sh` secrets, compose env; tests. Martin moved to
      `sslmode=verify-full` with its CA (`ssl_root_cert`); `private_features_check.py --martin-probe` proved on the VM
      that a throwaway Martin serves through `database` and is refused under another name
      (`evidence/deploy/private-features/20261214T021211Z-martin-probe.json`). Decision D10.
- [x] `private_features_check.py` with its redactor test (a DSN password never printed); wired into `stack.py verify`.
      `tests/deploy/test_private_features_check.py` runs the VM script against a fake `docker`. 21 Python/VM
      defects killed (`evidence/P14-T005/phase1-mutations/py-20261214T020334Z`, `py-20261214T021626Z`).
- [ ] Run CI from a clean worktree (CP-110). Ship; load coverage on the VM; verify goes green.
      - [x] Clean detached worktree of HEAD plus only this phase's files: foundation 108 OK, deploy 262 OK, touched Go
            packages OK, repository guard clean (14 Dec 2026).
      - [x] Coverage loaded and checked on the VM before the ship: 425 cells, hashes equal, 36/36 PINs covered,
            startup read 118 ms (`evidence/deploy/area-coverage/20261214T021414Z-load.json`, `20261214T021448Z-check.json`).
      - [ ] Commit (awaiting the user), ship, `stack.py verify` green with the `private:*` checks, P15 receipts refreshed.
- [ ] `mistakes_and_improvements.md` once the phase is done.
