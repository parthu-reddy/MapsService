# ADR 0003 — Application boundaries and technology proof

**Amendment — 27 October 2026:** use the existing Java IdentityService and ApiGateway as platform dependencies. Keep Go Maps orchestration/spatial/routing and TypeScript browser boundaries. No new Maps identity provider, account/token service or generic gateway is planned. The [integration plan](../implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md) controls this boundary; old provider experiments remain historical.

**Status:** architecture adopted; actual versions/compatibility pending P02.

Use Go for first-party APIs and TypeScript/React/MapLibre for the browser.
Start with edge/BFF, spatial and routing deployables, independent engines and
bounded build workers. Keep domain writes with their owners; use narrow shared
primitives rather than a common writable table layer. PostgreSQL/PostGIS holds
durable state; a disposable Redis-compatible cache accelerates reads. Public
tile delivery uses Martin and immutable archives produced by a real profile.
Private overlays use authenticated spatial delivery and current grants.

Valhalla, Terra Draw, Planetiler and Nominatim require P02 capability and version tests. The existing Java identity/gateway versions and their Go compatibility require the revised P05 integration checks. No floating production
image tag is accepted. Local arm64 and production amd64 compatibility must be
recorded when both are used. Exact source dates and tool/image digests belong
to each build and evidence record. No custom routing/GIS editor is commissioned
before an essential capability fails the named existing-engine experiment.

Python standard-library scripts currently implement contract, evidence and
source-engineering tools only. They do not replace the planned Go APIs.
No first-party server, database schema, browser UI or engine is claimed yet.
The doctor reports missing prerequisites; unknown memory and unavailable
engines cannot be inferred as working from architecture or CLI presence.

P03 will establish the reproducible application build, CI, internal-only
database/cache networking, environment/ports, local Compose and developer
lifecycle. Provider/orchestrator and paid production capacity remain later
measured/operator decisions. Do not run national-scale imports on this machine
before dataset rights and explicit resource budgets are established.
