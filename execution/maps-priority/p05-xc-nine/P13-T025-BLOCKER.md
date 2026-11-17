# P13-T025 prerequisite check (17 November 2026)

P13-T025 stays open. The original procedure needs warm S1 public and private
caches, a grant revoked while S2 activates, and replays after cutover, through a
pinned release and after rollback. Its work packages are P13-W03 and P13-W06.

## What was checked

| Check | Method | Result |
| --- | --- | --- |
| Work package state | `docs/implementation-plan/PLAN-TRACKER.json` | P13-W03 `in_progress`; P13-W06 `planned` (depends on P13-W02, W03, W04, W05). |
| Release activation in the Java/Go composition | Service list in the reused `stack.py` harness and `deploy/compose.json` | The composition runs `edge`, `gateway`, `identity`, `public`, `assets`, `martin`, `spatial`, `routing` and analyses. No `maps-release` service. |
| Public snapshot host | `internal/publicmaps/hosting.go` package comment | "It has no identity, private-resource, source-admission or release-activation operation." One snapshot per process. |
| Release host | `cmd/maps-release` → `internal/releasestartup` → `releasepool.Lease.Serve` | Public operations only: "It deliberately does not support streams, redirects or private resources." |
| Deployed binaries | `go list -deps` of `cmd/maps-edge`, `cmd/maps-public`, `cmd/maps-graph` and `cmd/maps-discovery` | 0 dependencies on `internal/releasepool` or `internal/releasestartup`. |

The release switch, retention and drain are implemented and tested in the native
release pool (P13-T012). No deployed service serves private resources under a
release with current Java grants. Without that service, the procedure cannot
switch release or replay old cache keys for private responses on the required
composition (CP-046). This is not a missing input from the user.

## Affected criteria

Every P13-T025 precondition, step and assertion: `preconditions:0`,
`steps:0`, `expected:0`, `expected:1` and `expected:2`.

## Exact next work

1. Complete P13-W03 and P13-W06. Add a release-pinned private projection path
   (or a release-aware cache key on the existing edge projection) to a deployed
   service. That path must recheck current Java and Maps grants before projection.
2. Add `maps-release` with two tiny admitted synthetic releases (S1, S2) to the
   owned Java/Go review composition, behind the Gateway.
3. Extend the shared actor spec: warm S1 public and private responses, revoke a
   grant during S2 activation, then replay the same URLs, IDs and ETags. Do this
   after cutover, under a pinned S1 and after rollback.
