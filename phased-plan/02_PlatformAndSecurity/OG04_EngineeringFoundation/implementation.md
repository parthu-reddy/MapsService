# OG04 — Actual engineering foundation progress

## PR #11 readiness correction — 13 November 2026

Removed probes that could promote a rejected identity call or a release
identifier to readiness. The configured scaffold retains the required checks
and refuses readiness until its owning identity/release contracts are available.
Secret paths pointing to FIFOs fail promptly. Polling records correlated, safe
failure and recovery transitions. Existing race and isolated native database/cache
recovery checks passed. P03-T008 still needs actual ready data and identity
recovery. P03-T010 still needs the asset and authentication return cases.
[Review, regression selection and evidence](../../../execution/maps-priority/pr-11-review/DECISIONS.md)

## Parallel prerequisite audit — 23 October 2026

Supporting P03-W05 tooling is verified: the separate
[canonical prerequisite auditor](../../../docs/testing/PREREQUISITE-AUDIT.md)
checks selected proof schemas/status/UTC and all declared input/artifact bytes
using the existing unchanged maps-review verifier and its shared hash cache.
It records original scope, commands, limitations, failures and timing, rechecks
stability and refuses existing output directories. It executes no recorded
test command and makes no automatic reuse or acceptance decision.

The [preflight and record](../../../evidence/P03/prerequisite-audit-development/20261023T084316.651890Z/README.md)
map each assertion to coverage. Existing canonical hashing/schema checks are
reused, not reimplemented. Six separate CLI tests are justified by selection,
immutable reporting, shared-cache and concurrent-change boundaries. The first
attempt retained one macOS temporary-root alias error; resolving the root before
relative output composition fixes it and all six pass in the focused retry.
Twelve unchanged maps-auditor/runner tests passed in the first attempt and are
reused without repetition. First source versions and failed logs remain intact.

The real P00-W05/P02-W01/P03-W01/P03-W02 audit passes in 1.077 seconds: 8,914
declared references share 4,520 unique hashed versions including verifier code.
This is measured integrity-audit behavior, not a suite-speedup or fresh product
pass. Exact commands, before/current input hashes, final metadata checks and
protected-file preservation are in the linked record. Applicable pitfalls:
CP-002/005/006/007/008/009/018; the path-alias observation extends CP-006.

No Go/TypeScript, acceptance runner, canonical proof, shared execution tracker,
source upload or active release is changed. P10-W04 remains the main next work;
maps and whole OG04 stay in progress. No scenario status is promoted, full gates
remain mandatory, and no whole-unit lessons file or new human action is due.

## Hygiene scan continuation during P08-W03 — 21 October 2026

Two retained CI/lifecycle attempts exceeded the existing 120-second repository
scan deadline as local evidence grew. The scanner now prefilters each unchanged
signature expression by a necessary literal byte prefix. Candidate paths, raw/
secret/size refusal rules and complete matching expressions remain unchanged.
A differential scan of the same 139,042 files / 2,467,700,831 bytes produced zero
findings in both versions: 85.81 seconds before, 33.21 seconds after. The new
independent regex-oracle test covers every key/token kind, binary content,
boundaries and malformed/overlong variants. All eight foundation Python methods
pass. [Differential receipt](../../../evidence/P03/guard-fastscan/20261021T033443.941416Z/report.json)
retains exact pre-change source hashes and corpus digest. Actual current
[CI](../../../evidence/P03/ci-runs/20261021T053247.947124Z/report.json) passes 119
ordinary Go race methods and [all eight lifecycle cases](../../../evidence/P03/lifecycle-commands/20261021T053328.091916Z/report.json)
pass with the original deadlines. Earlier timeout outputs stay retained under
`evidence/P08/editor-tooling-before/20261021T033354.545807Z/`. No application budget,
scan coverage, source gate or scenario acceptance was weakened; whole OG04 stays
open. P08-W03 also uses an owned process-group supervisor whose actual timeout/
grandchild tests and deliberate real-fixture SIGTERM cleanup pass. This remains
local tooling evidence, not a complete credential audit or production guarantee.


**State:** in progress. P03-W01–W06 are locally verified. P03-T016 repository
hygiene and the fresh 60-cell foundation browser inventory pass. Current CI
passes six Python tests, 15 top-level Go race tests and 50 HTTP observations.
Request telemetry, ready identity/data integration, future auth redirects and
physical constrained-resource variants remain open.
No full map, source admission, whole-phase completion or production readiness
is claimed, and no whole-unit lessons file has been created.

## Implemented

- Local Git bootstrap is idempotent and stages/commits/deletes nothing. Both
  original specifications are hash checked. Formatting/line-ending rules and
  exact Go/Node/npm/direct package/transitive integrity locks are present.
- Three first-party **Go** processes own edge, spatial and routing boundaries;
  common code is transport/configuration only. Their defaults bind to loopback.
- Versioned OpenAPI 3.1 defines liveness, readiness, capabilities, postal-point
  and route-request scaffolds. Domain data/graph calls return explicit typed
  503 when no release exists, not successful empty data. Arbitrary engine-control
  fields cannot pass the routing whitelist. Request IDs are server generated.
- Bounded JSON processing rejects duplicate/unknown fields, trailing/malformed
  JSON, missing/out-of-range coordinates, unsupported profiles, request excess
  and unsafe numeric overflow with the specified distinction. Query keys cannot
  be repeated or silently ignored. Domain handlers cannot serve another service's
  endpoints. No bodies/credentials or untrusted forwarding values are logged.
- A responsive **React/TypeScript** client and OpenAPI-generated types build from
  pinned local dependencies. It clearly shows unavailable map/search/directions
  instead of fabricated geographic content. `/maps/` hosting is supported in its
  asset/API/home paths. Foundation visual/browser interactions remain unverified; browser access is
  now available and repeatable checks should use the authorised isolated E2E
  harness. Editor/map evidence remains separate. See [human responsibility](HumanResponsibility/human-responsibility.md).
- A shell-free health probe and bounded non-root application image use scratch
  and locally cross-compiled arm64 binaries. Compose separates ingress, internal
  app and internal data networks. Only gateway loopback 8785 is published;
  database/cache/internal service ports are not. Password files stay in an
  ignored owner-only local config directory, outside evidence and images.
- Pinned PostGIS (amd64 emulated), Valkey and Caddy start with resource caps.
  Cache runs as its non-root account; Caddy retains only its necessary upstream
  binary capability. Readiness remains distinct from process health. Actual
  public DNS/TLS/renewal and compatible release readiness are still open.
- CI checks Go race tests/vet, OpenAPI response conformance, generated-type
  consistency, client build, contract rules and Git-candidate secret/large-input
  signatures. GitHub workflow action commits and toolchain versions are pinned;
  hosted CI was not dispatched. Deliberate secret/schema controls return nonzero.

## Exact evidence

| Work | Verified outcome | Evidence |
|---|---|---|
| P03-W01 | Bootstrap twice preserves source/unrelated file bytes and an independent Docker sentinel; no staged files; raw data excluded | [Canonical proof](../../../evidence/P03/P03-W01/manifest.json) |
| P03-W02 / P03-T004 | Four top-level Go tests; **47 real HTTP responses** independently conform to JSON Schema; race/vet/build/locked install pass | [Current foundation run](../../../evidence/P03/foundation-runs/20261019T104412.488952Z/report.json), [canonical proof](../../../evidence/P03/P03-W02/manifest.json) |
| W03 supporting infrastructure | All six services start; public-network fixture cannot reach database/cache/edge/spatial/routing; `/maps/` HTML/JS/API pass; unavailable-data/readiness 503 retained | [Network run](../../../evidence/P03/stack-network/20261019T104001.355201Z/report.json) |
| W03 proxy contract | Production template parses/provisions with networking disabled and reserved example hostname; no ACME/public deployment | [Proxy validation](../../../evidence/P03/proxy-contract/20261019T110640.199204Z/report.json), [operator contract](../../../docs/deployment/REVERSE-PROXY.md) |
| P03-W05 / P03-T015 | Actual local CI commands pass; canary and broken schema commands each exit 1; canary removed | [CI run](../../../evidence/P03/ci-runs/20261019T104429.287888Z/report.json), [adverse controls](../../../evidence/P03/ci-adverse-controls/20261019T104351.449900Z/report.json) |

[Developer setup and commands](../../../docs/development/README.md) document the
service paths, pins, endpoints, sizes and current limits. Old W02 manifests are
preserved under their `history/` directories after the base-path/client changes
and CI-validator extension required a fresh run. Current code proof was refreshed;
a stale-proof rejection is not hidden or counted as a product failure.

## Observed failures and corrections retained

The first npm install rejected the OpenAPI generator's TypeScript 5 peer against
the app's TypeScript 7. The generator now has an isolated, exact TS5 tool lock;
no force/legacy peer override was used. Its first CJS/ESM import and missing CSS
declaration were corrected before the passing build. Raw npm conflict reports
are retained under `evidence/P03/dependency-resolution/20261019T102814.201414Z/`.

Initial Git metadata creation required the authorised filesystem escalation;
it then succeeded without staging or committing. Docker build's global activity
file was outside the writable workspace; BUILDX_CONFIG now points at project-local
`.tools/buildx`. An initial web stack build used the wrong cwd and failed to find
index.html; the actual web directory is now explicit. [Failed preparation](../../../evidence/P03/stack-preparation/20261019T103724.144352Z/report.json).

The first Compose run failed because blanket capability removal prevented the
cache entrypoint from switching users and the upstream Caddy binary from executing.
Cache now starts directly as its image account; Caddy adds only NET_BIND_SERVICE.
[Failed run and logs](../../../evidence/P03/stack-network/20261019T103856.711591Z/report.json)
are retained separately from the passing retry. Only uniquely owned fixture
containers/networks/data volumes were removed. User uploads, original source
files and prior editor preview were preserved; no reset or national build ran.

## Network and acceptance flow

```mermaid
flowchart LR
    CLIENT[Local client] --> GATEWAY[Loopback gateway and static web]
    GATEWAY --> EDGE[Go edge capabilities]
    GATEWAY --> SPATIAL[Go spatial]
    GATEWAY --> ROUTING[Go routing]
    SPATIAL -. Internal data network .-> DB[(PostGIS)]
    ROUTING -. Internal data network .-> CACHE[(Private cache)]
    EDGE --> STATE[No active data release]
    STATE --> UNAVAILABLE[Explicit unavailable response]
    CLIENT -. Public network cannot connect .-> BLOCK[Database cache and internal ports blocked]
```

Dashed data-network connections describe network placement for later integration;
no database-backed domain operation or complete dependency readiness is inferred.

## Remaining ordered work

W03 infrastructure acceptance is now verified. Continue W04 transactional
migrations/least-privilege DB roles/idempotent fixtures.
W06 lifecycle/doctor/cancellation follows W04 and W05. Keep P02 engine/editor
capability experiments running independently by their exact graph. Use the authorised isolated E2E harness for actual new-client UI verification;
do not ask for another audience, platform or permission decision. Source production gates
and political deferral remain unchanged.

## HTTPS and restart continuation

[Passing local fixture](../../../evidence/P03/tls-recovery/20261019T105907.283534Z/report.json) now proves `/maps-service/` over certificate-verified HTTPS, both public static assets/API, canonical HTTPS then relative-slash redirects, and private-port denial by hostname plus every inspected container IP. Wrong SNI and untrusted CA are rejected. Database/cache were stopped and restored; the database sentinel and independent volume survived, while product requests continued to return explicit unavailable. Only uniquely owned disposable resources were removed.

A spoofed Host initially received an empty 200 from an unmatched Caddy route. The production template now sets `strict_sni_host on`, and the retry asserts 421/rejection without a credential redirect. Certificate export also failed through `docker cp` from tmpfs; the runner now waits for issuance and exports only the public certificate through `exec cat`. Wrong-SNI TLS was rejected at handshake rather than as a later certificate-validation exception; the negative test now distinguishes that valid rejection and separately checks an untrusted CA. Every failed run is retained under `evidence/P03/tls-recovery/`.

This passes P03-T005/T007/T009 in local engineering scope. W03 remains in progress because full ready dependency/identity recovery is not present; no ready-data, auth-redirect, public ACME, browser or production acceptance is claimed. W04 and W06 remain ordered after their unfinished dependencies.

## Current continuation: W03 infrastructure accepted

The preceding W03 gating note is historical and superseded here. The tracker
states W03 acceptance as isolated database/cache plus external host/base paths,
redirects and certificate-renewal configuration. P05-W01 identity implementation
depends on W03; P04-W01 data staging depends on W04, which depends on W03.
Requiring those later features before accepting W03 introduced a dependency
cycle. No tracker dependency or scenario assertion was relaxed: W03's bounded
infrastructure is locally verified; full P03-T008 and future P03-T010 auth
redirect variants stay open for their actual integrations. OG04 is not complete.

