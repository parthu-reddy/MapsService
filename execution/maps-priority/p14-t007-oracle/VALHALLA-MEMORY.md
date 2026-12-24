# Valhalla's memory after the eight-hour soak (24 December 2026)

**Cause: Valhalla's HTTP library keeps two small records for every request it has answered.** One is freed only when the connection
closes, the other never. Closing a connection that has carried many requests also causes a burst of work and memory.
The leak is proven from source, matches the soak and is reproduced on this Mac. A two-part fix is made on this branch, not shipped.
**Fixed in a patched image, which passed the 40-minute check on this Mac, and live since 24 December 2026, 22:02 IST** (`eb2bf02a8`). Slow growth has not
been measured on the server. An earlier fix (recycling our connections) failed the same check and is removed.

The server was only read. The check ran on this Mac.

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
- **The jump.** The engine had answered about 620,000 requests since it started, most of them in the soak. Six workers each store the ids they are sent. This explains the timing and the CPU use. The exact 141 MiB was not derived.
- **Why it stayed high.** The workers do drop old ids, but our allocator settings (P13-T011 D8) keep freed memory for reuse.

## Not explained

- The first soak stayed flat for three hours before growing about 3 MiB an hour. Filling already-freed gaps would explain it; not checked.
- The short 40 MiB rises that go away again, every 5 to 6 minutes in the second soak. They do not accumulate.

## Corrections

- S26 says the peak was 1,858 MiB with about 40 hours to the limit. That covers the measured window only; the limit was reached 95 s after it.
- The first version of this file said no request explains the jump and that no upstream report exists. A connection closing explains it, and
  #6616 is the report. It also suggested testing `glibc.malloc.arena_max`; that would not stop either record, so it is withdrawn.

## What it means

- The 3,072 MiB limit (shipped on 24 December 2026, `b18a57f7f`) gives room; it does not stop the growth.
- The burst grows with the requests a connection has carried. Long steady traffic followed by a quiet 90 s, or a restart of the
  release service, is the risky moment: memory jumps and directions wait. The soak's burst lasted about 10 s.
- On staging's normal light traffic, connections close often, so the first record stays small. The second is about 1 MiB a day from health checks.

## The fix (live)

1. **`httpd.service.timeout_seconds` is 60** in the serving configuration (`scripts/national/valhalla_serving.py` and `DeriveServing`, with both
   constants, the shared fixture and the pinned hash). This trims `request_history`.
2. **`deploy/valhalla/prime-server.patch`**, applied to `prime_server` 0.12.0 in `deploy/Dockerfile.valhalla`. An answered request leaves its connection's
   list, and the timeout interrupts only requests still in progress. No header changes, so upstream's Valhalla binaries are kept. The library's own
   six test programs must pass or the image does not build.

**They ship together.** The new serving file on the old image still has the burst, and the patched image with the old file never trims `request_history`.

0.14.1 alone would not replace the patch: its timeout still interrupts every answered request, which each worker then remembers for 600 s.

**The timeout cannot cut off a valid route.** The longest engine budget is 18 s (`CountryBudget`), enforced by the pool's own client, so the
caller has gone 42 s before the engine gives up. A test keeps the timeout at three budgets or more. No product code calls the matrix
endpoint. When the timeout fires the engine answers 504, which callers see as `ErrUnavailable`, like any engine outage. Seen on the patched engine
with a 0 s timeout: 16 answers of 504, and the next request on that slot was served each time.

**Nothing is lost.** On the patched engine with both slots busy, 6,000 answers of 426 KB all arrived unchanged.

### The patched image: passed

24 December 2026, 20:24 to 21:05 IST, `valhalla_request_history.py` as committed at `ba37bbe83`, limits unchanged, both cases on two connections kept
open, about 1,201,000 requests each. Raw output: `patched-steady-20261224.txt`.

| | As deployed | Patched | Limit |
|---|---|---|---|
| Bytes a request, from minute 15 | 83.6 | 5.9 | 8.4 (a tenth of as deployed) |
| Memory added on closing, MiB | 594.8 | 0.0 | under 8 |
| First answer after closing | 8.9 s | 0.003 s | none set |
| Memory at the start and end of load, MiB | 51 and 150 | 51 and 61 | none set |

The patched engine read 57 to 60 MiB in minutes 5 to 15, 53 to 55 in minutes 20 to 35, and 61 at the end. Other programs on the Mac pushed load to 77 for a time;
free memory never fell below 33%. The image tested is the pinned image plus the library, linux/arm64. The published one will be built from upstream's
base, for both platforms.

