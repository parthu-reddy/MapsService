# Inactive routing graph candidates

`python3 scripts/routinggraph/probe.py` is the reusable native acceptance command.
It builds tiny self-authored complete OSM XML through the P04 Go validator,
pinned pyosmium converter and pinned native arm64 Valhalla 3.9.1. Python only
orchestrates tools and retained evidence; application candidate logic is Go.
There is no national/PBF source-admission adapter or release activation here.

The Go operator command is `go run ./cmd/maps-graph` with `prepare`, `seal`,
`verify` and `serve` subcommands. Use the repository's pinned Go SDK and local
module/cache settings, as in the probe runner. `prepare` takes `--root` (existing
empty owned directory), `--acquired-root`, `--manifest`, `--osm-config` and
`--profile`; the last three paths are confined below the acquired root. It
verifies the original SHA before parsing and preserves the exact source,
original manifest, OSM config and smoke profile. Failed outputs remain inactive.
`seal --root DIR` hashes the complete finished graph inventory and creates its
manifest exclusively. `verify --root DIR` repeats that verification.

`serve --root /data --listen 0.0.0.0:8792` is for an isolated internal container,
with the candidate mounted read-only at `/data`. The supervisor verifies the
bundle, starts its own `valhalla_service /data/valhalla.json 1` child, and probes
that child on localhost. The pinned runtime image supplies the engine; operators
must use the manifest's exact image digest. The Go process cannot inspect its
container image digest itself. It checks the native reported engine version.
The public gateway and default product binary do not mount this listener.

The internal `/healthz` reports process liveness. `/readyz` rehashes the graph,
requests verbose native status and computes a known auto route with independently
frozen metric bounds. Success names the actual candidate graph and smoke profile
release and says `production_admitted=false`. Failure is 503 `GRAPH_UNAVAILABLE`.
It never declares product/source readiness. Native `has_tiles` requires an
explicit verbose request and `service_limits.status.allow_verbose=true`; this behavior
was checked against the [pinned engine source](https://github.com/valhalla/valhalla/blob/3.9.1/src/loki/status_action.cc).

One pool owns one immutable candidate and engine. A lease pins graph/profile
identity. Selecting another pool cannot change that lease; mismatched graph
context returns `STALE_GRAPH_CONTEXT`. Compatible active-set switching, public
route calculation, route/trace chaining, profile legality and source admission
belong to later work. A smoke route is a readiness check, not proof of the full
graph's geographic correctness. Tests that deliberately connect mismatched
engines demonstrate a known canary mismatch; the supervisor-owned child and
read-only mount supply provenance. An arbitrary remote engine URL is not a
cryptographic graph attestation.

Candidate bounds are inclusive: 64 files (excluding the manifest), 32 MiB total
file bytes, 64 KiB metadata, no symlinks/extra files, and a fixed tile/config path.
Input OSM retains P04's 1,000-element/10,000-reference limits. PBF is generated
locally from that validated snapshot. Builds use one CPU, 768 MiB and 256 PIDs;
serving uses one CPU, 512 MiB, a read-only root, no capabilities and 32 MiB tmpfs.
Only the uniquely labelled test resources are removed. No production data or
existing preview is reset.

Readiness admits one probe per pool, with a two-second total context including
queue wait, a two-second HTTP deadline, one-second response-header timeout and
64 KiB response cap. Redirects/proxy environment variables are disabled. There
are no automatic acceptance retries. The harness's bounded startup polling is
separate from test retry. No location-dependent engine logs enter the public
API; fixture engine logs retain synthetic coordinates and stay engineering
evidence. The product routing API continues to report `GRAPH_UNAVAILABLE` until
its own adapter and coverage gates are implemented.

No browser code changes in W01. Previous rendered map/postal/foundation evidence
remains scoped to its exact unchanged inputs; this native command is not a
rendered journey or physical-device test. Actual source rights/India coverage,
the 200-case reviewed corpus, national resource measurements, authenticated
integration and production acceptance remain open.
