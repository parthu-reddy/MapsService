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

**Status 19 Dec 2026:** unchanged, still blocked only on the operator price and budget (g6, g7). P14-T020 failed, so the
envelope states that scaling out does not add capacity today (F1 in the T020 DECISIONS) and claims no autoscaled capacity.
