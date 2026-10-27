# Work atlas — local dependency and session dashboard

**Plan amendment — 27 October 2026:** P05-W01–W05 are reopened for integration of the existing Java IdentityService/ApiGateway. Their old scoped passes remain historical. This can increase open-package totals while removing duplicate implementation responsibility. The [reuse plan](../implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md) defines the current work and conditional OIDC-only procedure.

User authority: 26 October 2026 request for an interactive dependency/status UI,
every work item, and active jobs grouped by session. Supporting OG04/P03-W05
engineering tooling; this does not advance any product acceptance gate.

## Use

```sh
python3 scripts/implementation/work_dashboard.py serve
```

Open http://127.0.0.1:8820/. Stop with Ctrl-C. The server binds loopback only,
reads the current checkout and provides no plan/job mutation or command endpoint.
It reuses the pinned Go and browser TypeScript tools already installed in the
checkout. No new packages, cloud service, data parsing or Docker fixture is needed.

Every original main-plan package is visible, including future extensions marked
inactive. Separate views include all original acceptance scenarios, requested
features and requirements. Each package links its owning plan, full checklist,
implementation and validation, plus recorded proof and human responsibilities.
The research supplemental plan stays separate and is not activated or combined.

Graph arrows preserve original dependencies. Explicit maps-only prerequisite
overrides are shown separately. Source gates propagate through the **original**
prerequisite closure. Engineering readiness uses the authorised maps overrides.
“Verified locally” and verified-scope badges refer to recorded local engineering
evidence. “Packages still open” counts original tracker statuses that are not
locally verified (the 26 October snapshot had 69: 61 core and eight inactive future
packages; current totals come from the tracker), independently of scoped review or scheduling readiness. It is not a
production acceptance count. “Ready independent work” is the narrow scheduling
category outside verified review slices; zero in that category never means zero
unfinished implementation, integration or validation.

“Verified review slices” refers only to the explicit 35-package scoped assessment.
Those packages remain open and their remaining implementation and acceptance
requirements are displayed with the original owner checklist. Review receipts
cannot clear checkboxes or convert all remaining work into human-only gates.
The review is projected only when its per-row scope and final receipt pass;
malformed, stale, duplicate or unpassed records make the source unavailable.

“Unchecked checklist entries” reads each of the 35 original owner checklist files
once, retaining every source checkbox, section, line and exact item text. Owner
checklists is a read-only view of all unchecked entries, searchable by owner,
package ID, section or text and filterable by milestone. Package details link to
the same shared owner checklist; its count is not falsely attributed to each
package. The source count includes nested items, implementation, validation,
closeout, repeated gates and historical notes that can be superseded by later
evidence. It is not a count of unique unfinished features. Fenced Markdown
examples are ignored. Missing/unsafe/oversized checklists make the snapshot
unavailable rather than showing zero. Checklist bytes are fingerprinted and
checklist-only edits invalidate the snapshot cache. No checklist is rewritten.

Deferred identity and final acceptance remain deferred; future scope remains
inactive. No completion percentage or whole-unit/production acceptance is inferred.

The source snapshot is fingerprinted and refreshed when declared source mtimes
or sizes change. Refresh sources reloads it without traversing artifacts. Recorded
historical proof links do not mean the dashboard revalidated their hash closure.
Latest checkpoint receipts remain visible separately from older package notes.

## Jobs and sessions

Run a command with an explicit chat and optional package association:

```sh
python3 scripts/implementation/work_dashboard.py job \
  --session-id CHAT_ID --title "Release recovery verification" --work P13-W03 \
  -- python3 scripts/releasestartup/verify.py
```

The wrapper records its exact child PID, unique instance, heartbeat, state, exit
outcome and a durable receipt under evidence/P03/dashboard-jobs/. It does not
store command arguments or environment. On completion, failure or normal signal
cancellation it retires the exact owned process group, including descendants.
Use it in any session that should have reliable job attribution. The dashboard
does not launch, cancel or interfere with jobs in another session.

The activity view refreshes registered jobs and checkout-cwd processes every ten
seconds **only while visible**. It projects process executable names, elapsed
time, CPU and memory; it does not project arguments or environment. Unregistered
processes have unknown session ownership. This is host process observation,
not an inventory of every Docker/remote job. A unique supervisor instance and
fresh heartbeat are required to label a job reported running. After fifteen
seconds without a heartbeat, a remaining running entry is labelled stale;
a reused PID alone never revives it. Missing process-list permissions do not
prevent registered heartbeat projection and are explicitly shown as unavailable.