The Go processes now own one bounded polling monitor. Dependency probes run
independently of HTTP request volume, expire stale positives, respect deadlines
and cancellation, and return generic errors without credentials or raw driver
details. Authenticated PostGIS `SELECT 1`, cache `AUTH`/`PING` and strict typed
upstream readiness probes are implemented. Runtime domain-release and edge
identity checks remain unavailable; healthy dependencies cannot advertise data
or enable geographic handlers. There is no ready flag or manifest shortcut.

| Actual command | Result and exact evidence |
|---|---|
| `python3 scripts/implementation/probe_readiness.py` | [Native dependency recovery](../../../evidence/P03/readiness-recovery/20261019T150952.089645Z/report.json): initial ready infrastructure adapter, DB down/up, cache down/up and cancellation; bad credentials rejected; persisted database sentinel retained. Product postal remains typed 503 throughout. PostGIS is amd64 emulated; Go/Valkey run arm64. |
| `python3 scripts/implementation/run_foundation_checks.py` | [Current foundation](../../../evidence/P03/foundation-runs/20261019T150919.619455Z/report.json): 13 top-level Go tests with race detection, 50 real HTTP responses conforming to OpenAPI, vet/format/build/locked installs, idempotent bootstrap and original source/sentinel preservation. The native Docker integration is separate from this test count. |
| `python3 scripts/dev/ci.py` | [Current local CI](../../../evidence/P03/ci-runs/20261019T151000.472701Z/report.json): module checksum verification, read-only module builds, repository guard, Go tests/vet, contract/types, web build and plan contracts pass. Hosted CI was not dispatched. |
| `python3 scripts/implementation/probe_ci_rejections.py --observations evidence/P03/foundation-runs/20261019T150919.619455Z/http-observations.jsonl` | [Adverse controls](../../../evidence/P03/ci-adverse-controls/20261019T151042.214975Z/report.json): secret and changed-schema commands each exit 1 as expected; canary removed. |
| `python3 scripts/implementation/probe_tls_recovery.py` | [Refreshed TLS/network run](../../../evidence/P03/tls-recovery/20261019T151040.999299Z/report.json): trusted chain/SAN, wrong SNI/untrusted CA/Host denial, nested assets/API/redirects, DNS/direct-IP private-port isolation and persisted-state recovery pass on current code. |

The first integration build failed on an unused test import; its raw output is
retained in [the failed run](../../../evidence/P03/readiness-recovery/20261019T150742.489106Z/report.json).
Corrected and final least-privilege-mount runs are distinct. Readiness tests also
cover malformed/duplicate/oversized upstream responses, redirect/TLS/timeouts,
invalid secrets, stale results, late success and missing release/identity.
Dependency resolution/initial test logs remain under
`evidence/P03/readiness-dependency-resolution/`.

[Proof refresh receipt](../../../evidence/P03/readiness-records/20261019T151307.786384Z/receipt.json)
binds all current inputs/artifacts and preserves old canonical manifests in
their adjacent `history/` folders. The stale-proof rejection before refresh is
retained under `evidence/P03/readiness-integrity/20261019T151307.165938Z/`.
See [the reusable readiness contract](../../../docs/development/READINESS.md).
Existing preview containers, source uploads and unrelated work remain preserved.
No new human input is required for W04, and no unit lessons file is created yet.

## Current continuation: W04 migrations, roles and fixtures accepted

P03-W04 is now locally verified, following the accepted W03 prerequisite.
W01/W02/W03/W04/W05 are complete in local engineering scope (5/6). W06 is next;
OG04 and full identity/data recovery remain open. No unit lessons file is created.

The Go `maps-db` operator tool embeds forward SQL, checks contiguous immutable
version/name/SHA-256 history, and serializes bootstrap/migration/fixture commands
under one transaction advisory lock. Empty-database ledger creation and the
entire pending batch commit atomically. Failures, unknown history, applied-file
drift or cancellation cannot silently advance the ledger. There is no down/reset.

Operator bootstrap creates non-login capability roles and rejects unsafe
reserved names or unexpected schema owners. A separate migration capability
owns DDL/history. Actual independent spatial/routing login credentials perform
only their intended fixture-table CRUD; Martin can SELECT only the public
fixture table. Foreign/private access, publication writes, DDL, role escalation,
ledger access and temporary objects reject. Future tables/functions have no
implicit service/PUBLIC access. This is database capability isolation, not
product resource authorization or production RBAC acceptance.

The three frozen synthetic fixture rows use exact IDs, labels, values and tiny
integer-coordinate geometries, with independent content/count assertions and
SHA-256 `d7202be034f5d3246f338d7d2d943e74e4c02d494b7a7067e12751abd6a7c7b7`.
Repeat runs preserve them and an unrelated acknowledged revision. A conflicting
reserved row fails atomically without overwriting it or leaving partial inserts.
No product table, source approval, user account or active release is created.

| Actual command | Observed result and evidence |
|---|---|
| `python3 scripts/implementation/probe_database.py` | [Final native run](../../../evidence/P03/database-runs/20261019T154749.623557Z/report.json): six named cases pass on PostgreSQL 18.6/PostGIS 3.6.4 (amd64 emulated) with Go arm64. Two actual CLI processes are held simultaneously at a controlled advisory-lock barrier; exactly one applies migration 0001. A repeat applies zero. Injected migration 0002 fails at division by zero (SQLSTATE 22012); DDL/data/ledger and the prior acknowledged fixture remain intact, and the valid build resumes. |
| `python3 scripts/dev/ci.py` | [Current local CI](../../../evidence/P03/ci-runs/20261019T154750.781715Z/report.json): **15 top-level ordinary Go race tests**, **50 actual HTTP contract responses**, compile-only integration-tagged tests, module checksum verification, vet, repository guard, contract/types, web build and plan checks pass. Native database cases are separate from this count. Hosted CI was not dispatched. |
| `python3 scripts/implementation/probe_ci_rejections.py --observations evidence/P03/ci-runs/20261019T154750.781715Z/http-observations.jsonl` | [Current adverse controls](../../../evidence/P03/ci-adverse-controls/20261019T154854.402022Z/report.json): the actual secret and changed-schema gates each reject with exit 1; canary removed. |
| `python3 scripts/implementation/record_database.py --database evidence/P03/database-runs/20261019T154749.623557Z/report.json --ci evidence/P03/ci-runs/20261019T154750.781715Z/report.json --adverse evidence/P03/ci-adverse-controls/20261019T154854.402022Z/report.json` | [Acceptance receipt](../../../evidence/P03/database-records/20261019T155023.087517Z/receipt.json): source/artifact hashes verified; W04 and P03-T006/T011/T012/T013 accepted; W05/T015 proof refreshed with old canonical versions preserved in adjacent history folders. |

The [first native run](../../../evidence/P03/database-runs/20261019T154559.729313Z/report.json)
passed. Review then tightened DSN admission: an explicit URL target and verified
TLS/fallback are required by default, DSN reads are bounded to 8 KiB and fixture
opt-in rejects before connection. A helper-signature refactor then produced a
[retained failed build](../../../evidence/P03/database-runs/20261019T154719.193686Z/report.json):
one dynamic call site missed the new test-context argument. It was corrected.
CI now also compiles integration-tagged sources, closing the observed gap where
ordinary tests could be green while the native test binary failed to build.
The [intermediate CI run](../../../evidence/P03/ci-runs/20261019T154719.576585Z/report.json)
is historical; the final run includes the new compilation gate. These are
distinct attempts with preserved outputs, not a claim of an uninterrupted pass.

See [DATABASE.md](../../../docs/development/DATABASE.md) and `make database-test`
for reusable commands, privileges, timeout/cancellation and forward recovery.
The final runner verifies all six case names, before/after input hashes and
original-document preservation. It has no published database port and removes
only its uniquely owned labelled resources. Existing previews/uploads remain
untouched. No rendered interface changed, so no browser journey was rerun.
No new human action, national build, paid provisioning or deployment occurred.

Continue W06 by its accepted W04/W05 prerequisites. Reuse these migrations and
the readiness runner while proving complete doctor/dev-up/dev-down/migrate/
fixtures/validate behavior, ordinary-shutdown persistence, cancellation and
resource-failure handling. Keep actual source, physical-device/final-lock,
identity/release readiness and whole-product acceptance separate.

Final evidence validation initially rejected an unnecessary addition to the
shared automation guide because that guide is a pinned P02 browser-proof input.
The [failed integrity report](../../../evidence/P03/database-integrity/20261019T155158.115890Z/report.json)
is preserved. Only this continuation's guide addition was restored to its
previous bytes; database documentation remains in `docs/development/DATABASE.md`.
No browser proof was rehashed or relabelled. Current execution integrity and
contract consistency pass after that correction. This observation is retained
here while OG04 remains unfinished; it is not an early unit lessons file.

## Current continuation: W06 development lifecycle accepted

P03-W06 is locally verified by its accepted W04/W05 prerequisites. All six
owned work packages now have scoped local engineering acceptance. OG04 stays
in progress: full ready identity/data recovery, future authentication redirects,
remaining hygiene/telemetry checks, constrained-resource variants and rendered
foundation UI still need their actual evidence. No unit lessons file is created.

The new Python lifecycle wrapper orchestrates the existing Go processes and
Go `maps-db` operator. It adds no application service. Existing preparation,
Compose, Dockerfile and database sources remain unchanged. `make doctor` now
checks pinned Go/Node/npm, Git/Compose/local Docker, actual disk and Docker RAM
with nonzero safe remediation. The new named stack defaults to loopback 8790.
Locked npm installs, minimal binary-only build contexts, concrete image IDs and
pinned third-party digests prevent floating startup. Process health is explicitly
separate from the still-unavailable data/identity readiness.

Ownership labels, a private owner record, project-specific runtime roots and an
exclusive command lock prevent accidental adoption/concurrent mutation. Commands
check existing containers/networks/volumes before changes. Normal down preserves
the database volume and credentials. Reset is a distinct command requiring the
exact owner token; its denied path leaves the volume intact. The disposable
acceptance harness explicitly resets only its own labelled stack after checks.
It preserves all pre-existing containers and an independent sentinel volume.

Migrations and synthetic fixtures remain explicit short-lived Go operator jobs;
serving services never receive the operator DSN. Ctrl-C/SIGTERM terminates the
subprocess group and removes the exact owned operator container even if its
Docker client exits early. Partial preparation and acknowledged data remain
resumable. Each command retains its actual argv, times, exit status, output,
source/build/image identifiers and hashes; failed/interrupted runs remain visible.

| Actual command | Observed result and retained evidence |
|---|---|
| `python3 scripts/dev/lifecycle.py doctor` | Initial positive tool/resource admission retained in [its command report](../../../evidence/P03/lifecycle-commands/20261019T160115.613048Z/report.json); the native suite repeats positive admission as a prerequisite to its fresh owned boot. |
| `python3 scripts/implementation/probe_lifecycle.py` | [Corrected native run](../../../evidence/P03/lifecycle-commands/20261019T160448.681162Z/report.json) passes eight named cases, including actual missing-tool/raised-resource refusals, six concrete-image services, repeated migrate/seed, acknowledged area revision 7 and exact geometry across normal down/up, denied reset and SIGTERM at a real DB advisory-lock barrier. Command termination is 1.1115 seconds; connection release is 1.7785 seconds, both within the 10-second deadline. |
| Documented `validate` action (called by the native runner) | [Actual nested CI](../../../evidence/P03/ci-runs/20261019T160555.821048Z/report.json) passes five foundation Python tests, 15 ordinary top-level Go race tests, compile-only integration-tagged sources, 50 actual HTTP schema responses, module checksums, vet, repository guard, types, browser build and plan checks. The six earlier W04 native cases remain separate reused evidence. |
| `python3 scripts/implementation/probe_ci_rejections.py --observations evidence/P03/ci-runs/20261019T160555.821048Z/http-observations.jsonl` | [Current adverse controls](../../../evidence/P03/ci-adverse-controls/20261019T160701.432148Z/report.json): both gates reject with exit 1, with the secret canary removed. |
| `python3 scripts/implementation/record_database.py --database evidence/P03/database-runs/20261019T154749.623557Z/report.json --ci evidence/P03/ci-runs/20261019T160555.821048Z/report.json --adverse evidence/P03/ci-adverse-controls/20261019T160701.432148Z/report.json` | [W04/W05 refresh receipt](../../../evidence/P03/database-records/20261019T160724.832581Z/receipt.json). The unchanged actual database run is reused; the CI and Makefile proof changes are refreshed, preserving all previous canonical versions. This is not a new native W04 run. |
| `python3 scripts/implementation/record_lifecycle.py --lifecycle evidence/P03/lifecycle-commands/20261019T160448.681162Z/report.json --previous-failure evidence/P03/lifecycle-commands/20261019T160308.439392Z/report.json` | [W06 acceptance receipt](../../../evidence/P03/lifecycle-records/20261019T160725.113741Z/receipt.json): W06 and P03-T001/T002/T014/T017/T020 admitted; entire unit remains unaccepted. |

The [first native run](../../../evidence/P03/lifecycle-commands/20261019T160308.439392Z/report.json)
passed six cases, then failed an immediate PostgreSQL-connection disappearance
assertion after command cancellation. The job container had already gone;
PostgreSQL still observed its disconnected lock waiter. The corrected oracle
polls actual connection release within the adopted deadline and independently
checks that no acknowledged area bytes/revision changed. It passed in the new
fresh integration run. The original failed raw outputs remain hash-bound in the
new proof; this is not an uninterrupted first-attempt pass.

