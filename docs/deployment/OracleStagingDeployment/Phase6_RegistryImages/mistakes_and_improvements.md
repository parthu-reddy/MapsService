# Phase 6: mistakes and improvements (observed 1 December 2026)

- **A pinned Java commit was not a reproducible build.** IdentityService `60793156` takes `common-*` as `1.0-SNAPSHOT`.
  The snapshot published on 24 November added an audit action, so its committed `openapi.json` failed
  `OpenApiGenerationTest` in CI, although it had passed on the Mac against an older `~/.m2`. Now, before dispatching,
  compare each Java pin with its repository's main and the library publish times (CP-085).
- **I called a CI-only failure a flake, twice, before it was understood.** The gateway overflow test failed on every arm
  runner run. First I said "timing flake" and retried. Then I said "the edge never got the request", from a thread dump I
  had read only to its 60th line. Then I built a fix on that wrong reading, and it failed 3/3 on the runner. The cause
  was found only when the runner run recorded every exception type the fixture could raise: try-with-resources turned
  the expected `IOException` into `IllegalArgumentException` (self-suppression). A local reproduction with matched CPU
  count and hosts file did not reproduce it. Now: instrument on the runner that fails, and read the whole output before
  concluding.
- **A wrong diagnostic workflow cost a run.** An unquoted `run:` line containing `Tests run: 11` was invalid YAML; GitHub
  ended the run with no jobs. Parse a workflow with the YAML loader before pushing it.
- **An image-in-use check compared the wrong fields.** `docker ps --format {{.Image}}` gives references, not IDs, so the
  first listing marked running images "unused". Nothing was removed from it. The removal used `docker inspect
  {{.Image}}` per container, and checked each ID again just before `rmi`.
- **What worked:**
  - the publish gate (main only, foundation passed) and the pins check stopped both failed runs from writing pins;
  - the pull-only login kept the token out of the agent's hands, and the push refusal was verified, not assumed;
  - every guard was mutated, watched fail, then reverted.
