# OG05 identity implementation

**P05-W01–W04 are locally verified (2026-10-20).** No whole-unit acceptance or
production identity deployment is claimed. W04 has ten native mutation/control
inventories, twenty rendered identity cells and current affected regressions;
W05 and owning feature adapters remain open.

**Corrective verification complete:** final review found that anonymous
private versus missing reads had different denial statuses. Private reads now
share the non-disclosing 404 with missing records; unauthenticated writes stay
401. A fresh ten-case native inventory at
`evidence/P05/permission-runs/20261020T010334.189089Z/report.json` passes the new
body/status comparison. Fresh lifecycle/CI/packaging passes; exact-current database/data reports
were hash-verified for reuse. The first W02 acceptance is retained as historical
evidence; the current canonical proof covers this correction.

Read before work: owning plan/checklist/validation, P05 milestone context,
shared architecture/permissions, automation rule, exact tracker dependencies,
OG01 observed lessons and existing foundation/native/browser evidence.
P03-W02 and P03-W03 are locally verified. No OG04 lessons file exists because
its whole-unit acceptance remains open. Original sources and prior resources
remain preserved. Source follow-up stays parked; no new human input is needed.

The first unit run found a double-slash base path accepted by validation; the
independent configuration test now rejects it. First native attempts exposed a
shared httptest client cookie jar, a harness data race and an incorrect oracle:
Keycloak burns a code after a failed PKCE redemption. Browsers are now isolated
and the oracle checks safe rejection followed by a fresh successful transaction.
A later native run passes seven cases including real provider key rotation.
Browser evidence separately retains a sandbox launch failure and a fixture
no-referrer policy that caused Origin:null on form submission. These initial
findings were corrected before the final full inventories below.

Actual commands, input/artifact hashes and failed/passing runs are in
`evidence/P05/development-attempts/`, `evidence/P05/identity-runs/` and
`evidence/P05/identity-e2e/`. No failed run was overwritten or counted as passed.
Protocol/limits/reusable commands: [identity contract](../../../docs/development/IDENTITY.md).

## Further retained browser findings

After five passing root-path cells, the provider rejected a reused OTP from the
shared publisher fixture. Each browser project now owns separate subjects and
OTP secrets. That correction produced a ten-cell root pass. The first subpath
run then stopped after seven passing cells: its failed Android-emulated OTP
request arrived at 00:34:30.005 UTC and matched the preceding time step, not the
request's current step. The redacted trace analysis is retained at
`evidence/P05/identity-e2e/20261020T003321.235931Z/otp-boundary-analysis.json`.
The fixture now waits for a fresh step before its first submission when less
than eight seconds remain. No rejected OTP is retried automatically and no
provider security check is relaxed. Fresh full root/subpath inventories now both pass ten cells each.

Current Go and browser implementation is in the main Go module and TypeScript
client. Python is fixture/evidence orchestration only. Provider startup discovery
is lazy with a bounded retry so independent public capabilities remain served;
missing/invalid operator authority policy closes identity access. No product
resource permission is inferred from successful login.

## Accepted W01 implementation and limits

The Go edge now supports optional, lazily initialized OIDC/BFF identity and the
TypeScript account controls use the typed API. No access/refresh/ID token is kept
in browser persistent storage, share links or application logs. Pending logins
are browser/session bound, single-use, S256 PKCE and nonce checked. Only the
configured issuer/JWKS and RS256 are trusted; exact subject identity, azp/time
policy and `pwd`+`otp` for operator-designated privileged subjects are enforced.
Login rotates the opaque Secure/HttpOnly/SameSite cookie; logout and signer
revocation invalidate server access. Session state is capped, process-local and
expires after 15 minutes absolute / five minutes idle, bounded by ID expiry.
Restart invalidates all sessions. No horizontal/durable-session guarantee or
resource grant comes from this work. Production provider/strength/recovery and
complete authorization remain open.

Commands actually executed (UTC run directories preserve exact argv, versions,
input/build/image/browser/artifact SHA-256, raw output and all failures):

- `python3 scripts/implementation/probe_identity.py`: current
  `evidence/P05/identity-runs/20261020T003132.119865Z/report.json`; seven native
  cases pass. Actual provider observed RSS sample is 576.1 MiB under a 768 MiB
  cap, two CPUs and 256 PIDs. This is a bounded fixture observation, not a peak
  measurement or production capacity result.
- `python3 scripts/e2e/identity.py`: fresh full root inventory,
  `evidence/P05/identity-e2e/20261020T003558.428804Z/report.json`, 10/10 pass.
- `python3 scripts/e2e/identity.py --base /maps-service/`: fresh full subpath
  inventory, `evidence/P05/identity-e2e/20261020T003733.769951Z/report.json`,
  10/10 pass. Both have zero retries/skips and retained ordinary redacted logs;
  private raw traces have recorded hashes. Emulation is not physical testing.
- `python3 scripts/e2e/foundation.py`: 60/60 pass,
  `evidence/P03/foundation-e2e/20261020T002626.638152Z/report.json`.
- `python3 scripts/dev/ci.py`: current
  `evidence/P03/ci-runs/20261020T002843.827794Z/report.json`; seven Python and
  47 ordinary Go race methods, 54 observed HTTP schema responses, integration
  compilation, vet, locked modules, typed client/build and contract gates pass.
- `python3 scripts/implementation/probe_repository_hygiene.py`: five native
  Git/archive/image cases pass,
  `evidence/P03/repository-hygiene/20261020T002627.879937Z/report.json`.
- `python3 scripts/implementation/record_identity.py` with the six exact report
  arguments is retained in `evidence/P05/identity-acceptance/20261020T003912.680077Z/`; its receipt and context record the actual audit timestamp. The command accepted W01 and T009/
  T010 only, versioning sixty affected prior manifests.

