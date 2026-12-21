# Front-door admission for P14-T006 (design, 18 December 2026)

## Why

The rerun `20261218T045916Z` (DECISIONS T20) still fails backpressure_explicit, latency_recovered_within_budget and
no_offer_dropped. Read from its rows and samples:

- **Capacity:** the stack completes at most about 270–300 requests a second: about 255–272 tiles and 25 dynamic
  operations. At that point the host is 99% busy.
- **Above capacity, requests queue:** from 1.5x onwards the tile path holds a median of 530–578 tiles in flight,
  against 2 at 1x (max 57). Little's law gives 578 ÷ 256 ≈ 2.2 s of queueing. The successful tile median goes from
  8 ms to 1.5–1.9 s.
- **Refusals queue too:** `TILE_BUSY`, `ROUTING_BUSY` and `AREA_BUSY` reach the client after a median of about 1.2 s,
  although each service refuses within its own 200 ms wait. The queueing is in front of the services: the proxy
  hands everything to the gateway, the largest service CPU user at the hold (0.72 cores; the generators take 1.4 cores
  by procedure).
- **Unsent offers:** these are the generator's own concurrency ceiling filling up behind that queue.

## What

A bounded in-flight cap in the **proxy** (Caddy, Go). It refuses before the gateway, edge or any backend spends CPU:

- **Classes:** tiles and API, each with its own active and queue bounds and a 100 ms queue wait.
- **Refusal:** 503 with `Retry-After: 1`, `Cache-Control: no-store` and the error envelope. The code is
  `PROXY_TILE_BUSY` or `PROXY_API_BUSY`.
- **Logging:** a 10 s summary record, as for public's tile gate.
- **Bounds:** set in the Caddyfile, so tuning after a calibration is a deploy, not an image publish.

The admitted queue is at most active plus queued (192 tiles). At capacity that clears in under 1 s, so recovery has no
backlog to drain, and the overload that remains is refused by name within about the queue wait.

## Bounds (from measured rows, not guessed)

Peak in flight at 1x (the cap must never refuse at 1x: the baseline gate needs 0 explicit refusals):

| Run | Tiles max | Tiles p99 | Dynamic max |
|---|---|---|---|
| P14-T005 run of record `20261215T104510Z` (1,800 s, passed) | 48 | – | 8 |
| P14-T006 rerun `20261218T045916Z`, 1x warm-up and baseline | 57 | 33 | 9 (corrected 18 Dec: the warm-up peaked at 9, the baseline window at 8) |
| P14-T006 rerun, recovery | 578 (backlog draining) | 56 | 64 |

The resulting bounds:

| Class | Active | Queued | Wait |
|---|---|---|---|
| Tiles | 96 | 96 | 100 ms |
| API | 48 | 48 | 100 ms |

Active is at least 1.6× the largest 1x peak. The queue absorbs bursts. The bound a tile can wait in the cap is
96/255 s plus 0.1 s, about 0.5 s.

P14-T005's "384 in flight" is the generator's concurrency ceiling (six shards of 64), not observed load. Its passing
run peaked at 48 tiles and 8 dynamic operations, so the cap does not refuse it. That also confirms public's own gate
(32 active + 32 queued) stays clear of P14-T005.

## Session class (21 December 2026)

Sign-in and session requests (`/api/v1/maps-session/*`) used to share the api slots. In the 2.5x hold of `20261221T073448Z` three session checks
got a 503 in the seconds when routes and search filled those slots, and earlier runs refused a sign-in the same way. They now have their own class,
checked before api, and api is everything else under `/api/`.

| Class | Active | Queued | Wait | Code |
|---|---|---|---|---|
| Session | 16 | 16 | 100 ms | `PROXY_SESSION_BUSY` |

- **Active 16** is the edge's own limit: `JavaClient.inflight` allows 16 Identity calls at once and the 17th is refused with 429.
- **16 + 48 (api) = 64**, the edge's `admitted` request slots. The two classes together can fill the edge and never exceed it.
- **Measured peaks** of session requests in flight, from the keepers' logs of four runs (`20261220T134347Z`, `20261221T003557Z`,
  `20261221T010755Z`, `20261221T073448Z`): 8 at 1x and 11 in the overload steps, with ten keepers in step. 16 is 2x the first and above the second.
- **The gateway** already counts session requests as their own population (`MapsGatewayFilter`), so nothing changes there.
- **Not solved here:** session requests still share the edge's 16 Identity calls with private reads and writes, and the host's CPU. The session
  keeper now logs the refusal's code, so a later refusal names the hop.

`tests/deploy/test_proxy_admission.py` reads both edge limits from the Go source and the peaks from the committed runs.

## Phases (dependency order)

1. `Phase1_ProxyAdmissionModule`: the Caddy handler module and a proxy build that includes it.
2. `Phase2_ProxyWiring`: the Caddyfile directive, deploy guards, telemetry and docs.
3. `Phase3_ShipAndRerun`: ship, then calibrate. If the calibration holds, rerun on Oracle staging and judge it with
   the frozen validation.md.

## Out of scope

- No bound in `Phase3_StepStress/validation.md` changes.
- Recording a second P14-T006 verdict needs a user decision on record.py's one-verdict rule (T20). This plan does not
  edit recorded bytes.
- No end-to-end tests.
