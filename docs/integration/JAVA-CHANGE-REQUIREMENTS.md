# Java changes for Maps integration

> **Status 3 December 2026 (checked with `gh pr view`):** IdentityService PR #4 merged 23 November (`d2faa8b33`), ApiGateway PR #3 merged 23 November (`a452808f8`) and ApiGateway PR #4 merged 1 December (`268c666cf`). The "awaiting Java review" lines in the dated sections below describe the state on their dates. Release to labouffe is still open (Oracle Phase 10, H10a).

## The services pages reach Food Delivery's door — 1 January 2027

The page finds, books and writes to providers of Food Delivery's services marketplace. The gateway admits the 28 exact paths below
`/api/v1/marketplace/` and `/api/v1/chat/` that the edge relays; provider, company and internal paths stay closed.

- Code: `MapsRoutes` and `MapsGatewayFilter`, commit `fef9650` on `main`. `deploy/java-integration.json` pins it. Not live yet.
- A file of a chat gets 18 seconds; every other path keeps the ordinary time. Calls without a sign-in carry no cookie.
- New for the build: ApiGateway's tests read `api-gateway.yml` and `docker-compose.yml` of Deployment, and `openapi.json` of
  MarketplaceService and CommunicationService. All four commits are pinned together and `publish-images.yml` checks them out. With the
  older Deployment pin and without the two services 34 of 364 tests fail; with them all pass (tried on 1 January 2027).
- Order: Food Delivery's door must be open first. Then gateway, edge and page go out in one deploy. With the old gateway
  (404 `MAPS_ROUTE_UNAVAILABLE`) the page shows no "Services" chip, and a link to a provider says that it did not work.
- Until `maps/gateway` is published from this commit, `scripts/e2e/review_local_images.py` refuses a stand-in for it, because the
  commit changes more than `src/`.
- Tested: `MapsServicesRoutesTest`, `MapsGatewayConfigurationTest`, `MapsStandaloneProfileTest`.

## The places in view take the path of the national `pois` — 27 December 2026

The page now asks for the places in the part of the map on screen: `GET /api/v1/release/v1/sets/{set}/search/places?bbox=…&groups=…`.
The national `search/pois` is deleted, so the gateway closes its path in the same change.