The erased declaration expansion after the foundation/packaging runs has a
recorded context: current emitted assets and edge binary match the foundation
build byte-for-byte. Existing module versions/sums remain unchanged; new OIDC
modules are additive. Existing DB/ingestion/postal/quality/OSM/jobs, lifecycle,
TLS/readiness, telemetry, resource and P02 editor/map implementation inputs are
unchanged; their scoped native/browser/engine evidence is explicitly reused.
No repetition or new acceptance of those product/data capabilities is inferred.

Two retained screenshots were visually inspected: account controls and MFA
state remain readable on desktop/iPhone-emulated layouts. Narrow labels wrap;
the desktop tagline/country spacing remains a minor later client-polish item.
`evidence/P05/identity-visual-review/20261020T003345.897033Z/review.json` records
that limited inspection. Full accessibility, typography and physical-device
acceptance remain separate.

Canonical proof: [P05-W01](../../../evidence/P05/P05-W01/manifest.json).
Reusable protocol/fixture commands: [identity guide](../../../docs/development/IDENTITY.md).
No new human action is needed. Next is **P05-W02** trusted application scopes,
ownership/grants and separate publisher permission. P04-W06 remains blocked by
P01-W05/source admission; source follow-up stays parked. OG04 T008/T010 and
OG05 T032 grant/outbox/full variants remain open. No originals, uploads,
previews, unrelated resources or failed evidence were removed; no actual India
import, national build, paid provisioning or production release was performed.
The whole unit is incomplete, so no lessons file is created.

## W02 continuation: locally verified

P05-W02 prerequisites P05-W01 and P00-W02 are locally verified. The owning
plan/checklist/validation, exact tracker, ADR 0001, permissions.v1 contract and
OG01's actual lessons were read. OG04 has no whole-unit lessons file because
its acceptance remains open. No new human input or source follow-up is needed.

The Go `internal/access` package and migration 0005 implement current trusted
actor approvals, issuer+subject ownership, explicit grants and separate MFA
publisher entitlement. Domain effects, revision/epoch changes and a minimal
redacted journal commit in one locked transaction. A failed domain callback
rolls everything back. The opaque `BFF.Resolve` principal comes from current
server session state; body/query roles, email and ownership fields grant no
authority. The service credential cannot alter approvals or rewrite the journal.

Ten native cases passed against actual pinned Keycloak/HTTPS BFF sessions and
independent PostgreSQL service credentials. The synthetic domain adapter is
compiled only with integration tests; it is never mounted in product binaries.
These are native engineering observations, not rendered area-editor journeys,
P08 geometry or real publication. T001–T004/T023 gain supporting boundary
evidence; their complete product/representation/session procedures remain open.
No additional full scenario is accepted.

Actual commands and evidence:

- `python3 scripts/implementation/probe_permissions.py`: retained passing native
  execution at `evidence/P05/permission-runs/20261020T005212.967883Z/`. All ten
  cases passed, including observed SQL wait barriers for both revoke/edit
  orderings, actual HTTP owner isolation, forged-role denial, current approval,
  publisher read+publish requirements and atomic callback failure.
- The resource inventory guard initially rejected that run because the
  concurrent database regression removed its own disposable database. The
  exact disappeared ID is `a7de134ab8f1c0ba99aed0b6c4ebdaa101447d484af134e910eaf5e652806d6e`.
  `python3 scripts/implementation/reconcile_permission_inventory.py --native
  evidence/P05/permission-runs/20261020T005212.967883Z/report.json --database
  evidence/P03/database-runs/20261020T005212.931237Z/report.json` retained
  Docker destroy events proving its sibling run ID/project/ownership and
  successful cleanup. Derived report:
  `evidence/P05/permission-runs/20261020T005454.849797Z/report.json`.
  No product tests were repeated, no unknown disappearance was waived, and the
  original guard failure remains immutable. Later native suites run serially.
- `python3 scripts/implementation/probe_database.py`: six native cases passed at
  `evidence/P03/database-runs/20261020T005212.931237Z/report.json`, exercising
  five migrations. Earlier failure at `20261020T005042.223722Z` retained an
  obsolete four-migration result assertion; the current catalogue and injected
  future migration assertions use versions five/six respectively.
- `python3 scripts/implementation/probe_permission_regressions.py --database
  evidence/P03/database-runs/20261020T005212.931237Z/report.json` runs the
  affected suites sequentially and reuses that exact passing database report.
  Initial collector: `evidence/P05/permission-regressions/20261020T005453.690666Z/report.json`.

Earlier permission attempts remain at `20261020T004915.177793Z` and
`20261020T005026.994564Z`. The first caught a real application defect: normal
absence of an explicit grant left `pgx.ErrNoRows` active, incorrectly rejecting
an owner's edit/publish. Clearing that expected lookup result fixed it. Its
test helper also used the parent testing object and obscured a subsequent
failure; helpers now receive their current subtest. The second caught malformed
statistics-observer SQL in the concurrency fixture. The observer now checks SQL
errors and clears its statistics snapshot explicitly. Failed artifacts were
not overwritten or counted as passes.

Scope/commands/integration obligations are in
[PERMISSIONS.md](../../../docs/development/PERMISSIONS.md). The existing browser
controls, routes, OpenAPI, dependency locks and original migration bodies are
unchanged; prior rendered evidence remains within its original scope. General
API/tile/search/export/history/job enforcement, machine credentials, idempotent
audit/outbox, session races, client clearing and recovery reconciliation remain
with W03–W05/P13. No actual India import, national build, paid provisioning,
production publication or whole-unit acceptance is claimed.

