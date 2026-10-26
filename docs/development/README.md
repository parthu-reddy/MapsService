# Local application foundation

The first-party processes are Go (`cmd/maps-edge`, `cmd/maps-spatial`,
`cmd/maps-routing`); the browser is TypeScript/React (`apps/web`). No Python
application service is introduced. Python scripts here orchestrate engineering
checks and local tooling. The experimental editor remains separately available.

Forward SQL migrations, separate service database capabilities and deterministic
synthetic fixtures now have a Go operator command and a reusable native
integration runner. See [DATABASE.md](DATABASE.md) for commands, grants,
transaction/failure recovery and exact acceptance limits. The owned development commands and persistence/cancellation contract are in
[LIFECYCLE.md](LIFECYCLE.md). Run `make doctor`, `make dev-up`, `make migrate`,
`make fixtures`, `make validate` and `make dev-down`. The default gateway is 8790.

Request logs, local handler traces, internal aggregate metrics and reusable
privacy canaries are described in [TELEMETRY.md](TELEMETRY.md). Run
`make telemetry-test` for bounded native acceptance with retained failures.

Later bounded maps engineering guides cover specific subsystems:
[RELEASE-POOLS.md](RELEASE-POOLS.md) describes immutable release composition and
client pinning; [NATIVE-ENGINE-JOBS.md](NATIVE-ENGINE-JOBS.md) covers bounded engine
builds; [OSM-STAGING.md](OSM-STAGING.md) covers inactive regional source staging.

## Setup

```sh
python3 scripts/dev/bootstrap.py
npm --prefix tools/api-types ci --ignore-scripts
npm --prefix apps/web ci --ignore-scripts
npm --prefix apps/web run contract:generate
npm --prefix apps/web run build
```

Bootstrap checks both immutable source documents and initialises Git only if
needed. It never stages, commits, overwrites, cleans, resets or touches containers,
volumes or source data. Repeated invocation preserves existing work. Raw source
uploads, immutable objects, local secrets and build directories are ignored.
Inspect `git status` and selected files before any eventual commit. No commit,
remote push, cloud deployment or publication is part of setup.

Use the checksum-pinned Go SDK at `.tools/go/go1.27.2-darwin-arm64/go/bin/go`
on this Mac; set `GOTOOLCHAIN=local`, `GOTELEMETRY=off` and a local `GOCACHE`.
`config/toolchain/foundation.json` records the tested Node/npm/Go versions.
Direct browser/tool versions are exact and full transitive package integrity
is in each `package-lock.json`. The isolated OpenAPI generator uses its required
TypeScript 5 peer; the application is checked with TypeScript 7. No forced peer
overrides or floating CDN runtime imports are used.

## Run each process in a separate terminal

```sh
GOTOOLCHAIN=local GOTELEMETRY=off .tools/go/go1.27.2-darwin-arm64/go/bin/go run ./cmd/maps-edge
GOTOOLCHAIN=local GOTELEMETRY=off .tools/go/go1.27.2-darwin-arm64/go/bin/go run ./cmd/maps-spatial
GOTOOLCHAIN=local GOTELEMETRY=off .tools/go/go1.27.2-darwin-arm64/go/bin/go run ./cmd/maps-routing
npm --prefix apps/web run dev
```

Default bindings are loopback only: edge 8780, spatial 8781, routing 8782 and web
8784. Vite proxies `/api/` to edge on loopback. `MAPS_LISTEN_ADDR` can select a
specific explicit host/port. No database/engine is automatically started by these
commands. The full Compose/network/release-readiness lifecycle belongs to P03-W03.

## Current contract and boundary

`contracts/openapi/maps-v1.json` is the v1 foundation contract. Generate the
browser declarations with `npm --prefix apps/web run contract:generate`; review
the generated change with its source. `/healthz` reports process liveness.
`/readyz` deliberately returns typed 503 until actual dependencies and validated
releases are wired. Bounded dependency polling and the reusable native outage
test are documented in [READINESS.md](READINESS.md). Edge capabilities explicitly report no current release and
unavailable map, postal, routes, search, editing and terrain. A valid postal point
or route request returns a missing-release/graph error, never an empty success.
Route writes, auth/grants, persistence and real spatial/routing computation are
not implemented by this scaffold. Normal domain work follows its owning phase.

JSON route requests are capped at 4096 bytes and 2–16 points in this initial
scaffold contract. Unknown/repeated query keys, duplicate JSON keys, unknown
fields, malformed/trailing JSON, invalid coordinates and unsupported profiles
reject explicitly. Valid JSON numeric overflow returns 422 UNSAFE_NUMBER; invalid
JSON is 400; oversized whole requests are 413. JSON errors and headers have a
server-generated request ID. No user bodies, tokens, private coordinates or
untrusted forwarding headers are logged or reflected by these handlers.

## Checks

```sh
GOTOOLCHAIN=local GOTELEMETRY=off .tools/go/go1.27.2-darwin-arm64/go/bin/go test ./...
GOTOOLCHAIN=local GOTELEMETRY=off .tools/go/go1.27.2-darwin-arm64/go/bin/go vet ./...
python3 scripts/implementation/run_foundation_checks.py
```

The evidence runner retains exact commands, source/tool hashes, real HTTP
observations, JSON Schema conformance, build logs and bootstrap/sentinel checks.
It preserves failure evidence. Green scaffold checks do not establish a usable
map, geographic completeness, source rights, full P03 or production acceptance.
