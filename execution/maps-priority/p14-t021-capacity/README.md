# P14-T021 — measured capacity and cost envelope

Nothing is measured here: `envelope.py` re-derives the envelope from recorded runs. Today it says: **220 offers/s** (200
tiles + 20 dynamic) passed for 30 minutes (P14-T005); 500/s was tried and failed (P14-T004, 341 correct/s); saturation
in between is not measured; one 4-CPU/24 GB VM, no failover. Cost is **blocked**: no price or budget was ever provided.

[Phase1_Derivation](Phase1_Derivation/plan.md) → [Phase2_OperatorInputs](Phase2_OperatorInputs/plan.md)

## Needs the user
Fill `config/operator/capacity-cost.v1.json` (or say it in chat): currency, monthly price of the VM with its volumes,
price per TB of egress, and the monthly budget. A free-tier host is price 0, but only the user can say what is billed.
The envelope's egress figure (25 MB/s of response bodies, about 66 TB a month if sustained) is an upper bound derived
from the rated run, not a network meter reading.

**Status 19 Dec 2026 (final): passed, conditionally.** Earlier that day the envelope was blocked because the operator's
USD 0 egress price assumed the free allowance covers the rated load: it covers 10 TB a month and the rated load sustained is
65.7 TB. The operator then capped monthly egress at the 10 TB free allowance, said resource limits follow Oracle's
pay-as-you-go free account, and stated the compute limit is 4 CPUs and 24 GB. The envelope supports the rated load for 15.2%
of a month (about 4.6 days of 30) at USD 0; the cap is an operating limit that nothing in the stack enforces. Gate g8
checks the host against the stated free limits. Oracle's Always Free page, read twice, says 2 OCPUs and 12 GB, so the
tenancy's real entitlement is unconfirmed (Oracle console, Limits, Quotas and Usage). P14-T020's drill now passes every gate
but its in-flight write replay variant is unexecuted, so no autoscaled capacity is claimed.