Initial W02 evidence was accepted at `2026-10-20T01:00:54.094871+00:00` by the actual command
`python3 scripts/implementation/record_permissions.py --native
evidence/P05/permission-runs/20261020T005454.849797Z/report.json --regressions
evidence/P05/permission-regressions/20261020T005453.690666Z/report.json`.
Receipt: `evidence/P05/permission-acceptance/20261020T010054.094469Z/receipt.json`.

All seven serial regression commands passed, reusing the separately passing
six-case database run. They verify nine ingestion, ten postal, eleven quality,
eight OSM, ten job, eight lifecycle and five packaging/hygiene cases. Lifecycle
invoked current CI at `evidence/P03/ci-runs/20261020T005900.577948Z/report.json`:
seven Python methods, 48 ordinary top-level Go race tests, 54 HTTP schema
observations, integration compilation, vet/modules and typed client/build/contract
gates passed. Packaging proof is
`evidence/P03/repository-hygiene/20261020T010002.096103Z/report.json`.
Expected lifecycle rejection/cancellation controls and the hygiene forced-input
rejection remain labelled negative controls. No failed acceptance command is
reclassified as a passing native invocation.

The recorder versioned 57 prior canonical manifests, verifying the exact old
Makefile and migration-test baselines before refresh. Original migrations,
provider/session handlers, frontend/route/OpenAPI code and dependency locks
remain unchanged. The new principal adapter is exercised by real BFF sessions.
Prior browser, TLS/readiness, telemetry, resource-failure and engine evidence is
reused within its original scope; no fresh rendered inventory is claimed.

Canonical proof: [P05-W02](../../../evidence/P05/P05-W02/manifest.json).
Reusable command: `make permissions-test`. Next is **P05-W03** API and alternate
representation authorisation; W04 is also eligible. P04-W06/source admission
and OG04 T008/T010 remain open; source follow-up stays parked. No originals,
uploads, active previews/data or unrelated resources were removed. No new human
action, national build, paid provisioning, actual India import, production
publication or whole-unit lessons were performed.

## Final corrective verification

Final review found that an anonymous private read returned 401 while a missing
record returned 404. The original native oracle expected the former status and
did not detect that existence disclosure. Resource denials now consistently
return the same 404/status body, including anonymous reads; unauthenticated
writes retain 401. A new native comparison covers private versus missing reads.
No claim is made that a failing pre-fix command was run for this review finding.

Fresh native command `python3 scripts/implementation/probe_permissions.py`
passes all ten cases at `evidence/P05/permission-runs/20261020T010334.189089Z/report.json` with no inventory
exception or automatic retry. The original passing/reconciled proof is preserved
as historical evidence. Fresh lifecycle, CI and packaging/hygiene commands pass
from `evidence/P05/permission-regressions/20261020T010501.036625Z/report.json`. The exact command was
`python3 scripts/implementation/probe_permission_regressions.py --database
evidence/P03/database-runs/20261020T005212.931237Z/report.json --reuse
evidence/P05/permission-regressions/20261020T005453.690666Z/report.json`.
It verifies every input/artifact hash before reusing the unchanged database and
five data suites; no passing data suite was needlessly repeated. New code affects
only the permission primitive and its native oracle; migration/parser/engine
inputs remain exact.

Current lifecycle: `evidence/P03/lifecycle-commands/20261020T010501.256300Z/report.json` (eight cases). Current CI:
`evidence/P03/ci-runs/20261020T010724.931521Z/report.json` (seven Python methods, 48 ordinary top-level Go race
tests, 54 HTTP schema observations and all other locked gates). Current packaging:
`evidence/P03/repository-hygiene/20261020T010816.920073Z/report.json` (five cases).

The final recording command is `python3 scripts/implementation/record_permissions.py
--native evidence/P05/permission-runs/20261020T010334.189089Z/report.json --regressions
evidence/P05/permission-regressions/20261020T010501.036625Z/report.json`. Its receipt is `evidence/P05/permission-acceptance/20261020T010904.848338Z/receipt.json`
and actual recording time is `2026-10-20T01:09:04.849082+00:00`. The previous W02 manifest
is retained under its history directory. The earlier 57 foundation/data proof
refreshes still apply: their original implementation inputs are unchanged by
this corrective library-only change. No new complete scenario or whole-unit
acceptance is recorded. Next remains P05-W03; all source/production/human scope
limits above remain in effect.

## W03 continuation locally verified

P05-W03 adds the reusable `internal/delivery` Go handler and current-authority
filtered pages under `internal/access`. Domain projections run inside the locked
resource transaction and buffer bytes before commit. API, export, history, MVT,
list/search and job responses share the same denial/authorization boundary and
`private, no-store`. Public projection is explicit; current public visibility
does not expose historical private values. AES-GCM cursors expire in five minutes
and bind actor, query, path and page size, with no plaintext resource IDs or
unfiltered totals. Grant changes during candidate locking fail a page safely.

Forward migration 0006 adds durable export jobs and operator-provisioned scoped
machine credentials/client budgets. Enqueue stores the server-captured user and
expiry, checks current export permission and uses the BFF session's origin/CSRF
proof. Execution checks that actor's current grants under the resource lock;
poll/download require the creator's current session and export grant. Downloads
also require current resource epoch. Worker tokens cannot read private resources,
job status or artifacts; they authorize only the explicit execute route. Expiry,
revocation and current client status are checked server-side. Rotation shares the
same locked per-client minute budget. Service credentials cannot provision or
change machine authority. No static/private engine download route is introduced.

