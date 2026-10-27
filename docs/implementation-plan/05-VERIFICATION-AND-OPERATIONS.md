# 05 — Verification, performance and operations

**Identity/gateway reuse — 27 October 2026:** execute the [revised Java/Go acceptance](15-JAVA-IDENTITY-GATEWAY-REUSE.md) through existing ApiGateway/IdentityService. Reuse provider-owned tests and Maps domain suites; preserve combined principal, grants, MFA, revocation, spoofing/direct-access, browser-cookie and public-transport checks. OIDC callback/PKCE work is conditional on selecting OIDC, not mandatory for the default Java OTP/JWT adapter.

All thresholds below are **proposed planning targets, not measured results or service guarantees**. P00/P02 must resolve hardware, client geography, source size and rated workload before committing them as launch criteria.

## Workload contract

| Tier | Planning assumption | Use |
|---|---|---|
| Local fixture | 1–5 developers; tiny extract; synthetic data; no rated public capacity | Correctness and integration; cannot establish India throughput |
| Small pilot | 20 dynamic requests/s, 200 logical tile requests/s; 25 concurrent interactive sessions | Initial capacity experiment; representative India data still required |
| Medium candidate | 150 dynamic requests/s, 2,000 logical tile requests/s; 200 concurrent sessions | Optional launch-capacity target after pilot measurements and budget decision |
| Scale trigger | 1,000 dynamic requests/s, 20,000 logical tile requests/s | Capacity redesign/expansion trigger, not a first-release promise |

A session, an HTTP request, a logical tile request and a PMTiles byte-range request are different measurements. One logical tile can require several range requests, while cache hits can eliminate origin reads. Measure each separately.

Define dynamic mix provisionally as 30% postal, 25% route calculations, 20% search/geocoding/POI discovery, 15% area/metadata reads, 5% authenticated writes and 5% bounded spatial/advanced queries. Freeze the actual mixture and per-operation quotas before rating capacity. Use geographically diverse routes/tiles plus deliberate hotspots; do not replay one cached Bengaluru URL and call it national capacity.

For the brief's 500-rps smoke run, declare an explicit example mixture: 425 tiles, 50 postal reads, 20 routes and 5 writes per second. It validates that exact mixture only. Rated-load and soak tests still apply. Record payload distribution, coordinates/modes, cache-hit ratios and active-user authorisation scope.

## Proposed latency and availability targets

Application API targets below are measured at the same-region staging ingress, with representative admitted data, declared warmed dependencies and rated load. Client-inclusive results are reported separately by test geography. Cache/dependency round trips do not disappear from API measurements.

| Operation | Proposed acceptance | Original/source stretch expectation |
|---|---:|---|
| Immutable public tile hit at local/edge serving boundary | p95 ≤25 ms; p99 ≤75 ms | JSON target 10 ms; pursue at the declared cache boundary |
| Dynamic public MVT | p95 ≤100 ms; p99 ≤250 ms | JSON target 50 ms |
| Postal neighbour summary | p95 ≤120 ms; p99 ≤250 ms | JSON target 5 ms; useful internal warm-lookup stretch |
| Area/metadata read or ordinary write | p95 ≤200 ms; p99 ≤500 ms | No reliable complete numeric source assertion |
| Route <50 km, one result | p95 ≤300 ms; p99 ≤800 ms | JSON route target 100 ms; not universal |
| Long India route, one result | p95 ≤800 ms; p99 ≤2 s | Source image lacks full numeric operand |
| Route with bounded metadata enrichment | Route budget + p95 ≤100 ms incremental | Track engine time and enrichment separately |
| Two route alternatives | p95 ≤1.2 s | Depends on profile and graph coverage |
| 10×10 matrix | p95 ≤1 s | Separate quota/corpus; not counted as ordinary route |
| 25×25 matrix | p95 ≤3 s | Validate or reduce limit before exposure |
| Map usable viewport | p75 ≤3 s; p95 ≤5 s | Source's 100 ms neighbour UI goal retained only as warm-interaction stretch |
| Neighbour highlight after received results | p95 ≤100 ms render/update time | Network fetch reported separately |
| Core forward geocoding / reverse | p95 ≤400 / 250 ms | Relevance correctness takes priority; advanced autocomplete separately measured |
| Dynamic platform 5xx/timeouts | <0.5% at rated load | Source 0% 5xx smoke run remains a useful smoke condition |
| Sustained map interaction | p95 frame time ≤33 ms on agreed mobile profile; aim 16.7 ms on desktop | Source 60 FPS is a device/workload-specific aspiration |
| App/public basemap monthly availability objective | 99.95%, only with funded HA architecture | Not proved by a load test |
| Core dynamic APIs monthly availability objective | 99.9% | Define dependency failures and exclusions explicitly |
| User-state disaster recovery | RPO ≤15 min; RTO ≤4 h | Must be measured in real restore drills |

