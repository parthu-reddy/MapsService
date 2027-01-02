# Java current identity runtime — review supplement

4 November 2026. User-authorized continuation of the supplied revision-5 Java
identity/gateway plan. This implementation is on `codex/java-maps-current-identity`;
the original dirty Maps checkout and main branch remain untouched.

Java remains the sole human account/OTP/scoped-token/person-session authority.
The Go edge adds a strict mTLS consumer, encrypted Postgres browser relay,
generation fencing and lifecycle endpoints. `JavaAdapter.Guard` provides one
immutable current decision and CSRF check to a trusted in-process domain adapter.
It does not create Maps grants or replace resource transaction authorization.
Use Guard or Wrap on the trusted dispatcher; unwrapped Resolve fails closed.
The adapter bounds executing requests at 64 and upstream calls at 16 with no
queued transport acquisitions; canceled handlers remain counted until exit.

The detailed selected wire/decisions, all 34 capability assessments, phased
checklists, actual validation and remaining original exits are in
[the companion documentation PR](https://github.com/parthu-reddy/RandomDocuments/pull/6).
Java changes are in [IdentityService #2](https://github.com/parthu-reddy/IdentityService/pull/2)
and [ApiGateway #1](https://github.com/parthu-reddy/ApiGateway/pull/1).

## Current local application checkpoint — 7 November 2026

Continue in the four isolated codex/maps-integration-review-fixes clones under
/private/tmp/maps-integration-review-20261105. All current fixes remain in the
working trees; the existing draft PR heads have not been pushed. The original
source checkout and current server remain untouched. The opening4-November
references above describe the merged foundation, not current uncommitted proof.

See [current local features](LOCAL-FEATURES.md) for the maintained setup, optional
native workers, exact API scope and limitations. Public discovery/postal/terrain,
private area/resources/search/relations/person exports and native saved-route/
road metadata workflows are composed locally. Matrix/stop order/isochrones/
matching/elevation use the existing adapters plus four separately capped native
workers. Actual rendered proof and named reds belong to the integration packet.
Current clean Java checks: Gateway133, Identity277, two existing opt-in skips and
all11 generated Identity cases. No source admission, privileged/machine authority,
recovery approval, original acceptance, deployed-server or device claim follows.

## Runtime configuration

Start the existing `maps-edge` executable with `MAPS_JAVA_IDENTITY_CONFIG` pointing
to a reviewed external config matching
[the secret-free example](../../../config/identity/java-adapter.example.json).
Do not set historical `MAPS_IDENTITY_CONFIG` simultaneously. Choose base `/` or
`/maps-service/` consistently with the public browser/gateway deployment. Configure
the same exact authority/audience and the authorized adapter/gateway URI SANs.

To try all of this on one machine, `python3 scripts/dev/local_identity_stack.py up`
builds the working trees and starts the real server stack with its own disposable
IdentityService, PostgreSQL and Redis containers. Generated keys stay in
`.tools/local-identity`, `otp --phone <number>` prints the current sign-in code of
the app (`identity-app`) because nothing delivers SMS locally, and `down` removes everything. Docker must be running. In a checkout without
`.tools/go`, pass `--go` and set `GOMODCACHE` to a module cache holding the
dependencies. It is ARM64 only, because the pinned images are.

The listener requires native verified client TLS; there is no plaintext fallback.
Private key/DSN/AES files must be protected regular files with no world access or
group write. Relay AES material is exactly 32 random bytes encoded as unpadded
base64url with no newline. Keep it outside the repository and database backup.
Use an existing least-privilege login capable of SET ROLE maps_relay. Migration
0032 is an explicit operator migration, never an application-start hook. Network
Postgres connections and every network fallback require verified server TLS;
literal loopback/Unix fixtures may use the local boundary. Connections require
the current schema and a primary server, with bounded pool/acquisition/SQL work.

The edge serves `/api/v1/maps-session/{session,login,logout-proof,logout,
logout-status,refresh}` only through the authorized gateway. It keeps
Java credentials server-side. Shared relay rows survive process changes; pending
logout cannot become active after a replica change. A denial-only browser flag
preserves sign-out intent across reload/tabs; it cannot supply authentication.

Default public-only edge reports identity unavailable without contacting Java or
Redis. The historical OIDC browser fixture builds explicitly select
`VITE_MAPS_AUTH_MODE=oidc-fixture`; the product browser uses Maps lifecycle by default.

See [the session lifecycle review corrections](REVIEW-FIXES.md) for the subsequent
concurrency and logout-recovery fixes and their scoped validation.

## Validation and limits

Run affected Go checks with the pinned toolchain, `-race`, and `-mod=readonly`.
`scripts/testing/java_relay.py --go /path/to/pinned/go` owns/disposes its native
PostGIS fixture. `scripts/e2e/maps_session.py` and `--base /maps-service/` run the
rendered OTP/session-choice/logout lifecycle using controlled HTTP responses.
That runner now provisions an ordinary Quick Tunnel for its loopback fixture,
with pinned cloudflared and browser certificate verification enabled. The
`--origin "$MAPS_PREVIEW_ORIGIN" --live-stack --project chromium-desktop` mode
instead exercises the real owned Java/Docker/private-area composition. See
`docs/testing/AUTOMATION.md` for privacy-safe evidence and fixture prerequisites.
`node --experimental-strip-types --test scripts/testing/browser_scopes.mjs`
checks ignored cancellation/fan-out bounds. Java's TLS test invokes the compiled
Go `TestJavaProducerContract` executable for real producer/consumer validation.
See the companion evidence for commands, counts, input hashes and first failures.

The default edge still leaves private domain/editor adapters unmounted. The
existing area candidate validator explicitly requires synthetic coverage in
`internal/areas/validation.go`; wiring that as an admitted production validator
would be incorrect. Current admitted domain composition and complete original
grant/retry/projection/browser journeys remain open. No source, actor approval,
release or privileged capability was activated by these changes.

Phone OTP is not MFA. Publisher/operator, independent bearer and machine ingress
remain unavailable in this contract. There is no independent anti-rollback
security-history/reapproval implementation. Relay storage-key overlap, explicit writer
switch, bounded re-encryption and retirement are covered in
[KEY-ROTATION.md](KEY-ROTATION.md); actual operator rollout remains a gate. After
restoring identity/Redis/relay/authorization state, keep affected private scopes
closed until the owning recovery protocol proves current history. Deployment,
certificate rotation/failover, clock offset, rated capacity, privacy/accessibility
and operator acceptance remain required. `production_ready=false`.

## Original acceptance and observations

`execution/java-identity/CURRENT-BATCH.json` preserves all 22 original target
procedures, assertions and exact dependency edges with a frozen ledger snapshot.
Preflight validates; zero acceptance passes were added. The existing execution
campaign and its status were not overwritten. Component tests are narrower than
those product procedures.

Applicable pitfalls: CP-001, CP-009, CP-016, CP-017, CP-018, CP-023, CP-033,
CP-037 and CP-044. First failures were preserved: slow servlet timer enforcement,
pre-encoded gateway test URL construction, browser launch restriction, disposable
Postgres temporary-socket readiness, and missing historical evidence in the clean
clone. Their fixes/limits are in the companion validation record. This is an
implementation record, not a completion-only unit lessons claim.

The clean-checkout CI regression inputs are now committed as small provenance-bound
historical test fixtures. They remain isolated from canonical operational evidence
and keep the original corruption/native-hash assertions. All 15 local CI stages
passed after retaining a cold-compilation timeout and giving only compilation
stages a finite 300-second budget. Hosted logs print safe named stage outcomes. An upload-only-safe-summary workflow
patch is retained beside this document; the GitHub login refused workflow updates
without the workflow permission. Raw private subprocess logs are not uploaded.

The explicit native authority variant now drives production Java migrations/JPA/
transactions/Redis adapters through actual HTTPS, using a restricted runtime role.
The real Go relay joins it for OTP/login/current/passive/refresh/logout and
second-adapter persistence. Notifications and unused entitlement/audit ports are
fixture doubles; the gateway request boundary is in-process. The complete clean
Java run passed 268 tests with no skips; unchanged Gateway clean verification is
101 tests. Current validation and exact reuse/source hashes are in the companion
ready-work evidence. None of this mounts private domain projections or closes
original product procedures.

Hosted safe diagnostics identified a terrain capacity test that combined 16
complete PNG renders with its scheduling assertions. Its fixture now uses one
precomputed actual PNG and a blocked internal renderer, retaining 16 successes,
the 17th 429/Retry-After and recovery, plus peak executing=2. Actual rendering/
pixel tests retain the real renderer; the production two-second deadline is
unchanged. Shared CI explicitly uses two CPUs/two concurrent compilation tasks.
All 15 local CI stages pass on this source. Earlier hosted failures are retained.

## Review-fix delivery, 5 November 2026

The dedicated relay capability is `maps_relay`, never `maps_spatial`. Bootstrap
and existing migration 0032 are edited in place because this integration is not
in production. Recreate any earlier integration `maps` relay database and its
dedicated `relay_runtime` login with only the new capability; preserve all
IdentityService/Food Delivery databases and unrelated Maps resources.

Undecryptable or invalid pending rows are marked with a finite quarantine cause
and excluded from active load/reconciliation. Valid rows in the same leased
batch still progress. Quarantine never claims upstream logout, and fixing keys
does not automatically reopen that row. The cursor closes before per-row marking
so a one-connection pool cannot deadlock. Reopening after unknown security history
remains an independent operator gate.

The Java call retains its two-second deadline. An adapter operation has a separate
three-second budget, matching the existing gateway budget and clipped by caller
cancellation; current-decision and domain authority checks are unchanged. Safe
logs and the authorised Java mTLS hop share a generated correlation. Maps login
sends only coarse browser/OS/product labels; no raw user agent or persistent
device ID. Shared session slots and explicit replacement are retained.

Scoped native/race/unit/model checks and mutation results are in the companion
NewServerAndLocalStack review records. Browser rendering, configured route graphs,
private domain mounting and Oracle/operator/source acceptance remain unfinished.
No original acceptance evidence or missing receipt was rewritten.


### Optional private saved areas

The default edge keeps areas closed. To select the core private saved-area API in an
owned synthetic environment, supply `MAPS_PRIVATE_AREAS_CONFIG=/run/maps/areas-config.json`
alongside the existing Java adapter configuration. The protected source directory
needs both `areas-config.json` and `areas-dsn`; the installer copies only this pair
to the edge as UID65532/mode0400. The config is strict version 1, mode `synthetic`,
with `database_file: /run/maps/areas-dsn` and `coverage_release` equal to the UUID
of an existing synthetic postal release with canonical product-supported coverage.
Use a verified-TLS DSN for a dedicated NOINHERIT login that can SET ROLE maps_spatial
and has no elevated flags or maps_relay membership. It needs the current schema
and a primary database; startup never creates or migrates any data.

Java Guard owns each protected request's current decision, Origin and CSRF.
Persisting work still requires the existing Maps actor/resource rules and the
verified Java authority namespace and subject. The two-connection authority
pool is separate from the two-connection geometry pool so validation can run
while a save retains its authority transaction.

The private API covers bounded area list and at-point summaries, canonical
detail and revisions, archive/restore, import/validate/repair previews and
explicit repair consent. The transport returns canonical number-preserving
strings and rechecks the current view after a mutation receipt. Area notes and
templates have private record operations. The area inspector authorises the
current parent revision and each private note in one transaction. Its process
owns a temporary cursor key and a restart requires a fresh lookup. Publication
stays closed. Private routing is configured separately.

### Optional synthetic map and directions

The default routing container continues to expose unavailable directions until
an operator opts in. The synthetic routing Compose overlay replaces that one
container with the existing Valhalla supervisor packaged by
`deploy/Dockerfile.routing`. Build the pinned Linux `maps-graph` and
`maps-probe` into that image. Set `MAPS_SYNTHETIC_ROUTING_IMAGE`,
`MAPS_SYNTHETIC_ROUTING_GRAPH` and `MAPS_SYNTHETIC_ROUTING_INPUTS` when including
`deploy/compose.synthetic-routing.json`.

Mount a separately sealed synthetic graph with the exact native
`httpd.service.listen` value `tcp://127.0.0.1:8002`. The graph mount is read-only
and the native engine runs as the service's own child. The internal routing
listener is the only listener the gateway can use. The provisioned input volume
contains:

- `directions.json` with version 1, the exact `graph_release` and synthetic
  `coverage_release`.
- `profile-corpus.json` with the independently authored profile corpus. Every
  required stratum is verified against the live native engine at startup.
- `coverage-dsn` with mode 0400, owned by UID 65532. Use a dedicated scoped
  login able to assume `maps_spatial` and a hostname-verified TLS connection.
  Place the public database CA on the same protected volume and reference its
  mounted path from the DSN.

The database schema and named synthetic coverage must already exist. Startup
opens the directions listener only after graph, profile and coverage verification.
The browser uses the current capability pins when calculating. The old
`routes/calculate` contract remains unavailable. This enables a bounded
synthetic preview with no source or production admission.

### Optional synthetic saved routes and road sections

Set `stage_selections: true` in the routing input `directions.json` and mount
a protected `selection-dsn` with verified database TLS. Use a dedicated
NOINHERIT login with direct database CONNECT and only the `maps_route_results`
capability. It may stage exact native alternatives. It has no private route or
relay table access. Staging expires after 30 minutes and retains at most 32 sets
and 8 MiB. If a write fails, directions can still return without a save
reference.

Install `routing-config.json` and `routing-dsn` through `deploy/install-secrets.sh`.
Set `MAPS_PRIVATE_ROUTING_CONFIG=/run/maps/routing-config.json` on the edge.
The config requires version 1, mode `synthetic` and the absolute
`database_file` path. Use a separate NOINHERIT login with direct database
CONNECT, verified TLS and only the `maps_routing` capability. The edge may
resolve staging references and mutate private routing data after the Java and
current Maps permission checks.

Roads require an additional operator-registered catalog. Configure the exact
`graph_release`, `profile_release`, `catalog_sha256` and
`source_manifest_file` inside the routing config's `catalog` object. Install
the graph's synthetic source manifest as `routing-source-manifest.json`.
An operator can set `export_road_catalog: true` and provide bounded samples,
explicit durable road groups and profile options in `road-catalog-input.json`.
The native child verifies the selected topology and the supervisor writes the
canonical catalog to `/tmp/maps-native-road-catalog.json`. The operator
registers those exact bytes and their digest. Startup checks the registration
and source pin. The edge has no catalog registration permission.

The edited schema requires recreating any disposable Maps database with the
old hashes. IdentityService and Food Delivery databases use their existing
schemas. Metadata publication remains unavailable under ordinary OTP. Generic private
area-resource representations and road metadata along calculated or saved paths
are now mounted by the explicit synthetic configuration described below and in
LOCAL-FEATURES.md. No additional database wipe is required for T53–T60.

For the synthetic map, provision the existing `map-data` profile with the
verified synthetic basemap and asset manifests for the same HTTPS origin.
Build the web app with `VITE_PUBLIC_MAP_RELEASE` pointing to the asset service's
versioned `/assets/<revision>/release.json` URL. The Maps gateway projects that
exact public manifest through the existing credential-stripping asset policy.
