# release-admin batch — handoff checkpoint (27 November 2026)

**State:** selection reviewed (`PREFLIGHT.md`); batch frozen (`PLAN.json`, `execution/CURRENT-BATCH.json`), preflight `preflight_valid` (`preflight.json`), no code changed, no original
procedure closed. Counts unchanged: 476/507, 31 open. The user answered all five questions the same day (see `PREFLIGHT.md`). Targets: P13-T028, P13-T025, P15-T024, and
an attempt at P15-T002.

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
