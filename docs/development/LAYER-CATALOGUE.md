# Layer catalogue domain and preview adapter

P12-W04 adds `internal/catalogue`, an unmounted Go domain hosted by the spatial
service capability. Migration 0022 owns logical platform catalogue tables in the
`platform` schema. Operator bootstrap creates that schema with the existing
migration owner. Earlier migrations and other domain authority rules are unchanged.
Martin, routing and ingestion receive no catalogue privileges. Default services
and public map assets do not import or mount the adapter.

```sh
make catalogue-test
python3 scripts/catalogue/regress.py
```

The first command creates its own capped PostGIS stack, cross-compiles the Go
tests using the pinned toolchain, executes real SQL and TLS read/preview checks,
restarts the database, and executes recovery in another process. It preserves
input snapshots, exact hashes, binary/image identifiers, raw attempts and owner
checks. Original sources and unrelated containers are preserved. It never uses
the active project database. The regression collector runs migration, current
permissions/controls, prerequisite road/restart, foundation browser, lifecycle/CI
and packaging gates serially. `--resume <report> --job <name>` reuses only exact
current passing child reports, and keeps first attempts separate.

## Immutable candidates and explicit decisions

A bundle pins source IDs/releases/dates/licence/attribution/synthetic flag,
layer IDs/schema hashes/native zooms/geographic bounds, and one compatible
style/glyph/sprite JSON/sprite PNG set by SHA-256. There are no raw provider
catalogues, internal URLs, filesystem paths, arbitrary diagnostic strings or
executable style JSON in the descriptor. Plain labels are deliberately restricted;
rich URLs/links need a later reviewed URL policy. Bounds are four exact finite
coordinates with west < east and south < north; antimeridian-crossing descriptor
bounds are currently unsupported. The native source maximum can differ from the
map UI zoom and is not a precision guarantee.

`Create` always stores a private candidate; a file's existence, preview or successful
job cannot publish it. Changes create another immutable candidate ID. Current
approved editors can inspect their own candidates. Current approved MFA publishers
hold catalogue-wide review authority; this global operator scope is deliberately
separate from ordinary resource grants. A publisher cannot review their own
candidate. `Decision` records rights, QA, public-field safety, asset compatibility,
health and an exact evidence hash on the immutable bundle. Health is a reviewed
snapshot, not a live availability probe. These are trusted
publisher decisions, not automatically verified legal rights or engine QA.
Synthetic fixtures are explicitly labelled. A missing real-source review stays open.

A failed check, private source, unfinished job or unresolved rebinding rejects
admission. The active public projection requires every check again. Rejecting the
active bundle clears its pointer and advances the release revision atomically;
re-admission cannot reactivate it without a separate publish command. Public output
contains only the active bundle's safe descriptor and health. Empty/unavailable
catalogues expose no candidate IDs or private counts.

`Switch` requires a current publisher, an admitted healthy all-public bundle and
an expected active revision. One singleton row locks the entire release set.
Two competing publishers have one winner and one stale conflict. Revert accepts
only a previously activated, currently admitted compatible bundle and restores its
whole pinned set; it cannot select an unpublished candidate or mutate user edits.
This pointer is domain state, not an asset-store, CDN or deployed map switch.

Every successful command atomically writes an immutable event, exact bundle hash,
actor, durable receipt and outbox row. Keys are scoped to the current actor across
operations; changed command content conflicts. Current authority is checked before
replaying a receipt. Events and candidate bytes lack UPDATE/DELETE privileges.
The outbox is retained for the future operator dispatcher; no external delivery is
performed by these methods.

## Bounded jobs and road review references

`Enqueue` binds an original verified actor and delegation expiry to one candidate.
Job state is separate from candidate publication. Start/checkpoint/complete recheck
that actor's current approval/activity and original expiry; another worker or a
fresh session cannot extend the original delegation. Owners or current publishers
may cancel. Checkpoints are monotonic integers below 100. Completion requires
100 percent, the exact candidate bundle hash and the current generation. Cancel
and restart retain job identity; old-generation completions are refused. All job
transitions and review resolutions are audited and receipt-idempotent.

Rebinding jobs may complete with exact opaque road-review IDs and proof hashes.
They remain `review_required` and block admission. A nil `VerifyRebinding` refuses
resolution. A trusted injected verifier must check the exact immutable road review
and decision before marking that queue entry reviewed. The fixture verifier tests
this boundary only; actual routing-owned review integration remains open. Catalogue
methods never approve or modify a road binding. No real worker/build/rebinding
process is launched here; P13 operator orchestration remains separate.

| Bound | Adopted domain policy |
|---|---|
| Bundle | 32,768 bytes; duplicate/unknown keys and nesting over 8 refused |
| Sources/layers | 1–16 sources; 1–32 layers; all source/style references exact |
| Inventory page | 1–20 candidates; cursor is last candidate ID |
| Candidates | 128 per actor, 1,024 total; no automatic deletion |
| Jobs | 32 unfinished globally; 32 historical jobs per candidate |
| Attempts | 8 generations; cancelled jobs reserve their slot for restart |
| Rebinding review refs | At most 128 per completion; no duplicate IDs within a job |
| Review page | 1–20 entries; cursor is last `job_id` + `_` + `review.id` |
| Transactions | Six-second request deadline, two-second lock/four-second SQL timeout |

Only read endpoints exist in the optional `Handler`: `/api/v1/catalogue`,
`/api/v1/catalogue/candidates`, `.../candidates/{id}`, `.../{id}/jobs`, and
`/api/v1/catalogue/reviews`. Protected identity comes from a server callback;
request actor/role fields cannot authorise anything. Lists accept only `after`
and `limit`, reject duplicates/unknown controls, and every response uses no-store.
No mutation/session endpoint or rendered publisher UI is mounted or claimed.


## Current graph-upgrade review bridge — 26 October 2026

`make catalogue-upgrade-test` extends the existing graph-upgrade/native fixture
with the actual catalogue consumer. The trusted host constructs
`graphupgrade.CatalogueReview` for an exact candidate bundle and target release
review. `WithReviewed` hashes ordered source pins and actual terminal decisions;
pending queues, changed subjects, forged proof/decision/bundle/target pins,
revoked access and rejected target admission refuse. Current checks run before
both effects and receipt replay. One routing connection serves all nested
subject/history reads. Admission and routing locks stay held through catalogue
commit; releasing read locks cannot turn a committed effect into a failed result.
The release read and catalogue write require separate available connections
(or separate pools); a shared one-slot spatial pool is insufficient.

The bridge resolves catalogue review state only. It does not make a road decision,
correct metadata, publish a bundle or admit a source. All previous native graph
assertions remain; exact catalogue candidate/job/review/event/outbox state is
compared after actual database/process restart. Native source-engine retirement
and earlier immutable history assertions remain separate. Product sessions,
authenticated publisher UI, external dispatch/build orchestration, source
admission and production acceptance remain open.