Do not silently replace original numbers with these proposals and call the original brief satisfied. P00 records the adopted performance contract and reasons. Capture cold-start/cache-miss distributions separately; establish their limits after P02 measurements instead of discarding them from published results.

Proposed browser lab profile: 10 Mbps down, 2 Mbps up, 80 ms RTT, 4× CPU slowdown in a documented browser build, plus at least one actual mid-tier Android device and desktop. Browser emulation is repeatable but does not replace real GPU/memory testing. Regional RTT makes a universal worldwide 5 ms API impossible as an unconditional promise.

## Payload and computational budgets

Initial proposed limits: 10 MB uncompressed area/import request, 25,000 canonical vertices, 100 polygon parts, 100 holes; metadata 64 KiB per record, 64 top-level fields, maximum nesting depth 8, bounded strings/arrays and template regex complexity. Enforce compressed and uncompressed limits. These numbers need real editor/pipeline measurements and may be revised through an explicit versioned contract.

Keep tiles typically ≤100 KiB compressed and flag dense tiles above 500 KiB for profile review; do not drop mandatory boundaries silently to meet this target. Neighbour summaries should normally fit ≤100 KiB without full geometries. Paginate/bound metadata enrichment rather than returning every historical record for every edge.

Set per-endpoint timeouts, cancellation propagation, connection-pool maxima, maximum in-flight geometry work and batch sizes. Matrix/trace/optimisation requests use separate quotas. Request cancellation must not leave unbounded engine/SQL work running.

## Geographic and data fixture suites

| Suite | Required cases | Passing invariant |
|---|---|---|
| DATA | Bad hash, mixed CRS, malformed JSON, duplicate ID, empty shape, wrong type, interrupted import, disk full, stale/new source | Active release unchanged on failure; original bytes preserved; state honest |
| COV | Inside/outside/on-boundary points, holes, islands, partial outside polygon, snapped point outside, inside endpoints/path outside, ferry/water policy | Admission uses declared canonical coverage; no silent clipping or unsupported geography |
| GEO-01 | Full shared edge | Exactly one unordered edge pair; positive metre length; symmetric query |
| GEO-02 | Corner-only contact | Corner result only; absent from default edge-neighbour set |
| GEO-03 | Positive gap, including microscopic gap and 3 m diagnostic | Not an exact neighbour; proximity only in diagnostic output |
| GEO-04 | Interior overlap, containment and identical polygons | Defect/containment classification; never a direct neighbour |
| GEO-05 | Hole-filling polygon sharing inner ring | Correct edge-neighbour relation and geodesic common length |
| GEO-06 | Multipart contact through one component | One entity-pair relation, no duplicated length from duplicate joins |
| GEO-07 | Tiny positive shared line and complex common boundary | Edge neighbour; no hidden business-length threshold; stable precision |
| GEO-08 | Island/no contacts and missing postal geometry | Complete empty differs from unavailable/incomplete |
| GEO-09 | Self pair, reversed pair and recomputation | No self-pairs/duplicates; idempotent deterministic graph |
| GEO-10 | Invalid bow-tie, collapsed ring, ring orientation and repair changes | Quarantine/reject/explicit repair review; no silent topology substitution |
| GEO-11 | Metric comparison at different Indian latitudes | Geodesic lengths/areas agree with independently calculated fixtures within documented numerical tolerance |
| TILE | Decoded layers, feature IDs, seams, buffer crossings, empty/dense tiles, encodings, range requests | Meaning correct, cache/encoding correct, matching style schema |
| FILTER | Public filters versus ACL filtering, equivalent query ordering, malformed parameters | Allowed presentation changes; no data leak or cache poisoning |
| HOST | Independent client/second origin, TileJSON/style/source-layer agreement, XYZ/TMS handling, glyph/sprite URLs, 200/206/304, CORS, proxy base path and machine credential rotation | Published hosting contract works without app-internal assumptions; protected resources stay protected |
| MAPCTRL | Pan/zoom/rotate/compass/scale, UI z0–22/overzoom, coordinate picking, location allowed/denied/timeout, safe view links | Controls work across supported browsers/mobile; no location tracking or private payloads in URLs by default |
| POI | Stable feature detail, missing fields, category/bbox/radius/result limits, cursor and source/release changes | Owned indexed records only; bounded coverage-correct results; no geocoder-as-exhaustive-inventory assumption |
| CATALOG | Inventory, source rights/health, layer/style preview, approve/publish/revert, rejected candidate and private source | Authorised audited lifecycle; invalid/private source never auto-published |
| EDITOR | Holes, multipart, undo, drag, style swap, import/export, touch and keyboard alternative | Canonical shape stable through save/reload; invalidity diagnosed |

