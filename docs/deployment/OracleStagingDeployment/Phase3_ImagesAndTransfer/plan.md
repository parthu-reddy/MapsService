# Phase 3 — Images and transfer

**Goal:** build every image once on the Mac (arm64, same as the server) and transfer only images the server lacks.

## Design

1. **One build path, no duplicate.** `scripts/deploy/stack.py` imports `maps_image`, `java_image` and `REDIS` from
   `scripts/dev/local_identity_stack.py`, the local proof of these deploy files (CP-045). *Changed from "move them"
   on 1 December: nine acceptance receipts pin that file's bytes, so moving the functions would have forced a receipt
   rebind for no behavioural gain.* The only adaptation is pointing the module's failure-log directory at this
   target's runtime directory.
2. **Image manifest.** `scripts/deploy/stack.py build` produces `.tools/deploy/oracle-staging/images.json`, which maps
   each compose variable to an image ID and its inputs:
   - `MAPS_APP_IMAGE`: Go binaries built from the current commit with the pinned toolchain, `GOOS=linux GOARCH=arm64`.
   - `MAPS_GATEWAY_IMAGE` and `MAPS_LOCAL_IDENTITY_IMAGE`: from the Java clones under
     `/Users/parthureddy/Documents/MapsDependenciesClones.nosync/` on `codex/maps-production-integration`. The script
     records each commit and refuses a dirty tree. `deploy/java-integration.json` still pins ApiGateway `338ab266…`, but
     the latest passing stack (the release-admin harness, 27 November) ran `fa19d80`, which carries the release-admin
     routes and the public-map cross-origin fix (CP-077). Update the pin in place to the reviewed integration-branch
     head (`fa19d80` or a descendant) and add the IdentityService commit, in the same change as `stack.py build`. The
     build refuses a gateway commit that does not descend from the pin.
   - `MAPS_PUBLIC_IMAGE`, `MAPS_ASSETS_IMAGE` (Phase 6), and the pinned third-party images from
     `config/toolchain/stack-images.json` plus Redis and Martin.

   Inputs are hashed (source tree hash, toolchain version, Dockerfile bytes). When the inputs are unchanged, `build`
   reuses the recorded image ID and builds nothing.
3. **Transfer (resumable).** `stack.py push` inspects every compose reference on the server and acts only on the
   missing ones.
   - Missing local builds are saved as one `docker save` of their `maps-staging/<name>:<id12>` tags (so layers shared
     by the two Java images are sent once) and compressed once into `.tools/deploy/oracle-staging/outbox/<key>.tar.zst`.
     The PostGIS archive is compressed the same way after its pinned SHA-256 is checked.
   - Each bundle is uploaded in 64 MiB chunks to `/opt/maps/incoming/<sha256>/`. A chunk the server already holds with
     the right SHA-256 is never resent. Each chunk is retried up to 5 times with backoff, and rerunning `push` after any
     failure continues from the last good chunk.
   - The server reassembles the bundle, verifies the whole SHA-256, `docker load`s it, then deletes the upload. The
     local bundle is deleted after a successful load.
   - SSH uses `ServerAliveInterval=15`/`CountMax=4`, so a dead path fails within about a minute.

   *Changed on 1 December after the first push failed.* A single 15-minute `docker save | zstd | ssh docker load`
   stream died with a local broken pipe. The server's `docker load` chain was still waiting 15 minutes later, with no
   disconnect logged, which is consistent with a dropped network path. The SSH client's error was discarded, so that
   cause is not proven. The orphaned server processes were stopped.
4. **Receipt:** `evidence/deploy/oracle-staging/images/<UTC>.json` holds the manifest hash, which IDs were sent or
   skipped, the bytes sent and the elapsed time.

## Decisions

- Building on the server was rejected. It would need Go, Maven, a JDK and Node there, and the clones; the Mac already
  builds these exact images for the local stack.
- Dependency clones: AGENTS.md requires them under `MapsDependenciesClones.nosync`. The build uses
  `release-admin-java/{ApiGateway,IdentityService,Deployment}`, which are clean and at the integration-branch tips
  (checked with `git ls-remote` on 1 December). It never reads the `Food Delivery.nosync` working trees.
- The Java Dockerfiles use the mutable `eclipse-temurin:21-jre-jammy` base. The deployed image is pinned by its built
  image ID, and a rebuild after the base moves produces a new ID. Pinning the base by digest is a Java-repository change
  for the integration branch, recorded as a follow-up, not done here.
