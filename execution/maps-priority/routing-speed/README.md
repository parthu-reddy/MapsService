# National routing speed (prerequisite of P13-T011 and the P14 load targets)

User, 13 December 2026: "Yes, fix routing first", then "your goal is production ready application, do what's needed.
Always add proper tests as well, including E2E tests", and "don't test anything locally, always use oracle environment"
("mainly performance testing"). Unit and contract tests run locally; every timing measurement runs on the Oracle VM.

## Observed on Oracle staging (13 Dec 2026, staging idle, read-only probes)

| Measurement (on the VM) | Value |
|---|---|
| `POST …/graph/directions`, 1.7 km Bengaluru car route, 5 runs through Caddy on loopback | 1.24 s each |
| Same route, one tile `…/tiles/14/11740/7600.mvt` | 14 ms |
| `release` service `backend_seconds` for those routes | 1.23 s (its own work < 1 ms) |
| Valhalla `/route` directly, staging config (`max_cache_size` 64 MiB) | 97–106 ms |
| Valhalla `/route`, same image and graph, `max_cache_size` 1 GiB | 23 ms (RSS 204 MiB) |
| 1 GiB cache, `global_synchronized_cache`, 2 threads, 2 CPUs: short route / two parallel / Bengaluru–Chennai | 12–25 ms / 13–30 ms / 140–190 ms (RSS 257 MiB) |

Per directions request the Valhalla log shows four rounds of `status → canary /route → /route → status → canary /route
→ /trace_attributes`. Source reading (not yet confirmed by a log of attempts):

- `routinggraph.Lease.Check` runs before every engine operation: `Pool.verify` (country: `countryrouting.Graph.stable`,
  which `Lstat`s every pinned graph tile and directory), Valhalla `/status`, and a canary `/route`.
- `profileCallMedia` runs `Pool.verify` again after every engine response.
- `directionsConfigured` retries itself (a new `Check` each time) up to three times when the returned path uses ways
  the original-source policy denies (`countryBudget`), which fits four rounds for this route.
- The country pool admits one engine operation at a time (`gate` capacity 1, `MaxConnsPerHost` 1); route and trace
  operations return `ErrBusy` (429 `ROUTING_BUSY`) instead of waiting. Valhalla runs one thread on 1 CPU.

## Phases (dependency order)

1. [Phase1_ValhallaServing](Phase1_ValhallaServing/plan.md): serving cache and threads, one derivation shared by Go and Python.
2. [Phase2_RequestPath](Phase2_RequestPath/plan.md): one readiness check per request, bounded-staleness file verification,
   bounded engine concurrency with a short wait, retry telemetry.
3. [Phase3_OracleVerification](Phase3_OracleVerification/plan.md): ship, then a route-latency check on the VM and a
   staging E2E route journey; P13-T011 resumes after this phase passes.

Budgets come from the frozen P13-T011 policy (`evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json`):
routes p95 ≤ 300 ms, p99 ≤ 800 ms at 5 routes/s. They are not changed here.
