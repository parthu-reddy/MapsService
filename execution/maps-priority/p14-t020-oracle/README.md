# P14-T020 — scaling loss and replica churn on Oracle staging

Original procedure: add/remove instances under load, terminate one, vary load around the scaling threshold. Expected:
only warmed, graph/data-compatible instances receive traffic; in-flight effects follow documented retry/idempotency;
scaling stabilises within policy and never disables ACLs or duplicates acknowledged writes.

- [DECISIONS](DECISIONS.md) — which variants apply to one-host compose, and what needs the user.
- [scale-plan.json](scale-plan.json) — min/max replicas and warm readiness per service.
- [Phase1_Tooling](Phase1_Tooling/plan.md) → [Phase3_Drill](Phase3_Drill/plan.md) → [Phase4_InFlightWrite](Phase4_InFlightWrite/plan.md)
  → [Phase5_OneEngineReplica](Phase5_OneEngineReplica/plan.md)

One run: the edge drill (an unready then ready replica added, the busiest killed with writes in flight, restored and
removed). Valhalla runs one replica and no replica policy is deployed (DECISIONS, 21 December 2026), so the
`autoscale_oscillation` variant is not applicable. The recorder derives that from the replica count and withdraws it if the
code, compose or the run gives any count but one.

**Passed on 21 December 2026**, drill 20261221T064846Z on the one-replica stack. The pass of 20 December (drill 20261220T041333Z
with policy run 20261219T075900Z) was withdrawn when the policy was removed; its receipt is in
`evidence/P14/P14-T020/superseded/20261220T041333Z`.