`edge.HandlerWithResources` provides explicit same-process composition with the
BFF; no unsigned identity headers or additional network trust boundary is added.
The default binary keeps domain adapters unmounted. The shared handler is real
application Go code; its tiny SQL document/history/canonical-polygon adapter is
an isolated native fixture, not the future P08 editor or an admitted dataset.
Feature owners must supply their real bounded projections, product OpenAPI and
rendered journeys. Contract: [DELIVERY-AUTHORIZATION.md](../../../docs/development/DELIVERY-AUTHORIZATION.md)
and `config/contracts/delivery.v1.json`.

Actual commands and results:

- `make delivery-test`: current **13/13 native inventories** at
  `evidence/P05/delivery-runs/20261020T012809.455349Z/report.json`. Tests use actual pinned Keycloak, HTTPS BFF and
  least-privilege PostGIS. They decode native MVT, compare private/missing denials,
  replay revoked export/history/job links and cursors, test machine scope/expiry/
  rotation/revocation/quotas and observe both read/revoke SQL lock orderings.
- `make database-test`: six native cases at
  `evidence/P03/database-runs/20261020T012920.814277Z/report.json`, now exercising six forward migrations.
  Original migration bodies and user data are preserved; failure/cancel/version
  collision controls remain distinct negative assertions.
- `python3 scripts/implementation/probe_delivery_regressions.py --database
  evidence/P03/database-runs/20261020T012920.814277Z/report.json --reuse evidence/P05/delivery-regressions/20261020T012941.224272Z/report.json`: serial current regressions at
  `evidence/P05/delivery-regressions/20261020T013539.446765Z/report.json`. All ten W02 permission, nine ingestion, ten
  postal, eleven quality, eight OSM, ten ingestion-job, eight lifecycle and five
  packaging inventories pass. Serial execution preserves unrelated-resource
  inventory guards.
- Current CI: `evidence/P03/ci-runs/20261020T013711.588328Z/report.json`. Seven Python methods, 49 ordinary Go race tests,
  54 HTTP schema observations, integration compilation, vet/module locks,
  typed OpenAPI generation/client build and contracts pass. Current lifecycle:
  `evidence/P03/lifecycle-commands/20261020T013539.651786Z/report.json`; packaging: `evidence/P03/repository-hygiene/20261020T013745.577628Z/report.json`. Expected rejected/cancelled lifecycle
  and forced-input hygiene controls remain recorded as such.
- Acceptance: `python3 scripts/implementation/record_delivery.py --native
  evidence/P05/delivery-runs/20261020T012809.455349Z/report.json --regressions evidence/P05/delivery-regressions/20261020T013539.446765Z/report.json --baseline
  evidence/P05/representation-baseline/20261020T012108.049156Z/baseline.json`.
  Receipt: `evidence/P05/delivery-acceptance/20261020T013817.492798Z/receipt.json`. Canonical proof:
  [P05-W03](../../../evidence/P05/P05-W03/manifest.json).

The initial 12-case run at `evidence/P05/delivery-runs/20261020T012513.077687Z/report.json`
passed. Review then found untested queued-status NULL result-type handling and a
revoke-during-page candidate omission that could skip later visible records.
The fixes use an explicit empty result type for queued rows and fail/retry a
changed page without content. The next 13-case run at
`evidence/P05/delivery-runs/20261020T012700.538038Z/report.json` passed, and the
current changed-test run additionally covers page/query/zoom inclusive bounds.
All runs are retained separately; no pre-fix failing command is invented.

The first regression collector at
`evidence/P05/delivery-regressions/20261020T012941.224272Z/report.json` failed
lifecycle validation when Go ./... discovered retained baseline .go files under
evidence as incomplete source packages. Original failure artifacts remain at
`evidence/P03/lifecycle-commands/20261020T013218.039107Z/report.json` and
`evidence/P03/ci-runs/20261020T013334.241512Z/report.json`. Exact snapshot bytes
were renamed to .go.snapshot with matching SHA-256; the rename receipt is
`evidence/P05/representation-baseline/20261020T012108.049156Z/snapshot-renames.json`.
The current collector independently checks all input/artifact hashes before
reusing its individually passing database/permission/data children, then reruns
lifecycle/CI and packaging. A failed parent collector is not reclassified as
passed, and no application-code change or native-test rerun was needed for this
filename-only correction.
Machine expiry uses a short real deadline. Minute-window reset uses an explicit
operator-controlled fixture timestamp, not a real-time minute capacity test.

The recorder versioned **58 prior canonical proofs**
against retained exact old bytes for the edge/authority handlers, migration-count/
future-version assertions and appended Makefile target. Actual current affected
native suites and the explicit default/composed-route test support that refresh.
Auth protocol handlers, frontend/OpenAPI, dependency locks, original migrations,
parsers, engines and active releases are unchanged. Prior browser/provider/TLS/
telemetry/resource/engine evidence is reused within its original scope. No new
rendered inventory is claimed. Full scenarios T014–T020/T031 gain support only;
no new full scenario or whole-unit acceptance is recorded.

Next is **P05-W04** audit/outbox, idempotent mutation behavior and general
CSRF/CORS/rate/payload controls. W05 session races/client clearing and P13
restored-security reconciliation remain open. P04-W06 still waits on source
admission/P01-W05; source follow-up stays parked. No new human input, India import,
national build, paid provisioning, active release or whole-unit lessons were
performed. Originals, uploads, current previews, unrelated resources and prior
failed evidence remain preserved.


## W04 continuation: locally verified

