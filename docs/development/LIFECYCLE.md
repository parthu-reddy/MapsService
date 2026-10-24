# Local development lifecycle

P03-W06 wraps the existing Go services, pinned browser build and Go database
operator. Run from this repository on macOS arm64 with local Docker Desktop.
The recorded toolchain is in `config/toolchain/foundation.json`; the Go SDK
installer verifies its archive checksum. Node/npm must already match the pins.
Docker image digests must be present locally: preparation/startup never pulls a
floating image, and startup uses `--pull never --no-build`. If a pinned engine
is missing, explicitly pull that exact digest from
`config/toolchain/stack-images.json`, then retry. No all-India build is involved.

```sh
make doctor
make dev-up
make migrate
make fixtures
make validate
make dev-status
make dev-down
```

The default owned stack is `local` at `http://127.0.0.1:8790/`. Choose another
isolated stack with `DEV_NAME=example DEV_PORT=8791 DEV_BASE=/example/` on
`make dev-up`; provide the same `DEV_NAME` to subsequent commands. Names contain
only lowercase letters, digits and hyphens. Runtime files and private credentials
are under `.tools/dev/<name>/`; never commit or upload that directory. Existing
previews on 8765/8780/8784–8789 are separate resources and are not adopted.

`doctor` checks exact Go/Node/npm versions, Git, Compose, local Unix Docker,
at least 5 GB free on both the repository and target runtime filesystems, and
2 GB Docker VM memory. A runtime path that does not exist is measured at its
nearest existing ancestor before creating directories. Build preparation repeats
both disk checks before creating partial work. These are conservative
small-fixture admission minima, not rated production capacity. Unknown memory
or a remote/overridden Docker endpoint rejects. `--min-disk-bytes` and
`--min-memory-bytes` may raise these requirements for operator budgets; they
cannot lower them. Missing tools/resource deficits return nonzero with specific
remediation in the evidence report. Doctor does not install tools or start any
service. Only its new command evidence is written.

`dev-up` runs the locked npm installs, builds the three Go services and health
probe, creates a minimal operator image, builds the browser and starts the six
foundation services. Database/cache are private; the gateway is loopback only.
Every app/operator image resolves to a concrete Docker image ID, and every
third-party image has an exact digest. Build contexts contain only compiled
binaries and a Dockerfile. No raw data, source upload, private configuration or
repository directory is sent as an image build context.

Each stack has a random immutable ownership token and deterministic Compose
project name. Containers, networks and volumes carry that token. Commands
verify existing project resource labels before mutation and refuse unknown
resources, symlink runtime roots and concurrent commands. They never use global
prune, orphan removal or shared cleanup. Source documents and lockfiles are
preserved. The existing Compose template and Go database implementation remain
unchanged.

Startup does not migrate or seed. `migrate` explicitly runs operator bootstrap
then the embedded forward migrations. The private development operator DSN is
mounted only in a short-lived, read-only Go command container; serving services
never receive it. Migrations switch transactionally to `maps_migrator`, with
all W04 checksum/history/locking rules retained. This dedicated local bootstrap
is not a general repair command for an arbitrary or production database.

`fixtures` supplies the required explicit synthetic opt-in to the Go command.
The direct wrapper command requires `--synthetic`. The fixed synthetic rows
and their frozen projection hash are documented in [DATABASE.md](DATABASE.md).
Repeated fixtures preserve unrelated acknowledged state. No real source,
permission, release, graph or user account is created.

Compose health checks prove process liveness. `/readyz` remains typed 503 while
the product lacks admitted data and identity; infrastructure health never claims
a usable map. `validate` runs the actual local CI gates and retains its nested
report; it does not deploy or silently seed data. Commands have a 10-minute total
budget, bounded steps, and separate SIGTERM/process-group termination handling.
A cancelled operator job is removed by its exact name and ownership token, so
its DB connection cannot outlive the command. Partial preparation and data remain
available for retry. Inspect `last-command.json` and its evidence before resuming.

`dev-down` removes this stack's containers/networks, with a 10-second graceful
stop timeout. It never supplies `--volumes`; acknowledged database state and
private credentials survive. The cache is intentionally nonpersistent and is
not a source of acknowledged state. `dev-up` rebuilds/reuses the matching
artifacts and retained database volume. After a failed migration use the forward
recovery procedure in [DATABASE.md](DATABASE.md); ordinary shutdown is not reset.

Destructive reset is a separate explicit action. Obtain the exact owner token
from `make dev-status`, review the target stack, then run:

```sh
make dev-reset DEV_NAME=example CONFIRM_OWNER=<exact-owner-token>
```

An absent/wrong token fails without removing volumes. The reset command removes
only the verified owned stack and its data volume. Runtime configuration, private
credentials and all evidence remain; no unrelated resource is removed.

Every invocation creates an immutable directory in
`evidence/P03/lifecycle-commands/`, with actual argv, timestamps, exit codes,
stdout/stderr, input hashes, artifact hashes, status and scope. Passwords remain
in a private 0700 parent directory and are redacted from command output. Failed
and interrupted attempts are retained; a successful retry has its own evidence.
No missing step is treated as a passing invocation.

Reusable acceptance command:

```sh
make lifecycle-test
```

It runs the actual wrapper against a uniquely owned, capped, tiny disposable
stack; checks pinned resolution, explicit migrations/fixtures, a persisted area
revision/geometry, normal shutdown/restart, denied reset, interruption at a real
DB lock barrier and no orphan operator connection. It preserves an independent
sentinel volume and all pre-existing containers. Its final explicit reset cleans
only its own disposable fixture. Native integration setup and HTTP observations
are not browser E2E. Raised resource requirements test measured admission without
physically filling disk or exhausting RAM. Ready identity/data recovery, future
auth redirects, rendered product journeys, physical devices and production
acceptance retain their separate gates. The additional `make resource-test`
uses real bounded tmpfs/cgroup failures; see [RESOURCES.md](RESOURCES.md) for
exact scope, recovery and safety bounds.
