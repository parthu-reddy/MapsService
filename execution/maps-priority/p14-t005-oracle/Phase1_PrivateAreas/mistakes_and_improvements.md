# Phase 1 (private areas on staging): mistakes and improvements

Written 14 December 2026, after the ship and staging verification. Every item below was observed in this phase.

## Mistakes

1. **CI read a planted defect.** A planted-defect run was editing `area_coverage.py` in place while the full CI was
   running from the same checkout, so one deploy test failed (`evidence/P03/ci-runs/20261214T021344.277800Z`).
   Rerunning with nothing else in the checkout passed (`20261214T021954.652694Z`). New pitfall **CP-113**.
2. **An unused column made the startup timing look fast.** The first timing (9 ms) read cell hashes in a subquery
   whose columns nothing used, so PostgreSQL skipped hashing. The check now sums the hash lengths and bounds, as the
   validator needs them. The real time is 118 ms. A planted defect (`startup_hashing_unmeasured`) proves the test
   catches this.
3. **A mutation survived and exposed an unneeded step.** `cells_not_unioned` survived because GEOS relate already
   treats a collection as a union across cell seams. The union step was removed (D9). The planted defect was replaced
   by `only_first_candidate_cell`, which the tests catch.
4. **A test depended on an earlier test's leftover state.** On the first native run on the VM, the kind-mismatch test
   used the synthetic release, whose source row an earlier subtest had deleted. The positive case now uses the
   admitted release.
5. **Selftest assumptions.** The build failed with "extension already exists", and psql printed booleans as `true`
   while the comparison expected `t`. Fixed with `CREATE EXTENSION IF NOT EXISTS` and comparisons against `true`.
6. **The Martin health check could not run.** The Martin image has no shell, so `--health-cmd` reported "unhealthy"
   whether or not Martin was serving. The probe now uses a sidecar `wget` of `/public_fixture` plus the log tails.
7. **Wrong `--out` for the P15 harnesses.** `boundary.py --out` and `supply.py --out` both take the run folder
   itself. Passing a parent nested one report a level too deep, and made the other refuse to start because the folder
   already existed. The report was moved up before recording.

## Improvements kept

- `scripts/areageometry/native_oracle.py` runs the native PostGIS suites on the VM, which can pull the pinned image
  (D12). Use it whenever the laptop cannot pull from OCIR.
- `remote.send_bytes`/`read_bytes` move files to and from the VM with checked paths, so file transfers are no
  longer ad hoc.
- `private_features_check.py` sends everything it prints through the DSN-password redactor, and a test proves no
  password ever reaches stdout or the receipt.
- The coverage manifest (`config/deploy/area-coverage.json`) holds every build proof, and `load` is idempotent: a
  rerun reports `present`.

## Applicable pitfalls

CP-101, CP-105, CP-107, CP-110, CP-111 (nothing pushed during the ship), CP-112, CP-113 (new).
