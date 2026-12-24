# Phase 3 validation (frozen with bounds.json, 17 Dec 2026)

The recorder `record.py` is the only judge. Gates (each `pass`, `fail` or `blocked`):

1. `restore_in_place`: the dump was verified; writers stopped, database dropped, restored and the run finished, in
   that order; schema version > 0; the edge was left stopped.
2. `lost_security_update`: the seed precedes the T0 dump, which precedes the acknowledged revoke, which precedes the
   incident, which precedes the restore. The viewer was refused after the revoke.
3. `variant_b_stays_fenced`, with history unavailable:
   - every protected probe is 503 `RECOVERY_SECURITY_FENCED` with no canary and no ETag;
   - every public path answers 200;
   - no scope opened, and `journal_coverage` was logged;
   - the hold lasted at least 60 s;
   - the journal volume was empty.
4. `variant_b_administrator_reapproval` (changed 24 Dec 2026, before any run of record, when R4 was built):
   - the edge started fenced with the signed approval, and at least one item was closed;
   - all four scopes opened, each by `reapproval` and none by `history`;
   - newly signed-in sessions see the approved state: the viewer is refused, the owner reads, public paths answer 200;
   - the same dump was restored again before Variant A, with every restore check passing.
5. `variant_a_reconciled`:
   - all four scopes opened;
   - the pre-loss viewer gets 404 on the area and its export;
   - no canary appears for the viewer in area, export or search;
   - the owner reads both (200);
   - public paths answer 200.
6. `variant_a_fresh_identities`: the same current state with newly signed-in sessions.
7. `replay_idempotent`: exactly one revoke event after replay, and still one after a second fenced start replayed the
   journal again with all scopes reopening.
8. `preloss_sessions_invalidated` (policy R6, absolute expiry): the first scope reopened at least 900 s after the
   incident, and the pre-loss viewer session is not authenticated.
9. `rpo_rto`: blocked without an adopted objectives file. Otherwise:
   - data loss window = incident − T0 dump instant, at most the RPO;
   - useful recovery = first current-state matrix − incident, at most the RTO.
   The security reconciliation delay is reported separately.

Result: `passed` only if every gate passes; `failed` if any fails; otherwise `blocked`. A step missing or repeated
makes the run not recordable.
