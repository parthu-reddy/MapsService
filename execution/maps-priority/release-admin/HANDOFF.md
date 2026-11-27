# release-admin batch — handoff checkpoint (27 November 2026)

**State (27 November 2026, after the evidence runs):** P13-T028 and P15-T024 **passed** on fresh owned stacks;
receipts `evidence/P13/scenarios/P13-T028/release-admin/manifest.json` and
`evidence/P15/scenarios/P15-T024/release-admin/manifest.json` pass `audit_manifest`. Ledger 478/507, 29 open (+2).
`acceptance_batch.py --finish` exits 2 (`finish-2.json`): P13-T025 is unfinished (below) and P15-T002 belongs to the
separate supply-chain session. `production_ready=false`.

- Product changes: `internal/edge/releases.go`, `internal/releaseadmin`, `internal/machinecredentials`,
  `cmd/maps-machine-credential`, edge wiring/deploy env; ApiGateway `b0bd345` (admin routes) and `fa19d80` (public map
  data CORS `*` for independent clients — the drill found every second origin refused with 403, CP-077), both pushed
  with PR 4 comments.
- Guard proofs: `mutations-edge-5` 11/11, `mutations-gateway-1` 5/5, `mutations-gateway-2` 2/2; runs 1–4 of the edge
  spec are kept (two non-compiling mutants, one weak bundle case, one missing foreign-Origin case).
- Runs: stack 1 (gateway b0bd345) P13-T028 passed 310, P15-T024 first run failed on the CORS defect; stack 2 (fa19d80)
  hosting iterations 2–8 kept in `logs/`, final runs in `final/` (P13-T028 310 checks, P15-T024 145 checks). Both stacks
  torn down (`logs/cleanup-stack*.json`, nothing left).
- Six earlier receipts pinned files this batch changed (and P13-T015 also a pre-existing `docs/testing/AUTOMATION.md`
  change from `78f6065a9`); rebound with `bind_receipt_inputs.py` (`logs/bind-1.json`); all 139 passed rows audit clean.
- Gates: `make contracts-check` and `make contracts-test` exit 0; `tests/foundation` 86 OK, `tests/maintenance` 75 OK.
- Pitfalls applied: CP-037, CP-046, CP-048, CP-049, CP-050, CP-062, CP-066 (recurrence recorded), CP-073, CP-074;
  new CP-077.

### P13-T025 — exact remaining work (not started in code)

Original: warm public/private caches for S1, revoke a grant while S2 activates, switch, roll back and replay the same
URLs/IDs with several actors and old cache keys; release and authorisation revision must be in cache identity and no
stale/private/withdrawn response may be revived. Code facts checked 27 November 2026:
- `GET /api/v1/capabilities` (`internal/edge/handler.go:53`) always answers `release: null` and every feature
  `DATA_RELEASE_UNAVAILABLE`; nothing reads `platform.release_active`.
- `internal/publicmaps` serves exactly one snapshot whose revision is the SHA-256 of its `manifest.json`;
  `internal/mapassets` derives its revision from its manifest plus the TileJSON URL. Neither follows a release pointer.
- `releases.Store.Current` (`internal/releases/store.go:354`) returns the active snapshot; the release-admin edge mount
  (P13-T028) moves it.
Steps: (1) bind the advertised public release to `Store.Current` — capabilities and style/TileJSON URLs per active
release, with the public snapshot/asset revision being an artifact payload of that release, and maps-public serving
every retained release's immutable URLs; (2) put release SHA and the caller's authorisation revision into the private
delivery cache identity (`internal/delivery/handler.go` page/serve), rechecking grants before projection; (3) unit tests
plus mutation specs for both; (4) a drill on one fresh owned stack using `admin.py`'s release helpers: warm S1 in the
`render.mjs` renderer and with private reads from several actors, revoke a grant during the S2 switch, roll back, and
replay old URLs and cache keys. Then record with `harness/record.py` (add P13-T025 to `SCENARIOS`).

## Next steps, in dependency order