Use exact synthetic coordinates with known topological answers, plus reviewed real-source fixtures. Independent expected values matter: a test that merely calls the production helper and repeats its answer cannot validate that helper. Do not require an `Index Scan` string when the planner legitimately chooses a bitmap or sequential plan for a small/high-selectivity fixture; assess representative plan/work/latency.

## Metadata, road and routing suites

| Suite | Required cases | Passing invariant |
|---|---|---|
| META-01 | Untemplated arbitrary fields, construction example, unrelated inspection/local-note examples | Any supported field set works without construction-specific required values |
| META-02 | Text/number/unit/bool/date/enum/URL/nested JSON and template evolution | Types/limits explicit; historical values not silently reinterpreted |
| META-03 | Whole road, section, point, interval, whole route, path segment and custom area | Record applies only to declared subject/revision/scope |
| META-04 | Private draft, published record, correction, withdrawal, effective dates and unsourced entry | Permissions/history/provenance states truthful; no deleted record in new cache responses |
| META-05 | HTML/script text, prototype-like keys, huge nested values, formula-looking export strings | Rendered as data; no code execution or unsafe export interpretation |
| ROAD-01 | Parallel roads, flyover, service road, divided carriageway, reverse direction | No geometric-crossing or nearest-road metadata transfer |
| ROAD-02 | Record on half an edge, overlapping section records, repeated edge traversal | Correct route intervals; records deduplicated without losing occurrences |
| ROAD-03 | Graph rebuild, road split/merge/deletion/realignment | Stable subject identity; changed associations reviewed; no stale bare edge-ID reuse |
| SAVED | Same endpoints/different alternatives, waypoints, reverse, mode change, recalculate, stale edit | Separate selected paths; annotations remain revision-bound or require review |
| ROUTE | One-way, restricted turn, grade separation, access/private road, truck dimension, disconnected rural road, island, ferry, mountain/border path | Must-pass legality/coverage failures zero for reviewed data; expected no-route distinct from engine failure |
| MATCH | Exact edge walk, noisy trace, parallel road ambiguity, discontinuity, route/trace graph mismatch | Continuity/confidence checked; no fabricated exact binding |
| ADV | Unreachable matrix cells, too many inputs, outside coverage, timeouts/cancel, repeated stops | Limits enforced; null unreachable values are not zero; optimisation limitations visible |
| POLICY | Known two-corridor graph, profile/vehicle controls, polygon exclusion, approved directed segment factors, expiry/withdrawal and graph changes | Advertised rules affect pathfinding before route selection; plain custom metadata does not; unsupported required rules remain open gates |

Use at least 200 reviewed route cases before India launch, stratified by road/access/geography; grow after failures and source changes. This is a minimum test design, not proof that all Indian roads are correct. For core location search build a reviewed ≥1,000-query corpus and target exact PIN/coordinate interpretation 100%, MRR@5 ≥0.85, top-five recall ≥0.95 and one-edit typo recall ≥0.80, reported per supported language/geography. General prefix autocomplete needs its own corpus and suitable implementation and remains a separate enhancement.

## Authorisation and security suite

