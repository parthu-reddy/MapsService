# Graph-upgrade review queues

`internal/graphupgrade` is an unmounted Go engineering adapter. The trusted host
supplies routing-owned database access, a release admission holder and a target
road catalogue. It also supplies explicit source/target native profile mappings
pinned to their exact release profile artifact descriptors. These mappings and
the straight-edge catalogues are trusted adapter inputs; hashes do not establish
native compatibility, source rights or admission. No browser can supply them.

`Enqueue` captures two distinct admitted whole-set hashes/review revisions and
1–128 unique, currently permitted subject revisions. Source graph/native profile
must match the pinned release/profile bridge. Every mutation holds both release
admissions and all artifact eligibility locks through the routing transaction.
Rejection and readmission invalidate earlier generations; a queue cannot activate
a release. `List` is owner-scoped seek pagination (1–20); `Read` rechecks all
referenced subject ACLs and labels its release pins as historical, not a fresh
admission result. Current source drift is explicit in item availability.

There are 32 retained jobs globally, including terminal jobs, and at most eight
attempts per job. This intentionally bounded engineering ledger requires a future
operator retention design before use at scale. `start`, `cancel`, `restart` and
`complete` use current job revisions and generation fences. Completion requires
every item resolved, including explicit quarantines; it does not assert release
readiness or native admission. Workers must remain the original current editor within the
captured delegation expiry; restart never extends it. Job grants do not delegate
worker ownership. The current job owner can cancel after source-access or release
admission revocation, or after delegation expiry. Cancellation cannot erase any
already committed explicit road decision; restarts retain those decisions.

Every item begins in `review_required`; candidates are explicit reviewed selections,
never inferred by proximity, shared native IDs, names or crossing geometry.

- Road accept/quarantine delegates to `roads.Store.ReviewRebinding` in the same
  transaction as the queue decision, authority/audit/receipt/outbox updates. Its
  independent graph/scope/direction/carriageway/grade/trace rules remain in force.
  Stale source heads conflict; no job overwrites a newer editor decision. A
  matched section still needs an explicit metadata binding correction to a private
  draft and separate publication. Quarantine preserves the G1 scope/history.
- Saved paths support `retain` only. Original geometry, ordered stops, native IDs,
  graph/profile context and annotations stay immutable under the original ACL.
  `stored_history_only` makes no old-engine replay promise. Explicit recalculation
  uses the existing saved-route domain, creates a new path revision and inherits
  no notes. The queue never recalculates or copies a note to G2.
- Controls support quarantine only. Their old approvals remain tied to G1;
  `target_reapproval_required` never means G2 enforcement. A target compiler
  refuses an incompatible required approved rule rather than ignoring it.
  Revision/withdrawal and a fresh distinct publisher approval remain explicit
  typed-control operations outside this queue.

Domain callbacks borrow the outer routing transaction. Their commit/rollback
methods do not finish it; any queue, review or audit failure rolls back the entire
combined operation. Keys are actor/operation scoped; retries return durable
acknowledgements with current authority, never cached private payloads. Decisions
are append-only under SQL service privileges. Release/artifact authority stays
in the spatial release service; routing receives no private spatial access.

Reusable commands:

```sh
make graph-upgrade-test
python3 scripts/graphupgrade/regress.py
python3 scripts/graphupgrade/regress.py --resume <actual-report-path>
python3 scripts/graphupgrade/finalize.py --baseline <actual-baseline-path>
```

Use the documented permitted macOS host launch path for the foundation browser
gate. Each native run owns capped disposable PostGIS/client resources, captures
source/binary/image hashes and raw commands, checks schema, restarts the actual
database/process and verifies unrelated containers survived. Selective regression
reuse requires exact input/artifact hashes. First failures remain separate.

Full original OG07 scenarios, actual engine-catalog/source adapters and physical
retirement/replay, authenticated rendered review UI/product mounting, distributed
workers/outbox delivery, catalogue review-verifier integration, scale/retention,
source/India/operator/device and production acceptance remain open. Native
catalogues, complete release payloads and route observations here are synthetic.
The application remains Go/TypeScript; Python only records/runs engineering proof.
