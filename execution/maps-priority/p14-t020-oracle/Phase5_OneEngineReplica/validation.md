# Phase 5 validation — gates fixed before any run (CP-117)

## Drill run (P14-T020)

The run's report carries this file's SHA-256; a later change makes the run unrecordable.

| Gate | Holds when |
|---|---|
| g1 | the five plan actions (edge add unready, ready, kill, restore, scale down) ran in order, without error, within 5 s of plan |
| g2 | the unready edge replica, over at least 10 samples, ran, never listened and completed 0 requests |
| g3 | after its network returned that replica listened and completed requests |
| g4 | every replica has the original's image, config hash and mounts |
| g5 | no incorrect 200; unexplained answers (not 200, not a coded 429/503) < 0.005 for tiles and for dynamic |
| g6 | from 800 s every offer is answered correctly |
| g7 | no ACL probe answered 2xx; at least 90% of probes got their expected refusal |
| g8 | every shard's read-back is complete, 0 lost, every row correct |
| g9 | at least 10 writes replayed with their keys, every replay correct (volley replays included) |
| g10 | exactly one edge and one Valhalla run at the end, identical to the originals |
| g11 | safety guard never tripped; active release unchanged; load rows removed |
| g12 | `cleanup_after.cleanup.deleted` equals the sum of `result.created` over the 6 shards (distinct area and note ids, including setup) |

## Variants

`in_flight_write_replay` counts as executed only if at least one replayed write (regular or volley) was unanswered
(no status or 5xx), had `sent_ms <= killed_at_ms - 20` and `ended_ms >= kill_started_ms`, and its replay was correct.

`autoscale_oscillation` is not applicable with one engine replica: there is no scaling threshold to vary load around (user
decision, 21 December 2026). It is derived, never set by hand. All three counts must be exactly 1:

| Count | Source |
|---|---|
| `derived` | ceil(`CountryEngineSlots` / worker threads in the compose command), `national_services.engine_replicas()` |
| `compose` | `deploy.replicas` of `valhalla` in `deploy/compose.production.json`; an absent count is not 1 |
| `sampled_in_run` | distinct Valhalla containers in every line the run's drill wrote, running or not |

Then the variant is listed in `variants_not_applicable` with the counts. With any other count it is in `variants_not_executed`
and the verdict cannot be `passed`. `record_staging_result.py` checks the counts again and refuses a pass unless each is 1.

Verdict: `failed` if any gate fails; otherwise `incomplete` while an applicable variant is missing; otherwise `passed`.

## Programmatic checks before any run

```bash
python3 -m unittest tests.performance.test_p14_t020 tests.performance.test_record_staging_result tests.performance.test_p14_oracle \
  tests.deploy.test_national_services tests.deploy.test_stack_rollout
node --test tests/performance/p14-load.test.mjs
.tools/go/go1.27.5-darwin-arm64/go/bin/go test ./internal/routinggraph/
python3 scripts/testing/mutate.py tests/performance/mutations/p14_t020.json --out <dir>
python3 scripts/testing/mutate.py tests/deploy/mutations/engine_replicas.json --out <dir>
python3 scripts/testing/mutate.py tests/performance/mutations/record_staging_result.json --out <dir>
```
