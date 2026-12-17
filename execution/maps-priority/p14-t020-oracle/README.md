# P14-T020 — scaling loss and replica churn on Oracle staging

Original procedure: add/remove instances under load, terminate one, vary load around the scaling threshold. Expected:
only warmed, graph/data-compatible instances receive traffic; in-flight effects follow documented retry/idempotency;
scaling stabilises within policy and never disables ACLs or duplicates acknowledged writes.

- [DECISIONS](DECISIONS.md) — which variants apply to one-host compose, and what needs the user.
- [scale-plan.json](scale-plan.json) — the candidate capacity plan: min/max replicas and warm-readiness per service.
- [Phase1_Tooling](Phase1_Tooling/plan.md) → [Phase2_Calibration](Phase2_Calibration/plan.md) → [Phase3_Drill](Phase3_Drill/plan.md)

**Current limit:** the row cannot pass yet. The recorder answers `incomplete` even when every gate holds, because no
scaling policy exists (DECISIONS U1).