The initial process-supervisor unit check tried `ps`, which the command sandbox
rejected. The check now uses an actual grandchild signal handler and an observed
termination marker instead of querying the process table. The raw child output
is retained under `evidence/P03/lifecycle-commands/`; current CI records the
corrected passing check. No access restriction was bypassed. A mistyped CI
observation-directory argument also failed before producing an adverse report;
its raw outputs remain under
`evidence/P03/ci-adverse-controls/20261019T160640.565196Z/`. The corrected command
above uses the actual current observation file; the failed setup is not counted.

See [LIFECYCLE.md](../../../docs/development/LIFECYCLE.md) for exact commands,
resource requirements, ownership, cancellation, persistence and explicit reset.
P03-T019 currently has measured admission evidence from raised requirements,
without physical disk filling or VM exhaustion; its full constrained-resource
variants remain open. Native DB/HTTP setup is integration evidence, not a
rendered user journey. No interface changed, so browser flows were not repeated.
No national import/build, real-source admission, production deployment, new
human action or mutation of existing previews occurred.
## Current continuation: repository hygiene and foundation UI accepted

On 2026-10-19, the next independent OG04 acceptance work completed without
changing application services, the browser implementation, original documents,
source admission or active previews. W01–W06 remain 6/6 locally verified;
the whole implementation unit remains open and has no lessons file.

Reusable commands and ownership rules are in
[FOUNDATION-ACCEPTANCE.md](../../../docs/development/FOUNDATION-ACCEPTANCE.md):

```sh
python3 scripts/implementation/probe_repository_hygiene.py
python3 scripts/e2e/foundation.py
python3 scripts/dev/ci.py
python3 scripts/implementation/probe_ci_rejections.py --observations evidence/P03/ci-runs/20261019T161937.807993Z/http-observations.jsonl
```

P03-T016 passes five native cases in
[the successful run](../../../evidence/P03/repository-hygiene/20261019T162016.420272Z/report.json):
actual Git candidates exclude uniquely owned synthetic raw files/local secrets;
a separate actual Git index/commit/archive retains only small source/manifests;
force-staged ignored bytes are rejected without echoing contents; the actual
generated Docker context/export contains four application binaries and empty
runtime placeholders; original documents/locks and an independent sentinel
volume survive unchanged. Small manifests retain raw-file locations, sizes and
SHA-256. The temporary original synthetic files were removed after hash checks;
ignored fixture copies/export bytes remain available. Only owned labelled
containers/volumes were removed. Content-addressed application images are retained.

The first native run found a real guard gap: `.env.*.local` was ignored by Git
but escaped the force-staged private-file predicate. The guard now rejects
`.env.*`, local configuration, derived/runtime data and known raw/archive/key
suffixes even when small; an independent regression covers these paths.
[Original failed run](../../../evidence/P03/repository-hygiene/20261019T161758.387234Z/report.json).
The second run passed the first three cases but its image oracle omitted
Docker's empty `dev/console` export placeholder. The oracle now admits only the
enumerated empty runtime placeholders.
[Retained oracle failure](../../../evidence/P03/repository-hygiene/20261019T161853.251646Z/report.json).
No real credential or user data was exposed.

The [fresh full foundation browser run](../../../evidence/P03/foundation-e2e/20261019T162333.667356Z/report.json)
passes **60/60**, zero skips/retries/flakes, in 134.3 seconds: unavailable-release
UI/keyboard retry, deterministic loading, and four explicitly synthetic HTTP
fault/recovery cases at `/` and `/maps-service/`, across Chromium, Firefox,
WebKit, Android Chromium emulation and iPhone WebKit emulation. Normal/recovered
responses come from an owned real Go edge. Retry uses rendered controls and
observes new server request IDs; unavailable search/directions remain disabled.
The locked browser package/config/caches are reused in a separate inventory;
the prior P02 map/editor runner and accepted assets are unchanged. Input/build/
browser hashes, final screenshots, console/network evidence and failure
traces/videos are retained per run.

Browser evidence chronology is preserved:

| Run | Actual result |
|---|---|
| [First sandbox attempt](../../../evidence/P03/foundation-e2e/20261019T161636.790062Z/report.json) | Chromium IPC launch denied before UI interaction; raw report has one failed cell and 59 unrun |
| [Selective approved Chromium](../../../evidence/P03/foundation-e2e/20261019T161812.754324Z/report.json) | 12/12 pass |
| [First full attempt](../../../evidence/P03/foundation-e2e/20261019T162035.616790Z/report.json) | 24 pass, one WebKit keyboard-oracle failure, 35 unrun |
| [Selective WebKit regression](../../../evidence/P03/foundation-e2e/20261019T162307.625135Z/report.json) | Both base-path cases pass using observed Alt+Tab link navigation |
| [Fresh corrected full inventory](../../../evidence/P03/foundation-e2e/20261019T162333.667356Z/report.json) | 60 pass, zero skips/retries/flakes |

The browser sandbox remains enabled. The original WebKit test assumed identical
plain-Tab link navigation across engines; only the test command was corrected.
No app code change or state injection was used. Extracted desktop and
emulated-iPhone full-page screenshots were visually inspected: text, disabled
tools, retry focus outline and footer have no observed clipping/overlap in
these captures. [Exact screenshot hashes](../../../evidence/P03/foundation-visual-review/20261019T162629.259890Z/extraction.json).
This is not complete accessibility, physical input, product map or actual-source
acceptance. The test Node proxy does not replace the earlier Caddy/TLS proof.

[Current local CI](../../../evidence/P03/ci-runs/20261019T161937.807993Z/report.json)
passes **six foundation Python tests, 15 ordinary top-level Go race tests and
50 actual HTTP schema responses**. [Both rejection controls](../../../evidence/P03/ci-adverse-controls/20261019T162036.847843Z/report.json)
reject their deliberate secret/schema defects. The source guard also passes
against the current actual Git candidates; nothing is staged in the workspace.

[The first acceptance receipt](../../../evidence/P03/foundation-acceptance-records/20261019T162612.670750Z/receipt.json)
binds exact commands, failed/passing report hashes and nine versioned canonical
refreshes. The recorder accepts only the two changed guard/test paths; unrelated
source drift fails. Current CI/hygiene/browser/rejection evidence was run.
The six earlier native database cases and eight earlier native lifecycle cases
are reused unchanged, not rerun or counted as fresh results. Their implementation
and commands are byte identical. P03-T016 now has canonical scoped acceptance;
the browser matrix is separately recorded foundation UI evidence.

Next safe work is P03-T018 safe request telemetry and privacy-canary verification.
T008 ready identity/data recovery, T010 future authentication redirects and
physical constrained-resource T019 variants retain their owning gates.
P04-W01/P05-W01 remain eligible by exact dependencies. Source follow-up stays
parked; no national build, source approval, paid provisioning, deployment or
new human action occurred.

### Final raw-report packaging correction

The first final integrity run passed dependency/evidence and contract checks,
then correctly rejected the full screenshot-embedded `playwright.json` as a
source candidate larger than 10 MB.
[Retained failed final check](../../../evidence/P03/foundation-final/20261019T162843.281714Z/report.json).
The targeted `evidence/**/playwright.json` Git ignore now keeps raw browser
reports local, with their exact bytes/hashes retained by the small evidence
manifests. The guard's size limit is unchanged; force-staged oversized inputs
still reject.

[The affected native hygiene rerun](../../../evidence/P03/repository-hygiene/20261019T162937.696443Z/report.json)
passes all five cases against the current ignore rules, including the real
Docker context/export. The unchanged 60-cell browser result and CI/domain-native
results were reused without rerunning them. [Latest acceptance receipt](../../../evidence/P03/foundation-acceptance-records/20261019T163027.434631Z/receipt.json)
versions and refreshes 17 affected canonical manifests and retains the earlier
nine-manifest refresh. Its exact changed-path allowance is the guard, its test,
the targeted ignore rule and the recorder; unrelated source drift rejects.
The [recorded visual review](../../../evidence/P03/foundation-visual-review/20261019T162629.259890Z/review.json)
also retains its two screenshot hashes and limits. This correction changes
source packaging only; no browser/application implementation or acceptance gate
was relaxed.

## Current continuation: request telemetry and privacy accepted

P03-T018 is locally verified. The Go transport now emits fixed-field JSON
request/server-span and child-handler-span records with fresh server-generated
correlation. Typed errors share the response request ID; client IDs,
traceparent and baggage cannot choose it. Allowlisted operations, methods and
safe failure codes prevent user URLs, resource IDs and arbitrary error strings
from entering telemetry. No request/response body, headers, coordinates,
addresses or metadata are captured. A panic returns a generic correlated 500
before headers, or aborts an incomplete response after headers; its value and
stack never enter normal logs. The public OpenAPI/generated types now include
INTERNAL_ERROR/500. No source dataset or usable release was activated.

The internal `/metrics` exporter retains only finite aggregate request counts
and elapsed-seconds sums. It has no request/trace/user/resource identifiers in
labels and no per-request queue. Both generated and example public proxies
explicitly reject `/metrics`; actual HTTPS checks verify denial before and after
recovery. Existing Compose log rotation remains two 5 MB files per container.
[The operator guide](../../../docs/development/TELEMETRY.md) defines local stderr
retention and the future distributed-trace/collector boundary.

Actual commands and current results:

| Invocation | Actual evidence and scope |
|---|---|
| `make telemetry-test` | [Native telemetry report](../../../evidence/P03/telemetry/20261019T164022.772486Z/report.json): three Go race methods; 16 native HTTP privacy fixtures plus internal exporter; 16 requests to three actual loopback processes; independent labelled volume and copied-source/lock preservation. Five acceptance cases pass. Panic/cancel/concurrent/unknown-label/response-writer cases are included. |
| `python3 scripts/implementation/probe_readiness.py` | [Authenticated DB/cache recovery](../../../evidence/P03/readiness-recovery/20261019T163956.993791Z/report.json): all six recorded phases and credential/sentinel checks pass. This is infrastructure recovery; ready identity/data is still unavailable. |
| `python3 scripts/implementation/probe_tls_recovery.py` | [Native HTTPS/proxy proof](../../../evidence/P03/tls-recovery/20261019T163956.993878Z/report.json): SAN/CA/Host/SNI, assets/base path/redirects, private DNS/IP isolation, metrics denial and stop/restore persistence pass. |
| `python3 scripts/implementation/probe_repository_hygiene.py` | [Five native hygiene cases](../../../evidence/P03/repository-hygiene/20261019T164217.032542Z/report.json) pass against current binaries/build context. |
| `make lifecycle-test` | [Eight native lifecycle cases](../../../evidence/P03/lifecycle-commands/20261019T164414.109146Z/report.json) pass with current commands, explicit fixtures/reset, cancellation and acknowledged-state preservation. |
| Lifecycle's actual `validate` / `python3 scripts/dev/ci.py` | [Current CI](../../../evidence/P03/ci-runs/20261019T164547.585519Z/report.json): six Python methods, 18 ordinary top-level Go race methods, integration-tag compile, module verification, vet, browser build and contract checks pass. The 51 schema observations are 50 foundation HTTP cases plus one explicitly injected synthetic panic endpoint. |
| `python3 scripts/implementation/probe_ci_rejections.py --observations evidence/P03/ci-runs/20261019T164335.655602Z/http-observations.jsonl` | [Two independent rejection controls](../../../evidence/P03/ci-adverse-controls/20261019T164426.014187Z/report.json) return nonzero for the secret/schema defects; the canary is removed. The input observations are from the first successful CI inside the later failed inventory harness; they remain valid and unchanged. |
| `python3 scripts/e2e/foundation.py` | [Fresh full foundation run](../../../evidence/P03/foundation-e2e/20261019T164456.572863Z/report.json): 60/60 cells across five browser/emulation projects and two base paths; zero skipped/flaky/automatic retries. Actual availability/retry uses the owned Go edge; fault responses remain explicitly synthetic. |

Preserved first failures and selective follow-ups:

