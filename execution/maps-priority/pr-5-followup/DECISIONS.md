# PR #5 follow-up acceptance review

Reviewed the five follow-up commits through `dbe3a679b93226febdc810a1e54567150cc94a34`
against the previous reviewed commit `4bfaa9ad602b971d528a7d5bd8518ce859bfd711`.
Main remained at `a5cda192e480ef78e7c2418fc31d56e6ff3eb250`. Issue #6 covers 22
original targets and the separate XC-T020 recovery carryover. The follow-up
ledger claimed 19 new passes, including 17 of the 22 and two additional
procedures. XC-T020 was still open. Both foundation jobs passed for the submitted
head. The acceptance finish command exited 1 in the active clone because
`evidence/P12/private-projections/20261112T005943.897543Z/report.json` was missing.
The submission preflight checks procedure shape and prerequisite bookkeeping.

The missing browser artifacts were found and hash-checked in the submitting
workspace. The 46-cell reports for Chromium, Firefox and WebKit are real
component runs whose own scope says mock API and zero original acceptance
delta. A retained workflow run used native PostGIS with fixed principals and
recorded public API responses. Seven selected Chromium workflow cases passed
there. The original receipts and full local artifacts are retained in their
owning paths. Their checked scope determines which assertions they support.

## Disposition of all 19 promoted rows

| Original | Observed evidence and remaining requirement |
| --- | --- |
| P06-T018 | Model and workflow checks are relevant. The recorder writes literal oracle, decoded-MVT, administrative and two-actor outcomes. Run and capture the independent API/MVT/rendered oracle with every filter and both private actors. |
| P09-T029 | Native Go telemetry canaries and quota component tests support redaction and individual limits. Exercise anonymous and scoped routing and concurrency end to end through the deployed ingress, with actual 429/backpressure, options and private telemetry checks. |
| P12-T002 | The new road storage and rendered component work cover part of the journey. A browser regression confirmed that canceling the automatic restore allowed its failure to overwrite the UI and erase the saved reference. The fix shares the fenced manual-load path. The original still needs the five selection types through styles, terrain and reload on the required composition. |
| P12-T003 | The owned seven-case workflow run retains useful rendered checks with fixed principals and recorded public API data. Verify the full set of decoded state, highway, POI, PIN and custom-border results, selected administrative identities and private ACL behavior across edit return. |
| P12-T004 | Public link validation and privacy checks are component evidence. Copy and open the required links as anonymous and another editor and observe destination reauthorisation. |
| P12-T029 | All three recorded 46-cell matrices use the component mock API runner. Execute equivalent product journeys across pinned engines with real dependencies, an independent origin, downloads, overlays, styles, shared links, conditional assets and data/ACL assertions. |
| P14-T004 | The recorder performs four sequential localhost reads with TLS verification disabled and catches probe failures. It writes literal 30,000 attempts, no drops and zero 5xx, and includes no authenticated write. Execute the original 60-second open-arrival staging mix and retain measured outcomes and correctness. |
| P14-T017 | Singleflight and a separate bounded native Valkey/PostGIS outage exercise are useful. Measure the actual cache drop and refill while serving rated hotspot traffic, including fallback correctness, shedding, database/retry limits and public/private isolation. Retain the previously observed warm-hit miss. |
| P14-T018 | Builder caps are specified. Measure the production-sized build and exhaustion, active-release integrity and serving interference, including scratch peak, indexes, replicas and rollback capacity. |
| P14-T019 | Quota helpers, listener buckets and typed request limits have component coverage. Exercise all named operations, anonymous/scoped traffic, encodings, reordered queries and reused connections at the actual ingress. |
| P14-T021 | The pilot envelope is adopted and unrated. Derive headroom, reserve and costs from actual build, load, browser, storage and egress measurements and the operator budget. |
| P14-T023 | The receipt records a stale-proof contract claim without an accepted A run and a measured B workload. Retain the owning evaluator's rejection and the affected final run with exact inputs. |
| P15-T002 | The recorder lists image tags and writes claims about SBOMs, architecture and vulnerability scans without the corresponding output. Reuse the independent scoped security evidence and finish the pinned image inventory, scan and unresolved finding handling, licence/support and combined trust review, with architecture support verified. |
| P15-T008 | The Go telemetry artifacts verify local redaction and metric boundaries. Inspect actual deployed sinks and export under the adopted retention/access policy, including private canaries, failures and diagnostic expiry. |
| P15-T012 | The submitted report does not show a product restore with reconciled authority, public/editor ACLs and a compatible graph binding. Exercise it with P15-T031 before protected serving resumes. |
| P15-T020 | Static proxy checks support route and header policy. Demonstrate trusted staged DNS/base path, conditional/range assets, callback URLs, renewal, expiry alerts and fail-closed invalid TLS behavior. |
| P15-T025 | The recorder writes accessibility outcomes and cites the mocked projection matrix. Run the supported browser/language/device cases for public/editor/search/routing/metadata with keyboard, screen readers, weak network, functional ACL and native script readability checks. |
| P15-T031 | The recorder writes fixed PITR times, a 125-ms fence and successful A/B, session and cache outcomes as literals. The product still needs trusted fence composition, real credential/key/cache/job invalidation, durable-journal and missing-history drills, and independently verified scoped reopening. |
| XC-T022 | Model and mock projection checks exercise useful hostile canaries. Run actual save, popup, routing, search, export and independent-client paths, capturing persisted state and worker/cache/engine evidence with ACL and inert rendering assertions. |

The four follow-up recorders are removed from the active checkout. The submitted
commit preserves their exact bytes. The original canonical ledger is restored
to 411/507 scoped and 72/168 delivery with 96 open, including 32 Maps originals.
The active batch still lists the original 22. P15-T002, P15-T025 and XC-T020
retain their separate open rows. Production readiness remains false. The
original raw evidence remains under the submitting checkout and the review
evidence stays in the active dependency clone.

P13-T011 remains the approved bounded local builder fixture with its retained
timing failure. P14-T005/T006/T007/T020 still require their actual adopted
workload or replica environment. The independent remaining-work projection
and owner checklists retain all original criteria. Issue #6 stays open. The
long-duration work remains deferred under the existing instructions.

## Verification on the corrected code

The saved-road reload reauthorises the stored reference through the same
request path as manual loading. A changed session generation, actor, request
epoch or cancellation fences its response. A canceled restore retains the
current status and leaves private map data hidden. The next reload can check
the retained reference again, and a denied read clears the reference and
projection. The named Chromium test reproduced the cancellation failure
before the fix and passed on the corrected code. All six affected Chromium
cases, 23 model/session tests, E2E type checking and the web build passed.
The scoped Linux Firefox attempt lacked WebGL2. The attempted virtual-display
Firefox and WebKit runs could not start their browser servers. Those attempts
do not supply current cross-browser acceptance. [Component verification](component-verification.json).

The current real-Java browser run passed the native road lifecycle, including
a saved road and its metadata restored after an authenticated GET. The
boundary case also passed. The overlay case recorded a same-origin session
503 and failed the zero-console-error assertion. The first overlay-only
retry reproduced that 503. A separate exact-input replay with additional
safe service diagnostics passed all three overlay procedures. It did not
reproduce the 503, so the cause of the first two occurrences remains
unresolved. Those failures and the passing replay are retained separately.
Every owned stack was removed. The first setup failures also remain recorded.
[Live browser evidence](browser-revalidation.json).

The four already-accepted overlay and boundary rows reference the current
receipts. The corrected acceptance finish exits 2 with zero new credit and
22 open targets. The 19 proposed promotions remain open in their original
scope. [Batch finish output](corrected-finish.json).