**P05-W04** now has scoped local engineering acceptance. `make controls-test`
passes **10 actual HTTPS/BFF/PostGIS inventories** at `evidence/P05/controls-runs/20261020T022854.913003Z/report.json`. The
shared Go authority boundary commits the domain effect, redacted append-only
audit event, same-ID outbox and actor/key/complete-command retry receipt in one
transaction. Existing Create/Apply/Grant/Revoke callers gain the atomic audit
trigger, while HTTP mutation adapters must explicitly adopt `Store.Mutate`
for idempotency. Receipt values contain only event/resource/revision/epoch;
private domain bytes are never cached there. Current actor/grant authority is
checked before every replay under the same locks as revocation. Owner create
replay requires current approved authority and ownership.

Native tests lose a real HTTPS response after commit, retry without a second
mutation, reject a changed command, serialize eight simultaneous duplicate
connections, reject cross-actor/revoked replay and observe both revoke/replay
orders using actual SQL lock waiters. They inject a receipt-insertion failure
after audit/outbox insertion and verify complete rollback, inspect secret
canaries and service-role isolation, reject foreign/missing CSRF and hostile
origins, and reject body excess before the fixture identity/parser handler.
Outbox sink failure retains its row/attempt; delivery is **at least once** under
a stable event UUID and the local consumer oracle deduplicates that UUID. No
real external sink or production retention policy is configured.

The common Go request controls enforce exact credentialed CORS, current-session
Origin+CSRF mutation proof, socket-peer network and identity-flow budgets,
verified-actor/expensive-operation budgets and independent 4,096-byte wire/
expanded scaffold limits with complete gzip integrity. Ordinary race tests
cover valid compressed and plain L−1/L/L+1 boundaries, corrupt gzip, allowed/
denied preflight, rejection before expensive work, forwarded/connection/actor
header spoofing, bounded limiter state and an actual 80 ms policy reset.
Session polling uses the network budget; login/callback/logout have the tighter
identity-flow budget. Public scaffold APIs gain peer-IP admission; health and
metrics stay independent. Proxy client-IP attribution, shared multi-replica
quotas and larger feature-specific frozen budgets remain owning integrations.
See [the exact contract](../../../docs/development/MUTATION-CONTROLS.md).

### Current commands and evidence

- `make controls-test`: `evidence/P05/controls-runs/20261020T022854.913003Z/report.json`; ten native inventories and the current
  ordinary race/control tests pass with commands, image/input/artifact hashes.
- `python3 scripts/implementation/probe_controls_regressions.py --reuse
  evidence/P05/controls-regressions/20261020T024752.475584Z/report.json`:
  `evidence/P05/controls-regressions/20261020T025124.614340Z/report.json`. This serial collector reuses only individually passing children
  after every current input and artifact hash matches. Actual seven provider,
  ten permission, thirteen delivery, six database (seven forward migrations),
  nine ingestion, ten postal, eleven quality, eight OSM, ten ingestion-job,
  eight lifecycle and five packaging inventories pass.
- Fresh rendered identity inventory: `evidence/P05/identity-e2e/20261020T025124.667580Z/report.json`
  and `evidence/P05/identity-e2e/20261020T025212.563100Z/report.json`. Ten cases pass at each of `/`
  and `/maps-service/`, across five pinned browser/emulation projects, with
  zero skips, failures, flakes or acceptance retries. These are existing login,
  MFA, clean callback, storage/session and sign-out journeys, not domain editing.
- Current CI: `evidence/P03/ci-runs/20261020T025405.493468Z/report.json`. Seven Python methods, **52 ordinary Go race
  methods**, 54 HTTP schema observations, integration compilation, vet/locked
  modules, generated types, client build and contracts pass.
- Acceptance command: `python3 scripts/implementation/record_controls.py
  --native evidence/P05/controls-runs/20261020T022854.913003Z/report.json --regressions evidence/P05/controls-regressions/20261020T025124.614340Z/report.json --baseline evidence/P05/controls-baseline/20261020T021737.384692Z/baseline.json`.
  [Canonical proof](../../../evidence/P05/P05-W04/manifest.json); receipt:
  `evidence/P05/controls-acceptance/20261020T025510.517323Z/receipt.json`. **59
  previous canonical proofs** were versioned against exact retained old bytes.

### Failures retained and corrections verified

The first development reproduction is
`evidence/P05/controls-development/20261020T022054.422485Z/report.json`:
a hostile origin now receives 403, so its old 400 oracle changed; an early
global body guard had obscured routing telemetry. Body admission now sits in
parser/auth/resource boundaries, and all existing operation telemetry assertions
pass. The first nine-case native run passed. An intermediate ten-case run at
`evidence/P05/controls-runs/20261020T022420.235683Z/report.json` is ineligible
because source was edited before its collector completed; its input-drift
failure remains immutable. Current native evidence is a fresh complete run.

The first regression collector at
`evidence/P05/controls-regressions/20261020T022606.805019Z/report.json` failed
the real-provider fault inventory, which intentionally drove enough failed
flows to exhaust the new default identity budget. Its failure remains at
`evidence/P05/identity-runs/20261020T022623.250417Z/report.json`. The protocol
fault fixture now declares 600 identity-flow requests/minute; default quota
rejection and real short-window reset remain separately tested. The current
provider inventory passes with that fixture budget explicitly logged.

The next collector preserved a pre-journey Chromium SIGABRT/EPERM launch failure
at `evidence/P05/identity-e2e/20261020T025030.825355Z/report.json` (zero passed,
nine unexecuted). The normal permission path permitted the authorised isolated
runner outside the sandbox. Both fresh rendered inventories then pass; the
original trace/report remains private and hash-pinned. No browser access rule
was bypassed and no user's browser session was controlled.

