# Phase 3 checklist

- [x] Build helpers reused by import from `scripts/dev/local_identity_stack.py` (not moved: nine receipts pin its
      bytes). `stack.py` points the helpers' failure log at `.tools/deploy/oracle-staging`.
- [x] `deploy/java-integration.json` updated in place: ApiGateway `fa19d80a…`, IdentityService `60793156…`,
      Deployment `b066ead8…` (integration-branch tips, `git ls-remote` 2026-12-01). `test_production_deploy` still
      runs (does not skip): 20 tests OK.
- [x] `stack.py build` with input hashing and `images.json`. First build: 3 images in 1 min 49 s
      (`images/20261201T070002Z-build.json`). Second build: `built: []`, all reused (`20261201T070007Z-build.json`).
- [x] First `push` (single `docker save | ssh docker load` stream) **failed** after 14 min 45 s with a local broken pipe.
      The server's load chain was still waiting, with no disconnect logged. The orphaned server processes were stopped
      and nothing was loaded. Kept as the first failure (`push.log` output in the session; no receipt, because the
      exception escaped before the receipt step).
- [x] Push redesigned: compress once to the outbox, 64 MiB chunks skipped when already present, 5 attempts per chunk,
      server-side whole-digest verify then load and cleanup, SSH keepalives.
- [x] Unit tests: `tests/deploy/test_stack_images.py` (Java inputs/dirty/ancestry, missing calculation, check naming,
      pins, compose image coverage, resumable upload skip/retry/give-up). Suite: 24 tests OK. Mutations seen red:
      `missing()` always empty (2 failures); chunk skip disabled (2 failures).
- [x] Second `push` (`images/20261201T074551Z-push.json`): 539 MB compressed (306 MB local images, 233 MB PostGIS),
      **6 dropped chunk connections recovered by retry**; registry pulls for Redis (Caddy was already present); 14/14 checks.
- [x] `push --expect-noop`: `would_send: []`, exit 0. Outbox and `/opt/maps/incoming` are empty.
- [x] Guard: removed Redis on the server; `--check` failed exactly `present:` and `platform:MAPS_LOCAL_IDENTITY_CACHE_IMAGE`;
      `--expect-noop` exit 1; `push` pulled only that image (`20261201T074629Z-push.json`); `--expect-noop` exit 0.
- [x] Verified on the server that compose's PostGIS reference (`mapsservice/postgis:…@sha256:<image id>`) resolves
      after `docker load` (`present:MAPS_POSTGIS_IMAGE`).
