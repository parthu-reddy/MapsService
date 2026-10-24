# OG01 — Actual implementation and acceptance

**State:** locally verified; completed 2026-10-19T05:09:47.626015+00:00. P00's five contract deliverables
and all 16 primary engineering-contract scenarios passed. No map application,
HTTP service, PostGIS, routing engine, real India-source or production acceptance
is claimed. Global XC-T024 integration remains P15 work; this phase supplies its
tested lessons-lifecycle contract.

## Delivered

- Versioned R01–R37 / U01–U52 requirement manifest, original source hashes,
  origins, 35 owner mappings and explicit future activation gates.
- Actor/operation decision matrix with public reads, approved-editor creation,
  owner/resource grants, separate publication and revocation restrictions.
- Generic metadata/typed-control separation, exact topology and coverage
  semantics, and independent synthetic decision examples.
- Measurable workload definitions, preserved source stretch goals, explicit
  hardware/cold-cache/operator gates and inclusive payload/complexity limits.
- Initial ADRs, explicit blockers, stable task graph, task/evidence/resume
  schemas, actual evidence verifier, immutable test runner and read-only doctor.

## Reproduce and inspect

```sh
make contracts-check
make contracts-test
python3 tools/validate_execution.py --write-report
make doctor
```

The accepted run is [20261019T053132.611493Z](../../../evidence/P00/runs/20261019T053132.611493Z/observations.json)
with its [actual unittest log](../../../evidence/P00/runs/20261019T053132.611493Z/unittest.log).
Canonical task proof is under `evidence/P00/P00-W01` through `P00-W05`; all
original case evidence paths are populated. Each manifest carries exact code,
contract, fixture, source and artifact digests and an explicit scope.

## Human input and downstream handoff

No human input is required to complete P00. Production data rights, source
access, deployment identity, budget and a real client-device profile remain
external gates owned by later phases. Read the actual lessons file here before
OG02 and later work. Continue labelled local fixture work while external facts
remain unknown; never mark real-source or production admission passed.

Final revalidation corrected the parsed-field error classification and added independent UTF-8 string/key/array boundary assertions. Current 16-case evidence passed; earlier runs and canonical proof versions remain preserved under `evidence/P00/revalidation-events/`.