Frontend/OpenAPI, dependency locks, earlier migrations, original source docs,
source/engine/parser algorithms and live releases are unchanged. Prior
foundation/editor/TLS/resource/source/engine evidence is explicitly reused only
within its unchanged scope; current CI covers the modified JSON transport.
Complete feature adapters, queue lifecycle-specific integration, public hosting,
full scenario variants, physical devices, source rights, deployment and
production acceptance remain open. T012/T013/T026/T027/T028 gain shared-boundary
support; **no new full scenario or whole-unit acceptance** is recorded. The
unit has no completed lessons file due. No new human input is required.

Next is **P05-W05**: current revocation, inactive-account/cache isolation and
session-failure/private-UI clearing. P04-W06 still waits on P01-W05/source
admission; source follow-up remains parked. Original uploads, failed evidence,
current previews, unrelated resources and active releases remain preserved.


## W05 continuation locally verified

P05-W03/W04 prerequisites, the owning plan/checklist/validation, frozen permission
contract, relevant shared architecture/security guidance and OG01's actual
lessons were inspected. OG04 and OG05 whole-unit acceptance remains unfinished;
no speculative lessons were created. The repository remains unstaged/uncommitted.
Existing uploads, source follow-up decisions, previews and releases are preserved.

P05-W05 adds current account checks for explicitly composed BFF/domain adapters
and a reusable browser SessionProvider/controller. It checks the session every
five seconds, with one three-second deadline for session plus registered private
grant probes: an **eight-second bound in a visible responsive document**. Hidden
and offline events clear private state immediately. In-flight private reads are
aborted and older generations cannot repopulate cleared state. Feature adapters
must register synchronous source/search/form cleanup and a probe that cannot
fall back to public permission. The fixture probes every cached protected representation, including private
history authorization; public fallback cannot validate private history.
Already delivered bytes and suspended browser processes cannot promise instant
remote clearing. No shared cache or permission cache was added.

`access.Store.Active` reads current issuer/subject authority in its transaction;
`BFF.AccountActive` is set before serving a composed domain adapter. Inactive
accounts invalidate their cookies. Domain requests independently keep the W02–W04
current actor/resource locks through commit/projection. Identity-only deployments
may omit that callback; default binaries still mount no protected domain adapter.
Provider-only disable requires a separately owned authority synchronization path.
Existing locally verified sessions can survive provider outage under current
expiry, local signer policy, actor and resource grants; unavailable local policy
or account authority fails closed. Distributed sessions/recovery fencing remain
open with their owners.

An observed rendered expiry/reauthentication bug was fixed: login now expires a
cookie whose session has already been pruned and starts a fresh transaction.
A live session must still remain unchanged through callback. Actual provider
regressions verify state, PKCE, nonce, account-swap/logout/replay and key rotation.
Absolute expiry still does not slide. Browser polling counts as activity under
the existing idle policy.

The rendered recovery exercise imports the production Account/SessionProvider
into an explicitly test-only synthetic preview/draft. It follows rendered login,
provider password/OTP, BFF logout, provider logout confirmation, load and operator
fault controls over real HTTPS BFF/PostGIS document/export/history/MVT/search
reads. Seeding is integration setup; operator fault controls are not a product
permission-management user journey. The delayed authorized response is a labelled
transport fault. The preview is not a rendered MapLibre overlay or P08 editor.
Memory-only drafts stay hidden after access loss and can be reopened only with
the same account/current item while the page stays open. Full-page login, reload
or tab close discards them. No private payload is placed in local/session storage,
URLs or a public save API. Complete product editing and organisation switching
remain open.

### Actual current evidence

- `make session-recovery-test`: **five native inventories**, current report
  `evidence/P05/session-recovery-runs/20261020T033722.554898Z/report.json`. Warm document/export/history/MVT/list/search revocation,
  alternating actors on the same pool and foreign issuer, inactive-cookie
  invalidation/denied mutation, policy outage/public independence and absolute/
  idle expiry followed by fresh provider login pass.
- `python3 scripts/e2e/session_recovery.py` and the `--base /maps-service/` variant:
  **ten fresh full recovery cells**, reports `evidence/P05/session-e2e/20261020T035551.977162Z/report.json` and
  `evidence/P05/session-e2e/20261020T035840.647357Z/report.json`. Three desktop engines and Android/iPhone
  emulation check offline/expiry/outage/revoke/disable clearing, same-page draft
  recovery, delayed-response fencing, public independence and persistent-storage
  absence. Automatic retries are zero; physical devices remain unverified.
- Current affected provider/permission/delivery/control inventories pass **7/10/
  13/10**. Fresh root/subpath identity inventories pass **20 cells**, and fresh
  foundation inventory passes **70 cells**. Eight lifecycle and five packaging
  inventories pass. CI reports **52 ordinary Go race methods**,
  seven Python methods, 54 HTTP observations, schema/type checks and locked build.
  Collector: `evidence/P05/session-regressions/20261020T035551.928343Z/report.json`. Unchanged six-case database and data/job
  inventories are explicitly reused only after all input/artifact hashes match.
- `make contracts-test` passes all sixteen unchanged P00 contract-review cases;
  `make doctor` completes. Current preflight evidence:
  `evidence/P05/session-preflight/20261020T035619.462845Z/report.json`. These do not establish production capacity.
- Canonical proof: `evidence/P05/P05-W05/manifest.json`; acceptance receipt:
  `evidence/P05/session-acceptance/20261020T040600.554887Z/receipt.json`. Prior affected canonical proofs retain
  their historical versions and explicit current regression/unchanged-scope
  receipts. Raw failed attempts are never relabelled as current passes.

### Preserved failures and corrections

