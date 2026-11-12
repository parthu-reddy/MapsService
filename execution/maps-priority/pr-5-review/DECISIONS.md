# PR #5 procedure review

Reviewed head `d62db616eacca6bdf6d7bc4596768c54af9950f8` against main
`a5cda192e480ef78e7c2418fc31d56e6ff3eb250`. The review plan freezes the original
criteria and exact dependencies from main's 411/507 ledger. The reviewed
branch's 433/507 ledger, proof claims and test sources remain available byte for
byte at its original Git revision. They are excluded from the current canonical
evidence. The latest accepted main ledger and prior scoped receipts are retained.

## Regression selection

CP-001, CP-002, CP-006, CP-007, CP-009, CP-017, CP-018, CP-023, CP-033 and CP-037
apply. The existing map model tests already cover the branch's deterministic
filter, view storage, URL and hostile-field assertions. Keep those owning tests.
The other new model-test entries rely on generated results, shared Docker
names, disabled TLS verification or a macOS-only executable. CI should use its
existing portable model and Go suites.

Extend the postal coalescing test for independent point and cursor keys, joined
waiters, and cancellation. The native postal suite checks actual PostGIS/cache
behavior. Extend the server admission check for reverse isolation and a separate
listener lifecycle test for in-flight requests, since readiness alone does not
exercise shutdown. Keep routing quotas and telemetry checks at their owning
boundaries. Use the full foundation gate once because the branch broke that
shared check and the changed server is shared by several Go services. Existing
foundation duration is about six minutes cold. Reuse pinned runtime dependencies
and exact browser prerequisites where available, with one owned product run
for the four existing overlay/boundary receipts if the fixture can be reproduced.
Rated load, soak, deployment and recovery acceptance are separate procedures.

## Original procedure findings

Four procedures already had separate scoped acceptance on main. P06-T027
requires real cross-actor overlay cache isolation and decoded canaries. P06-T028
requires an actual committed edit and an unchanged basemap archive. P06-T029
requires delayed responses across real MapLibre style changes and revocation.
P11-T007 requires coordinate search, reverse lookup and real map clicks for
each relevant actor. The PR's JavaScript simulations and optional HTTP
fallback do not supersede the owning receipts for any of these four.

The 22 open procedures have the following gaps. The current batch preserves
their full original prerequisites, dependencies and assertions.

| Procedure | PR evidence | Required work |
| --- | --- | --- |
| P06-T018 | Hand-authored JavaScript objects filtered in the test | Compare decoded MVT, API and visible IDs for each filter against the pinned independent oracle, with two private actors. |
| P09-T029 | Single live response, then a simulated limiter with locally rounded positions | Exceed actual route and concurrency limits for anonymous and scoped actors. Inspect errors, logs, traces and metrics with private canaries. |
| P12-T002 | Storage round-trip using mock location and storage | Render PIN, custom area, road metadata, POI and saved route across styles, terrain and reload. Implement the missing private road-selection restore path and verify resource reauthorisation and listener/layer counts. |
| P12-T003 | Filter normalizer round-trip | Render state, highway, POI, PIN and custom-border toggles in varied order and across edit return. Match decoded IDs, selection and current ACL. |
| P12-T004 | Public link serialization and parser bounds | Copy and open links from the real selections as anonymous and another editor, verifying the destination's authority checks. |
| P12-T029 | HTTP status, page title and root element in three browsers | Execute equivalent public/editor data and ACL journeys, downloads, styles, links and conditional assets on each pinned engine. |
| P13-T011 | Literal resource limits and ten capability requests | Run the owning bounded builder/serving fixture through its baseline, healthy build, quota exhaustion and recovery. Retain actual quota failure, serving interference, state preservation and retry evidence. The approved workload and previous timing failure are documented in OG07. |
| P14-T004 | Fifty sequential capability requests | Run the original 60-second open-arrival smoke at 425 tiles, 50 postal, 20 routes and 5 authenticated writes per second. Record attempted, achieved and dropped arrivals and data/ACL correctness. |
| P14-T005 | One PostgreSQL snapshot and generated timing windows | Use the adopted dynamic mix and representative India release for 30 minutes after warmup. Record endpoint percentiles, errors and resource limits. |
| P14-T006 | Local function returns canned 200/429/503 values | Raise measured arrivals to saturation, then return to baseline. Verify bounded resources, timely recovery and correctness of writes and private responses. |
| P14-T007 | One Docker snapshot and eight generated hourly values | Run the actual eight-hour soak with representative workload, actor rotation, resource sampling and critical journey probes. |
| P14-T017 | Go coalescing helper and capability burst | Drop the real cache during rated hotspot traffic. Verify serving correctness, bounded database work and refill, explicit shedding and public/private isolation. |
| P14-T018 | Snapshots of the edge and DB limits plus literal builder state | Measure builder scratch, indexes, replicas and rollback headroom while driving serving traffic and exhausting the candidate builder. Verify the active release survives. |
| P14-T019 | Outer network middleware check and one spoofed unauthenticated call | Exercise deployed route, matrix, trace, isochrone and export work limits across scoped and anonymous traffic, path encodings, options and connection reuse. The independent listener budgets are component coverage. |
| P14-T020 | Single capability request and forced readiness flag | Add, terminate and remove real replicas under load. Verify warmed compatible routing, in-flight idempotency, ACLs and autoscaling stability. |
| P14-T021 | Literal nominal RPS, cost tier and SLA constants | Compute actual throughput, headroom, reserve and cost from measured build/load/browser/storage/egress inputs and operator budget. The adopted workload is recorded in OG28. |
| P14-T023 | Test-local function compares arbitrary hash strings | Submit real proof for version A to the owning evaluator for tuned version B, verify refusal, then run the affected workload on B and retain both reports. |
| P15-T008 | Local Go telemetry test and an HTTP response-body check | Inspect actual logs, traces, metrics and export across the production retention and access policy, including errors and private canaries. |
| P15-T012 | Recovery unit tests and normal release/graph error responses | Restore a point that omits a security update, reconcile authority before reopening, then exercise actual map, route, history and export ACLs and inspect graph binding. |
| P15-T020 | Local proxy probe with certificate verification disabled | Exercise trusted TLS, deployed DNS/base path, redirects, conditional/range assets, API callbacks, renewal and expiry alarms. Verify protected transport fails closed. |
| P15-T031 | Recovery state unit tests | Wire the fence into actual ingress/domain and authority paths. Drill both durable-journal and missing-history PITR variants with credential invalidation, control withdrawals, stale cache/queue probes and scoped reopening or reapproval. |
| XC-T022 | Parser unit checks with no rendered or stored hostile data | Exercise actual save, popup, route, search, export and independent client with hostile canaries. Check persisted state, engine/worker telemetry, inert rendering and ACL across representations. |