Codex chat state comes from an explicitly timestamped **app snapshot**, not an
unattended connection to the app. An agent obtains `list_threads` with limit 50,
then passes its returned JSON to the exporter on stdin:

```sh
python3 scripts/implementation/work_dashboard.py export-sessions < SNAPSHOT.json
```

Only chats whose cwd exactly matches this checkout are retained, with ID, title,
status and update time. Up to fifty recent chats plus pinned chats are covered;
older active chats may be outside that app result. The UI states this limit and
labels chat activity “at capture”. Refresh jobs cannot refresh Codex's snapshot.
Raw app databases and other projects are not inspected. No extra automation is
created. The current chat snapshot is exported during this implementation.

## Coverage and runtime preflight

Applicable common pitfalls: CP-002/006/007/009/010/018/023/033.
Read OG04 plan/checklist/validation and OG01 observed prerequisite lessons.
Existing maps-core-review tests own review coverage/evidence preservation;
existing browser fixtures/config own pinned browser revisions, screenshot/trace
retention, no automatic retries and bounded execution. They do not exercise a
dashboard or session association. Reuse the shared browser configuration and
owned-process helper. Separate small tests are justified by distinct contracts:
status projection without scope promotion, every-item inventory, graph overrides,
transitive gates, read-only/path restrictions, safe process projection and job
identity/cancellation ownership. No native map engine or product UI changes.

Selected checks: focused Go race/HTTP/model tests; pinned TypeScript build; small
job-supervisor tests; Chromium and Firefox rendered graph/list/scenario/session
journey and one Chromium narrow viewport; contracts-check/repository guard.
Expected runtime: 1–2 minutes excluding cold compilation. No full native/India
regression matrix is justified for additive developer tooling. Actual commands,
input/output hashes, first failures and passing attempts go in
evidence/P03/work-dashboard/. All test services must be owned and terminated;
the separately retained user-facing dashboard is intentional.

## 26 October reviewed engineering correction

The source set now includes the explicit 35-package assessment and its final
receipt, with cache refresh when either changes. The latest checkpoint starts
with ready_35_engineering and no longer calls the current review an old audit.
This UI projection preserves all original statuses, scenarios and dependencies.
Existing model/freshness/inventory and three rendered browser cells are extended;
no new native engine stack or broad application regression is needed.

## Supplied source information and who owns the remaining work

`source-device-status.v1.json` records current postal/OSM receipts and the
responsibility split. Postal data and publisher/distributor information are
provided: the Department of Posts PDF, directory resource identity and exact
Kaggle version-1 byte match already exist. The board shows **Source review
pending**, with received information, agent validation, genuine reviewer action
and remaining review. It does not request those uploads/origins again.

OSM administrative candidates and bounded assembly proof are available. Broader
coverage/political review remains deferred and is shown as **Source review
deferred**; that does not claim national polygon completeness or an approved
country depiction. Original blocked package status and transitive gates stay
visible. Source availability and source admission are different facts.

The phone/tablet panel provides the last verified HTTPS preview and guide, plus
who does what for source, device, operator/version and deferred identity/corpus
gates. A temporary preview can expire; its verification time is explicit. The
board stays local and is not the map URL to open on an iPhone. File fingerprints
include this additional source record so receipt/responsibility edits refresh.


## Open checklist and remaining-work correction — 26 October 2026

The user's screenshot showed “Engineering remaining: 0” despite unfinished
checklists. The old model never read the checklists and treated every reviewed
row as awaiting acceptance only. The baseline audit records 69 open original
packages and 909 unchecked entries across 35 owners, with exact source hashes
and individual entries under evidence/P03/dashboard-checklist-reconciliation/.
Some old compound entries mention engineering completed by later receipts while
other requirements in the same checkbox remain open; do not tick them off or
call them all human-only acceptance. Original state and historical evidence stay.

