# Ready-work continuation

User direction: finish all work that can be completed in code and local validation;
feature branches/PRs only, no main edits or merge. Original 22 procedures and their
acceptance assertions remain in CURRENT-BATCH.json, with zero status promotion.

Applicable pitfalls: CP-001/002/005/006/009/016/017/018/023/033/037/044.

## Ready batches and validation

- [x] Repair clean-checkout CI by committing small provenance-bound historical
  witness projections as explicit test fixtures. Keep every corruption, native
  candidate hash, inventory and source fingerprint assertion. Never install test
  projections as canonical operational evidence. Use portable owned temp paths.
  Run the affected Python/dashboard tests, then one full shared CI verification.
- [x] Improve hosted named-stage diagnostics without publishing raw private logs.
- [ ] Apply optional safe-summary upload patch: current GitHub OAuth login refused
  workflow-file changes without workflow scope. Exact patch retained for review.
- [x] Implement/test bounded relay encryption-key overlap and retirement where
  current code permits it; preserve the legacy single-key format and refusal.
- [ ] Inspect and finish remaining locally reproducible Java/Go/gateway/runtime
  composition and security scenarios. Reuse current native/browser prerequisites.
- [ ] Reconcile all ready phase checklists, artifacts and PR descriptions after
  verification; retain initial red CI/failures and actual remaining blockers.

Expected initial CI repair cost: 43 existing Python checks and one dashboard
package (<10 seconds using cached dependencies), then one whole CI gate. No new
native environment or historical accepted-source claim is needed for this fix.
Further native/JVM/browser validation is grouped and serialized under prior caps.

## Native Java authority follow-through

The existing Java HTTPS/Go producer fixture mocks database/cache ports. Extend
its existing certificates, request helpers and lifecycle with one explicitly
owned PostgreSQL + Redis variant. Unique assertions: actual production Flyway
schema/JPA primary probe/transactions, atomic Redis OTP consumption, no passive
TTL/activity write, current database disable/version and session revocation,
refresh/logout and cache/database outage refusal. Notification capture remains
an isolated fixture; no real SMS, external account or production configuration.
Use bounded owned random loopback endpoints, capped containers and exact cleanup.
Expected small native variant: under two minutes; run after shared CI, then one
clean Java suite after grouped Java changes. This does not close composed browser,
gateway/domain, rated timing, restore or the original 22 acceptance procedures.

Verified: 43 Python foundation checks; dashboard race; all 15 shared local CI
stages; relay keyring unit/race and disposable real PostGIS/actual CLI overlap,
atomic corruption rollback, locked-row isolation and retirement checks. Initial
cold full-race compilation exceeded the old 120-second shell budget; first run
retained and only native compilation stage budgets raised to 300 seconds.
The initial native relay continuation attempt used the restricted ambient Go
cache; explicit writable cache/module paths resolved it before database work.
