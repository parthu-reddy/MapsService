# Adopted implementation decisions

P00 freezes the engineering contract. Its contract tests exercise the documented
decisions and adverse examples; they do not certify the future map application.

- [0001 — Scope, generic metadata and permissions](0001-scope-and-identity.md)
- [0002 — Exact geography and coverage](0002-geography-and-coverage.md)
- [0003 — Runtime boundaries and technology gates](0003-runtime-boundaries.md)
- [0004 — Evidence, state and resume](0004-evidence-and-resume.md)
- [0005 — Workload and payload defaults](0005-workload-and-limits.md)

The machine-readable implementation contracts are under `config/contracts/`.
The main plan's R01–R37 and U01–U52 mappings remain authoritative source
traceability. Versioned contracts retain the original source digests, origin
labels, owners, acceptance suites, task graph and activation restrictions.

Changes to a contract require a new revision, affected tests and explicit
evidence invalidation. A measured operating limit can replace an engineering
hypothesis only through that process; it cannot erase the source's stretch goal.