Run anonymous, viewer, editor A, editor B, publisher, revoked user and expired-session identities across every resource/data path. Test direct IDs, enumeration, foreign ownership, shared/revoked resources, different tenant context, export, history, tile, search, graph rebinding and queued jobs.

Mandatory cases include forged `role` parameters, invalid JWT issuer/audience/key/expiry, cookie CSRF, CORS preflight/credentials, session fixation/logout, query injection, stored-XSS metadata, path traversal and decompression limits if archives are enabled, SSRF if URL imports are ever enabled, cache-key ambiguity, error leakage, brute-force/quota bypass and dependent-service direct access.

Initial metadata external URLs are stored/displayed safely, not fetched server-side. Attachments are a separate opt-in capability with object-level access, content/type limits and scanning, rather than an implicit arbitrary file-upload feature. Never place user attributes into public MVT or logs by default. Private record permissions apply to every derived representation.

## End-to-end acceptance journeys

1. Anonymous visitor loads a usable map with local styles/fonts, attribution and no third-party runtime tile calls.
2. Visitor switches streets/dark/terrain and toggles POIs/highways/state; selected features survive style change appropriately.
3. Visitor searches a known PIN, sees source/date and its actual polygon, then exact neighbours and shared lengths.
4. Corner/gap/overlap fixtures demonstrate the different relationship states.
5. Unknown code, known code without geometry and incomplete source are visibly different.
6. Approved editor signs in, draws a polygon with a hole, enters address/arbitrary metadata and saves/reloads it.
7. Another editor cannot retrieve that private area through any API/tile/search/export path.
8. Two simultaneous edits produce a safe stale-revision response, with draft data retained.
9. Editor selects a road interval and adds arbitrary fields; contractor information is one optional example.
10. Publisher publishes a permitted record; public map/route enrichment displays exactly that scope and no private fields.
11. User calculates routes across modes and alternatives; selected path, metrics and maneuvers agree.
12. Saved-route-specific annotation stays with its path; a different same-endpoint path does not inherit it.
13. Correction/withdrawal/revocation updates new responses without waiting a day-long TTL.
14. Candidate graph release remaps known road records, flags ambiguous ones and preserves old path history.
15. Bounded matrix/trace/isochrone requests expose limits and unavailable data honestly.
16. Keyboard/mobile user completes browse, selection and form flows; WebGL failure has useful recovery/text state.
17. Restart, cache loss and dependency failures preserve acknowledged writes and correct unavailable states.
18. Source update fails QA, serving release stays unchanged; valid release activates and rolls back successfully.
19. User searches an address/place, picks a result as route origin, reverse-geocodes a clicked point and discovers bounded nearby POIs.
20. An independent client renders published tiles/styles/glyphs/sprites from an authorised second origin; machine credential revocation and conditional/range requests behave correctly.
21. User exercises compass/scale/current location/coordinate pick and safe view links across browser/mobile and denied-location states.
22. Administrator previews a candidate layer/style, observes failed admission, publishes a valid candidate and reverts it without exposing private data.
23. Explicit approved routing control changes the known fixture's selected path as advertised; arbitrary descriptive metadata alone leaves routing unchanged.

Browser success assertions inspect API/domain data, decoded feature IDs and saved canonical geometry in addition to screenshots. Headless WebGL results do not certify real mobile frame performance. Repeated 200 responses do not certify geographic accuracy.

## Benchmark protocol

Run smoke, 30-minute rated load after declared warm-up, cold-cache scenarios, hotspot/skew, step-stress to saturation, recovery and an eight-hour soak. Include tile-only and dynamic-only isolation, mixed load, metadata-heavy routes and data-build interference controls. Heavy builders should normally be isolated from serving resources.

Record p50/p95/p99, maxima, throughput, timeout counts, 4xx/429/5xx separately, correctness sample failures, cache-hit rates, CPU, resident memory, GC where relevant, DB connection waits/locks, disk latency/space, network bytes and engine queue depth. Avoid coordinated omission by using an open arrival-rate workload where appropriate. Report unsent/dropped client iterations rather than excluding them.

Keep exact command/config, hardware/region, commit/digests, datasets, cache state, corpus seed, duration, concurrency and raw histogram files. Optimisation reruns must use the same correctness/security fixtures. High performance cannot be achieved by excluding slow errors or silently removing required features.

