# Database upgrade and application rollback rehearsal

`make database-upgrade-test` runs P13-W05 in a uniquely labelled, capped,
portless disposable PostGIS database. It never targets existing previews or
production databases. Inputs, fixture SQL, test executable/image hashes, raw
commands and first failures stay under `evidence/P13/upgrade-native/`.

The SQL in `internal/platform/database/upgrade_fixture/` is embedded only in
integration tests. It is not an installed migration. Migrations 0001–0024 and
all application startup behavior remain unchanged. The rehearsal appends fixture
versions to the actual transactional migration runner in its disposable database.
Two independent child processes implement explicit old/new SQL consumer
contracts. They are test consumers, not historical product binaries or HTTP APIs.

The rehearsal checks additive expansion, atomic DDL refusal under a held read
lock, old/new writes with current owner/revision checks, preservation of unknown
JSON fields, a two-row checkpointed backfill, process kill before commit,
concurrent editing, retry/replay, and contract refusal while a legacy consumer
holds a session lock. A completed backfill and absence of old consumers permit
contract. A minimum-app floor then rejects an old consumer before it handles
content. The unchanged actual embedded migrator rejects the future fixture
ledger instead of removing schema or changing its history.

The fixture DDL/backfill lock budget is 250 ms; statement work is bounded to one
second for each backfill batch. Tests allow two seconds for observing refusal
and 1.5 seconds for an independent editor operation. These are engineering test
budgets, not rated deployment latency or capacity targets. The fixture consumer
has a 30-second lifetime and the test inventory has a 95-second deadline. Its
session lock releases when the process/connection dies; there is no guessed TTL
that could admit contract while a consumer still runs.

A second native inventory uses the actual release, area, metadata and saved-route
stores with current fixed-principal authorization. It activates two synthetic
sets, acknowledges new private content and grant/revoke events after the second
activation, then reverts the complete release pointer. Independent sorted JSON
hashes of every spatial/routing base table must remain exact. Reads, revoked
access, immutable selected path and idempotent receipt replay are rechecked.
A real database stop/start and fresh process verify the contracted rehearsal
content, history and compatibility floor survive restart.

For a real deployment, pin the actual old and new application binaries and their
supported schema/API/data-format ranges, rehearse against an owned retained
copy, and record the overlap and rollback window. Expand first, use bounded
idempotent batches, verify all required rows and current ACL/history invariants,
and drain every old consumer before a reviewed contract step. Keep compatible
old release artifacts throughout the adopted recovery window. Application/data
rollback switches compatible binaries and release pointers; it does not restore
an old user-state snapshot. A version unable to interpret current content must
stay blocked. Restore a compatible build or apply a reviewed forward fix, with
no guessed field deletion, history edit, destructive down migration or reset.

Production startup schema negotiation, distributed consumer inventories/draining,
actual prior/current product binaries, full API/browser compatibility matrix,
large backfills and operator recovery/retention remain separate open acceptance.
Fixed identities, synthetic sets and route observations do not prove product
login, native source/catalog admission, India coverage, devices or production
readiness. This validation change introduces no new user journey.