Browser attempts under `evidence/P05/session-e2e/` remain separate:
`20261020T033300.338513Z` failed fixture build because Vite could not resolve a
relative package-directory import; the fixture config now exports an object.
`20261020T033333.604017Z` reached PostgreSQL's temporary local initialization
listener; readiness now checks TCP before starting the Go fixture.
`20261020T033409.805603Z` aborted Chromium before its first journey under sandbox
launch restrictions (SIGABRT/EPERM). The normal permission path allowed the owned
isolated runner; no user's browser session or access restriction was bypassed.
`20261020T033505.810021Z` clicked a Check account button after automatic online
recovery had removed it; the test now observes automatic recovery directly.
`20261020T033558.008256Z` exposed the real stale-cookie reauthentication bug and
led to the BFF fix plus native regression.
`20261020T033757.647778Z` reached provider SSO's different-user guard after BFF
logout. The corrected fixture follows the provider's rendered Logout confirmation
before switching actors. `20261020T034029.938487Z` is a passing selective Chromium
development run, separate from the current two fresh full inventories above.
The first native run before the expiry fix is retained separately from the
current expanded native regression. A product-page account-outage regression
then failed in `evidence/P03/foundation-e2e/20261020T035113.099649Z/report.json`:
two cells passed, one failed and 67 did not run. Successful anonymous session
checks had left the outage message visible. The client now clears that stale
message and uses a bounded notice panel below the header. Ten added root/subpath
browser cells check message recovery, independent public availability and
viewport bounds; the foundation inventory is now 70 cells.
An intermediate recovery run `20261020T035243.561015Z` completed its five browser
cells but was correctly rejected for input drift after a final hidden/offline
private-read guard was edited during the run. It is not current acceptance.
The client and suites were then frozen before final full inventories. Early development compilation/build commands
also completed; an initial Python syntax-check invocation from apps/web used a
root-relative script path and failed with file-not-found, then passed from root.
It was a working-directory error, not application evidence.

Failure traces, videos and complete raw browser material stay in private
`.tools/P05/session-e2e/` directories with hashes. Ordinary evidence retains
redacted console/network attachments, command/build/image/browser identifiers
and explicit cleared-state screenshots; early attempts also retain synthetic
failure screenshots in ordinary evidence. The expired-state screenshot in the
selective Chromium run was visually inspected: private preview/form is absent,
sign-in and honest memory-only draft messaging are present, and public fixture
serving remains available. This is fixture visual review only. The final
foundation Android-emulation `account-outage.png` was also visually inspected:
the product notice stays below the header within the viewport, its Check account
control is readable, and the independent map-availability state remains Connected.
Automated recovery then removes the notice. This does not certify physical-device
layout or touch behavior.

T021–T025/T029 and existing T023/T031 gain shared-boundary supporting evidence;
**no new full scenario or whole-unit acceptance** is claimed. Product adapters,
organisation switching, provider-only disable synchronization, restored-security
reconciliation, physical devices, source rights and production acceptance remain
open. No new human action is required. No OG05 lessons file is due.

Next safe package is **P06-W01 / OG08 PublicMapHosting**: read its owning files
and exact prerequisites, then implement a reproducible regional tile schema/
profile with tiny owned fixtures. P04-W06 still waits on source admission/P01-W05;
source follow-up remains parked. No national import/build or paid provisioning
is authorized by this continuation.

Final evidence integrity passes at
`evidence/P05/session-final-checks/20261020T040633.024231Z/report.json`:
28 work packages are locally verified, existing scenario states are preserved,
all 52 ordinary Go methods remain current and both original source documents
match their baseline hashes. `make contracts-check` and the execution validator
pass. The current state/checkpoint point to P06-W01; whole-product acceptance
remains open.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 34 to 32. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Full authenticated feature adapters, protected-overlay integration and all original scenario variants remain deferred until the maps-stage review unlocks identity. Existing shared identity/session/permission/control engineering remains verified.

Coverage/reuse preflight: reuse existing proof records, frozen before/after
checklists and the unchanged dashboard binary/JS; validate all 909 decisions,
original assertion/checked-history preservation, exact evidence statuses/hashes,
current model/cache/source counts and the three existing checklist/narrow browser
cells. No new test suite, native maps build/import or whole-product rerun is
needed. Selected commands, exact input/output hashes, outcomes and retained
failures are recorded by the reconciliation verification receipt. Original
package/scenario/unit status and maps-first/identity/source/production gates
remain unchanged; no completion-only lessons file is due.

Verification of this reconciliation passes at `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`:
all 909 ledger decisions, original assertion/status/checked-history preservation,
evidence hashes/outcomes, eight existing focused Go race methods and all three
selected checklist/narrow browser cells, contracts-check, repository guard and
whitespace check. Runtime 36.334 seconds (browser 10.847 seconds); no skip, flake
or automatic retry. The exact earlier seven-cell dashboard implementation proof
is reused without relabelling its historical data/bytes. Live source counts are
827 unchecked / 895 checked across 35 owners, with 69 original packages open.
The final documentation/live closure is recorded in `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/report.json`.
Initial apply and scope-note-reference failures remain separate. No original
application scenario, phase, source admission or production gate advances.


## Java identity and gateway reuse plan amendment — 27 October 2026

Authority: the user supplied both Java code paths, requested reuse and then
explicitly requested rewriting the plan and removing unnecessary duplicate work.
This is a plan-only amendment; no Java or Go application source, credentials,
runtime service, account or production configuration is changed.

Applicable pitfalls: CP-006 (historical/current proof), CP-007 (metadata refresh
order), CP-009 (environment results), CP-013 (reuse), CP-018 (coverage preflight)
and CP-037 (remaining-work counts). Read OG05 plan/checklist/full validation,
OG04 prerequisite plan/validation, OG01 actual completed lessons and the shared
automation rules. OG04/OG05 are unfinished and have no whole-unit lessons file.

