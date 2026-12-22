# Phase 3: build only the images whose inputs changed

**Goal.** A change to the web app or one Go service no longer rebuilds Valhalla, Nominatim, PostGIS, Planetiler or the gateway.

## Evidence

- In run 51022069134 the longest chain was Valhalla (127 s to build, 35 s to join). Then came the gateway 140 s, PostGIS 133 s and Nominatim 121 s. The Go images
  took 93 s together.
- Go binaries carry the commit they were built from, and system packages are upgraded at build time. So **every rebuild gets a new digest even when nothing
  changed**, and a new digest restarts that service.
- The Go programs share little: of 74 internal packages, `maps-assets` uses 3, `maps-public` 5, `maps-spatial` 7, `maps-edge` 40.

## Design

1. **`scripts/deploy/image_inputs.py`** computes one SHA-256 per image over everything that decides its content:
   - its Dockerfile and every file it copies;
   - for Go images, the source and embedded files of every non-standard package from `go list -deps` for the target platform, `go.mod`, `go.sum`, the Go version and
     the build flags;
   - for the gateway, the pinned ApiGateway and Deployment commits;
   - the build steps themselves, so a changed recipe rebuilds.
2. **The pin records it.** Each file in `deploy/pins/` gains `_INPUTS` and `_BUILT` (UTC). `pins.py` requires both. `_SOURCE` still names the commit the image was
   really built from.
3. **The `gate` job decides** which images to build, and prints why for each. An image is built when its fingerprint differs, when a refresh is due (D2: older than
   7 days for images that carry system packages), when the scan named it, or when asked by hand.
4. **An unchanged image keeps its pin byte for byte.** Before keeping it, the job confirms the digest still exists in the registry.
5. **The pins job fails closed.** It writes a pin only for a job that succeeded with a digest, and keeps one only when `gate` declared that image unchanged. A
   planned build that was skipped, cancelled or failed stops the run.
6. **One push step.** The bounded push with one retry is copied for every image. It becomes one local action, which also makes the workflow much shorter.

**Risks.** A missing input would ship old code while reporting success, the worst failure in this plan. So completeness is tested by changing each kind of input and
watching the fingerprint change, and Opus owns the rule. Syncing pins also rewrites two Go files in `internal/nationaltiles`; Opus checks which programs that rebuilds.
