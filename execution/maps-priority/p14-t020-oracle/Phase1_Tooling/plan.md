# Phase 1 — tooling

- `scripts/performance/scale_drill.py`: VM side script on the existing `side=` mechanism of `p14_oracle.py`; it drives
  the plan `PLAN` with compose and docker, samples each replica every 5 s and always restores one replica of each.
- `p14_oracle.py` procedure `P14-T020`, generator profile `p14-t020` with write replay.
- `record.py`: gates of Phase3_Drill/validation.md.
- The policy (K8) once listed here was removed on 21 December 2026 (DECISIONS, "One engine replica").
