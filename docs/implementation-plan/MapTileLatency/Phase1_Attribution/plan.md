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

## Result, 22 December 2026 (run `20261222T062317Z`)

**Decision: the first row of the table. Containers wait for a CPU in every hop when the host is full. Phases 2 and 3 go ahead as planned.**

Time per hop, from 77 windows of 10 s at 1x (`tile_hops.py RUN --waits`; mean of the windows' p95, ms):

| Windows | Proxy, whole | Public, whole | Martin read |
| --- | --- | --- | --- |
| Fastest quarter | 34.7 | 8.5 | 7.2 |
| Slowest quarter | 82.9 | 13.5 | 11.5 |

Milliseconds per second in which something waited for a CPU, by how busy the host was (the generator is the sum of ten shards):

| Host busy | Host | Generator | Gateway | Public | Proxy | Martin |
| --- | --- | --- | --- | --- | --- | --- |
| Under 70% | 294 | 232 | 80 | 66 | 63 | 32 |
| 70-80% | 500 | 549 | 165 | 128 | 110 | 56 |
| 80-90% | 648 | 813 | 241 | 175 | 143 | 78 |
| 90% and over | 791 | 1225 | 351 | 232 | 191 | 104 |

- **Martin and the public service are not the slow part.** About 43 of the 48 ms that slow windows add lie between the proxy's time and the public
  service's.
- **That gap is not only the gateway.** It holds the gateway, the links, and the proxy writing the answer to the generator, which itself waits most for
  a CPU. These records cannot separate them. It is a difference between distributions, not a per-request value.
- **Waiting rises with load in every hop.** This is an association; Phase 2 tests the cause by removing generator CPU.

**The run itself.** Every 1x minute met the target (p95 61-89 ms) and the recovered window was 79.0 ms, against 92-95 ms in the four runs before. Why is
not known: the gateway used 0.45 cores instead of 0.52, and every image was rebuilt for this deploy. One run does not show that it lasts. The
design target of 70 ms is not met, so Phase 2 is still needed.

It is **not** a run of record. `record.py --check` fails one gate, `latency_recovered_within_budget`: `area_update` had a recovered p95 of 117.8 ms
against 114.3 allowed relative to its own baseline of 83.4 (its fixed target is 200). P14-T006's recorded pass (`20261222T015537Z`) is unchanged.
The controller exits 2 on `soak_samples_complete` (130 samples, 131 wanted); the recorded pass has the same 130.
