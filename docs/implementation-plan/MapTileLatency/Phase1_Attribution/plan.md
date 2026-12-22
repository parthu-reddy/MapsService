# Phase 1: where tile time goes

**Goal.** Measure, for the slow seconds, how long a tile spends in each hop and how long each container waits for a CPU. No fix is chosen before this.

The offline half is done and is in the [README](../README.md). This phase puts it in a repeatable tool and adds the two measurements that no current
file holds.

## Design

1. **Analysis tool.** `scripts/performance/tile_latency.py`, exactly as given in [validation.md](validation.md). It reads one run's files and prints
   each minute's p95, the misses by host busy, CPU per MB of tiles, and the estimated effect of lowering CPU. It uses only the standard library.
2. **Time per hop.** One log record for each 10 s window, always on, from two places that already keep such windows:
   - `proxy/admission/admission.go`, class `tiles`: request count, p50, p95 and maximum from admission to the end of the answer.
   - `internal/publicmaps/admission.go`: the same for the whole handler, and separately for the read from Martin.

   Use fixed histogram buckets and atomic counters, so a request costs two clock reads. Time in the gateway and the links is the proxy's time minus
   the public service's. That is a difference between two distributions, not a per-request value, and must be reported as such.
   No tile address, client address or header value is logged. Document the fields in `docs/development/TELEMETRY.md`.
3. **CPU waiting.** The per-second sampler (`oracle_load.py`, `SAMPLER`) also reads `cpu.pressure` for each container and for the host. Its `total`
   is the time in which something was ready to run and had no CPU. First check, read-only, that the VM's kernel provides the file; this has not been
   checked. If it does not, record the run-queue length from `/proc/schedstat` instead.
4. **One warm run.** Deploy, run the 264 s calibration to warm the stack, then one full P14-T006 run. Ask the user before the deploy and the runs.

## Decision at the end

| Measured in the slow seconds | Next |
| --- | --- |
| Containers wait for CPU, in every hop | The README's cause is confirmed. Phases 2 and 3 as planned |
| One hop holds most of the added time without CPU waiting | Rewrite Phase 4 around that hop before any change |
| Martin's reads are slow | Look at disk and page cache first (CP-126) |

**Risk.** The new records cost some CPU themselves. The validation limits this to 0.02 cores per service.
