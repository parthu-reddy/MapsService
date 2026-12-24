# Valhalla's memory after the eight-hour soak (24 December 2026)

Read-only investigation: saved samples of both soaks, and the live container at 13:25 IST. No load, restart or setting changed.

**Valhalla has reached its 2,048 MiB limit on staging and now idles about 21 MiB below it.** It has not been killed or restarted.
The soak's pass stands: all of this but the slow growth happened after the measured window.

## Verified

- **Live state, 13:25 IST:** 2,027 MiB in use of 2,048, of which 1,997 MiB is the process's own memory. Peak use equals the limit. The
  kernel counted 214 limit hits, 0 kills, 0 restarts; 8 MiB is swapped out. The container started on 23 December at 23:00 IST.
- **Slow growth, only under load.** From hour 2 the level rose 5.4 to 6.0 MiB in every hour. While idle from 12:32 to 13:25 IST it
  grew 52 KB. At 5 routes a second that is about 340 bytes a route.
- **The first soak had it too.** Its usual upper level was flat at 1,236 MiB for three hours, then rose about 3 MiB an hour to 1,254. Swings of
  over 100 MiB hid it. Both soaks had the same allocator settings and route inputs.
- **One jump of 141 MiB after the load.** Between 12:28:00 and 12:29:00 IST it went from 1,856 to 1,997 MiB and stayed. The file cache
  fell from 111 to 18 MiB in the same minute, which fits the limit being reached then. Valhalla logged only health checks in that minute;
  its last soak route was at 12:26.
- **Where it is:** about 30 allocator regions of 64 MiB, nearly all resident; the main heap is 98 MiB.
- **Not the cause:** large pages (`AnonHugePages` is 0), restarts, or growth while idle.

## Correction to S26

S26 gives a peak of 1,858 MiB and about 40 more hours to the limit. Both cover the measured window only. The next samples, which S26 did
not look at, already showed 1,997 MiB, and the limit has been reached.

## Not known

- **What the slow growth is.** A steady amount kept per request fits a small leak in the engine or allocator fragmentation. The data cannot
  tell them apart. A short web search found no matching upstream report.
- **What caused the jump.** No request explains it.
- **Whether the next long route would be killed.** P13-T011 D8 saw long national routes take the engine to 1.58 GiB on a fresh start. Freed memory
  may be reused, so this is a risk, not a prediction. A kill would restart Valhalla and interrupt routing.

## Proposed, not done (each needs the user's yes)

1. **Raise Valhalla's limit from 2,048 to 3,072 MiB** (`mem_limit` in `deploy/compose.production.json`), shipped normally. The host kept
   over 18 GiB available in the soak. This gives room; it does not stop the growth. The deploy also recreates the container, which clears it.
2. **Find the cause with a bounded routing-only run** on staging, comparing the current settings with fewer allocator regions
   (`glibc.malloc.arena_max`). Check route latency too: P13-T011 D8 chose the present allocator settings to fix slow routes.
