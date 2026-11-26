# nine-resilience — handoff checkpoint (26 November 2026)

**State:** preflight valid; **no original procedure closed**. Counts unchanged: 467/507 scoped, 128/168 delivery,
40 open. Nothing committed. `execution/CURRENT-BATCH.json` now points at this batch (`PLAN.json`).

Read first: `PREFLIGHT.md` (selection and exclusions), `docs/development/COMMON-PITFALLS.md` (CP-037, CP-046,
CP-048–CP-050), `docs/implementation-plan/02-ARCHITECTURE-AND-CONTRACTS.md` §"Writes commit…" and §"Disaster recovery…".

## Verified source findings (read in code this session)

1. **No outbox has a product consumer.** `access.Store.Dispatch` (`internal/access/mutation.go:115`) is called only
   from tests (`internal/identity/controls_integration_test.go:498`, `internal/roads/native_integration_test.go:403`).
   `platform.catalogue_outbox` and `platform.release_outbox` are inserted (`internal/catalogue/store.go:214`,
   `internal/releases/store.go:230`) and never consumed. `spatial.mutation_outbox` / `routing.mutation_outbox` are
   filled by the `permission_event_outbox` trigger (migrations 0007, 0016).
2. **Private overlays are read-time, not projected.** `areas.Repository.Overlay` (`internal/areas/overlay.go:24`)
   queries the current validated revision under the authority transaction. There is no overlay projection table.
3. **Architecture contract for the consumer** (02-ARCHITECTURE-AND-CONTRACTS.md:94): "An idempotent worker
   publishes invalidation/rebinding work. Failed event delivery retries with bounded backoff and a visible
   dead-letter state. Exactly-once delivery is not assumed. Read-your-write … comes from the committed row/revision."
4. **Edge routing mounts** (`internal/edge/routing.go`): saved routes, road sections/metadata, inspection. Route
   calculation and `matrix`/`isochrones`/`match`/`optimise`/`elevation` (`internal/routing/analysis.go:68`,
   `internal/routing/handler.go:22`) reach the edge only through `next` (public composition), with anonymous budgets.