The [current amendment](../../../docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md)
removes a separate provider/account/OTP/token/session authority/generic gateway
and unconditional OIDC setup from active Maps work. Five stable P05 packages are
re-scoped/reopened for Java integration and Maps authorization. Old accepted
records/manifests and T009/T010 results remain historical; no Java-path pass is
inferred. P05-T032 is conditional on OIDC and removed from the mandatory OTP/JWT
checklist; session/account binding and replay/return-location outcomes remain.
Original scenario bodies, task dependency edges, source documents, data and the
supplemental plan are preserved.

Preflight and exact baseline: `evidence/planning/java-identity-gateway-reuse/20261027T010833.659247Z/amendment.json`, `baseline.json`,
`before/` snapshots and `previous-identity-acceptance.json`. Source inspection
hashes: `evidence/planning/java-identity-gateway-reuse/20261027T010833.659247Z/external-source-inventory.json`. No external source file was
copied or changed. Existing source fixtures, original browser/engine proof and
Java tests are reviewed for future integration reuse, not relabelled as current
combined-path execution.

Selected checks: regenerate the scenario linkage/hash index, parse existing
changed diagrams, run current plan structure/contract/evidence validation and
existing dashboard read-model tests, then independently compare original
scenario/dependency/source/supplement bytes and historical records. Expected
runtime is minutes; no import, native engine, Java build, browser journey or
long capacity regression is needed because application sources are unchanged.
The execution evidence validator retains its full hashes; no closure is reduced.

Observed tooling failure: the initial pinned diagram-tool installation omitted
an explicit cache and npm refused the existing non-writable global cache
(EPERM). It exited before successful installation. The separate retry uses
`/private/tmp/maps-java-plan-npm-cache`; no permission/ownership change or
escalation is attempted. Both commands/outcomes are retained separately in
`evidence/planning/java-identity-gateway-reuse/20261027T010833.659247Z/tooling-attempts.json`.

Actual validation commands, elapsed times, failures and final scoped outcome are
recorded under `evidence/planning/java-identity-gateway-reuse/20261027T010833.659247Z/checks/` and its final `report.json`. These certify the
plan rewrite only. Runtime integration, Maps-stage unlock and production
acceptance remain open. No whole-unit lessons file is created.

Two dashboard checks failed at setup because assumed Go executable paths were absent; no test executed in either attempt. The separate retry uses the exact pinned path read from scripts/implementation/work_dashboard.py. Preserve both setup results separately from the actual Go test result.

The first full execution-evidence audit refused 87 old proof references to changed ADR/index/identity documentation. No runtime defect or failed historical test is inferred. The existing regional-history preservation algorithm is reused with explicit baseline/output paths and plan-amendment wording; its complete prospective hash checks remain intact. Every old canonical manifest is snapshotted before parent references change. Changed input paths resolve the exact old bytes and digests; commands, result status and timestamps are retained. The separate execution retry must pass after preservation and coverage refresh. See history-adaptation.json and checks/execution/ for the retained first failure.

Historical preservation passed for 150 canonical proofs; 122 path closures
were rebound to exact retained bytes. The full prospective audit checked
498,616 unique file versions in 376.796 seconds. Original commands, status,
intervals and digest values survive, independently checked by
`evidence/planning/java-identity-gateway-reuse/20261027T010833.659247Z/amendment-audit.json`. This is metadata preservation, not a runtime rerun.
The four selected existing dashboard race methods pass in 4.653 seconds. The
75 planning checks, 59 catalogue/131 Markdown diagram parses and contracts-check
pass. Initial npm/Go-path setup failures, the 87-reference stale-document refusal
and a quoted blank-line whitespace failure remain in their separate first-run
receipts. The corrected whitespace check passes. Temporary successful diagram
dependencies/cache were removed only after their retained package/lock hashes
matched; original evidence, data, uploads and active services are preserved.

Current scope counts are 66 open core packages and eight inactive future
packages, with 838 overlapping owner checklist entries. Five former scoped
identity package passes are now pending Java integration; count increases do
not imply more product features. Removed duplicate responsibilities and the
conditional OIDC procedure are explicit in the amended plan.

The separate post-preservation execution validator passes with zero errors, 273,724 hash requests and 42,397 unique file versions in 58.414 seconds. It reports 30 locally verified historical packages and does not promote the five pending Java integration packages. Final state references, coverage hashes and planning validation are refreshed in that order.

The repository guard first refused execution/STATE.json at 10,232,055 bytes after historical path rebinding. One-space JSON indentation reduces it to 9,921,465 bytes with parsed semantic equality independently asserted. No field, input hash, historical record or guard limit is removed or relaxed. Retain checks/repository/ and state-formatting.json; the corrected repository check and coverage/plan refresh are separate runs.


## 30 October 2026 — Java requirements handed to another agent

Direct user instruction: Java changes will be done by another agent; this Maps
agent must never make Java changes. Detailed, versioned outcomes, trust/route/
session/MFA requirements, eight-procedure ownership split, compatibility tests
and return artifacts are in `docs/integration/JAVA-CHANGE-REQUIREMENTS.md`.
The earlier implementation/approval proposal is superseded as to ownership and
retained as history. Root AGENTS records the prohibition. No Java source/config/
library or runtime was changed or started. No P05 or combined procedure advances.

Read the owning plan/checklist/validation, reuse amendment, current source review
and OG01 lessons; CP-006/007/013/018/023/037 apply. Current read-only source pins
and the unchanged original-18 preflight are retained at `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z`. Existing
identity/session/grant tests remain scoped prerequisites; they are not fresh
Java/Go results. Independent terrain/source work continues under its owners.