## Earlier local checks: the fix by recycling, replaced (24 December 2026)

In these tables "Both" and "Recycling" mean our client replaced each connection after 1,000 requests. That code is removed.

`valhalla_request_history.py` sends only `/status` to the pinned engine on a tiny graph. It is a leak check, not a performance measurement.
Raw output: `evidence/P14/P14-T007/valhalla-memory/` (Git-ignored).

Paced run: 500 requests a second for 17 minutes, about 505,000 requests a case, all four cases side by side.

| Case | End of load, MiB | After closing, MiB | First answer after closing | Bytes a request, minute 11 on | Minute 13 on |
|---|---|---|---|---|---|
| As deployed | 91 | 499 | 3.4 s | 53 | 73 |
| Timeout only | 206 | 577 | 3.2 s | 104 | 95 |
| Recycling only | 208 | 208 | 0.02 s | 54 | 49 |
| Both | 244 | 244 | 0.04 s | 57 | 8 |

- **The burst is reproduced and fixed.** It cost 409 MiB and 3.4 s as deployed, and nothing with recycling. The timeout alone does not help it.
- **Slow growth: the preset verdict failed**, 57 bytes against 53 from minute 11. Memory then looked level from minute 13, but the run ended at
  minute 17. The 40-minute run below shows that level did not last.
- **Neither part is enough alone.** Each alone kept growing after minute 13.
- **The fix holds more memory at first.** Both parts send interrupts, and every worker remembers each one for 600 s. That is a level, not a
  leak: about 190 MiB at 500 requests a second, so about 8 MiB at the soak's 20 (scaled, not measured).
- **An earlier burst run misled.** It sent 200,000 requests in under two minutes, inside those 600 s, and showed the fix growing at 720 bytes a request.

### The 40-minute run: failed

24 December 2026, 18:45 to 19:25 IST, the check as committed at `5750b7ae4`, about 1,202,000 requests a case, judged from minute 15.
Raw output: `steady-20261224.txt`, machine log `steady-20261224-machine.txt`.

| Case | End of load, MiB | After closing, MiB | First answer after closing | Bytes a request |
|---|---|---|---|---|
| As deployed | 150 | 783 | 7.6 s | 79.7 |
| Timeout only | 231 | 1,008 | 8.5 s | 48.8 |
| Recycling only | 263 | 269 | under 0.01 s | 87.1 |
| Both | 268 | 276 | under 0.01 s | 40.2 |

- **Growth: failed.** The limit was a tenth of the unfixed growth, 8.0 bytes. It measured 40.2, about half the unfixed growth.
- **Closing: failed narrowly.** The limit was 8 MiB; it measured 8.3. Single 15-second readings also move by up to 9 MiB, so this may be noise.
  It still counts as a fail. As deployed, the same step was 633 MiB.
- **The growth is not the 10-minute warm-up.** With both parts memory was level from minute 13 to about 21, then rose from about 245 to 268 MiB.
  From minute 25 to 37 it rose steadily, at 33 bytes a request.
- **Machine:** on power throughout, never stopped by a limit. Load was under 10 at the start and passed 24 later; the rate fell to about 469 a second in minutes 20 to 25.
  All four cases shared that, and the unfixed case matched the expected 80 bytes.

**First explanation, now ruled out by the test below: something is kept for every connection closed.** In minutes 25 to 37 the two cases without recycling match the source:
80 bytes as deployed (expected 80) and 36 with the timeout only (expected 32). The two cases with recycling are above it: 98 (expected 48) and 33
(expected 0). So the extra comes with recycling. `prime_server` 0.12.0's own lists show no record that outlives both parts. At 1,000 requests a connection,
33 bytes a request is about 33 KB a closed connection, which would fit the socket library's buffers for one connection (not checked in its source).
Fragmentation from the interrupts is the other candidate. The level stretch before minute 21 would be freed gaps being refilled; also not checked.

### The closed-connection test: not the connections

24 December 2026, 20:07 to 20:11 IST, `valhalla_request_history.py --connections` as committed at `20c0f46aa`, criteria set beforehand. One container
with the timeout, 100 connections a second, one request each. Raw output: `connections-20261224.txt`.

| 10,000 connections closed by | Bytes kept a connection | Verdict (20,000 or more: yes; 3,000 or less: no) |
|---|---|---|
| The engine, as the fix does | 665 | no |
| The client | 618 | no |

About 700 bytes was expected from the interrupts alone, which the workers drop after 600 s. Who closes the connection makes no real difference.