- Code: `MapsRoutes`, commit `d3a80b7` on `codex/maps-production-integration`, [PR #15](https://github.com/parthu-reddy/ApiGateway/pull/15), merged 27 December (`9fb3753`) at the user's request.
  `deploy/java-integration.json` pins it. Live since 27 December, 22:04 IST, in the same deploy as the page: the older gateway refuses the new path.
  The policy stays `release-search`: anonymous `GET` and the ordinary budget of each client.
- Order: the gateway must admit `places` before or together with the page. With the old gateway the map keeps its own icons, and a category finds nothing.
- The regional service's `/api/v1/pois` is another route and is unchanged.
- Tested: `MapsGatewayConfigurationTest` (failed before the change), `MapsGatewayFilterTest`, `MapsStandaloneProfileTest`: 20, 37 and 17 pass.

## Directions on the release set get their own budget for each client — 26 December 2026

Automatic rerouting asks for routes without a press, so the gateway now counts directions on the release set by themselves.
The budget sits beside its general limit for each client.

- Budget: 120 a minute for each client, with 30 saved up for a burst, divided among the replicas. A client is one IPv4 address
  or one IPv6 /64, as everywhere in the gateway. It refills steadily, one every half second.
- Refusal: 429 `ADMISSION_EXCEEDED` with `Retry-After`, the seconds until the next request is due. It is given before the body
  is read and before any backend is asked, and does not count against the shared total. The page says that directions are busy, and
  automatic rerouting waits for as long as it is told.
- Why this size: a route takes the engine 58 ms (median) to 740 ms (p95), and the engine serves two at a time. One mobile address can be
  many phones: 30 of them, each asking every 15 s (the page's fastest), stay inside it. The adopted load profiles do too; the
  largest, P14-T004, sends 2 a second for each client (`tests/performance/p14-t004.test.mjs`).
- Why the gateway: it alone knows the client. The edge would add a hop and hold its request slots for as long as a route takes.
- Code: `MapsGatewayFilter`, `MapsGatewayProperties.publicClientDirectionsPerMinute`, `MAPS_GATEWAY_DIRECTIONS_CLIENT_RPM`
  (120 when unset), on `codex/maps-production-integration`. The Go services and their contracts are unchanged. The gateway and the
  page can be released in either order.
- Tested: `MapsGatewayFilterTest`, with five planted defects, each caught.

## Gateway upstream pool too small for the rated tile load — 15 December 2026

P14-T005's bounded 120 s run on Oracle staging (`20261215T013600Z`) gave 2,769 map 500s at the full rate. The gateway logged
3,134 `PoolAcquireTimeoutException` errors ("pending for more than the configured timeout of 500ms"), and Caddy logged
incomplete responses from `gateway:8080`.

- Cause, read in source: `application-maps.yml` at ApiGateway 9efd9ae set `pool.max-connections: 64` with
  `acquire-timeout: 500`. The limit applies per backend host, and every tile goes to the public backend. The load holds up
  to 384 tiles in flight: six shards of 64.
- Fix: [ApiGateway PR #10](https://github.com/parthu-reddy/ApiGateway/pull/10), commit `19826b6`. `max-connections` is now
  512 and the acquire timeout stays 500 ms. The 32-per-replica upload cap is unchanged.
- Tested: the new test `MapsStandaloneProfileTest.theRatedTileConcurrencyReachesThePublicBackendWithoutWaitingForAConnection`
  holds 384 tiles at once. It fails `{200=64, 500=320}` on 9efd9ae and passes on 19826b6 (13 of 13 in the class).
  `deploy/java-integration.json` pins `19826b6`.

## Gateway runtime image lags Ubuntu's security updates — 11 December 2026

MapsService's supply-chain-scan run 48808301185 (on pins `b3ba82ad6`) found CVE-2026-136270 (high: libc6, libc-bin and
locales 2.35-0ubuntu3.18, fixed in 3.19) and CVE-2026-119586 (libsqlite3-0 3.37.2-2ubuntu0.8, fixed in 0.10) on
maps/gateway. This blocks the Maps launch gate, P15-T002.

- Cause, read in source and the image: ApiGateway's `Dockerfile` runtime stage is `eclipse-temurin:21-jre-jammy` with no
  package update. The tag's current arm64 image (index `sha256:a1f29068…05e9c`) still ships those versions.
- Fix: [ApiGateway PR #9](https://github.com/parthu-reddy/ApiGateway/pull/9), commit `9efd9ae`. The runtime stage runs
  `apt-get -y --no-install-recommends upgrade` before the `spring` user is created. The same Dockerfile builds labouffe's
  image, so this goes through Java review rather than straight to main.
- Tested: a local linux/arm64 build has libc6 and locales 2.35-0ubuntu3.19 and libsqlite3-0 3.37.2-2ubuntu0.10. It runs as
  `spring` with OpenJDK 21.0.13.1. `deploy/java-integration.json` pins `9efd9ae`; publish-images builds and tests the real
  jar from it.

## Gateway refused 25 of the 28 glyph ranges — 6 December 2026

MapsService 1df02778 made the map bundle carry every glyph range its three pinned Noto fonts cover (28, up from 3). After
deploying it, `stack.py verify` failed `map:glyphs`. Staging answered 404 for 256-511, 8192-8447 and 23 other ranges, and the
404 body was the gateway's Spring error document, not maps-assets.

- Cause, read in source: `MapsRoutes.classify` at ApiGateway c36a4cae admitted only `0-255|2304-2559|3072-3327` on both glyph
  paths, a copy of the old bundle's list.
- Fix: [ApiGateway PR #8](https://github.com/parthu-reddy/ApiGateway/pull/8), commit `58baa1d6`. Both glyph paths admit any
  `<0|digits>-<digits>.pbf` label; maps-assets serves only the ranges in its bundle manifest and 404s the rest, so the set has
  one owner.
- Tests: the new `glyphRangesAreAdmittedByShapeAndMapsAssetsOwnsTheSet` failed on 256-511 with the old rule and passes with the
  fix. Full `mvn test`: 163/163 on JDK 26.0.1 with `../Deployment` at ec80be21 and FoodDeliveryParent main ebc6eb1. (The local
  Deployment clone, 469 commits behind, gave 4 unrelated `OrganisationGatewayRoutesTest` failures from pre-Boot-4 keys.)
- Merged into ApiGateway main as `9de88ef949f6f869b41a7f52677539711baab020` (merge commit) on 6 December 2026 under the user's
  instruction that Maps-only changes may go to main directly. `deploy/java-integration.json` pins it.

## Maps identity answers lost to a worker interrupt — 6 December 2026

`publish-images` run 47605655793 failed both attempts in `MapsIdentityTransportTest` with `HTTP/1.1 header parser received
no bytes` (line 297 at fc58d52 is the duplicate-`version` → 400 request). The same error had already failed runs 47352514309
(attempts 1–2, Boot 3, Tomcat 10.1.24) and 47521038783 (attempt 1, Tomcat 11.0.29). The runner image, JDK and Maven cache
were the same in passing and failing jobs.

- Cause, verified by an A/B stress probe and stacks captured at the interrupt. `MapsIdentityFilter`'s `onAllDataRead()` ran
  `if (done.get()) submitted.cancel(true)`. When the worker had itself claimed the answer, this interrupted it while it
  wrote the answer, and Tomcat dropped the connection with nothing sent. The server logged `stage=complete` and no
  `response_lost`. The deadline timer and `onTimeout`/`onError` had the same flaw. It affects production Maps calls, not
  only the test. Not identified: which JDK/Tomcat operation consumes the interrupt.
- Fix: [IdentityService PR #5](https://github.com/parthu-reddy/IdentityService/pull/5), commit
  `7451e9037d612997f3a27318ef5034b368200fe6` on `codex/maps-production-integration` (main fc58d52 plus one commit). Only a
  path that wins the answer (`Completion.abandon()`) may interrupt the worker.
- Tests: the new `aLateContainerEventNeverInterruptsTheWorkerWritingItsAnswer` failed on fc58d52 and passes on 7451e903.
  Stress probe (not committed): old code lost 1–6 of 2400 answers in each of 7 runs; the fix lost 0 of 7200.
  `mvn -Pci-tests clean package` gave 269/269 on JDK 21.0.12.1 linux/arm64 and on JDK 26.0.1 macOS.
- PR #5 was fast-forward merged into IdentityService main on 6 December 2026 (05:40 UTC); main is `7451e903` exactly.
  `deploy/java-integration.json` pins IdentityService `7451e903…`. Next: `publish-images` on the commit that carries the pin.

## Pins moved to the Spring Boot 4 mains — 5 December 2026

The supply-chain gate (run 47356931329) failed the gateway and identity images on libraries that Boot 3.3 / Cloud 2023.0
manage. Boot 3.5 could not clear them: the 6.2.x fix for CVE-2026-47890/47892 is Enterprise-only. The owner chose
Boot 4, and every Food Delivery service moved to Boot 4.2.0 / Cloud 2026.0.0 on main
(plan: `Food Delivery.nosync/RandomDocuments/SpringBoot4Upgrade_2026-12-05/`).

- `deploy/java-integration.json` now pins:
  - ApiGateway `c36a4caecc58c751250991dbe43bd803780afdbc`, a descendant of 8fce0d0b. Its build-and-push run 47504303754 passed.
  - IdentityService `fc58d52b7e80b3d189aeb4dce7d2c939beb23e1f`. Build-and-push run 47504303697 and publish-stubs run
    47505862595 passed.
  - Deployment `ec80be215bb7000ea5b281927bf2119f31d7d511`. Its `api-gateway.yml` uses Gateway 5's `spring.cloud.gateway.server.webflux.*` keys.
- `application-maps.yml` at the new gateway pin was already migrated to `spring.cloud.gateway.server.webflux`. Every `${MAPS_*}` it needs is
  still supplied by `compose.production.json`; `test_the_gateway_supplies_every_setting_its_profile_requires` passes against the pin.
- Boot 4 stops binding `management.tracing.enabled`. `compose.local-identity.json` now sets `MANAGEMENT_TRACING_EXPORT_ENABLED`.
  This was found by `RandomDocuments/SpringBoot4Upgrade_2026-12-05/tools/check_removed_props.py`, which compares keys with the Boot 4.2
  metadata's error-level deprecations. That run went red on this key and is green after the change.
- Not Maps-owned, reported to the owner: Deployment's `api-gateway.yml` and `identity-service.yml` still set
  `management.otlp.tracing.endpoint`. Boot 4 replaced it with `management.opentelemetry.tracing.export.otlp.endpoint`. The Maps identity
  disables trace export, so Maps is unaffected.
- Still to do: `foundation.yml` → `publish-images.yml` → `supply-chain.yml` on the commit that carries these pins.

## Current implementation and review workflow — 14 November 2026

Any implementing agent may make and verify necessary changes under the
[four-repository integration workflow](../implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md).
Record the exact assertion, current contract or gap, branch heads, linked PRs,
component and combined verification, and remaining dependencies here or in the
owning procedure checkpoint. Work on branch implementations and tests can
proceed while the Java agent reviews earlier changes. Default-branch merge
and production activation remain separate decisions.

## Shared heavy budget and lost-edge answers on the review branch — 26 November 2026

[ApiGateway PR #4](https://github.com/parthu-reddy/ApiGateway/pull/4) carries two more commits on
`codex/maps-production-integration`, awaiting Java review.

- `fd96fe6ae923ecfbeedf932f250bad27332c3876`: `/api/v1/routes/*` now targets the edge (public, credentials stripped).
  The new private `/api/v1/editor-routes/*` family keeps the session and CSRF proof. Every edge-bound request carries
  `X-Maps-Client`, the hex HMAC-SHA256 of the client bucket key under `MAPS_GATEWAY_CLIENT_KEY_SECRET`, and any inbound
  copy is removed. `MAPS_ROUTING_URI` and the routing backend are deleted. The edge reaches routing through
  `MAPS_ROUTING_UPSTREAM`. Gateway and edge deploy together.
- `338ab266fb422085fafda4318763b91c216e2bde`: an edge lost before the response is committed gets
  502 `UPSTREAM_UNAVAILABLE`. That covers a premature close, a reset, a refusal on every resolved address and a connect
  timeout. Before this change Spring answered 500, which the P15-T015 SIGKILL drill observed. After commit the error
  propagates and the connection aborts. Non-transport errors keep their existing handling.
- Observed, not changed: reactor-netty pools connections to the first resolved edge address, so a second replica
  carries traffic only after the first one refuses connections. It works as failover, not as load balancing.

The deploy configuration records the required gateway commit in `deploy/java-integration.json`; the deploy foundation test reads `application-maps.yml` at that commit.
Tested with IdentityService `60793156e9688972ea5815dd346cda313b8f36d0`, ApiGateway `338ab26` (153/153 `mvn -o test`)
and Deployment `b066ead809f7b0246b40f99654c56099142a5d13`, with clean trees, on the owned two-edge stack of the
[nine-resilience batch](../../execution/maps-priority/nine-resilience/).

## Streamed body overflow guard — 25 November 2026

[ApiGateway PR #4](https://github.com/parthu-reddy/ApiGateway/pull/4) at
`fc27ad5217b5beeb51817ec257f550120220e6f2` is a test-only change on
`codex/maps-production-integration`, awaiting Java review.

The PR 28 finding said `MapsGatewayFilter` forwards a chunked overflow as a terminated prefix. That finding was wrong.
On overflow, reactor-netty closes the upstream connection without the terminating chunk, and the Go edge's read fails.
The E2E's edge 400 was the edge refusing a missing `Idempotency-Key` from headers.

`MapsStandaloneProfileTest.streamedAreaOverflowNeverReachesTheEdgeAsATerminatedBody` now pins two things: the upstream
sees an aborted stream, and the client gets the gateway's 413. The test was seen red under a mutation that completes the
stream instead.

Tested with IdentityService `60793156`, Deployment `b066ead` and MapsService `1181502`. The corrected body-admission
E2E passed 34/34. No dependency order. Details are in the
[gateway overflow record](../../execution/maps-priority/gateway-overflow/DECISIONS.md).

## Edge renews the current decision after a request upload — 25 November 2026

No Java change is required. The edge now relies on two existing IdentityService contracts:

- `MapsIdentityProperties.decisionLifetime` stays at most 1 s.
- `/internal/maps/v1` validation of the same credential can be called twice within one request.

Previously, a valid create whose upload outlasted the 1 s decision got 401. That was the PR 28 "401 after a cancelled
write". Now, a Java-guarded body mutation takes one more validate call after its body has been read, and writes with that
decision. A Java change that lengthens `decisionLifetime`, or rate-limits repeated validation per session, would change
this behaviour.

Tested on the owned stack with IdentityService `60793156` and ApiGateway `28d3a6e`. Details are in the
[gateway overflow record](../../execution/maps-priority/gateway-overflow/DECISIONS.md#401-after-a-cancelled-area-write-root-caused-and-fixed-25-november-2026).

**Superseded later the same day.** The edge now renews an expired decision wherever Maps checks one (`access.Current`),
not once after the upload. Again, no Java change is required. The relied-on contracts are now:

- `decisionLifetime` ≤ 1 s;
- the same credential can be validated up to five times in one request (one initial decision and at most four renewals,
  each only after the previous decision expired);
- an unreachable `/internal/maps/v1` stays distinguishable from an inactive session, which the edge needs in order to
  answer 503 rather than 401.

Tested with IdentityService `60793156e9688972ea5815dd346cda313b8f36d0` and ApiGateway
`fc27ad5217b5beeb51817ec257f550120220e6f2`, with clean trees. Details are in the
[residual 401 record](../../execution/maps-priority/gateway-overflow/DECISIONS.md#residual-401s-renewal-at-every-currency-check-25-november-2026).

## Maps uploads bounded by progress, route budgets after the body — 25 November 2026

[ApiGateway PR #4](https://github.com/parthu-reddy/ApiGateway/pull/4) now also carries
`c7bc7f7082deca5a19162536564ada3af124a726` on `codex/maps-production-integration`, awaiting Java review.

- `MapsGatewayFilter` no longer ends an upload after a fixed 2 s. A body gets 408 `UPLOAD_TIMEOUT` after 2 s with no
  bytes, or when its average falls below 128 KiB/s once those 2 s have passed. The edge applies the same rule.
- Concurrent uploads are capped by `gateway.maps.concurrent-uploads` (default 32, divided across `maximum-replicas`).
  An upload over the cap gets 429.
- Every Maps route sets `response-timeout` to -1, because Spring Cloud Gateway counts the upload against that timeout.
  The route's former budget is now `maps.processing-timeout`. The filter starts it when the body ends and answers
  504 `UPSTREAM_TIMEOUT` when it runs out.
- The edge side needs no further Java change. Renewal now relies on the same credential being validated repeatedly in
  one request, at most once per 250 ms after its previous decision expired, with no fixed count. The earlier "at most
  five validations" statement above is superseded.

Tested with IdentityService `60793156e9688972ea5815dd346cda313b8f36d0` and ApiGateway `c7bc7f7`, with clean trees.
Details are in the [upload limits record](../../execution/maps-priority/gateway-overflow/DECISIONS.md#upload-and-processing-limits-progress-based-25-november-2026).

## P05 scoped worker verified on review branches — 17 November 2026

[ApiGateway PR #3](https://github.com/parthu-reddy/ApiGateway/pull/3) at
`a0078c5637969dceb4e6fdc84b01a210ba285e13` admits the scoped export worker
on one exact execution operation. The review edge revalidates the initiating
Java session and Maps export permission. The same owned synthetic composition
used the approved publisher from [IdentityService PR #4](https://github.com/parthu-reddy/IdentityService/pull/4)
at `c649c7e2a2c9e8eda3ee6af1b9d5b08212259239`.

The shared actor matrix and all nine original P05 procedures passed.
Production activation and the distinct queued-job lifecycle procedures
P05-T018/T019/T020 and XC-T021 retain their own acceptance requirements.
[Combined verification](../../execution/maps-priority/p05-completion/VERIFICATION.json)

## P10-T025 publication withdrawal implemented on review branches — 17 November 2026

[IdentityService PR #4](https://github.com/parthu-reddy/IdentityService/pull/4)
at `c649c7e` adds optional OTP plus a subject-bound password verifier and
a session-bound five-minute strength decision. [ApiGateway PR #3](https://github.com/parthu-reddy/ApiGateway/pull/3)
at `3b48e05` admits the exact road metadata publish/withdraw mutations and
the published-only native route inspection GET. The Maps edge explicitly
enables these routes in the tested synthetic routing profile and retains
origin, CSRF, role, resource epoch and revision checks. The shared libraries
and Food Delivery UI are unchanged for this contract.

The Java/Go fixture passed both P10-T025 variants, including public visibility
before withdrawal and omission on the first public replay. The independent
machine-execution contract for P05 and XC-T021 is still outstanding. Production
policy and deployment remain separate review work.
[Contract and proof](../../execution/maps-priority/p10-t025/WITHDRAWAL.md)

## PR #19 P05 fixture review — 16 November 2026

IdentityService `0a22ab27a711cd6df4b1fa7e1709ec7e67603829` returns
`mfa=false` for current Maps OTP sessions. ApiGateway
`9dfb3140952d08893da7100883bad6ed4e998861` reserves the machine prefix and
refuses it. The nine P05 browser journeys verify their ordinary-session,
revocation and outage assertions. The shared precondition remains open for
P05-T001/T003/T010/T012/T014/T015/T017/T021/T025. Supply the versioned Maps
publisher authentication-strength decision and the scoped machine credential
contract, with current owner/session authority at execution, then verify both
actors on the combined Java/Go fixture. The separate Keycloak delivery run
retains its Maps permission-engine scope.
[PR #19 decisions](../../execution/maps-priority/pr-19-review/DECISIONS.md)

## Owner-authorized resource sharing — 15 November 2026

ApiGateway `9dfb3140952d08893da7100883bad6ed4e998861` admits the exact
protected owner grant/revoke route for area, saved route and road metadata
under the root and `/maps-service/` integration aliases. Go retains Origin, CSRF,
current resource authorization, revision, idempotency and audit ownership.
Review the [ApiGateway integration PR](https://github.com/parthu-reddy/ApiGateway/pull/3).
IdentityService and the shared signing library use their existing contracts.

## Delegated export execution after PR #18

The composed stack still uses the explicit person execute command. The
legacy `jobs:execute` handler is deliberately unavailable in that profile
and the Gateway reserves the machine prefix without admitting it.
XC-T021 needs an explicitly scoped worker credential and a fresh check of
the originating person's Java authority. An implementation must recheck
the current export grant and resource epoch at commit, then run both
revocation timings through worker execution and creator ID/list/download.
Build and test any changed Java contracts from the integration branches.
The native P05-T016 authorization fixture is already complete in PR #18.

## PR #17 worker and publication review — 14 November 2026

`XC-T021` has a transactional job audit and a native worker regression in
Maps. The current Java-backed Maps route continues to require a fresh
person decision. ApiGateway `6715c0256c31fb6462c9d9dd43c36b96f4a14509`
and IdentityService `0a22ab27a711cd6df4b1fa7e1709ec7e67603829` supply
that existing local fixture contract. Adopt a scoped worker identity and a
fresh decision about the originating person's current authority before
mounting a delegated worker route. Retest both revocation timings and
result paths on the exact adopted branch builds. `P05-T016` also still
needs applicable publication authority in the original fixture scope.
Use the existing IdentityService and ApiGateway review PRs if code changes
are needed. [Procedure review](../../execution/maps-priority/pr-17-review/DECISIONS.md)

## Historical dependency clone move — 10 November 2026

At that checkpoint dependency repository clones moved to
`/Users/parthureddy/Documents/MapsDependenciesClones/`
(moved from `/private/tmp/maps-integration-review-20261105/`). All pending
local work there was committed and pushed to
`codex/maps-integration-review-fixes` (never main) on 2026-11-10 and every
repo was replaced by a verified fresh clone. See that folder's `README.md`
for the historical tips, interrupted IdentityService rename and verification
hashes. Current clones and worktrees belong under
`/Users/parthureddy/Documents/MapsDependenciesClones.nosync/`.

## P09-T029 editor routing admission — 13 November 2026

The Maps Gateway route inventory classifies ordinary calculate and directions
as public. The public filter removes cookies and Authorization before forwarding
to routing. The Go native directions handler has worker backpressure. The
opt-in Maps operation limiter has no product mount that can distinguish the
current editor and anonymous callers on this path.

When tackling this procedure, implement and verify a versioned route and
authority contract that keeps ordinary public directions available independently and lets the trusted Maps
adapter apply the documented editor budget to current verified authority.
Freeze the canonical operation and alias mapping, coarse ingress budget,
credential handling, deadline and unavailable behavior. Provide exact gateway
revision/configuration and live positive and denial probes. With that contract,
mount the existing Go limiter at the trusted boundary and verify valid native
directions, actual 429 and retry behavior, spoofed options and headers, and
request-correlated redaction. See [the backend review](../../execution/maps-priority/pr-10-review/DECISIONS.md)
and [Revision 5 quota identity](java-identity-gateway/05-PERMISSIONS-AND-MACHINE-CLIENTS.md#canonical-quota-identity-and-aliases).

## Restore authority handoff — 11 November 2026

The Maps-side fence is ready for trusted composition. P15-T031 still requires
the owning IdentityService/ApiGateway contract for current recovery authority,
session and scoped-key invalidation, and recovery epoch enforcement after
restore. Provide the exact producer and gateway revisions and observed
old/new-credential refusals, accepted fresh authority and missing-history
behavior for the affected scope. Maps retains its independent grant,
publication, control and projection checks and holds the scope closed until
the required proof or authorized reapproval is available.

## Current detailed implementation design — revision 5

Use the [full revised plan](java-identity-gateway/00-IMPLEMENTATION-PLAN.md).
Its architecture, delivery batches and supporting documents incorporate
the user-supplied shared practices and current CommonLibrary source.

The [Java-agent response](java-identity-gateway/09-JAVA-AGENT-RESPONSE.md)
includes all 34 assessment IDs, ten contract decisions and eight delivery
stages. Endpoint names, credential transport, internal peer authentication and
runtime choices become implementation contracts when the owners record agreement.

The [individual requirement index](java-identity-gateway/requirements/README.md)
now gives each of the 34 IDs its own Requirement and Implementation folder,
including flow diagrams, existing-code plans and the shared engineering/security
baseline.

## Historical observations and checkpoints

The sections below retain earlier source observations and delivery history.
Revision 5 controls the design, and the 14 November workflow controls
implementation and review authority. Exact pre-rewrite bytes are retained in the
[revision baseline](../../evidence/integration/java-plan-rewrite/20261104T041657.273387Z/before/docs/integration/JAVA-CHANGE-REQUIREMENTS.md.snapshot).

## Local integration checkpoint — 7 November 2026

The owner authorised isolated review clones for the Maps/Java integration.
The local Docker stack now exercises the actual Java session, dedicated Maps
Gateway, Go guard and domain transactions. Older 3-November entries below remain
historical; their statement that no combined local sign-in has run is superseded
for this verified synthetic scope. See [runtime entry](java-identity-runtime/README.md)
and the cross-repository NewServerAndLocalStack packet decisions T45–T60.

Current local proof covers private areas/resources/overlay, exact native route
save and notes, archive/restore, road-section notes, calculated/saved native road
metadata bindings, public synthetic postal exploration and current-approved
rendered saved-area relations, public discovery/reverse/POIs/canonical detail,
private content search, current-person export execution and synthetic terrain.
Bounded routing analyses now pass real local TLS and the existing native
inventory; the current rendered proof is linked in the packet. Named defect
runs and restored unit/native/browser checks retain their exact scopes. This
does not complete original acceptance, production source admission or a
deployed-server check.

The remaining Java authority gap is specific: current Maps LOGIN validation
returns ordinary OTP with mfa=false. Privileged Maps publication must retain its
MFA/Maps-authority requirements. Generic machine execution must obtain a supported
service authority and fresh decision for the originating user/session at execution.
The existing stored identity expiry alone is insufficient for delegated execution.
Person-driven export jobs now require a fresh current Java decision on explicit
execute, poll and download requests; this supplies no machine authority. No Food Delivery role,
admin-purpose OTP or Maps-local bearer issuer substitutes for those contracts.
Keep these routes closed until that work is implemented and verified.

Shared three-session slots remain intentional. Maps sign-in must require explicit
selection before replacing any session, including the same device. Local JVM/Redis
and regression proof for that rule is retained. Food Delivery source and shared
library scope must stay protected by both full Java suites after Java changes.
Current clean results: Gateway133, Identity277 with two opt-in skips and all11
generated contract cases; CommonLibrary b032e19. No current-server change, commit,
push, merge or deployment is authorised by this checkpoint.


## Boundary and renderer return checkpoint — 3 November 2026

The two further Maps targets are complete: one shared product BoundarySearch
consumer for the existing permission-aware area-at-point API, and real MapLibre
cleanup/style/pixel verification. Current scope passes84browsercells at
root/subpath and67distinctmodels. Browser API transport is explicitly mocked;
native point/ACL proof remains separate. No new Java wire contract or deployment
was selected. Current result and exact remaining combined assertions:
`evidence/acceptance/boundary-map-workflows/20261103T123840.865864Z/HANDOFF.md`.
Actual principal/session/ingress composition and complete originals remain
pending the user's readiness message. Do not repeat the contract request now or
promote mocked transport to identity authentication evidence.

## Maps preintegration return checkpoint — 3 November 2026

The user is completing identity/gateway and will report when it is ready.
Independent Maps private-projection cleanup/current-resource checks now have
48 passing rendered component cells at root/subpath across pinned desktop
Chromium/Firefox/WebKit. Those use the existing BrowserSession fixture schema,
mock transport and null maps. They do not freeze a new Java wire contract,
authenticate a real user or complete any combined original procedure.
Exact changes, scope and remaining integration assertions:
`evidence/acceptance/maps-preintegration/20261103T120349.931197Z/HANDOFF.md`.

On the user's readiness message, inspect the returned versioned authority/
principal/session/ingress contract and proof, then wire the actual Go/browser
composition and execute current/revoked/other-actor journeys and failure checks.
Reuse these Maps component results only at their exact source/artifact scope;
they cannot substitute for actual identity freshness, audience/header rejection,
session invalidation, private projection, map renderer or recovery evidence.
No IdentityService/ApiGateway/shared-signing source, configuration or service
was changed by this Maps delivery. No repeated contract question is due now.

The [2 November ownership decision](../implementation-plan/18-IDENTITY-ONLY-JAVA-BOUNDARY.md)
records the original Planetiler authorization. Its identity/gateway scheduling
and edit restrictions were superseded on 14 November.

Reuse the existing Food Delivery IdentityService, ApiGateway and IdentitySigning.
Do not create a Maps account system, token issuer, refresh/session authority or a
second generic gateway. Existing Food Delivery behavior must remain under its
own compatibility tests. A dedicated isolated Maps deployment/profile is the
proposed integration environment; no live Food Delivery instance is authorized.

| ID | Observed current source | Required Maps outcome for review | Status |
| --- | --- | --- | --- |
| JAVA-MAPS-01 | `IdentityService/.../service/AuthService.java`, `token(...)` emits subject, phone, roles, sessionId, entitlement version, issued/expiry dates; it does not emit Maps issuer/audience/key-ID claims. | Agree one versioned trusted contract. If Maps consumes JWTs, add/configure stable issuer, exact Maps audience and signing key ID, restrict the algorithm and define accepted key rotation/revocation. Tokens intended for another application must fail at the trusted boundary. An authenticated validation endpoint is an alternative to extending token claims. Go will not mint identity tokens. | Needed; unreviewed |
| JAVA-MAPS-02 | `ApiGateway/.../filter/GlobalJwtAuthFilter.java` accepts an incoming shared IdentitySigning header and has a query-token fallback. Its legacy HMAC payload is userId/roles/phone/sessionId/issuedAt. | Give Maps a separately scoped authenticated downstream contract; reject direct or spoofed backend identity, legacy/cross-application assertions and URL tokens on Maps routes. Strip all client identity headers before propagation. Bind short-lived assertions to the Maps audience and request context, with expiry/freshness, replay policy, allowed keys and rotation; alternatively validate through an authenticated endpoint. Preserve existing Food Delivery routes unless separately approved. | Needed; unreviewed |
| JAVA-MAPS-03 | The gateway currently checks Redis blacklist, entitlement version and persisted person sessions via `PersonSessionVerifier`; only positive revocations are cached. | Reuse those checks in the agreed Maps path. Define current account-disable handling, bounded dependency failure, token/session refresh, logout/revoke behavior and the exact maximum revocation interval. Identity/cache failure must deny private operations while the public map remains usable. Do not duplicate session state in Maps. | Verify/wire existing behavior; extensions only if missing |
| JAVA-MAPS-04 | Existing administrator sessions use the ADMIN OTP purpose; inspected JWT claims do not communicate a reviewed authentication-strength assertion. | Confirm which existing challenge satisfies the Maps publisher/operator MFA policy. If missing, extend the existing identity owner with a verifiable strength/step-up contract. Food Delivery ADMIN or an OTP purpose alone must not grant Maps publisher/editor/operator authority. Current Maps resource approvals remain authoritative in Go. | Policy and contract review needed |
| JAVA-MAPS-05 | Existing Java authentication uses `/api/v1/auth/*`; Maps has historical Go OIDC/BFF routes with the same namespace. | Adopt explicit Maps public/protected routes and browser-adapter ownership at root and `/maps-service/`. Reuse Java OTP/session/refresh/logout behind server-held credentials, Secure/HttpOnly cookies and existing Maps CSRF/origin controls. Resolve route collisions before mounting. Preserve asset CORS/MIME/cache/range/conditional semantics, request limits, timeouts and safe correlation. | Route/configuration review needed |
| JAVA-MAPS-06 | Each codebase has identity/session/gateway tests; no combined Java+Go Maps result is established. | Execute isolated combined tests for audience/key/header spoofing, expiry/rotation/replay, current sessions/accounts, grant revocation, cache isolation, outage/restart and both browser hosting paths. Retain first failures and distinguish prerequisite reuse from actual combined execution. | Pending after approved changes and independent Maps completion |

## Proposed contract decisions for the user's review

1. Choose scoped JWT verification with explicit issuer/audience/key IDs, or an
   authenticated validation/assertion endpoint using existing Java authority.
2. Confirm dedicated isolated Maps instances of the existing Java services and
   their public/private origins, route prefixes and authenticated Go transport.
3. Confirm session/revocation freshness and the privileged authentication policy.
   Keys, tokens, passwords and DSNs must remain outside this document.

The Maps agent can prepare Go/TypeScript adapters, exact source/build inventories
and isolated test fixtures after the contract is agreed. These do not authorize
identity/gateway Java edits or production deployment. Source/India, operator/deployment, the full
private version matrix and production acceptance remain open.

Inspected source roots:

- `/Users/parthureddy/Documents/Food Delivery.nosync/IdentityService`
- `/Users/parthureddy/Documents/Food Delivery.nosync/ApiGateway`
- `/Users/parthureddy/Documents/Food Delivery.nosync/IdentitySigning`

The owning plan is `docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md`.
The user's latest instruction controls: report proposed Java changes here and
let the user check them; do not implement them in Java.

## Ownership and delivery instruction — 30 October 2026

The user assigned Java identity/gateway implementation to **another agent**.
Under the 2 November clarification, this restriction applies to IdentityService,
ApiGateway and their shared authentication/signing source/configuration/libraries
and running services. Unrelated Java map-building code and tests are authorised
for this Maps agent. This file remains the identity/gateway implementation handoff.
Read-only identity inspection and requirements maintenance are permitted. This
does not activate shared Food Delivery accounts, production services or deployment.

The implementing agent must follow each repository's instructions, inspect current
source and existing test bodies, and preserve default Food Delivery behavior.
The earlier inspected files are evidence of observed gaps, not permission to
replace working identity/session/entitlement code.

## 1. Components to reuse and authority boundary

| Component | Required ownership |
| --- | --- |
| Existing IdentityService | User UUIDs, OTP/challenges, sign-in, token signing, refresh, person sessions, logout/revocation and account status |
| Existing ApiGateway | External routing, trusted client identity checks, sanitising identity headers and authenticated downstream transport |
| Existing IdentitySigning / applicable CommonLibrary | Shared cryptographic/session contracts within their existing owners; no copied fork |
| Go Maps APIs | Current editor/publisher approval, per-resource grants, tenant/actor isolation, operation limits and transactional mutation audit |
| TypeScript Maps browser | Maps entry/session status, opaque-cookie requests, CSRF, clean return URLs and private-state clearing |

Do not create a second account database, OTP delivery implementation, identity
issuer, session/revocation registry or general gateway. A Food Delivery role,
including ADMIN, and phone/email equality cannot confer a Maps grant. The stable
principal is an agreed authority namespace plus immutable user UUID. Document
how existing Maps grants map to that principal; never infer a migration by name.

## 2. JAVA-MAPS-01 — freeze one identity verification contract

Deliver a versioned, documented Java-to-Go contract. Two acceptable approaches
are scoped signed credentials or an authenticated current-session validation
endpoint backed by the existing Java authority. The endpoint approach is the
current recommendation; its exact wire schema is **proposed until agreed**.
Do not implement both paths unnecessarily or silently choose a third issuer.

Required invariants for either approach:

- Bind the exact Maps application audience, authority/issuer namespace, stable
  user UUID, person-session identity, issuance/expiry and verification key or
  authenticated service identity. Reject unscoped/cross-application credentials.
- Verify an explicit algorithm allowlist, signature, issuer, audience, key ID,
  expiry and allowed clock skew. Unknown/revoked/retired keys fail closed. Do
  not choose an algorithm from untrusted input or accept unsigned credentials.
- Define the configured key set, overlap window and revocation behavior. A
  missing or corrupt key configuration denies private operations without
  disabling independent public maps. Pin test clock boundaries at before,
  equality and after expiry/rotation; retain exact expected semantics.
- The inspected AuthService token builder currently uses RS256 and emits
  subject, phone, roles, sessionId, entitlement version and times, but lacks the
  agreed Maps issuer/audience/key-ID claims. Add a narrowly scoped profile or
  another reviewed existing-authority validation mechanism. Preserve the
  default token contract with compatibility tests.
- Phone, arbitrary role strings and entitlement details should not be forwarded
  to Maps unless the agreed contract actually requires them. They are not Maps
  resource-authorisation claims.

Required return artifact: contract version, JSON schema/OpenAPI, verified claim
semantics, key/authority configuration schema, time rules, issuer/audience examples
without credentials, errors and compatibility/migration notes.

## 3. JAVA-MAPS-02 — current validation and downstream trust

For the recommended validation endpoint, propose and freeze a bounded internal
POST endpoint (suggested namespace `/internal/maps/v1/session/validate`). It must
be inaccessible to external clients and authenticated as the actual Go adapter,
for example by mutual TLS with separately scoped service certificates. A
literal header, loopback address or network location alone is not authentication.
The token remains server-held and must never appear in a URL.

Proposed request fields are `version`, a one-operation random `nonce`, and
`audience`; the server-held credential is carried in the agreed protected
transport header. Proposed success fields are `version`, the echoed `nonce`,
`active`, `authority`, `audience`, `subject`, `session_id`, `issued_at`,
`expires_at`, `checked_at`, and explicit authentication-strength information.
These names are a handoff proposal, not an already implemented API. The final
contract must reject missing, duplicate, unknown and mistyped security fields,
limit request/response sizes, and refuse redirects. Do not include roles or
phone in the default result.

A Java success must represent the current token, current person session, current
account status and required entitlement/revocation checks. Return typed inactive
versus dependency-unavailable failures without leaking whether an arbitrary
external account exists. Go must verify the configured server identity, nonce,
authority/audience, response schema and time context. It must not accept a
browser-provided validation response or persist a reusable positive response.
The proposed Java-call deadline is two seconds, further bounded by the existing
Maps operation deadline; confirm the bound with actual measured tests.

For a signed downstream assertion alternative, provide the equivalent issuer,
audience, method/path context, expiry/freshness, nonce/replay and key-rotation
rules, including distributed replay storage/ownership. The existing legacy
`userId|roles|phone|sessionId|issuedAt` HMAC is insufficient for the Maps path.
Do not silently reuse its service-to-service bypass for Maps requests.

Gateway requirements:

- Strip all externally supplied identity/principal/signature/session/fingerprint
  headers before deciding public or protected routing; list the final reserved
  headers and duplicate/case handling in the contract.
- Reject credential-bearing query strings on Maps routes. The gateway's existing
  query-token fallback and legacy internal-signature shortcut must not establish
  Maps authority. Keep legacy behavior for other apps unless separately owned.
- Reject direct or spoofed access to Go protected listeners, including clients
  with a copied identity header. Authenticate the gateway-to-Go transport and
  keep protected backend listeners internal.
- Define the authoritative place for client IP/correlation forwarding and strip
  untrusted forwarded values. Do not let public user input choose an upstream,
  issuer, tenant, validation endpoint, key set or callback.

## 4. JAVA-MAPS-03 — reuse actual session/account lifecycle

Reuse existing SessionRegistry and PersonSessionVerifier behavior and existing
Redis blacklist/entitlement checks. Inspect their current tests before extending
them. Document what happens for deleted/expired/revoked sessions, disabled or
suspended accounts, stale entitlement versions, logout, refresh, restart and
unavailable Redis/database/identity dependencies.

No negative revocation cache or stale positive account response may open private
access after a current denial. If any positive-session cache is retained, freeze
and justify its exact maximum staleness and test the revocation boundary through
Go; do not claim immediate revocation from token expiry alone. The recommended
Maps path performs a current validation for each protected operation.

The same person-session identifier must bind login, refresh, logout and protected
requests. Refresh may not extend the existing absolute session lifetime, revive
a revoked/disabled session, transfer to another actor or self-grant Maps access.
Preserve existing transactional session limits and replay protections.

Maps currently clears private state in a visible responsive tab within eight
seconds (five-second poll plus three-second request deadline); hidden/offline
hooks clear immediately. The Java contract must support that bound. Suspended
browsers and bytes already delivered have explicit limitations. An identity
outage must deny private operations while public maps remain independently
available. Do not reconnect a public map to the identity dependency implicitly.

## 5. JAVA-MAPS-04 — privileged authentication strength

Inspect the existing identity challenge capabilities. Return an explicit,
verifiable authentication-strength/step-up result with semantics and freshness;
ADMIN purpose or an administrator role alone is not proof of MFA. Ordinary
editor tests may proceed with current Maps grants while publisher/operator
activation stays denied until its required challenge exists and passes.

If an additional challenge is required, implement it in the existing identity
owner. Deliver tests for absent/stale/insufficient step-up, actor/session swap,
challenge replay and current-grant revocation. Go continues to decide Maps
publisher/operator permission separately. Do not mark all P05 complete from the
ordinary two-editor integration.

## 6. JAVA-MAPS-05 — routing and browser adapter contract

Freeze an exact route matrix before mounting. The suggested distinct Maps
browser-session namespace is `/api/v1/maps-session/` beneath the public base
path, while the existing Java identity API remains `/api/v1/auth/*` on its
internal route. Maps currently has historical Go auth routes in that latter
namespace, so the collision must be explicitly resolved. The final agreed
namespace must be returned to the Maps agent; do not silently move its API.

Cover site root and `/maps-service/`, exact trailing-slash/canonical-path rules,
public assets, map APIs, protected APIs, browser session API and internal identity
operations. Define gateway route priority and encoded/duplicate path handling.
An unknown path or verb cannot fall through to a less protected route.

Browser requirements:

- Reuse Java OTP/login/refresh/logout through the server-side Maps adapter. The
  browser receives an opaque session cookie, not a durable JWT or refresh token.
  Define Secure, HttpOnly, SameSite, path, host and lifetime/rotation behavior.
- Keep all identity credentials server-side. No token in view links, redirects,
  Referer, localStorage, sessionStorage, browser error text or ordinary telemetry.
- Reuse existing exact-origin and CSRF checks. Define every state-changing verb,
  accepted origin, CSRF header and session binding; test absence, mismatch,
  hostile origin and another session's token. No credentialed wildcard CORS.
- Return locations are fixed/allowlisted local paths. Reject external or encoded
  redirect targets and preserve the selected public hosting base path.
- Logout/account swap/revocation clears private requests, selected overlays,
  private cached results and drafts according to the existing recovery contract.
  Late responses cannot restore old-actor content. Do not promise recovery of
  memory-only drafts across a full reload.
- Preserve independent public transport: omitted credentials, CORS, MIME,
  compression, ranges, conditional requests, immutable resource identity, release
  pins, safe correlation, wire limits and operation deadlines.

## 7. JAVA-MAPS-06 — required evidence and regression matrix

Map new assertions to existing Java test bodies and extend them where possible.
Keep distinct faults and isolation boundaries independent. Retain first failed
runs, numbered retries, exact source/build/toolchain/configuration hashes and
safe command receipts. A unit mock is not combined Java/Go/browser acceptance.

| Test boundary | Required actual observations |
| --- | --- |
| Identity contract | Correct credential accepted; wrong/missing issuer, audience, key ID, algorithm, signature, subject/session and time rejected |
| Gateway trust | Spoofed/duplicate identity headers, legacy signature, URL token, direct backend and cross-app credential refused; no unauthorised domain effects |
| Java lifecycle | Real current sessions and account state; refresh/logout/revoke/disable/stale entitlement; Redis/database outage; restart and key rotation |
| Go resource grants | Anonymous, editor A, editor B and explicit grantee matrices; role claims cannot self-grant; current denial survives retry/replay |
| Browser root/subpath | Real Java sign-in, opaque cookie, CSRF/return paths, logout, swap, expired/revoked session, outage and late-response/private-state fences |
| Public independence | Map/asset/PIN/public search/routing behavior remains usable during identity failure within its declared provider dependencies |
| Privacy and controls | Actual logs/traces/metrics/errors omit tokens, phone, coordinates and private metadata; payload/rate/concurrency boundaries remain effective |
| Food Delivery compatibility | Existing default auth/session/entitlement/header/gateway routes keep their declared behavior; no live shared service modified for a test |

Use separately owned isolated instances of the existing Java services, ephemeral
test keys/certificates, disposable accounts and bounded Redis/database namespaces.
Before heavy runs, record fixture resource budget, available host resources,
selected tests and expected runtime. Stop owned services on success, failure and
normal cancellation. Preserve evidence and failed outputs; remove only verified
successful disposable scratch. No global Docker prune or unrelated service stop.

## 8. Original procedure dependencies and Maps-side work

| Original ID | Java dependency supplied by other agent | Remaining Maps-side acceptance |
| --- | --- | --- |
| P06-T017 | Real protected-actor/session connection | Terrain admission/display/attribution and independent client variants; source gate separate |
| P06-T018 | Two actual actors and current grant identity | State/PIN/custom/POI/highway filtering versus decoded allowed IDs; no ACL bypass |
| P06-T033 | Current actor/session isolation | Dense protected viewport queue/cancel/memory/frame measurements and declared browser budgets |
| P09-T029 | Verified editor ingress with current session | Editor/anonymous routing quotas and actual safe log/trace/metric assertions |
| P11-T007 | Allowed actor identity on custom boundaries | Postal/custom search/reverse/click ambiguity without arbitrary first-row certainty |
| P12-T002 | Current identity/grants on all private types | PIN/area/road metadata/POI/saved-route identity through style/reload; terrain gate separate |
| P12-T003 | Authorised edit/read boundary | Decoded state/highway/POI/PIN/custom filters through edit mode and return |
| P12-T004 | Anonymous/other-editor destination identity | Links from every selection exclude private data and destination re-authorises |

P11-T001/T004 require actual source/index admission, and P11-T010 requires the
independent English corpus. Java changes do not satisfy those requirements.
The 78 Maps, 61 Java/combined and three parked-language obligations in the wider
remaining projection are acceptance counts, not an estimate of Java coding tasks.

## 9. Required return package for the Maps agent

1. Final chosen versioned contract and route matrix, with machine-readable
   schemas/OpenAPI, typed example envelopes, bounded errors and exact time rules.
2. Java repository commit/diff and changed-file inventory, source/build hashes,
   Java/Maven/library/runtime versions, and default/Maps-profile compatibility.
3. Configuration schemas/examples with environment-variable names and key/cert
   file roles only; no credentials, cookies, real tokens, OTPs or DSN values.
4. Reusable commands for isolated startup, readiness, controlled faults and
   teardown; ownership labels, host/resource bounds and non-secret endpoint roles.
5. First failures and passing Java evidence, exact assertion mapping and known
   limits; distinguish Java-only tests from actual combined Java/Go/browser runs.
6. Scope of supported editor and privileged authentication, current-session/
   account semantics, revocation maximum and unresolved choices.
7. Explicit outstanding requirements. A green CI summary does not declare the
   original eight procedures, all P05, source admission or production complete.

Until this package exists, this Maps agent continues independent Go/TypeScript
and source engineering. It must not implement a substitute Java authority or
mark the combined procedures passed.

For P03-T008, include the supported way for the Go edge to observe current
identity authority readiness on the private network. Specify authenticated
transport, exact success and failure semantics, which backing dependencies the
signal covers, and the expected deadline. Provide isolated identity outage and
recovery proof with a valid protected request before, during and after the
outage. A validation call with an invalid credential only observes a rejection.
For P03-T010, the ingress and credential return/redirect contract needs the
selected public origin and base path, supported return targets, proxy-header
trust rules and hostile forwarded-header controls through the actual route.

## Next-nine acceptance return requirements — 1 November 2026

The current Maps batch is `maps-next-nine-20261101T073038.306428Z`.
The independent local search, body-admission, cache/current-grant and outbox
fixtures are not combined Java acceptance. Four original procedures still need
this handoff's actual returned trust/composition evidence:

| Original | Required return and subsequent Maps work |
| --- | --- |
| P14-T019 | Versioned verified scoped-client identity/authority contract, exact ingress routing for route/matrix/trace/isochrone/export, and current session/key/account failure semantics. Maps then wires the actual trusted adapter and tests all original identity/options/path/connection budget bypass variants. |
| XC-T022 | Actual root/subpath current-principal composition and actor/revocation proof. Maps then finishes every private map-popup, route-panel, search, export and independent-client projection with the same literal payloads and independent ACL oracles. |
| P15-T015 | Actual protected ingress/service configuration and contract required to compose multiple owned Maps API/worker processes for concurrent route/read/keyed-write/job termination. The later drill can use bounded local fixtures; no staging purchase or national build is requested. |
| P15-T021 | Actual identity/session endpoint and approved per-hop deadline/failure/retry semantics, so the original DB/engine/identity partition drill exercises the real transport and never defaults to broad authorisation. |

Return non-secret source/config hashes, versioned contract fields/issuer/audience/
key roles, exact commands, expected/observed negative results and immutable proof
locations. Keep keys/tokens/passwords/DSNs out of documents. A signed-header
example alone is not current-authority proof. No Java work or service operation
is authorised to this Maps agent. No duplicate source upload, paid provisioning,
production activation or physical-device work is requested by this batch.

## Read-only Planetiler dependency security return — 1 November 2026

No Java implementation/runtime/library change was made by this Maps agent.
Pinned Planetiler0.10.2 ARM64 image `sha256:ca32bd564cba1f1a35aee35b786f56375cd48b56016017ee14c9731283d8ddb3`
now has a full static279package inventory and Grype0.121.0/databasev6.1.10 scan.
The scan contains49high advisory/package/version tuples, including OpenJDK23.0.2+7,
Jackson core/databind2.19.2/2.21.2, lz4-java1.8.0, aircompressor2.0.2,
snappy-java1.1.10.8 and Guava33.5.0-jre, alongside OS packages. These are scanner
version matches, not demonstrated exploitability. Supply-chain launch stays
blocked; no waiver or Java upgrade has been applied. The assigned Java agent
must provide compatible supported runtime/JAR fixes or exact applicability
proof, immutable candidate hashes/SBOM and affected native tile-build regression
results. Preserve existing providers and both failed Scout inventories.
Exact raw matches/fix metadata and full inventories:
`evidence/acceptance/supply-chain/20261101T115457.815110Z/planetiler-syft/`.
The complete native/source composite is `completed-inventory/report.json` beside
it. Final Java IdentityService/ApiGateway SBOM and current trust contract remain
a separate required return; this static tile-builder inventory does not provide them.


## JAVA-COUNTRY-01 — map display omissions, 2 November 2026

This is a separate cartographic Java profile issue, not identity/gateway implementation. The Maps agent performed read-only inspection and retained-data reconciliation only. Current ownership rule still applies: Java implementation remains with the Java owner unless the user explicitly changes that boundary. No Java source/configuration/service or country build is changed.

Exact repair/reproducer/return requirements: [India omission handoff](../../evidence/P04/india-omission-investigation/20261102T080019.585396Z/REPAIR-HANDOFF.md). The current national profile validates filled polygon geometry for boundary-only features before trying line emission, and catches that failure around the entire feature. The1816omissions include1274administrativeboundaries;1264totalomittedfeaturesare administrative/postalboundary-only candidates by current tags. Native line availability and actual recovery remain unverified. Do not promise all1816can be repaired or silently fill incomplete source geometries. The handoff includes three tiny fixtures, legacy whole-feature omission semantics, required versioned partial-layer evidence, regression reuse and exact profile/source hashes. Source admission stays parked; long acceptance and Java scheduling remain governed by amendment17.


## JAVA-COUNTRY-01 ownership resolved and implementation verified — 2 November 2026

The user explicitly narrowed the other Java agent's ownership to identity/gateway/shared authentication code and services. JAVA-COUNTRY-01 is therefore implemented by this Maps agent under amendment18. Profile5and Go/JS omission guards pass14tiny-nativevariants and9completearchiveQAchecks; existing country archive is not rebuilt. Current proof: `evidence/P04/india-display-repair/20261102T082046.173078Z/native-report.json`; identity/gateway code/configuration/services remain untouched. The earlier Java-owner-only disposition of this map-profile handoff is historical and superseded; it must not block unrelated Maps procedures.


## 3 November2026 — final acceptance dependency correction

P15-T001fullfinalrequired-outcome acceptance includes the still-required
identity/private workflow results. P15-T026fulloperatorrehearsal includes actual
public/editor journeys and current editor authority. Their document/packet
preparation is independent; their full original completion is not ready before
the existing identity contract/combined proof returns. They should not have been
selected as identity-independent original closures. No new identity component
change or repeated user input is requested. Ownership and the numbered handoff
remain unchanged; source/routing/TLSpublicvariantsretain their separate gates.
Evidence:`evidence/acceptance/independent-nine/20261103T034933.394320Z/selection-correction.json`.


## Maps admission and pending route saves — 3 November 2026

Maps now provides the opt-in `internal/mapadmission.New(next, policy, resolve)`
adapter. It consumes the existing trusted `access.Identity`; it introduces no
credentials, token format, Java protocol or account service. Actual mounting
waits for the owning identity/gateway contract and proof. Supply the trusted
current actor/issuer and requested-operation scope through the resolver; errors
must remain errors, while `(nil,nil)` explicitly permits anonymous work. Honor
the callback deadline. Keep original Maps domain ACL/body/native-worker checks.
See `internal/mapadmission/README.md` for canonical routes, failure behavior,
process-local budget limits and composition requirements. Explicit policy values
must be reviewed with the actual ingress/client contract; test budgets are not
production commitments. Final quota acceptance needs actual Java-derived
clients and the native operation path together.

The shared route-save component now hides uncertain writes during transient
loss of access, retries the same command/key only for the same account, discards
old account fields/commands on switch or sign-out, and fences delayed replies.
An unsaved creation has no persisted resource to read for revalidation: reopening
requires a fresh valid session; the actual create handler remains responsible
for current create permission and receipt authority. Browser tests use explicit
mock transport and do not establish Java/session integration. The final product
return must also check the normal save-and-open composition with actual actors.

Current Maps proof and remaining assertions:
`evidence/acceptance/save-admission/20261103T135708.239102Z/HANDOFF.md`.
Identity/gateway code, configuration and running services were not changed.


## My areas current refresh validation — 3 November 2026

Maps now makes private-overlay session validation await the latest coalesced
viewport fetch and observe the existing session deadline. Refresh ownership is
per map/account lifecycle; retired requests are cancelled and cannot release or
queue replacement-account work. Unavailable current projections clear visible
private state and fail the scope check. Actual current native overlay ACL and
all original postal/filter/private composition still require the agreed trusted
Java-derived session contract and mounted product proof. No Java component,
wire protocol or policy was implemented by this browser repair.
Owning proof: `evidence/acceptance/overlay-refresh/20261103T150047.313889Z/HANDOFF.md`.


## Saved-area denied reads and uncertain writes — 3 November 2026

Maps browser persistence now clears every loaded private area representation on
failed direct resource reads. Denied uncertain mutations retain only a hidden
exact command, bound to its original session subject. Reopening requires a fresh
valid session and, for an existing area, a checked current snapshot with matching
resource ID. The user explicitly retries the original method/body/key/ETag.
Sign-out/account change discards the command even after an offline session gap.
A failed or interrupted access check stays closed and sends no mutation.

This adds no identity/session/gateway protocol. The Maps native browser fixture
exposes its existing fixed in-process test principal and forwards that owned
fixture session so the production components can exercise their authority checks.
It is explicitly not Java login or full product acceptance. Actual owning return
must still cover real actors, revoked authority, native receipts and every
combined representation. Exact scope and results: `evidence/acceptance/saved-area-recovery/20261103T151609.687409Z/HANDOFF.md`.


## Metadata direct failure and offline owner checks — 3 November 2026

Maps immediately hides metadata fields after a denied direct read/write or invalid
current projection. A pending command remains only in same-account tab memory;
fresh valid session and checked current subject/record/template access precede
reopening. Hidden drafts compare the retained owner after offline session loss;
a different verified actor discards the old command and fields. Committed record
identity/revision is checked before removing a pending retry. No identity/gateway
source/config/service or transport protocol is changed. Final actual Java-derived
combined product and all representation assertions remain pending. Scoped evidence:
`evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/HANDOFF.md`.


## Saved-route edits and creation denials — 3 November 2026

Maps now hides every loaded saved-route representation immediately on direct
mutation401/403/404. Exact command/key/ETag remains hidden for its original account
until fresh session/current route checks and explicit retry. Revision drift can
be that same command's commit and cannot alone discard its retry identity.
Actor change/sign-out drops old commands, including offline gaps; delayed old
acknowledgements are fenced. Successful new-route retry receipts open through
checked current reads unless another unresolved edit protects the panel's target.
The native workflow fixture uses the existing savedroutes.Handler under its
explicit fixed principal; no default product/Java mounting or auth protocol was
changed. Full original actual Java/native product journeys remain pending.
Owning scope/proof: `evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/HANDOFF.md`.

### Maps workflow and PITR checkpoint — 4 November 2026

Maps has a guarded current-authority saved-area export and private label
discovery adapter, paired exact postal/custom lookup, and checked private camera
quarantine for route and road journeys. Integrate the existing Maps handlers
with the owning verified Java authority contract and run the original combined
actor/selection/representation cases. The Maps physical PITR fixture proved a
lost area grant with fixed fixture principals. The integrated recovery run still
needs actual pre-loss session and scoped-key invalidation, stale cache/job
rejection, current authority on every reopened resource, fleet convergence
and administrator reapproval with independently established current authority.
[Scoped evidence and original gaps](../../evidence/acceptance/five-hour-maps/20261103T192905Z/result.json).

### P15-T002 supply-chain trust return — 4 November 2026

Provide the exact IdentityService, ApiGateway and shared auth/signing runtime
and dependency digests, SBOM and vulnerability disposition for the intended
architecture, together with actual current credential verification, signed
handoff, protected ingress and private cache isolation evidence. The separate
Maps Caddy, cache, database, tile, routing, build and search image review is
retained at [P15-T002 review](../../evidence/acceptance/supply-chain/20261104T021906.680631Z-p15-t002/review.json).

### Existing CommonLibrary and platform practices — 4 November 2026

The user supplied the shared practices and incident folders plus CommonLibrary.
The [reuse assessment](java-identity-gateway/11-EXISTING-PRACTICES-AND-COMMONLIBRARY.md)
checks their advice against current shared source and refines the existing
34 requirements. The Java owner should return module/artifact choices,
SERVICE-versus-human credential handling, effective configuration, exact retry
semantics and actual security-profile evidence using the expanded response form.

## PR #12 remaining shared acceptance fixtures — 13 November 2026

The existing ordinary-OTP contract supports the scoped private relation case.
For the five selected OG05 procedures (P05-T001/T003/T014/T015/T021), return the
actual privileged publisher and independent machine-client fixture capabilities
required by their shared preconditions. For the three OG13 procedures
(P08-T026/T032/T033), return the separate publisher under the current privileged
authentication contract. Supply the owning versioned routes, authority scope,
MFA/credential lifecycle policy and isolated runtime verification. Maps owns
current area grants, revisions and product projections. Keep the combined
procedures open until the complete original fixture and observations exist.
See [PR #12 decisions](../../execution/maps-priority/pr-12-review/DECISIONS.md).

## Batch maps-p05-p03-nine Java returns — 17 November 2026

Implemented and tested on `codex/maps-production-integration`; awaiting Java review.

- **IdentityService d964ac8** ([PR #4](https://github.com/parthu-reddy/IdentityService/pull/4)): `MapsSessionTokens`
  logs exactly one fixed line per refusal (`maps_credential operation=verify stage=<check> cause=rejected correlation=<id>`),
  with no token text. Zero clock skew: `iat` is inclusive and `exp` exclusive. Signing-key rotation is configuration
  (`signing-key-id`, `verification-key`, `verification-keys`) plus a restart, documented in `docs/maps-identity.md`.
  Used by P05-T005..T009.
- **ApiGateway 99344d3** ([PR #3](https://github.com/parthu-reddy/ApiGateway/pull/3)): public Maps routes carry one
  `Access-Control-Allow-Origin`. The Gateway's configured-origin grant replaces a backend `*`, and each public preflight
  grants only that route's methods. `globalcors` keeps PUT for same-origin private PUT behind the proxy. Used by P05-T013.
- Tested set: IdentityService d964ac8, ApiGateway 99344d3, MapsService `codex/maps-p05-p03-nine` 9b25d81.
  Receipts: [verification](../../execution/maps-priority/p05-p03-nine/VERIFICATION.json).
- Still open for the Java owner: `OpenApiGenerationTest` (AuditEvent) fails on IdentityService base c649c7e and on d964ac8,
  unrelated to these changes. There is no live verification-key reload; a restart is the documented rotation step.

## Batch next-java-combined-runtime Java returns — 25 November 2026

Implemented and tested on `codex/maps-production-integration` ([ApiGateway PR #4](https://github.com/parthu-reddy/ApiGateway/pull/4)); awaiting Java review.

- **ApiGateway 25fa101**: routes three area-metadata operations the Maps edge now mounts and its metadata handler already
  implemented: `POST /api/v1/metadata/records/{id}/publish`, `.../withdraw` (private `area-metadata`, 65,536-byte limit),
  and `GET /api/v1/metadata/public/{id}` (public `public-metadata`; the filter strips Cookie, Authorization and CSRF).
  Before this change the gateway answered all three with its own Spring 404. Used by P10-T023.
- **ApiGateway c2cbdb1**: admits the grant kind `area_metadata` on the existing exact private grant policy. Maps uses it for
  record-level grants on area-metadata records (the existing `metadata` kind is road metadata in the routing schema). Used by
  P10-T023.
- A programmatic probe of all 74 Maps edge route strings through the owned chain found no other route the edge mounts and
  the gateway refuses (prefix-only mounts and the `/api/v1/auth/` BFF are not browser routes).
- Tested set: IdentityService 6079315, ApiGateway c2cbdb1, MapsService main 6e092d4 plus this batch.
  Receipts: [batch decisions](../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md).
- Product decision, 25 November 2026 (kept the refusal) was reversed on 3 December 2026 ("Accept compressed", recorded in
  [INPUT-DECISIONS](../development/INPUT-DECISIONS.md)). The 415 `REQUEST_ENCODING_REFUSED` pinned by ApiGateway `33ef230`
  is replaced, not kept beside the new behaviour ([ApiGateway PR 6](https://github.com/parthu-reddy/ApiGateway/pull/6)):
  - `MapsGatewayFilter` accepts a single `gzip` or `identity` `Content-Encoding`; any other coding is 415
    `UNSUPPORTED_MEDIA_TYPE` from headers alone. The route limit applies to the wire bytes and separately to the
    decompressed bytes (413 `PAYLOAD_TOO_LARGE`, nothing truncated or forwarded); a bad stream is 400. The edge receives the
    bounded decompressed body without `Content-Encoding`.
  - The gateway's per-route limits equal the edge's (4096 for session/grant/release-command/saved-route bodies, 0 for
    export-job and job-execute), because an expansion is only known after inflating and the edge resolves identity first.
  - The Go edge decodes gzip again for the direct path (`httpapi.BoundBody`, `httpapi.ReadBounded`): wire and decompressed
    bytes are each limited to the route limit; every body handler, including saved-area, repair, replacement, publication
    and relations, accepts the coding.

**Release administration and independent hosting, 27 November 2026** (batch `release-admin`, [ApiGateway PR 4](https://github.com/parthu-reddy/ApiGateway/pull/4)):
- **ApiGateway b0bd345** admits the release-set and layer-catalogue administration routes the edge mounts
  (`internal/edge/releases.go`), private and exact-method. The manifest and bundle imports get a 32768-byte envelope.
  Used by P13-T028.
- **ApiGateway fa19d80** shares public map data (backends `public`/`assets`) with any origin: it drops the request Origin
  before Spring's first-party CORS and answers exactly `*` without credentials. Public API routes keep the first-party
  decision. Used by P15-T024. Before it, every second-origin client got 403 (see CP-077).
- Tested set: IdentityService 6079315, ApiGateway fa19d80, Deployment b066ead, MapsService `a6d6220b4`/`3de707007` on two fresh owned
  stacks. Mutation proofs: `execution/maps-priority/release-admin/mutations-gateway-1` (5/5) and `-2` (2/2).


## Restored gateway directions preflight — 1 December 2026

ApiGateway `4a94bc4` (PR-25 review, P05-T013) never left its local review clone, so `main` refused the public
directions JSON preflight with 403. It was restored as ApiGateway PR #5 and merged into main as `7a127e66`:
`application-maps.yml` allows exactly `Content-Type`, and
`MapsStandaloneProfileTest.approvedPublicDirectionsPreflightAllowsOnlyJsonPost` checks the approved and unapproved
origins. MapsService must build the gateway from main `7a127e66` or later (CP-086).

## Gateway upstream pool shrinks after overload — 18 December 2026

P14-T006 (run 20261218T010130Z) failed `resources_recovered`. The gateway kept 333 connections to its backends in late
recovery, against 45 at baseline. Spring Cloud Gateway 5.1.0 leases FIFO with no idle limit, so steady traffic keeps every
pooled connection busy. ApiGateway `19f5a391` on `codex/maps-production-integration` ([PR #11](https://github.com/parthu-reddy/ApiGateway/pull/11),
open for Java review) sets the Maps pool to `leasing-strategy: lifo`, `max-idle-time: 5s` and `eviction-interval: 2s`.
`MapsStandaloneProfileTest.theUpstreamPoolShrinksAfterABurst` watches a raw-socket backend: one connection carries
steady traffic, and all of a burst's connections close within 8.5 s. Three planted defects were killed
(evidence/P14/P14-T006/mutations/load-shedding-gateway-20261218T025135Z). `deploy/java-integration.json` pins it.
- Merged on the user's request on 18 December 2026: PR #11 into ApiGateway `main` as merge commit `cbb6e729`. `deploy/java-integration.json` keeps `19f5a391`, the tested commit, which is now on `main`.

## Gateway reaches a replica added by scaling out — 19 December 2026

P14-T020 (drill 20261219T053751Z) showed that an edge replica added to the compose service got no gateway traffic until
the original was killed. Two causes, fixed by two commits in ApiGateway
[PR #12](https://github.com/parthu-reddy/ApiGateway/pull/12):
- `6cbe61c`: `pool.max-life-time: 30s`, because steady traffic keeps one connection busy and idle eviction never
  replaces it. Test `aSteadilyUsedUpstreamConnectionIsReplacedAfterItsMaximumLifeTime` fails after 45 s without it.
- `b769c66`: a Maps-profile `HttpClientCustomizer` caps the resolved backend address cache at 2 s and turns on round-robin
  selection. The first commit alone was not enough (drill 20261219T073906Z: replica ready at 212 s, 0 requests until the
  kill at 363 s): Reactor Netty cached Docker's DNS answer for its 600 s TTL. Test
  `aBackendAddressIsRememberedForSecondsAndRotatedBetweenReplicas` fails ("expected PT2S but was PT10M") with the TTL at 600 s.
- Verified on staging (drill 20261219T084450Z, gateway `b769c66`): the added edge replica completed 599 requests while
  the original was alive, and no write replay was wrong.
- Gateway suite: 166 tests, 4 failures, all `OrganisationGatewayRoutesTest` (reads `../Deployment/api-gateway.yml`), the
  same four as before these commits. Merged on the user's request on 19 December 2026 as merge commit `f7966f99`;
  `deploy/java-integration.json` pins `b769c66`, which is on `main`.

## Startup document replaces two release routes — 23 December 2026

Liquid Glass Maps phase 3 serves search options and attribution inside `api/v1/release/bootstrap`. ApiGateway `8ad37f8`
([PR #13](https://github.com/parthu-reddy/ApiGateway/pull/13), open for review) no longer admits
`api/v1/release/search-options.json` and `api/v1/release/attribution.json`. A new test proves that the document's
`If-None-Match`, 304, `ETag` and `Cache-Control` pass through the gateway unchanged. 73 affected Maps tests pass.
`deploy/java-integration.json` pins `8ad37f8`.

## Type-ahead and saved places through the gateway — 23 December 2026

Three commits on `codex/maps-production-integration`, on top of `8ad37f8`, in ApiGateway pull request 13. The user approved its merge on
23 December 2026. `deploy/java-integration.json` pins `ec651aa`, which goes live with the MapsService ship.
- `a617ad4`: admits `GET` on the release set's `/search/suggest`, in the public read-only class of `search`. The direct path
  `/api/v1/suggest` stays closed, because no service behind it holds an index.
- `af88da5`: admits saved places as private routes of their owner. Collection: `GET`, `POST`. One record: `GET`, `PUT`.
  Archive and restore: `POST`. The session cookie and its CSRF token are required, other credentials are refused, and a body is at
  most 4,096 bytes. History and grant paths are not admitted.
- `ec651aa`: admits the map fonts of Tamil, Telugu, Malayalam, Bengali, Gujarati, Gurmukhi and Odia, and a letter-shape address that
  lists one to ten of the pinned fonts. The live three-font address still passes, so the gateway can go first.
Tests: `mvn -o -q test -DforkCount=2 -Dtest='MapsGatewayFilterTest,MapsGatewayConfigurationTest'` passed 31 and 19 at `af88da5`,
and 31 and 20 at `ec651aa`, with `MapsCorsFilterTest` (4).
Not tested: the new paths through a running gateway.

## Overture places through the gateway — 23 December 2026

ApiGateway `bae227a` on `codex/maps-production-integration`, [PR #14](https://github.com/parthu-reddy/ApiGateway/pull/14), merged on the user's word: `MapsRoutes` admits `GET` on the release set's `/search/features/overture:<uuid>` in the
`release-search` class, lowercase 36-character UUIDs only. The regional path keeps OpenStreetMap ids. `MapsGatewayConfigurationTest` passes (20), with the new path admitted and
three malformed ones refused. `deploy/java-integration.json` pins it; it goes live with the MapsService ship of Liquid Glass P5.7.

## Refused requests are logged — 28 December 2026

ApiGateway `58e8169` on `codex/maps-production-integration`, [PR #16](https://github.com/parthu-reddy/ApiGateway/pull/16), open for Java review: a Maps request that the per-client or the total per-second limit refuses
writes one line, at most once a minute for each bucket, never with the client's address. Limits and answers are unchanged. All 178 tests pass with Deployment `ec80be21`; with an older Deployment beside it,
4 tests of `OrganisationGatewayRoutesTest` fail for that reason alone. `deploy/java-integration.json` pins it.

## One sign-in for the app and Maps — 2 January 2027

On main of each repository: ApiGateway `514d8be9`, IdentityService `d377697f`, Deployment `f451ea3e`. `deploy/java-integration.json` pins the three, and they go live together with this server, because an older gateway
refuses the new sign-in. Plan, decisions and release order: `RandomDocuments/OneSignIn_2027-01-01` in the Food Delivery workspace.
- IdentityService: the browser's sign-in cookie for labouffe.in, a pass that works once and for 60 seconds for the page of Maps, and `session` with that pass in place of a code. `otp` is gone. Operations: `session`, `validate`, `refresh`, `logout`.
- ApiGateway: admits the pass for the exact address of Maps with credentials, removes the sign-in cookie from every other request, and no longer has the code path or the activity path of Maps.
- Deployment: the two addresses in `identity-service.yml`, the origin rule in `api-gateway.yml`, and `www` forwarded to labouffe.in.
Tests: the whole suites passed, 392 in IdentityService and 417 in ApiGateway. Not tested: the deployed servers.
