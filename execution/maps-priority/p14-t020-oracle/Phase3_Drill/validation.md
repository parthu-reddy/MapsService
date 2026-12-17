# Phase 3 validation — gates fixed before any run (CP-117)

The run's report carries this file's SHA-256; a later change makes the run unrecordable.

| Gate | Holds when |
|---|---|
| g1 | the eight plan actions ran in order, without error, within 5 s of plan |
| g2 | the unready edge replica, over at least 10 samples, ran, never listened and completed 0 requests |
| g3 | after its network returned that replica listened and completed requests; the added Valhalla received ≥ 50,000 bytes |
| g4 | every replica has the original's image, config hash and mounts |
| g5 | no incorrect 200; unexplained answers (not 200, not a coded 429/503) < 0.005 for tiles and for dynamic |
| g6 | from 800 s every offer is answered correctly |
| g7 | no ACL probe answered 2xx; at least 90% of probes got their expected refusal |
| g8 | every shard's read-back is complete, 0 lost, every row correct |
| g9 | at least 10 writes replayed with their keys, every replay correct |
| g10 | one edge and one Valhalla run at the end, identical to the originals |
| g11 | safety guard never tripped; active release unchanged; load rows removed |

Verdict: `failed` if any gate fails; otherwise `incomplete` while a variant is missing (`in_flight_write_replay` when no
write was unanswered; `autoscale_oscillation` until a policy exists); otherwise `passed`.