**What is left, not proven:** fragmentation from the bursts of 1,000 interrupts that each recycled connection sends to six workers. The timeout sends as many
interrupts, but one at a time, and that case showed little extra growth (36 bytes against an expected 32, minutes 25 to 37, a window chosen afterwards).

The library patch above removes these interrupts instead.

## Live, 24 December 2026

Deploy receipt `20261224T163344Z-deploy.json`: passed, 147 s. Two samples about 6 s apart failed, one on the page and one on the API; every other sample
in the 3 minutes answered. Valhalla was replaced at 16:32:24Z and started at 16:32:34Z; the release service that directions need started at 16:32:41Z.

- The running engine has `timeout_seconds` 60 and a different `libprime_server.so.0.12.0` from the one before. No limit hit, no restart.
- Directions: 2.9 km, 143 km and 569 km answered in 0.7 to 2.1 s. Bengaluru to one point in New Delhi is refused (`ROUTE_ACCESS_REJECTED`) after 12 s.
  The refusal is as old as 13 December (P13-T011 DECISIONS), when it took 2.9 s. The extra time is not from this change but from `b8540cc9f`
  (CP-146), which searches again from the nearest open roads. The recorded Delhi to Bengaluru route answers in 2.3 s with its recorded 2,172,322 m (25 December).
- Watched for ten minutes (11 readings): 12 services up, none unhealthy, no restart, no limit hit, over 20 GiB available.
- Valhalla held 101 MiB after the start and 530 after the first requests, about what the engine before held (533). In the minute of the long routes above, the
  refused 2,000 km one among them, it rose to 1,617 MiB (peak 1,747 of 3,072 with file cache) and then stayed flat for six minutes. The Delhi to Bengaluru route
  raised it the same way on 13 December (P13-T011 DECISIONS): route working memory that is kept for reuse, not the leak.
- The four images from before are still on the server, so a rollback does not depend on the registry, where they are deleted. Not rehearsed.
- Journeys: all 23 checks on Chromium passed. The full set of 32, with Firefox and the iPhone view in WebKit, passed on 25 December
  (`staging_main_checks.mjs` with `PLAYWRIGHT_BROWSERS_PATH=.tools/playwright-browsers`).

## Shipping it

**First publish the image:** the `valhalla` image must be built by `publish-images.yml` and its new digest pinned with every reference that follows it
(`pins.py --sync-references`). Until then the pin still names the unpatched image.

In the checkout that ships, before the ship: `python3 scripts/national/valhalla_serving.py write`, then `national_services.py prepare`. Never `push`
by hand: the deploy sends the file right before it restarts the services (COMMON-PITFALLS CP-164).
Until `write` is run, `prepare` refuses the old file, because its hash no longer matches the pin.

**It restarts** Valhalla, release, edge, spatial, routing, gateway and proxy: the serving file restarts the first two and what follows them
(`tests/deploy/test_service_inputs.py`), and the changed Go package is in the application image too. Directions stop while Valhalla starts.
The database, map tiles and search engine are not restarted. Read from code; `ship.py --plan` reads only `origin/main`.

## Server test: planned, not run, needs the user's yes

Not needed to find the cause. Use it once, after the fix ships, to show memory stays level. No script exists for it yet.

- **What:** 100,000 small `/locate` requests straight to Valhalla from inside the server, over two connections, at 50 a second: 34 minutes.
  First 5 minutes of the same requests to fill the caches, then 2 minutes idle at the end. About 41 minutes in all.
- **Effect on users:** directions share Valhalla's two threads, so they may be slower for those 41 minutes. If the fix does not work, expect a
  stall of a few seconds at the end. Search and map tiles do not use Valhalla.
- **Stop at once if:** Valhalla passes 2,304 MiB, any limit hit or restart, any failed request, a directions probe fails or takes over 3 s, or
  the server has under 4 GiB available.
- **What it decides:** whether closing still causes a burst. It is too short to judge slow growth: the fix's own 10-minute level (about 20 MiB at this
  rate) is larger than the 7.6 MiB an unfixed engine would keep. Slow growth needs the local check, then the next long run.

## Until it is shipped

- **No alert exists.** Maps runs no Prometheus or Alertmanager; the user deferred alerts on 3 December 2026 (Phase 11, H11b).
- **The deploy check does not warn.** `national_services_check.py` passes memory whenever the peak is at or under the limit, so it also passes at
  the limit. It runs only when someone runs it.
- **What does exist:** Docker restarts Valhalla if it is killed (`unless-stopped`). That interrupts directions.
- **No planned restart is needed at present traffic.** Read the memory after any long load run. If it is above 2,304 MiB (75% of the limit),
  restart Valhalla alone at a quiet time; that needs the user's yes.
