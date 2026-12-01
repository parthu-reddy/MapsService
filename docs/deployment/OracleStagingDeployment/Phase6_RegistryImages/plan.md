# Phase 6 — Images from GitHub workflows into OCIR, pinned by digest

**Goal:** the server runs only images built by an authorised GitHub workflow, pushed to the Maps tenancy's OCIR
(`hyd.ocir.io/axboggo7hxqm/maps`: tenancy `ramky1107`, region HYD; decision 2 as revised on 1 December) and named by tag **and** digest. This follows the Food Delivery
standard: `CodingPracticesAcrossAllServices/13_BuildAndDeploy/build-and-ci.md` (owner policy 2026-10-04: no local
image build or push for deployment), `deployment-environment.md` ("a pin names one image"), and `Deployment/pins.py`.

**Replaces:** the Phase 3 mechanism, which built images on the Mac and sent them with a chunked `docker save`. After
this phase works, delete `build`, `push`, `bundle`, `upload` and `load` from `scripts/deploy/stack.py`, along with
their tests. The Phase 3 records stay as history.

## Images (read from the compose files and builders, 1 December)

All Maps images go under **`hyd.ocir.io/axboggo7hxqm/maps/<name>`**, never the labouffe tenancy (`axekmbadoczl`) or
`food-delivery/`. The existing ApiGateway
workflow must **not** be dispatched for Maps. It pushes `food-delivery/api-gateway:<sha>`, rewrites labouffe's
`Deployment/env_deployments/dev/api-gateway.env` on `main`, then runs `retention.py --keep 0`. Read in
`ApiGateway/.github/workflows/build-and-push.yml`, that sequence would repin labouffe's production gateway to the Maps
branch and delete the image labouffe runs.

| Image | Compose variable | Built from | Notes |
|---|---|---|---|
| `maps/app` | `MAPS_APP_IMAGE` | `cmd/maps-{edge,spatial,routing,probe}`, `deploy/Dockerfile.app` | Go 1.27.3, `CGO_ENABLED=0`, flags as `local_identity_stack.go_environment` |
| `maps/tools` | (none: read by `stack.py up`) | `cmd/maps-db`, `deploy/Dockerfile.tools` | Replaces the Mac-side `maps-db` build and send |
| `maps/gateway` | `MAPS_GATEWAY_IMAGE` | ApiGateway at the commit in `deploy/java-integration.json`, its own `Dockerfile` | `mvn -Pci-tests` as in its own workflow |
| `maps/identity` | `MAPS_LOCAL_IDENTITY_IMAGE` | IdentityService at the pinned commit | Stand-in only; deleted with Phase 10 |
| `maps/postgis` | `MAPS_POSTGIS_IMAGE` | `deploy/Dockerfile.postgis`: the pinned `postgres:18.6-trixie` base, PostGIS `3.6.4+dfsg-2.pgdg13+1`, upstream init scripts with recorded hashes | The old image was a `docker commit` with no Dockerfile (`probe_postgis_arm64.py`) |
| `maps/caddy` | `MAPS_PROXY_IMAGE` | mirror of the digest in `config/toolchain/stack-images.json` | `buildx imagetools create` |
| `maps/redis` | `MAPS_LOCAL_IDENTITY_CACHE_IMAGE` | mirror of `REDIS` in `scripts/dev/local_identity_stack.py` | Stand-in only |

The web build stays a placed directory until Phase 8, when the Caddyfile is rewritten and the web build moves into one
proxy image built by this workflow. This is the one remaining local build, and it is named here so it is not
forgotten. The `map-data` images (public, assets, martin) are added in Phase 9.

## Design

1. `.github/workflows/publish-images.yml` runs on `workflow_dispatch` only, on `ubuntu-24.04-arm` (native arm64, as in
   the Food Delivery Java workflows). Since the repositories became private these runners have 2 vCPUs instead of 4;
   standard arm64 runners have been available to private repositories since January 2026 (GitHub changelog
   2026-01-29). Every action is pinned to a commit SHA, as `foundation.yml` does. A job runs only
   if `foundation-checks` passed for the same commit.
2. Each push reads back its digest and refuses to pin without one. One bounded retry with a fresh builder handles the
   stalled-push failure recorded in the ApiGateway workflow.
3. The pins job writes `deploy/pins/<name>.env` (`TAG`, `DIGEST`, `SOURCE`) and commits it to MapsService `main` with
   the rebase-and-retry loop. It never writes to another repository.
4. `scripts/deploy/pins.py` is the only reader. It refuses a missing or malformed digest, a `latest` or empty tag, and
   any repository outside `maps/`. `stack.py` puts `registry/maps/<name>:<tag>@<digest>` into `compose.env`, and
   `up` runs `docker compose pull` before starting.
5. `stack.py images --check`: for every container, its image's repository digest equals the pin, and the platform is
   `linux/arm64`.
6. After the first pinned rollout passes, delete `build`, `push`, `bundle`, `upload`, `load`, `maps_db_tool` and
   `send_tool`, with their tests and the `.tools/deploy/oracle-staging/outbox`.