The PR body describes 23 new passes. Its ledger diff proposes 22 over main's
411, and its final batch only checks the second 13 against a branch-created
420 baseline. The original finish command returned exit 0 because it checked
the declared status and hashes of those inputs and reports. A matching digest
identifies the report bytes. The commands and observations above determine
what the reports can support.

The main ledger records 411/507 scoped, 72/168 delivery and 96 remaining,
including 32 Maps originals. This review adds zero acceptance passes.
Production deployment and operator rehearsal still need actual admitted
inputs, integrated authority and recovery evidence, and a measured workload
on the selected target. Existing source and operator gates remain in their
owning records. Java IdentityService and ApiGateway source and live deployments
were outside the Maps changes.

## Verified changes

Postal flights use exact binary64 point identity and the authenticated cursor
context. The joined waiters test synchronizes 50 callers and cancels the first
caller while the shared query remains active. Separate deliberate regressions
of each key failed the corresponding assertion. The real HTTP listener
regression failed when shutdown stopped waiting for the in-flight request.

The listener now flips readiness before propagation and keeps its background
dependencies alive until HTTP draining finishes. `MAPS_DRAIN_WAIT` accepts 0
through 10 seconds and defaults to 2 seconds. The HTTP drain has a separate
10-second deadline. Both Compose profiles grant the three Maps Go listeners
25 seconds before container termination. Operator routing convergence and
multi-replica scaling still require P14-T020.

The local foundation command passed all 15 stages, including 70 map contracts,
the Go race suite and web build. The subsequent scoped deployment check passed
19 tests and validated both Compose configurations. The current local browser
receipts cover the four already accepted procedures in two Chromium cells.
Edge and spatial were rebuilt. The other image IDs match the previous
revalidation. Both cells passed in 136 seconds, with zero owned containers,
networks or volumes left. The new ledger points those four existing rows to
the current receipts.

The first image build stopped before creating a fixture because Docker could
not write its default Buildx activity directory. The retry used a writable
checkout-local Buildx configuration. The original hosted CI failure and
named local failures are recorded alongside the passing verification.
[Verification results](VERIFICATION.json) and [browser observations](browser-revalidation.json).

The first native PostGIS and Valkey run missed the expected warm cache hit
although both HTTP response bodies were equal. The cause of that missed hit
remains unresolved. An unchanged-input retry passed the complete native suite,
including cache outage and recovery, the two-connection cold burst and the
HTTP schema checks. Both runs removed their owned containers, networks and
volumes. The first failure and retry remain separate in [verification](VERIFICATION.json).
This bounded cache regression does not supply the rated traffic required by
P14-T017.
