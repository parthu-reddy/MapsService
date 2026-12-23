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
2. **The pin records it.** Each file in `deploy/pins/` gains `_COMMIT`, `_INPUTS` and `_BUILT` (UTC). `pins.py` requires all three. `_SOURCE` still names the commit the image was
   really built from.
3. **The `gate` job decides** which images to build, and prints why for each. An image is built when its fingerprint differs, when a refresh is due (D2: older than
   7 days for images that carry system packages), when the scan named it, or when asked by hand.
4. **An unchanged image keeps its pin byte for byte.** Before keeping it, the job confirms the digest still exists in the registry.
5. **The pins job fails closed.** It writes a pin only for a job that succeeded with a digest, and keeps one only when `gate` declared that image unchanged. A
   planned build that was skipped, cancelled or failed stops the run.
6. **One push step.** The bounded push with one retry is copied for every image. It becomes one local action, which also makes the workflow much shorter.

## The input rule (P3.1, decided 22 December from the source)

Everything is read from one commit with `git ls-tree`/`git show`, never the working folder, so a fingerprint can be recomputed from `_SOURCE` later.
`config/deploy/images.json` lists every image once: Dockerfile, context, Go commands, platforms, time limit, and whether it carries system packages. The
fingerprint and the workflow both read it, so a recipe cannot change without the fingerprint changing.

| Image | Inputs besides its own `images.json` entry, its Dockerfile and `.github/actions/push-image` |
| --- | --- |
| `app` (edge, spatial, routing, probe), `tools` (maps-db), `public`, `assets`, `release` | `go.mod`, `go.sum`, the Go version and flags (in `images.json`), and the main-module packages each command reaches |
| `caddy` | `proxy/go.mod`, `proxy/go.sum`, `proxy/admission/**`, `proxy/cmd/**` |
| `postgis` | `deploy/postgis/**` |
| `cache`, `redis`, `nominatim`, `planetiler`, `valhalla` (two platforms) | nothing more: base images and downloads are pinned inside the Dockerfile |
| `gateway` | the ApiGateway and Deployment commits in `deploy/java-integration.json` |
| `martin` | its `linux/arm64` reference in `config/technology/P02-candidates.json` |

- **Go packages are found without Go.** Imports are read from every non-test `.go` file whatever its build tags, and every tracked non-test file under a reached
  package's folder counts, embedded or not. That can only list too much, never too little, and takes milliseconds, so the Mac can use it too. A test in the `go`
  group compares it with `go list -deps` for `linux/arm64` and fails if Go reaches a file the rule does not.
- `go.work`, `vendor/`, a local `replace`, cgo or a Dockerfile `COPY` outside the listed inputs stop the script with an error: the rule would not cover them.
- **Pins do not cause builds.** The two generated files in `internal/nationaltiles` are reached by none of the eight served commands (checked with `go list`).
- **System packages.** All images except the five Go ones and `martin` install or inherit distribution packages, so they are rebuilt when `_BUILT` is older than
  the refresh age. It is one setting in `images.json`, 7 days unless the user chooses otherwise (D2).
- **The gateway's commit does not cover all of it.** ApiGateway's Dockerfile names its base image without a digest, and its parent POM is a snapshot. Decided: a
  newer base or shared library reaches the gateway when its pinned commit moves, at the refresh age, or when a build is asked for by hand.
- **Measured over the last 20 publishes:** 43 image changes against 300 builds. The seven third-party images changed 0 times.
- **How it runs (P3.5, `scripts/deploy/publish_plan.py`).** `gate` writes the plan: what is built and why, each tag and source, every pin as it was, and the time.
  One matrix job builds every planned Dockerfile image, one runner for each image and platform; `gateway` (so its Java tokens reach no other build) and `mirror` have
  jobs of their own; `join` makes Valhalla's index. Each hands over a digest as an artifact, and `settle` requires exactly the planned ones before it writes any pin.
- **`_BUILT` is the plan's time.** A later job of an old run that is started again cannot make an image look newer, and is refused once any pin has moved.
- Go images keep a compile cache for each `go.sum`; the provenance check on every binary stays.

**Risks.** A missing input would ship old code while reporting success, the worst failure in this plan. So completeness is tested by changing each kind of input and
watching the fingerprint change, and Opus owns the rule. Syncing pins also rewrites two Go files in `internal/nationaltiles`; Opus checks which programs that rebuilds.
