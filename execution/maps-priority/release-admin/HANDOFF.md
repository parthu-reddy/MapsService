# release-admin batch — handoff checkpoint (27 November 2026)

**State (27 November 2026, after the P13-T025 run):** P13-T028, P13-T025 and P15-T024 **passed** on fresh owned stacks;
receipts `evidence/P13/scenarios/{P13-T028,P13-T025}/release-admin/manifest.json` and
`evidence/P15/scenarios/P15-T024/release-admin/manifest.json` pass `audit_manifest`. Ledger 479/507, 28 open (+3).
`acceptance_batch.py --finish` exits 2 (`finish-5.json`; again on 30 November, `finish-6.json`): only P15-T002 is open, and it belongs to the separate
supply-chain session. `production_ready=false`.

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

### P13-T025 — done (27 November 2026)

Product (commit `6e4602308`):
- `releases.Store.Current` now carries `Public` (`internal/releases/public.go`). These are the tiles and style revisions
  named by the active release's pinned `tiles`/`style` artifact payloads.
- `GET /api/v1/capabilities` follows the active release on the release-admin mount. It returns release, revision and
  per-release TileJSON/style URLs; `PUBLIC_MAP_UNBOUND` when the payloads don't name a map; 503 when the pointer can't
  be read. The OpenAPI `Capabilities`/`Capability` schemas, the generated web types and `isCapabilities` were updated
  together.
- `maps-public` and `maps-assets` serve up to three retained release snapshots/bundles at their own immutable URLs.
- The private resource cache key binds release SHA and revision, issuer, subject, resource revision/epoch/visibility/
  publication, view and tile. It is computed inside `Store.Apply`, after the grant recheck. `If-None-Match` answers 304
  only for the current key, and page cursors carry the release context.

Guard proofs:
- `mutations-cache-1`: 22/22 killed on target (`internal/delivery/release_cache_mutations.json`).

Drill (commits `ee18b6398`, `ecfb8ca7c`):
- `harness/cache_stack.py`, `harness/cache.py`, `harness/cache_render.mjs`.
- Stack run 1 failed on a module-name collision. The importlib fix is `ecfb8ca7c`; the first failure is kept at
  `logs/p13t025-stack-up-1.out`.
- Run 1 passed 335 checks in 28.3 s (`final/P13-T025-*`, `logs/P13-T025-render-*.png`). Pointer revisions 2→7 covered
  S1, S2 (activated during a concurrent revoke and withdrawal), rollback, an S3 that reuses S1's map, and the
  withdrawal. 33 distinct keys were issued, and each render fetched only its own release's revisions. The revoked
  actor, anonymous and withdrawn replays answered like an unknown ID (CP-049). Old cursors were refused and old keys
  never got 304.
- Stack torn down: `logs/cleanup-p13t025.json`, nothing left.

Receipts:
- 35 earlier receipts pinned files this change touched and were rebound with `bind_receipt_inputs.py`
  (`logs/p13t025-bind-receipts*.txt`). The 18 single-path calls that succeeded stand. The other single-path calls were
  refused because each receipt still failed on its remaining paths; they were then rebound whole.
- P06-T027's first whole-receipt call was refused with "File changed while hashing" on its own new snapshot. The cause
  is not established. The retry passed (`logs/p13t025-bind-p06t027-retry.txt`).
- `harness/rebind_ledger.py` audits the whole ledger. On 27 November 75 passed receipts were clean and 65 were queued:
  they also reported `archive_disconnected_or_identity_changed` while `/Volumes/Parthu` was unmounted, and
  `bind_receipt_inputs.py` refuses a receipt that still fails audit (`logs/p13t025-ledger-audit-2.json`).
- 30 November, with the drive mounted, two mistakes were made and reverted. Two invocations meant only as checks
  (reasons "dry" and "x") rebound the 58 receipts, because the script then had no audit-only mode. Each time, the
  changed tracked receipts and plans were restored with `git checkout`, and the 234 untracked snapshot and `.previous`
  files listed in that run's own output were removed. Nothing had been committed. `--check` (audit only) was then
  added.
- `--check` then found 82 clean; the 7 archive-only receipts were already clean once the drive was mounted. 58 receipts
  would be rebound, every mismatch on a P13-T025 path (`logs/p13t025-ledger-audit-3-check.json`).
- The real run rebound 58 with 0 refused (`logs/p13t025-ledger-audit-4-rebind.json`). The final `--check` found 140/140
  clean (`logs/p13t025-ledger-audit-5-check.json`).

Gates:
- `make contracts-test` and `make contracts-check` exit 0. `tests/foundation` 86 OK, `tests/maintenance` 75 OK.
- `go test ./internal/... ./cmd/...`, `tsc --noEmit` and `tests/map/*.test.mjs` pass.

Pitfalls applied: CP-037, CP-048, CP-049, CP-062, CP-066, CP-073, CP-074, CP-077.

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
5. **Done — P13-T025:** make the advertised public release follow `platform.release_active` (capabilities/style URL per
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
