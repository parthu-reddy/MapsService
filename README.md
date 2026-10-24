# Self-hosted maps service

**Current priority (23 October 2026):** [core maps first](docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md).
The [maps completion review](docs/implementation-plan/14-MAPS-COMPLETION-REVIEW.md)
covers 46 packages and records 15 unfinished implementation slices, 26 retained
bounded slices and five source/dependency gates. Identity and sessions remain
deferred. The **P10-W02 / OG20 native curved-road catalogue/fraction bridge**
is verified with native storage/restart and required regressions. Next is rendered
explicit road selection on that bridge. Prior proof versions, original scenarios
and active resources/releases are preserved. [Reusable cleanup](docs/development/CLEANUP.md)
removes only approved disposable caches and old unused MapsService fixtures.
See [PROGRESS.md](PROGRESS.md) for the complete checkpoint.

Implementation follows the [main phase plan](phased-plan/README.md).
[PROGRESS.md](PROGRESS.md) records the current work, verified evidence and next
safe action. The research supplement remains a separate plan.

The scope contracts and immutable source-intake tooling are implemented.
Isolated technology probes now exercise actual engines and vector tiles, and
an experimental editor composition page is built. The Go services and typed React/TypeScript client have scoped map, search, routing
and area-editor implementations. Canonical durable saves, editor integration and scoped area acceptance have evidence; full
source, private-product, device and production acceptance remain open.

```sh
make contracts-check
make contracts-test
make source-tests
make doctor
make technology-tools-test
```

Contract tooling needs Python 3.11 or later and currently has no external
Python packages. Tests preserve immutable evidence under `evidence/P00/runs/`.
See [adopted decisions](docs/architecture/README.md) for scope, security,
geography, workloads, evidence and the explicit production gates.

See [technology experiment commands](experiments/P02/README.md) for the pinned
SDK, isolated engine probes and their limits. The browser proof page now has 44 passing supporting desktop interaction
assertions and 13 editor logic tests. Current drawing/saved-revision evidence is linked in PROGRESS.md. Full editor/phase
acceptance still requires authenticated integration, physical devices and remaining
original acceptance gates.

If a phase needs human input, its `HumanResponsibility/` folder contains
`human-responsibility.md` with exact steps and a `checklist.md` maintained by the
agent. Put requested resources in `HumanResponsibility/resources/`. The agent
marks what was provided, reviews it, and may copy it to the appropriate working
or evidence folder while retaining the upload and recording hashes/destinations.
Resource receipt does not establish source admission. Uploads stay Git-ignored;
keep credentials and keys out of these folders.

[Local application setup and commands](docs/development/README.md) describe the
three Go processes, typed OpenAPI contract and browser foundation. Their
unavailable-data responses are deliberate; no production source is activated.


**Historical P13-W05 checkpoint (superseded for continuation):**

P13-W05 bounded database upgrade validation is verified: six test-only SQL
consumer/schema inventories, actual release rollback retaining 55 user tables,
and real database/process restart. Current database/release/CI/lifecycle/packaging
pass; 920 browser checks retain historical P12-W05 scope. Actual product-version,
startup/distributed/source/operator/device/full original/production gates remain
open. Continue the maps-core completion review against every remaining tracker implementation and exact prerequisite evidence. P13-W05 bounded upgrade tests are verified; actual product-version/startup/distributed upgrade gates remain open. P13-W02 and P13-W06 remain source-admission/dependency-gated. Identify independent unfinished maps implementation before any next package; do not unlock identity/session until the required recorded maps completion review. Further language/source/corpus follow-up stays deferred. Preserve original scenarios, sources, uploads and active resources/releases.