- [Initial telemetry-oracle failure](../../../evidence/P03/telemetry/20261019T163820.435046Z/report.json): the test counted 14 fields for a 13-field request record. It now freezes an explicit field-name allowlist; the application telemetry needed no correction. An intermediate passing run is also retained at `evidence/P03/telemetry/20261019T163845.222340Z/`; added exporter adverse cases/500 contract checks and final documentation produced the later current run.
- [Browser sandbox launch failure](../../../evidence/P03/foundation-e2e/20261019T163957.034609Z/report.json): Chromium aborted before UI work; one launch failure and 59 unrun cells are not a product pass.
- [First run outside the sandbox](../../../evidence/P03/foundation-e2e/20261019T164050.808456Z/report.json): the UI assertions/network checks completed, but final screenshot capture exceeded 6 seconds; one failed cell and 59 unrun. The trace and diagnostics remain. No app/test timeout was changed.
- [Two-cell selective retry](../../../evidence/P03/foundation-e2e/20261019T164412.817833Z/report.json), run with `--project chromium-desktop --grep 'actual unavailable-release UI'`, passes at both base paths. It is separate from the subsequent fresh full 60-cell result. Isolated browser processes required the approved execution outside the filesystem sandbox; no user browser session was accessed.
- [Initial lifecycle inventory failure](../../../evidence/P03/lifecycle-commands/20261019T164106.475850Z/report.json): all eight functional cases passed, then the unrelated-container check observed concurrent cleanup of this continuation's separate TLS fixture. The lifecycle command did not remove that fixture. The later lifecycle rerun was the only container-based test and passed its final preservation checks.
- Evidence admission first rejected a stale development-guide digest, then an unrelated P02 digest change from an added shared automation-index paragraph. Both were rejected before canonical writes. The guide is now bound directly; the unrelated shared-document edit was removed. The failed preparation context/error records are retained under `evidence/P03/telemetry-records/`. Admission did not rerun or relabel the successful tests.

[Canonical T018 proof](../../../evidence/P03/scenarios/P03-T018/manifest.json)
records exact input/build/artifact hashes and preserves failed artifacts. The
admission command is `python3 scripts/implementation/record_telemetry.py` with
all report paths; its complete argv, refresh context and prior proof digests
are retained in the timestamped `telemetry-records/*/receipt.json`. Affected
canonical P03 versions are copied into adjacent history folders before refresh.
The six native W04 database/credential/migration cases are explicitly reused:
that implementation and SQL are unchanged, with current race tests and
integration-tag compilation. All other named native/browser regressions above
were actually rerun.

OG04 remains in progress with all six work packages locally verified. T018
accepts local request/server and child-handler spans, finite internal metrics
and synthetic privacy canaries. It does not certify future cross-service
DB/engine propagation, a remote collector, identity privacy, source admission,
physical devices/resources or production operation. T008 ready identity/data,
T010 authentication redirects and the remaining constrained-resource T019
variants stay open. Next safe work is isolated bounded T019 resource variants;
P04-W01/P05-W01 remain dependency-eligible. Source follow-up stays parked, no
new human action is requested, and no whole-unit lessons file is due.

## Current continuation: constrained-resource acceptance

**P03-T019 is locally verified in isolated bounded native acceptance.** OG04
remains in progress with all six work packages locally verified; T008 ready
identity/data recovery and T010 authentication redirects await their owning
integrations. The actual OG01 lessons were read; OG03 is unfinished and has no
whole-unit lessons file. Original specifications and the separate supplemental
tracker are preserved.

The native regression exposed a real defect: `prepare_stack.py` checked free
space at the repository root while its runtime could be on a smaller mount.
Doctor and preparation now measure both filesystems; nonexistent runtime paths
use their nearest existing ancestor without creating anything. Preparation
reports the affected runtime, available/required bytes and safe retry guidance
before partial directory creation. A meaningful independent unit boundary
regression covers 4,999,999,999 / 5,000,000,000 / 5,000,000,001 bytes.

### Actual commands and results

| Command | Result and retained proof |
|---|---|
| `make resource-test` | [Five native cases passed](../../../evidence/P03/resource-constraints/20261019T165837.691745Z/report.json): actual 8 MiB tmpfs admission failure, real compiled Go artifact ENOSPC with partial bytes, kernel-confirmed 64 MiB capped child OOM, retry with the same persistent checkpoint, and independent sentinel/source/lock/resource preservation. |
| `make lifecycle-test` | [Eight native cases passed](../../../evidence/P03/lifecycle-commands/20261019T165918.910647Z/report.json), including actual normal boot/migrations/fixtures, acknowledged revision/geometry persistence, refused reset and bounded cancellation. Its `validate` command ran the current actual CI. |
| `python3 scripts/implementation/probe_repository_hygiene.py` | [Five native Git/archive/build-context/export cases passed](../../../evidence/P03/repository-hygiene/20261019T170114.383961Z/report.json), with the new shared admission dependency explicitly hash-bound. |
| Actual `validate` / `python3 scripts/dev/ci.py` | [Current CI passed](../../../evidence/P03/ci-runs/20261019T170020.871109Z/report.json): seven Python methods, 18 ordinary top-level Go race methods, integration-tag compilation and 51 schema observations. |
| `python3 scripts/implementation/probe_ci_rejections.py --observations evidence/P03/ci-runs/20261019T170020.871109Z/http-observations.jsonl` | [Both deliberate defects rejected](../../../evidence/P03/ci-adverse-controls/20261019T170140.859269Z/report.json); the canary was removed. |

The resource runner invokes the actual build-preparation entry point and actual
development `Runner`; it compiles the current Linux arm64 Go edge. Staging that
artifact reaches real ENOSPC and retains partial bytes. The separate finite
synthetic allocator is killed by the kernel (`OOMKilled=true`, exit 137), with
the memory/swap limit, stdout and raw state recorded. It is a supervisor OOM
fixture, not a Go compiler OOM. The unchanged checkpoint and exact artifact
SHA-256 survive retry with 32 MiB tmpfs / 128 MiB memory. No host filesystem or
shared VM memory setting is exhausted. The [resource operator guide](../../../docs/development/RESOURCES.md)
records exact bounds and recovery; no new human input is required.

### Failed attempts and evidence admission

- The [initial fixture setup failure](../../../evidence/P03/resource-constraints/20261019T165754.612027Z/report.json) correctly failed because a tmpfs mountpoint was missing below a read-only source mount. The fixture now creates its own empty mountpoint before mounting; no privileges or writable source mount were added.
- The [pre-fix application regression](../../../evidence/P03/resource-constraints/20261019T165802.326707Z/report.json) reached the smaller runtime filesystem but preparation failed later without the required disk diagnosis. The fix above makes the actual entry point reject the measured deficit before creating work.
- The CI rejection helper was first invoked without its required argument, then with a nonexistent intermediate observations path. The [failed input-selection receipt and raw output hashes](../../../evidence/P03/ci-adverse-controls/20261019T170120.879550Z/failure-receipt.json) retain those errors. Neither attempt is accepted rejection evidence. The corrected command above uses the successful lifecycle CI report.

The [admission receipt](../../../evidence/P03/resource-records/20261019T170208.861154Z/receipt.json)
records the exact recording invocation, 23 versioned canonical proof refreshes,
current input/artifact SHA-256, preserved failures and selective evidence reuse.
[Canonical T019 proof](../../../evidence/P03/scenarios/P03-T019/manifest.json)
is scoped to the isolated cases above. Previous manifests remain under their
adjacent `history/` directories. Changed code/docs/tests invalidate only the
affected proof; admission rejects unrelated drift or modified raw evidence.

No application handler, browser, SQL/DB role, readiness monitor, proxy route or
telemetry implementation changed. Their existing bounded evidence is reused
explicitly; the unchanged prior 60-cell browser inventory and six native W04
database cases are not new runs. Current native boot/build and CI exercise the
changed admission path. This continuation does not establish whole-host/VM
failure recovery, source admission, India coverage/capacity, physical devices
or production acceptance. No whole-unit lessons file is due.

Next safe work is P04-W01 synthetic ingestion staging under OG06, whose exact
P03-W04/P01-W01 prerequisites are locally verified. Read that owner's plan,
checklist, validation and available prerequisite lessons first. P05-W01 is also
eligible. Source follow-up stays parked; keep existing uploads, previews,
originals, data and active resources intact.

## P04-W01 forward staging migration regression

OG06 now owns the Go acquired-object/staging command and migration 0002. Operator
bootstrap adds the separate `maps_ingest` capability/schema; serving-role grants
and original migration/fixtures are preserved. Database catalogue/native tests
now expect two migrations and inject failed/unknown version three.

The current six-case [native database run](../../../evidence/P03/database-runs/20261019T171350.715995Z/report.json),
eight-case [lifecycle/CI run](../../../evidence/P03/lifecycle-commands/20261019T171434.906673Z/report.json)
and five-case [hygiene/build run](../../../evidence/P03/repository-hygiene/20261019T171500.579750Z/report.json)
pass. Current CI passes seven Python methods, 24 ordinary Go race methods and
51 HTTP schema observations. The [OG06 record](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md)
retains native staging/CRS/role evidence and earlier attempts. Affected canonical
foundation proofs are versioned/refreshed with these current regressions;
unchanged browser/HTTP/TLS/telemetry/resource implementations reuse prior proof
explicitly. This staging boundary does not complete T008 ready identity/data
recovery or T010 authentication redirects. OG04 remains in progress; no whole-unit
lessons, production readiness or actual-source acceptance is claimed.

## P04-W02 postal candidate migration regression

OG06 adds forward migration 0003 without changing the first two migrations,
bootstrap capabilities, serving grants or frozen fixtures. Three migrations and
failed/future version four are now the explicit native regression oracle. The
first run caught two remaining count assertions expecting two; its raw failure
is preserved and the corrected six-case run passes.

