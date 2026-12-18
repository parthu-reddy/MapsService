# Phase 2: wire the cap into the proxy

## Current state (read in source)

- **Live Caddyfile:** `deploy/Caddyfile.cloudflare` is the one that is rendered to `${MAPS_RUNTIME_DIR}/Caddyfile` and
  mounted read-only into the proxy. `deploy/Caddyfile.production.example` mirrors it.
- **Routing:** `@gateway` (`^/(?:api/|terrain/|(?:public|assets)/[0-9a-f]{64}/)`) goes to `reverse_proxy gateway:8080`.
  The web app and closed paths are served by the proxy itself.
- **Guards:** `tests/deploy/test_public_ingress.Cloudflare.test_caddyfile_ingress_invariants` and the contract fixture
  that runs the production client-ip directives.

## Design

- Add a global `order maps_admission before reverse_proxy` to both Caddyfiles.
- Inside `handle @gateway`, split the classes with named matchers:
  - `@tiles path_regexp ^/(?:terrain/|(?:public|assets)/[0-9a-f]{64}/)` → `maps_admission tiles { active 96; queued 96;
    wait 100ms; code PROXY_TILE_BUSY }`;
  - `@api path ^/api/*` → `maps_admission api { active 48; queued 48; wait 100ms; code PROXY_API_BUSY }`.
  - Every gateway request falls in exactly one class.
- **Bounds:** they come from README.md's measured peaks, and a deploy test asserts them. The test computes the 1x
  peaks from the two named runs' rows when present, and otherwise from the values recorded in README.md. Tuning
  after a calibration changes the Caddyfile and this test together, never the frozen validation.md.
- **Docs:**
  - TELEMETRY.md gains a "Proxy load shedding" section.
  - The refusal codes are listed beside TILE_BUSY wherever the error-code list lives.
  - COMMON-PITFALLS gains an entry for admission behind a starved front path: refusals queue with everything else,
    so shed at the first hop.
  - DECISIONS gains T21.
