# Phase 4 checklist

In CI since 29 December 2026: every group passed on the hosted runner, with the coverage floors, in publish-images run 52394115228. The first run failed: the budget counted differently on another Python version (CP-182). Decisions C and D: the user left them to the implementing agent on 29 December 2026 ("take best decisions"). `staticcheck` (v0.8.2) and `govulncheck` are in the group `go` (the hosted run named above is older than they are).

| | Item | Model |
| --- | --- | --- |
| [x] 4.1 | Move the two audit tools; `design_budget.py` with `config/design-budget.json` | Sonnet |
| [x] 4.2 | Unit tests on small made-up sources: new, grown, fallen, removed | Sonnet |
| [x] 4.3 | `staticcheck` pinned; findings fixed or switched off with a reason | Sonnet |
| [x] 4.4 | Coverage floors; time cost measured | Sonnet |
| [x] 4.5 | Four fuzz tests with stored examples; 30 s each, side by side; faults found become unit tests | Sonnet |
| [x] 4.6 | `receipts_of.py`; list for phases 5 and 6 | Sonnet |
| [x] 4.7 | Stages in `ci.py`; `verify_groups.py` knows them; the longest group grows by at most 20 s | Sonnet |
| [x] 4.8 | `validate.py 4` passes; is a gate easy to dodge or a nuisance? | Opus review |
| [x] 4.9 | Decision D put to the user | Opus |
| [x] 4.10 | `mistakes_and_improvements.md` | Sonnet |
