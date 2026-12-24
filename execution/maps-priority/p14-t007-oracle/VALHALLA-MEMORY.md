# Valhalla's memory after the eight-hour soak (24 December 2026)

**Cause: Valhalla's HTTP library keeps two small records for every request it has answered.** One is freed only when the connection
closes, the other never. Closing a connection that has carried many requests also causes a burst of work and memory.
The leak is proven from source and its size matches the soak. It has not been reproduced in isolation, and no fix is made.

Everything here came from saved samples, source code and read-only looks at the server. No load, restart or setting change.

## Proven

- **The live engine runs `prime_server` 0.12.0** (`libprime_server.so.0.12.0` is mapped in the process). Valhalla 3.9.3 builds that version
  (`scripts/install-linux-deps.sh`).
- **Record 1, per connection.** `src/prime_server.cpp` adds each request id to the connection's `enqueued` list and never removes it when the
  request is answered. On close it sends every id to all workers as an interrupt.
- **Record 2, for the whole server.** Each request is also added to `request_history`. Only `handle_timeouts` removes entries, and only when
  `timeout_seconds` is finite. Ours is `-1` (`internal/countryrouting/testdata/valhalla-serving.json`), so nothing is ever removed.
- **Upstream confirms the first.** [valhalla#6616](https://github.com/valhalla/valhalla/issues/6616), closed 17 December 2026: after 600,000
  `/status` requests on two connections, closing them took memory from 0.3 to 2.4 GB and stalled the engine for 8 s. The fix, `prime_server`
  0.14.1, is on Valhalla's master and not in 3.9.3.
- **Upgrading alone is not enough.** 0.14.1 still never trims `request_history` when the timeout is infinite.
- **We keep connections open under load.** The routing pool holds two (`CountryEngineSlots`), closed after 90 s idle (Go's default transport).
- **The jump, second by second.** It ran from 12:28:02 to 12:28:12 IST, 85 s after the load window ended, with Valhalla using its full two CPUs.
  Usage reached the 2,048 MiB limit at 12:28:11. The first soak did the same 72 s after its load, for about 3 s.
  No other saved run with samples to compare shows such a burst; none of them records 90 s after its load.
- **After the ship, 14:17 IST:** the limit is 3,221,225,472 bytes, 543 MiB is in use, with no limit hits and no restarts.

## Matches the measurements, not proven directly

- **Slow growth.** With glibc's block sizes the records take 32 and 48 bytes: 80 a request. At about 20 engine requests a second that is
  5.5 MiB an hour; the soak measured 5.4 to 6.0. One user route makes about four engine requests, hence about 340 bytes a route.
- **The jump.** The engine had answered about 620,000 requests since it started, most of them in the soak. Six workers each store the ids they are sent, for
  at least the moment of the burst. This explains the timing and the CPU use. The exact 141 MiB was not derived.
- **Why it stayed high.** The workers do drop old ids, but our allocator settings (P13-T011 D8) keep freed memory for reuse.

## Not explained

- The first soak stayed flat for three hours before growing about 3 MiB an hour. Filling already-freed gaps would explain it; not checked.
- The short 40 MiB rises that go away again, every 5 to 6 minutes in the second soak. They do not accumulate.

## Corrections

- S26 says the peak was 1,858 MiB with about 40 hours to the limit. That covers the measured window only; the limit was reached 95 s after it.
- The first version of this file said no request explains the jump and that no upstream report exists. A connection closing explains it, and
  #6616 is the report. It also suggested testing `glibc.malloc.arena_max`; that would not stop either record, so it is withdrawn.

## What it means

- The 3,072 MiB limit gives room; it does not stop the growth.
- The burst grows with the requests a connection has carried. Long steady traffic followed by a quiet 90 s, or a restart of the
  release service, is the risky moment: memory jumps and directions wait. The soak's burst lasted about 10 s.
- On staging's normal light traffic, connections close often, so the first record stays small. The second is about 1 MiB a day from health checks.

## Recommended fix (not made)

1. **Set `httpd.service.timeout_seconds` to 60** in the serving configuration. This bounds `request_history`. The routing client gives up at
   18 s, so no live request is cut. Change together: `scripts/national/valhalla_serving.py`, `DeriveServing` in `internal/countryrouting`,
   both fixtures and the pinned hash in `config/deploy/national-services.json`.
2. **Close each engine connection after 1,000 requests** in `internal/routinggraph`. This bounds the per-connection list and makes each
   burst tiny, at the cost of one local connection setup per 1,000 requests.

Step 2 can go once we run a Valhalla release with `prime_server` 0.14.1. Step 1 must stay. Building our own Valhalla now would also fix the
first record, but it replaces a pinned upstream build and is more work.

## Local check: prepared, not run

`valhalla_request_history.py` runs three small containers one after another (as deployed, with step 1, with both steps), sends each 240,000
`/status` requests and compares memory. It is a leak check, not a performance measurement. Its judging was tested on made-up readings only.

    python3 execution/maps-priority/p14-t007-oracle/valhalla_request_history.py \
      --graph /Users/parthureddy/Documents/MapsService.nosync/.tools/P01/20261019T090525.437721Z --image <pinned Valhalla image>

- **Needs:** Docker, 1 GiB for the container, and the pinned image already on this Mac (it never pulls; whether the image is here was not checked).
- **Expected:** about 80 bytes a request as deployed, about 32 with step 1, near 0 with both. Below 50 as deployed means this explanation is wrong.
- Whether the engine starts on that tiny graph with the serving configuration is untested.

## Server test: planned, not run, needs the user's yes

Not needed to find the cause. Use it once, after the fix ships, to show memory stays level. No script exists for it yet.

- **What:** 100,000 small `/locate` requests straight to Valhalla from inside the server, over two connections, at 50 a second: 34 minutes.
  First 5 minutes of the same requests to fill the caches, then 2 minutes idle at the end. About 41 minutes in all.
- **Effect on users:** directions share Valhalla's two threads, so they may be slower for those 41 minutes. If the fix does not work, expect a
  stall of a few seconds at the end. Search and map tiles do not use Valhalla.
- **Stop at once if:** Valhalla passes 2,304 MiB, any limit hit or restart, any failed request, a directions probe fails or takes over 3 s, or
  the server has under 4 GiB available.
- **What it decides:** unfixed, 100,000 requests keep about 7.6 MiB and closing causes a burst. Under 2 MiB and no burst: the fix holds.
  7 MiB or more: it does not. In between: repeat the local check before trusting either.

## Until it is fixed

- **No alert exists.** Maps runs no Prometheus or Alertmanager; the user deferred alerts on 3 December 2026 (Phase 11, H11b).
- **The deploy check does not warn.** `national_services_check.py` passes memory whenever the peak is at or under the limit, so it also passes at
  the limit. It runs only when someone runs it.
- **What does exist:** Docker restarts Valhalla if it is killed (`unless-stopped`). That interrupts directions.
- **No planned restart is needed at present traffic.** Read the memory after any long load run. If it is above 2,304 MiB (75% of the limit),
  restart Valhalla alone at a quiet time; that needs the user's yes.