1. **Done:** batch frozen by `prepare_plan.py`; preflight valid. Copy `nine-resilience/prepare_plan.py` here with this batch's
   `TARGETS` and paths, write `PLAN.json` and `BASELINE-LEDGER.json`, point `execution/CURRENT-BATCH.json` at it, and
   run `python3 scripts/testing/acceptance_batch.py --plan execution/CURRENT-BATCH.json` (expect `preflight_valid`).
2. **P13-T028 product mount (Go edge).** Add `internal/edge/releases.go`, composed like `HandlerWithRouting`:
   - Release set: `POST /api/v1/releases/candidates` (Prepare; body is the strict `releases.Manifest`),
     `POST /api/v1/releases/candidates/{sha}/review` (admit/reject, expected revision, evidence hash),
     `POST /api/v1/releases/active` (publish or revert, expected active revision). Idempotency key required.
   - Layer catalogue: Create (import), Enqueue/StepJob/ResolveReview (admin jobs), Review, Switch/revert, plus the
     existing GET `catalogue.Handler`.
   - Every route goes through `auth.GuardBody`, with identity from `auth.Resolve`. The stores already enforce
     editor/publisher roles, MFA for publishers, separation from the owner, expected revisions and audit actor
     (`platform.release_events.actor_*`). Map `ErrGate`/`ErrInput`/`ErrQuota`/stale to fixed codes, and answer an
     unknown hash the same way as a candidate the caller cannot see (CP-049).
   - Decide `Store.Engineering` from configuration. The owned stack registers synthetic artifacts, so name that
     explicitly in the edge config rather than inferring it.
   - Extend `TestEdgeRouteTablesCoverEveryMountedRoute` and the composition oracle tables (CP-062). Add mutation
     specs beside the tests (publisher MFA check dropped, owner-separation dropped, expected revision ignored, unknown
     field accepted in the manifest) and run `scripts/testing/mutate.py` (CP-066).
3. **ApiGateway** (`MapsDependenciesClones.nosync/ApiGateway`, branch `codex/maps-production-integration`): add the
   private routes above to `MapsRoutes.classify` (non-public, POST/GET only), with tests. Follow
   `docs/implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md`: test the commit on the owned stack, push, and post
   the PR conversation comment.
4. **P13-T028 drill** on one fresh owned stack (`p15-t005-derivatives/harness/stack.py` supplies the MFA publisher;
   `next-java-combined-runtime/harness/runtime.py` supplies actors). Cover anonymous, viewer, editor (owner),
   a second editor, MFA publisher, a publisher without MFA, and operator. Call every endpoint directly and through
   Caddy. Forge `X-Maps-*` and role headers, path variants (`/maps-service/`, encoded slashes), a manifest with
   `path`/`url`/unknown fields, and an unregistered or ineligible artifact hash. Assert the active pointer, release
   events and audit actor in SQL after each refusal.
5. **P13-T025:** make the advertised public release follow `platform.release_active` (capabilities/style URL per
   release; architecture §"Cache and tile security": "activate a different release URL"). Then warm S1 in the
   browser renderer, revoke a grant during the S2 activation, switch, roll back, and replay old cache keys with
   several actors.
6. **P15-T024** (after step 2, sharing the owned stack): add an operator rotation/revocation path for the internal
   worker credential (`spatial.machine_credentials`, `internal/delivery/jobs.go:280`). A new credential overlaps the
   old one for a bounded window; revocation takes effect on the next request. Then, from an independent second origin,
   render style/TileJSON/XYZ/glyph/sprite/range assets and check MIME, CORS, encoding, cache, 206 and 304. Exceed
   the public quota. Use the revoked and the rotated-out worker credential against private, resource and machine
   routes (CP-049: same answer as an unknown credential).
7. **P15-T002** (independent, can run in parallel): start from the five images with mandatory findings in
   `evidence/acceptance/supply-chain/20261101T115457.815110Z/completed-inventory/report.json`. Try newer or minimal
   bases, rebuild, rescan with the same scanner gate, and record per-image results plus an immutable AMD64 digest set
   with a functional architecture check. Report the remaining findings; never waive them.
8. **Last:** record receipts (CP-048), then run `--finish`, reconcile ledger/checkpoint/`PROGRESS.md`/checklists, and run
   `make contracts-test`, `make contracts-check`, `tests/foundation`, `tests/maintenance`.
