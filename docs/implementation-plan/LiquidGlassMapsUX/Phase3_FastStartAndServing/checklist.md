# Phase 3 checklist

Pitfalls: CP-027, CP-028, CP-095, CP-102, CP-111, CP-124, CP-126.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [ ] **P3.1 · Opus** (after P1.7): Fix the startup document's schema in `contracts/openapi/maps-v1.json` and write the
      failing Go tests: all sections, ETag and 304, follows a release switch, at most 16 KiB, same refusal codes,
      identical shape from all three servers.
- [ ] **P3.2 · Sonnet** (after P3.1): Implement the shared Go function and use it in the three servers.
      `make contracts-test`.
- [ ] **P3.3 · Sonnet** (after P3.4): Remove the two deleted names from the gateway's `release-discovery` pattern on
      `codex/maps-production-integration`, with tests. Opus opens the PR in P3.9. Deploy order: Maps first, then the
      gateway.
- [ ] **P3.4 · Sonnet** (after P3.2): Client: one `startup()` replaces `publicStartup`, `attachNational` and the
      `capabilities` call. Move the validators, do not copy them. Move every other reader listed in plan §3.1, then delete
      the `search-options.json` and `attribution.json` routes. **Keep `v1/context` and `v1/sets/`.**
- [ ] **P3.5 · Opus** (after P3.4): Replace the asset pre-pass with the `verified://` handler, drop `cache:'reload'`,
      and rewrite the `tests/map/assets.test.mjs` cases: only checked bytes are delivered (style, sprite, glyph, font),
      one download each, one forced retry on a mismatch.
- [ ] **P3.6 · Sonnet** (after P3.5): Preconnect, preload the MapLibre worker, and load the editor and private tools
      with `React.lazy`.
- [ ] **P3.7 · Sonnet** (after P1.7): Compress web files at image build and serve them precompressed; keep gzip copies
      in the assets service. Change both Caddyfiles and their tests together.
- [ ] **P3.8 · Sonnet** (after P3.6, P3.7): Startup logs on client and server, `budgets.json`, and the `phase3` checks
      with planted defects.
- [ ] **P3.9 · Opus** (after P3.3, P3.8): Review, especially the integrity path. Run affected suites, commit, then hand
      `ship-to-staging` to a Sonnet agent. Measure on staging and judge the budgets. `PROGRESS.md` and lessons.