## Observability and service behaviour

Expose liveness separately from readiness. An engine process without a usable graph is live but not ready; a worker blocked on source access is not an empty successful release. Metrics include active release IDs, source age, last successful job, rejection counts, graph binding review backlog, publication latency, outbox lag, request/queue saturation and restore status.

Trace edge→domain→database/engine with correlation IDs. Do not use raw coordinates, user IDs, resource IDs or arbitrary metadata keys as metric labels. Redact tokens, addresses and location traces from normal logs. High-cardinality/sensitive diagnostics require explicit bounded retention/access policy.

Use deadlines, circuit breakers for repeated dependency failures, bounded retries with jitter and idempotent writes. Cache outage falls back only within database capacity; shed load rather than overwhelm it. Valhalla outage returns routing unavailable while independent map/postal functions may continue. Identity outage does not grant permissions or require disabling checks.

## Backup, recovery and release runbooks

| Runbook | Required rehearsal |
|---|---|
| User-state backup/PITR | Restore into isolated environment; check areas/metadata/grants/revisions and quantify acknowledged-write loss |
| Graph/archive corruption | Detect checksum failure, stop candidate activation, switch compatible prior artefacts/pool |
| Failed data import | Preserve active release, resume/retry staging job, inspect quarantine findings |
| Compromised account/key | Revoke session/grants, rotate keys, audit affected writes, preserve forensic evidence |
| Cache loss/stampede | Rate-limited repopulation, equivalent data, no cross-user leakage |
| Schema/application rollback | Demonstrate expand/contract compatibility; avoid data-destroying reverse migrations |
| Primary-node/region loss | Restore database, secrets/config, object manifests and identity; verify public and editor journeys |
| Metadata correction/withdrawal | Publish revision/tombstone, invalidate enrichment and overlays, preserve audit/history according to policy |
| DNS/TLS/proxy operation | Rehearse external base path/host, HTTPS redirects, certificate renewal/expiry alerts and recovery without mixed content |

Back up database user state with encrypted snapshots plus WAL/PITR suitable to the target RPO. Test identity-provider backup and secret/key recovery too. Immutable source/tiles/graph objects need checksum verification, version retention and replication/restore strategy, not the same write frequency as application rows. Keep the active and at least two validated prior release sets if storage budgets permit; freeze the exact retention in P13.

A restore is successful only after data integrity, permissions, route-metadata associations and critical journeys pass. A configured backup schedule is not restore evidence. Recovery infrastructure and off-site/region placement depend on the operator's approved residency/security constraints.

Include a restore point deliberately before an acknowledged revoke, client-key invalidation, publication withdrawal and control withdrawal inside the RPO loss window. A fresh recovery epoch keeps protected serving and restored mutable publication/control projections closed until current authority and independently durable security records are reconciled. Rebuild caches and derived access projections only after reconciliation. If the latest security history is unavailable, invalidate recovered credentials as applicable and require administrator resource reapproval before reopening; keep unresolved resources fenced. Restoring old grants and replaying the same rolled-back outbox is insufficient. Measure RTO through this security gate, not merely until PostgreSQL starts. Public immutable basemap availability is independent. Execute P15-T031 and XC-T020 with both sufficient and unavailable security history.

## Evidence format and release gate

Each evidence index includes `work_package_id`, requirement IDs, commit/digests, data/graph/metadata releases, environment/hardware, UTC start/end, exact test commands/actions, expected/actual results, raw artefact references/checksums, limitations and reviewer. Evidence may include failed results; it must not overwrite a failed run with a fabricated pass.

Completion states are distinct: code exists; local fixture checks passed; actual India data accepted; staging integration/performance/security/recovery passed; deployment approved; production canary validated. Optional phases remain excluded/pending without falsely making core incomplete, but every original core requirement needs an accepted pass or explicit scope amendment.

Each phase has a dedicated `plan.md`, `checklist.md` and `validation.md` under `phased-plan/`. Validation files initially contain procedures and expected outcomes, not invented results. Create that phase's `mistakes_and_improvements.md` only after implementation of the phase is complete, recording actual failures, causes, fixes and prevention. Before a later phase starts, read available lessons from completed predecessor phases. No speculative mistakes file is created during planning.
