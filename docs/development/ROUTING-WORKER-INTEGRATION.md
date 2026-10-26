# Worker and routing serving integration

Run `python3 scripts/implementation/probe_combined_integration.py` for the
combined owned native/public-browser/shared selection. Each attempt records
commands, source/artifact hashes and retained failures; automatic retries are off.
The existing analysis, catalogue, graph-upgrade and public-composition harnesses
remain the owners. Full CI/lifecycle/packaging runs once at the end.

`releasestartup.Config.Analysis` optionally configures matrix, isochrone, match
and optimise HTTP engine URLs. All four must differ from the ordinary graph
endpoint and each other. Each engine must be separately supervised on the same
sealed graph. The existing graph release service exposes only the allowlisted
analysis paths; private job/control writes remain unmounted.

`Config.Controls` optionally supplies a private database configuration file and
exact catalogue/legality file SHA-256 pins. The canonical catalogue graph/source,
compiler identity, current database catalogue, release descriptor and capabilities
must agree. The database's existing approved-control store compiles each new
request; clients cannot supply raw policy or acquire approval authority. Directions
and matrix/stop-order pathfinding apply accepted controls through the existing
pinned native protobuf bindings. New requests observe withdrawal; accepted
in-flight work retains its immutable policy. Matching/isochrones refuse an active
essential rule they cannot enforce and report that capability explicitly. No
admitted DEM means elevation remains unavailable.

The trusted host calls `catalogue.Worker.Dispatch` with the original captured
actor, candidate/job/generation, bundle hash and exact plan hash. Use a dedicated
PostgreSQL session pool for its distributed claim, separate from the catalogue
transaction pool. `catalogue.EnginePlan` reuses the bounded native job runner;
`graphupgrade.RebindingPlan` dispatches/consumes the owning actual graph queue.
Plans and output locations come from trusted host configuration. Deterministic
receipts reject substituted plans; current delegation/generation/session loss
fences cancel work. The synchronous native executor must finish/drain before
releasing its claim. Completion neither admits nor publishes a source/bundle.

The measured distinct 25-by-25 analysis fixture is 1.69 seconds using an exact
shared read-only Linux graph volume, one CPU per native process and the unchanged
20-second analysis deadline. Every file/hash/access/path proof is retained. This
measurement does not certify host-bind transport, national data or production
capacity. Full distributed serving retention, general catalogue/legality import,
full old/new migration matrices, source/geographic/DEM/coastline admission,
national resources/builds and authenticated publisher administration remain open.