Coverage/reuse: extend the existing inventory, readiness, review/cache and HTTP
methods for original pending counts, deduplicated owner inputs, checklist-only
refresh and read-only source serving. The one separate parser/fault method covers
the new Markdown contract and safe unavailable-source boundary, including nested
checks, fenced examples, exact lines, missing source, escape symlink and size cap.
Existing Chromium/Firefox desktop and Chromium narrow journeys now exercise the
open and ready metrics, filters, owner checklist navigation and exact source text
while retaining graph/scenario/job/evidence/keyboard/layout assertions. Reuse the
existing bounded verifier and owned fixture cleanup; no native map/source import
or product-wide rerun is justified. Expected runtime remains 1–2 minutes plus
cold builds. Actual invocations/results are retained by the existing verifier.

The first new combined desktop journey reached checklist assertions but exhausted
the unchanged 45-second per-test budget later in the existing activity/graph flow.
Retain that timeout and the simultaneous source-device/phone-guide source drift
in evidence/P03/work-dashboard/20261026T163103.053287Z/. The checklist flow is now
a separate focused desktop journey for distinct failure diagnosis and isolation;
all original journey assertions and the same per-test/global limits remain.
The selected matrix is five cells (two journeys on Chromium/Firefox plus the
existing narrow Chromium), estimated 1–3 minutes. No new engine fixtures/builds.

Continuation diagnostics: host observations found load average above 180, 128
running processes and 15 GiB memory in use while unrelated Java jobs continued.
Chromium trace frame delivery was sparse and repeated standard stable-element
waits timed out; these observations do not establish a product cause. Preserve
the independent focused-checklist attempt at 20261026T164744.956544Z. Dashboard
Chromium now uses the same pinned sandbox-enabled browser without the inherited
map-only software WebGL flags: this tool renders SVG/HTML and has no WebGL/map
contract. Pointer actionability, screenshots/traces, assertions, all five selected
cells and original deadlines remain unchanged. Also retain indented continuation
lines in each checkbox so wrapped obligations are not lost or merged with an
independent historical note. Extend the same parser test; no new suite.

Final browser isolation: the current implementation passes both Chromium
desktop journeys in evidence/P03/work-dashboard/20261026T165140.217797Z/.
Firefox later times out near the end of the legacy inventory/scenario/job/graph
journey; remaining cells are not run, and that failed report stays separate.
Split the legacy source/status/evidence and scenario/feature/job/graph assertions
into independent rendered journeys. Preserve every original assertion, exact
prerequisite/evidence read, pointer control and deadline. The final selected
inventory is seven cells (three focused journeys on Chromium/Firefox plus
Chromium narrow), estimated 2–3 minutes under the measured host contention.
This adds isolated page setup rather than new acceptance breadth or map engines.

Retain evidence/P03/work-dashboard/20261026T165553.205035Z/: three Chromium
journeys and Firefox source/status pass, while Firefox later times out locating
search after feature navigation; two cells are unrun. Source inspection confirms
large inactive collections stayed mounted after tab navigation (including all
545 scenario bodies). The UI now releases inactive collection DOM and rebuilds
it from the unchanged snapshot on return, preserving selection/search/phase,
zoom, original counts and evidence. Existing graph return/inventory assertions
verify reconstruction; the same journeys gain bounded inactive-collection
absence checks for scenarios, features, activity and checklists. This is a real
resource-lifecycle correction, not a relaxed locator or deadline. Run the same
seven cells on final source and preserve earlier passes/failures separately.


## Completed-step checklist reconciliation — 26 October 2026

The 909-entry baseline is historical. The user requested marking actual completed
steps and stating the remaining work: 62 entries are checked with proof, 43 mixed
entries split done/pending, and 20 repeated scope limits remain as notes linked
to the appropriate original pending gate. Live counts are 895 checked / 827 open.
All earlier checked progress and original package/scenario requirements survive;
69 packages still lack original local verification. Owner current-remainder
paragraphs distinguish actual engineering/integration gaps from unexecuted full
scenarios, deferred stages and source/device/operator gates.

See CHECKLIST-RECONCILIATION.md for the per-owner table and immutable 909-entry
decision ledger. The unchanged built dashboard/JS and earlier seven-cell proof
are reused by exact code/test/lock hashes; eight focused race methods, the three
existing checklist/narrow browser cells and contracts/repository checks pass on
the new checklist data. No complete application acceptance or new engine build
is inferred from a checkbox edit.
