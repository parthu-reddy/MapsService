# Phase 3 checklist

- [ ] Review the existing tests for mixed-public-load and p13_oracle; map each new assertion to the coverage they
      already have.
- [ ] Mix scheduler: one shared schedule across shards, per-endpoint accounting; tests at the real lengths (CP-112).
- [ ] Response validators for each endpoint; tests with recorded real answers.
- [ ] p14_oracle.py with a bounded `--seconds`; refactor the code shared with P13 and rerun the P13 tests.
- [ ] `mistakes_and_improvements.md` once the phase is done.