5. **Owned stack** to reuse unchanged: `execution/maps-priority/p15-t005-derivatives/harness/stack.py` (project
   `maps-review-javacombined`, IdentityService `6079315`, ApiGateway `c2cbdb1`) and
   `next-java-combined-runtime/harness/runtime.py` (client, actors, SQL, grants). Projection sync tool to reuse at
   the end: `next-java-combined-runtime/harness/sync_projections.py` (copy with this batch's constants).

## Next steps, in dependency order

1. **Outbox worker (P08-T041, XC-T002).** New `cmd/maps-outbox` + `internal/outbox`: loop over `Dispatch` for
   spatial and routing schemas with bounded jittered backoff, an `attempts` ceiling → visible dead-letter state
   (needs a forward migration column/state; edit the owning migration in place per the no-migration rule), and an
   idempotent, **monotonic** sink: record `(resource_id, revision, epoch)` invalidation only if newer than the stored
   one, so a replayed older publication event cannot resurrect data (XC-T002). Structured telemetry per
   TELEMETRY.md. Unit + native PostGIS tests, mutation-proved red. Mount the worker in the owned stack.
2. **Java-scoped route admission (P09-T029, P14-T019).** Mount editor route calculation and the analysis operations
   behind `auth.Guard` in `HandlerWithRouting`, with separate anonymous and scoped budgets keyed by the canonical
   request (order/encoding-independent). Check whether ApiGateway routes need the same paths
   (`codex/maps-production-integration`; open/update the Java PR per branch workflow).
3. **G2 graph (P10-T043)** with `cmd/maps-graph` + `internal/graphupgrade` on the synthetic routing fixture.
4. **Replicas and drain (P15-T015, XC-T002 replica reads):** compose override with two `edge` and two `jobs`
   services behind Caddy; record readiness/drain deadlines from `cmd/maps-edge`.
5. **Runtime drills (P12-T030, P15-T021):** restart and `docker network disconnect`/`tc`-style delay injection in a
   new `harness/` here; record the per-hop deadline/retry/breaker policy from source before running.
6. **Recovery fence (P15-T012):** implement the closed-by-default recovery epoch from architecture §98, then the
   isolated restore drill.
7. Per target: write reports → recorder → `acceptance_batch.py --finish` last (CP-048); then sync STATE/CHECKPOINT/
   validation/REMAINING/PROGRESS; verified MapsService work goes to `main` per the user's 25 Nov instruction.

## User decision that would unlock more targets

P15-T031 and XC-T020 require an **adopted RPO/RTO**; none is recorded anywhere in `docs`, `phased-plan` or
`contracts`. Only the user can adopt one.

## Progress — 26 November 2026 (same session, continued)

- **Step 1 done (engineering):** outbox worker built and verified; see `DECISIONS.md`. P08-T041/XC-T002 runtime
  procedures on the owned stack are still to run.
- **Step 2 findings:** ApiGateway `MapsRoutes.java:103-108` sends every `/api/v1/routes/*` path to the `routing`
  service as public (anonymous). The edge has no route calculation. The analysis service
  (`internal/routing/analysis.go`) has per-operation network quotas (60/min) and one global slot per operation,
  with no actor-scoped budget. The owned stack's Caddy sends `/api/v1/routes/*` to `routing:8782`
  (`scripts/dev/prepare_stack.py:34`).

### Step 2 design (decided 26 Nov, implementing)

Defect found: `internal/routing/analysis.go:64` keys analysis quotas on the socket peer. Behind Caddy/ApiGateway every
client shares that peer, so "60/min per network" is a single global budget that one anonymous client can exhaust. An
existing unmounted package, `internal/mapadmission`, already implements network/anonymous/scoped budgets per
operation (route, matrix, trace, isochrone, optimise, elevation, export).

1. **ApiGateway** (`codex/maps-production-integration`):
   - `/api/v1/routes/*` now goes to `edge` instead of `routing`; it stays public, with cookies stripped.
   - New private POST routes `/api/v1/editor-routes/{calculate,directions,matrix,isochrones,match,optimise,elevation}`
     go to `edge`.
   - Each edge-bound request carries `X-Maps-Client`, an HMAC of the gateway's `clientKey`, so the edge can keep
     per-client budgets. Any inbound copy is stripped. The mTLS-only edge hop makes the header trustworthy.
2. **Go edge:**
   - Mount `mapadmission` with a trusted client key (`X-Maps-Client`).
   - Add a database-backed shared budget, reusing `platform.browser_identity_admission`' per-minute upsert from
     `PostgresRelayStore.AdmitActor`, so two replicas cannot double a budget.
   - Editor paths require a scoped principal.
   - Reverse-proxy both path families to the routing upstream, stripping credentials.
3. **Routing service:** delete the per-peer analysis minute quota, which is meaningless behind a proxy. Keep the
   one-slot concurrency gates and deadlines as engine backpressure.

### Stopped here (usage limit, 26 Nov)

Step 2 is partly done, uncommitted, and **not yet run natively**:
- `internal/mapadmission` is rewritten around a `Limiter` interface plus a trusted `Client` key, with
  `MemoryLimiter`. Editor family `/api/v1/editor-routes/*` requires a verified actor and shares the scoped budget.
  Bucket names hash both the client and the actor. Unit tests pass under `-race`.
- `PostgresRelayStore.AdmitHeavy` and the new `platform.heavy_operation_admission` table (migration 0032, edited in
  place; pruned at relay creation). `JavaAdapter.HeavyLimiter()`. A native race assertion was added to
  `java_store_native_test.go`, but **the native probe that runs it has not been run yet**.

Next:
- Run that native suite.
- Mount `mapadmission` plus a reverse proxy to the routing upstream in `cmd/maps-edge`/`internal/edge`.
- Delete the per-peer analysis quota (`internal/routing/analysis.go:60-65,204`) and update its tests.
- Make the ApiGateway changes (routes→edge, editor routes, `X-Maps-Client` HMAC) and open a PR.
- Then steps 3–7 above.

### Step 2 engineering complete (26 Nov, later)

Verified, but not yet run on the owned stack. Nothing is pushed or committed in MapsService.
- **Edge (`internal/edge/heavy.go`).**
  - `heavyRoutes` is an explicit literal table, so `TestEdgeRouteTablesCoverEveryMountedRoute` sees every mount.
  - An oversize *declared* length is refused before `Wrap`, the limiter and any authority lookup.
  - `BoundBody` stays inside, under `Wrap`'s upload deadlines. Editor routes are `GuardBody`.
  - Nested `Wrap` is now marked by `javaWrappedKey`, set only by a non-machine wrap. Request state could not be the
    marker: `peerRequest` seeds an empty one.
  - Tests: `internal/identity/edge_heavy_test.go` covers all 14 routes, credential stripping, pseudonym
    validation, per-client budgets and capability reads. The `heavyRouteOracle`/`heavyReadOracle` tables are in
    `edge_composition_test.go`. The limits were verified against `MapsGatewayFilter.java:113-117`.
- **Shared limiter.**
  - `PostgresRelayStore.AdmitHeavy`: native `scripts/testing/java_relay.py` is green
    (`evidence/integration/java-identity/postgres/20261126T063538.427319Z`).
  - The race test now returns on error. Before, an errored call counted as admitted.
- **Routing.**
  - The per-peer analysis quota is deleted (`internal/routing/analysis.go`). The native subtest is now
    `NoPeerQuotaBodyBudgetAndConstructorIsolation` and asserts that 61 calls from one peer reach validation.
  - `scripts/analyses/probe.py` passed (`evidence/P12/analysis-runs/20261126T063707.757635Z`).
- **ApiGateway**, local commit `fd96fe6` on `codex/maps-production-integration` in
  `MapsDependenciesClones.nosync/ApiGateway-body-overflow`, ahead of origin by 1. **Not pushed.** The workflow
  requires an owned-stack run of this commit first.
  - Routes and analyses now go to edge; there is an editor family; `X-Maps-Client` is an HMAC with a shared key.
  - `routingUri` is deleted. `clientKeySecret` is required.
  - `mvn -o test` on JDK 21: 152 passed, 0 failed.
- **Deploy.**
  - `deploy/compose.production.json`: the gateway loses `MAPS_ROUTING_URI` and its routing dependency, and gains
    `MAPS_GATEWAY_CLIENT_KEY_SECRET`. The edge gains `MAPS_ROUTING_UPSTREAM` and depends on routing.
  - `scripts/dev/local_identity_stack.py` generates the client key.
  - `tests/foundation/test_production_deploy.py` adds `test_route_operations_reach_routing_only_through_the_edge`.
  - Merge-order dependency: `test_the_gateway_supplies_every_setting_its_profile_requires` reads
    `Food Delivery.nosync/ApiGateway` (main `a452808`, which still declares `MAPS_ROUTING_URI`), so it fails
    locally until the gateway PR merges. CI skips it, because ApiGateway is not checked out there. Against the
    branch profile, the compose file matches exactly (no key missing or extra).
- **Mutations** (`harness/mutate.py`): all killed by assertions.
  - `logs/mutations-heavy.json`: four Go mutations.
  - `heavy-budget-unbounded`: the first attempt in `mutations-heavy.json` was a weak kill, because the SQL lost
    `$2` and errored. The rerun in `logs/mutations-heavy-budget.json` failed on the count assertion
    (`exceeded 40`).
  - `logs/mutations-gateway.json`: five gateway mutations, confirmed as test assertions, not compile errors.
- **Regression:** `go vet` (plain and integration-tagged) is clean, and `go test -race ./internal/... ./cmd/...`
  passes 81 packages.

Next (step 3 onward):
- Build a nine-resilience stack harness from `p15-t005-derivatives/harness/stack.py`:
  - Point the Java workspace's ApiGateway at `fd96fe6`.
  - Set `EXPECTED_HEADS`.
  - Use 2 edge replicas behind the gateway, plus `MAPS_ROUTING_UPSTREAM` and `MAPS_GATEWAY_CLIENT_KEY_SECRET`.
- Run P14-T019 and P09-T029 (shared budget across 2 edges, editor family), then restart and partition
  (P15-T015, P12-T030, P15-T021, XC-T002).
- Then push `fd96fe6` with a PR comment (PR parthu-reddy/ApiGateway#4 has that head), then steps 4–7.

## Steps 3–7 — 26 November 2026 (continued session)

Closed on the owned two-edge stack: P14-T019, P09-T029, P08-T041, P15-T015, P12-T030 (ledger 472 passed, 35
remaining). See [DECISIONS](DECISIONS.md#owned-stack-acceptance-run--26-november-2026) for the run, the four product
defects fixed (readiness of unconfigured dependencies, duplicate request ids, gateway 500 on a lost edge, spent actor
admission reported as 503) and every first failure.

Branch `codex/maps-nine-resilience` in `MapsDependenciesClones.nosync/MapsService-nine-resilience`; ApiGateway
`338ab26` (on `fd96fe6`) in `nine-resilience-java/ApiGateway`.

Next, in dependency order (all unfinished, none blocked):
1. XC-T002 — extend `harness/outbox.py`: publish a metadata note on a road section and an area, prime public route
   inspection, search and export, hold the worker back (stop both edges' dispatch by pausing delivery, or a planted
   `next_attempt_at` far ahead), withdraw while both replicas serve reads, then release the delayed publication event
   and assert no projection shows the withdrawn data and the audit rows are retained.
2. P15-T021 — write the per-hop policy (deadline, bounded jittered retry, breaker or fail-fast) for edge→PostGIS,
   edge→routing, edge→Identity and gateway→edge, implement it in the edge, then a Docker network partition/delay drill.
3. P10-T043 — build G2 from the routing fixture with changed controlled edges; drill the compatibility gate.
4. P15-T012 — recovery fence and isolated restore drill; P15-T031 stays open per the user.
Follow-up outside these targets: 55 earlier receipts already fail `audit_manifest` (multi-revision pins).

## Second evidence run — 27 November 2026 (batch complete)

All nine targets are closed. `final2-20261126T191332Z/` closed XC-T002, P15-T021, P15-T012 and P10-T043 (ledger 476
passed, 31 remaining). See [DECISIONS](DECISIONS.md#second-evidence-run--27-november-2026) for the defects fixed, the
first failures kept and the mutations. `harness/record2.py` wrote the receipts. Then, in the main checkout: the branch
was fast-forwarded, the receipts broken by later commits were rebound (`logs/rebind-2.json`..`rebind-4.json`, see DECISIONS), `make contracts-test` and
`make contracts-check` ran, and `acceptance_batch.py --finish` ran last (`finish-2.json`).

Still open outside this batch:
- P15-T031 and XC-T020 (RPO/RTO targets): the user said "Not now".
- 65 receipts with artifacts archived on `/Volumes/Parthu` cannot be audited until the drive is mounted. After it is
  mounted, rerun the audit, then rebind their digest-only mismatches. 14 of them also name `.tools/go-cache` entries
  that are no longer on this disk.
