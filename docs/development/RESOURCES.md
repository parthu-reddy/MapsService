# Bounded resource failure acceptance

Run `make resource-test` from the repository root with the existing pinned
macOS arm64 Go SDK and local Docker. It uses the locally present, digest-pinned
P02 arm64 Python-capable fixture image with `--pull never`. No new engine
version, image pull, privileged mount or shared resource configuration is needed.

Doctor checks at least 5,000,000,000 free bytes on the repository and runtime
filesystems, plus 2,000,000,000 bytes of Docker VM memory. Build preparation
checks the target filesystem again before directory creation, since a runtime
mount may have less space than the repository. Unknown/missing resource evidence
is not admission. These are tiny development admission budgets, not national
capacity estimates. Use the retained doctor report's path, available bytes,
required bytes and remediation to identify the affected filesystem.

The resource probe runs these native integration checks:

- Start an owned 8 MiB tmpfs with a 64 MiB memory/swap cap and invoke the real
  build-preparation entry point. Its disk check must name the runtime deficit
  and required bytes before creating the runtime or starting any build.
- Compile the current Go edge for Linux arm64, then stage its real artifact
  into that filesystem. An actual ENOSPC must retain a nonempty partial artifact
  and the independent acknowledged checkpoint.
- Run a synthetic allocation child with a 64 MiB cgroup limit and equal swap
  limit. Docker must report `OOMKilled=true` and exit 137; an arbitrary killed
  process or mocked exit code cannot pass. The allocator has a finite 192 MiB
  request ceiling and the supervisor has a 30-second timeout. This exercises
  the supervisor's real child-failure path, not a Go compiler OOM or whole-VM
  exhaustion. Actual resource settings and raw kernel/container state are retained.
- Retry the identical artifact-staging operation with 32 MiB tmpfs and 128 MiB
  memory/swap limits, using the same persistent volume and checkpoint. The
  resulting SHA-256 must match the original compiled artifact without reset.
- Verify an independent read-only sentinel volume, original specifications,
  dependency locks and every pre-existing container remain unchanged/present.

Containers have no network, published ports, extra capabilities or Docker socket;
their root/source filesystems are read-only. At most the two small staging
fixtures coexist; the OOM child is a separate stopped fixture. Unique ownership
labels are inspected before cleanup. Only the probe's containers/volumes are
removed. The source subset and real compiled artifact remain in its ignored
`.tools/P03/resource-constraints/<run>/` directory. Command output, constraints,
input and artifact hashes remain in `evidence/P03/resource-constraints/<run>/`.
Original failures and later runs are separate immutable evidence.

After a development resource failure, inspect the retained command evidence and
`last-command.json`; increase the affected resource or free disposable space,
then rerun the same command with the same stack name. Keep acknowledged volumes,
private configuration, source uploads and partial work. `dev-down` preserves
data; `dev-reset` remains a separately confirmed destructive operation. A
filesystem that cannot even write evidence/owner records may require operator
recovery; this bounded probe does not fill the host evidence filesystem.

`make lifecycle-test` separately exercises complete actual development boot,
migrations/fixtures, acknowledged geometry persistence and normal restart.
These native fixtures do not establish source admission, usable identity/data,
whole-VM or host-disk failure recovery, browser journeys, physical-device
compatibility or production capacity. No UI changed in this continuation.
