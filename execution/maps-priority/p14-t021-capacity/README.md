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

**Status 19 Dec 2026 (final): passed, conditionally** (see the end of this paragraph). Earlier the same day it was blocked on one operator decision (g6, g7). The operator gave host USD 0, budget USD 0 and egress
USD 0 per TB believing the free allowance covers it. It covers 10 TB a month (Oracle, Always Free Resources); the rated load
run nonstop is 65.7 TB. So `monthly_free_egress_tb` is 10 and the price per TB of the 55.7 TB above it is null. At 10 TB the
free allowance carries the rated load for about 15% of a month (about 4.6 days of 30). The operator decides one of: a price
per TB above the allowance and a budget that covers it (Oracle's overage price was not readable here), a budget of 0 with a
cap that keeps egress at or below 10 TB a month (about 0.15 of the rated load), or another host. P14-T020's drill now
passes every gate (see its DECISIONS), but its in-flight write replay variant is unexecuted, so no autoscaled capacity is claimed.