Current [database](../../../evidence/P03/database-runs/20261019T173543.820751Z/report.json),
[eight-case lifecycle/CI](../../../evidence/P03/lifecycle-commands/20261019T173639.049971Z/report.json)
and [five-case hygiene/build](../../../evidence/P03/repository-hygiene/20261019T173848.399630Z/report.json)
regressions pass, with seven Python methods, 26 ordinary Go race methods and
51 HTTP schema observations. OG06's nine W01 and ten postal native cases pass.
Twenty-four affected foundation manifests were versioned/refreshed; unchanged
UI/readiness/HTTP/TLS/telemetry/resource implementations reuse their prior scoped
proof explicitly. T008 ready identity/data and T010 auth redirects remain open.
See the [owning implementation](../../03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#p04-w02-postal-domain-import-and-coverage-accepted).
No actual source, production release or whole-unit lessons are accepted here.

## Faster development feedback — 20 October 2026

`python3 scripts/testing/run.py` adds an edit/test path without modifying the
existing checksum-pinned acceptance runners, Makefile or shared browser config.
Fresh Go race tests and small Python/model/type checks run with at most two
independent commands concurrently; `--package` narrows Go feedback. Browser
suite selection delegates to the existing owned-fixture runners with explicit
Chromium selection, preserved diagnostics and no automatic retries.

The current default run passes in 5.95 seconds: 64 top-level Go methods (213
including named subtests), seven foundation and six new runner Python tests,
five map model tests and web typecheck. The selected root map run passes all
12 Chromium cases in 50.67 seconds. The historical five-project root-equivalent
map inventory at subpath passed 60 cases in 243.96 seconds; it was reused as a
timing baseline, not rerun. The approximately 79% reduction is development
inventory selection, not an equal-workload performance claim or full browser
acceptance. Base paths also differ in that retained comparison.

[Evidence](../../../evidence/P03/test-runtime-optimization/20261020T095204.254607Z/report.json)
binds actual invocation logs, durations, input/artifact hashes, the child browser
report and preserved first failures. The initial broad Go run exposed an
in-progress migration-count oracle mismatch; this task did not alter database
work. A later all-Go run passes. A timeout-control test originally used
sandbox-denied `ps`; it now verifies a stopped descendant heartbeat. macOS
metadata was removed from the code inventory. An initial browser launch failed
inside the sandbox; a separate approved outside-sandbox run passes. A serial
tooling run executed all commands successfully but correctly rejected source
drift during execution, so it is not a passing performance comparison.

The six runner tests cover explicit selective/matrix command routing, invalid
selection rejection, race/fresh-test flags, actual failure/missing executable,
actual process-group timeout cleanup and empty/failed/flaky browser report
rejection. No product behavior or new UI assertion was introduced. Full CI,
affected native integrations and required matrices remain closing gates;
identity/resource/capacity suites and browser fixtures remain serial. See
[usage](../../../docs/testing/FAST-FEEDBACK.md). Maps execution remains P07-W02;
whole-unit acceptance, source/device and production gates stay open.


## Participating OG22 lifecycle timeout review — 23 October 2026

Read current OG04 plan/checklist/relevant validation, actual lifecycle source and
CP-008/CP-009/CP-018 before the wrapper correction. The
[retained failed lifecycle run](../../../evidence/P03/lifecycle-commands/20261023T180646.233144Z/report.json)
passes seven cases, then its `validate` harness timeout fires at 210 seconds while
the owning CLI already allows CI 240 seconds. The partial CI output retains 178
passing top-level Go race methods, integration compilation/vet and 54 HTTP
observations, but has no completed report/build and is not accepted as CI proof.

Coverage/reuse review inspected the existing foundation lifecycle tests and eight
native inventories. Existing process-group cancellation/redaction and the real
`DocumentedValidateRunsCurrentCI` inventory cover the affected boundary; no new
test is added to mirror a timeout expression. Expose the existing 240-second CLI
CI allowance as a shared constant with the same value. Only the outer test
supervisor derives 270 seconds (inner 240 plus bounded cleanup/evidence time).
CI's own 240-second gate, each command deadline, scanner policy and every native
assertion remain unchanged. Rerun the owning full eight-case lifecycle and its
actual CI once, then packaging; exact-current application/native/browser proofs
remain reusable. OG22 owns the aggregate/final evidence and full original OG04
T008/T010/product/source/device/production boundaries remain open.


### Current scanner-volume and process supervision review — 24 October 2026

The next unchanged full CI retains one 100ms routing-fault-case failure; its
unchanged focused race case passes. No Go assertion/deadline changed. A later CI
attempt stops at the scanner's unchanged 120-second command limit, before Go
runs. Current source still dispatches four 64-path batches behind a 256-path
barrier. Inspect existing GuardTests before changing it: independent regex/binary
boundaries, secret canary/no-echo, raw/size denials and ordered parallel/serial
parity already exist. Extend that same parallel test for 512/2048 boundaries while
retaining old 63/64/255/256 boundaries, duplicate paths, symlink and missing files.
Keep scan_paths, every candidate/signature/limit and four workers unchanged;
amortize dispatch into four bounded 512-path chunks. No separate test is added.

Record and compare old/new scanners sequentially on one exact complete Git
candidate inventory, with input/path hashes, findings, timings and cache/order
limits. Do not extend the 120-second CI scanner gate. The timed-out subprocess
also left four idle fork workers. Their exact start time/cwd/command matches the
failed CI; terminate only those verified workers and retain the receipt. Reuse the
existing owned_process supervisor in CI so a timeout cancels the whole owned
process group and writes a failed report/output, preserving command deadlines.
Existing real process-group tests cover that helper; fresh foundation tests,
complete-corpus parity and actual full lifecycle/CI/packaging remain required.
No original scenario, application/public/source/device/production gate is closed.


### Measured scanner result and restoration

[Complete frozen-corpus comparison and restoration](../../../evidence/P03/repository-hygiene/20261023T185246.522450Z-scanner-parity/restoration-receipt.json)
retain individual SHA-256 values for all 467,099 regular files (11,190,916,156
bytes), equal ordered corpus digests before/after and zero findings in both
versions. Original 64-path batching measured 83.643 seconds; trial 512-path
batching measured 87.864 seconds. This did not establish an improvement, so both
scanner and experimental test expansion are restored to their exact original
bytes. The first sequential full-hash measurement hit its own 180-second phase
cap before either scanner and is retained failed; bounded parallel hashing kept
every file hash for the complete measurement. No scan deadline, rule, input,
concurrency or evidence quality is reduced. All nine original foundation tests
passed during the trial; final actual CI reruns the restored source.

The independent CI fix reuses `owned_process.run` with the same 120-second command
timeout and a two-second cleanup grace inside the owning CLI's existing cleanup
window. Timeout output/code 124 is retained in a failed complete report and later
gates are not launched after a timed-out command. Normal failed commands still
retain their original results. Existing real process-group tests exercise the
same supervisor; current full native lifecycle/CI/packaging is required. The
original CI scanner failure left four idle fork workers; exact cwd, fork time
and process group 99971 matched the failed run before targeted SIGTERM. The
initial narrower ownership-time check correctly signalled none. Both receipts
are retained by OG22; no unrelated process/resource was touched.


### Current participating result — 24 October 2026

All eight lifecycle cases pass: `evidence/P03/lifecycle-commands/20261023T190253.398575Z/report.json`.
Its actual CI `evidence/P03/ci-runs/20261023T190438.876127Z/report.json` passes all 178 Go race methods,
nine foundation tests, integration compilation/vet, 54 HTTP observations,
locked generated types/web build and contracts. Original scanner batching and
all 120-second command/240-second CI gates are unchanged; only the outer
lifecycle test allowance derives the existing inner deadline plus cleanup.
All five packaging inventories pass: `evidence/P03/repository-hygiene/20261023T190812.781666Z/report.json`.
Prior wrapper/Go-fault/scanner failures remain retained by OG22's continuation;
no original OG04 full-acceptance scenario is closed by this participation.


## Reviewed 64-job continuation — 26 October 2026 (bounded verification)

J57: add links to later bounded engineering guides while retaining historical scaffold statements. Complete shared CI/lifecycle/packaging is current; no foundation full-original acceptance is promoted.

Read owning plan/checklist/validation, exact tracker prerequisites and actual OG01
lessons; CP-001/002/005/006/007/009/018/023/026/027 apply. Coverage/preflight,
full submitted diffs, base hashes and primary corrections are retained at
`evidence/planning/small-agent-64-integration/20261026T025439.802214Z`. Most additions extend existing tests; only the distinct release
constructor contract adds a method. No unique prior assertion is weakened.

Current combined Node run passes 43 methods in 0.433 s; eight existing
Chromium/Firefox synthetic-workspace journeys pass across root/subpath
(26.283/21.317 s); current shared CI, eight lifecycle and five packaging cases
pass (84.535 s wrapper). First postal Node resolution failure is preserved at
`checks/models-first`; corrected current run is `checks/models-final`. These
are bounded model/rendered/shared results. Earlier native/browser commands and
source snapshots retain their historical scope; no new actual-source/native
engine/India/device/operator/production/original scenario result is claimed.

All 64 preparation jobs are reviewed: 60 patch jobs integrated with corrections,
J49/J64 implementation findings resolved, J63 correspondence verified and J62
already covered. Final canonical closure/metadata outcome is in the same run
folder and execution `small_agent_64_integration`. Unit/full-original acceptance
remains open; no whole-unit lessons file is due.


## Host performance and post-test retention — 26 October 2026 (verified bounded fixes)

Direct user authority: investigate persistent system slowdown and high disk use,
fix observed performance/lifecycle issues and remove unwanted completed-test data.
Food Delivery work is explicitly left running. Read current shared pitfalls, OG04
plan/checklist/validation, OG01 actual lessons, cleanup/telemetry and automation
preflight. CP-001/002/006/008/009/013/017/018/023 apply.

Preflight and original snapshots: `evidence/maintenance/performance-review/20261026T061650.488330Z/preflight.json`. Existing maintenance safety cases own allowlists, references, symlinks, labels, mounts/process fences and APFS preservation. Extend those cases for partial cache retention and successful export disposal; add distinct orphan-fixture selection and real TERM/finally tests to the existing suites. Existing timeout/child-group test remains intact. Select maintenance/foundation units, one existing native hygiene inventory and the actual old orphan cleanup; no browser or full Go race rerun is justified by tooling-only changes. Expected unit 10–30 s, hygiene 60–180 s, orphan 10–30 s; measured audits/hash validation separate.

Observed: 97% disk usage (~13 GiB free), 19 GiB swap on 16 GiB RAM,
active Food Delivery Java jobs, an 8 GiB-configured Docker VM, two unprotected
41-hour controls fixtures with no final report, ~4.6 GiB successful unused image
exports, and a failed cache audit because two canonical proof inputs live inside
the Go cache. Do not infer an application request-path CPU leak from these host
observations. Retain first audit failure and all old evidence.

### Verified corrections and cleanup

The controls and hygiene harnesses now use the existing owned command-group
supervisor and TERM/INT handler, preserving normal cancellation through teardown.
Hygiene marks resource creation as attempted before invoking Docker, closing the
daemon-create/CLI-return cancellation interval. Successful exports are removed
only after full inspection, exact digest verification and successful cleanup;
failed/interrupted/changed exports remain. Both hashing paths stream file bytes.

The cleaner's whole-cache refusal was replaced by granular disposable-entry
selection, retaining both proof files and their ancestors. Schema lock/package
files remain. Exact old successful hygiene exports require passed receipts,
current matching hashes, no canonical/mount/open references, safe paths and age.
Exact old private controls orphans require matching labels/runtime, no active
runner/resource protection and a missing or terminal receipt; stop gracefully,
then remove without force and release the owned anonymous fixture volume.

Existing-suite extensions pass: 17 maintenance methods, 10 foundation methods
(including real signal/child/finally observation). First native hygiene passes
in 20.848 s. Source review then closes the attempted-creation registration
interval; final five-case native hygiene passes in 54.304 s with inherited
GOMAXPROCS=2 after cache reclamation, with its successful export absent. Earlier
native proof remains separately retained. No Go/browser application code changes
or repeated full application race/browser matrix are claimed. Contract checks,
Python compilation and diff checks pass.

The main audited application at
`evidence/maintenance/cleanup-runs/20261026T063020.480482Z/report.json` removes
86 exact successful exports, ten schema installations and unreferenced cache
entries: 9,450,582,016 allocated filesystem bytes (~8.8 GiB), plus two orphaned
containers and their anonymous test volume. It takes 144.187 s, including
reference/open-file/ownership rechecks and deletion. The distinct image receipt
`evidence/maintenance/image-cleanup-runs/20261026T063326.519303Z/report.json`
removes three unused old project images, preserving current/pinned images.

The first audit failure is
`evidence/maintenance/cleanup-runs/20261026T061648.678239Z/report.json`;
no deletion occurred there. Tests and correction do not overwrite that receipt.
151 recorded manifest files retain exact bytes; 26 protected input checks include
all 18 acquired/uploads, original documents, lockfiles and both cache proof files.
Three failed/incomplete hygiene exports remain, and all three intentional preview
containers remain running. Food Delivery continues as the user directed.

Host samples move from ~13 GiB free/~19 GiB swap to ~29–31 GiB free/~11–12 GiB
swap, with continuing external workload variation. These changes are observations;
do not attribute the entire swap/free-space difference to MapsService cleanup or
claim the whole machine's slowdown is resolved. Final idle cleanup removes only
disposable cache entries created by final verification. Exact final receipts,
input/artifact hashes and measurement commands belong to
`evidence/maintenance/performance-review/20261026T061650.488330Z/report.json`.
No original package/scenario/unit/India/device/operator/production status advances;
no completion-only lessons file is due. CP-033 records this reusable observation.


## Work atlas supporting tooling — 26 October 2026

Direct user request: dependency/status UI for every item, with active jobs by
session. Applicable pitfalls: CP-002/006/007/009/010/018/023/033/035. Read the
OG04 plan/checklist/validation, OG01 observed prerequisite lessons and automation
preflight. Existing maps-core-review and pinned browser/owned-process helpers
were reviewed; the new dashboard tests cover a distinct read-model/HTTP/rendered
journey and session ownership contract. No native map suite duplication.

The loopback Go/TypeScript dashboard includes every main-plan package, original
scenario, feature and requirement, with owner/checklist/validation links. It
preserves original dependencies and displays maps-only overrides separately.
Recorded local proof never becomes full acceptance. Source gates propagate
through the original graph. Readiness labels are planning guidance; inspect the
owner before selecting remaining work. The older completion review is explicitly
dated beside newer shared receipts. The research supplement stays separate.

Job tracking is read-only: explicit chat/package registration, unique instance,
per-second supervisor heartbeat, fifteen-second stale cutoff and final outcome.
Optional host observations expose executable names/resource usage, no command
arguments or environment. Missing ps/lsof permissions preserve registered-job
visibility; unregistered ownership is unknown. Codex chat activity is the
separate timestamped app snapshot (up to 50 recent plus pinned), not a live app
connection. The wrapper retires its owned process group on normal cancellation;
fixture cancellation receipts remain distinct from successful verification.

Observed failures: standalone TypeScript initially collided with DOM globals;
explicit module scope fixes the compiler error. The initial sandbox browser
launch and process cleanup were denied; the separate authorised local run owns
its fixtures and exact failed listener cleanup is retained. A decorative arrow
changed an evidence link's exact accessible name; explicit labels fix that
without weakening the browser assertion. First attempts remain at
`evidence/P03/work-dashboard/20261026T094719.336702Z` and
`evidence/P03/work-dashboard/20261026T094853.018642Z`.

Final verification: evidence/P03/work-dashboard/20261026T100248.367287Z/report.json (20.001 s),
five Go race tests, TypeScript/build, all three selected browser cells,
contracts-check and repository guard. The explicit unavailable-process/stale-PID
regression also passes at `evidence/P03/dashboard-heartbeat-tests/20261026T095511.322237Z/report.json`.
Cleanup: `evidence/P03/work-dashboard-cleanup/20261026T095403.380929Z/report.json` retires only the
first failed listener after exact executable/port confirmation and verifies
8810/8820 remain healthy. No Docker fixture or large data build was created.
No full native/physical-device/source/India/production or OG04 acceptance is
claimed. UI usage and the preflight/reuse/runtime decision are in
`docs/development/WORK-DASHBOARD.md`; reusable verification is
`python3 scripts/implementation/verify_work_dashboard.py`.

Final graph-fit review lowered the zoom minimum to permit fitting every column
inside narrower panes; the existing rendered journey now independently checks
scroll width against viewport width. All three browser cells and the complete
small selected verification pass on final source at `evidence/P03/work-dashboard/20261026T100248.367287Z/report.json`. Final supporting
metadata/service receipt: `evidence/P03/work-dashboard-final/20261026T100400.310431Z/report.json`.

## 26 October — work board reviewed engineering and remaining gates

User requested the board reflect the completed independent engineering review.
Read OG04 plan/checklist/validation, OG01 observed lessons, automation and current
source/tests; applicable CP-002/006/007/009/010/018/023/035. Existing dashboard
projection tested prerequisite readiness but ignored ready_35_engineering and the
reviewed per-package results. Its Can progress counter therefore stayed 35.
Extend the existing read model and browser journey to consume explicit reviewed
scope, show remaining acceptance beside current results, and expose the latest
review receipt. Do not change package/scenario/dependency/source acceptance or
claim the original package is complete. Missing/invalid review evidence must
never silently become completed engineering. Preserve the previous review bytes.

Coverage/reuse: extend existing readiness, inventory/freshness Go methods for
explicit review, invalid/stale/duplicate IDs and source-cache refresh. Extend the
same rendered graph/list/scenario/activity journey with independent expected
review counts, filtering, current result and remaining gate/evidence assertions.
Keep its existing original dependencies, scenarios, source restrictions, jobs,
no-console-error, full inventory and narrow-layout checks. Existing three cells
(Chromium/Firefox desktop, Chromium narrow), pinned strict TypeScript, focused
Go race, contracts-check/repository guard; expected 1–2 minutes plus compilation.
No native map-engine or application change warrants a wider regression. Own and
retire test services; replace only the verified dashboard listener on 8820 after
passing, preserving the map on 8810. Exact baseline/hashes and attempts are in
`evidence/P03/work-dashboard-review/`.

Verified `evidence/P03/work-dashboard/20261026T123952.405426Z/report.json`:
six Go race methods (including seven invalid-review subcases), strict TypeScript/
Go build, all three existing browser cells, contracts-check and repository guard
pass in 22.514 seconds. Screenshot review confirms 35 reviewed engineering scopes,
0 prerequisite-ready independent items, 35 awaiting gates and visible current
result/remaining requirements. No browser failures/skips/flakes or retries.

Only verified listener PID 79756 (exact executable/cwd/port) was drained. The
updated dashboard is running on 8820 with explicit job/session ownership; the map
on 8810 remains ready. Live API counts, served asset hashes, original state/
checkpoint/tracker/source byte preservation and snapshots belong to
`evidence/P03/work-dashboard-review/20261026T123706.640352Z/`.
Original canonical proofs have no live inputs among the actually changed
files; their historical closure is reused rather than rehashed across the entire
repository. The prior ready-35 assessment remains in the previous session's
hashed final-sources snapshot and this correction's baseline. Explicit new
per-row scope fields do not mark any original acceptance complete.

## 26 October — source receipts, responsibility projection and phone preview preflight

User requests accurate documents/board for already-provided publisher information,
HTTPS iPhone access via TryCloudflare, and mobile/tablet browser use. The prior
board/notes conflated missing uploads with agent/reviewer validation; the latest
Kaggle version-1 byte confirmation, Department of Posts PDF and directory resource
identity already exist. Reuse those receipts and the existing regional admin-tag/
polygon assembly proofs. No data re-download/parse, national build or source
admission. Record provided inputs, remaining agent validation, reviewer/operator
choices and deliberately deferred work separately. CP-002/006/007/009/010/018/023/
026/027/028/033/037 apply. Preserve historical exact-byte inputs before editing
canonical-linked human records; keep original statuses, commands and acceptance.

Four related parts: source-document reconciliation, board source/owner projection,
HTTPS-only configured public origin plus owned Quick Tunnel preview, and browser/
physical-device instructions. Reuse the existing public map bundle and native
engines; run a second loopback-only preview listener, preserving 8810 and the
local-only board. Current Cloudflare docs confirm temporary public HTTPS URLs
for development. Pin/download official cloudflared bytes with release SHA-256.
Keep tunnel/application lifecycle owned and log classified stage/correlation/
elapsed failures, without credentials or personal location history.

Extend existing regional configuration/bootstrap and startup tests for explicit
HTTPS origins, rejected malformed/plaintext origins and unchanged loopback native
endpoints. Extend the existing regional journey for secure origin and no mixed/
loopback asset/API requests; select Chromium/Firefox desktop and the existing
Pixel/iPhone emulated profiles plus tablet emulation. These device cells exercise
new user-requested responsive paths; emulation does not satisfy physical Safari/
GPS/VoiceOver acceptance. Extend existing dashboard tests for receipt/deferred
labels and owner actions. Expected 1–3 minutes focused/build/board plus 2–5 minutes
for five sequential remote map browser cells; network setup separately bounded.
No native engine rebuild or broad data regression is justified for origin/config
and read-model changes. Preserve first failures and exact source/browser/tool/
bundle evidence; use one final affected shared gate after final source changes.

The first HTTPS five-profile run preserves three passes, one WebKit iPhone
failure and one not-run tablet cell at
`evidence/P13/phone-preview-checks/20261026T144803.423158Z/report.json`.
The iPhone profile received matching attribution bytes but lost the MIME charset
through Playwright route.fulfill. Pinned coreBundle WebKit implementation derives
its replay MIME using contentType.split(';')[0]. A direct WebKit HTTPS fetch
independently verifies matching SHA-256, exact text/plain; charset=utf-8 and a
secure context. Keep production verification unchanged. The HTTPS-only fixture
now continues real browser transport and observes bounded response bytes directly,
retaining credential/pin/hash/no-external-origin assertions and all journey steps.
Network attachments use retained files to avoid the initial JSON reporter's
Invalid string length failure. Rerun all five profiles because the recorder path
changed, without treating the earlier three results as fresh direct-transport proof.

The first historical-preservation audit refused a concurrently edited OG02
implementation record; no canonical rewrite was applied. Retain that failure and
rerun after records/source are frozen. The first local restore/preview attempts
predated Docker readiness; they remain separate from successful current startup.
All five Docker containers from the user's screenshot were started after exact
owner/loopback-port/read-only-mount inspection; the three Martin catalogs respond.

The first direct HTTPS run
`evidence/P13/phone-preview-checks/20261026T145808.184946Z/report.json`
reaches the full Chromium journey, then correctly catches the test's controlled
503 transport outage in its expanded response audit. The legacy forward recorder
did not observe that explicitly injected response. Mark only that owned fault
with x-maps-fixture-fault=transport-outage, assert exactly one 503 with exact '{}'
body separately, and retain strict release/contract pin assertions for every
actual service response. Failed screenshot/video/trace and full response bytes
are retained. This changes test evidence classification, not product behavior.

Direct capture was then corrected to start header/body reads concurrently and
settle the audit before its assertions, preserving exact bytes rather than racing
browser resource eviction. The bounded Chromium diagnostic at
`evidence/P13/phone-preview-checks/20261026T150308.655209Z/report.json` records no
capture errors, but observes broad Canara Bank search returning ten other real
branches before the exact fixture branch. Independent current API checks show
Canara Bank Jayanagar includes the unchanged osm:node:307414664 expected target.
Use that distinguishing locality; keep exact expected ID/canonical geometry and
1.29 km native route untouched. This is fixture query disambiguation, not a search
ranking acceptance change. Run Chromium + WebKit iPhone first, then the remaining
three profiles on identical source bytes rather than rerun already-passing cells.

Chromium completes the full direct HTTPS journey at
`evidence/P13/phone-preview-checks/20261026T150458.638924Z/report.json`.
Its WebKit iPhone cell completes the route/search/map assertions, then flags the
new no-overflow assertion immediately after portrait restoration. WebKit layout
and map resize settle asynchronously. The final assertion now polls the same
strict width condition for at most five seconds after rotation rather than
sampling immediately, and retains measured viewport/document widths. No product
CSS, width/overflow acceptance or physical-device gate is altered. A five-profile
current-source rerun determines whether this is measurement timing or a persistent
layout problem; a failure remains a failure until that evidence exists.

The iPhone overflow persists after the bounded layout wait in
`evidence/P13/phone-preview-checks/20261026T151826.790401Z/report.json`;
Android passes in that same selective run. A direct diagnostic measures a
390-pixel viewport and 398-pixel document: only the top map-version banner
extends to x=398. It reuses map-notice outside .workspace, so its relative
position inherits left:8px without the workspace's width constraint. Give this
banner its own release-notice class with automatic offsets, margin and wrapping;
retain all controls, source text, strict width condition and map overlay styles.
Current strict web build passes. Build the phone preview into its own web folder
and restart only its owned supervisor; native/local map/board and retained
Martin previews stay running. The temporary hostname changes on restart.

The current shared CI (239 race methods), eight lifecycle and five packaging
cases passed before this small React-class/CSS correction. All Go inputs remain
unchanged; retain that proof's executed web-source snapshots and supplement with
the current strict web build and full HTTPS browser/device matrix. Another broad
native lifecycle run adds no risk coverage for this two-file layout change.
Final source preservation must run only after these source/record edits freeze;
the second audit also correctly refused a fixture edit during hashing, applying
no canonical rewrite. Both failed audits remain retained.

Final HTTPS proof passes at
`evidence/P13/phone-preview-checks/20261026T152707.364258Z/report.json`:
five of five current Chromium/Firefox/Android-emulated/WebKit-iPhone-emulated/
WebKit-tablet-emulated journeys, zero failures/skips/flakes, 210.301 seconds.
Exact current request/response/MIME/hash/pin/credential evidence, source snapshots,
rotation widths, screenshots and native public operations are retained. The
corrected banner fits the iPhone viewport after rotation. Physical Safari/GPS/
VoiceOver, national/source/private/deployed-production acceptance remain open.
The final board suite is rerun after publishing this receipt/link; final current
source/runtime evidence is in the source-phone-board receipt named in PROGRESS.

The corrected compiled web assets are also installed in the retained local map
with assets copied before atomic index replacement. Existing older assets remain
for open browser sessions; the previous index is snapshotted. No native services,
source bundle, original data or active production release is replaced. Current
five container catalogs/services and both local pages remain reachable.

Final source-stable board proof:
`evidence/P03/work-dashboard/20261026T153308.869034Z/report.json` passes
seven focused race methods (including invalid/stale/duplicate review/receipt
subcases), strict build and all three Chromium/Firefox/narrow browser cells,
contracts-check and repository guard in 33.871 seconds. The immediately preceding
board attempt `20261026T153155.621293Z` passed its checks but correctly recorded
source_drift while the completed guide/link were being saved; retain it separately.
The current record is frozen after the verified URL and guide are saved.

Current shared receipt:
`evidence/P13/pool-regressions/20261026T150638.785858Z/report.json` has 239 Go
race methods, eight lifecycle and five packaging cases. Its two pre-layout web
inputs retain exact baseline snapshots; current strict web build and five HTTPS
browser profiles verify the later React-class/CSS correction. No Go/shared native
contract changed after that shared run. Physical/source/whole-unit/production
acceptance remains unpromoted. Final evidence and live service checks are bound
by `evidence/P03/source-phone-board/20261026T143650.513292Z/report.json`.

Final frozen historical preservation passes at
`evidence/P13/regional-history/20261026T153530.593183Z/report.json`:
all 150 canonical closures audited, 123 affected proofs rebound to exact retained
historical bytes, original commands/results/statuses unchanged, no errors and
original source documents preserved. The first two refused audits remain separate.
Execution JSON is formatting-compacted only as needed under the unchanged source
size guard, with semantic equality, before/after hashes and all records retained.
The final receipt runs contract/plan/repository/doctor and execution integrity,
checks the source/data protection set and verifies board/map/HTTPS/retained preview
liveness. No original scenario/package, source admission, identity unlock or
production active release is newly accepted by these supporting changes.


## Dashboard open checklist reconciliation — 26 October 2026

User reported that Engineering remaining = 0 contradicted unfinished owner
checklists. Audit confirms the model reads review rows but never owner checklist
bytes. Its actionable category is a narrow scheduling result, not total unfinished
implementation or acceptance. Baseline: 104 packages, 69 without locally_verified
original status, 909 unchecked source entries across 35 owners (includes future,
repeated gates and historical mixed notes; not 909 distinct unfinished features).
Baseline source hashes, exact entries and live snapshot: `evidence/P03/dashboard-checklist-reconciliation/20261026T162502.008814Z/audit.json`. No checkbox or original status is cleared by the correction.

Applicable pitfalls: CP-002/006/009/010/018/023/033/037. Read OG04 plan,
checklist/validation, shared automation and OG01 actual prerequisite lessons.
Coverage/reuse preflight: existing model inventory/readiness/review/cache and
read-only HTTP tests already cover status preservation and receipt validation;
extend those for pending counts, deduplicated checklist bytes and checklist-only
cache edits. Add a separate small checklist parser/fault method only for the new
Markdown/source-boundary contract (nested checks, code examples, missing/unsafe
source). Extend existing Chromium/Firefox desktop and Chromium narrow journeys
for open totals, the renamed ready-only filter, owner checklist navigation, exact
open text and original proof/scenario preservation. Reuse pinned browser tooling,
job fixture and owned-process cleanup. Run the existing dashboard verifier
(focused Go race, TypeScript/build, three browser cells, contracts-check and
repository guard); expected 1–2 minutes excluding cold build. Native map, India
imports, full product regression and source reparsing are unaffected and unneeded.

Observed first run: all eight Go race methods/build pass; sandbox browser launch
fails before UI, retained at evidence/P03/work-dashboard/20261026T162911.417602Z/.
Selective retry reuses exact passing race/build bytes. It reaches the new UI
assertions but later times out at the existing graph navigation within the
unchanged 45-second journey. Two external phone-preview documentation/source
files change concurrently and correctly invalidate the final source closure;
retain evidence/P03/work-dashboard/20261026T163103.053287Z/. Revised coverage
decision: separate checklist navigation into its own isolated existing-suite
desktop test for distinct source-checkbox diagnosis, preserving all assertions
and deadlines. Selected browser inventory expands from three to five cells,
estimated 1–3 minutes with shared source/build/job fixtures. No full product
acceptance or native/source imports.

Continuation after usage reset: live API/asset replacement is verified by exact
listener PID/executable/cwd/port, with the map on 8810 still responding; receipt
is in the dashboard-checklist-reconciliation directory. Read-only package-heading
audit independently matches all 69 unchecked package headings to the original
tracker's 69 open statuses. Standard Chromium element-stability waits still time
out under measured extreme host load; the focused failure is retained at
evidence/P03/work-dashboard/20261026T164744.956544Z/. No unrelated Java job is
stopped and no stability wait/deadline is relaxed. Isolate dashboard Chromium
from inherited map-only software WebGL flags, retaining the pinned sandboxed
browser (no WebGL contract exists here). Extend the existing parser for wrapped
checkbox obligation text and historical paragraph isolation; run the same scoped
eight race methods/build/five selected browser cells/contracts/repository gates.

The next seven-cell attempt retains three passing Chromium journeys and the
Firefox source/status pass. Firefox then times out locating Search after feature
navigation; remaining cells are not executed. Retain the full attempt under
evidence/P03/work-dashboard/20261026T165553.205035Z/. Inspection also confirms
inactive scenario/feature/graph collections remain mounted; releasing inactive
DOM is a real bounded resource improvement. Rebuild from the unchanged snapshot
on return and extend existing assertions for released hidden collections and
returning inventories. No forced clicks, actionability/deadline changes or
source/acceptance promotions. The final same seven-cell run follows this source
change; full counts and failures are recorded by the verifier.

Final source-stable verification: `evidence/P03/work-dashboard/20261026T165957.603089Z/report.json` passes in 91.667 seconds:
eight focused Go race methods, seven browser cells in 81.341 seconds, strict
TypeScript/build, contracts-check and repository guard. Zero skips/flakes/retries.
Retain all earlier attempts: 20261026T162911.417602Z (sandbox launch),
20261026T163103.053287Z (journey deadline plus concurrent source drift),
20261026T163416.816721Z (Chromium actionability),
20261026T164744.956544Z (focused actionability),
20261026T165140.217797Z (two Chromium passes; Firefox legacy timeout), and
20261026T165553.205035Z (three Chromium/source Firefox passes; later Firefox
actionability failure). No earlier pass or failure is relabelled as final scope.

Final records retain 69 open original packages (61 core, eight future),
909 unchecked entries across 35 owners, 35 bounded review slices and the narrow
ready scheduling category separately. Seven screenshots visually retain normal
desktop/narrow layouts; source, exact text/lines, filters, original graph/proofs,
scenarios/jobs and released/reconstructed collections are verified. Each of the
69 unchecked work-package headings independently matches original tracker open
status. Only three new supporting checkboxes are appended to this owner; all
prior checkbox bytes and original acceptance remain intact. No source parsing,
new dataset, identity unlock, unit closeout or production promotion occurs.

Live replacement/asset, original-state and final source/cleanup receipts are
under `evidence/P03/dashboard-checklist-reconciliation/20261026T162502.008814Z/`. The active map stays on 8810 and
the intentionally retained read-only board on 8820; test-owned groups are retired
by the existing runner on every attempt. No whole-unit lessons file is due.


## Requested runtime restoration — 26 October 2026

The five exact owner-labelled containers were stopped with exit 255 and no OOM flag. The existing map/board/tunnel children were still present; native outages caused map readiness 503. Existing verified mount/loopback/volume ownership was checked before starting those five containers only. The missing phone supervisor was replaced by a detached supervisor after exact old child command verification; its heartbeat is fresh and the new HTTPS origin is checked externally. No imports, new data or production release occurred. Operational receipt and linked location/browser results: `evidence/P13/runtime-restoration/20261026T162153.935039Z/closeout.json`.

Final live API/assets verify 69/909 across 35 owners, 45 exact source
fingerprints, the original package-heading set, wrapped obligations, a fresh
explicit supervisor heartbeat and unchanged map availability. The first live
probe expected the wrong display enum (`running` versus the documented
`running_reported_by_supervisor`); preserve live-assertion-first-failure.json
and the corrected fresh-instance/session check separately. No runtime change
was needed for that oracle correction. Final desktop and narrow screenshots
were visually inspected; all seven source-stable browser cells remain retained.

Disk remains constrained, so the required audit was run: `evidence/maintenance/cleanup-runs/20261026T170342.052504Z/report.json`.
It safely refuses active repository Python runners (3211 and 10099), including
the intentionally retained board supervisor; executable/cwd identity was
inspected, and no unrelated runner is stopped. The audit deletes no cache,
Docker fixture, source, upload, evidence or active resource. Keep that failed
audit distinct from the passing dashboard verifier and live receipt.

Final source reconciliation also observes concurrent phone-status/guide changes
and two appended checked support entries each in OG09/OG25 from the separate
location work. Exact diffs were inspected; source/production policy and every
original open package/checkbox remain unchanged. The live board correctly
refreshes to 790 checked / 909 unchecked entries; the dashboard adds only its
three checked supporting entries. Do not relabel the earlier seven browser cells
as executions against later metadata. Retain exact verified bytes and document
this metadata-only delta.

The closing source guard found the full execution-state JSON rewrite above its
10 MB cap. UTF-8 encoding alone was not the cause/fix. Preserve baseline source
bytes for unchanged work/scenario values, merge only small current metadata and
retain concurrent supporting records. Parsed values are identical and the
unchanged source guard passes after correction. The live first-probe, concurrent
source, JSON-formatting and corrected guard receipts are retained in the final
dashboard-checklist-reconciliation directory. No acceptance gate is weakened.


## Low-space cleanup and recurring automation — 26 October 2026

User explicitly requests current MapsService storage reclamation and automation so repeated manual requests are unnecessary. Read OG04 plan/checklist/validation, OG01 actual lessons, CLEANUP.md and CP-006/009/013/018/033. The disk has 9.2 GiB free (98% used); initial du counts ~68 GiB generated tooling and ~60 GiB evidence, with APFS shared extents counted more than once. All five map containers remain active and protected. The existing cleanup audit at 20261026T171854.884781Z refused two intentional read-only supervisors (phone 3211 and board 10099), deleting nothing.

Coverage/reuse preflight: existing maintenance tests own cache/reference/symlink, successful-export, Docker ownership, process visibility, APFS hash/metadata/rollback and independent-write guards. Extend the existing process classifier coverage only for exact registered fresh preview/board supervisors whose children are verified serving the fixed non-cache runtime. Unknown jobs, stale records and child identity changes must still refuse. Reuse the same classifier in cache/image and APFS tools. Run the existing maintenance suite (~10–30 seconds), actual audit/apply, bounded duplicate-build pilot/full and independent service/protection receipts. No application change or broad product/native/browser regression is needed for storage-only maintenance. Automation will invoke a threshold-based safe maintenance wrapper and remain quiet for unchanged/non-actionable checks; it must never globally prune Docker, delete evidence or stop unrelated work.


## Checklist reconciliation — 26 October 2026

Direct user request: mark completed checklist steps and state actual remaining
work. Reviewed this owner's plan, checklist, validation scope, prerequisite
records and OG01's observed lessons, the shared CP-002/006/007/018/037 rules,
current execution data, later owning receipts and the common 35-package review.
The immutable baseline and every per-entry decision/proof hash are in
`evidence/planning/checklist-reconciliation/20261026T171641.420963Z/`. This is document reconciliation,
not newly executed application/engine/source/India/device acceptance.

Unchecked owner entries change from 13 to 8. Existing
checked history, original work/scenario IDs and full requirements are preserved.
Completed bounded steps are checked with their actual retained proof; mixed rows
separate done engineering from remaining full/product/deployment gates. Repeated
historical scope limits stay as notes linked to the final unchecked unit review.
Current remainder: Ready-data/identity recovery in P03-T008 and future authentication redirect variants in P03-T010 remain open before whole-unit acceptance. Bounded lifecycle, telemetry, constrained-resource and dashboard engineering are verified; whole-host capacity is not established.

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


## Verified low-space upkeep and automation — 26 October 2026

The user explicitly requested current reclamation and recurring maintenance.
Cache cleanup removes ~1.6 GiB of unreferenced Go/npm entries, keeping canonical
cache inputs. APFS sharing independently verifies 1,467 reclaimed target hashes;
all logical paths and failed/passing evidence bytes remain intact. Observed free
space rises from about 9.2 GiB to 29.2 GiB; physical observations and the
audit's logical duplicate totals are recorded separately. Both the generated
binary and retained-artifact pilots pass. Initial busy-runner and subsequent
process-visibility deferrals and metadata-difference refusals stay retained.

The exact phone/board supervisors require fresh registry and child-parent/command
identity before being exempted from build checks. Unknown or changed jobs remain
guarded. The coordinator stops when a real runner appears or inspection becomes
unavailable, retains already committed results and retries on a later safe run.
Native maintenance safety tests cover failed audit admission, healthy/busy no-op,
partial cleanup deferral, incomplete visibility, APFS metadata/rollback and future
write isolation. No application or original scenario/whole-unit acceptance changes.

The active hourly Codex heartbeat `mapsservice-safe-disk-cleanup` invokes
`python3 scripts/maintenance/auto_cleanup.py --apply`. It starts cleanup below
25 GiB, caps scheduled APFS sharing at 200 files, preserves sources/toolchains/
active services/evidence/other projects and stays quiet for non-actionable checks.
The healthy end-to-end invocation records not_needed and launches no cleanup.
Local scheduled runs require the Mac and app to remain available, as confirmed
by official scheduling documentation. Current receipts, source hashes, automation
configuration, protected manifest/original checks and service checks:
`evidence/maintenance/low-space-review/20261026T172000Z/report.json`.

## Manual cleanup and cancellation follow-up — 28 October 2026

The user supplied broad size/prune estimates, requested safe deletion and then
explicitly canceled the scheduler. App `automation_update` confirms the exact
task was deleted; its configuration file is absent. No task was recreated.
The read-only baseline and policy snapshots are in
`evidence/maintenance/manual-prune-review/20261027T202236.644444Z/`.
Applicable CP-006/018/023/033 remain: preserve current proof, all failed evidence,
original data/uploads, active resources and unrelated projects.

The exact retirement audit selects 85 old successful binaries. Guarded apply
removes 83, preserves two opened/newly protected files, and observes
476,569,600 additional free bytes for 1,171,641,458 logical bytes removed.
Manual cache/duplicate upkeep is serialized; its 898-copy pass has negligible
net recovery. Two historical 200-file receipts repeat all 200 exact path/hash
pairs. Root cause: duplicate auditing remembers target paths only, leaving the
source and one known representative to be re-proposed on every run. Index both
ends of each committed sharing receipt, preserving the one-representative rule.

Coverage review: existing suites cover cache/ref/link/process/mount selection,
APFS metadata/atomic rollback/future-write isolation and successful executable
unlink. Two new tiny read-only audit tests cover the distinct selection gap:
zero re-proposal after committed sharing; one new copy with one representative,
including retirement of the original source. Initial harness AttributeError is
retained; the corrected tests reproduce both old behavioral failures against an
exact saved source. All 36 methods then pass with the fix in 0.162 seconds.
No product/browser/native acceptance regression or test scope expansion is needed.

The corrected actual audit finds nine groups/498,952,531 logical duplicate bytes
instead of 900 groups. The first apply was not executed because approval review
could not complete after a usage limit; preserve that review failure separately
from the subsequent authorized resume after reset. Final guarded apply passes:
four copies/38,657,204 logical bytes, 20,664,320 observed additional free bytes;
metadata/open-file refusals stay protected. Canonical manifests do not reference
the modified audit source. Old raw audit receipts are historical maintenance data.

Actual commands, failed/passing test logs, audit-before snapshot, scheduler
confirmation, read-only size estimates and final preservation are retained in
the review directory. No work/scenario status or production gate changes.

## Later disk-growth cleanup — 27 October 2026

The user reported evidence growth and explicitly requested reduction/deletion.
Fresh read-only inventory records 80.56 GiB logical/82.76 GiB reported allocated
in evidence and 53.52 GiB in tools. Phone-preview-checks accounts for 28.71 GiB,
including 19.80 GiB modified today. The shared releasepool recorder retains both
UTF-8 and base64 response bodies and attaches network JSON; retained report and
HTML attachment copies amplify storage. These are observations, not grounds to
delete required proof. Existing recorder behavior/tests are unchanged here.

Reuse CP-006/018/023/033 and the existing tested cache/APFS/retirement policies;
no new test assertions, policy expansion, product regression or application code.
The 34-method maintenance evidence from the earlier retirement review is reused
for unchanged maintenance sources. The scheduled attempt first defers without
deletion, then the user-directed coordinator removes unreferenced Go/npm cache
entries and commits independent APFS sharing for 989 duplicate files. Preserve
the failed child receipt when a real road runner starts; do not waive its guard.
Observed free-space increase during this pass is 16,990,658,560 bytes (15.82 GiB),
from 7.61 to 23.43 GiB. Logical duplicate storage represented is 24.33 GiB;
ordinary directory sizes still count shared extents. All paths/bytes remain.

The next retirement audit passes for 66 old successful unreferenced executables
(906,305,103 logical bytes). Its apply defers with zero removal for active work.
Independent verification hashes all 989 reclaimed targets, verifies separate
inodes and all 25 original datasets, and preserves all 355 baseline canonical
manifest hashes. Every pre-existing container remains and the map returns 204;
the board was already stopped before this cleanup. No original source, failed
evidence, toolchain, current proof or service is removed. Later free-space changes
from concurrent acceptance work remain separate from the measured cleanup pass.

Exact inventories, commands, retained deferrals, hashes and preservation:
`evidence/maintenance/storage-growth-review/20261027T135027.615123Z/`.
Coordinator: `evidence/maintenance/automatic-cleanup/20261027T135153.069926Z/report.json`.
No original scenario/package/gate status is promoted or edited by this maintenance.

## Successful build retirement preflight — 27 October 2026

The user requested deletion of currently unneeded data after a live assessment.
Applicable CP-006/018/023/033: preserve canonical closure, source uploads,
failed outputs, pinned tools and active resources; reuse maintenance fences.
The existing cache/APFS tests do not establish safe irreversible unlink of an
unreferenced successful runtime. The new focused tests cover that distinct
boundary, including actual isolated unlink, successful exact-hash receipts,
failed/unfinished/changed/referenced/recent/link refusals and latest-owner retention.
The final scoped maintenance suite has 34 methods and runs under one second;
no application/browser regression or scenario promotion is involved.

The first audit retained an AttributeError before deletion because a historical
binary hash field was scalar. Such fields now provide no deletion authority;
the new shape-refusal case passes. The next audit selected 1,386 files/17.58 GiB
but deferred with zero deletions when a real area/browser runner appeared.
Sources, baseline, selection preflight, test logs and subsequent results belong
to `evidence/maintenance/build-retirement-review/20261027T070411.904813Z/`.
The first failed/deferred audit receipts remain under build-retirement.

The subsequent exact audit and apply pass at
`evidence/maintenance/build-retirement/20261027T070759.183994Z/report.json` and
`evidence/maintenance/build-retirement/20261027T070907.311723Z/report.json`.
All 1,386 reviewed files are removed (18,879,987,803 logical bytes); observed
free space increases by 6,570,549,248 bytes during apply. APFS sharing explains
why logical removal and observed physical recovery differ. No evidence, source,
upload, toolchain or active-service path is removed. Another real test runner
then defers additional existing-coordinator cleanup without mutation at
`evidence/maintenance/automatic-cleanup/20261027T071006.055786Z/report.json`.
The map returns 204 and all five retained containers run before cleanup; the
board and phone supervisor were already stopped, independently of this work.
Final preservation and current free-space observations are in the review folder.

Preservation verification first compared the complete container list for equality
while independent acceptance work added three fixtures. All five pre-existing
containers remained; the corrected check requires retention of the baseline set
and records additions separately. A later readiness observation returned 503,
then 204 on a fresh probe without intervention; its cause is unestablished.
Retain both first checks separately from the final result. All 25 content-addressed
source originals hash correctly, deleted paths have no overlap with current
canonical references, and protected baseline hashes/statuses are unchanged.

## 28 October 2026 — current-disk maintenance and campaign inventory

Read owning plans/validation, current guards and CP006/018/023/033. Extended the existing provider-classification method, without expanding the deletion allowlist: only the exact bundled CUA executable/provider and installed owner/version/regular preload with its exact SHA256 are exempted from the busy guard. Changed/symlink/extra-argument/query/nonbundled variants remain refused. All36maintenance methods pass; outputs are retained under `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z`. Initial false-busy receipt `evidence/maintenance/cleanup-runs/20261028T070136.690020Z/report.json` is retained.

User selected the current disk after safe cleanup. Guarded apply `evidence/maintenance/cleanup-runs/20261028T070519.612875Z/report.json` removes10disposable cache/schema-node directories and no Docker resource; observed free8,702,816,256→11,478,913,024bytes. Old successful executable retirement `evidence/maintenance/build-retirement/20261028T072949.656321Z/report.json` deletes20allowlisted executables (244,463,617logical bytes), safely skipping10. Existing APFS exact-byte sharing receipts `evidence/maintenance/build-reclaim-runs/20261028T073255.291233Z/report.json` and `20261028T073724.374735Z/report.json` share76generated and46retained-artifact copies. All268audited retained inputs independently rehash unchanged at `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/storage-sharing-preservation.json`; no original/evidence logical content is compressed/deleted. Free space fluctuates with test writes; no machine-wide recovery claim or recurring scheduler is made.

The Playwright discovery inventory fixes stale guessed count expectations while retaining every current test identity, unique assertion and zero-retry requirement. Three foundation methods pass in the shared13-gate CI. Local current model26methods have a separately retained full source closure. Fullcountry is not built by these checks; original acceptance counts remain unchanged.


## 29 October 2026 — automatic verified-build retirement

The user requested cleanup of unwanted old data, then explicitly asked for automatic retirement once replacement builds are generated. Existing manual cleanup removed unreferenced allowlisted caches/dependencies and 80 exact old successful generated executables. No unused old Docker image qualified; no global prune was run. Exact receipts: `evidence/maintenance/cleanup-runs/20261029T024959.770800Z/report.json` and `evidence/maintenance/build-retirement/20261029T025226.927830Z/report.json`. The first sandbox process-visibility refusal remains separate.

Coverage/reuse and implementation preflight is `evidence/maintenance/unused-data-cleanup/20261029T024944.135340Z/automation-preflight.json`. Relevant CP-006/007/013/018/021/023/033/041 rules apply. The new local Go/macOS filesystem watcher observes allowlisted binaries and final owner receipts; it invokes a reusable Python maintenance hook after settling. Busy or locked work defers and retries, while failures back off. No model/chat heartbeat is scheduled. The existing manual retirement policy keeps its 24-hour default. Explicit completion mode instead requires a newer final-success, exact-hash-certified executable with the same owner/name and rechecks that replacement immediately before deleting the old one. Current proof, failed/unfinished/unknown outputs, latest runtime, mounts/open files, original data and all graph datasets remain protected.

Extend the owning retirement tests for recent verified replacement, failed/changed replacement, exact same executable identity and reference refusal. Reuse all existing maintenance safeguards. A separate native test is needed for actual filesystem events, process cancellation and real isolated unlink; no product/browser suite can establish this daemon boundary. All39maintenance methods pass in0.102s; new Go race/vet/build gates pass; native event-to-retirement/cancellation passes five distinct checks in14.555s. Compiler logs retain the platform API deprecation warning; current native functionality passed. Exact source hashes and commands: `evidence/maintenance/unused-data-cleanup/20261029T024944.135340Z/automation-verification-first/report.json`; native receipt `evidence/maintenance/build-watch-native/20261029T030252.556186Z/report.json`. No source/product code from existing Maps features changed. Original scenario/production acceptance remains unchanged. Installation, current preservation and final integrity gates follow in the same cleanup record.


Final cleanup preservation passed419canonical manifests,25original datasets,both retained country routing attempts and all pre-existing containers/maps. All409audited duplicate/source hashes retain exact bytes after130APFS replacements. Full recursive accepted-evidence integrity passed65.668s; plan,contracts,doctor,repository andwhitespace gates passed. Observed overall recovery3.107GiB afternewverificationbuild/cachewrites, about37.97GiBfree. Automatic service remains waiting on actualmacOSDocuments permission; first launch is preserved, not promoted. Current execution metadata records only this auxiliary status; all accepted rows/counts remain unchanged. Exact overall result: `evidence/maintenance/unused-data-cleanup/20261029T024944.135340Z/report.json`. No completion-onlyunitlessons or neworiginalscenarioacceptance.


## 29 October 2026 — operator disabled automatic cleanup startup

The user explicitly answered “Leave automatic startup disabled”. Unloaded only com.mapsservice.build-cleanup after verifying its registered program and owned plist; retained exact plist bytes and command/identity receipts before removal. Job registration, startup plist and watcher processes are verified absent. Manual cleanup source/commands, original cleanup proof and current maps remain. No OS permission action or automatic restart is requested. Applicable CP-006/007/018/033: this is configuration/status-only work; reuse unchanged39maintenance methods and5nativechecks, verify actual job/process absence, map HTTP, accepted execution projection preservation and lightweight metadata/plan/guard checks. No new tests, product/browser rebuild or full historical re-audit is needed. Exact receipt: `evidence/maintenance/build-watch-disable/20261029T031922.831675Z/report.json`. Original scenario counts/production status are unchanged.


## 29 October 2026 — requested disk and automated-test review

Applicable CP-001/006/009/018/023/033/034/041 rules and the owning plan, validation,
checklist and prerequisite lessons were reviewed. Reuse/mapping/preflight is in
`evidence/maintenance/disk-and-tests-review/20261029T090829.778026Z/`. Existing
maintenance safety coverage was reused:39methods freshly pass, including native
APFS metadata/rollback/independent-write contracts;19national QA/source methods
also pass. No duplicate cleanup test or broad fixture rebuild was added.

Removed79exact old successful unreferenced executables and unreferenced cache
entries. A verified20-file sharing pilot preceded402further APFS replacements;
all422targets retain exact bytes and separate inodes. Independent preservation
checked594unique source/target hashes,419current canonical manifests and3source
documents. The failed32search work deletion was separately approved by the human:
1,444files/34,410,454,910logical bytes retired, original upload and diagnostics
retained, exactly one Docker restart and the same seven containers restored.
First process-visibility/busy refusals, recovery deadline and truncated-tile
helper failure remain; the corrected8MiB helper only reused the known tile hash.
No additional restart, native import, automatic startup or scenario promotion.

The test review identified a shared-CI gap: existing browser models ran through
regional/Maps93 commands but not the13-gate CI sequence. The follow-up adds the
existing serial Node model selection to shared CI, making14gates, and includes
its test source hashes. Routing presentation, exact restricted-origin and longer
rendered interstate/retry assertions belong to OG14's follow-up record.


## P03-W04 schema identity continuation — 30 October 2026

OG07 owns complete P13-T023 (`evidence/P13/P13-T023/manifest.json`). Forward
migration0031 adds a SELECT-only application migration-identity view for spatial
startup, retaining all first30migration bytes and private-ledger/DDL/role/lock
denials. The existing native foundation now has7groups, including exact
current/name/hash/pending/future/cancellation schema checks and least privilege.
Current proof is `evidence/P13/upgrade-native/20261030T021426.005899Z/report.json`;
all14sharedCIgates also pass. No source/Java/deployed/whole-unit/production
acceptance is inferred; OG04 remains in progress.

## Scoped cleanup lookup correction — 1 November 2026

Applicable pitfalls: CP-006, CP-008, CP-018 and CP-033. The idle dry run
20261101T122859.398630Z was interrupted after 421.77 seconds while repeatedly
scanning the complete proof-reference set. Extend the existing reference/symlink
test with 10,000 unrelated proof references: the original implementation fails
its deterministic one-pass bound (3 iterations); filter cache references once.
The next read-only Docker audit passes in 34.34 seconds, with unchanged deletion
allowlist, proof/mount/process/symlink fences and no Docker removal.

A retention-only `--keep-cache-since` option preserves files modified at or after
a timezone-qualified boundary plus their parents. The existing cache test now
covers old/equal/new timestamps, canonical protection and default behavior. Warm
cache retention exposed a second repeated descendant scan; retain the interrupted
102.86-second apply receipt, which removed only the three approved schema installs.
Index protected ancestors once. A concurrent scanner-install activity correctly
refuses a separate apply before mutation. The final idle filesystem-only apply
20261101T124546.249992Z passes in 68.64 seconds, removes 287,972 older unreferenced
cache entries and keeps the cache from the new SDK installation boundary.
Observed free space increases by 4,972,302,336 bytes in that final apply; the three
schema installations were retired separately (385,044,480 allocated bytes).
These filesystem observations do not establish guaranteed APFS physical savings.

All 42 maintenance methods pass after the final source change. No Go/product/UI
source changed in this cleanup unit, so the exact-current shared CI remains
reusable; full Go/native/browser runs add no distinct risk coverage here. All
failed/interrupted receipts, Grype partial databases, Planetiler failed OCI,
original uploads, pinned tools and active/Java/provider services remain retained.
No Docker deletion, original scenario pass or whole-unit completion is claimed.
Exact preflight, source before-bytes, failed/passing tests, final receipts and
historical preservation: `evidence/acceptance/supply-chain/20261101T115457.815110Z/cleanup-lookup/`.
