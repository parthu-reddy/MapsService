# Common pitfalls

Last updated: 3 December 2026. This rolling index shares observed mistakes across
implementation units and sessions. It is not a unit-completion or acceptance claim.

## Read and maintain this index

At session start and before a new implementation unit, scan the table, then read
the relevant entries, linked owning records and current source. Record applicable
IDs in that unit's implementation record, with any relevant prevention checks or
remaining gaps. Follow the owning plan and exact dependencies as usual.

When a reusable mistake occurs, record the observation, cause, impact, fix and
verification in the owning implementation record. Add a concise entry here before
handoff; include the date, evidence and prevention rule. For a recurrence, extend
the existing entry with the new evidence. Preserve first failures and earlier
records. Keep credentials, personal data and raw private payloads out of this index.
Create `mistakes_and_improvements.md` only after the entire owning unit and its
required acceptance finish, as required by [AGENTS.md](../../AGENTS.md).

These files are the handoff for sessions using the same checkout. Other checkouts
need the updated files too. This index does not broadcast chat history or prove
that an agent has read it. Each entry distinguishes existing automated coverage
from prevention that still depends on following the instructions.

| ID | Relevant work | Prevention rule |
| --- | --- | --- |
| [CP-001](#cp-001-isolate-the-boundary-being-tested) | Limits and fixtures | Keep every non-target constraint valid. |
| [CP-002](#cp-002-use-independent-test-expectations) | Tests and contracts | Derive expected results independently from the implementation. |
| [CP-003](#cp-003-check-json-array-length-explicitly) | Go JSON decoding | Check exact array length before converting to a fixed array. |
| [CP-004](#cp-004-withdraw-active-state-when-admission-is-revoked) | Publication and revocation | Clear active state atomically; re-admission must not republish. |
| [CP-005](#cp-005-keep-source-snapshots-inert) | Evidence snapshots | Use `.snapshot` suffixes so build discovery cannot compile copies. |
| [CP-006](#cp-006-separate-current-inputs-from-historical-artifacts) | Evidence recording | Include the full input closure and preserve historical bytes. |
| [CP-007](#cp-007-refresh-tracking-and-coverage-in-order) | Plan and execution metadata | Populate responsibility references and rebuild coverage before validation. |
| [CP-008](#cp-008-measure-tooling-within-its-real-deadline) | Repository guards and CI | Measure the complete run; preserve policy when optimizing. |
| [CP-009](#cp-009-distinguish-environment-failures-from-product-results) | Setup, browsers and capacity | Record unavailable checks honestly and retain separate retries. |
| [CP-010](#cp-010-keep-accessible-targets-and-dom-identities-unambiguous) | Keyboard and browser tests | Use exact accessible names and unique DOM IDs. |
| [CP-011](#cp-011-initialize-selection-fields-before-allowing-edits) | Stateful forms and geometry editors | Initialize backing values before exposing editable controls. |
| [CP-012](#cp-012-reconcile-deferred-map-overlays-after-style-readiness) | Map rendering and recovery | Retain pending redraws and verify visible pixels as well as retained data. |
| [CP-013](#cp-013-inspect-pinned-dependency-lifecycle-before-duplicating-it) | Dependency integration and observers | Reuse existing lifecycle ownership and test predecessor state restoration. |
| [CP-014](#cp-014-capture-volatile-response-bodies-before-auxiliary-reads) | Browser evidence recorders | Begin body capture immediately; preserve independent header/privacy checks and first failures. |
| [CP-015](#cp-015-grant-only-the-row-lock-capability-needed) | PostgreSQL immutable registries | Account for row-lock privileges without granting payload/admission mutation. |
| [CP-016](#cp-016-compare-time-offsets-rather-than-location-identities) | UTC source clocks | Validate the numeric offset, not a parsed time.Location pointer. |
| [CP-017](#cp-017-keep-executing-operations-counted-during-drain) | Pool drain and cancellation | Release the in-flight count only after callbacks finish. |
| [CP-018](#cp-018-review-existing-coverage-and-runtime-before-expanding-tests) | All tests and phases | Map existing assertions, reuse shared prerequisites and justify run scope first. |
| [CP-019](#cp-019-compare-the-complete-calculation-snapshot) | Calculation identity and retry | Check intentionally excluded snapshot fields explicitly. |
| [CP-020](#cp-020-preserve-validation-errors-without-unnecessary-native-probes) | Adapter validation and readiness | Preserve owning validation errors; require full readiness before successful projection. |
| [CP-021](#cp-021-apply-path-pins-to-removal-as-well-as-editing) | Version-bound deletion | Check the target path/version on removal, including retained objects. |
| [CP-022](#cp-022-recheck-related-authority-before-receipt-replay) | Related-resource retries | Run current subject guards before both replay and new effects. |
| [CP-023](#cp-023-log-actionable-safe-failure-context) | Failure diagnosis | Log operation/stage, correlation, duration and safe cause; distinguish evidence from hypotheses. |
| [CP-024](#cp-024-compose-authorized-reads-on-one-pool-connection) | Related-resource lists | Keep parent and child authority in one transaction; test a one-connection pool. |
| [CP-025](#cp-025-compare-selected-polyline-interiors-during-binding-review) | Graph binding review | Clip actual shapes and require continuous compatible trace coverage in both directions. |
| [CP-026](#cp-026-verify-public-transport-after-release-composition) | Public release transport | Check encoding, conditions, ranges and CORS through the composed boundary. |
| [CP-027](#cp-027-recheck-live-readiness-before-issuing-a-context) | Release contexts | Re-probe warmed backends and recheck current authority/publication before issuing a pin. |
| [CP-028](#cp-028-distinguish-supervisor-and-engine-endpoints) | Native service composition | Probe and connect to the endpoint that owns each exact protocol, not merely its supervisor health surface. |
| [CP-029](#cp-029-keep-osm-fixture-entity-ids-sorted) | Native OSM fixtures | Preserve node/way entity ordering and sort IDs before native conversion/build. |
| [CP-030](#cp-030-decode-pbf-nanodegrees-with-one-exact-integer-scale) | OSM PBF coordinates | Use checked integer arithmetic and divide by the exact integer scale before comparing independent geometry. |
| [CP-031](#cp-031-treat-resource-filenames-as-literal-paths) | Resource receipts | Resolve recorded upload paths literally; brackets in filenames are glob syntax. |
| [CP-032](#cp-032-keep-parsed-options-separate-from-command-arguments) | Fixture wrappers | Keep parsed CLI options separate from subprocess argument lists. |
| [CP-033](#cp-033-release-completed-test-resources-and-scratch) | Host performance and test cleanup | Handle cancellation, retire owned orphans and remove verified successful scratch without discarding proof. |
| [CP-034](#cp-034-clear-service-failure-state-only-after-verified-recovery) | Public service recovery UX | Clear a failure only after every failed service succeeds on the same pin. |
| [CP-035](#cp-035-scope-standalone-typescript-as-a-module) | Standalone browser TypeScript | Mark standalone entry points as modules before using names also present in DOM globals. |
| [CP-036](#cp-036-reconstruct-retention-from-durable-publication) | Release reconstruction | Use durable publication times/generations; restarting or warming must not renew eligibility. |

| [CP-037](#cp-037-separate-prerequisite-readiness-from-remaining-work) | Progress boards | Project explicit scoped completion and remaining gates; prerequisite readiness alone is not a remaining-work count. |

| [CP-038](#cp-038-separate-map-overlays-from-page-banners) | Responsive map layout | Give normal-flow banners their own layout; overlay offsets can push them beyond the phone viewport. |

| [CP-039](#cp-039-check-location-against-map-coverage) | Regional location | Check the accepted fix against map bounds before announcing it is shown; assert marker geometry, not DOM existence alone. |

| [CP-040](#cp-040-verify-controls-in-the-owning-native-computation) | Routing analyses | Verify native effects per operation and reject uncertified traversal; serialized options alone do not prove enforcement. |
| [CP-041](#cp-041-validate-filesystem-input-roles-before-traversal) | Native file inventory | Check file/directory roles and private overlap before opening; configured references do not prove exclusive ownership. |
| [CP-042](#cp-042-type-check-browser-tests-as-a-separate-project) | Browser test tooling | Pin Node/fixture declarations and run the E2E compiler independently of Playwright transpilation. |

| [CP-043](#cp-043-advertise-complete-terrain-tiles-and-retain-the-source-halo) | Actual terrain bounds | Advertise complete tiles; keep raw halo coverage separate from display bounds. |

| [CP-044](#cp-044-recheck-and-clear-every-private-representation) | Private browser projections | Register every representation for cleanup and current-resource checks; fence delayed work and revalidate before redisplaying drafts. |
| [CP-045](#cp-045-boot-a-deployment-profile-as-it-will-really-run) | Deployment profiles | Boot it with what the deployment supplies, not what the build gives every test JVM; run the real stack before calling it standalone. |
| [CP-046](#cp-046-meet-each-acceptance-precondition-on-the-composition-it-requires) | Acceptance criteria mapping | Meet every named actor and capability on the composition the owning plan requires; evidence from another fixture is a control, not a precondition. |
| [CP-047](#cp-047-locate-the-failing-line-before-diagnosing) | Browser acceptance diagnosis | Read the failure location and record the observed response before naming a product cause. |
| [CP-048](#cp-048-record-acceptance-receipts-last) | Acceptance evidence | Write every supporting report before the recorder; run `--finish` last and rerun both after any edit. |
| [CP-049](#cp-049-compare-every-authority-loss-with-an-unknown-id) | Non-disclosure | For each ID-addressed path, compare revoked grant, inactive actor, ended session and unknown ID: same status and normalized body. |
| [CP-050](#cp-050-assert-every-recorded-oracle) | Acceptance assertions | An oracle written only to observations cannot fail; assert it, and make positive controls exercise what they vouch for. |
| [CP-051](#cp-051-force-only-orders-a-barrier-really-controls) | Concurrency tests | A row-lock barrier orders only what waits on it; a later transaction's place against a queued waiter is scheduler choice. |
| [CP-052](#cp-052-fit-real-product-timers-inside-the-harness-bound) | Harness bounds | A test longer than the global bound is reported skipped, not failed; size an explicit budget to the product timer. |
| [CP-053](#cp-053-check-a-notice-survives-the-next-poll-and-probes-ignore-echoed-input) | UI state and probes | A notice can be erased by the next poll; a body pattern can match the request path the server echoes. |
| [CP-054](#cp-054-give-a-fixture-tool-only-the-access-it-needs-and-surface-its-fixed-refusal) | Fixture tooling | A capability-dropped tool cannot read owned secrets, and hidden stderr hides why. |
| [CP-055](#cp-055-restore-from-a-known-good-source-not-from-the-mutated-state) | Fault injection | A restore derived from the mutated state repeats the fault. |
| [CP-056](#cp-056-budget-per-client-and-per-user-limits-across-a-whole-browser-group) | Live test grouping | Sign-in and session limits span a group's logins and later groups. |
| [CP-057](#cp-057-check-a-cors-header-holds-one-value-after-every-hop) | CORS composition | Two hops can each add Access-Control-Allow-Origin. |
| [CP-058](#cp-058-attribute-each-refusal-to-the-hop-that-sent-it-and-test-limits-at-every-hop) | Hop attribution | A refusal, or a log stage, can come from a different hop or step than it appears to. |
| [CP-059](#cp-059-take-a-short-lived-authority-decision-after-client-paced-work) | Decision lifetime | A one-second identity decision expires during an upload, lock wait or slow write; renew it at the check, keep the error class. |
| [CP-060](#cp-060-bound-a-client-paced-upload-by-progress-and-start-processing-budgets-after-it) | Upload and processing limits | A fixed total, or a gateway response timeout, counts the client's upload against the server's budget. |
| [CP-061](#cp-061-prove-a-hostile-test-input-reached-the-wire) | Security test oracles | A client helper silently overwrote the hostile header, so a CSRF test could only pass. |
| [CP-062](#cp-062-check-every-edge-route-is-reachable-through-every-hop) | Route parity across hops | A route mounted at the edge but not routed by the gateway, or a grant kind naming two schemas, is unreachable. |
| [CP-063](#cp-063-enumerate-every-variant-with-a-structural-search) | Change completeness | An unsupported grep pattern hid two compressed test loops; a duplicate guard survived its mutation. |
| [CP-064](#cp-064-find-every-repository-that-depends-on-one-before-deleting-it) | Storage safety | Deleting a clean, pushed clone broke a clone that borrowed its git objects; worktree owners were nearly deleted too. |
| [CP-065](#cp-065-compare-representations-only-after-removing-per-response-values) | Acceptance oracles | Identical list, search and inspection calls differed by a nonce-sealed cursor and a read instant, which looked like an existence leak. |
| [CP-066](#cp-066-a-killed-mutation-must-fail-on-the-assertion-it-targets) | Guard proofs | A mutant "killed" by a SQL type error or an NPE in a loose assertion proved nothing. |
| [CP-067](#cp-067-aim-a-node-loss-drill-at-the-node-that-is-serving) | Resilience drills | A SIGKILL of an idle replica passed with zero failures; the serving replica's loss later showed a gateway 500. |
| [CP-068](#cp-068-gate-readiness-only-on-dependencies-the-process-is-configured-with) | Startup readiness | An edge without the areas dependency never listened because an always-unavailable check gated it. |
| [CP-069](#cp-069-a-proxy-owns-the-correlation-header-it-sets) | Hop attribution | Proxied answers carried the edge's and the upstream's X-Request-ID, so a response had two ids. |
| [CP-070](#cp-070-end-a-hop-attempt-before-the-callers-deadline) | Hop policy | A paused routing engine never opened the breaker: every attempt ended as the caller's cancellation, which the breaker rightly ignores. |
| [CP-071](#cp-071-start-background-work-before-a-call-that-blocks) | Process startup | The recovery reconciler was started after a blocking identity loop, so a fenced edge never opened any scope. |
| [CP-072](#cp-072-a-replay-must-not-record-itself-again) | Security journal | Replaying a journaled revoke appended it again, so every reconciliation grew the journal. |
| [CP-073](#cp-073-read-the-real-shape-before-writing-a-drill-oracle) | Acceptance oracles | Drill oracles counted an expected 404 and busy 429s as failures and asserted a guessed binding field and state. |
| [CP-074](#cp-074-search-a-files-full-history-merges-included) | Receipt rebinding | Recorded bytes written by merge commits looked "never committed" because `git log --raw` hides merge diffs. |
| [CP-075](#cp-075-check-a-cross-repository-contract-at-the-pinned-commit) | Deploy contracts | A gateway-settings test read the sibling checkout's `main`, not the gateway the deploy requires; the pre-change check skipped it. |
| [CP-077](#cp-077-prove-a-public-contract-through-the-production-chain) | Public hosting | Independent-client CORS passed behind a fixture proxy for weeks; the real gateway refused every second origin with 403. |
| [CP-078](#cp-078-read-the-hosts-firewall-loader-before-reloading-it) | Host deployment | Oracle's `netfilter-persistent reload` appended rules (NOFLUSH), doubling INPUT and keeping the Docker-breaking FORWARD REJECT. |
| [CP-079](#cp-079-make-a-long-upload-resumable-and-keep-its-transport-error) | Host deployment | A 15-minute single-stream image upload died on one dropped connection; the server kept waiting and the ssh error was discarded. |
| [CP-080](#cp-080-recreate-containers-when-a-mounted-file-changes) | Host deployment | Reconfigured `java-adapter.json` was never loaded: Compose left the edge running, so every sign-in was refused with 403. |
| [CP-081](#cp-081-never-feed-a-remote-script-through-bash--s) | Host deployment | A `bash -s` script stopped after its first `docker compose exec`, which read the rest of the script from stdin; exit was 0. |
| [CP-082](#cp-082-never-reuse-an-existing-listener-for-a-check) | Host deployment | Verify talked to an old local stack already listening on 8443 instead of the tunnel it meant to test. |
| [CP-083](#cp-083-read-a-publish-workflow-end-to-end-before-dispatching-it-for-another-project) | Host deployment | ApiGateway's publish workflow, dispatched for Maps, would have repinned labouffe's production gateway and pruned the image it runs. |
| [CP-084](#cp-084-a-pinned-package-version-can-leave-its-repository) | Host deployment | PostGIS 3.6.4 had left the main pgdg suite; an `apt-get install pkg=version` build would fail, or drift if unpinned. |
| [CP-085](#cp-085-a-pinned-java-commit-still-resolves-its-library-snapshots-at-build-time) | Host deployment | A pinned Java commit still resolves current library snapshots; CI-only behavior needs proof on the same runner. |
| [CP-086](#cp-086-a-fix-committed-only-in-a-review-clone-is-lost) | Host deployment | A fix committed only in a review clone is lost. |
| [CP-087](#cp-087-a-secret-backend-migration-is-also-a-data-and-runtime-migration) | Host deployment | Vault migration needs target CLI checks, explicit encodings, host prerequisites, and persistent-role reconciliation. |
| [CP-088](#cp-088-a-bind-mounted-file-changes-without-recreating-its-container-fakes-shaped-like-guesses-hide-real-formats) | Host deployment | Hash content and inode of every bind-mount source; CA outlives leaves; fakes copy real formats; `find -size -N` for bounds. |
| [CP-089](#cp-089-order-deploy-stages-by-what-each-one-reads-and-stage-dependencies-the-health-chain-cannot-hold) | Host deployment | Order stages by what they read (secrets before pull); `service_healthy` on startup readers; start fragile dependencies first; keep compose stderr. |
| [CP-090](#cp-090-parse-a-cli-listing-from-the-hosts-real-output-check-a-published-images-first-run-path) | Host deployment | Parse CLI output from a real host line and refuse unknown shapes; drills report named failures; init a fresh volume with the published image. |
| [CP-093](#cp-093-find-what-a-bounded-fixture-service-assumes-before-planning-real-data-for-it) | Real data on a service built for fixtures | Read the service's limits, the deploy path (managed trees, image build) and the existing build receipts before planning a build. |
| [CP-094](#cp-094-read-a-remote-helpers-stdin-contract-before-sending-data-through-it) | Data sent as a remote helper's stdin | `remote.run(input=…)` runs stdin as the script: send data with plain ssh, embed lists encoded, and test against the real helper's semantics. |
| [CP-098](#cp-098-an-image-swap-changes-the-users-versions-and-syntax-every-consumer-assumed) | Host deployment | A base or engine image change moves uids, reported versions and config syntax; find every consumer of each and test them together before deploying. |
| [CP-099](#cp-099-an-unbounded-wait-on-a-workflow-run-hangs-silently) | Host deployment | Ship with `scripts/deploy/ship.py`; never hand-chain `gh run list`/`watch`: gh matches only a full sha, and an unbounded wait hangs with no output. |
| [CP-100](#cp-100-a-file-name-shared-by-two-owners-gets-overwritten-by-the-older-one) | Host deployment | Before a new source owns a runtime file, enumerate every writer of that name (and every check that compares it); remove the old writer in the same change. |
| [CP-101](#cp-101-shell-text-built-inside-a-python-string-loses-its-escapes) | Testing / host deployment | Keep generated shell in raw strings or files; run the rendered script (bash -n plus a fake-binary run), never only inspect the Python source. |
| [CP-102](#cp-102-a-skip-publish-deploy-ships-commits-foundation-ci-never-checked) | Host deployment / CI | Before `ship.py --skip-publish`, run `python3 scripts/dev/repository_guard.py` and the affected suites, or wait for foundation-checks on the commit; a browser check pinned to a server count needs a parity test. |
| [CP-103](#cp-103-a-shared-ui-package-installed-on-its-own-duplicates-react) | Shared UI packages | Build a workspace package with its repository's root lockfile; never `npm install` inside it. A consumer installs a copy (`install-links=true`) and checks its digest. |
| [CP-104](#cp-104-unlayered-host-css-and-shared-utility-names-collide) | Shared UI packages / CSS | Before embedding a Tailwind package in a host, compare the two class, custom-property and `@keyframes` sets programmatically and scope host element rules; a shared name is a defect even when today's screen looks right. |
| [CP-105](#cp-105-a-path-probe-through-a-spa-fallback-gets-200-html) | Public boundary probes | Classify a 200 by comparing its bytes with `/`; a proxy that normalises dot segments and an SPA `try_files` fallback answer every unknown path with the index. |
| [CP-128](#cp-128-a-rated-run-fails-on-one-offer-its-own-generator-never-sent) | Load generation and receipts | One late, unsent offer fails a clean run; check unsent reasons, and bind every served file in a receipt. |
| [CP-129](#cp-129-a-local-stacks-first-failure-is-often-its-own-fixture-not-the-product) | Local review stacks and browser engines | Read statuses before messages; choose retained inputs by engine; measure at what every engine shares. |
| [CP-130](#cp-130-a-browser-timing-tool-measures-its-own-setup-until-it-has-met-the-real-site) | Browser timing and baselines | Trial on the real site first; check the renderer, polling requests, inputs and the tool's own exit status. |
| [CP-131](#cp-131-a-press-that-passes-in-jsdom-can-do-nothing-in-webkit) | Touch controls and focus | Keep focus by cancelling `mousedown`, never `pointerdown`; press every control in WebKit with touch. |
| [CP-132](#cp-132-a-planted-defect-can-look-caught-when-no-test-noticed-it) | Planted-defect runs | Count a catch only from the failing test's own line, and check that the planted file still parses |
| [CP-133](#cp-133-a-short-string-that-must-be-absent-can-appear-by-chance-in-an-id) | Privacy and log assertions | Assert whole phrases are absent, never two or three digits, when the text holds a random ID or a time |
| [CP-134](#cp-134-mapisstyleloaded-is-false-while-tiles-load-not-only-before-the-style) | Map controls while loading | Remember `style.load`; do not gate a user's action on `isStyleLoaded()`. |
| [CP-135](#cp-135-tests-started-with--ignore-the-interrupt-signal) | Running suites | Start side-by-side suites from Python, not with a shell `&`. |
| [CP-136](#cp-136-each-job-is-tested-and-the-names-between-the-jobs-are-not) | CI workflows | Test what passes between jobs (artifact names, `needs`, tags, inputs), not only what each job does. |
| [CP-137](#cp-137-a-rollback-that-asks-the-registry-fails-once-the-registry-is-cleaned) | Rollback | Pull only images the server lacks, and do a real rollback after changing retention or deploy code. |
| [CP-138](#cp-138-tests-that-pass-can-still-break-the-time-limit-of-their-group) | Adding tests | Run the whole preflight before a push that adds tests; a group over its limit refuses every ship. |
| [CP-139](#cp-139-two-subagents-with-one-scratch-folder-run-each-others-scripts) | Subagents | Give each subagent a scratch folder of its own, and check the diff of every worktree afterwards. |
| [CP-140](#cp-140-a-job-that-needs-another-can-still-run-when-that-one-was-skipped) | CI workflows | With a status function in `if`, ask for `needs.<job>.result == 'success'` for every needed job. |
| [CP-141](#cp-141-a-map-font-can-be-missing-or-split-letters-and-every-test-still-passes) | Map labels, fonts | Look at a picture of joined letters per script; fail unless the script's own font file was served. |
| [CP-142](#cp-142-a-change-to-the-map-bundle-is-not-shipped-until-its-hash-is-pinned) | Map bundle, ship | Prepare and pin the bundle in the commit that changes its files; preview the page with that bundle. |
| [CP-143](#cp-143-code-that-compares-the-words-of-a-message-breaks-when-the-words-change) | Page wording | Compare with the wording file's entry, never with typed words |
| [CP-144](#cp-144-a-check-that-crashes-can-look-like-a-check-that-passed) | Push, private data | Run the scan as its own step; go on only after reading a finished result |

## CP-001: Isolate the boundary being tested

**Java-backed area admission, 24 November 2026:** standalone body-control
fixtures did not prove the Java-backed route rejects before current-authority
resolution. Assert both the 413 and zero authority and downstream calls at
the actual Go guard; a late 413 alone does not prove ordering. Preserve the
unchanged endpoint encoding rules and successful within-limit controls.
Pre-authority checks must be header-only: the first fix buffered whole bodies
before identity and outside the handlers' concurrency permits, so anonymous
clients could force about 10 MB reads that `main` refused after reading 0
bytes. Count the body bytes read before every pre-identity refusal, and size
overflow bodies well past `limit+1` so an uncapped read is visible.
[Engineering evidence](../../execution/maps-priority/20261124-request-policy-engineering/HANDOFF.md) ·
[Review](../../execution/maps-priority/pr-27-review/DECISIONS.md).

**Road note publisher fixture, 17 November 2026:** an approved authenticated
publisher with section edit received 404 when the underlying road allowed only
read. Inspect both links in `sectionPermission` and provision the intended
authority on both fixture parents. Test the record create, publish and withdraw
through product routes. The [P10-T025 follow-up](../../execution/maps-priority/p10-t025/WITHDRAWAL.md)
retains the first denial and the corrected composed result.

**Read-only workflow fixture used for edits, 3 November 2026:** the new native
saved-route rename retry reached workflowRoutes but returned404because that
fixture mounted only ReadHandler. Current authority checks passed; no mutation
was accepted. Inspect actual handler capabilities before selecting a write
journey. Reuse the existing full Maps handler only in the owned fixed-principal
fixture, preserving current ACL/receipt/body controls and default product gates.
The failed run and current composition are in `evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/first-failures.json`.


**Private-projection fixture namespace recurrence, 3 November2026:** a suffix
match for `/areas/{id}` intercepted `/api/v1/metadata/areas/{id}` and returned
the saved-area document during a metadata-access check. The strengthened product
parser correctly refused that malformed page. Match the complete API namespace
in the fixture; retain the strict schema/identity checks. First failure and
selective three-browser retry are recorded in
`evidence/acceptance/maps-preintegration/20261103T120349.931197Z/CURRENT-RUN.json`.


**Cancellation-aware fixture notification,OG07,3November2026:** the bounded
preflight test hung during cleanup because `blockedInitialRegistry` sent to a full
notification channel before observing cancellation. An8secondfocusedtimeout
retained the exact blocked goroutine; no product starvation cause is inferred.
Select on request cancellation while sending the fixture notification. The
original256pending/twoactive/promptoverflow/finalfence/zero-leak assertions stay
intact; three targeted race repetitions and the full affected race package pass.
Historical test bytes and dependent canonical metadata are preserved at
`evidence/acceptance/pending-maps/20261103T014753.566120Z/historical-source-binding.json`. Do not
repeat whole shared runs for a hanging test before taking a short timeout stack.

**Actual search last-good identity, OG15, 2 November2026:** preserve `native-and-browser/http-13.json`: a named bank branch disappears from one broad50-result cutoff although prior calls included it. Do not equate unspecified broad ranking with index mutation. Freeze typed-ID responses, native database/source/index identity and exact source geometry for invariance; keep all three named/point canaries as separate explicit source-centred native queries. Retain broad observations without manufacturing relevance judgments.


**High-DPR touch fixture recurrence, OG25, 1 November2026:** retain compatibility-runs20261101T100635.174340Z/20261101T100838.591600Z and child `drawn-dpr-diagnosis.json`. All three retained vertices match independent Mercator expectations within~2e-12degrees; a40pxsquare closed inside the touch closure target before its fourth intended vertex. Use100pxseparation while preserving all four vertex, DPR2, route/draft/style/layout assertions; do not loosen geometry tolerances or call it a renderer coordinate bug. Current retry is in the owning implementation record.

**Compressed fixture-size recurrence, OG29, 1 November 2026:** retain `evidence/P08/revision-runs/20261101T073556.265791Z` and the exact helper snapshot. A10,000,001-byte whitespace payload compresses to19,595bytes under the pinned Go gzip writer; an invented16KiBcompressed-size assertion failed before the actual admission test. Keep the10,000,000-byte expanded product limit and require a measured100-fold-or-better expansion instead. Final48direct/forwarding-ingress refusals pass at `evidence/P08/revision-runs/20261101T073636.461192Z`, with zero identity/SQL calls, identical six-table hashes and warmed/final retained heap1,417,936/1,415,248bytes. No product limit changed.

**Native metadata-profile anchor recurrence, OG28, 1 November 2026:** the new dense
25–75% interval fixture supplied full-edge anchors, correctly producing a
review-required selection before any dense record was written. Preserve
`evidence/P09/directions-runs/20261101T054229.644605Z/report.json` and the exact
first helper bytes at
`evidence/acceptance/route-metadata/20261101T053943.288854Z/profile-first-failed.go.snapshot`.
Use the independently authored quarter/three-quarter coordinates on each curved
source corridor; keep the production anchor tolerance and review refusal intact.
The earlier unavailable Docker daemon is a separate environment failure, not
this selection failure. Final verification belongs to the OG28 profile record.


**Temporal source-fixture boundary, OG14, 30 October 2026:** restricted origin/destination edges did not test a conditional through-path. Keep ordinary approach/exit edges valid, derive direct/bypass geometry from original source coordinates and read pinned `is_conditional_active`: it uses local whole minutes with inclusive endpoints, not an assumed seconds-exclusive end. Native short-street maneuver coalescing names the approach; exact source geometry is the primary path oracle. First failed temporal runs062621/062903/063153/063307 remain; final12native boundaries under2engineTZs,3publichostclocks,90legality/192HTTPS pass at `evidence/P09/profile-runs/20261030T063529.608531Z/report.json`. Public time capability remains false.

**Inspector source-fixture recurrence, OG09, 30 October 2026:** the retained archive copies source bytes as `input/source.osm`, while the immutable acquisition manifest requires its content-addressed `data/originals/sha256/.../original` path. The first inspector fixture correctly refused `OBJECT_UNAVAILABLE`; a separately authored prior-source manifest then correctly refused a flat path as `INVALID_OBJECT_PATH`. Preserve `evidence/P06/map-runs/20261029T224642.130522Z/report.json` and `20261029T224738.061172Z/report.json`. Read the acquisition loader before composing archive fixtures; stage hash-verified current/prior bytes at each exact declared content-addressed path. Keep the immutable original manifest and all parser/path/hash restrictions unchanged. Verification is recorded in the OG09 inspector delivery record.


**Pool prerequisite-clock recurrence, OG07, 30 October 2026:** race instrumentation exhausted10/20ms fixture deadlines during Warm, before either target deadline/drain assertion. Preserve `evidence/P13/release-composition-runs/20261029T221442.160121Z/report.json`. Warm under the normal fixture budget; use250ms only for the tested public operation, explicitly observe DeadlineExceeded before checking blocked close/late bytes, and let the operator drain exceed it at300ms while retaining the40soperator cap and all five faults/retries. Product deadlines stay unchanged. Five repetitions pass in12.299seconds; exact native executable comparison avoids replaying unaffected physical collection for dependency-test-only changes. `evidence/P13/physical-collector/20261029T211824.486562Z/pool-fixture-race.json`.


**Operational tile-probe recurrence,29October2026:** the cleanup recovery helper
truncated an existing3,495,203-byte zoom0 tile at an invented1MiB read bound, then
correctly failed its SHA check. The independent complete tile, archive, route and
search checks passed. Reuse the existing8MiB country-tile bound; retain the first
helper refusal and all exact deletion/diagnostic hashes. Evidence:
`evidence/maintenance/disk-and-tests-review/20261029T090829.778026Z/probe-limit-correction.json`.

**Search read-only preflight recurrence,29October2026:** the first new fixture put its output beside its inputs and correctly hit the unchanged output-parent overlap guard. Retain `evidence/P04/national-search/20261029T050741.556393Z/checks-first.json`; separate fixture input/output parents, then verify no-clobber, changed files, symlinks and cancellation. The later host-Python national inventory lacked the existing pinned osmium dependency; retain `checks-fixture-layout-retry.json` and reuse the recorded `.tools/pyosmium/bin/python` command instead of installing or changing global Python. Only failed/unexecuted stages were retried;19models/13CI pass.

**Native search snapshot recurrence,29October2026:** the two-feature Nominatim dump includes18,109,542bytes of native reference data, exceeding an invented16MiBrestore-fixture threshold. First parent `evidence/P04/national-search-native/20261029T011620.487295Z/report.json` retains the failure and passing import/quota/cancel cases. Reuse the existing256MiBregional snapshot cap with an exact tiny-source SHA/row guard, then restore the same immutable dump rather than importing again. Native reverse may return the independently authored nearby road9001 at the cafe1coordinate; constrain all accepted identities/names/positions to original source geometry and retain unverified-address semantics. The final selective restore `20261029T011853.842890Z` passes with a new cluster and actual role-write denial.

**Crossing fixture recurrence,28October2026:** an unnecessary auxiliary evidence row first used Point geometry in a LineString-only fixture table, then collided with an existing fixed UUID. Preserve road runs `20261028T014950.851047Z` and `20261028T015306.331153Z`. Reuse the actual domain rows and owned result artifact; do not add a duplicate fixture ledger. Final31-native/10-browser/restart proof `evidence/P10/road-runs/20261028T015903.333326Z/report.json` passes. Freeze exact pre-browser metadata IDs as well as sections so native fixture additions cannot manufacture rendered-write counts.

**Area publicfixture recurrence,27October2026:** validatedgeometrydidnotgrantpublication; predecessor0013SQLguardblocksallarea publication untiltheowningworkflowexists (`evidence/P08/revision-runs/20261027T144537.587504Z/report.json`). Do notinjectpublicstateorbypasstheguardtoforceP08-T029preconditions. Keepthatscenarioopen; actualprivateHTTPcovers/ACLslicepasses `20261027T144721.136989Z`. InspectowningSQLanddocumentedpublicationgapbeforepreparingpublicfixtures.

**OG23 profile-isolation recurrence, 27 October 2026:** the prior limit test left sixteen approved bicycle rules on another graph, so new independent engine isolation correctly failed graph compatibility. Run that independent case before saturation, retaining all limit/graph assertions and first failure `evidence/P10/typed-control-runs/20261027T074809.699762Z/report.json`. An uncontrolled truck already took the high-clearance bypass; freeze actual separate profile baselines and compare exact native requests before/after car-only approval. The final26-case proof is `20261027T075129.988020Z`; no clearance or profile rule is relaxed.


**Road browser breadth recurrence, 26 October 2026:** the ordinary curved
journey reused the latest native breadth catalogue, then selected its first road
by random UUID order. It loaded the separate two-edge source loop while the
independent metadata seed belonged to the named native curve, correctly returning
zero matching records. Retain
`evidence/P10/road-runs/20261026T104501.629045Z/report.json` and its browser bodies.
Select the explicit `Owned native curve` fixture label; the isolated authored
single-edge variant has exactly one road. Keep both exact metadata assertions,
complete restart capture and the native breadth catalogue unchanged.
The separate native capture query also misclassified pre-browser breadth
selections as UI writes; retain the four passing browser cells and failed native
capture at `evidence/P10/road-runs/20261026T104849.724707Z/report.json`. Freeze
and retain every exact pre-browser section ID after prerequisite seeding, then
inspect every new section independently. Do not drop the two-record metadata
oracle, current grant checks or complete database/process restart capture.


**Regional browser fixture recurrence, 26 October 2026:** adding a waypoint
inserts before the destination; removing the last stop left the new blank
intermediate row and correctly failed numeric validation. Retain
`evidence/P13/regional-browser/20261026T075134.139092Z`. The corrected journey
calculates three actual stops and removes the intermediate stop. A held cancelled
request must abort its transport, rather than later forwarding orphaned work into
the native single-worker gate; retain the observed busy failure at
`evidence/P13/regional-functional/20261026T080025.009258Z`. The current four-cell
pass at `20261026T081129.396771Z` preserves cancellation and capacity assertions.


**Small-agent preparation review, 26 October 2026:** all twelve submitted patches
passed patch dry runs, but an unconnected client could not reach its intended
503 response, decimal-ID mutations also mismatched the typed ID, and one computed
object key was invalid JavaScript. Primary review corrected those fixtures before
execution and retained exact submitted bytes at `evidence/planning/small-agent-64-integration/20261026T025439.802214Z/submitted-RESULTS.md.snapshot`.
Keep non-target preconditions valid, freeze independent expected literals and run
the owning model suite; patch applicability is not runtime verification.

**Selected-source/catalogue fixture recurrence, 26 October 2026:** the first
actual-source assertion used one-based SQL ordinals although the existing
importer stores zero-based ordinals; staging itself succeeded. Retain
`evidence/P04/postal-import-runs/20261026T020744.283043Z/report.json`. The new
independent catalogue target initially reused immutable `g2` artifact IDs and
correctly hit the registry primary key; retain
`evidence/P13/rebinding-native/20261026T021415.414157Z/report.json`. Inspect
current schema/ordinal/identity contracts; use the existing zero-based source
ordinals and a separately named complete release/catalogue fixture. Do not
relax registry uniqueness or geometry/identity assertions.

**OG06 larger-tile recurrence, 25 October 2026:** the retained 36-copy native
archive from `evidence/P04/tile-job-runs/20261025T175506.062357Z/report.json`
fails a newly authored overprecise metadata expectation. Independent application
of the existing decoder also rejects z6 density (180 > 128), retained under
`evidence/P04/search-scale-development/large-tile-budget/report.json`. Preserve
both observations. Match native five-decimal metadata serialization, use 16
copies within the unchanged density policy, and retain every per-tile/schema/
geometry/identity oracle. A larger fixture must satisfy all non-target budgets;
do not increase caps or admit the rejected archive to make measurement pass.

**OG06 native search recurrence, 25 October 2026:** recovery run
`evidence/P04/search-job-runs/20261025T174806.689521Z/report.json` correctly
refused the initial 4,096-file assumption while native partition tables were
being created. Keep output limits unchanged and give the separately owned
database its own bounded, measured runtime-files policy. Retain aggregate disk
accounting, the failed attempt and new strict policy-boundary checks.

**OG07 startup-fixture recurrence, 25 October 2026:** the new durable publication
fixture used a 15-character idempotency key, below the existing 16-character
minimum. The [retained native run](../../evidence/P13/release-composition-runs/20261025T081104.719744Z/report.json)
correctly refused preparation after passing its missing-publication startup
check. Use independently owned keys satisfying the existing contract before
testing startup/restart; no idempotency validation or admission rule is relaxed.


**OG07 native-upgrade recurrence, 25 October 2026:** the new native worker had
road read authority but lacked the edit authority required by explicit rebinding.
The [first queue composition](../../evidence/P13/rebinding-native/20261025T063443.629465Z/report.json)
correctly refused before the geometric assertion. Grant the owned worker both
required capabilities; keep the original road-authority rule and the independent
realignment-refusal assertion. The subsequent 17-group native inventory passes.

**OG19 template-HTTP recurrence, 24 October 2026:** a new HTTP template under
principal A polluted the existing domain inventory's exact one-template list.
The [first native attempt](../../evidence/P10/road-runs/20261024T151218.909073Z/report.json)
retains both failures. Isolate the template principal as well as its road section;
retain the earlier exact list assertion. The [first browser composition](../../evidence/P10/road-template-http-verification/20261024T151554.369768Z/report.json)
then passed all three rendered journeys but exposed the later native-owner list
running after the browser added its own template under A. Run the complete native
inventory before the mutable browser fixture. Preserve both exact assertions and
first browser proof; do not filter away unexpected owned templates to get a pass.
Current verification belongs to OG19.

**OG19 road-authoring recurrence, 24 October 2026:** the new editor HTTP extension
used the preceding inspection test's section after that test intentionally
advanced its revision. Creating metadata pinned to revision 1 correctly returned
412. The [retained first native/browser attempt](../../evidence/P10/road-runs/20261024T002449.000836Z/report.json)
keeps this failure separate from the existing canvas screenshot action timeout.
Create a separately owned section for the editor contract; preserve the inspection
revision-staleness assertion and the editor's strict current-revision guard.
Current passing verification belongs in the OG19 implementation record.


**OG22 section-inspection recurrence, 23 October 2026:** the first new selection
HTTP assertion reused route metadata whose explicit validity ended on 22 October,
so a fresh 23 October inspection correctly returned no matching publications.
The [retained first run](../../evidence/P10/road-runs/20261023T170917.087147Z/report.json)
keeps that fixture failure separate from the browser startup failure. Seed
independent evergreen fixture publications for the selection contract; retain
existing exclusive-effective-end tests and do not extend expired record dates.
The [next native attempt](../../evidence/P10/road-runs/20261023T171207.971964Z/report.json)
verified the new authority barrier but caught its fixture leaving B's road read
grant active before an unchanged predecessor denial. Restore the prior grant
state before returning; retain the original denial assertion.


**OG20 breadth-catalogue recurrence, 23 October 2026:** the first durable fixture
attempt inserted a separate partial catalogue per road under the same graph and
profile, violating the existing registry primary key. The [failed inventory](../../evidence/P10/road-runs/20261023T082327.140244Z/report.json)
is retained. Inspect the owning schema first; combine fixture roads under one
trusted graph/profile catalogue and reuse it for each independent selection.
The correction changes fixture assembly, with no schema/uniqueness relaxation.

**Observed, 19 October 2026:** a supposed valid 65,536-byte record exceeded an
independent per-string limit. The fixture was invalid before it reached the
intended boundary. **Prevention:** compute the complete encoded shape, assert
non-target constraints, and test limit minus one, limit, and limit plus one.

**Evidence and coverage:** [OG01's observation, fix and verification](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/mistakes_and_improvements.md#boundary-fixture-violated-a-second-limit)
and [P00 contract tests](../../tests/contract/test_phase0_contracts.py).
Existing boundary tests cover their declared limits; new fixtures still need
independent review of all constraints.

**OG25 platform-fixture recurrence, 22 October 2026:** the legacy granted-location
test used a native Playwright override without declaring a timestamp. Firefox
delivered a synthetic fix 86,398,621 ms ahead of the page clock, correctly rejected
by the new freshness rule. For the granted-fix contract, keep permission,
coordinates, uncertainty and receipt time valid; isolate stale/future timestamps
in their own cases. [Raw payload observation and exact fixture correction](../../evidence/P12/compatibility-location-platform/20261022T075015.264400Z/report.json)
retain the failure. The fixture supplies an explicit receipt timestamp after the
native permission/coordinate response and logs the raw timestamp separately.
This does not certify real browser/device timestamp behavior or establish the
cause of the observed clock discrepancy; current verification remains required.

**OG07 migration-fixture recurrence, 22 October 2026:** after adding migration
0024, the database inventory's hard-coded future/injected version also remained
24. Its unknown-history insertion collided with the real ledger row. Derive
injected/cancelled/unknown versions and names from `len(migrations)+1`; retain
an independent expected installed migration count. Parameterize the test SQL
through a variadic helper, and compile the changed helper before native execution.
The [first database failure](../../evidence/P03/database-runs/20261022T161445.201584Z/report.json),
[helper compilation failure](../../evidence/P03/database-runs/20261022T161651.721080Z/report.json)
and [passing database retry](../../evidence/P03/database-runs/20261022T161712.327076Z/report.json)
remain distinct. A preceding queue fixture also omitted the publisher's road/section
read grants; the [retained native failure](../../evidence/P13/rebinding-native/20261022T161021.989278Z/report.json)
correctly refused publication. Keep non-target current permissions valid when
testing independent binding/publication behavior.

**OG07 upgrade-rehearsal recurrence, 22 October 2026:** the actual metadata
rollback fixture granted the viewer record access but omitted its referenced
area read grant. The [first native attempt](../../evidence/P13/upgrade-native/20261022T171212.297586Z/report.json)
correctly refused the read. Grant both current subject and record access before
testing independent record revocation/rollback. Keep authorization setup valid
without bypassing the owning domain read rules.

**OG20 native-bridge seed recurrence, 23 October 2026:** the new restart seed
used a Point in the existing LineString-only engineering fixture column. Native
catalogue persistence and matching had passed before the seed was refused.
Inspect the existing fixture SQL type before constructing a recovery seed;
keep non-target schema constraints valid. The [first failure](../../evidence/P10/road-runs/20261023T020011.315047Z/report.json)
is retained; the seed now uses the existing LineString fixture contract. No
application schema or matching assertion is relaxed.

**OG20 fault-response recurrence, 23 October 2026:** the invalid-catalogue/stale-pin
browser assertions passed, but the new common audit rejected an injected error
response because its fixture omitted `Cache-Control: private, no-store`. The
[retained failure](../../evidence/P10/road-selection-browser/20261023T032635.301792Z/report.json)
keeps those outcomes distinct. Keep non-target transport headers valid when
injecting a targeted status/body failure; actual handler header assertions remain
independent. The correction preserves no-store checks rather than skipping the
injected response.

## CP-002: Use independent test expectations

**11 November 2026 — PR #5 acceptance evidence.** The batch verifier accepted
matching hashes for reports whose tests generated the rated-load and soak
samples in memory. Check that the invoked runner actually measures the original
workload, duration and correctness before promoting a manifest. Keep model
checks in the portable model suite and real service, duration and authority
checks in the owning runners. The branch review records each unmet assertion
and preserves the original PR bytes by commit.
[PR #5 procedure review](../../execution/maps-priority/pr-5-review/DECISIONS.md).

**12 November recurrence.** A follow-up recorder wrote the 30,000-attempt
smoke result after four localhost reads. Other recorders wrote literal restore
results or attached mocked browser reports to deployed procedures. Audit the
exact runner, commands, assertions and raw output before accepting a receipt.
An artifact can retain component value while the original procedure stays open.
[Follow-up audit](../../execution/maps-priority/pr-5-followup/DECISIONS.md).

**12 November 2026 — P06-T018 tile oracle.** The first live run compared one
tile with the entire z14 archive inventory. Derive tile membership from the
authored source coordinates and tile buffer before comparing decoded IDs.
The bench east of the selected tile was correctly absent, and the corrected
comparison passed against the actual served bytes.
[Run history](../../evidence/P06/scenarios/P06-T018/run-history.json).

**12 November 2026 — P12-T003 and P12-T004 filter toggle and link timing.**
1. In P12-T003, filter toggle sequences must preserve camera position across
independent checks so rendered feature comparison matches the pinned view.
2. In P12-T004, `Workspace.tsx` resets the shared link state (`setShare('')`)
whenever selection or filter changes occur. Clicking 'Create public view link'
before asynchronous neighbour/inspection responses settle clears the generated
link input. Await asynchronous postal and inspection resolution before creating
public view links.
[Run evidence](../../evidence/P12/P12-T004/view-link-privacy.json). The first PR review also found that the copy helper
fell back to the input when clipboard access failed. Seed a sentinel and
assert that the actual user copy overwrites it with the generated link.
Keep non-default filter exclusions active across edit return so a reset fails
verification. Scope fixture teardown to the actors and grants it created.

**13 November 2026 — P12-T002 map resource observations.** The submitted
browser run passed with null resource snapshots. Require the owned-build
observer, measure sources, layers and listeners in equivalent ready states,
and retain the measurements for each cycle. Check actual elevation responses
and overlay rendering for each applicable selection. Treat a missing observer
or failed transition as unfinished verification.
[Reviewed run](../../evidence/P12/P12-T002/review-run.json).



**Map click oracle, 3 November2026:** a real pointer click differed from the
camera centre because browser layout/coordinate rounding moved the dispatched
pixel. Preserve the failed comparison. Observe the actual canvas pointer pixel
and independently unproject it for the expected geographic coordinate; retain
the original five-decimal assertion rather than loosening it. Boundary workflow
first failures and corrected tests: `evidence/acceptance/boundary-map-workflows/20261103T123840.865864Z/review-and-failures.json`.

**3November2026 — reverse topology matrices:** real source overlap comparisons
exposed a reference-checker assumption that a symmetric relation name made its
fullDE9IMmatrix symmetric. Reversing geometries transposes all nine entries.
Keep the complete matrix assertion and authored asymmetric/involution controls;
never change the product result or drop matrix checks to satisfy the fixture.
14postal methods and10actual defect directions pass after the correction; first
failure retained at`evidence/acceptance/independent-nine/20261103T034933.394320Z/overlap-product/report.json`.


**3November2026 — source-route interiors:** way-ID/distance/endpoint agreement
did not check the candidate's interior geometry. Extend the existing source QA
with pinned original directed intervals and bounded every-vertex/segment and
backtrack checks; require finite observed metrics for every native child row.
Authored detours/reversals/nonfinite inputs fail; all216actual short cases pass
within0.110m of source, without inferring legality/admission/national coverage.
Evidence and test-first failures: `evidence/acceptance/independent-nine/20261103T031832.046807Z/source-interior-review.json`.


**Decimal reference precision, OG11, 3 November2026:** the first new postal
reference helper imposed a12decimal-place grid budget. Ordinary IEEE arithmetic
in a tiny hole fixture produced1.7999999999999998 and was incorrectly refused.
The bounded reference now retains up to18original decimal places and checks
exact integer/rational segment intersections against GEOS and independent WGS84
lengths; it never rounds/repairs the source to hide a mismatch. Seven tiny cases
and six actual source-pair/symmetry comparisons pass. First failure and exact
helper snapshots remain at
`evidence/acceptance/source-reference-math/20261103T005959.348378Z/first-math-source-index.json`.

**Source-semantics audit, 1 November 2026:** comparing every source_stretch_ms entry with a four-item list incorrectly rejected the existing additional100ms neighbour-highlight target. Check the four explicitly named original goals independently; retain additional targets and all unrated/source/operator gates. The first failure and hash-matching original helper snapshot remain in `evidence/acceptance/benchmark-evidence/20261101T042243.776207Z/source-review-1`; the corrected final four-topic review passes at `evidence/acceptance/benchmark-evidence/20261101T042243.776207Z/source-review-3/report.json`. Emit finite stage/cause diagnostics so a failed review identifies the exact guard.

**Rolling application fixture recurrence, OG07, 30 October 2026:** first actual
area read correctly returned200 but its fixture expected `future` where the
existing original document says `new_field`; the next native attempt correctly
refused a metadata URL missing its established `records/` segment. Retain
`evidence/P13/upgrade-native/20261030T032716.842558Z/report.json` and
`20261030T032831.942555Z/report.json`. Read actual source/transport contracts before
writing cross-version oracles; preserve null/false/Unicode/current-ACL assertions.
The next byte bridge incorrectly constructed a Response with an empty Buffer
for actual204; Node correctly rejected a body on a no-body status. Preserve
`20261030T032920.158458Z/report.json`; use null for204/205/304 without synthesizing
server bytes. Final actual31/32/33app and1/2contract proof passes at
`20261030T034040.700510Z/report.json`. Exact valid stale412/denied404commands and
full no-effect hashes replace a weaker malformed-body4xxfixture before acceptance.


**Schema recovery oracle recurrence, OG07, 30 October 2026:** the compatible candidate correctly passed schema/publication and refused missing descriptor paths as `configuration_invalid`; the first fixture expected `dependency_unavailable`. Retain `evidence/P13/upgrade-native/20261030T021306.331783Z/report.json`. Inspect the owning `ReadFile`/startup classification; correct only that expected cause, preserve baseline schema refusal and every data/privacy assertion. The full native browser recovery then found a stale expectation for the internal search/directions code in UI (`20261030T022256.099373Z`). Current clients deliberately show friendly messages. Assert those exact messages and independently retain the actual503/RELEASE_UNAVAILABLE/no-store transport checks; do not expose technical codes merely to satisfy an old test. The raw coordinator error uses top-level `code`/`remedy`, rather than the domain error envelope; the mistaken nested-code check is retained at `20261030T022531.509485Z`. Inspect actual owning bytes before asserting the envelope. Final native/restoration/rendered proof passes at `20261030T022708.001083Z`.

**Managed Linux child-oracle recurrence,29October2026:** Go may spawn an owned child from any runtime OS thread. The first composed run passed late-web/cancel cleanup then incorrectly found no child under only the main thread. Aggregate `/proc/<host>/task/*/children`, deduplicate, require exactly the pinned native executable, and confirm its exact PID disappears after host exit. Retain `evidence/P13/release-composition-runs/20261029T164324.105880Z/report.json`; physical-lock and listener checks remain independent.

**Telemetry oracle recurrence,29October2026:** the new retirement fixture expected9JSON fields by copying a neighboring collector diagnostic that has an extra deleted-files field. Its actual eight-field guard event was correctly correlated and safe, but the fixture failed. Assert the explicit allowed field names for this operation. Retain `evidence/P13/releases-native/20261029T145726.906546Z/report.json`; owner correction and current retry are recorded in OG07.

**Public error-review recurrence,29October2026:** the new retained-wire review expected the generic Go404body, while the owning bounded public service emits its finite Not Found body. Preserve `evidence/acceptance/maps93/filter-review-20261029T113101.377879Z/public-filter-error-oracle.json`; check the actual owning contract and raw bytes, then correct only the review oracle. The source-independent4queries×2resource kinds×2bases and40rendered cells pass; do not rerun or relabel UI for an auxiliary review-only error. Corrected reusable review: `scripts/testing/review_map_filter_errors.py`.

**Original-name search recurrence,29October2026:** actual compact point loading refused ten source names containing only punctuation, although the exact selected-byte inventory passed. Keep `evidence/acceptance/maps93/20261029T102726.387626Z/actual-input-qa.json` and `source-text-diagnosis.json`. Preserve original IDs/points/literal labels and leave those labels without text tokens; do not rename or silently discard the source rows. A focused identity-lookup regression and20original city-ID/name/point cases pass using the same sealed derivative.

**OG19 optional-template recurrence, 27 October2026:** a new category browser assertion expected an omitted template although the existing editor emits contract-permitted null. Keep failed `evidence/P08/editor-browser-runs/20261027T083539.970760Z/report.json`; assert exact null plus complete attribute/API/UI equality. All10 five-profile cases pass in `20261027T083804.555286Z`. Do not conflate optional absence/null or relax accepted field typing.

**OG23 temporal recurrence, 27 October 2026:** new dynamic nanosecond departures violated the existing PostgreSQL-aligned microsecond contract. Retain `evidence/P10/typed-control-runs/20261027T074937.550365Z/report.json`. Use one-microsecond before/at/after cases and truncate recorded fixture clocks to that precision; never relax instant validation to admit a test. Actual1.5-second expiry and future-departure native effects pass at `20261027T075129.988020Z`.

**OG19 HTTP concurrency recurrence, 27 October 2026:** conflict non-effect checks initially compared request key order against canonical stored order. Retain `evidence/P10/editor-native-runs/20261027T074443.411841Z/report.json`. Freeze the actual stored canonical snapshot before the rejected command and compare exact bytes afterward, with a separate literal-value assertion. The invalid If-Match string is a stale412 under the existing parser, not an assumed400; retain `20261027T074514.539472Z` and inspect owning response contracts before writing expectations.

**OG13 saved-hole recurrence, 27 October 2026:** independent geodesic area passed, but a new browser oracle compared an authored counterclockwise hole against the existing canonical clockwise-hole policy. Retain `evidence/P08/saved-runs/20261027T070143.985400Z/report.json`. Author the canonical expected reversal independently and keep complete exact geometry plus metric checks. The corrected 50-cell proof is `evidence/P08/saved-runs/20261027T070949.741095Z/report.json`; original input/oracle bytes are retained.

**Public-map coordinate oracle recurrence, 27 October 2026:** a new centre-pick assertion required five-decimal precision even though touch hit-testing rounds screen pixels. The retained Android failure differs by 0.000008560593 degrees. Bound the pointer-only observation by one z14 CSS-pixel width, 360/(512*2^14); keep typed-coordinate string precision exact and latitude/longitude independently checked. Receipt: `evidence/acceptance/session/20261027T053759.450866Z/public-control-first-failure.json`.

**Selected postal adapter recurrence, 26 October 2026:** new expectations
incorrectly required omitted rather than explicit-null unknown coordinates and
a generic malformed code for duplicate keys. The existing contracts use null
and `DUPLICATE_KEY`. Retain
`evidence/P12/review-source-development/20261026T020153.665370Z/report.json`.
Read the owning representation/codes first and retain independent exact numeric
token, unknown-value and duplicate-key assertions.

**OG19 template-HTTP recurrence, 24 October 2026:** the new wire assertion compared
input key order against the existing canonical JSON ordering. The
[first native attempt](../../evidence/P10/road-runs/20261024T151218.909073Z/report.json)
retains the mismatch. Write independently ordered canonical fixture literals and
check exact numeric tokens/definition bytes; do not weaken to lossy parsed values.

**OG19 rendered-pagination oracle recurrence, 24 October 2026:** the first
permitted browser run created a record successfully, then the new test expected
an exact save-status string while the current UI appends `Current draft retained.`
The [failed browser report](../../evidence/P10/road-selection-browser/20261024T111847.497397Z/report.json)
retains the HTTP 200, screenshot/trace and failed assertion. Read the existing
status semantics before asserting presentation text. Match the success prefix
and independently check the exact saved revision/raw values. The original
journey already took ~49 seconds before that check; put the distinct 21-record/
21-revision pagination contract in an isolated test instead of lengthening the
original 60-second deadline. Preserve every existing journey assertion.

**Observed, 19 October 2026:** a generic `_bytes` classification incorrectly gave
parsed-field limits HTTP 413, and its test repeated the same assumption.
**Prevention:** derive expected statuses and values from the contract or a separate
hand-computed oracle. Include malformed and adverse cases; avoid copying the
production decision rule into the expected result.

**Evidence and coverage:** [OG01's classification correction](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/mistakes_and_improvements.md#final-verification-parsed-field-bytes-were-classified-as-request-bytes)
records the independent status table and passing regressions. These tests cover
the corrected contract cases; they cannot establish independence of future tests.

**OG25 raster-oracle follow-up, 22 October 2026:** a recovery check recognized
only the canonical teal line, but the restored drawing editor correctly painted
its blue outline above it. Inspect the failure raster and pinned styling before
equating an absent colour with absent geometry. The corrected recovery check
recognizes both explicit outline colours; the original import/resize failure
has neither. [Exact old predicate, raster observations and adjustment](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
remain retained. The unchanged import/resize predicate still guards its original bug.

**OG25 DPR follow-up:** matching a canvas's CSS width to its backing width can
pass with both values still at the old size. Compare both dimensions against
the actual container at the requested viewport. The [retained samples and exact
stronger predicate](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
expose this self-consistency error. The new full matrix must verify the stronger
condition before resize acceptance is claimed.

The enlarged-layout case also needs to await container/backing readiness after
CSS zoom before its next UI action. A late resize clears the previous view's
feature list by design; accepting an old ready label before the observer runs
is insufficient. [The 43-pass subpath failure and passing focused readiness
check](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
retain the unchanged feature assertion and deadline. Full-matrix verification
after that test-only readiness change remains required.

**OG21 private-cookie oracle recurrence, 23 October 2026:** WebKit completed the
actual save/name/reload journey but Playwright's reported request headers omitted
the fixture canary. That observation alone cannot prove a missing wire cookie.
The [retained matrix failure](../../evidence/P09/directions-runs/20261023T110659.443597Z/report.json)
keeps all assertions and diagnostics. Observe a boolean at the actual owned
server ingress independently of the browser protocol; never infer receipt from
`credentials` configuration or inject a cookie header to obtain a pass. The
fixture-only response header exposes no cookie value, changes no requests and
does not establish real account/session acceptance. Full current verification
belongs to OG21; public credential-omission checks remain independent.

**OG19 comparison-oracle correction, 24 October 2026:** review caught a new
browser expectation using numeric `subject_revision`, while the frozen metadata
schema requires a string reference. The
[owned interrupted run](../../evidence/P10/road-stale-editor-verification/20261024T070457.834513Z/report.json)
and cleanup remain retained as interrupted, not product failures or passes. Read
the frozen schema before writing wire expectations; check exact decimal values
as raw text instead of rebuilding them through JavaScript Number. The OG19 owner
records the corrected selected run separately. The
[first Firefox comparison](../../evidence/P10/road-selection-browser/20261024T072039.033918Z/report.json)
then exposed an input-order expectation against canonical sorted attributes.
Write the independent expected canonical fixture in contract order; retain exact
raw decimal checks without parsing/re-encoding their values. This was a test
oracle mismatch, not a changed runtime contract.

**OG06 projection-order recurrence, 25 October 2026 (CP-002):** the first
small/disk projection parity test compared entire lists despite their declared
lexical versus entity/numeric order. Its [retained failure](../../evidence/P04/pbf-projection-development/initial/tests-2.stdout)
had matching feature meanings. Compare payloads by exact stable ID, then assert
each format's ordering independently. The existing independent point/way/relation
oracles remain; the [current native projection proof](../../evidence/P04/pbf-stream-runs/20261025T114315.812848Z/report.json)
checks all 120,002 authored features and actual Bengaluru coordinates. No format,
feature assertion or small adapter order was weakened.

2 November viewport recurrence: compare the complete authored UUID with the
rendered feature ID, not only a response/state readout. The independent GeoJSON
consumer rendered a numeric prefix until its source used `promoteId: 'id'`.
The first failure and four corrected desktop/Android root/subpath cells are in
`evidence/acceptance/viewport-budget/20261102T104614.849820Z/` and
`evidence/P06/independent-runs/20261102T105425.665894Z/`. Preserve the exact actor
isolation assertion; do not accept a generated numeric renderer ID as authority.

## CP-003: Check JSON array length explicitly

**Observed, 22 October 2026:** pre-acceptance review found that decoding catalogue
bounds into a Go fixed array could discard surplus coordinates.
**Prevention:** validate exact cardinality before conversion; also reject missing,
non-finite, out-of-order and out-of-range coordinates as the contract requires.

**Evidence and coverage:** the [OG18 implementation record](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design)
records the correction. `TestBundleStrictSafeDescriptor` in
[bundle_test.go](../../internal/catalogue/bundle_test.go) rejects three- and
five-coordinate bounds. This is catalogue coverage, not a repository-wide decoder audit.

## CP-004: Withdraw active state when admission is revoked

**Observed, 22 October 2026:** pre-acceptance review found that an active rejected
catalogue candidate could reappear when re-admitted if its active pointer survived.
**Prevention:** atomically withdraw active state with rejection. Re-admission must
require a separate authorized publication with current revision checks. Verify
public reads throughout rejection, re-admission and explicit republication.

**Evidence and coverage:** [OG18's correction](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design)
and [native integration assertions](../../internal/catalogue/native_integration_test.go)
cover the catalogue domain. The [passing native report](../../evidence/P12/catalogue-native/20261022T032024.697049Z/report.json)
does not establish authenticated product mounting or operator deployment.

## CP-005: Keep source snapshots inert


**Local Go evidence boundary,3November2026:** a retained historical discovery
snapshot still contained active `.go` files under `evidence/P11/policy-baseline`.
Root Go commands traversed the growing evidence tree and discovered that obsolete
package. Preserve all historical bytes and add the local `evidence/go.mod` module
boundary; root `go list ./...` then exactly matches93active source packages in
0.527s. New source snapshots still require inert `.snapshot` suffixes. Retain
both120sregression timeouts and reuse only complete exact-current package passes;
never count partial methods or an obsolete copied package as current product
coverage. See `evidence/acceptance/pending-maps/20261103T014753.566120Z/go-package-selection.json` and the selective shared
verification receipts. No production source/module dependency was changed.

**Before-copy recurrence, OG28, 1 November 2026:** the route-profile preflight
created an inert source copy but also left a raw Go test under `before/internal`.
The shared integration compile gate discovered it as a package and failed.
Preserve `evidence/P03/ci-runs/20261101T054723.332785Z/8.stdout`. Rename every
pre-edit Go copy with `.snapshot`, including generic before/backup trees; verify
no active `.go` remains there. Exact bytes match the independent source snapshot.
Only the failed compile gate reruns and passes; all13other gates including the
full race inventory remain retained. Receipt:
`evidence/acceptance/route-metadata/20261101T053943.288854Z/inert-snapshot-correction.json`.


**Observed, 22 October 2026:** two baseline Go copies kept `.go` suffixes, so
recursive `go test ./...` and vet discovered an incomplete package in evidence.
**Prevention:** save copied source as `filename.go.snapshot`, with exact byte
hashes. Inspect how build/test discovery treats evidence before adding snapshots.
Keep original bytes and record any relocation; do not weaken build discovery to
hide an accidental package.

**Evidence and coverage:** [OG18's failed CI and fix](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design)
and the [hash-verified relocation receipt](../../evidence/P12/catalogue-baseline-relocation/20261022T034202.223701Z/report.json).
Recursive Go checks exposed this occurrence. There is no dedicated automatic
repository-wide rule enforcing snapshot suffixes; the naming rule requires care.

## CP-006: Separate current inputs from historical artifacts

**P05 fixture composition, 16 November 2026:** PR #19 had passing Java/Go browser journeys and a Keycloak delivery fixture with MFA publisher and machine execution. The Java publisher had ordinary OTP, and the machine path was refused. Keep each result tied to the boundary that exercised it. The owning Java reuse amendment requires the shared actor fixture for combined acceptance. Preserve the submitted evidence and use the [review disposition](../../execution/maps-priority/pr-19-review/DECISIONS.md) for current status. Prevention rule: [CP-046](#cp-046-meet-each-acceptance-precondition-on-the-composition-it-requires).

**In-flight input edit, 3 November 2026:** an intermediate overlay browser run
passed three cells against its frozen build, but a further source fix was written
before the runner completed its final input audit. The runner correctly refused
`input_drift`; none of those cells is current verification. Wait for the active
runner to finish before editing its input closure, then run the final frozen
selection. Invalid receipt and subsequent final matrix are kept separately in
`evidence/acceptance/overlay-refresh/20261103T150047.313889Z/first-failures.json`.


**3November2026 — preservation candidate recurrence:** including every owner
Markdownfileinthetouchedsetreportedfivefalsecanonicaloverlapswithunchanged
plans. Derive changed files from exact before/current hashes before checking
canonical references; do not rebind old proofs for an untouched file. The guard
failed before mutation. Receipt: `evidence/acceptance/independent-nine/20261103T034933.394320Z/preservation-first-failure.json`.


**Native copy permissions, OG07, 2 November 2026:** copying the exact graph into an owned Linux volume matched all 12 SHA-256 values, yet the actual non-root reader refused the inherited owner-only files before load. Retain `evidence/P13/release-composition-runs/20261102T014537.754641Z/`. Normalise only the owned copy to files0444/directories0555 and keep both consumer mounts read-only. The next native run validated the copy; source bytes/modes were unchanged. Byte equality does not establish runtime readability.


**Baseline omission recurrence, OG07, 30 October 2026:** the18itempreflight
snapshotted changed Go/SQL/web/runner files but omitted the cleanup-test file
before extending its method family. Full prospective historical audit refused
`exact_historical_bytes_unavailable:tests/maintenance/test_retire_builds.py`
without applying any manifest edits. Preserve
`evidence/P13/regional-history/20261030T034756.078248Z/report.json`. Recover only
exact previous bytes: remove the newly added method from a candidate copy and
require its SHA256to match the existing canonical P13-T023input before saving
an inert snapshot. Recovery receipt:
`evidence/P13/rolling-applications/20261030T031737.016596Z/history-source-recovery.json`.
Future preflight must snapshot every changed helper/test/runner as well as owning
source, before editing. Product/native/browser/CI evidence was unchanged; repeat
only prospective historical preservation and final integrity after recovery.


**SQL embed input-closure review, OG07, 30 October 2026:** the new integration-only
active-user backfill SQL lives outside database/sql. Native upgrade hashing
already covers the complete internal tree; the shared CI catalogue had limited
SQL hashes to database/sql. Extend it to all internal SQL before claiming the
new fixture is covered by CI input identity. Current 14-gate proof:
`evidence/P03/ci-runs/20261030T025241.504495Z/report.json`; owning preflight:
`evidence/P13/active-backfill/20261030T024926.829231Z/preflight.json`.
This was caught before verification, with no stale proof relabeled current.


**Ordinary startup supervisor recurrence, OG07, 30 October 2026:** the schema recovery runner initially named an already retired successful `maps-graph` executable. Preserve `evidence/P13/release-composition-runs/20261030T021655.194278Z/report.json`. Reuse exact graph/corpus inputs and compile the current pinned supervisor when its old disposable binary is absent, as the managed fixture already does. Successful normal and managed compositions now retire only their own verified executables.

**Recovery receipt recurrence, OG07, 30 October 2026:** the extended native retirement recovery passed its database/publication/reference assertions but its final receipt write failed because only the first client had `/proof` mounted. Retain `evidence/P13/releases-native/20261029T220537.182791Z/report.json`. Every separately restarted client that writes proof needs the same explicit owned output mount; read-only root and unrelated mounts/caps remain unchanged. The disposed database requires fresh prerequisites for actual restart verification; a receipt-only claim cannot turn the failed report into a pass.


**Receipt assembly recurrence,29October2026:** the final metadata helper mixed a
relative cleanup receipt with absolute workspace paths and correctly refused
`relative_to`. Normalize receipt paths against the workspace before deriving
logical proof names, preserve the first helper refusal and independently verify
all resulting receipt hashes. Product source/tests remain unchanged. Evidence:
`evidence/P13/managed-retained-host/20261029T170326.823641Z/receipt-helper-first-failure.json`.

**Managed-composition executable recurrence,29October2026:** an immutable fixture report still named a successful disposable maps-graph executable retired by the owned cleanup policy. Retain the pre-setup refusal at `evidence/P13/release-composition-runs/20261029T164247.985132Z/report.json`; verify/reuse original graph/corpus/search/tile bytes and compile only the current pinned Go supervisor, with complete source/toolchain/artifact hashes. Do not silently substitute a new binary under the old digest or rebuild native source fixtures.

**Execution mirror recurrence,28October2026:** historical rebinding added full optional input maps to every scenario and grew `execution/STATE.json` to14,494,646bytes. Shared CI retained the unchanged10MB guard failure at `evidence/P03/ci-runs/20261028T113614.214348Z/report.json`. Compare each redundant mirror to its canonical complete manifest before omitting it from the summary; keep all canonical input/artifact hashes and required work-package mirrors. The existing legacy-scenario contract explicitly permits omission but rejects an inconsistent present mirror.208matching mirrors were removed, reducing the state to5,445,821bytes; preserve this optionality during future rebinding. Focused guard/review tests pass; full historical integrity is recorded in `evidence/P04/national-disk-preflight/20261028T113214.314571Z/final-checks.json`. This is metadata normalization, not input hashing reduction, evidence compression or acceptance promotion.


**Intermediate-commit source recurrence,28October2026:** final history audit `evidence/acceptance/session/20261027T093122.960964Z/history/20261027T194725.836397Z/report.json` refused a missing older postal-cache wrapper snapshot. Current HEAD contained the exact requested98463133 source bytes even though the session baseline commit did not. Recover from a retained commit only after full SHA-256 equality, snapshot every needed intermediate epoch before another edit, and preflight changed logical sources before the full closure walk. `postal-wrapper-history-recovery.json` and `head-input-recovery-preflight.json` beside the session retain exact hashes; the first failed audit is preserved. No runtime outcome is changed by this recovery.

**Canonical-parent input recurrence, 27 October 2026:** the prospective history audit checked an XC-T024 parent input before rewriting the parent manifest. The actual execution validator caught its stale P00-W01 pointer afterward. Preserve canonical input references to exact pre-rewrite snapshots, just as for canonical artifacts, before any parent write. The narrowly bounded correction changes one input path, retaining its exact hash, every other manifest field and execution status. First failure, original bytes and semantic comparison: `evidence/acceptance/session/20261027T053759.450866Z/final-attempt-1/` and `final-integrity-repair.json`. Full execution validation remains mandatory after preservation; a prospective pass alone is insufficient.

**Current archive reuse, 27 October2026:** hardcoded20October archive build inputs became stale after owned-cleanup wrapper changes. Existing assets/search/metadata/browser guards correctly refused before execution. Accept a confined explicit current archive report, preserve full input/archive hashes and capture actual build closure; reuse current verified bytes rather than weakening drift checks or reparsing source. Metadata setup refusal: `evidence/P08/editor-browser-runs/20261027T083306.191782Z/report.json`.

**Acceptance continuation recurrence, 27 October 2026:** new scenario rows and exact historical locators brought one-space STATE formatting 410 bytes above the unchanged 10 MB guard. Preserve every record and digest; compact colon whitespace semantically and make shared writers retain that representation. The independent equality/size receipt and original bytes are retained at `evidence/acceptance/session/20261027T053759.450866Z/state-format-receipt.json`. No test rerun or acceptance is implied by formatting.

**Java reuse planning recurrence, OG05, 27 October 2026:** an otherwise passing
plan rewrite changed ADR/index/identity documents referenced by old scoped proof.
The full execution audit correctly refused the drift. Reuse exact pre-edit
snapshots and retain old manifests before rebinding source/parent paths; never
replace historical input hashes with current bytes or report old tests as rerun.
The existing complete hash/stability audit remains mandatory. First failure and
repair: `evidence/planning/java-identity-gateway-reuse/20261027T010833.659247Z/checks/` and `history/`.


**OG17 metadata recurrence, 27 October 2026:** a two-space rewrite enlarged the
large execution state beyond the unchanged 10 MB repository source guard. The
first final audit is retained at
`evidence/P12/analysis-controls-final/20261027T004348.991266Z/report.json`.
Preserve the existing one-space representation and recheck the guard after
historical-proof recording; parsed state/proof contents must remain unchanged.

**Regional state-size recurrence, 26 October 2026:** exact historical snapshot
locators grew execution/STATE.json just beyond the unchanged 10 MB source guard.
Retain the failed shared/CI run at `evidence/P13/pool-regressions/20261026T084512.769061Z`.
Whitespace-only formatting preserves semantic JSON equality and every record/hash
at `evidence/P13/regional-state-format/20261026T090521.306265Z/report.json`; the
separate shared retry passes. Keep future state writes compact enough for the
existing guard; do not remove evidence closure or relax the guard.


**Regional source continuation, 26 October 2026:** the independent historical
audit refused root source references predating the preceding cleanup, including
foundation lifecycle tests and OG04 owner records. Keep the refused audits under
`evidence/P13/regional-history/`. Recover exact bytes from retained maintenance
snapshots or an append/header-block reconstruction only when its historical
SHA-256 matches exactly. Snapshot parent/child manifests before relocation.
Historical commands, hashes, outcomes and scope stay historical; current regional
runtime evidence is separate. No acceptance is promoted by a locator repair.


**Selected postal reuse recurrence, 26 October 2026:** the initial adapter
wrapper expected a `passed` prefix, but the verified source inventory explicitly
reports `inventory_completed_not_admitted`. Retain
`evidence/P04/postal-source-runs/20261026T020706.422544Z/report.json`. Match
the exact owning schema and all four successful commands, then verify the full
source/parser/config/artifact closure; do not reinterpret inventory as admission.

**Concurrent fixture observation, 26 October 2026:** a complete native postal
pass was followed by `pre-existing resource disappeared` because a simultaneously
running owned graph fixture completed its own cleanup. Retain
`evidence/P04/postal-import-runs/20261026T021629.258079Z/report.json`. These
container-inventory preservation checks do not compose concurrently: serialize
the owning Docker harnesses and retain the first environment failure. Keep the
pre-existing resource assertion unchanged.

**OG06 combined-batch recurrence, 25 October 2026:**
`evidence/P04/tile-job-runs/20261025T173542.942153Z/report.json` completed native
assertions but refused final input integrity after a fixture edit during the run.
Freeze the full source closure before execution; preserve the failed run. Reuse
only exact compiled source/module/binary/log closures, and execute changed native
fixtures anew. Never rewrite the earlier result to hide source drift.


**OG06 four-item regional batch recurrence, 25 October 2026:** the focused reuse
reader expected direct command `exit_code`, but its supplied completed wrapper
contained verified references to earlier commands. The retained first attempt
`evidence/P04/engine-regional-runs/20261025T152300.790767Z/report.json` stopped
before native work. Follow a bounded, cycle-checked reference chain; verify each
original report hash, exact compiled inputs, logs and binaries before reuse.
Negative compiled-source and origin-hash controls refuse before native execution;
the combined regional batch then passes. Do not promote the earlier failed
wrapper or rerun unchanged compiler gates simply because a report is indirect.

**OG19 complete-history recovery recurrence, 25 October 2026:** the existing
rendered journey reached revision 1 through a second page, but its restart
recorder captured only the first 20 entries. Restored counts and a matching
first page did not establish recovery of the oldest document. Extend the same
recorder across every cursor, checking strict order/continuation against the
independent head and SQL revision count; compare every page and oldest exact
raw document after actual database/process restart. Recheck current record,
section and road access on the retained cursor and oldest snapshot. The
[owning continuation](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md#complete-history-page-restart-recovery--25-october-2026-in-progress)
retains runtime evidence and the separate first browser-launch failure. This
is a bounded recovery-coverage correction; it adds no post-restart rendered
journey or product/source/India/production acceptance.

**OG07 historical-closure recurrence, 25 October 2026:** the graph correction
left historical canonical inputs stale. The broader supported-proof inventory
also found maps-only closures and four platform/fixture script changes outside
the execution validator's accepted-status inventory. Before recording, audit
every supported proof and review each exact delta; retain original manifests,
old sources and executed scope. Initial snapshot discovery failed before writes
at `evidence/P13/graph-integrity-development/20261025T044220.301653Z/failure.json`.
When only an archived baseline plus immutable diff exists, reconstruct into an
owned snapshot and require its exact prior SHA-256; never infer historical bytes
from similar current text. Git recovery likewise requires the declared digest.
Source continuation does not re-execute a historical harness or change its
observed architecture. Current reconciliation status belongs to OG07.

**Template resume precedence correction, 24 October 2026:** after capacity recovery,
unused historical candidates overrode newer completed regression children,
unnecessarily repeating four workflow executions in the otherwise passing
[composition](../../evidence/P10/road-template-http-verification/20261024T161420.466487Z/report.json).
Expand in explicit precedence: old candidates, completed nested children, then
explicit top-level slots. The [current wrapper](../../evidence/P10/road-template-http-verification/20261024T162011.910673Z/report.json)
passes with all eight command slots reused (nine references include a roads alias)
and zero child runtime executions. Candidate paths independently match the latest
completed workflow reports. Extra executions and old verifier bytes are retained.



**Storage remediation, 24 October 2026:** after explicit user authorization,
[verified APFS reclamation](../../evidence/maintenance/build-reclaim-development/20261024T160310.040899Z/preservation-verification.json)
recovers about 18 GB while preserving all 1,505 audited paths/hashes. Pilot and full
runs unlink 1,436 redundant originals only after a verified independent clone and
atomic swap; rollback, ACL/xattr/mode/mtime and future-write isolation tests pass.
Native fixtures first exposed absent extended ACLs returning ENOENT and Python's
missing macOS xattr helpers; the implementation uses the local libc APIs and keeps
unknown errors fail-closed. A zero-action pilot exposed benign UF_TRACKED flags;
preserve that flag while refusing all other flags. Full executable parsing also
identified four external `cua-repl.mjs` providers falsely classified as project
builds. Exclude only those exact installed provider entry points; retain the
project-Node refusal test and active-file/mount checks. First failures/zero-action
receipts remain retained. Free bytes, rather than summed `du` counts, establish
observed recovery. The older pending observation below retains its prior scope.


**OG19 storage observation, 24 October 2026:** a [read-only audit](../../evidence/maintenance/storage-review/20261024T154038.833427Z/report.json)
finds 18,588,678,256 duplicate logical bytes in selected generated environments,
including two identical binaries with 423 copies each. Browser/hygiene runners
retain per-run build outputs, exported images and synthetic workspaces; current
capacity acceptance is blocked despite large generated storage. Some runtime
paths/hashes remain proof dependencies. Map the complete required closure before
retention changes; preserve referenced bytes/paths and active/pinned resources.
Logical duplicate size is not measured physical APFS reclamation. No broader
cleanup/deduplication fix is implemented or accepted by this audit; the narrow
cleanup allowlist remains unchanged.

**OG19 template-HTTP resume recurrence, 24 October 2026:** a failed wrapper retained
completed reports but lost unused exact-current prerequisite candidates. The
[separate retry](../../evidence/P10/road-template-http-verification/20261024T152213.911741Z/report.json)
was deliberately interrupted before redundant prerequisite work. Persist candidate
inventories across both failures and passes; validate every candidate's complete
current closure and rendered selection independently before reuse. A stored
candidate is not itself an accepted report. The OG19 baseline retains the explicit
six-current-child preflight; subsequent execution owns actual reuse verification.

**OG19 response-capture continuation, 24 October 2026:** a changed road test
correctly invalidated the aggregate regression report, but passing the enclosing
verification's reports directly to the scoped runner omitted its nested domain
children. Database/permission checks repeated despite unchanged inputs. The
[attempt](../../evidence/P10/road-rendered-pagination-verification/20261024T125838.825169Z/report.json)
was canceled before acceptance and retained. The road verifier now expands the nested
report inventory into prerequisite candidates, then validates each
child's complete input/artifact/binary/recursive closure independently. A stale
aggregate neither admits its children automatically nor justifies rerunning all
of them. The retained baseline `capture-reuse.json` records the first explicit inventory;
expanded entries remain candidates, never trusted passes without current validation.

**OG22 recorder-self-input recurrence, 24 October 2026:** the changed recorder
registered its own hash only after predecessor comparisons, so the first
[preparation attempt](../../evidence/P10/live-enrichment-acceptance/20261023T191151.051950Z/failure.json)
refused its own input as untested after 41 prepared continuations. No canonical
writes had started; all 151 baseline manifest bytes remain unchanged. Pin the
executing recorder's starting source before comparisons and verify the same hash
before publication. Preserve the failure/source/partial copies. Actual complete
recording plus independent manifest/final audits are the relevant acceptance;
no extra test merely mirrors the order of assignments.
Matrix adapters must also resolve and validate the owning child run clocks before
long artifact audits. The [retained second preparation failure](../../evidence/P10/live-enrichment-acceptance/20261023T191928.277098Z/failure.json)
found that the selector matrix has no top-level start time. Use the earliest
accepted native-child timestamp; do not infer a clock from directory names.


**OG22 shallow-resume recurrence, 23 October 2026:** the saved-selection runner
checked a native workflow parent's declared hashes but did not follow its browser
child, so a changed child test source could still be offered as current reuse.
Final recursive recording would refuse it; no canonical proof was admitted.
Reuse the existing `verify_metadata_editor.current` recursive verifier in addition
to all existing parent/artifact/native-binary checks. [Failing-before-fix tests](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/reuse-before-fix.json)
and [current nine-test proof](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/tooling.json)
retain child-source/artifact refusal and the independent native-binary hash gate.
Extend the existing runner suite; include the shared verifier in runner inputs.


**OG22 documentation-recording recurrence, 23 October 2026:** a late edit and
restoration of the CP-010 verification note overlapped canonical recording. The
new W05 proof captured the intermediate documentation digest. The independent
[final audit](../../evidence/P10/live-enrichment-final-checks/20261023T153224.899105Z/report.json)
correctly refused it; all runtime/default-HTTP checks passed separately. Freeze
shared documentation through recording. Retain exact original/intermediate bytes,
version affected proofs explicitly and rerun current integrity gates. Do not
replace an input digest silently or relabel the failed audit as passing.


**OG07 search-adapter recurrence, 23 October 2026:** the
[first provenance attempt](../../evidence/P13/search-adapter-runs/20261023T114427.314832Z/report.json)
found changed whole module files while reusing a sealed native index. Compare
byte-matched historical snapshots and the exact delta; inspect the builder's
actual module closure before treating an addition as unrelated. The
[final record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-search-adapter--23-october-2026)
retains all old/current hashes and proves the added protobuf module is absent
from the index-builder closure. This permits reuse of unchanged sealed bytes,
not reuse of changed application acceptance or omission of module-file hashes.

**OG07 concurrent adapter observation, 23 October 2026:** the
[broad prerequisite audit](../../evidence/P03/prerequisite-audits/20261023T110654.893524Z/report.json)
correctly found route/web drift while an independent backend slice was being
implemented. Keep that full audit failed; do not refresh another chat's proofs
or call an overlapping-input check full canonical reuse. The
[adapter record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-tile-adapter--23-october-2026)
retains immutable prerequisite copies, exact unchanged backend inputs and a
separate current proof. Reuse only the unchanged, assertion-mapped regression
scope, with its actual command/artifact hashes; leave original gates open.

**OG04 prerequisite-audit recurrence, 23 October 2026:** the first CLI regression
resolved its output under macOS `/private/var` but retained an unresolved `/var`
temporary root when composing the display reference. The JSON was written, then
the relative-path operation failed. Resolve the root and output before both
containment and relative-path composition. The [first source/failure and focused
six-test retry](../../evidence/P03/prerequisite-audit-development/20261023T084316.651890Z/README.md)
are retained. This affects report composition, not product acceptance or the
existing canonical hashing verifier.

**Observed, 22 October 2026:** recorder preflights caught an omitted Makefile input
and an old manifest that used a mutable bootstrap source file as a historical
artifact. **Prevention:** include build targets, schemas and helpers in the actual
input closure. Snapshot historical artifacts and retain their original hashes;
do not replace old hashes with current bytes. For an intentional change, preserve
the prior proof and record the exact diff, validation and scope of its continuation.

**Evidence and coverage:** [OG18's recorder observations](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design)
and [the continuation receipt](../../evidence/P12/catalogue-acceptance/20261022T035958.985933Z/receipt.json).
[Evidence validation](../../tools/phase0_contracts.py) catches declared hash drift;
it cannot discover every omitted dependency. Review the closure before recording.

**OG25 follow-up, 22 October 2026:** an orchestration command supplied a
non-existent report timestamp instead of resolving the actual produced path.
No child validation ran. Resolve evidence paths from actual output/filesystem
state, and make missing/invalid paths produce a retained failed report.
[The setup failure and exact prior driver](../../evidence/P12/compatibility-validation/20261022T043805.660820Z/report.json)
remain preserved; later driver attempts use the observed path.


**OG25 closeout recurrence:** recorder preflight caught additive scenario input
bookkeeping and two parent-relative historical artifact names. Accept only an
exact absent-to-present input hash matching the existing canonical manifest;
keep every other original scenario field and active resource exact. Resolve
and bound artifact paths before composing canonical project-relative paths.
[The first preflight](../../evidence/P12/compatibility-record-preflight/20261022T111443.663149Z/report.json),
[path preflight](../../evidence/P12/compatibility-record-preflight/20261022T120245.301338Z/report.json)
and [passing composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json)
are separate. These are evidence-tooling corrections; repeat integrity checks,
not unchanged product tests.

**OG07 harness follow-up, 22 October 2026:** the expanded native release inventory
passed, but its copied runner still supplied the catalogue capture environment
name. The required native manifest file was absent, so schema checking failed.
Verify every renamed adapter's capture configuration and actual output path before
composing evidence. [The retained attempt](../../evidence/P13/releases-native/20261022T132635.454330Z/report.json)
keeps the 16 application passes separate from the missing schema/restart proof.

**OG07 pool harness recurrence, 22 October 2026:** a copied runner put a regular
expression in a shell command and an independently registered test ran before its
seed. Invoke tools with structured arguments and make fixture dependencies
explicit in the owning inventory. [The retained failures and corrections](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#observed-harness-failures-and-corrections)
keep setup failures distinct from application/restart proof.

**OG07 concurrent-preflight observation, 22 October 2026:** a read-only hash audit
ran while lifecycle/CI builds were active and encountered a missing pinned
`maplibre-gl.mjs`; the same path existed on the next inspection. Inspect exact
closure hashes after dependency installation/build activity settles, rather than
interpreting a transient missing file as permanent product drift. The
[diagnostic receipt](../../evidence/P13/rebinding-preflight/20261022T162726.571846Z/report.json)
records the failed audit and the subsequent presence check. The exact removal
owner is unconfirmed. Current post-build composition must still verify every
hash; no artifact or acceptance check is waived.

**Maps review schema recurrence, 23 October 2026:** a new integrity auditor
required the work-package `input_sha256` mirror on legacy scenario records, whose
schema instead stores evidence path/run ID. The [first audit](../../evidence/planning/maps-core-review/20261023T011340.800422Z/audit/report.json)
verified every declared canonical digest but falsely rejected 20 missing optional
mirrors. Inspect each record shape and reuse its schema rules before generalizing
an evidence adapter. The correction keeps mandatory canonical digest checks,
requires work-package mirrors and validates scenario mirrors when present;
`test_legacy_scenario_proof_does_not_require_optional_mirror` covers both allowed
legacy records and actual mismatches. Failed and corrected full audits remain
separate; no product acceptance changes.

**OG20 resource-snapshot recurrence, 23 October 2026:** all 30 root road-selector
assertions passed, but the wrapper's unchanged all-container preservation check
failed while a concurrent required lifecycle run removed its own six fixtures.
The [failed browser report](../../evidence/P10/road-selection-browser/20261023T033627.029692Z/report.json)
and [exact six-ID owner reconciliation](../../evidence/P10/road-selection-development/20261023-resource-concurrency/report.json)
remain distinct. Each missing ID matches the lifecycle's owner-checked reset;
active and independent resources remain. Do not weaken the preservation check
or relabel this report passed. Run global before/after resource assertions after
other fixture runners settle, with a separate fresh serial matrix. Local
application/test independence does not imply global inventory independence.

**OG20 resume-map review, 23 October 2026:** before resuming an absent-image
setup, source review found that appending a second `--resume` would replace the
fresh-native/partial-browser reuse map. The [exact former source and correction](../../evidence/P10/road-selection-development/resume-composition/report.json)
are retained. Merge child report maps, then pass one resume argument to each
runner; require each reused child's current inputs/artifacts. This was corrected
before any redundant lifecycle/CI run, not an observed repeated product test.

**OG21 transitive-closure recurrence, 23 October 2026:** static native input lists
omitted packages introduced by integration-test imports. Even unchanged declared
hashes could then permit stale compilation reuse. Discover each actual project
closure with the pinned Go tool and integration tags; retain explicit fixture/
schema/migration/tool/binary hashes too. [The owning audit](../../evidence/P10/saved-edit-development/20261023T124900Z/closure-audit.json)
compares additional routing bytes with the immutable baseline. A historical run
can only gain a provenance supplement when those extra pre-execution bytes are
independently proven unchanged; otherwise rerun it. Expanded native declarations
are under verification; this does not grant missing product/scenario acceptance.

**OG19 cleanup report-shape recurrence, 24 October 2026:** an apply command
passed the cleanup-run receipt to `--approved-report`, whose inspected contract
requires `root` plus `items[].relative_path`. It failed before mutation with a
[retained format error](../../evidence/maintenance/cleanup-runs/20261024T060149.424145Z/report.json).
Read the argument's owning schema before treating a report as a proposal. The
[corrected exact-path proposal](../../evidence/P10/road-list-cleanup/20261024T060041.540318Z/approved-paths.json)
retains the source audit hash; normal idle/reference/mount/allowlist checks remain.
The [passing apply](../../evidence/maintenance/cleanup-runs/20261024T060534.124717Z/report.json)
removes only the two audited disposable caches. No Docker resource is removed.
The rendered-pagination continuation repeated that receipt/proposal mistake:
[failed pre-mutation attempt](../../evidence/maintenance/cleanup-runs/20261024T113514.635329Z/report.json).
The subsequent [fresh verified allowlist apply](../../evidence/maintenance/cleanup-runs/20261024T113654.234226Z/report.json)
removes only Go/npm caches after idle/reference/mount checks; no Docker resource
is removed. Read this existing report-shape entry before any approved-report use.
The routing-template continuation repeated it once more in the
[pre-mutation failure](../../evidence/maintenance/cleanup-runs/20261024T144153.100509Z/report.json).
The cleanup guide's example still pointed at an audit receipt, contradicting the
actual argument contract. The guide now shows the required proposal shape and
source-audit provenance. The corrected proposal is retained with the template
baseline; all normal idle/reference/mount/allowlist checks remain mandatory.

**OG06 development source-capture recurrence, 25 October 2026 (CP-006):**
early ad hoc compile/test invocations kept outputs but omitted pre-run source
manifests. Retain that [diagnostic limitation](../../evidence/P04/pbf-projection-development/development-receipt.json);
never invent input hashes or count those attempts as acceptance. Use the existing
owning native runner for complete input/command/artifact manifests. All three
later native source closures are preserved in inert snapshots, accepting recovered
bytes only when they match each report's original SHA-256; the [receipt](../../evidence/P04/pbf-projection-development/source-versions/receipt.json)
checks 40 inputs per report. Preserve source snapshots before subsequent edits.

**OG06 checksum-collector recurrence, 25 October 2026 (CP-006):** the first
projection recording [preflight](../../evidence/P04/pbf-projection-recording/20261025T121046.786849Z/report.json)
correctly refused an absolute collector-source input key before canonical writes.
Use project-relative input-hash keys; absolute CLI arguments remain command
history. Emit a new corrected receipt and retain old bytes/source snapshots.
The owner record distinguishes the failed collector control from a passed
exact-current recorder refusal control; no runtime outcome is promoted.

### 13 November 2026 — CP-006 acceptance evidence recurrence

PR #10's finish audit passed in the submitting checkout using ignored files
and failed from the committed tree. Several reported observations also exceeded
what the runner asserted. Check the submitted revision from a clean tree with
its deliverable evidence, and compare each observation to the original
procedure and actual runner. Preserve both the local and clean-tree outcomes.
See [the PR #10 review](../../execution/maps-priority/pr-10-review/DECISIONS.md).

PR #11's submitted receipts were present and passed the structural audit. One
report still recorded rejection of a delayed overlay response without holding
or delivering a response. Bind each reported outcome to an executed assertion
and the original fixture. For dependency probes, a rejected identity request
or a release identifier is insufficient to prove availability. See
[the PR #11 review](../../execution/maps-priority/pr-11-review/DECISIONS.md).

PR #14's submitted receipts depended on ignored preview archives and counted
browser, cache and private-actor observations that the runners did not perform.
Audit from the committed tree and bind each pass to the actual observer. Use
owned services for fault injection and exercise the normal release publication
contract in fixture setup. The [review](../../execution/maps-priority/pr-14-review/DECISIONS.md)
records the first failures and the corrected verification.

In PR #16 all nine manifests passed the structural check, including receipts
whose browser observers skipped actual rendering. A page title or a fresh
browser's HTTP denial cannot establish renderer output or stale private-layer
clearing. Observe actual renderer features and preserve each browser identity
and its state across the transition. See the [PR #16 review](../../execution/maps-priority/pr-16-review/DECISIONS.md).

## CP-007: Refresh tracking and coverage in order

**Partial execution identity recurrence, 1 November2026:** the final current-state check found that existing P15-W01 had statusin_progress but omitted id. Preserve `evidence/acceptance/non-java-browser/20261101T094107.391428Z/current-integrity/report.json` and `tracking-correction.json`. Add only the stable task id, keep status/scope/evidence unchanged, and rerun affected metadata/new-receipt integrity. Partial records need the same identity fields as completed records; a missing id is not a failed application test or permission to rerun unchanged native/browser suites.

**Scoped security-unit status recurrence, 1 November 2026:** the five-procedure checkpoint recorder correctly checked P15-T006/XC-T011, but OG29 still had planned unit state. `evidence/acceptance/maps-next-nine/20261101T073038.306428Z/final-checks/plan.stdout` retains the structural refusal. Set unit/work-package execution to in_progress for actual scoped work, keep final security/Java/deployment acceptance open, rebuild coverage and rerun the affected plan/final checks. Never clear genuine procedure passes to make a planned-state guard green.

**Nine-procedure closeout, 1 November 2026:** emptying each completed target's required `remaining_work` description caused the delivery contract guard to refuse final tracking, although all nine canonical receipts passed. Keep a nonempty explicit completion/scope description in the input contract; the finish report derives an empty remaining-work list from verified receipts. Preserve `evidence/acceptance/maps-nine/20261101T062328.772647Z/final-checks-1/acceptance-finish.stdout`; restore the required field and rerun affected coverage/plan/delivery checks. Do not weaken the guard or rerun unchanged native/browser suites.

**E2E type annotations, 1 November 2026:** even erased TypeScript annotations change the coverage report source digests. Preserve the first stale-source-hash plan refusal, rebuild the existing coverage projection, then retry plan validation; no assertion/count changed. Evidence: `evidence/P14/accounting-typecheck/20261101T045122.139774Z/plan.stdout` and `evidence/P14/accounting-typecheck/20261101T045122.139774Z/plan-retry.stdout`.

**Final bookkeeping recurrence, OG07, 30 October 2026:** adding final integrity references/timestamps to STATE after coverage generation made the plan source-hash guard correctly stale. Preserve `evidence/P13/schema-downgrade/20261030T020808.175839Z/metadata-order-first-failure.json`. Finish all state/checklist bookkeeping before regenerating coverage and validating the plan. Pure derived-index repair does not require rerunning unchanged native/browser or full artifact-hash gates.

**29 October 2026 owner-reference recurrence:** a postal component progress note named an unrelated scenario ID in two owner-only validation files. The final75-check plan correctly rejected both references. Keep cross-project counts in shared progress/ledger records, and use descriptive links in an unrelated owner’s validation; an ID mention is interpreted as participation. Preserve `evidence/acceptance/maps93/inspector-gap-20261029T120527.231480Z/final-checks/first-failed-report.json.snapshot` and both exact prior validation snapshots. Regenerate coverage before the selective plan retry; no product or original procedure changes are needed.


**Scoped-review status recurrence,28October2026:** final75-check plan validation found OG16/OG28 still planned although P12-T008 unavailable imagery and P14-T001 benchmark-contract procedures had verified receipts. Move only unit review status to in_progress, explicitly retain unstarted terrain/performance work-package states and source/operator gates, and preserve the one old policy-source edge with exact bytes. `evidence/acceptance/session/20261027T093122.960964Z/metadata-reconciliation/report.json` records the reverse-dependency audit and unchanged409 other canonical manifests. Run cheap coverage/plan preflight before a long proof walk; a unit review status is not a coding-completion count. First failed plan report is retained under closeout-attempts/20261027T195738Z.

**Public-composition documentation recurrence, 26 October 2026:** all 150 canonical closures and execution/contracts/doctor passed, but the plan guard refused an extra source-research Markdown file in OG02's reserved unit root. Retain `evidence/P13/public-composition-final/20261026T005056.681405Z/report.json`. Move the note into the existing HumanResponsibility folder, update literal references and preserve the exact old document/manifest bytes before metadata-only repair. The guard is unchanged; runtime/browser/pilot results are reused at their unchanged scope.

**OG19 assertion-integration recurrence, 24 October 2026:** explicit test-source
continuations updated execution input hashes without changing scenario statuses.
The [retained plan check](../../evidence/P10/small-agent-integration/20261024T133934.581771Z/plan-final.stdout)
correctly refused the stale coverage report. Rebuild scenario coverage after the
last execution-state write, then validate the plan. Status/count equality does not
make the derived source digest current. Final results belong to that integration
receipt; no application test rerun is implied by this index refresh.

**OG07 unit-record layout recurrence, 23 October 2026:** the
[first tile-adapter documentation check](../../evidence/P13/tile-adapter-closeout/20261023T112443.460542Z/report.json)
rejected an extra unit-root Markdown record. The owner root has an explicit
file allowlist. Fold additive execution notes into its existing implementation
record and retain the failed record snapshot; do not widen the validator merely
to admit a new filename. Inspect the current plan validator before placing new
unit documentation, then rerun the affected documentation gate.

**Observed, 22 October 2026:** final validation caught missing OG18 responsibility
checklist/resources references. The targeted repair then changed the implementation
record before regenerating scenario coverage, causing a second plan failure.
**Prevention:** verify that declared responsibility paths exist; finish document
edits, rebuild scenario coverage, then run plan and execution validation. Do not
change hashed inputs during a check or relabel a failed attempt as passed.

**Evidence and coverage:** [OG18's metadata repair](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design),
[the retained repair failure](../../evidence/P12/catalogue-tracking-repair/20261022T040721.717632Z/report.json)
and [the passing final checks](../../evidence/P12/catalogue-final-checks/20261022T040853.492139Z/report.json).
[Plan validation](../../phased-plan/tools/validate_plan.py) and
[execution validation](../../tools/validate_execution.py) cover their declared
metadata and evidence consistency rules.

**Maps review recurrence, 23 October 2026:** OG07's P13-W05 implementation record
and canonical proof were verified, but its validation summary still said “Not
run.” Earlier owner next-action prose also named domain work already implemented
by later slices. Before selecting work, reconcile the latest source/proof with
both summary tables and historical notes. Correct only the current supporting
summary; preserve full original scenario procedures and outcomes. The
[46-package review](../implementation-plan/14-MAPS-COMPLETION-REVIEW.md) and
[retained baseline](../../evidence/planning/maps-core-review/20261023T011340.800422Z/before/phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/validation.md.snapshot)
record the stale row and its scoped correction. Plan/execution/evidence checks
verify bookkeeping integrity; they do not execute the missing product gates.

**Maps review link-order recurrence, 23 October 2026:** planning validation
ran while the complete proof audit was still generating its linked Markdown
report. The JSON running report existed, but the Markdown target did not, so
`local_markdown_links_resolve` correctly failed. Wait for every linked artifact
before dependent validation. The [failed plan output](../../evidence/planning/maps-core-review/20261023T011340.800422Z/validation/plan.stdout)
remains immutable; after the audit report exists, rerun derived coverage/plan and
record a separate final composition. Passing contract/execution/product evidence
needs no repetition for this link-order correction. The
[final receipt](../../evidence/planning/maps-core-review/20261023T011340.800422Z/validation-final/report.json)
binds exact review-reference/document diffs to the complete audit; it does not
promote any product acceptance.

**Execution JSON size recurrence, OG04, 26 October 2026:** reserializing
the full large execution state expanded unchanged nested formatting beyond the
10 MB source guard. Changing Unicode encoding alone was insufficient. Preserve
unchanged top-level source bytes, patch only the intended small metadata values,
check parsed-value equality and concurrent-write identity, and rerun the unchanged
repository guard. Keep concurrent supporting records and all original work/scenario
values. Receipt: `evidence/P03/dashboard-checklist-reconciliation/20261026T162502.008814Z/source-size-first-failure.json`; the corrected guard passes.

2 November receipt-only planning recurrence: correcting OG17's stale DEM
presence checklist changed the coverage input hashes. The first plan check
failed until coverage was rebuilt. Refresh coverage **after the last owning
responsibility/checklist change**, then validate; the first failure and corrected
checks are retained in `evidence/planning/next-nine-source/20261102T112700.692927Z/`.

## CP-008: Measure tooling within its real deadline

**Measurement-threshold provenance, OG07, 3 November 2026:** the250msgenerator dispatch guard was an agent-selected default; no formula/calibration or direct user selection established that exact number. Record its origin and distinguish invalid offered-load measurement from an observed product failure. At205RPS it spans51.25arrivalintervals. Do not imply it is a response-time SLO or independently justified solely because it was frozen. Preserve failed runs; assess changes prospectively without retroactively converting failures. Current guard remains unchanged. `evidence/acceptance/p13-timing-diagnosis/20261103T072921.385101Z/` retains the controls.


**Final-stall observation, OG07,2November2026:** the controlled350ms recorder stall correctly failed the250ms scheduling gate, but its immediate histogram snapshot had not yet sampled that stall. Preserve `correlated-diagnostics-node.stdout` and first source snapshots in the rated-build-isolation checkpoint. Drain the histogram for20ms after measured traffic, excluding that drain from workload duration/latency. This exposed the existing single final timer occasionally ending below its declared1second window; preserve `correlated-diagnostics-node-retry.stdout` and use the monotonic clock until the full duration elapses. Do not weaken duration or latency assertions. All8Linuxgenerator checks pass in `correlated-diagnostics-node-monotonic-retry.stdout`; the two first failures remain distinct.

**Generator deadline/resource diagnostics, OG07,2November2026:** several full attempts stopped on generator arrival lag291–323ms against the fixed250ms bound; other runs had actualHTTP429 or unmetp99. Preserve every failure separately. Post-window CPU/memory counters showed no observed generator memory exhaustion; do not label a stall host-,GC-,WAL- or memory-caused without evidence. Keep all original workload/latency/correctness assertions. Current root cause and full P13-T011 remain unresolved; test-window/host context is requested without assuming quiet conditions.


**Measurement capacity and cold pools, OG07, 2 November 2026:** a 64-request generator at205RPS imposed an unintended ~312ms maximum latency despite a2s request deadline. Freeze prior policies/failures; size only the bounded measurement buffer to512>=ceil(205*2), retain every error/unsent operation and the original p95/p99 criteria. The existing64-slot saturation case remains; a real400ms stall completes205requests under the larger measurement cap. Separately, MinConns0 leaves connection validation on the request path. Explicitly validate all four existing budgeted connections before readiness, without skipping per-connection schema fences. Full current rated acceptance remains pending; code/partial checks alone do not establish capacity. See `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/implementation-record.json`.


**Sustained fixture recurrence, OG07,1November2026:** explicit30minute/205RPS load updated inner test lifetimes but missed the owning browser ingress4096totalrequest/8mincap. Retain native first and capped failures; distinct ownedload mode gets500000request/40minlimits, ordinarybrowserlimits unchanged. Request/status/bodyhash/correlation evidence distinguishes fixture429 from routeworker429. Do not change production deadlines or hide either failure. Current proof:`evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/`.


**Recovery timing boundary review, OG30, 30 October 2026:** an initial supporting
drill timed only database start/replay/domain verification, excluding prior
staging/extraction/backup verification, and labelled acknowledgement-to-checkpoint
lag as RPO. Before acceptance, measure the full restore attempt and the separate
incident-to-data-verified window. Measure incident-to-latest-recovered
acknowledgement as local RPO, retaining request/ack brackets, lost writes and
acknowledgement lag separately. Full environment/security recovery remains open.
The exact review and corrected native measurements are retained in
`evidence/acceptance/backup-recovery/20261030T142928.537559Z/timing-and-readiness-review.json`
and `native-3/report.json`. No synthetic zero-loss or production RTO follows.

**Open-arrival timer recurrence, OG28, 30 October 2026:** a fractional Node timer delay rounded down and dispatched before the scheduled monotonic due time. The independent offered-latency versus wire-latency assertion failed in two of four initial development cases. Recheck the monotonic deadline after a ceiling-rounded wait; never advance an offered arrival or hide generator-late/unsent work. Persist raw observations before assertions. The corrected four real HTTP stall, generation-delay, timeout/failure and cancellation cases pass; first-failure limits and exact observations are retained in `evidence/acceptance/non-java-accounting/20261030T124615.273406Z/first-load-development-failure.json` and `probe-1/load/`. No rated workload is inferred.

**Operator context recurrence,29October2026:** a20ms public context was correctly expired by1.313ms when the race-suite caller inspected it; the first shared run retains `evidence/P03/ci-runs/20261029T155732.914758Z/report.json`. Compare the absolute context deadline to the measured Acquire entry/return interval plus the unchanged20ms limit. Caller scheduling delay is not a changed product deadline. Preserve the60ms native-drain-vs20ms public distinction,40s operator bound, every fault case and explicit retry. Current fixture source and final results: `evidence/P13/managed-native-host/20261029T153010.853571Z/completion-summary.json`.

**Country source sampling recurrence,29October2026:** per-object Python callbacks exceeded600seconds beforeways, after240,434,517nodes, while the task needed boundedoriginal-ID samples. Retain node-limit/240s/600sfailures at `evidence/P04/national-routing/20261029T003143.088100Z/`. Use pinned nativeIdFilters for knownboundedIDs and independently verify alloriginalwaytags/nodes/positions/sourcehashes. Current96candidateway/789node/16casepreparation completes19.546s; two newindependentXMLfilter/denialtests pass. Displaytiles may selectcandidateIDs only: do not derive expectedgeometry oractualroutingfromthem, and keep samplingbias/completeness limitations explicit. Reuse15earlier originalsearchpointcanaries at exact16inputhashes instead of another nationalparse. Current evidence `indexed-source-samples/` and `evidence/P04/national-search/20261029T010225.531074Z/reused-public-source-canaries/`.

**Regional historical audit recurrence, 26 October 2026:** the first apply
attempt repeatedly hashed shared large inputs and was interrupted before
canonical writes. Reuse the existing ObservedFiles streaming/stat cache across
preparation and the complete audit, preserving every digest and final stability
check. The passing full closure at
`evidence/P13/regional-history/20261026T083639.233817Z/report.json` covers 150
proofs and 497,695 unique files in 270.237 seconds. Record this actual runtime;
do not claim a smaller selected check or hide the interrupted audit.


**OG07 finalizer recurrence, 25 October 2026:** an additional reorganisation guard
received an assumed 120-second outer deadline and did not return a completed
inventory. The [retained timeout](../../evidence/P13/graph-review-fix-final/20261025T040445.866501Z/reorganisation.stderr)
and original finalizer source distinguish this from passing runtime and plan
checks. The guard copies the current evidence/docs trees before exercising its
fixtures; no particular slow stage or host cause was established. Preserve the
first timeout, resume independent checks, and preflight the full copy/validation
workload before selecting any future deadline or optimization. Do not call a
partial guard pass or silently extend its deadline during unrelated feature work.
Its unfinished disposable copy also retained read-only module directories. Exact
unique-run/checklist/time/parent ownership was checked before removal; the first
permission failure and selective owned-copy-only retry are in the [cleanup
receipt](../../evidence/P13/graph-review-fix-final/20261025T040445.866501Z/owned-guard-scratch-cleanup.json).
Originals, project evidence and pinned tools were preserved. This is not authority
to delete unowned temporary trees or bypass the standard cleanup audit, which
failed closed on unavailable process inspection.

**OG22 complete-corpus scanner trial, 24 October 2026:** after a 120-second CI
scanner timeout, a four-by-512 dispatch trial preserved every policy and matched
all findings across 467,099 files / 11,190,916,156 bytes with equal full corpus
hashes before/after. It measured 87.864 seconds versus the original four-by-64
83.643 seconds, so the trial and test expansion were restored byte-for-byte.
[Full individual hashes, findings, timing and restoration](../../evidence/P03/repository-hygiene/20261023T185246.522450Z-scanner-parity/restoration-receipt.json)
retain the unchanged-input comparison; old-then-new warm-cache timings are no
portable speed claim. The first sequential corpus-hashing measurement timed out
and remains failed. Do not ship an assumed optimization without measured benefit.
CI now reuses the existing owned-process supervisor so a timed-out scan terminates
its fork group and retains a failed report/output; the 120-second command and
240-second CI limits stay unchanged. Only four workers confirmed by exact
cwd/start time/process group were cleaned up; unrelated processes were preserved.
Fresh full lifecycle/CI/packaging remain mandatory. The current full retry passes
all eight lifecycle, 178 race CI and five packaging cases; see [scoped report](../../evidence/P10/saved-selection-regressions/20261023T190252.285056Z/report.json). Scanner dispatch and the 120/240-second gates remain unchanged.


**OG22 lifecycle-wrapper recurrence, 23 October 2026:** the
[retained seven-case/partial-CI run](../../evidence/P03/lifecycle-commands/20261023T180646.233144Z/report.json)
was stopped by the test wrapper at 210 seconds, shorter than the CLI's existing
240-second CI allowance. Share that unchanged inner allowance as a constant;
derive the outer supervisor's 270 seconds with bounded cleanup/evidence time.
Keep the inner CI/individual command/scanner deadlines and all eight native
assertions unchanged. Partial 178-method/54-HTTP output is not completed CI proof;
require fresh full lifecycle/CI and packaging. The owning OG04/OG22 records retain
the current result and scope. No timing-policy or production acceptance follows.


**OG22 workflow-total observation, 23 October 2026:** the scoped subpath saved-
path workflow reached its unchanged 35-second total deadline during the final
public-link map readiness check. Its initial map readiness took 13.14 seconds;
the final check completed in 6.59 seconds around teardown, both within their
individual 25-second map bounds. The [retained failed run](../../evidence/P12/workflow-browser/20261023T173927.707151Z/report.json)
and [trace timing diagnostic](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/workflow-timeout-diagnostic.json)
retain prior path/note/style/reload/privacy assertions and the screenshot. No
isolated application deadline failure or cause is established. Keep both
budgets/assertions and first failure; require an unchanged focused retry and a
separate complete current subpath gate before acceptance. A second full attempt
again hit the total cap; the focused case passed unchanged. Owner/source review
found this multi-navigation case inherited the primitive-suite 35-second default,
while the owner procedures contain no 35-second whole-journey SLO. The
[bounded test-budget review](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/workflow-budget-review.json)
retains a 60-second case-only experiment with byte-proven identical assertions.
That experiment then encountered an independent six-second request deadline;
the [restoration receipt](../../evidence/P10/road-selection-baseline/20261023T170411.179492Z/workflow-budget-restoration.json)
reverts it exactly. The final case cap stays 35 seconds; map/action/navigation/
request limits remain unchanged. A broader host sample observed concurrent
unrelated Java tests using substantial CPU; no root cause is proved. Resume the
required current subpath gate after capacity settles, preserving all attempts.
The process audit found no leftovers from this task; older unrelated browser
processes were preserved. OG22/OG24 own current results.


**Observed, 22 October 2026:** the complete repository guard repeatedly exceeded
CI's fixed 120-second deadline over roughly 290,000 candidates, even though a
standalone scan passed. **Prevention:** measure the complete workload in its actual
execution context. Optimize redundant work or use bounded concurrency while
preserving the candidate set, signatures, limits and finding order. A passing
standalone measurement does not prove nested CI reliability or a speedup.

**Evidence and coverage:** [OG18's timeout and optimization record](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design).
[Guard tests](../../tests/foundation/test_repository_guard.py) compare policy
results and cover ordering, duplicates, chunk boundaries, symlinks and missing
paths. They do not prove a runtime budget; complete timed runs supply that evidence.

**OG19 road screenshot recurrence, 24 October 2026:** the first complete
[road-authoring matrix](../../evidence/P10/road-selection-matrix/20261024T003839.773395Z/report.json)
stopped before authoring when a second canvas element capture waited six seconds
for stable layout. Earlier diagnostics include the same action failure and a
separate passing capture. Scroll the stable **Public map** region, then capture
a centered visible canvas clip up to 450 CSS pixels per side after map readiness. Preserve the same
orange-pixel predicate, minimum visible dimensions, CSS-pixel scale, disabled
animations, action/test deadlines and retained first traces. No renderer state
is injected and no colour assertion is relaxed. Current affected verification
belongs to OG19.

**OG25 screenshot recurrence, 22 October 2026:** the Android-emulated
compatibility inventory passed ten tests, then a tall full-page routine audit
capture exceeded its existing six-second screenshot budget after the final
case's assertions. Keep diagnostic/failure evidence; use bounded viewport
captures for routine review instead of repeatedly rasterizing an entire tall,
high-DPR page. [The timeout and capture-only diff](../../evidence/P12/compatibility-capture-adjustment/20261022T050027.744566Z/report.json)
are retained. Assertions and failure traces/screenshots/video are unchanged;
current matrix verification is still required.

**OG25 raster follow-up:** a new element capture later exceeded the same
six-second action budget while waiting for stable high-DPR layout. The retained
[capture-only diff and failed run](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
switch raster/review captures to CSS-pixel scale with animations disabled. This
reduces capture work without changing renderer/backing-store DPR assertions,
visible-geometry predicates or test deadlines. Current verification remains required.

**OG25 action-timeout observation:** a later unchanged search inventory passed
29 cases, then an Android button click waited six seconds for stable layout
before sending a search request. No pageerror occurred. High host load and
memory compression were observed, but do not establish the cause. A read-only
path inventory found no leftover repository/pinned-browser executable; no
unrelated process was stopped. [The trace pointer and aggregate observations](../../evidence/P12/compatibility-host-pressure/20261022T101353.902502Z/report.json)
remain retained. Diagnose and selectively rerun the unchanged failed action
before restarting its incomplete full gate; do not weaken action/semantic
assertions or infer a product failure from host pressure alone.

**CP-008 OG07 recurrence, 22 October 2026:** at 339,718 candidates the four-thread
scan exceeded nested CI's unchanged 120-second deadline; a complete unchanged
run took 138.903 seconds. The guard retains its exact serial policy and ordered
four-by-64 batching, using four POSIX worker processes to permit independent filesystem/scanner
work, with a threaded fallback elsewhere. [The retained failure, diagnostic,
source diffs and parity checks](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#required-ci-scan-budget-recurrence)
remain separate from current nested lifecycle/CI runtime proof. A diagnostic pass
outside the fixed CI budget is never promoted to CI acceptance. The [current
nested CI](../../evidence/P03/ci-runs/20261022T154907.292141Z/report.json) subsequently
passes its complete 340,332-candidate scan within that unchanged command budget,
with independent parity tests and fresh lifecycle/packaging verification. This
is current local engineering evidence, not a permanent runtime guarantee.

## CP-009: Distinguish environment failures from product results

**Generator/capacity recurrence, OG07,1November2026:** the Pythonthreadload generator accumulated77,262records, paused417.7ms and dispatchedcatchupburst/31HTTP429s. Retainallresponses and do not call this valid205RPScapacity evidence; GC/scheduling/memorycontributors are unproven. Use boundedasyncNodegenerator/64pending/streamedrawrows/numericlatencies and classifylate/capacityoffers asunsent with no inventedresponsetimes. Sixexisting+mixedtraffic tests pass; fullprescribedrun remainsseparate. Exactproof:`evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/generator-lag-diagnosis.json`.


**Freshness browser recurrence, 1 November 2026:** restricted Chromium launch
stopped before the rendered journey. Preserve `freshness-2` in the nine-procedure
batch, then use the existing normal macOS host launch path. `freshness-3` passes
one exact rendered dashboard case against real retained worker success/failure
checkpoints. Do not relabel the restricted launch as a product failure or bypass
browser isolation. A non-owning test-source inventory change was separately
refused; reuse requires exact prior bytes and a newly compiled native binary
byte-identical to the one actually executed.


**Native storage observation, 28 October 2026:** first configured-file inventory
run `evidence/P13/releases-native/20261028T041942.994539Z/report.json` failed its
capacity-refusal oracle because Docker's shared filesystem reported about 3 TB
available, above the fixed 1 TiB reserve, while macOS reported about 11 GiB.
Freeze independent observed capacity and use a strictly larger conservative
reserve for the negative boundary. Label filesystem availability separately from
effective host/container-quota admission; neither value establishes the other.
Retain the first failure and do not lower a capacity requirement to force a pass.


**Coverage-audit recurrence, OG32, 27 October 2026:** assuming the browser's
TypeScript module location caused an AST setup failure. Locate the actual pinned
runtime (tools/api-types here), retain the failed setup and do not call a fallback
regex range an exact test-body parse. The successful index uses Go, Python and
TypeScript ASTs. Evidence: `evidence/planning/core-acceptance-audit/20261027T015237.210493Z/source-index-first-failure.json`.


**Planning-tool recurrence, OG05, 27 October 2026:** a diagram dependency install
omitted the explicit cache and npm refused the existing global cache with EPERM.
Use an owned explicit cache from the first install; keep the initial setup failure
and the isolated retry distinct. Do not change global permissions. Receipt:
`evidence/planning/java-identity-gateway-reuse/20261027T010833.659247Z/tooling-attempts.json`; the OG05 implementation record owns the commands
and final verification.


**CP-009 public-postal browser recurrence, 26 October 2026:** the first expanded native startup run reaches the normal process but Chromium launch aborts with EPERM before journey execution. Preserve `evidence/P13/release-composition-runs/20261025T184310.681772Z/report.json`; the authorized isolated browser run outside the macOS sandbox passes separately. Do not change browser/assertion/time budgets to conceal launch restrictions.

**OG06 combined shared-gate recurrence, 25 October 2026:** first current CI
`evidence/P03/ci-runs/20261025T180440.427398Z/report.json` fails an unchanged
routing healthy-request assertion with GRAPH_UNAVAILABLE under its 100-ms test
deadline. The unchanged focused race passes; the complete unchanged GOMAXPROCS=4
shared retry passes at `evidence/P13/pool-regressions/20261025T180756.302171Z/report.json`.
The cause remains unconfirmed. Preserve the first failure and separate selective
proof from the required complete pass; do not increase deadlines or change an
assertion to remove the failure.

**OG06 PostgreSQL filesystem recurrence, 25 October 2026:** retained search
run `evidence/P04/search-job-runs/20261025T174545.959536Z/report.json` reports
actual initdb wrong-ownership refusal on a macOS bind mount. Use a separately
owned Linux database volume, keep job output/input mounts separate, and archive
failed attempts/logs before label-checked cleanup. Native stage and actual logs
establish this cause; container exit alone did not. Earlier tile host-mutation
visibility failures stay separate and cause-unconfirmed; prebuild immutable
bad-resource fixtures instead of changing live mounted files.

**OG03 address-preview recurrence, 25 October 2026:** the command sandbox refused
process inspection while replacing this chat's static listener. The
[address continuation](../../experiments/P02/bengaluru-city/address-verification.md)
retains that setup observation separately from native/browser results. Use the
normal host-permission path, verify the exact owned server command before
stopping it, and retain the previous assets/archive for rollback. Both desktop
engines subsequently pass the actual address and city-control journey; this is
no production or user-browser-inspection acceptance.


**OG07 public-transport recurrence, 25 October 2026:** the [first Chromium
attempt](../../evidence/P13/pool-browser/20261025T004648.270938Z/report.json)
aborted at launch with SIGABRT and a kill EPERM; one journey failed to start and
the second did not run. Preserve its 76 artifact/build files. The unchanged
[root](../../evidence/P13/pool-browser/20261025T004719.115974Z/report.json) and
[subpath](../../evidence/P13/pool-browser/20261025T004742.995599Z/report.json)
commands pass both existing journeys in the permitted host context, with no
assertion, deadline, browser-flag or application-source change. The launch cause
remains unconfirmed; browser success is recorded separately from native proof.

**OG22 lifecycle-observation recurrence, 25 October 2026:** the
[first scoped attempt](../../evidence/P03/lifecycle-commands/20261025T001716.817799Z/report.json)
passed six inventories, then failed to observe the intended advisory-lock waiter
within the unchanged five-second fixture window. The canceled child spent about
3.45 seconds checking resource ownership before starting its job; SQL polling
also took up to 2.5 seconds per invocation. This is a failed fixture observation,
not evidence of a road-application failure. Preserve child/output timestamps,
separate unchanged selective retries, and do not widen fixture/cancellation or
resource budgets to manufacture acceptance. The underlying timing cause remains
unconfirmed. The [unchanged scoped retry](../../evidence/P10/road-curved-correction-verification/20261025T002029.387793Z/report.json)
passes all eight lifecycle cases and current CI/packaging; no observation,
cancellation or resource deadline changed. Current verification belongs to OG22.


**OG22 browser-launch recurrence, 25 October 2026:** the first template-transfer
regression wrapper completed its domain checks, but Chromium aborted at launch
with SIGABRT and its cleanup log reported EPERM. No browser journey ran; the
second selected test was skipped after the first launch failure. Retain the
[first browser evidence](../../evidence/P12/workflow-browser/20261024T203029.175615Z/report.json)
and failed parent separately. Reuse exact-current passing domain children, and
retry the unchanged owned fixture in a separately permitted execution context.
Do not alter flags/deadlines/assertions or infer an application failure or a
proven launch root cause. Current passing retry/remaining scope belongs to OG22.

**OG19 routing-template foundation, 24 October 2026:** the first integration
compile caught a test-local redeclaration before native execution; its corrected
compile and native/restart run pass. The first composition launch then lacked
`scripts/implementation` on its module path for the existing stage-log helper.
[Retained launch failure](../../evidence/P10/road-template-development/20261024T142329.628310Z/verifier-first-launch-failure.txt)
and development logs keep both setup failures separate from actual runtime
results. Import shared helpers from their owning directory and compile integration
sources before provisioning a native fixture. Do not label a setup/import failure
as a product failure or a zero-test pass; retain the corrected launch separately.
The first workflow regression also repeated the documented restricted-context
Chromium launch (SIGABRT/EPERM, zero executed assertions and one skipped case).
[Failure](../../evidence/P12/workflow-browser/20261024T143642.871782Z/report.json)
is retained separately from the normal reviewed host retry. Read the linked
[macOS launch guide](../testing/MACOS-BROWSER-LAUNCH.md) before dispatching any
parent that starts owned browsers; a native-only parent does not establish an
appropriate browser launch context.


**OG19 rendered-pagination recurrence, 24 October 2026:** the first selected
Chromium launch aborted with SIGABRT/EPERM before any journey executed. The
[failed browser report](../../evidence/P10/road-selection-browser/20261024T111722.419053Z/report.json)
retains zero passes, one launch failure and one skipped journey. Preserve its
wrapper/native outputs and use the normal process permission mechanism for a
separate unchanged owned-browser retry. Do not weaken browser sandbox settings,
assertions or deadlines; no product pagination result follows from this launch.

**Local native default correction, 24 October 2026:** two follow-up screenshots
showed ordinary fixtures still using AMD64 after a separate native diagnostic.
Building a candidate does not change a default. The local shared pin, Compose
platform and direct authority runners now select the exact preserved ARM64 image;
selected existing compatibility checks pass. Preserve the old image/evidence and
inspect actual launch settings. Its old Docker badge remains visible even when
unused. Image archive restoration reproduces tested bits; package rebuilding is
not claimed byte-identical. [Current OG03 record](../../phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/implementation.md#native-local-postgis-default--24-october-2026-runtime-verified)
keeps this local correction separate from historical emulation, timeout diagnosis
and production/data-migration acceptance.

**OG07/P09 recurrence, 25 October 2026:** the current shared pin was already
the preserved ARM64 PostGIS image, but four routing fixture runners still passed
`--platform linux/amd64`. The first P13 graph-adapter native attempt therefore
stopped at disposable database creation with Docker's explicit incompatible
platform error, before any native test started; its retained
[report](../../evidence/P09/profile-runs/20261025T023318.085408Z/report.json)
also records the absent-container cleanup observation. Read the current shared
pin and make every runner's requested platform agree with the exact image before
provisioning. `routingprofiles`, `routingcoverage`, `directions` and `analyses`
now select `linux/arm64`; intentional technology/AMD64 comparison runners stay
explicitly separate. Preserve this setup failure and run a fresh owned fixture;
do not count a platform correction as native or product acceptance.

**PostGIS architecture diagnosis, 24 October 2026:** Docker's AMD64 warning is
expected for the selected upstream PostGIS image on the local ARM64 engine;
P02 already recorded this as emulated compatibility, without native performance
acceptance. A [controlled native/emulated comparison](../../evidence/P02/postgis-arm64-comparison/20261024T021016.339451Z/report.json)
passes the same 15 metadata inventories/restart and exact SQL oracles on both
images. This attempt does not reproduce the earlier timeout or establish its
cause. Keycloak uses native ARM64 and has a separate startup budget/build cost.
Inspect exact image/engine architecture, preserve prior failures and compare
unchanged fixtures before inferring causality or changing default pins. Another
agent's concurrent work must remain untouched; local load alone is not diagnosis.

**OG22 section-inspection recurrence, 23 October 2026:** pinned Chromium aborted
at sandbox launch with SIGABRT/EPERM before an application journey. The
[failed browser report](../../evidence/P10/road-selection-browser/20261023T171034.662731Z/report.json)
retains zero expected executions and 29 skipped cells. A separately permitted
owned-browser run is required; do not relabel startup failure or skipped cases as
product acceptance. Native fixture failures in the same wrapper remain independent.


**OG22 persisted-inspection recurrence, 23 October 2026:** the
[first current browser attempt](../../evidence/P09/directions-browser/20261023T161151.109861Z/report.json)
aborted Chromium with SIGABRT/EPERM before reaching the application. Its native
checks and browser setup remain separate from rendered acceptance. Preserve the
failed parent/trace and use the authorized owned-fixture execution permission;
never change browser security flags or count unrun cases as passing. The current
OG22 implementation record owns the separately permitted verification result.


**OG07 cleanup observation, 23 October 2026:** an authorized dry-run cleanup
[failed closed](../../evidence/maintenance/cleanup-runs/20261023T111550.751998Z/report.json)
because this context could not run `ps`. Zero resources were removed. Missing
process visibility must not be interpreted as an idle workspace; defer cache
deletion while another implementation runner is active. This is independent of
the adapter's passing native checks, not a product test failure.

**Observed, 19 and 22 October 2026:** early probes could not establish usable Go,
Docker or memory capacity; a later browser launch failed before any cell passed.
**Prevention:** report unavailable or blocked checks explicitly. CLI presence is
not engine readiness. A launch failure is not a completed product test. Use an
authorized supported execution path, preserve the first failure and label retries
separately. Do not bypass access restrictions or infer physical-device, source,
India-coverage or production acceptance from local fixtures.

**Evidence and coverage:** [OG01's environment findings](../../phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/mistakes_and_improvements.md#observed-environment-limitation)
and [OG18's browser failure/retry record](../../phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md#evidence-and-design).
The [automation policy](../testing/AUTOMATION.md) defines reporting and retry
requirements. These are evidence interpretation rules, not an automatic guarantee
that every environment or acceptance claim is correct.

**Recurrence, 22 October 2026 (OG25):** a pinned-browser launch and a process-group
cleanup test failed with macOS EPERM; one native five-second request timed out;
a later matrix was interrupted by a necessary desktop app shutdown. Keep each
failure/cancellation and its exact scope. Reconcile labelled resources and process
state before resuming. [OG25's current observations](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/implementation.md#observed-first-attempts)
and [shutdown reconciliation](../../evidence/P12/compatibility-resume/20261022T043559.795328Z/report.json)
retain evidence. An unchanged subsequent native pass does not erase a timeout.

**1 November 2026 CP-009 recurrence, OG28:** the final focused subpath route-selection runner stopped in owned-process preflight before starting any native/browser fixture. Actual `os.killpg(..., SIGKILL)` returned EPERM after TERM/timeout handling in `evidence/P12/workflow-runs/20261101T092417.415235Z/report.json`. Keep the first failure; the same three process-ownership/timeout tests pass unchanged on a focused retry. Do not swallow signal denials, relax cleanup/ownership/deadlines or count a browser attempt that never started. Preserve the subsequent fixture as a separate retry; the transient operating-system cause remains unconfirmed.


**Later OG25 interruption:** completed compatibility (110), workflow (70) and
map (120) inventories remained on disk, but owner processes were absent and
Docker was stopped during a partial postal run. Preserve original running bytes,
mark only incomplete attempts cancelled, restart the local dependency, verify
exact fixture labels before disposal and resume completed children through hash
checks. [The reconciliation and partial artifacts](../../evidence/P12/compatibility-resume/20261022T093225.166108Z/report.json)
record the exact scope. No termination cause or incomplete postal pass is inferred.

**OG07 recurrence, 22 October 2026:** the first foundation regression was
launched in the restricted context despite the documented host-launch rule.
Chromium aborted before any check passed (SIGABRT/kill EPERM); 69 checks were
unexecuted. [The retained failed browser report](../../evidence/P03/foundation-e2e/20261022T133336.639823Z/report.json)
is separate from the permitted host retry. Follow
[the existing launch rule](../testing/MACOS-BROWSER-LAUNCH.md) before launching
owned browsers; do not repeat a known environment failure.

**OG20 host/load and dependency follow-up, 23 October 2026:** the first full
race command retained area-HTTP deadline/busy and release-pool 10 ms acquisition
failures during concurrent host workload. Both unchanged focused checks passed;
the complete current CI then passed with explicit `GOMAXPROCS=2`. No application,
assertion or deadline changed for the retry, and host pressure is an observation,
not a proved root cause. [The failed CI](../../evidence/P03/ci-runs/20261023T020757.333722Z/report.json),
[focused pass and retry control](../../evidence/P10/native-road-ci-diagnostics/20261023T021332.503774Z/report.json)
and [bounded-concurrency full CI](../../evidence/P03/ci-runs/20261023T021416.179237Z/report.json)
remain separate. A later permission setup found its pinned provider image absent
before any native case; [that setup failure](../../evidence/P05/permission-runs/20261023T021757.664004Z/report.json)
is retained, and only the configured immutable digest was restored. Inventory
images before native setup; keep dependency recovery separate from product proof.

**OG19 provider-startup recurrence, 24 October 2026:** two owned permission
setups passed ordinary race/vet checks, but the unchanged pinned Keycloak was
still initializing its database when the 75-second discovery budget expired.
[First failure](../../evidence/P05/permission-runs/20261024T011327.452663Z/report.json)
and [separate retry](../../evidence/P05/permission-runs/20261024T011549.271968Z/report.json)
retain logs and cleanup. No native permission inventory ran. Later observed Java
build load and low disk space are possible contributors, not a proven cause.
Diagnose the current host/owned fixture, continue independent gates and reuse
only recursively exact-current completed evidence; do not erase failures,
increase acceptance deadlines or relabel unrun cases as passing.

**OG20 startup-budget observation, 23 October 2026:** the first full road-selector
matrix passed 18 desktop cases, then Android emulation was still checking map
resources after the new test's default seven-second expectation. The
[retained run](../../evidence/P10/road-selection-browser/20261023T033015.093429Z/report.json)
has no page error. Existing workspace/saved-area/compatibility suites use an
explicit 25-second map-readiness budget; the new fixture now uses that same bound.
This changes a newly introduced fixture inconsistency, not application/network
request deadlines. A focused retry and separate full matrix are still required.

**OG20 WebKit workflow observation, 23 October 2026:** a shared hostile-link
navigation case passed its feature assertions but the page-error audit recorded
a session access-control event. All captured anonymous auth replies were 200;
current refresh code catches fetch failures. The [diagnostic and unchanged focused
retry](../../evidence/P10/road-selection-development/workflow-navigation/report.json)
retain exact source and both attempts. The cause remains unconfirmed. Do not
filter the page-error message or change deferred identity code based on one
browser event; diagnose, selectively retry unchanged assertions, then require a
separate full gate. A selective pass does not erase the first failed full run.

**OG20 search dependency observation, 23 October 2026:** the shared search gate
stopped before tests because its pinned Nominatim image was absent. The [original
setup failure](../../evidence/P11/ui-runs/20261023T043902.974668Z/report.json)
and [restoration receipt](../../evidence/P10/road-selection-development/20261023-wire/nominatim-restoration.json)
remain separate. The first pull specified amd64 from assumption; inspecting the
actual runner established arm64, then the corrected pull and installed metadata
matched its unchanged digest. Inspect each dependency's current runner/pin and
platform before restoring it; do not generalize the PostGIS fixture architecture
to another engine or count dependency restoration as application acceptance.

**OG20 shared teardown observation, 23 October 2026:** the area editor's repeated
style/teardown case timed out waiting for a stable visible style-switch button,
before its first resource sample. Do not infer a leak from that failure or
weaken the existing click/heap/listener/worker assertions. The
[retained first attempt, unchanged focused retry and source](../../evidence/P10/road-selection-development/area-teardown/report.json)
remain separate; the focused eight-cycle check and a separate fresh 50-case root
matrix passed unchanged. Continue remaining required gates independently;
focused success does not replace full-matrix evidence or prove a root cause.

**OG21 environment recurrence, 23 October 2026 (CP-009):** after an interruption,
Docker's Unix socket was absent, and the first native setup stopped before
execution. Starting the installed Docker Desktop through its supported CLI
required reviewed host-log access. A later browser attempt passed native save
transport but Chromium aborted at launch under the workspace sandbox. Keep the
normal browser sandbox enabled and use the reviewed isolated test-runner
invocation; do not weaken browser settings or count native passes as browser
acceptance. Both first failures remain at
[Docker setup](../../evidence/P09/directions-runs/20261023T105933.493048Z/report.json)
and [browser launch](../../evidence/P09/directions-runs/20261023T110100.169723Z/report.json).
The [focused root/subpath retry](../../evidence/P09/directions-runs/20261023T110242.923452Z/report.json)
passes eight Chromium executions plus actual restart; it precedes the final
staging-boundary refinements and retains diagnostic scope. Full current gates
remain recorded by OG21. No Docker settings or browser security flags changed.


**OG21 launch/resource-audit recurrence, 23 October 2026:** the first focused
parent passed native HTTP, then Chromium terminated before page creation with
SIGABRT and an EPERM cleanup diagnostic under the default process sandbox.
Its child also found fixtures removed by a concurrently finishing owned native
suite. [The complete failed parent](../../evidence/P09/directions-runs/20261023T124928.452830Z/report.json)
is retained as setup failure. The reviewed, sequential
[focused continuation](../../evidence/P09/directions-runs/20261023T125149.477313Z/report.json)
passes six browser cases and restart. The separate
[current full matrix](../../evidence/P09/directions-runs/20261023T125625.545474Z/report.json)
passes 100 cases. Use supported reviewed process access for owned test browsers,
and avoid overlapping resource-mutating fixture parents whose audits require a
stable unrelated-resource inventory. Do not disable browser security or weaken
a missing-resource assertion to obtain a pass.

**OG19 stale-editor launch recurrence, 24 October 2026:** the session launched
its selected browser fixture in the restricted context instead of following the
existing [macOS host-launch guide](../testing/MACOS-BROWSER-LAUNCH.md). The
[first browser report](../../evidence/P10/road-selection-browser/20261024T070055.221213Z/report.json)
retains SIGABRT/EPERM before page creation; no application assertion ran.
Read and apply the documented reviewed execution context before launch, keeping
pinned browsers, sandbox settings and timeouts. Retain this failure separately
from the permitted-host retry and never relabel it as a page crash or passing run. The
[first host retry](../../evidence/P10/road-selection-browser/20261024T070310.359233Z/report.json)
launches but times out in an existing selector click immediately after reload;
its screenshot still shows resource checking, with no page errors. Reuse the
existing bounded map-ready precondition before post-reload controls. Do not
increase timeouts or infer the underlying delay's cause from that screenshot.

**OG06 shared-CI recurrence, 25 October 2026 (CP-009):** the
[current-code first shared run](../../evidence/P13/pool-regressions/20261025T114633.851968Z/report.json)
failed the unchanged area abuse HTTP client deadline before headers. Owning
projection checks passed; observed host load was 232.95/168.26/86.88, without
proof of causation. Retain the failure and use the documented bounded Go
concurrency for an unchanged focused check and separate fresh full shared gate.
Do not increase application/test deadlines or infer a geometry failure from this
timeout. The focused check passes; the two-worker full command then times out after 180 passing methods without a failed assertion. Balance bounded package throughput (four workers in the next same-scope retry) without changing any deadline. Current retry status belongs to the OG06 implementation record.

**P10-T025 harness recurrence, 17 November 2026.** Two owned-stack runs failed
on the test itself. Each was retained and none was a product result.
- A leak oracle exempted only the phase `warm`, so the granted recipient's
  `warm_decode` tile read counted as a leak.
- An edge-log read of `--tail 2000` exceeded the 64 KiB `maxBuffer` of
  `tests/e2e/maps-live/fixtures.ts` `command()` after every product assertion had
  passed.

Prevention:
- Derive exemptions from one phase vocabulary.
- Read correlation logs immediately after the requests they verify, with a
  tail that fits the helper (XC-T001 uses 100).
- Require every request ID to be found.

See `execution/maps-priority/p10-t025/VERIFICATION.json`.

## CP-010: Keep accessible targets and DOM identities unambiguous

**Nested private recovery controls, 3 November 2026:** global scope cleanup hid
saved-area controls and their nested metadata editor. The native test waited
for a metadata access button that could not exist while its parent was hidden.
Reopen the parent access boundary after every deliberate refusal before testing
the child resource boundary. Check full locator/action traces before attributing
a missing element to concurrent network cancellation. The final native case
retains denied reopen, exact draft/PUT key and persisted revision assertions.
First failures and correction: `evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/first-failures.json`.


**OG08 rendered-evidence recurrence, 27 October2026:** `innerText` on the closed diagnostic disclosure returned empty text, causing the new north/south oracle to fail before comparing geometry. Retain `evidence/P06/assets-runs/20261027T084715.503416Z/report.json`; open Rendered evidence through its actual control before reading. Allfiveprofiles then pass at `20261027T084843.958337Z`. Do not substitute DOM content with application-state injection or drop the screen/identity oracle.

**OG13 import-disclosure recurrence, 27 October 2026:** transfer preview clicked Import area even though that native disclosure was already open, hiding the requested field. Retain `evidence/P08/saved-runs/20261027T070539.050780Z/report.json`. Inspect actual field visibility before toggling the disclosure; use normal rendered controls without force clicks/state injection. All 50 corrected saved-area cases pass at `20261027T070949.741095Z`.

**Work-atlas recurrence, 26 October 2026:** an evidence link rendered “Plan ↗”,
so the exact accessible name “Plan” correctly failed. Retain
`evidence/P03/work-dashboard/20261026T094853.018642Z`. Give decorative links an
explicit accessible name; preserve the exact locator. Chromium/Firefox and the
narrow rendered inventory pass at `evidence/P03/work-dashboard/20261026T095627.896078Z/report.json`.

**OG03 city-preview recurrence, 25 October 2026:** HTML output has an implicit
status role. A broad status locator matched both camera output and the loading
message; the [first rendered run](../../evidence/P02/bengaluru-city-preview/20261025T121315.848576Z/browser-runs/20261025T123651.842994Z/report.json)
retains the strict refusal. Target the unique loading-message element and keep
the independently labelled camera output assertion. Both desktop engines pass
the [corrected city journey](../../evidence/P02/bengaluru-city-preview/20261025T121315.848576Z/browser-runs/20261025T124120.388024Z/report.json).
This verifies the separate local preview only.


**OG22 separate-inspector recurrence, 23 October 2026:** the existing private
workflow selected the sole inspection button inside Saved routes. Adding separate
public-road and private-note panels made that ancestor-wide locator ambiguous.
The [retained workflow failure](../../evidence/P12/workflow-browser/20261023T162142.465438Z/report.json)
correctly refused both matches. Scope the existing journey to the exact
**Saved path notes** region; keep both independently labelled panels and every
privacy/reload/link assertion. Do not select the first button to conceal ambiguity.
The owning OG22 continuation retains the affected root/subpath verification.


**OG22 sibling-key recurrence, 23 October 2026:** the live inspector used the
same React sibling key as the save-selection form. Repeated alternative switches
left four save-name controls in the DOM; the unchanged exact accessible-name
assertion correctly refused the journey. Namespace keys by component as well as
selection identity. Preserve the [first rendered failure](../../evidence/P09/directions-browser/20261023T151003.557864Z/report.json)
and rerun affected alternative-switch/save and inspector journeys; do not select
the first duplicate to obtain a pass. The [current 20-execution root/subpath matrix](../../evidence/P09/directions-runs/20261023T151110.492595Z/report.json) passes with distinct component keys and unchanged exact-name assertions.


**Observed, 22 October 2026:** the first OG25 keyboard browser test matched both
“Skip to map” and “Skip to map tools” because it used a partial accessible name.
Review also found the new map region repeated the existing main element's ID.
**Prevention:** choose exact accessible names for distinct controls and inspect
existing DOM IDs before adding anchor targets. Check focus after activating a
shortcut through actual keyboard input; a locator match alone is insufficient.

**Evidence and coverage:** [the retained selector failure](../../evidence/P12/compatibility-browser/20261022T042215.963993Z/report.json)
and [OG25's correction and selective verification](../../phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/implementation.md#observed-first-attempts).
The keyboard test now uses the exact link name, a unique `map-viewport` target,
Tab/Enter and a focused-region assertion. This covers these shortcuts, not every
DOM ID or accessible name throughout the repository.

**OG25 follow-up, 22 October 2026:** forward Tab at Firefox's last page control
can leave subsequent simulated key events at the document boundary instead of
wrapping through browser chrome. Choose the standard traversal direction to the
actual target and retain the visited focus sequence on failure. Do not inject
focus and call it keyboard navigation. [Retained failure and exact prior helper](../../evidence/P12/compatibility-focus-adjustment/20261022T043928.925124Z/report.json)
remain separate from the focused verification.

**Existing-helper convention, 22 October 2026:** inspect browser-specific helpers
before creating another keyboard driver. OG25 initially missed the existing
saved-area suite's native WebKit Option/Alt+Tab convention for including links
and buttons under default macOS keyboard preferences. The driver now reuses that
key sequence with the same assertions, rather than injecting focus or changing
browser preferences. [Exact prior helper and correction scope](../../evidence/P12/compatibility-focus-adjustment/20261022T044625.954507Z/report.json)
remain retained; [the existing convention](../../tests/e2e/savedareas/acceptance.spec.ts)
is the owning source.

**OG20 native-select observation, 23 October 2026:** ArrowDown, and a later
ArrowDown/Enter attempt, did not commit the reverse option in the pinned macOS
headless native dropdown. The first fixture then submitted two forward intervals,
correctly refused as discontinuous; a stronger backing-value assertion exposed
the uncommitted control before submission. [Original full attempt](../../evidence/P10/road-selection-browser/20261023T032340.511770Z/report.json)
and [focused diagnostic](../../evidence/P10/road-selection-browser/20261023T032514.150455Z/report.json)
remain separate. Use the browser driver's rendered `selectOption` operation for
portable native selection, assert its backing direction/fractions, and test
keyboard activation on actual buttons independently. Do not label a keyboard
event sent as a successful control change or a physical-device accessibility pass.

## CP-011: Initialize selection fields before allowing edits

**Observed, 22 October 2026:** an OG25 Android-emulated keyboard journey edited an
imported area's longitude while the selected ring's latitude was still empty.
A deferred effect then initialized both values after submission, overwriting the
new edit and returning “Enter longitude and latitude.” **Prevention:** keep
controls disabled until the backing selection exists and synchronize its initial
values before the form can receive user input. A deferred initialization must
not overwrite the first edit. Test immediate keyboard input through the actual
rendered controls, rather than masking the race with a fixed delay.

**Evidence and fix under verification:** [the original 33-pass matrix failure](../../evidence/P12/compatibility-browser/20261022T044908.071014Z/report.json)
and [exact source before/diff](../../evidence/P12/compatibility-coordinate-initialization/20261022T045517.985802Z/report.json).
AreaStudio now disables vertex controls without a selected ring and initializes
coordinate text in its layout effect. The unchanged failed Android journey and
remaining current matrix/regressions must pass before this fix is accepted.
This finding does not establish a repository-wide form audit.


**Current bounded verification, 22 October 2026:** the
[full compatibility matrix](../../evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json)
and [all 16 affected gates](../../evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json)
pass in the [920-cell composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
Earlier failures remain retained. This establishes the stated fixture/client
correction, not a repository-wide audit, physical-device or full product acceptance.

## CP-012: Reconcile deferred map overlays after style readiness

**Road layer recurrence, 4 November 2026:** a loaded-road feature reinstalled after a request could sit above the selected orange extent, hiding otherwise valid geometry. Retain the native pixel failure `evidence/P10/road-runs/20261103T194113.377481Z/report.json`. Insert the blue loaded-road layer below the selection layer and verify actual orange pixels before and after style reconstruction; source feature counts alone do not prove visible selection. Current proof belongs to the five-hour run record.

**Private reference/payload recurrence,28October2026:** reload document inactivity cleared the opaque saved-area reference as well as sensitive payload, so no restore GET occurred despite all current session responses being authenticated. Preserve first workflow failures `evidence/P12/workflow-browser/20261028T072206.605175Z/report.json`. Clear all private payload/drafts immediately, preserve only opaque reference on inactivity, and forget it on unavailable/changed authority, offline or signout; restoration must reauthorize through current API/generation guards. Current100workflow+20overlay cells pass, including explicit unauthenticated clear; `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/engineering-summary.json`. Test-only fixed-principal sessions are not Java authentication.

**Independent pointer observation,27October2026:** a new WebKit drag test read the preceding ready status before the renderer emitted movement; the failed assertion saw zero delta while its retained screenshot/readout shows the actual changed centre. Wait for the expected camera delta/bearing/reset, then final readiness. Preserve the exact movement bounds and failure `evidence/P06/independent-runs/20261027T094548.908551Z/report.json`; do not infer a failed gesture from the old idle state.

**Observed, 22 October 2026:** the area draft survived import/resize in React,
but its polygon could remain invisible. The renderer update returned early while
`isStyleLoaded()` was temporarily false and never retried. Data-retention
assertions and an immediate post-style screenshot missed the absent overlay.
**Prevention:** retain the latest pending render and reconcile it when the exact
map instance becomes ready. Dispose readiness listeners with their instance,
avoid repeated updates on every idle, and preserve unfinished drawing. Verify
both underlying draft values and settled visible geometry after resize/style/
graphics recovery.

**Evidence and fix under verification:** [the independent raster failure](../../evidence/P12/compatibility-browser/20261022T051710.780833Z/report.json)
records three focused passes and an Android-emulated canvas with zero canonical
line pixels throughout the 15-second check. The screenshot was inspected.
[Exact source before/diff and diagnosis](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
retain the original bytes. The fix defers draft redraw to idle and separately
reconciles repair previews after style readiness. Current focused and full
regressions remain required; no physical-device or general renderer audit is claimed.

**Recovery follow-up:** the reconciliation-only retry passed its desktop raster
assertions but caught an asynchronous drawing-adapter error during real context
loss. Current pinned MapLibre destroys the style in its target-phase loss
handler; the adapter had a queued animation-frame write to a removed source.
Stop/unregister the adapter in the canvas capture phase before source destruction,
then restart it after restored-style readiness. Dispose that exact listener on
renderer cleanup. [The failed recovery audit and retained first fix](../../evidence/P12/compatibility-render-diagnostic/20261022T051608.315544Z/report.json)
remain separate from the next verification. Keep the no-pageerror assertion;
visible geometry alone cannot establish clean recovery.


**Current bounded verification, 22 October 2026:** the
[full compatibility matrix](../../evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json)
and [all 16 affected gates](../../evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json)
pass in the [920-cell composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
Earlier failures remain retained. This establishes the stated fixture/client
correction, not a repository-wide audit, physical-device or full product acceptance.

## CP-013: Inspect pinned dependency lifecycle before duplicating it

**Java integration design review, 4 November 2026:** naming an existing session
or gateway helper as reusable did not establish compatible composition. Source
review found the opaque cookie/bearer-filter mismatch, a global BFF lock around
AccountActive, repeated current resolution, passive polling activity and a
publisher policy stronger than the proposed text. Inspect actual call order,
state transitions and lock ownership before promising reuse. The corrected
[design and planned verification](../integration/java-identity-gateway/00-IMPLEMENTATION-PLAN.md)
retain runtime fixes as pending; this was documentation/source review, not a
new application test pass.

**Native graphics recovery recurrence, OG28, 1 November 2026:** the24cycle saved-route/editor session retained one detached map's DOM and seven listeners per actual WebGL context recovery. Both first failures remain at `evidence/P12/workflow-runs/20261101T085202.429941Z/report.json` and `evidence/P12/workflow-runs/20261101T085654.344262Z/report.json`; the latter retains a full heap snapshot and detached DOM roots. Strong heap paths identify three global RTLPluginLoaded listeners retaining destroyed styles/maps. Pinned MapLibre6.15.0 Style._remove unsubscribes this listener, while Style.destroy used by Map._contextLost omits it. Add only that unsubscribe through the tracked build plugin, guarded by the exact package version and original ESM SHA256; preserve installed package bytes. Do not invoke both complete destroy flows, weaken retained-memory bounds or treat weak observer references as the cause without heap evidence. Executable extracted-destroy and drift-refusal unit checks plus the unchanged complete native recovery journey verify the fix.

**Versioned worker URL recurrence, OG28, 30 October 2026:** the new accounting fixture read raw `req.url` as a filename, so the pinned renderer's `maplibre-gl-worker.mjs?v=6.15.0` returned 404. The existing independent fixture already parses `URL.pathname`. Reuse that URL rule while retaining the worker version query and locally bundled worker/shared bytes. First native-browser failure, screenshot, console/network trace and corrected retry are retained under `evidence/acceptance/non-java-accounting/20261030T124615.273406Z/worker-first-failure.json`. Do not diagnose this as an engine or source-data failure.

### 30 October 2026 — CP-013 terrain renderer recurrence

Pinned MapLibre map.ts2978–3062 warns against sharing one DEM source manager
between hillshade and3Dterrain. The initial joint-source rendered cases retained
style/capture timeouts; that timing alone did not establish causation. Use
separate owned source managers for the same pinned elevation bytes, restore
only after style readiness, and inspect actual loaded state. Firefox root17.336s
and Chromium subpath45.566s complete at `evidence/P06/map-runs/20261030T115105.305453Z/report.json`
and `20261030T115150.641456Z/report.json`. Both retain source withdrawal and
ordinary Streets recovery, zero page errors/unexpected origins and maxnative14.
All first failures, including high host load and animated zoom assumptions,
remain at `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/first-failures.json`.


**Connection-hook ordering review, OG07, 30 October 2026:** the initial generic
ProtectPool wrapper ran a previous AfterConnect callback before its lease/check.
The current configured host had no earlier callback, but a future callback could
run domain SQL before schema protection. Source review caught this before shared
CI/acceptance. Acquire/check first, then call the previous hook; a native hook
oracle requires its own actual pg_locks shared consumer entry before callback
SQL. Exact backend termination, a second live connection, exclusive-fence startup
refusal, cancellation and reconnect restoration pass at
`evidence/P13/upgrade-native/20261030T034040.700510Z/report.json`.


**Managed Valhalla host recurrence,29October2026:** sanitizing the foreground child environment removed the pinned image library search path. The first managed host exited before readiness; retained native failure `evidence/P13/managed-engine-host/20261029T154224.592360Z/report.json`. Independent ldd observes libprime_server.so.0 missing without the path and no missing libraries with fixed LD_LIBRARY_PATH=/usr/local/lib. Preserve the bounded fixed recipe and child-exit diagnostics; inspect pinned runtime libraries before dropping its required environment. Diagnosis: `evidence/P13/managed-native-host/20261029T153010.853571Z/native-exit-diagnosis.json`.

**Map idle recurrence,28October2026:** repeated MapLibre idle events delivered a fresh view object with identical values; object-based invalidation erased a just-created public link, observed on iOS emulation in `evidence/P06/map-runs/20261028T065145.717071Z/report.json`. Depend on actual persisted primitive values for invalidation and extend the existing repeated-create/focus journey. Corrected40root+40subpath selective cells pass at their retained original source closures; do not relabel these as a later complete current suite.

**Extension/browser fixture recurrence,28October2026:** inspect public controls before opening the area modal; an open modal correctly intercepts background clicks. Preserve `evidence/P08/editor-browser-runs/20261027T222257.527244Z`. For native disabled options, inspect both the disabled attribute and HTMLOptionElement.disabled property; the retained Playwright enabled-state mismatch is `20261027T222440.800494Z`. The final10 root/subpath cells at `20261027T222637.103663Z` and `20261027T222825.127772Z` pass without forced clicks or injected state.

**Profile/native capture recurrence,28October2026:** the existing JSON-only profile proxy relabeled a new protobuf-controlled request as JSON, producing GRAPH_UNAVAILABLE before legality assertions. Retain `evidence/P09/profile-runs/20261027T221905.209505Z/report.json`. Forward the actual media type and label binary evidence `.pbf`; reuse the existing analysis proxy contract. Final90-case/28-policy proof `20261027T222114.734830Z` passes.


**Road template cancellation recurrence, 26 October 2026:** the subpath browser
journey passed, but its unchanged native cancellation assertion immediately
observed an acquired slot and failed at
`evidence/P10/road-runs/20261026T110911.636792Z/report.json`. The pinned pgxpool
`Conn.Release` delegates cancelled/busy connections to puddle's asynchronous
`Destroy`; its destructor waits for wire cleanup before decrementing the acquired
count. Reuse the existing metadata suite's bounded one-second release oracle,
retain zero-effect rollback and successful exact-key recovery, and still require
zero acquired slots without resetting/closing the pool. Record initial/final
counts and elapsed time. This is a dependency-lifecycle timing finding, not a
reason to remove resource assertions. The complete retry passes at
`evidence/P10/road-runs/20261026T111813.257164Z/report.json`.

**Native SDK compiler recurrence, 26 October 2026:** the first offline exporter
used C++17 while the exact image's installed headers require C++20 (`std::span`
and ranges). Keep the compiler diagnostics at
`evidence/P13/durable-retention-development/20261026T101627.901772Z/sdk-build.stderr`.
Pin the actual compiler standard and package versions; retain the SDK/source/
binary/package hashes. Do not substitute different headers or infer SDK support
from a tool's version string. The C++20 build/export/native checks pass in the
subsequent `evidence/P10/native-sdk-build/` and `native-enumeration-checks/` receipts.


**Typed-control adapter recurrence, 26 October 2026:** a new copy of already
registered generated Valhalla protobuf bindings caused a namespace-registration
panic. Preserve `evidence/P13/combined-integration-runs/20261026T041451.545059Z`
and its exact inert source snapshots. Reuse `internal/nativevalhalla/enginepb`;
search the application dependency closure before copying an experiment binding.
The earlier two positional ProfileOptions literals also failed compilation after
an opaque policy field was added; preserve the 041018 first failure and use named
fields for extensible option structs. Current verification is recorded separately
in the owning combined integration result.

**Public postal restart observation, 26 October 2026:** source review found the new configured adapter using `postal.New`'s random default cursor key while its existing `WithCache` contract requires a stable private key across restarts. Derive a postal-purpose HMAC key from the existing configured private root, reuse `WithCache(nil,key)`, clear temporary key material and extend the existing startup fixture to fetch page one before actual process restart and its opaque continuation afterward. Preserve earlier passes at their original scope; current verification belongs to OG07.

**OG20 topology recurrence, 23 October 2026:** the first native breadth run
assumed car `/locate` retained one-way opposites and a source loop remained one
physical native edge. Its [retained output/topology](../../evidence/P10/native-road-runs/20261023T082125.349473Z/report.json)
shows omitted opposites and a two-edge loop. Inspect actual pinned engine output
before asserting its representation. Catalogue-only locate now requests one-way
topology; routing/path options keep strict one-way enforcement. Native checks
require genuine `NO_ROUTE` for illegal reverse traversal and verify the actual
directed cycle. Independent Go fixtures cover a single closed physical edge;
do not label them native-engine proof. The pinned [locate serializer](https://github.com/valhalla/valhalla/blob/3.9.1/src/tyr/locate_serializer.cc)
serializes correlated edges, rather than enumerating the whole graph.

**Observed, 22 October 2026:** a custom container ResizeObserver duplicated
MapLibre 6.15's existing observer. Its initial unconditional `resize()` emitted
`movestart` despite unchanged dimensions, clearing a selected public tile before
style-recreation rehydration. All 110 new compatibility cells had passed, but the
unchanged predecessor workflow exposed the regression.
**Prevention:** inspect the installed, pinned dependency's current source and
lifecycle before adding another owner. Reuse its initial-event guard, throttling
and teardown. Run predecessor restoration/state-preservation tests in addition
to new feature checks; a new suite's pass does not establish integration safety.

**Evidence and correction under verification:** [the unchanged failed workflow](../../evidence/P12/workflow-browser/20261022T060239.734404Z/report.json)
and [exact previous helper/client source and pinned implementation](../../evidence/P12/compatibility-resize-regression/20261022T060542.922219Z/report.json).
The duplicate helper is removed; both renderers explicitly use native
`trackResize:true`. Current typed/location checks pass. The same unchanged
workflow and a new current full matrix/regression composition remain required.
No physical-device or broad dependency audit is claimed.


**Current bounded verification, 22 October 2026:** the
[full compatibility matrix](../../evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json)
and [all 16 affected gates](../../evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json)
pass in the [920-cell composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
Earlier failures remain retained. This establishes the stated fixture/client
correction, not a repository-wide audit, physical-device or full product acceptance.

**OG07 standalone-client recurrence, 22 October 2026:** the first example missed
the existing public adapter's narrow Fetch `omit` type boundary and its rendered
fixture defaulted to seven seconds despite the independent client's established
20-second initialization allowance. Inspect the pinned declarations/runtime and
existing helper before creating another adapter. Raw ingress and visible-raster
assertions remain required; initialization allowance establishes no performance
acceptance. [The retained attempts and correction](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#observed-harness-failures-and-corrections)
are separate from the final full inventories.

**OG07 test-process lifetime follow-up, 22 October 2026:** a restarted legacy
consumer was registered for cleanup inside a short subtest, so it was closed
before the following overlap case. Scope resource ownership/cleanup to the full
intended use, including fixture consumers spanning subtests. The [retained
failure](../../evidence/P13/upgrade-native/20261022T171502.914153Z/report.json)
and [owning correction](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#observed-first-attempts)
remain separate from current verification. No lifetime or semantic assertion is
relaxed to accommodate a fixture cleanup error.

**OG20 Node harness observation, 23 October 2026:** a new client error class used
TypeScript parameter properties, which the pinned Node strip-only loader rejects.
The [first model invocation](../../evidence/P10/road-selection-development/20261023-wire/model-first.stderr)
is retained; explicit property declaration/assignment follows the existing client
pattern and the [three model checks](../../evidence/P10/road-selection-development/20261023-wire/model-corrected.stdout)
pass. Inspect both browser compilation and the actual pinned Node loader when
adding shared test code; type-check success alone does not prove loader support.

## CP-014: Observe current bodies independently of protocol retention

**Actual local source capture, OG15, 2 November2026:** [late browser body read](../../evidence/acceptance/local-search-source/20261102T144042.512580Z/browser-continuation/browser-root/playwright.json) failed before using the response as evidence. Reuse the workspace recorder’s bytes captured before delivery; assert the actual response status and match its exact query before parsing. Preserve the initial failure and run affected root/subpath cases; no canned data or application-state injection.


**Held-response forwarder recurrence,27October2026:** adding route.fetch for a retained public200 used the browser-associated cookie jar; raw ingress caught exactlyfive canary-cookie requests despite credential-free original browser headers. Reuse the established isolated request forwarder and immediate body/header/hash capture for held responses too. Keep the actual ingress privacy gate; failed5/5-cell parent `evidence/P13/pool-browser/20261027T095839.000325Z/report.json` is not acceptance.

**OG07 workspace recorder recurrence, 25 October 2026:** immediate DevTools body
reads lost an empty 503 body. Forward-before-delivery capture retained it, but
Playwright `route.fetch` attached its browser-context cookie jar: all eight UI
cells passed while independent raw ingress correctly rejected credential-bearing
requests. Keep the original browser-header assertions and raw ingress gate. Use
a separate empty API context for exact forwarding with the original method,
headers and body; dispose it after each isolated test. Never remove the canary
or accept a UI pass as proof of public credential omission. The retained
[body failure](../../evidence/P13/pool-browser/20261025T014800.934440Z/report.json)
and [raw-ingress failure](../../evidence/P13/pool-browser/20261025T015015.979722Z/report.json)
remain separate; current acceptance belongs to the OG07 record.


**OG19 recorder correction, 24 October 2026 (bounded verification passes):** use the
current browser fetch response clone for road JSON observation, with a 2 MiB
observer bound and exact raw UTF-8 text/byte-count/SHA-256. Hand the clone to the
host before returning the same original response, and drain late requests and
secondary editors before close. This test instrumentation buffers the clone;
it does not refetch, mutate responses or change application code. Independently
compare frame/method/URL/status inventories against protocol response events,
preserving duplicate counts and separate protocol no-store checks. Missing,
extra, failed, invalid UTF-8 or oversize copies fail acceptance; auxiliary parsed
JSON is never the precision oracle. Keep the two historical missing bodies and
the deferred, cause-unconfirmed timeout investigation unchanged. A distinct
stream/size/read/sink fault contract covers original-response identity and
completeness rejection through the existing road Node model entry point.
[Current audit](../../evidence/P10/road-selection-baseline/20261024T125406.001501Z/response-capture-audit.json)
retains 580/580 bodies across 12 selected Chromium/Firefox root/subpath executions;
raw hashes/counts, no-store and zero-error gates pass. Final current wrapper links
and retained canceled first composition are in the owning implementation record.

**OG19 unchanged Chromium rerun, 24 October 2026:** all six selected root/subpath
UI checks and native/restart pass in the [new rerun](../../evidence/P10/road-rendered-pagination-verification/20261024T122730.889432Z/report.json),
but each paging case retains one HTTP-200 metadata record body unavailable through
`Network.getResponseBody`. Keep the two missing protocol bodies visible and do
not infer navigation from the generic protocol message or substitute old bytes.
Exact rendered value/page/history assertions and no-store headers pass separately;
complete protocol body capture is not claimed. The owning record and hashed
capture audit retain this gap; tests/runtime/limits were unchanged for the rerun.

**Observed, 22 October 2026:** the native directions response after stop
reordering returned HTTP 200 and the UI reached ready, but Chromium reported
`ERR_ABORTED` and its protocol body was no longer retrievable. The recorder
started at the response event but awaited an auxiliary header query before
starting JSON retrieval. Both unchanged focused root/subpath retries passed;
the capture failure is intermittent, not an inferred routing defect.
**Prevention:** inspect the pinned recorder's actual body-read lifecycle. An
earlier API call may still wait for request completion. Observe the current
browser response stream without replacing it, and perform header/privacy
checks independently. Keep capture errors visible and require the same route,
geometry/order, native cancellation and credential assertions. Do not replay an
old body as a current response or turn a missing capture into a pass.

**Evidence and correction under verification:** [the first failed capture](../../evidence/P09/directions-browser/20261022T094839.352339Z/report.json)
and [exact pre-edit source/diff and unchanged focused passes](../../evidence/P12/compatibility-directions-capture/20261022T095037.277208Z/report.json).
Full current search/directions verification is required; an earlier body-read
start is not a guarantee that every browser capture succeeds.

**Observed recurrence:** the immediate-read version passed six cases before the
bicycle route lost its protocol body at HTTP 200/ready. Pinned Playwright still
waits for request completion before requesting protocol bytes, so calling it
earlier does not capture the stream earlier. The next recorder observes a clone
of the exact current browser fetch response and returns the original unchanged.
It neither refetches nor replays data. Protocol header/privacy and native
cancellation assertions remain required. [The recurrence and pinned source](../../evidence/P12/compatibility-directions-capture/20261022T100035.252897Z/report.json)
are retained; selective and full verification remain distinct.


**Current bounded verification, 22 October 2026:** the
[full compatibility matrix](../../evidence/P12/compatibility-matrix/20261022T080855.481787Z/report.json)
and [all 16 affected gates](../../evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json)
pass in the [920-cell composition](../../evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json).
Earlier failures remain retained. This establishes the stated fixture/client
correction, not a repository-wide audit, physical-device or full product acceptance.

## CP-015: Grant only the row-lock capability needed

**Observed, 22 October 2026:** the first OG07 native prepare failed because
`SELECT ... FOR SHARE` on the immutable artifact registry requires an UPDATE
privilege in PostgreSQL. A SELECT grant alone was insufficient. **Prevention:**
exercise actual least-privilege row locks. Where the application must lock an
operator-owned immutable row, grant UPDATE only on a constant, CHECK-constrained
guard column; retain denial tests for payload, identity and admission updates.

**Evidence:** [the initial native failure](../../evidence/P13/releases-native/20261022T132330.449190Z/report.json)
retains the exact database diagnostic and input snapshots. The [OG07 record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
records the correction and subsequent verification. This is a PostgreSQL capability
rule and does not authorize new application writes to operator admission state.

## CP-016: Compare time offsets rather than location identities

**Source-clock and publication-clock recurrence, OG15, 30 October 2026:** the new multi-publication fixture copied the one-publish helper that always emitted active revision2. A second distinct set correctly failed the pool's same-CAS check with503. Keep immutable review revisions fixed and increase the active CAS monotonically for each publication. Preserve `evidence/P13/release-composition-runs/20261030T065722.947766Z/report.json`; final actual S1/S2native+rendered proof passes at `20261030T065905.507180Z`. This changes fixture authority, not product CAS/admission rules.

**Observed, 22 October 2026:** OG07 code review found that checking
`parsed.Location() == time.UTC` could reject a valid `+00:00` timestamp depending
on the host's local timezone. Go may associate a parsed numeric offset with the
local location. **Prevention:** validate the numeric UTC offset from `Zone()`;
keep source timestamps distinct and compare actual instants for allowed skew.

**Evidence and coverage:** [OG07's record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
records the pre-acceptance correction; [descriptor tests](../../internal/releases/manifest_test.go)
accept explicit `+00:00` and reject nonzero offsets. The
[current native proof](../../evidence/P13/releases-native/20261022T133430.326609Z/report.json)
retains the corrected source, race tests, 16 native inventories, schema and restart.
This is scoped parser proof, not a general source-date quality review.

## CP-017: Keep executing operations counted during drain

**11 November 2026 — HTTP listener closure during drain.** The listener returned
while an accepted request was still in flight. Returning from the process
entry point then permits dependency teardown before the request finishes.
Wait for graceful shutdown to finish and keep serving dependencies alive
through propagation and drain. A real loopback request held across listener
closure reproduces the failure when the wait is removed.
[PR #5 procedure review](../../execution/maps-priority/pr-5-review/DECISIONS.md).


**Measured pool-release recurrence, OG28, 1 November 2026:** immediately after
context cancellation, the driver can still be releasing an acquired connection.
The first mixed-actor/pool attempt refused its final zero-acquired assertion;
retain `evidence/P10/road-runs/20261101T063738.608897Z/report.json`. Wait at most1s
for exact zero, keeping the four-connection ceiling, real50msblocked acquire,
75msSQL cancellation and unchanged product lock/statement deadlines. Current
full load/tuning/job and DB/process restart proof passes at
`evidence/P10/road-runs/20261101T064816.668712Z/report.json`.


**Managed multi-engine review,29October2026:** each pinned native child requires
about28sdrain, so serially stopping two would exceed the unchanged40shost bound
and a first refusal could skip the remaining child. Start every owned drain under
one deadline, join every result, and verify both exact reaps and shared physical
locks before cleanup. Distinct G1/G2 actual proof observes28.091sfor simultaneous
drain: `evidence/P13/managed-retained-engine-host/20261029T170741.035775Z/report.json`.

**Operator drain review,29October2026:** actual tiny Valhalla takes28.129seconds to stop, exceeding the public20second request bound. A pre-drain database check alone also cannot notify a callback when its publication connection is lost. Use a separately bounded operator lifecycle context, same-transaction liveness/checkpoints after drain and before effects, and retain local retirement fences until the durable guard finally succeeds. A database checkpoint alone does not make physical deletion atomic with lock loss; collector/physical reference fences remain required. Current work/evidence: `evidence/P13/operator-drain/20261029T145255.724040Z/`.

**Observed during OG07 review, 22 October 2026:** the first pool coordinator
could decrement a lease's in-flight count as soon as Close cancelled its context,
even if a backend callback was still executing. Retirement could then close that
backend before its callback returned. This was a code-review finding before
acceptance, not an observed production incident. **Prevention:** cancellation
signals work to stop; it does not prove work has stopped. Keep an operation guard
until the callback returns, then release the drain count. Enforce the deadline
again before projecting buffered bytes.

**Evidence and coverage:** [OG07's implementation record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
and `TestCloseWaitsForHandlerAndDeadlineCannotProject` in
[the pool tests](../../internal/releasepool/pool_test.go) retain a barrier-controlled
callback, concurrent Close and a late-write refusal. The
[current native/race run](../../evidence/P13/pool-native/20261022T153010.818513Z/report.json)
passes. This verifies local coordinator behavior; it does not prove distributed
process termination or allow callbacks to ignore their context indefinitely.

## CP-018: Review existing coverage and runtime before expanding tests

**Integration E2E input-freeze recurrence, 6 November 2026:** a controlled
browser run completed four cases while its runner metadata code was still being
edited. Its end-only hashes cannot bind the already-running Python source.
Retain `evidence/integration/java-identity/browser/20261106T015255.207557Z` as
diagnostic evidence, not final-source proof. Snapshot inputs before launching,
reject content/deletion drift at completion, and verify planned versus completed
case identities with the existing browser inventory helper. The added inventory
unit fails when the drift check is replaced with `False`, then passes after
restoration. Freeze executable inputs through the final serial root/subpath/live
cycle; documentation-only checkpoint updates do not replace those source checks.

**Imported browser-model inventory recurrence, 3 November2026:** the selected
road client suite already imported its two response-recorder tests, while a
broad CLI glob also selected that recorder file directly. The run has67passing
invocations covering65distinctnamedchecks. Retain the original output and report
the unique count honestly; omit the directly imported path in future selections
rather than repeating passing work to alter the count. Reconciliation:
`evidence/acceptance/maps-preintegration/20261103T120349.931197Z/model-count-reconciliation.json`.

**Stop unproductive diagnosis, OG07, 3 November 2026:** multiple controls and full retries isolated a generator dispatch failure but did not identify its root cause or close the original. The user rejected prolonged investigation without a confirmed issue. Before another experiment, state the hypothesis, discriminating observation, bounded cost and stop condition. Stop when the result cannot justify a concrete next change; retain unknowns and move independent ready work. A normal-pacing improvement is not a fix when full acceptance still fails. Revert an expensive experimental scheduler with no established complete benefit. See `evidence/acceptance/p13-timing-diagnosis/20261103T072921.385101Z/`.


**3November2026 — repeated audit inventories:** inlining the same canonical
raw-artifact arrays across405scenario rows produced a108,811,211byte generated
audit. Replace repeated arrays with exact receipt/JSON-pointer locators, entry
counts and inventory commitments; keep every original artifact/path check.
The corrected6,365,241byte inventory still traverses507core scenarios,37requirements
and52features; no raw/source/canonical/failure evidence is removed. This is
output normalization, not a measured runtime speedup or acceptance promotion.
Receipt: `evidence/acceptance/independent-nine/20261103T025055.538024Z/audit-compaction.json`.

**Imported test-class discovery, OG14, 3 November2026:** the first reviewed-route
test module directly imported the existing SourceIntakeTests class as a helper.
Unittest discovery collected its18methods as well as the6intended new methods;
all24passed, but the extra selection was unintended. Import the helper module
and qualify its class, keeping helper reuse without exposing another discoverable
TestCase. Corrected final selection is7distinct reviewed-route methods plus the
separately recorded5legacy QA methods. First selection and scoped native reuse:
`evidence/acceptance/postal-routing/20261103T002038.928207Z/engineering-review.json`.

**Approval-receipt schema review, OG02/OG31, 3 November2026:** the first source
review helper assumed local DEM and search decisions used the same `status`
field. The retained DEM decision uses `decision`/`verbatim_decision`; the exact
search receipt uses `status`/`exact_user_reply`. The helper failed with KeyError
before an acceptance claim. Read the actual owning decision schema, verify its
exact bounded reply and reuse it without rewriting or re-requesting approval.
First helper/report and corrected five-contract-check/actual-source review:
`evidence/acceptance/source-rights/20261102T233645.795471Z/retained-initial-findings.json`.
This technical review adds no original acceptance while the separate political
and operator decision remains missing.

**Go tag/import selection, OG15, 2 November2026:** [first selection refusal](../../evidence/acceptance/local-search-source/20261102T144042.512580Z/first-shared-selection-failure.json) used integration-only packages in default vet and propagated test-only dependencies as production changes. Compute production-import closure for each tag set, then add direct test importers without propagating those tests as production changes. [Current selection](../../evidence/acceptance/local-search-source/20261102T144042.512580Z/shared-current/affected-go-packages.json) preserves4default/5integration affected packages and27race methods.


**2 November2026 broad planning-guard recurrence, OG06:**
`check_reorganisation_guards.py` copies the entire growing evidence tree before
its mutation checks. An unnecessary incremental invocation timed out while
copying5,541,433,038logicalbytes/91,431files; no guard case executed. Retain
`evidence/P04/india-display-repair/20261102T082046.173078Z/planning-guard-timeout.json` and the exact-owned temporary-copy cleanup
receipt. Inspect entrypoints and current scope before selecting this unchanged
full mutation campaign; use the affected75-checkplan, unchanged-dependency
comparison and one execution-integrity audit for this ownership/doc change.
The copy was verified by ownership, exact input markers and its incomplete
pre-mutation layout before removal; original evidence was retained.


**2 November2026 builder placement recurrence, OG07:** the rated worker and policy
pin candidateCPU5, while its later inspection still expectedCPU3. Preserve the
test-first failure and exact prior controller at
`evidence/acceptance/non-java-nine/20261102T072249.346252Z/`. Extend the existing
controller regression to execute both actual healthy/exhausted command builders
and inspection guards against the independently pinned policy, including refusal
of serving/graph/generator/unpinned CPUs and invalid quotas. The corrected guard
and43foundationchecks pass. This latent inspection defect did not cause the
separate362.498msbaseline scheduling stall; retain that failed original and the
user's final-stage deferral, without promoting acceptance or relaxing timing.


**Repository command arguments, OG07, 2 November 2026:** `scripts/dev/ci.py --help` started its full gate sequence because the script has no argument parser. Inspect the entry point before assuming a help switch is supported. That required run was retained and passed14gates (`20261102T012825.492929Z`). A later atomic-counter failure-message change passed unit execution but failed the independent copy-lock vet gate; call Load() before formatting the counter and retain the first report. Selective current vet/atomic/tagged passes are an explicit composite, not a fresh full CI claim.


**Nine-procedure fixture/reporting recurrence, 1 November 2026:** retain the new
batch at `evidence/acceptance/maps-nine/20261101T062328.772647Z/`. The shared UI
search runner enabled current locality/reverse quality tests but its older UI
source lacked nodes801/802 and the pond701entities, correctly refusing English
same-name preconditions (`evidence/P11/ui-runs/20261101T065243.646633Z/report.json`).
Merge the existing authored quality fixture's missing entities by typed ID and
sort OSM nodes/ways/relations; retain all source oracles and require every new
native case in the runner's declared inventory. This grants no corpus admission.
The terrain all-pixel loop initially created131,072individual Playwright assertion
events, making reporting expensive; retain the cancelled attempt and exact test
bytes. Aggregate alpha/error mismatches while checking every pixel, then assert
once per tile. Preserve the subsequent exact-label failure separately; the
current two-case pass is `evidence/P06/map-runs/20261101T064611.467083Z/report.json`.
No pixel, geometry, signed-cursor, unique authority or original criterion is removed.


**Selected native inventory recurrence, OG28, 1 November 2026:** the opt-in
route/metadata profile passed its native assertions, but the unchanged schema
validator required the ordinary suite's ten-response/alternative inventory.
Preserve `evidence/P09/directions-runs/20261101T054404.637584Z/report.json` as
failed. An explicit schema selection now requires exactly two16stop successful
native calculations and all six schema mutations; the default ordinary inventory
still requires ten responses and actual alternatives. Retry only schema checking
against the exact retained native responses and current source closure, never
relabelling the parent as fully passed. The independent verifier first used Go
field names for Span instead of its JSON tags and correctly stopped before
schema/acceptance; exact helper bytes and both verifier attempts remain in
`evidence/acceptance/route-metadata/20261101T053943.288854Z/`.


**Application/contract matrix review, OG07, 30 October 2026:** the first completed
native matrix varied actual application builds while keeping protocol1 for all
clients. The original P13-T014 precondition also calls for old/new contract
versions. Preserve that supporting checkpoint without promoting acceptance;
implement the missing compiled candidate protocol2 plus explicit current-client
option2, with normal product default/admission1 unchanged. Final5supported
client/API cells,3unsupported variants, immutable pins, field/unit/null/false
oracles and actual private-domain ACL/revision checks pass at
`evidence/P13/upgrade-native/20261030T034040.700510Z/report.json`. Check every
original precondition dimension before launching the final shared/native gates;
component success alone is not complete procedure evidence.


**Inspector journey recurrence, OG09, 30 October 2026:** adding source-detail loads and another same-number selection to the original public inspector exceeded its unchanged35secondcase deadline after the unnamed and road details had passed. Preserve `evidence/P06/map-runs/20261029T225116.947108Z/report.json`. Keep the complete original canvas/POI/relation journey; give canonical unknown/type/HTTP-fault/deleted/stale assertions focused cases with the same fixture, public initial view inputs and original deadlines. Freeze the exact risk-based58cell selection and verify discovery versus executed identities; do not increase product/time limits or claim the partial run passed. Owning preflight: `evidence/P06/inspector-acceptance/20261029T223722.133080Z/preflight.json`.


**29 October 2026 runner-entrypoint recurrence:** the release native runner has no argument parser and ignored --help, executing its already planned18case gate. Inspect entrypoint/argument handling before help probes. Retain `evidence/P13/native-retention-config/20261029T123447.102595Z/native-command-selection.json`; reuse the successful exact current native run instead of repeating it solely to correct the ignored flag.


**Cross-owner preflight recurrence,29October2026:** the compact search/PIN batch named OG11 in its preflight but read its full owner records only at closeout. Source parser/state/geometry tests and gates were preserved; record the late review in OG11. Include each participating owner’s actual plan/checklist/validation read in initial preparation, alongside assertion mapping, before editing shared adapters. Evidence: `evidence/acceptance/maps93/20261029T102726.387626Z/`.

**Shared-CI/browser-runner recurrence,29October2026:** browser model tests were
automated in regional/Maps93 suites but absent from the shared13-gate CI command.
Add the existing serial model selection and its hashes as gate14. A retained
browser failure also exposed a hidden country-routing shell flag; derive and
verify the expected scope from the live runtime configuration, and extend the
existing browser-inventory method family. Extend the current journey for exact
private-origin refusal, long-route pixels and HTTP-fault recovery; do not duplicate
native fixtures or call the HTTP injection a native outage. Preflight/failures:
`evidence/P09/route-recovery-automation/20261029T093428.015249Z/`.

**Browser inventory recurrence,28October2026:** literal expected counts (old workflows7/current10, public map12/current18) drifted independently of actual tests. Freeze pinned Playwright --list identities before execution; require the same complete unique file/spec/project set exactly once passed with zero retries/errors. Separate3foundation methods prove missing/extra/duplicate/skipped/failure/retry rejection. Current120browser cells and13CI gates pass in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/engineering-summary.json`. No unique assertion is dropped to match a count.

**OG25 composition recurrence, 27 October 2026:** location-only compatibility selections passed while the flag omitted its documented workflow replay and live-store composition. The first keyboard/PIN path exposed search404 in `evidence/P12/compatibility-runs/20261027T075415.608128Z/report.json`. Make compatibility select the existing workflow fixture, retain explicit replay versus native scopes and two workflow-native checks;15 keyboard/graphics cases then pass at `20261027T075638.447683Z`. A narrow passing selection never proves all fixture routes are configured.

**Public-link browser expansion recurrence, OG24/OG25, 27 October 2026:** combining five hostile URL reloads with the existing link round-trip exceeded its unchanged 35-second journey deadline. Retain both failing public-control runs in `evidence/acceptance/session/20261027T053759.450866Z/`. Split the five distinct style/script/zoom/byte-limit faults into isolated cases using the same fixture/helpers/deadlines; keep every original round-trip assertion. Run mutable browser/native suites serially; a subsequent serial Chromium pass alone does not prove the cause of earlier readiness failures.

**Acceptance-coverage review, OG32, 27 October 2026:** source review corrected
two already implemented stale/cancel cases that were initially grouped with the
separate alternate-route gap. Map assertions and contexts individually. A nearby
lexical source anchor or matching name is a navigation aid, not proof of semantic
coverage, current execution or full acceptance. The audit explicitly preserves
missing variants and has omission/false-promotion guards. Evidence:
`evidence/planning/core-acceptance-audit/20261027T015237.210493Z/review-decisions.json` and `verification-first.json`.


**Regional capability wire regression, 26 October 2026:** the new development
capability check initially rejected the pre-existing synthetic `scope` field,
which was present in actual responses but omitted from the old TypeScript/model
fixture. The existing native startup journey correctly failed with disabled
directions at `evidence/P13/release-composition-runs/20261026T082457.022776Z`.
Preserve it. Accept both explicit supported scopes, extend the existing model
with the actual legacy wire scope, and rerun affected original/regional browser
checks. A typed fixture is not proof of the complete wire contract.


**Postal model continuation, 26 October 2026:** the combined small-job model
run exposed an extensionless `./release` value import newly reached by the
postal model suite. Existing native/browser results did not cover Node's module
resolution. Retain `evidence/planning/small-agent-64-integration/20261026T025439.802214Z/checks/models-first/report.json`.
Reuse the existing narrowly scoped Node resolver-hook pattern from discovery/
directions tests; do not change product bundler imports or omit postal assertions.
Run the corrected current combined model inventory separately from the first
failed attempt.

**OG19 rendered-pagination measurement, 24 October 2026:** adding 21 records/
21 revisions to the existing two-editor journey exceeded its available budget;
the isolated new fixture also reached its initial 60-second bound after the
21-record prefix. Preserve those [failed attempts](../../evidence/P10/road-rendered-pagination-verification/20261024T112214.366606Z/report.json).
Separate the distinct paging contract, reuse the shared UI/owned-store helpers,
and measure its 41 actual UI writes before choosing a new fixture budget.
Only the new test receives 180 seconds; existing journey/map/action limits stay
unchanged. The [focused Firefox pass](../../evidence/P10/road-selection-browser/20261024T114018.026148Z/report.json)
takes 45.748 seconds; the [complete Firefox composition](../../evidence/P10/road-rendered-pagination-verification/20261024T114320.894512Z/report.json)
passes both prefixes. Retained Chromium deadline/readiness failures leave that
selection open. Do not infer other-engine acceptance from one engine's timing.
The subsequent [user-requested unchanged Chromium rerun](../../evidence/P10/road-rendered-pagination-verification/20261024T122730.889432Z/report.json)
passes all six selected root/subpath executions and native/restart in 210.831
seconds. Tests/runtime/assertions/deadlines are unchanged. Both selected desktop
engine gates now pass; prior failures and cause-unconfirmed analysis remain.
Lower observed host load is a comparison, not controlled causal evidence.

**Observed during OG20 rendered selection, 23 October 2026:** adding one panel
to the shared workspace invalidated every whole-web suite fingerprint. The
resulting serial five-configuration/two-base inventory repeated model/race/build/
asset prerequisites and overlapping journey steps across feature suites. The
run exceeded two hours with retained setup/browser retries before its broad
scope was explained. The user required a permanent rule for all future sessions
and phases: inspect existing test bodies before adding tests, extend or merge
appropriate coverage, and justify distinct tests and long regression selection.

**Prevention:** apply the mandatory [coverage/runtime preflight](../testing/AUTOMATION.md#mandatory-coverage-and-runtime-preflight)
and root `AGENTS.md`. Map assertions, reuse verified immutable prerequisites,
preserve isolated state and unique fault/domain/browser/path risks, and record
selection, required full gates, expected and actual runtime in the owner record.
Explain material scope/runtime expansion before dispatch. Do not replace exact
provenance or full acceptance with selective checks merely to save time.

**Evidence and limits:** the [source review](../../evidence/P10/road-selection-development/regression-overlap/report.json)
and [OG20 record](../../phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/implementation.md#regression-overlap-review-requested-during-validation)
identify repeated prerequisites and overlapping keyboard/public-link steps.
No consolidation or speedup is yet implemented or measured; similar names alone
do not prove tests redundant. The in-flight inventory retains its original
assertions, attempts and scope. The rule is documented for every phase and session.

**OG19 project-selection review, 24 October 2026:** adding an explicit browser
project option exposed that input hashes alone do not identify the selected
engine/base/journeys. The requested Chromium rerun excluded old browser parents
and ran fresh; review then added exact engine, base, grep, complete count and
restart checks to resume. [Twelve actual-report selection checks](../../evidence/P10/road-stale-editor-development/20261024T074334.124653Z/selection-checks.json)
accept each exact selection and reject cross-engine/cross-prefix reuse. Current
Chromium/Firefox compositions reuse only matching children. Preserve first
failures and project/path distinctions; a current source hash cannot substitute
for the requested execution configuration.

2 November evidence-inventory recurrence: an unrestricted recursive manifest
walk scanned the large retained evidence tree unnecessarily. The bounded
canonical inventory (`evidence/P*/*/manifest.json` and
`evidence/P*/scenarios/*/manifest.json`) completed the needed comparison promptly.
Use that explicit inventory and stat-cached hashes for affected proof closure;
do not repeat a whole evidence-tree traversal per changed input. No product test
result or historical bytes were changed by this read-only search.

**CP-018 recurrence — inspect rendered route identity, 6 November 2026:**
The browser could render a native route while Playwright's response-body call
failed with a missing protocol resource. Read the selected route identity from
the rendered details and compare it with the saved snapshot. Disabling staging
then reached the named missing-save assertion. Keep early sign-in failures and
preview timeouts separate from a reproduced product defect.

## CP-019: Compare the complete calculation snapshot

**Repair consent recurrence,28October2026:** equivalent preview/persisted JSON used different geometry-key ordering, so the exact accepted-byte assertion failed. Preserve `evidence/P08/saved-runs/20261027T220610.820798Z/report.json`. Canonicalize the preview through the same Document decoder before hashing or saving. Complete independent geometry/decimal/provenance assertions pass with10 browser cells and native atomic audit proof at `evidence/P08/scenarios/P08-T014/manifest.json`; no precision or hash comparison is relaxed.

**Observed in OG21 review, 23 October 2026:** native direction IDs intentionally
exclude calculation time. Expired-staging save recovery originally compared set,
direction ID and alternative only; a different calculation timestamp could
therefore match a prior operation's geometry identity. This was a pre-acceptance
code-review finding, not a production incident.

**Prevention:** read the owning identity definition and distinguish geometric/
content identity from a complete calculation snapshot. Carry the exact native
UTC timestamp as an explicit reference pin and compare its literal value before
durable same-key replay. Do not round nanoseconds through JavaScript Date,
recalculate on retry or infer complete equality from a hash that excludes fields.

**Evidence:** [OG21 review and correction](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md#calculation-timestamp-pin-found-during-final-review),
[existing selection contract test](../../internal/savedroutes/selection_test.go)
and [independent native restart oracle](../../internal/routing/saved_selection_native_integration_test.go).
The existing tests were extended to refuse a changed time under the same key;
no separate suite was added. The owner retains earlier source-invalidated runs
and records current native/browser/restart verification separately.

## CP-020: Preserve validation errors without unnecessary native probes

**Postal source-reference fixture,3November2026:** the image's temporary Unix
bootstrap listener is not final service readiness. First SQL lost its connection;
a second setup exited137, with exact host cause unknown. Wait for finalTCP
pg_isready rather than the transient Unix socket; retain first failures and
database logs before owned cleanup. Final12source-pair product observations pass
at `evidence/acceptance/pending-maps/20261103T014753.566120Z/postal-product-final/report.json`. Do not infer an OOM cause from137alone or change product/source gates.

**Actual local search startup, OG15, 2 November2026:** `native-first/application.log` in the current local-search-source continuation records a native_graph refusal followed by a cleanup panic. A typed nil *RegionalDevelopment was assigned to the graph interface before checking the constructor error. Assign only on success, matching the existing country-graph branch. The affected actual negative startup must return its structured failure without panic; do not treat a missing dependency as permission to skip cleanup.


**OG07 graph-adapter review recurrence, 25 October 2026:** the new graph adapter
performs its native readiness check before the owning routing handler validates
method, JSON and media type. The retained [review counterexamples](../../evidence/P13/production-review/20261025T033625Z/review-counterexamples.log)
show an outage replacing `405`/`400`/`415` with `503`. The existing successful
native composition does not cover this fault. The [review](../../evidence/P13/production-review/20261025T033625Z/review.md)
is retained as the pre-fix finding. The [current correction](../../evidence/P13/graph-review-fix-runs/20261025T035928.220583Z/report.json)
now preserves exact owner errors without extra adapter probes and gates buffered
success on typed native identity and final cancellation/close. Fresh native
composition and 191-method CI/lifecycle/packaging pass; browser, canonical
historical-integrity and production acceptance remain separate.

**Observed in OG07, 23 October 2026:** a malformed-query adapter case returned
native-unavailable 503 before its owning handler's expected 422. The adapter
wrapped the existing validating handler with repeated full native probes. The
[failed native run](../../evidence/P13/search-adapter-runs/20261023T114748.791624Z/report.json)
is retained; the underlying native unavailability cause is unconfirmed.

**Prevention:** let the owning handler validate its grammar. Preserve unsuccessful
public statuses without an unnecessary native readiness probe, while retaining
read-model/context guards and a complete native proof before every successful
data projection. Do not remove successful-response admission/integrity checks
or hide the failure by changing expected statuses or adding automatic retries.

**Verification:** the same existing adapter fault test now sets a genuinely wrong
native marker, checks valid search/detail unavailable, and independently checks
malformed queries still return 400/422. The
[current native run](../../evidence/P13/search-adapter-runs/20261023T115331.300263Z/report.json)
passes at root/subpath and after actual database/process restart. Its
[owner record](../../phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-search-adapter--23-october-2026)
retains first failures and exact regression reuse. No original/product or rated
native-availability acceptance follows from this bounded engineering correction.


## CP-021: Apply path pins to removal as well as editing

**Observed in OG21 review, 23 October 2026:** annotation editing checked its
original path revision, but removal could append a tombstone for an old path
using the route's current revision. The UI exposes current-path edits, so an old
annotation ID must not become an implicit historical-edit capability. This was
found before acceptance, not in production.

**Prevention:** inspect creation, update and removal independently. A current
route precondition does not prove an object belongs to its selected path. Check
both pins inside the same authorized transaction. Durable same-command replay
remains governed by its original receipt and current authority; it must not
create a second effect.

**Evidence:** [OG21's current record](../../phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md#live-path-replacement-and-annotations--23-october-2026-in-progress)
and the existing `ChangedReversedAndIdenticalRecalculationNeverCarryNotes` case
in [native tests](../../internal/savedroutes/native_integration_test.go) retain
old-note removal refusal and unchanged history. The initial current
[native/domain/restart run](../../evidence/P10/saved-route-runs/20261023T124936.958360Z/report.json)
passes; the live HTTP/browser/restart continuation remains under verification.


**OG21 manifest-size recurrence, 23 October 2026:** the canonical proof grew to
10,333,492 bytes after preserving every input and versioned artifact. The final
repository guard correctly refused it at its unchanged 10,000,000-byte candidate
limit. Preserve the exact original bytes in a hash-checked lossless archive,
compact JSON whitespace only, and prove parsed equality before adding the
explicit archival/review receipt. Never drop input or artifact hashes, ignore
the canonical proof, or raise the packaging limit to conceal this growth.
[The retained final failure](../../evidence/P10/saved-selection-final-checks/20261023T143345.600415Z/report.json)
and [lossless compaction closeout](../../evidence/P10/saved-edit-closeout/20261023T143800Z/report.json)
remain separate. This is a recording correction; accepted runtime assertions
retain their scope.

## CP-022: Recheck related authority before receipt replay


**PR #24 saved-area response recurrence, 17 November 2026.** A document-returning
HTTP write accepted an edit-only grant, committed, then returned 404 because it
could not read the private view. Require the view's private-read policy together
with edit under the existing lock before effects or receipt lookup. Recheck the
view again at response authorization because the grant can change after commit.
Keep trusted policy out of serialized command bytes.
[Review](../../execution/maps-priority/pr-24-review/DECISIONS.md)

**OG07 native-upgrade recurrence, 25 October 2026:** putting source-revision
validation in the new pre-replay guard changed the existing mismatched-command
response from idempotency conflict to stale revision. The [first native queue
composition](../../evidence/P13/rebinding-native/20261025T063443.629465Z/report.json)
retains that regression. Guards lock current related authority and original
catalogue integrity; the existing duplicate-command check and effect-owned source
revision check retain their ordering. Identical native enqueue/review receipts
replay once, revoked related roads refuse replay, and original conflict/stale
assertions pass in the current complete 17-group native inventory.

**OG22 transfer/correction recurrence, 25 October 2026:** source review found
that import and binding-correction subject checks still lived only in mutation
effects; the new routing template capability also remained explicitly refused
on import and unchecked on correction. Put current section/road/template checks
in the trusted guard, lock current heads through commit and validate the exact
immutable template revision. Correction replay must load the command's original
record revision, rather than reinterpret the later current head. Keep command
bytes unchanged. The [native proof](../../evidence/P10/road-runs/20261024T202603.465502Z/report.json)
passes revoked-related-grant fresh/replay refusals, original definition/value pins,
four real retirement/write lock orders, rollback/cancellation and actual restart.
This is a code-review finding and bounded fixture proof, not a production event
or an all-domain replay audit. [OG22](../../phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
owns current verification and remaining product/native-catalogue breadth.

**Observed in OG19 review, 24 October 2026:** the new road editor initially put
section/road/current-catalogue validation in the mutation effect. Shared durable
replay intentionally skips that effect, while rechecking only the primary record
and actor. A successful command could therefore replay its receipt after related
road permission was revoked. No new domain write occurred, but the subject gate
was missing. The first full matrix was stopped for the fix; the
[review and exact interruption receipt](../../evidence/P10/road-authoring-development/20261024T001942.700413Z/matrix-interruption.json)
retain its narrower scope.

**Prevention/fix:** put read-only related-resource validation in trusted
`Mutation.Guard`, which runs in the same locked authority transaction before
receipt lookup/replay and before a new effect. Keep guards out of serialized
command bytes so older durable identities remain valid. Never put the guard in
request JSON or use an unlocked browser read as authorization.

The existing native road HTTP inventory now commits an editor-owned record,
revokes related road access, and checks identical-key replay plus fresh-create
refusal. A separate pure access contract pins pre-guard command bytes. Actual
current passing runtime/regression proof belongs to the OG19 implementation
record; this entry does not establish all-domain retry auditing or full product
acceptance.

## CP-023: Log actionable safe failure context

**Java validation timeout, 16 November 2026:** a protected refusal returned the expected 503, while the Java client mapped its transport failure to generic dependency unavailability before the diagnostic classifier ran. Preserve the observed cancellation or deadline for structured logging and keep the external failure envelope. Retain the [first failing assertion](../../execution/maps-priority/pr-19-review/first-failure.json) and correlate the safe diagnostic with the browser response.

**Do not promote the first plausible bottleneck, OG07,2November2026:** asynchronous fixture logging, larger WAL buffer, decoded metadata, pool warmup, bounded initial admission, proxy reuse and Linux generator/storage improved supporting measurements, but none alone supplied complete original acceptance. Live PG samples often waited on the client and generator counters showed no memory-limit events; cause remains unknown. Source/evidence/false-causal-claim distinctions are retained in `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/implementation-record.json`.


**Locate waits with operation timing, OG07, 2 November 2026:** cumulative CPU/WAL figures did not prove the cause of short serving stalls. Bounded Lookup/AcquireSnapshot logs now separate begin/settings/candidate/components/commit using numeric times, safe classes and local run IDs; private exception text is excluded and fast success is quiet. Actual observations showed >100–500ms acquiring a DB connection while subsequent checks took milliseconds. A larger WAL buffer removed full-buffer events but did not fix acceptance. Keep these findings and unknowns distinct; current full load is still pending.


**Postal retained-pin fixture recurrence,27October2026:** a new TLSdispatcher called thedomainHandler directly, omittingsharedserver.Handler requestcorrelation. Nativechecks passed but strictOpenAPI guard correctlyrefusedemptyrequest_id (`evidence/P07/cache-runs/20261027T143950.495029Z/report.json`). Wrapfixture ingress withsharedserver.Handler; preserveallresponse/schema/requestID assertions. Current16nativegroups/88HTTPobservationspass `20261027T144128.194947Z`.

**Regional startup recurrence, 26 October 2026:** a broad graph-stage failure hid
a specific pedestrian alternate edge-walk failure. Refined mode/canary stages and
safe classifications identified it; the retained primary route/trace agree at
`evidence/P13/regional-development-diagnostics/20261026T074818.940419Z`. Preserve
the refusal. An explicit development primary-route capability reuses unchanged
path/source checks; it does not certify the failed alternate or full India legality.
Regional request logs carry the actual response correlation and safe code class.


**OG07 nested-correlation recurrence, 25 October 2026:** the first graph correction
pass emitted structured failures with IDs that did not match the coordinator
response. The [intentional regression](../../evidence/P13/graph-review-fix-runs/20261025T035902.268347Z/report.json)
retains that mismatch. Carry the trusted response ID through a private context
for readiness and pinned/direct-lease operations; never read caller headers.
The [current correction](../../evidence/P13/graph-review-fix-runs/20261025T035928.220583Z/report.json) verifies actual nested log/response equality,
raw-native-error privacy and existing credential/transport assertions. Preserve
the pre-refinement pass and first failure separately; structured fields alone
do not prove useful correlation across nested boundaries.

**Observed, OG19, 24 October 2026:** shared metadata setup returned only
`VALIDATION_UNAVAILABLE`; the [retained database log](../../evidence/P10/contract-runs/20261024T012430.860715Z/database-logs.stdout)
identified a geography measurement statement timeout. Provider failures similarly
required reading multiple command files to locate incomplete startup. The user
required proper system logging so diagnosis does not depend on assumptions.

**Prevention and fix:** new or changed failure boundaries record code-owned
operation/stage, request/run correlation, duration and safe error classification.
Area validation now emits correlated JSON with allowlisted SQLSTATE and context
state, preserving generic responses and all existing timeouts. Shared fixture
stage/readiness diagnostics retain live run IDs, stage times, attempts and safe
last-error categories. Never log raw SQL/arguments, private values, credentials,
arbitrary exceptions or panic stacks. Host load/free space are observations,
not proof of causality. Extend the existing telemetry privacy/fault test; separate
small readiness tests are justified by polling/deadline and retained-stage contracts
outside HTTP coverage. [Telemetry guidance](TELEMETRY.md#dependency-failure-diagnostics)
and the [OG19 record](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
own current verification; this index itself is not a passing test.

**OG19 diagnostics verification, 24 October 2026:** the post-logging current road
and area matrices and scoped native/workflow regressions pass with original
budgets. The earlier logs retain provider startup and SQLSTATE 57014 failure
stages; later passes do not prove their underlying slow-execution cause. Both
architectures passing the controlled PostGIS diagnostic also does not prove or
refute emulation as a contributing factor. See the [owning current record](../../phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md#current-verified-runtime-and-closeout).

## CP-024: Compose authorized reads on one pool connection

**Queued export source review, 4 November 2026:** delivery.withMachine holds a
transaction while its work callback opens additional transactions for loadJob
and Store.Apply. This has the same nested-acquisition shape as the earlier
pool incident and does not make inner job and outer quota commits atomic.
The [MC-01 implementation plan](../integration/java-identity-gateway/requirements/MC-01/Implementation/README.md#current-job-delegation-and-client-migration)
requires one-connection/failure checks and explicit composition before the Java
client path is enabled. No runtime reproduction or fix is claimed by this review.

**Combine fresh public preflight reads, OG07, 2 November 2026:** repeated Current/Retention/Lookup transactions caused avoidable pool work. AcquireSnapshot holds the original shared publication/candidate locks through one acknowledged read commit, reuses active==selected verification only inside that transaction, and shares the existing durable journal calculation. Distinct retained sets still verify both descriptor sets. Keep the final response Lookup unconditional and recheck after queue waiting. The real one-connection native assertions, corruption/withdrawal/readmission/cancel/commit-failure and restart checks pass at `evidence/P13/releases-native/20261102T022233.119476Z/report.json`; this does not establish rated-load acceptance.


**Live component-read recurrence, OG07,1November2026:** admission re-read21components sequentially on the sametransaction for each request fence. Preserve every current byte/hash/eligibility/shared-lock check; ordered21queryprotocolbatch removes roundtrips without admissioncache/TTL or extra poolconnections. A later singleSQLcandidate passedcorrectness but regressedinload and wasreverted withbytes/results retained; do not call that candidate the acceptedimplementation or claim provenqueryplanner causality. Keep missing/corrupt/rejected/protocol/retired and realnative role/recovery assertions. Routefinal-capability overlap is separately bounded by1active+1waiting/100ms ordinaryadaptergate; no nativeconcurrency increase. Firstload/cap/latencyfailures and native/raceproof:`evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/`.


**Observed, OG19, 24 October 2026:** road metadata listing nested `PageWhere`
inside section `Apply`, retaining one pool connection while waiting for another.
The native regression against the exact prior listing source fails with one
connection; concurrent calls also exhaust a two-connection pool. The
[retained reproduction](../../evidence/P10/road-runs/20261024T043931.044217Z/report.json)
keeps setup and actual assertion failures separate. This is bounded fixture proof,
not an observed production incident.

**Prevention/fix:** compose parent authorization/guard and child permission-filtered
page projection in the same authority transaction. Reuse the existing access
policy, current-grant recheck and commit/expiry behavior. Verify one-connection
success, concurrent calls at a small cap, canceled acquisition and pool recovery;
keep related section/road/catalogue and record permissions through commit. Do not
increase connection limits or timeouts to hide nested checkout. The OG19 record
owns current verification and remaining authority/pagination breadth.

**Current scoped verification:** [road-list composition](../../evidence/P10/road-list-verification/20261024T045121.357764Z/report.json)
passes the same one/two-connection native cases at both hosting prefixes, selected
existing road metadata journeys, actual restart, diagnostic privacy and affected
native/CI/lifecycle/packaging regressions. The first corrected browser setup and
map-readiness failures retain their original status, screenshots/traces and logs.
The readiness cause remains unproved; complete original/product/source/device/
production and further authority/pagination breadth remain open.


## CP-025: Compare selected polyline interiors during binding review

**Observed, OG22, 25 October 2026:** the correction compatibility guard compared
only selected endpoint chords. An independently authored bent source and its
straight shortcut share endpoints and were incorrectly accepted by old code.
The [first isolated reproduction](../../evidence/P10/curved-correction-development/20261025T000743.911582Z/first-failure.stdout)
retains that failure; this is a fixture regression, not a production incident.
Checking vertices alone would still miss a changed traversal through the same
vertex set or an interior gap between target segments.

**Prevention/fix:** clip the actual selected polyline at canonical arc-length
fractions, then require continuous coverage of each segment in both directions
under the existing carriageway/grade/canonical-direction guard. Use a conservative
corridor bounded by the spherical two-metre limit; uncertain high-latitude near
misses require review. Preserve point, partial/reverse, densification and explicit
split/merge behavior; closed endpoints do not collapse a full traversal to a point.

**Current verification:** the [27-group native road inventory/restart](../../evidence/P10/road-runs/20261025T001612.953059Z/report.json)
and road race regressions pass. The isolated native geometry correction checks
shortcut refusal without effects, unchanged-shape review, explicit private-draft
correction/publication and immutable source/target meaning after real database/
process restart. Synthetic graph aliases are not a newly built native engine
upgrade or source/India/operator/product/production acceptance. The [OG22 owner](../../phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
retains scoped regression/canonical status and wider remaining gates.

## CP-026: Verify public transport after release composition

**OG07 configured-startup recurrence, 25 October 2026:** nesting the new host at
`/api/v1/public/` repeated the existing `/public/` delimiter in the final
versioned TileJSON path. The owning asset parser correctly refused that ambiguous
chain before startup. The [first native attempt](../../evidence/P13/release-composition-runs/20261025T080802.511970Z/report.json)
preserves the `public asset snapshot` refusal. Inspect existing URL validators
when choosing a new mount: use `/api/v1/release/` for startup and retain the
independent versioned-asset path contract. Verify the complete native root/subpath
chain and actual rendered resources; do not relax a parser to fit an avoidable
namespace collision. Current results belong to OG07's implementation record.

**Observed, OG07, 25 October 2026:** the native public tile/asset server supports
gzip, single archive ranges and credential-free CORS/preflight, but the release
coordinator stripped negotiation and public headers and rejected OPTIONS. The
[isolated old-source regression](../../evidence/P13/transport-development/20261025T003927.789087Z/first-transport-failure.stdout)
retains exact source snapshots and the lost encoded/public response. A direct
component pass did not establish the composed serving contract.

**Prevention/fix:** extend the existing pool and native adapter journeys instead
of duplicating the native fixture. Check identity/gzip ETags, HEAD/304, actual
PMTiles ranges and stale If-Range, public preflight, native encoding refusals and
revocation through the pool. Recheck admission before projection; retain bounded
buffering and finite public-header forwarding. Preserve credential isolation and
correlated safe error logs. The [current native composition](../../evidence/P13/tile-adapter-runs/20261025T004609.421120Z/report.json)
passes 17 affected race methods and all three adapter inventories at root/subpath
with 29 exact native tile comparisons per pin. Browser/shared/canonical status
belongs to the OG07 record; this does not activate a product or real data release.


**CP-026 preview ingress recurrence, 6 November 2026:** the synthetic web
shell and route panel loaded over browser-trusted HTTPS while MapLibre failed
to start its worker. Inspect the actual emitted worker request, including the
pinned `?v=6.15.0` query, and project only the exact worker/module paths through
a preview allowlist. A 200 for the unqualified worker path alone did not verify
that the browser could load it. Keep the existing operator asset policy and
private routes separate from the temporary preview.

## CP-027: Recheck live readiness before issuing a context

**Managed host recurrence,29October2026:** startup child ownership alone cannot bind later successful URL-based native results to the same process. Source review found the first managed host passed lease.Check directly after initial ownership validation. Add exact child socket/lifetime checks before and after each typed native proof; retain existing response buffering. The actual-child lifecycle test stops/reaps during a successful callback and refuses a later replay before invocation. Source review: `evidence/P13/managed-native-host/20261029T153010.853571Z/live-guard-preflight.json`; no external takeover is claimed observed.

**OG07 typed-proof/cancellation recurrence, 25 October 2026:** capabilities omitted
the immutable pool smoke-profile. An error-only probe let consistently re-authored
descriptors claim an unrelated profile; cancellation during capability handling
could also report readiness. The retained [review](../../evidence/P13/production-review/20261025T033625Z/review.md)
reproduces both. Compare typed native graph/profile/ready proof, keep per-mode
route profiles separate, and recheck cancellation/close before success/projection.
The [correction](../../evidence/P13/graph-review-fix-runs/20261025T035928.220583Z/report.json) passes independent descriptor/drift and barrier
assertions plus fresh native composition; it adds no source admission.

**Observed, OG07, 25 October 2026:** release context issuance checked the admitted
warmed set but never called its graph/tile/search probes after Warm. The
[old-source regression](../../evidence/P13/readiness-development/20261025T011414.226925Z/report.json)
retains all three failing methods: zero live probes and a successful context even
in the deadline case. Warm-time readiness cannot establish current availability.

**Prevention/fix:** probe the exact whole set within one acquired chain deadline;
then recheck its admission/review generation and complete active publication.
Refuse partial or superseded contexts without selecting a fallback. Keep executing
callbacks counted during cancellation/drain and perform native I/O outside the
manager lock. Retain code-owned correlated stage/cause/duration logs without raw
backend/registry errors. Reuse existing switch, native and browser fixtures.
The [native G1/G2 proof](../../evidence/P13/pool-native/20261025T011459.174613Z/report.json)
verifies actual routes/probes through a controlled transport outage/recovery;
registry/tile/search fixtures remain synthetic. This is point-in-time readiness;
current final/shared acceptance and its limits belong to the OG07 record.

## CP-028: Distinguish supervisor and engine endpoints

**Isolated native host transport, OG15, 2 November2026:** the retained `routing-fixture-diagnostic.json` proves the graph answers inside its network while the host endpoint is unreachable. Distinguish endpoint reachability from data/engine availability. The owned NativeBridge forwards real loopback GET/POST bytes via the exact container namespace and retains response hashes; it supplies no route/search data. Native engines remain network-disabled.


**Physical-backup readiness recurrence, OG30, 30 October 2026:** the database
image's temporary initialization server accepted a Unix-socket readiness probe
before its actual TCP listener and database/PostGIS initialization were ready.
The domain client correctly refused connection. Probe the same TCP endpoint used
by the independent client. Restore drills also set `hot_standby=off`, so a merely
consistent partial replay cannot accept read-only connections before its explicit
target. Preserve `evidence/acceptance/backup-recovery/20261030T142928.537559Z/native-1/`
and `first-readiness-failure.json`; corrected fresh restore/fallback and actual
missing-WAL refusal pass in `native-3/report.json` beside them.

**CP-028 actual-region pin-owner recurrence, 26 October 2026:** the first actual pilot completed native tiles/routing but its host harness looked for a Nominatim image in P02's graph/tile image inventory. That owner has no such entry; the first run retains `KeyError` at `evidence/P04/actual-region-runs/20261025T184642.157225Z/report.json`. Read the existing `config/searchindex/candidate-v1.json` pin. The next report verifies completed source/output/native-state hashes before reusing only the passing build stages; search executes fresh. No source gate or worker policy changes.

**OG07 browser-ingress recurrence, 25 October 2026:** the first live workspace
listener returned 200 inside its container, but Docker reported `8781/tcp: []`
on the internal-only network and host readiness expired. The [first attempt](../../evidence/P13/release-composition-runs/20261025T050506.364777Z/report.json)
and [safe topology observation](../../evidence/P13/live-workspace-development/20261025T050321.481854Z/first-topology-observation.json)
remain separate from browser outcomes. Keep native engines on their owned internal
network; attach only the workspace container to a separately labelled ingress
network, publish its one port to loopback and inspect the exact binding before
browser readiness. Root and subpath Chromium/Firefox live journeys then pass;
the owning record retains current evidence. Internal HTTP liveness alone does
not establish host/browser reachability, and this fixture creates no product mount.

**Observed, OG07, 25 October 2026:** the first combined native release-pool
fixture directed `routinggraph` to the maps-graph supervisor at port 8792. Its
`readyz` check passed, but that intentionally limited surface exposes neither
Valhalla `/status` nor `/route`; the profile certificate consequently returned
only `GRAPH_UNAVAILABLE`. The retained [topology evidence](../../evidence/P13/release-composition-runs/20261025T025554.156239Z/report.json) proves that supervisor reachability alone did not establish the pool's engine protocol.

**Prevention/fix:** document each service's protocol owner. Keep the supervisor
readiness probe as a separate liveness contract, and direct the candidate pool
to the internally supervised native engine endpoint when it needs native
operations. Probe both endpoints with bounded, safe request shapes before a
larger fixture. The corrected [composition proof](../../evidence/P13/release-composition-runs/20261025T030051.185520Z/report.json) separately checks port 8792 readiness and port 8002 Valhalla status before the real graph/tile/search chain. This is fixture topology verification, not an authorization to expose an internal engine or a production deployment claim.

## CP-029: Keep OSM fixture entity IDs sorted

**Observed, OG07, 25 October 2026:** appending a lower-ID branch node/way after
higher IDs made the G2 native build fail with `Detected unsorted input data`.
The [first build](../../evidence/P13/rebinding-native/20261025T063351.125761Z/report.json)
stops before queue/product acceptance. Sort authored nodes and ways by numeric ID
within their proper entity groups before OSM/PBF conversion. Keep intended node
references/geometry unchanged. The corrected fixture builds both native versions;
the [current 17-group native/restart proof](../../evidence/P13/rebinding-native/20261025T063650.064202Z/report.json)
retains actual source, graph, binary and image hashes. This fixture constraint is
not source/India admission or a production topology claim.


## CP-030: Decode PBF nanodegrees with one exact integer scale

**Observed, OG06, 25 October 2026:** native XML/PBF comparison found `12.001`
changed to `12.001000000000001` when decoded integer nanodegrees were multiplied
by the inexact binary floating-point literal `1e-9`. The [first native failure](../../evidence/P04/osm-input-runs/20261025T095731.944222Z/report.json) retains
exact exported geometries and distinct projection hashes.

**Prevention/fix:** check delta/offset/product overflow in integers, then divide
valid WGS84 nanodegrees (exactly representable as float64) once by the exact
integer `1_000_000_000`. Compare to separately authored XML and independently
encoded libosmium data, including coordinate values that expose double rounding.
Do not weaken to broad tolerances or round canonical geometry to conceal a
conversion error. The [current native proof](../../evidence/P04/osm-input-runs/20261025T100425.907323Z/report.json) passes exact synthetic projections and actual
Bengaluru coordinate order under unchanged limits. This is bounded ingestion
verification, not national data/source or engine-build admission. OG06 owns final
current/shared verification and source/large-input limitations.


**OG06 PBF recording recurrence, 25 October 2026 (CP-006):** the no-write
[recording preflight](../../evidence/P04/pbf-recording/20261025T104127.746653Z/report.json)
found P11-W04 stored mutable ingestion source paths as both inputs and artifacts.
Refreshing input hashes alone left the historical artifact check correctly failed.
Preserve those old source artifact bytes/hash at their exact before snapshot and
record the path relocation explicitly; never re-hash an old artifact as if its
original command had executed new source. No canonical files changed in the
refused attempt. The owning OG06 record links current verified continuations.


**OG06 regional-stream fixture recurrence, 25 October 2026 (CP-001/002):**
the source-corruption control first attempted to write a read-only acquired
fixture, then wrote zero over an already-zero PBF length byte. These are retained
fixture failures under `evidence/P04/pbf-stream-development/` and the first
`pbf-stream-runs` report; they do not establish a hash-check failure. Explicitly
make only the owned test fixture writable and flip a known byte to a different
value. The corrected control observes HASH_MISMATCH before checkpoint mutation.
The regional native run separately proves killed-process recovery, exact fresh/
resumed artifacts and actual ENOSPC under unchanged source-admission gates.

**OG06 regional recording recurrence, 25 October 2026 (CP-006):** the first
baseline collected passed evidence attached to a blocked physical-device row,
including its stale historical AUTOMATION.md hash. The recorder correctly
refused the unreviewed delta before writes. Use the verifier's exact supported
state predicate for baseline inventory. The corrected 150-proof baseline copies
only original pre-work snapshots and independently checks each declared input
hash; the blocked row and its evidence remain unchanged. Both inventories and
the refused recording remain retained under `evidence/P04/pbf-stream-baseline/`
and `evidence/P04/pbf-stream-recording/`.

**OG06 regional staging fixture recurrence, 25 October 2026 (CP-002):** the first
read-only projection-reader test assumed two tagged features in the existing tiny
fixture, which actually projects one. The retained
[focused failure](../../evidence/P04/osm-stage-development/20261025T130527.846046Z/report.json)
keeps exact source snapshots and output. Inspect authored fixture tags and the
owning projection semantics before writing count expectations; retain the separate
independent regional geometry/ID oracles and original producer tests. The owning
OG06 staging record links current native verification and remaining engine gates.

**OG06 fixture-overlap recurrence, 25 October 2026 (CP-009/018):** all nine small
native OSM inventories passed, but their complete pre-existing-container guard
failed during overlapping owned fixture runs. The
[first attempt](../../evidence/P04/osm-input-runs/20261025T131242.469450Z/report.json)
retains two disappeared IDs; exact ownership/cause remains unconfirmed. Serialize
suites whose preservation baseline includes every pre-existing container against
fixture teardown. The unchanged
[serialized retry](../../evidence/P04/osm-input-runs/20261025T131813.436867Z/report.json)
passes all nine inventories/20 commands and preservation. Do not drop missing IDs
from the assertion or promote a likely teardown cause to an observed diagnosis.

**OG06 cross-unit document continuation, 25 October 2026 (CP-006):** canonical
preflight refused seven prior common-index hashes predating the independently
completed city-preview note. Recover exact old bytes from an immutable snapshot
plus its recorded diff, require the declared SHA-256, then review the document
continuation explicitly. Preserve both owning units' notes and all historical
proofs. [OG06's record](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#regional-inactive-postgis-staging--25-october-2026-in-progress)
retains the refused preflight, exact reconstruction and current verification.

**OG06 shared-file validation recurrence, 25 October 2026 (CP-008/018):** after
explicit source preservation entered the proof closure, the original execution
validator repeatedly loaded/rehashed shared large resources and hit its existing
240-second bound. Reuse the existing stat-keyed streaming observer across proofs,
retain each path/schema/digest check and final stability verification, and measure
the same command/deadline. Existing P00-T012/prerequisite cases cover cached/default
refusal parity, single hashing of unchanged shared files and late-change refusal.
[OG06's record](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#final-validation-repair-same-regional-staging-slice)
retains the first timeout, tooling contracts and exact current final verification.

**OG06 nested-canonical-artifact recurrence, 25 October 2026 (CP-006):** a tooling
continuation changed child scenario manifests while five P00 parent proofs still
used their mutable paths as historical artifacts. The independent final audit
correctly refused 16 changed child hashes. Snapshot exact old child bytes and
relocate historical artifact references before publishing any canonical group;
keep current child proofs and original statuses/commands distinct. The reusable
`repair_osm_staging_recording.py` requires the declared old hashes, checks all
updated closures before writes and retains previous parents/children and first
failures. [Owning correction](../../phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#nested-historical-artifact-correction).

**OG06 native-job quota recurrence, 25 October 2026 (CP-002):** the new tree quota
fixture counted the independently authored `different-graph` payload as 14 bytes;
it is 15. The retained focused failure at
`evidence/P04/engine-job-development/20261025T142911.185519Z/report.json` precedes
the corrected exact-boundary assertion. Preserve the unchanged disk guard and
assert the literal's independent byte count before selecting a quota.

**OG06 native-job teardown recurrence, 25 October 2026 (CP-009):** the first native
inventory returned the independently expected 1,735 m route, then its fixture's
five-second graceful native-service shutdown expired. The retained first attempt
at `evidence/P04/engine-job-runs/20261025T143122.135961Z/report.json` distinguishes
actual successful route output from failed teardown. Bound fixture termination,
then kill and wait for its owned process. Retain the first failure; do not mark
the whole inventory passed or lengthen application request deadlines.

**OG06 native-child fixture lifecycle, 25 October 2026 (CP-013):** externally
observing a child's readiness file did not synchronize Go's `Cmd.Start` descriptor
read with the test's simulated parent `os.File.Close`; race detection refused the
fixture at `evidence/P04/engine-job-runs/20261025T143239.135472Z/report.json`.
Use the operational post-start callback as the happens-before barrier before
closing the parent's guard. The production owner retains its guard until native
wait returns; preserve both child-lock inheritance and descendant cancellation
assertions. The subsequent focused race inventory passes; earlier failure stays.

**OG06 Planetiler sparse-sort recurrence, 25 October 2026 (CP-013/018):** the
[first tile-job run](../../evidence/P04/tile-job-runs/20261025T155211.607239Z/report.json)
observes/kills actual Java, then correctly rejects recovery when the native mmap
sorter reserves a 259,500,714-byte sparse chunk under 128 MiB logical accounting.
Zero allocated blocks and zero OOM counters distinguish this from ENOSPC/OOM.
Inspect the pinned engine's storage implementation before selecting its recipe;
use fixed `--mmap-temp=false` for this bounded disk-backed sort, retaining all
budgets and failed files. Current native proof belongs to OG06; completion still
means sealed engineering output, not cartographic/source/publication admission.

**OG06 shared-concurrency recurrence, 25 October 2026 (CP-009/018):** the
[tile batch's first shared gate](../../evidence/P13/pool-regressions/20261025T155932.284328Z/report.json)
omitted the owner's recorded `GOMAXPROCS=4`. Unchanged area vertex-payload HTTP
subcases hit five-second header limits and routing pool healthy mode 0 returns
unavailable within its 100 ms context. The omission is observed; causation is
unproved. Read and carry forward the actual prior command environment as well
as its arguments. Preserve first CI/lifecycle failures, retry the two unchanged
methods, then the same full gate with the documented setting. Do not lengthen
application/test deadlines or treat 213 partial passes as full acceptance.

**OG06 cleanup process-classification recurrence, 25 October 2026 (CP-009/013/018):**
user-requested disk reclamation first refuses inert P02 preview servers and
bundled Node tool workers as active builds. Preserve both failed zero-change
receipts; inspect exact executable/module/document-root identities, then share a
narrow process classifier between cache/image and APFS cleanup. Only exact
loopback preview roots and hash-pinned bundled temporary tool entrypoints are
exempt; real project jobs, changed/unknown runtimes and open files remain guarded.
A second pilot launch overlapped its read-only audit and correctly refused;
serialize audit and mutation. The serialized pilot/full runs and all 15 native
maintenance safety methods pass. Exact records are under
`evidence/maintenance/build-reclaim-development/20261025T162315.297005Z/` and
`evidence/maintenance/build-reclaim-runs/20261025T163102.101331Z/` /
`20261025T163205.982661Z/`. No preview, evidence, source, toolchain or unrelated
resource is removed, and no broader scratch deletion follows.


## CP-031: Treat resource filenames as literal paths

**Go HTTP evidence path recurrence, OG30, 30 October 2026:** a selective CI continuation supplied a workspace-relative MAPS_HTTP_EVIDENCE path, but Go test binaries run in their package directory. The HTTP fixture could not create its evidence file; the dependent schema gate then correctly refused the missing file. Use an absolute owned evidence path. Retain the first continuation and retry only the affected HTTP package/schema gate after exact-current source checks. The passing retry and full92-package reconciliation are in `evidence/acceptance/backup-recovery/20261030T142928.537559Z/ci-http-retry/report.json` and `shared-checks.json`. This is a runner failure, not a transport/product failure.

**Observed, OG02, 26 October 2026:** a supplemental preservation selection used `rglob(filename)` for the uploaded PDF name containing `[Dataset Metadata]`. Glob bracket syntax omitted the literal upload, although its immutable original copy was checked. The receipt's exact `upload_path` includes that file; a literal-path recheck verifies it and expands the supplemental receipt from four to five paths. The independent owned-name control in `evidence/P13/public-composition-development/20261025T183550.941477Z/literal-filename-control.json` observes zero glob matches and a present literal path.

**Prevention:** use publisher/intake receipt paths directly for known resource names; do not interpret them as search patterns. Check the complete expected path inventory as well as individual hashes. Source bytes and receipt/admission distinctions remain unchanged; source acceptance is not inferred from preservation.


## CP-032: Keep parsed options separate from command arguments

### 30 October 2026 — CP-032 terrain wrapper recurrence

A cleanup variable named`build` shadowed the imported asset-builder function,
refusing before native/browser work. Preserve `evidence/P06/map-runs/20261030T085852.498347Z/report.json`.
Name it`terrain_build`; verify the complete wrapper and validate current inputs
before successful scratch retirement. The next stale historical archive was
correctly refused; select the already exact-current retained archive explicitly,
without relaxing any input/archive hash. Final root/subpath runs above pass.


**OG08 parsed-option recurrence, 27 October2026:** adding an explicit archive selector collided with the existing binary-build loop variable args. First failure `evidence/P06/hosting-runs/20261027T084540.083544Z/report.json` occurs before startup. Use a distinct options binding; retain all original validation/build arguments and first failure. Read local loop bindings before adding CLI state.

**Observed, 26 October 2026:** adding `--source-candidate` to the postal wrapper
stored parsed options in `args`, then an existing Docker argv list shadowed that
name. All native assertions passed, but the wrapper failed its final inventory
with `AttributeError: list has no attribute source_candidate`. Retain
`evidence/P04/postal-import-runs/20261026T021230.069334Z/report.json`. Rename
the parsed namespace to `options`; keep native argv separate. Verify the complete
wrapper, including inventory, preservation and cleanup, before accepting a run.
The unchanged native assertions remain mandatory in the final separate rerun.

## CP-033: Release completed test resources and scratch

**Local integration preservation recurrence, 6 November2026:**
`evidence/P05/delivery-runs/20261106T163210.124194Z` passed its13native groups
but correctly failed overall preservation when this task recreated its own
integration containers concurrently. Resource-preservation fixtures are not
independent of stack rebuilds/previews. Run them serially with all container
creation/recreation/removal and keep the first failure; do not weaken the
before/after preservation assertion or call that run passed.


**External cold-build storage, 3 November 2026:** the user requires moving bulky
historical data without causing Docker rebuilds or moving application runtime
I/O to the external drive. Preserve actual Docker mounts, current serving-config
paths, open files, canonical proof references, latest owner builds, toolchains,
working caches and browser runtimes on SSD. Archive only reviewed inactive run
payloads, with checksums and committed catalogue entries before local removal.
Restore historical compiled bytes explicitly instead of rebuilding a missing
old run. Never move the entire `.tools/` tree or Docker storage as a shortcut.
Plan/receipts: `evidence/maintenance/external-workspace/20261103T120441.693863Z/`;
ten focused archive safety methods pass, including executable restore without
compilation. Storage work adds no original acceptance pass.

**Owned export identities, OG07,2November2026:** all-capability-dropped root cannot chown an owned volume or traverse a UID501-only results directory. Retain the first seed/readback failures. Give CAP_CHOWN only to the no-network seed; use the same unprivileged UID/GID for generator and export readers. The actual seed/write/readback/cleanup smoke and four corruption/unsafe-path/size/unexported-retirement faults pass. Verify Linux/host SHA and byte offsets before removing disposable exports; preserve an unexported failed volume for recovery. A setup retry mistakenly launched before its prerequisite smoke was inspected was explicitly cancelled; inspect every result before dependent mutation.

**Calibration UID recurrence, OG07, 3 November 2026:** copying an older diagnostic command reused the image default UID against the current mapped-UID results directory. Retain the EACCES setup failure; use the canonical generator's UID/GID command, including diagnostic helpers. Do not infer transport or timing results from setup failure. Corrected controls then reproduced real scheduling failures and remain failed; see `evidence/acceptance/p13-timing-diagnosis/20261103T072921.385101Z/`.


**Cache lookup recurrence, OG04, 1 November 2026:** a full proof-prefix scan per cache directory kept an idle audit running421.77s. Filter exact cache-prefix references once and index protected ancestors once, including warm-cache timestamp protection. Extend existing reference/symlink and old/equal/new boundary checks;42maintenance methods pass. Retain interrupted102.86sapply and concurrent-installer refusal; final68.64sfilesystem-only apply preserves newcompiler cache/failedSBOM/partialDBs and all services. Evidence:`evidence/acceptance/supply-chain/20261101T115457.815110Z/cleanup-lookup/`.


**Release finalizer recurrence,29October2026:** an isolated control found successful executable cleanup ran before final input-closure validation. A changed input would label the proof failed after losing its compiled outputs. Validate the complete input closure before successful scratch cleanup, verify every executable before effects, retain partial removal receipts and safe stage/cause/duration. Three isolated current cases cover success/input drift/binary drift. Current runner-only binding and original native pass are distinct: `evidence/P13/operator-drain/20261029T145255.724040Z/runner-continuation-binding.json`.

**Restart-recovery preflight recurrence,29October2026:** a cleanup recovery loop
required a standalone preview whose recorded host PID was no longer live when
inspected. Preserve the deadline failure; verify claimed auxiliary services before
planned interruption and distinguish container health from the host listener.
The unchanged existing preview binary/configuration was restored and the same
archive/tile, seven container identities, release, route and search checked.
Continue an already approved scratch retirement without repeating the restart.
Exact user exception and receipts:
`evidence/maintenance/disk-and-tests-review/20261029T090829.778026Z/`.

**Failed searchscratch/VMcache,29October2026:** logicalunlinkof19.1GiBdidnotimmediatelyfreeitsallocation: lsofshowedonlyreadonlyAppleVMhandlesaftertheexactownedcontainerandmountweregone. Retainbothstrictfirstcleanuprefusalsandtheexplicitlyauthorizedexactworkretirementreceipts. Do notstopVMsorothermapsimplicitly. ThehumanauthorizedonecontrolledDockerrestart; exact7containerimage/commandidentitiesandworkspace/samepinroute/searchwererecoveredbeforethealreadyapprovedretrycapacitycheck. Actualfreebecame45GiB,notapredictionfromlogicalbytes. See `evidence/P04/national-search/20261029T050741.556393Z/current-summary.json`. ThephoneFileProviderwrite/readprobesucceededlocallybutproviderstatusshowedisUploaded=falseandapro-write-licenseerror; no evidencewasmoved,andusercanceledthatpath. Inspectactualremoteuploadstatusbeforedeletinglocaldata.

**Installed CUA launcher recurrence,28October2026:** the provider's exact installed --import preload was misclassified busy. Retain first audit `evidence/maintenance/cleanup-runs/20261028T070136.690020Z/report.json`; classify only verified canonical bundled/installed/owner/regular/hash-bound launcher arguments, with changed/symlink/extra/query/nonbundled cases refused.36maintenance methods pass. Safe cache/old-generated cleanup and existing APFS byte sharing preserve all268audited inputs; receipts `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/storage-sharing-preservation.json`. Compression hold, active resources and deletion allowlist remain unchanged.

**Duplicate-audit reuse bug, 28 October 2026:** prior sharing receipts recorded
source and target, but the audit indexed only targets. Original source plus one
retained target therefore reappeared on every run; two consecutive 200-file
passes repeated all 200 exact path/hash pairs with negligible physical recovery.
Record both ends of committed sharing and select one known representative per
digest. Two tiny read-only audit regressions reproduce the old failure and prove
zero re-proposal, one-new-copy detection and retired-source handling. All 36
maintenance methods pass; first test-harness errors and actual behavioral
failures remain separate. Mutation/hash/metadata/open-file/ownership fences are
unchanged. The user canceled the hourly task; it was deleted, not rescheduled.
Evidence: `evidence/maintenance/manual-prune-review/20261027T202236.644444Z/`.

**Evidence growth recurrence, 27 October 2026:** phone-preview-checks grew to
28.71 GiB logical, with 19.80 GiB modified today. The recorder stores response
bodies as both text/base64 and report attachments produce further copies.
Preserve required original evidence; use exact-byte APFS sharing and the
existing guarded cache policy instead of deleting directories by size. The
user-requested pass recovers an observed 15.82 GiB, verifies all 989 target
hashes/separate inodes, 25 originals and 355 unchanged canonical manifests.
Real test activity defers further retirement; metadata/open-file refusals stay.
Evidence: `evidence/maintenance/storage-growth-review/20261027T135027.615123Z/`.
Future recorder storage changes must retain every unique response/header/hash
and failure observation and verify readers before changing the evidence format.

**Independent-client recurrence,27October2026:** the older runner used raw subprocess waits without a TERM handler. It now reuses owned_process supervision and full Go input closure. Actual TERM at the Chromium barrier removes both owned Martin containers and every recorded host listener while preserving pre-existing containers: `evidence/P06/independent-cancellation/20261027T094433.643269Z/report.json`. The expected failed child remains retained; it is not feature acceptance. Fresh normal-path verification is separate.

**Successful-build retirement, 27 October 2026:** the user requested deletion
after reviewing the disk breakdown. Preserve current canonical references,
failed/unfinished outputs and latest owner runtimes; require a unique completed
successful receipt and exact recorded/current executable hash before unlinking
an old generated file. Historical scalar hash fields initially caused a
pre-deletion AttributeError; refuse unknown shapes rather than assuming a map.
The added regression and all 34 maintenance methods pass. Active runners defer
the operation and both maintenance locks serialize it with hourly upkeep.
All 1,386 exact reviewed files are removed, with logical/physical observations
separate. Receipts, source/original verification and pre-existing stopped
board/phone state: `evidence/maintenance/build-retirement-review/20261027T070411.904813Z/`.
The initial preservation oracle incorrectly required equality of the global
container list while other acceptance work added fixtures. Require every
pre-existing resource to remain and report independent additions separately;
retain the initial failed check. A transient 503 readiness observation recovered
on a fresh probe without intervention; retain it without inventing its cause.

**OG17 recurrence, 27 October 2026:** the analysis runner now reuses the owned
process-group supervisor, records resource creation attempts before creation,
and handles TERM/INT through its existing owner-checked teardown. Actual native
SIGTERM verification passes in
`evidence/P12/analysis-cancellation/20261027T004033.382258Z/report.json`; the expected
failed child and all pre-existing containers are retained. Source snapshots use
inert suffixes; first failures and successful/failed proof bytes remain.

**Regional lifecycle recurrence, 26 October 2026:** the actual restart drill at
`evidence/P13/regional-functional/20261026T080535.884036Z` refused a recently
released loopback port. An ownership-preserving SO_REUSEADDR probe permits
TIME_WAIT while still rejecting an occupied listener; the current same-pin
restart/outage proof passes at `20261026T081129.396771Z`. Serialize lifecycle
commands, recheck exact process/label identity and restore intentionally stopped
services in test-finally cleanup. Preserve first failures and persistent data.


**Observed, OG04, 26 October 2026:** the Mac had ~13 GiB free and ~19 GiB swap
on 16 GiB RAM. Two private controls fixtures survived 41 hours after interruption
without a final receipt; 86 successful hygiene exports occupied ~4.6 GiB. The
cleanup audit also refused the entire Go cache because it held two canonical
proof inputs, leaving unrelated disposable entries pinned. Active Food Delivery
Java jobs were separately observed and explicitly left running by the user;
these observations do not establish a MapsService application request-path leak.

**Fix and prevention:** use the existing owned process-group supervisor and
TERM/INT handler so cancellation reaches fixture teardown. Delete a successful
verified hygiene export at completion, retaining its checksum/inspection/logs;
keep failed/interrupted/changed outputs. At an idle boundary inspect exact old
owned fixture labels/runtime/protection before graceful stop/removal. Preserve
individual proof-referenced cache files and parents while removing unrelated
cache entries. Successful old exports require passed receipts, exact current
hashes, no canonical/mount/open references and no symlinks. Never global-prune
Docker, erase evidence or interrupt other projects to relieve pressure.

**Verification:** existing maintenance/foundation suites include the new
selection/refusal cases and actual TERM/finally child teardown. The five-case
native hygiene run `evidence/P03/repository-hygiene/20261026T062713.514412Z/report.json`
passes and its successful export is absent. The final-source native run at
`evidence/P03/repository-hygiene/20261026T063917.898089Z/report.json` also passes
after closing the daemon-create/CLI-return cancellation interval. First audit failure, baseline host
metrics, exact commands, cleanup receipts and preservation checks belong to
`evidence/maintenance/performance-review/20261026T061650.488330Z/` and OG04's
implementation record. No original scenario/unit/production gate is promoted.


## CP-034: Clear service failure state only after verified recovery

**Routing error-presentation recurrence,29October2026:** the public release client
throws a typed failure before the direction JSON error mapper runs, exposing raw
`RELEASE_UNAVAILABLE` to the user. The new reproducing adapter test retains that
first failure. Translate known typed release errors at the routing boundary while
preserving cancellation, immutable pins and existing recovery authority; verify
readable outage text, unchanged inputs and a real successful retry in the owning
rendered journey. Evidence:
`evidence/P09/route-recovery-automation/20261029T093428.015249Z/`.

**Observed, OG07, 26 October 2026:** visual review of the passing regional journey
showed a global service-failure banner alongside successful directions after a
retry. The public client notified failures but had no recovery notification.
Track the failed service set; clear the banner only when each failed service
returns a successful response on the same immutable pin. Other-service success,
cancellation and domain errors cannot clear it. Extend the existing release
model and regional journey; do not inject application state. Current four-cell
proof and screenshots: `evidence/P13/regional-functional/20261026T083450.283374Z/report.json`.


## CP-035: Scope standalone TypeScript as a module

**Observed, 26 October 2026:** the new dashboard entry point had no import/export,
so TypeScript treated `escape`, `status` and `focus` as global declarations that
collided with DOM globals. The first typecheck correctly refused compilation.
**Fix/prevention:** declare the standalone entry point as an ES module (`export
{}`) and keep pinned strict compilation. Browser runtime delivery remains a
module script. The final compiler/build, five Go race and three rendered browser
cells pass at `evidence/P03/work-dashboard/20261026T095627.896078Z/report.json`. This is supporting
OG04 tooling, not product/unit completion.
## CP-036: Reconstruct retention from durable publication

**CP-001/023/036 collector-clock recurrence, OG07, 30 October 2026:** the first physical collector passed its dry/actual cutoff and deletion checks, then correctly refused a rollback call whose frozen as-of preceded the new publication. Preserve `evidence/P13/releases-native/20261029T214556.858480Z/report.json`. Use current database time after a new rollback event; retain a distinct `decision_clock_invalid` refusal for stale decisions. Do not make the journal accept future publication events or advance an eligibility clock. The corrected first complete procedure passes at `evidence/P13/releases-native/20261029T214945.665528Z/report.json`; later guard/restart changes require their own exact-current receipt.


**Managed retained restart review,29October2026:** selecting the active bundle from
`retained` could leave the explicit original primary unwarmed after restart.
Preserve its exact v2 release identity as an additional configured bundle, refuse
a shadowing retained key, and check old/current native URLs after an actual durable
switch and same-config process restart. Relocate a separately hash-pinned runtime
recipe instead of rewriting sealed graph bytes. Owning evidence: `evidence/P13/managed-retained-host/20261029T170326.823641Z/`.

**Observed, OG07, 26 October 2026:** the old pool only remembered whether a set
had served and when a process observed its replacement. The new restart test
against the exact old source fails with `old pin not reconstructed` at
`evidence/P13/durable-retention-development/20261026T101627.901772Z/old-source-control.json`.
Warming an old set in a fresh process cannot reconstruct its serving history.
Starting a new local window on a delayed observation can also extend retirement.

**Fix/prevention:** derive publication eligibility and remaining retention from
the durable publish/revert journal, database clock and exact candidate review
generation. Validate pointer/journal consistency and fail closed on corrupt or
unavailable history. Select the complete active bundle by hash on restart; do not
keep using the old bundle's primary paths after a live switch. Prewarm is distinct
from publication. Keep native I/O outside the manager lock and active callbacks
counted through drain. Preserve the unknown-pin reload contract and safe logs.

**Verification:** current root/subpath startup/native/browser runs
`evidence/P13/release-composition-runs/20261026T103225.170762Z/report.json` and
`evidence/P13/release-composition-runs/20261026T103500.488571Z/report.json` pass
prewarm/live switch, all four old-service pins, repeated real process restart,
expiry, conflicting journal revisions, readmission fence and explicit revert.
The two sets use identical native component bytes with different complete hashes;
changed-graph path evidence remains with the existing G1/G2 fixture. Physical GC,
source/production/operator and complete original acceptance remain open.


**CP-036 retirement follow-up, 26 October 2026:** final source review found
expiry lookup and resource retirement separated by a publication race window.
`Store.WhileRetirable` now retains the existing publication singleton shared lock
through the trusted bounded local drain/close callback; active or retained sets
cannot reach it. Durable registries without an atomic retirement fence refuse
retirement rather than using an unsafe expiry snapshot. The native fixture holds
that callback, observes a real publisher SQL blocker, cancels the attempted
publication and independently checks an unchanged pointer/revision. This is a
source-review correction; no unobserved production failure is asserted. Current
native/browser/shared evidence is named by the final ready-35 session receipt.

## CP-037: Separate prerequisite readiness from remaining work

**Java branch workflow, 14 November 2026:** check the current contract on the
authorized branch before treating a Java dependency as blocked. If a procedure
requires a cross-repo fix, implement and test it there, and submit the exact
commits with detailed PR conversation notes for Java review. Continue ready
Maps work. See the [branch workflow](../implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md).

**Stale implementation notes,3November2026:** three current private-overlay rows
still said 'not started' although their owning OG10 record and current adapter
show implemented isolated native/browser behavior. Correct the current projection
from the owning code/receipts; preserve frozen history and original private
acceptance. Missing actual Java principal/product mounting is an integration
gap, not permission to rebuild the existing adapter or repeat passing suites.
Evidence: `evidence/acceptance/pending-procedure-resumption/20261103T054837.329526Z/implementation-note-correction.json`. The38remaining
procedures are acceptance outcomes, not38dependency-readycodingtasks.

**3November2026 — unready nine selection:** the agent selected all nine without
direct identity calls even though four long runs were explicitly deferred and
final dossier/operator procedures had indirect identity completion dependencies.
It then stopped at supporting QA/audit checks. This did not deliver the requested
originals. Before committing to a delivery, distinguish executable original
criteria from independent preparation, prove actual blockers and complete ready
agent work. Full19312polygon/56901pair review found5concrete source overlaps;
no new original acceptance was invented. Corrected selection and exact evidence:
`evidence/acceptance/independent-nine/20261103T034933.394320Z/selection-correction.json`.


**Provided source versus agent verification, OG02/OG11/OG14, 3 November2026:**
the user had already provided the postal download origin, exact distributor
version and Department-of-Posts metadata/directory. Asking for “source
confirmation” again conflated those supplied facts with unresolved upstream
authority/terms/quality review. Read the actual confirmation/receipt before
requesting anything; mark provision separately from validation/admission and
assign derivable reference work to the agent. Compute polygon relations from
the selected geometry and prepare source-backed route examples without asking
the user to invent expected answers. Existing26October confirmation and
3November mathematical results are reconciled at
`evidence/acceptance/source-reference-math/20261103T005959.348378Z/prior-confirmation-reconciliation.json`.
This corrects task ownership/communication, without promoting source rights,
complete India acceptance or production gates.

The3November user correction is also explicit inAGENTS.md; start with
`docs/development/INPUT-DECISIONS.md` to locate the exact supplied receipts.

Before asking the user for another project input, apply this evidence check:

1. Locate and cite the relevant prior receipt, decision and current owner record;
   do not decide from a missing planned filename or a stale blocker summary.
2. Classify the gap as supplied information, agent verification/calculation,
   an actual user decision, or an unavailable third-party fact. Keep provision
   and admission in separate fields.
3. Perform the authorised agent work first and reuse existing exact evidence.
   Reference-case preparation belongs to the agent when it can be derived from
   available data; no user-authored expected answers are required by default.
4. Ask only for the unresolved item the user can supply or decide. State what
   is already known, the exact unknown, completed checks and why user input is
   necessary. Never re-request an approval already valid for the same scope.

This is a mandatory workflow prevention check under the existing AGENTS.md
common-pitfalls rule, not an automated validator or a new source-admission gate.

**Source-receipt distinction, 30 October 2026:** the original-18 continuation initially described the DEM gate as no prepared candidate, although OG16 retained a 28 October 41,962,096-byte Copernicus sample and conversion/pixel proof. Inspect the owning implementation/checklist and hash the retained original before requesting another source. “Not admitted” does not mean “not received.” Current review reuses those bytes and records unresolved local epoch/fill/NoData/source-use checks, without promoting conversion into admission. Evidence: `evidence/acceptance/next18/20261030T040914.109098Z/dem-source-review/review.json`.

**Batch-boundary correction,29October2026:** several prerequisite-native checkpoints left the same original P13-T026 procedure open. User required fixing execution batching. Name complete original procedures and all remaining assertions before coding, continue ready work through their closure, share expensive gates after related changes, and treat component success as an internal checkpoint. The new read-only acceptance guard refuses a finish claim for partial rows, missing/hash-invalid receipts or inconsistent counts; the campaign requires explicit affected suites/full-run reason. Nine foundation contracts verify the boundary. Evidence: `evidence/planning/acceptance-batching/20261029T173816.474225Z/preflight.json`; current delivery contract: `execution/CURRENT-BATCH.json`.

**Acceptance evidence recurrence, 14 November 2026:** Run the batch finish
guard after examining how each scenario result is derived. It audits ledger
rows and receipt digests. Review needs to trace each claimed result to the
actual state change or observation. A tile HTTP refusal times server
authorization. Private overlay clearing requires an observation of the
previously warmed renderer. A job table snapshot shows stored state. Durable
audit needs a separately persisted event correlated to actor, job and revision.
Keep the submitted reports as historical evidence and use distinct receipts for
the corrected observations. See [PR #17 review](../../execution/maps-priority/pr-17-review/DECISIONS.md).

**Delivery-row recurrence,29October2026:** updating a latest engineering checkpoint left the current P13-T026 row and older checklist text claiming that verified composed/retained startup was unfinished. Reconcile the scenario row, checklist and current remaining projection together; preserve historical queues and counts until the complete original procedure passes. Evidence: `evidence/acceptance/maps93/acceptance-status-review/20261029T173037.030381Z/report.json`.

**Observed, OG04, 26 October 2026:** after the independent engineering review,
the board still displayed 35 Can progress items because it only checked ready
prerequisites and ignored the completed review. Users reasonably read it as
35 remaining engineering tasks. **Fix/prevention:** use explicit per-item
reviewed-scope completion plus its passed receipt, show remaining acceptance
requirements alongside it, and preserve original status/dependencies/scenarios.
Fingerprint/cache all new review sources, reject invalid/stale completion
records, and distinguish current results from accumulated historical notes.
**Verification:** six focused race methods and three existing browser cells pass
at `evidence/P03/work-dashboard/20261026T123952.405426Z/report.json`; live 35/0/35
metrics, served assets and original-state preservation are retained in
`evidence/P03/work-dashboard-review/20261026T123706.640352Z/`.

**Remaining-work recurrence, OG04, 26 October 2026:** the replacement
“Engineering remaining: 0” card excluded all scoped-review rows and the model
never read owner checklists. The user correctly reported unfinished checklist
work. The audit independently matches 69 open original package statuses to all
69 unchecked package headings, plus 909 unchecked entries across 35 owners.
Those entries include implementation, validation, repeated gates and older
compound notes superseded in part by later evidence. **Prevention:** show
original open totals independently of ready scheduling and scoped review; read
each owner checklist once, retain sections/lines/wrapped obligations and source
links, fingerprint checklist-only changes, and report unavailable source rather
than zero. Never infer all reviewed-row remainder is human-only acceptance or
clear a checkbox from a bounded proof. Release inactive large view DOM and
reconstruct it from the same source snapshot; preserve inventories, state,
rendered assertions, timeouts and all first failures. Baseline audit and exact
source/package reconciliation: `evidence/P03/dashboard-checklist-reconciliation/20261026T162502.008814Z/`.
Final verification: `evidence/P03/work-dashboard/20261026T165957.603089Z/report.json` passes eight race methods and all seven selected browser cells, strict build/contracts/repository checks; original status and checkbox preservation remain separate.

**Checklist completion reconciliation, OG04, 26 October 2026:** dated
unchecked next steps and repeated scope warnings remained after later bounded
work passed. Review every old entry against its owning plan/validation/current
record and the actual receipt; check completed steps only within that proof's
scope, split mixed done/pending obligations, and retain full original scenarios.
Keep the exact baseline and an entry-by-entry decision ledger. Repeated scope
limits may become notes only when their original pending acceptance target
remains explicit. A verifier caught OG09's note pointing to an already-checked
public-only review; link its nine unchecked full scenarios instead. Preserve
completed OG01 untouched (the first apply preflight refused a generic edit).
No unit lessons or package/source/production completion follows from cleanup
of checklist wording. Current 62 completed / 43 split / 20 scope notes leave
827 unchecked; verification: `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`.

**CP-013 WebKit replay recurrence, 26 October 2026:** the actual HTTPS attribution
bytes/header passed direct WebKit fetch, while the route.fulfill recorder dropped
charset through its native MIME override. Retain the first five-profile run
`evidence/P13/phone-preview-checks/20261026T144803.423158Z/report.json` (three pass,
one fail, one not run). Use direct continued browser requests plus bounded response
observation for this real HTTPS preview; keep strict product MIME/hash checks,
credential/pin/origin assertions and original failure artifacts. Attach large
network evidence by file path so JSON reporting does not inline duplicate payloads.

**CP-006 preservation audit recurrence, 26 October 2026:** the first
`evidence/P13/regional-history/20261026T144646.130626Z/report.json` refused because
an owning implementation record changed during hashing. It applied no canonical
rewrite. Freeze source/records during preservation, then run a fresh audit; keep
historical source hashes and commands unchanged rather than relabeling old proof.

## CP-038: Separate map overlays from page banners

**Observed, OG25/OG04, 26 October 2026:** WebKit iPhone emulation measured a
390-pixel viewport and 398-pixel document after rotation. The top release banner
reused map-notice outside .workspace, inherited left:8px, and did not inherit the
workspace width constraint. Bounded waiting confirmed the overflow persisted.
**Fix/prevention:** use a separate release-notice class with automatic offsets,
margin and wrapping. Keep map-overlay positioning, controls, text, strict width
assertions and asset/identity contracts unchanged. **Verification:** all five
current HTTPS desktop/Android/iPhone/tablet journeys pass at
`evidence/P13/phone-preview-checks/20261026T152707.364258Z/report.json`.
The actual measurement, failed attempts and shared-source scope are retained in
`evidence/P03/source-phone-board/20261026T143650.513292Z/`. Physical Safari/GPS/
VoiceOver remain separately unaccepted.


## CP-039: Check location against map coverage

**Actual regional search selection, OG15, 2 November2026:** [first edge-centering failure](../../evidence/acceptance/local-search-source/20261102T144042.512580Z/persistent-transport-run/browser-root/playwright.json) records a valid hospital point12.9235041N displayed at12.929620N because maxBounds constrained the entire viewport. The pinned MapLibre public transformConstrain callback now clamps only the actual regional centre to source bounds; synthetic/national constraints remain as before. [Both-path reviewed selections](../../evidence/acceptance/local-search-source/20261102T144042.512580Z/edge-selection-fix/report.json) verify source geometry, non-first identity, exact centre and outside-centre rejection for four approved cases. No data coverage is expanded.


**Observed, OG09, 26 October 2026:** a fresh browser fix outside the bounded
Bengaluru preview created a marker thousands of pixels outside the map while
maxBounds clamped the camera. The status incorrectly said Location shown.
Existing tests asserted marker existence, which did not prove visibility.
**Fix/prevention:** inspect configured map bounds before adding the marker or
moving the view; give an explicit outside-coverage message and keep sharing
paused. Assert an inside marker lies within map/viewport geometry and outside
fixes produce no off-screen marker, without collecting the user’s location.
Owned diagnostic positions, earlier failures and the scoped verification record
are retained under `evidence/P13/runtime-restoration/20261026T162153.935039Z/`
and in OG09 implementation.md. Physical sensor acceptance stays separate.


**CP-039 verification, 26 October 2026:** five current local profiles pass via two selective receipts, plus one actual HTTPS iPhone-emulation location check. The ordinary Firefox regional journey retains complete byte/hash/pin/recovery checks. Exact receipts and retained earlier failures: `evidence/P13/runtime-restoration/20261026T162153.935039Z/closeout.json`.


**CP-033 recurrence, 26 October 2026:** retained phone and dashboard supervisors initially blocked cleanup as generic Python jobs. Require exact serve-only arguments, fresh registry heartbeat, child PID/parent and fixed non-cache runtime command; never exempt arbitrary jobs. Current audit finds ~19.8 GiB of duplicate build/evidence bytes. Guarded APFS sharing preserves all bytes/paths and independently verifies 1,467 target hashes; metadata mismatches and transient process visibility remain refusals, not weakened guards. The coordinator records busy/incomplete inspection as deferred and retains original child receipts. An hourly user-authorized Codex heartbeat now checks the 25 GiB threshold; it is separate from a universal session-end hook. Exact observed recovery, current tests and preservation: `evidence/maintenance/low-space-review/20261026T172000Z/report.json`.


## CP-040: Verify controls in the owning native computation

**Observed, OG17, 27 October 2026:** a shared protobuf request correctly carried
an approved polygon, but the pinned HMM matcher returned the excluded path.
First failure: `evidence/P12/analysis-runs/20261026T200348.285814Z/report.json`.
The corrected API and direct matching gate refuse active control policies before
native work. Empty-policy matching retains its approximate/no-durable-binding
semantics. Routing support cannot be inferred to apply to HMM matching.

A later controlled truck isochrone expanded a low-clearance initial edge despite
the approved height, retained in
`evidence/P12/analysis-runs/20261027T003614.157115Z/report.json`.
Keep the control in both native requests and recheck the source maxheight of
every expanded edge before contour certification. Over-height traversal fails
with an access error; unknown source height units fail proof. A compatible
network still succeeds. Polygon exclusion and preference expansion-order
assertions use independent authored geometry. The OG17 implementation record
owns the final current proof. No engine-wide/source/India legality is inferred.

**Prevention:** inspect the actual pinned operation, retain request/response
bytes, assert native geometric/cost effects independently, compare expansion
and contour policies, and preserve hard source/access/coverage postconditions.
Do not enable capabilities merely because a protobuf field was accepted.

**CP-013 owning-runner recurrence, 27 October2026:** a new in-flight native
restart drill initially added marker handling to an unused helper; the actual
fixture-readiness loop never processed it, so restart correctly timed out.
Retain `evidence/P09/directions-runs/20261027T103034.007858Z/report.json`.
Trace the invoked lifecycle path before extending a similarly named helper.
The corrected actual loop records both owned engine controls and requires graph
readiness before recovered routes. Current native proof
`20261027T103158.551893Z` passes; no application failure cause is inferred.

**CP-013 runtime-role recurrence, 27 October2026:** a newly named browser child
inherited the fixture's Linux/CGO-disabled compile environment because host
selection matched only the old exact stage name. The first child correctly
refused Go race before browser execution. Retain
`evidence/P08/editor-browser-runs/20261027T115419.732361Z/report.json`.
The saved-area runner now selects host execution explicitly for either browser
child, independently of log labels. No test bound or browser assertion is removed.


**CP-014 recurrence, 27 October2026:** a new regional POI assertion read Playwright response.json after awaiting the button action. Android lost the volatile response body even though actual rendering/source lookup succeeded. Retain phone-preview-checks/20261027T124453.802439Z; reuse the existing workspace immediate isolated-forwarder raw-body recorder and settleAudit, rather than rereading browser response bodies. Five-profile124809 passes.

**CP-002/012 observation, 27 October2026:** viewport-specific starting zoom and unfinished animations made a test assume a POI label was rendered. Wait for actual camera zoom after each ordinary control, then inspect real rendered membership; preserve first failures123743/123941/124214. Repeated identical location messages also failed to distinguish invocations: clear old status and require enabled controls per fixture variant. Location125326 passes all five profiles; no application state is injected.


**CP-013 fixture-ownership recurrence, 27 October2026:** the new native PATCH observation wrote to a guessed /results path while the area revision runner had no output mount. First130620failed after actual428; subsequent stateful tests cascaded. The owner now creates/mounts its ownresults directory. Real lock-test transactions also deferrollback before assertions, preventing a failed assertion from retaining its lock into later tests. Current131926passes native/restart.

**CP-023 timeout-cause recurrence, 27 October2026:** a real rowlock deadline reached the area replacement transport as maskedauthority unavailable; first130837returned503. The boundary now uses its observed requestcontextdeadline to return504AREA_TIMEOUT and safe area_revision_write correlation/stage diagnostics. Current131926proves exact priorrevision/document/history/audit/outbox unchanged. Addeddiagnosticcoverage initially retained a stale29-linecount; update complete28-stage/30-linematrix, retainfirstfailure and passing batch07-http-race. No rawSQL/geometry/identity/errorstring addedtologs.

**CP-008 build-budget observation, 27 October2026:** after audited disposablecachecleanup, the area unit wrapper ended61.8s with PermissionError during processsupervision. ExactOScauseunknown; no lingeringownedGo child found. Retain131624. Separate boundedcoldcompileallowance180s from explicitGo test-runtime45s and unchanged5s geometryrequestlimits; newOSErrorreceipts record safename/errno/underlyingexceptionclass. Current131926passes; no relaxed productdeadline or hostcapacityclaim.


### Native continuation — 27 October2026
CP-013 recurrence, OG07,27October2026: corruption helper reused before for checksum, overwriting Docker inventory. Native assertions passed but preservation refused (pool-native/20261027T152913.903420Z). Actual inventory proves all5 prior IDs remained. Separate preexisting_ids/original_sha256 locals retain strict subset guard; fresh153527 passes. No unrelated removal inferred.


**CP-013 native storage recurrence, OG06, 28 October2026:** job160613 passed the new process-kill/source checks but original receipt stability observed a later JOB_BUSY event after a successful event on host-bound state. Exact host locking cause remains unknown. The fixture now uses an owned labelled Linux state volume, exports every history before owner-checked deletion, and retains the unchanged strict assertion;161043 passes. Do not infer host-bind safety from this Linux result.

**CP-026 relative asset URL recurrence, OG07, 28 October2026:** extended standalone glyph rendering at pool-browser192434 produced RELEASE_CONTEXT_MISMATCH because the example compared unresolved relative asset URLs with a different URL form. Normalize both to absolute URLs against the fixed page origin before the same strict pinned-prefix check. Retain the failed trace; require actual glyph/sprite fetch and original credential observations in the fresh run. No prefix/origin relaxation is authorized.


**CP-013 generated-cache fixture recurrence, 28 October 2026:** the first release GC fixture used Go TempDir under a read-only container `/tmp` (`evidence/P13/releases-native/20261027T205804.176706Z/native-integration.stdout`). Use the existing writable owned `/proof` mount as TMPDIR and retain TempDir cleanup; do not weaken the container read-only boundary or add a broad writable mount. The initial failure and separate retry remain retained.


**CP-015 generated-cache operator-lock recurrence, 28 October 2026:** the domain role could not take a table-level SHARE lock although it can lock selected artifact rows. Retain `evidence/P13/releases-native/20261027T205954.482670Z/`. Supply a separate operator connection for this unmounted collector, and explicitly prove the normal domain role is still denied; no grants were widened. Current17-inventory native/restart proof is `20261027T210200.435715Z`.

**CP-002 generated-cache cutoff recurrence, 28 October 2026:** the mounted proof filesystem reports whole-second timestamps: requested `2026-10-27T20:02:11.879453Z`, observed `2026-10-27T20:02:11Z`. A guessed microsecond cutoff wrongly placed the intended boundary fixture below the cutoff in `20261027T210105.854739Z`. Freeze the exact observed filesystem timestamp, keep separate older/equal/newer files and retain the strict Before comparison. Current proof `evidence/P13/releases-native/20261027T210200.435715Z/native-integration.stdout` records both values; no retention boundary was relaxed.

**CP010 modal-flow recurrence, OG13,28October2026:** publication browser
023232 stopped because the open area-studio dialog intercepted a map-style
click. Reuse the existing close/reopen user flow before switching map styles;
do not use forced clicks or app-state injection. Native publication passed in
revision-runs/20261028T023209.916192Z; the parent remains failed because its
browser child failed. First screenshot/trace and subsequent verification remain
separate in the owner record.

**CP014 repair-recorder recurrence, OG13,28October2026:** saved-area shared run024041 passed15 cells, then Android lost the real repair retry body through Network.getResponseBody after the application acknowledged it. Parent saved-runs/20261028T024021.370635Z stays failed. Reuse the owning route.fetch interception to retain actual bounded preview/retry bytes before route.fulfill; keep the original lost-response abort, same key/body/preview, exact decimal/provenance/consent-count assertions and independent HTTP diagnostics. No extra lookup substitutes for the response and no application state is injected. Subsequent selective verification is recorded in OG13.

**CP013 owning-table recurrence, OG20,28October2026:** road-run025530 retained a42P01 failure because the auxiliary metadata count reused spatial metadata_objects while routing owns metadata_records. Inspect the owning migration/store before adding domain evidence queries; correct only that auxiliary oracle and keep all publication/privacy assertions. The product path was unchanged. Owner implementation records the separate retry.

**CP001 seam-pixel recurrence, OG08,28October2026:** independent-run030755 sampled polygon color where an authored diagonal road crosses the seam. Native geometry/wire checks passed and the retained screenshot shows the road. Choose independent interior polygon sample coordinates away from road/label overlays; retain exact colors and consecutive pixels. Do not call a legitimate overlaid feature a missing seam or loosen the source/pixel assertions.

**CP001 retention-inventory recurrence, OG07,28October2026:** release run033858 refused an auxiliary21-descriptor expectation because the existing fixture contains three component families (63descriptors). The inventory preserved all families correctly. Freeze the shared21baseline IDs separately, require all new alias references, and independently count the complete persisted descriptor closure. Do not narrow inventory to the active family to satisfy a count.

**CP-013 operator-path fixture recurrence, OG07,28October2026:** the first retention CLI policy unit check used macOS TempDir under `/var`, while the strict file reader requires an already canonical absolute path. It correctly rejected that symlinked root. Resolve only the owned fixture path with EvalSymlinks; preserve production symlink/noncanonical refusal. Exact failed source and output are retained in the retention continuation cli-first-unit-failure.


## CP-041: Validate filesystem input roles before traversal

**29 October 2026 operator-input recurrence:** the serving-config DSN path did not identify the separately supplied operator DSN. Protect actual command credential/config paths and their resolved aliases before any public-file hash. Retain the exact old main/retention call-path control, which fails the new owned-listener preflight contract; current overlap refusal makes zero connection attempts and keeps private canaries out of logs. Extend existing configured-role tests for regional/country/places/original source single-file roles, preserving strict budgets and all-protected semantics. Proof: `evidence/P13/native-retention-config/20261029T123447.102595Z/bound-current-proof.json`. No live credential exposure or full native collection is claimed.


**Compact-source fixture recurrence,29October2026:** strict canonical input guards correctly refused Go test temporary roots through the macOS alias. Retain `evidence/acceptance/maps93/20261029T102726.387626Z/adapter-first.json`; canonicalize only the newly owned tiny fixture directory, preserving symlink/source refusal. Focused selective retry passes place/directory/regional packages; the actual original CSV loads 165,627 rows/19,586 PINs with 230 invalid coordinate pairs explicitly unavailable.

**Source CLI fixture recurrence,29October2026:** a new sampler progress/earlystop CLI check passed its macOS `/var/folders` temporary alias to a strict canonical-path boundary. Retain `evidence/P04/national-routing/20261029T003143.088100Z/stage-isolation-development/source-telemetry-models.json`; canonicalize only the owned fixture root, preserving the production symlink/output refusal. The affected3method retry passes with real tiny CLI progress/final pins and no source reparse.

**Dropped-capability fixture recurrence,29October2026:** after CHOWN changes ownership toPG UID100/group20, a root process without DAC_OVERRIDE/FOWNER cannot freely traverse the path or signal UID100children. Restore failure `evidence/P04/national-search-native/20261029T011731.266415Z` retains the observed permission error; later source-canary failure retains cross-UID signal denial. Set root entry GID20, chmod while still owner, keep PostgreSQL allow-group-access, and send signals as the actual child owner. No DAC_OVERRIDE/FOWNER/KILL capability is added. Final native restore `20261029T011853.842890Z` passes; import/quota/cancel receipts remain separate.

**Observed, OG07 source review, 28 October 2026:** the first configured native
inventory implementation sent both directory and single-file inputs through
the same recursive walker. A profile-corpus path replaced by a directory could
therefore include its private siblings. A filesystem-root directory also needs
explicit refusal before a trailing-separator prefix check can be trusted. These
were pre-release source defects; no production read or deletion is claimed.

**Fix/prevention:** require regular-file type for single-file roles before
traversal, refuse the filesystem root, check all configured DSN/key/control-DB
paths and resolved aliases for overlap, and refuse symlinks/hardlinks/nested
mounts. Recheck shared file identity before reusing its hash and root identity
after inspection. Keep immutable-input and unverified exclusive-ownership limits
explicit; a configured input is always protected and never deletion eligibility.

**Verification:** `TestNativeInventoryUnsafeInputsAndSafeDiagnostics` reproduces
the private-directory and root-role cases, checks links/cancellation and safe
logs, and verifies retained input bytes. Shared-reference, inclusive byte/file
budgets and capacity tests remain distinct. Current release/operator native proof:
`evidence/P13/releases-native/20261028T042300.894055Z/report.json`; shared CI and
final complete integrity are linked from the current delivery handoff.

## 28 October 2026 — national-worker recurrences (CP-001/002/023/028/033)

**2 November2026 representation recurrence:** the selected-polygon guard included
boundaries even when only a line was consumed; the outer catch dropped the whole
feature. Actual tiny boundary-only native build reproduces UnsupportedPolygon.
Profile5separates line/area validation and records explicit per-layer omissions,
with strict rejection and legacy whole-feature exclusion retained across Go and
archiveQA. All14nativevariants/9archives and2real-archive refusal mutations pass
at `evidence/P04/india-display-repair/20261102T082046.173078Z`. A future country rebuild must measure actual restored IDs;1264tagged
boundary-only candidates are not a recovery count. Only identity/gateway Java
remains with the other agent under the user's2November clarification.


CP-001/002: Validate polygon geometry only for actually selected display features; independently exercise both invalid closed ways and multipolygon assembly exceptions. The first country source exposed unselected checks and a second native relation exposed an uncaught no-rings GeometryException. Keep unexpected exceptions fatal; record exact skipped OSM IDs before any display emission under explicitly approved omission policy. Seven corrected native variants pass in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-memory-native.json`; originals and every failed attempt remain.

CP-023: A bare native exit137/Killed is not enough to diagnose memory. The actual owned container emitted Docker OOM and cgroup memory.peak reached4294967296bytes. Preserve finite native exit/OOM fields and cgroup events before exact owned cleanup; do not copy arbitrary Docker Error strings into public logs. Lower native heap/concurrency within reviewed caps rather than inventing completion or increasing limits. See `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-memory-diagnosis.json`.

CP-028/033: Verify the actual Martin tile after native catalogue readiness; Go listener readiness alone cannot prove dependency readiness. Docker Desktop's internal-only bridge prevented this fixture's published loopback reachability; an owned ordinary bridge plus loopback-only publishing passed catalogue/native tile identity. Local Docker logging needs compress=false when max-file=1. Retain first startup failures, bounded native logs and exact resource labels. A refused sandbox ps means cleanup must obtain process permission before stopping an owned PID; never stop by a stale PID alone. Current tiny lifecycle proof `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/preview-native-logged/report.json`.

**CP-007 recurrence,28October2026:** changing OG16plan/checklist/validation left the scenario-coverage source hashes stale; the75-checkplan failed exactly that check. Preserve `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/plan-before-coverage-refresh.failed.snapshot`. Regenerate `build_scenario_coverage.py` before `validate_plan.py`; corrected75checks pass with unchanged scenario statuses.

**CP-013/023 national SQLite recurrence,28October2026:** country encoding continued toOOM after reducing heap and splitting JVMs. Actual pinned SQLite writer defaults to1,000,000cache pages outside heap; explicit cache_size=-65536 and temp_store=FILE passed tiny decoded equivalence and the259.46s country encode. Capture native memory.peak/events and distinguishOOM from the separate agent-deadline timeout. Native peak still reached4GiB; do not claim lower than the cgroup cap. Evidence `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-sqlite-15min-command.json` and current native logs.

**CP-013 country font recurrence,28October2026:** pinned Martin composite punctuation output contained211records/186uniqueIDs across3fallback fonts. Every bitmap was valid; relaxing whitespace validation would have concealed the actual issue. Read the fixed3fonts separately under one aggregate1MiBbudget, reject duplicate IDs within each font, and merge first available glyph in declared order. Independent comparison checks every returned glyph byte for Latin256-511 and punctuation8192-8447; `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/actual-font-fallback/report.json`. Keep immutable font hashes, finite queue/deadline and no-credential/source restrictions.

**CP-010/012/026 country presentation recurrence,28October2026:** old ready/network state raced a coordinate jump; wait for independent expectedz14XYZ response before readiness. A wrapping View label included option text; use explicit for/label Map view without weakening exact locator. Visual review caught synthetic fixture attribution and maxBounds zoom clamping despite successfulHTTP. Adapt only country styles, remove whole-viewport containment to fit the full extent, and inspect India/city screenshots. Current final journey29tiles/Streets/Dark/home passes in15.147s; `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/country-browser-final/report.json`. Earlier four browser failures and source/runtime snapshots remain retained; no basemap rebuild or full coverage claim.

**CP-009/013 final country continuation,28October2026:** TypeScript rejects spreading style metadata because its pinned type is unknown; use explicit country/schema metadata and refresh only the affected web/guard gates, preserving the failed full campaign. Final source closure is531files; `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/shared-ci-effective.json` maps all13gates. One preview restart failed with an unclassifiedOSError before any command; bothports were free at the later observation and an unchanged-source retry succeeds. Preserve the unknown rather than call it an observed port conflict. Final17.353s rendered proof is `country-browser-typed-final/report.json`.

**CP-006/012/026 country workspace recurrence,29October2026:** a separately rendered country preview did not connect the actual feature workspace, whose map/search/graph pin still owned Bengaluru. Compose a separate explicitly pinned country display namespace; preserve regional service pins/coverage and suppress mismatched canonical lookup. Verify real country tile bytes and ordinary region/country switching, restored route overlays, source identity and public-view coverage. All8current root/subpath cases pass at `evidence/P13/regional-functional/20261028T163353.962334Z/report.json`; existing caps and original acceptance stay unchanged.

**CP-014/018 report-size recurrence,29October2026:** all4first root cases passed but JSONreporter aggregated inline binary/text network attachments into Invalidstringlength. Preserve first parentfailure/JUnit/screenshots. Always attach full network JSON by file, retaining all body/hash/header/assertions. Current8cells package successfully in198.303s. Exact case discovery was reconciled after this run; the runner now freezes/verifies existing helper identities before future runs. Do not silently claim a before-run inventory or rerun unchanged expensive journeys solely to relabel their chronology. `evidence/P13/country-workspace/20261028T160000.460869Z/case-inventory-reconciliation.json`.

**CP-008 preservation cost,29October2026:** full414proof preservation took590.128s and changed207paths without any product rerun. Reuse its exact old-byte snapshots and run final execution integrity once after grouped edits; do not repeat full preservation per scenario or metadata note. `evidence/P13/regional-history/20261028T163339.791683Z/report.json`.

**CP-001/018 routing fault-oracle recurrence,29October2026:** the first country-worker native suite passed9basemap controls and actual tiny graph/fourprofile routes, then erroneously invoked the success-only route oracle on quota/cancel outputs. Retain `evidence/P04/national-routing/20261029T003143.088100Z/native-first.json`; fault outputs are deliberately incomplete. Run the route oracle only after successful graph sealing, keep quota/actual-start-cancel assertions and exact-owned cleanup. Selective3case routing retry passes18.212s, allfourroutes195mwithin independent190–201mbounds; no India/corpus acceptance inferred. Current13CI passes at `evidence/P03/ci-runs/20261029T004251.909554Z/report.json`.


**CP-013 receipt-schema recurrence, OG06/OG14, 29 October 2026:** the final reuse wrapper expected a generic `passed` boolean, but the existing native routing QA receipt declares `status: passed`. Preserve `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/final-record-checks/reuse-schema-first-failure.json; inspect and require its exact `status`, zero native exit and all 16 recorded samples. The corrected wrapper passes all six metadata/record gates, including recursive integrity in 82.844 seconds. No native job, product assertion or browser journey was repeated or relaxed. Exact correction and successful report remain beside the first failure.


**CP-009/033 background-startup observation, OG04, 29 October 2026:** native event-to-cleanup passes in an isolated operator-launched fixture, while the new LaunchAgent has no heartbeat. Preserve `evidence/maintenance/build-watch-install/20261029T030602.324341Z/report.json`; own-process sample is in loader open before application code. Filtered macOS tccd logs explicitly show Documents-folder AUTHREQ_PROMPTING for this executable. Obtain the user OS permission and verify a real live heartbeat/child receipt; a registered launchd job or isolated test alone is not activation. Do not bypass TCC. Declare Docker/Python PATH explicitly in the job, and retain startup failures separately from the tested cleanup policy.


**CP-013/028 country readiness recurrence, OG14/OG07,29October2026:** the sealed build recipe disables verbose status, so native has_tiles is absent even while route tiles exist. Preserve `evidence/P09/country-routing-lifecycle/20261029T035403.649217Z/report.json` and first candidate failure; do not weaken readiness to listener liveness. Use a separate read-only serving config with status.allow_verbose=true and verify every other field equals the original recipe; exact source/graph bytes stay unchanged. Corrected native/candidate full-file/source-oracle checks pass.

**CP-001/002 country browser-oracle recurrence,29October2026:** an old Bengaluru-only1.29km golden does not describe a different country graph/recipe (observed1.58km). Preserve the failed browser report; do not replace its expected number with the observed result. Country journey checks the independently summed decoded geometry under a declared envelope and exact graph identity; original regional golden and16exact original-source four-city metric/way checks remain. Generic7secondmap readiness also refused a country reconstruction with33HTTP200records andzeroerrors; use the already declared45secondcountry readiness budget, without increasing route/product deadlines. Evidence `evidence/P13/regional-functional/20261029T035802.683267Z` and `20261029T035950.984964Z`. Retain the later truthful-disclosure refusal at `20261029T040355.202226Z`: preserve the existing sentence “No live traffic.” and disclose missing timezone separately instead of weakening its browser assertion.


**CP-001/002/040 national route-envelope correction,29October2026:** four-city short-route/browser passes did not cover Delhi–Bengaluru. User observation exposed actual3secondheader/64KiB/1000vertex regional limits and an owned768MiBOOM137. Keep all first attempts; country-only32kvertex/2MiB/18second limits, continuous100kmtrace chunks,1536MiB/oneCPU and reduced/cleared label reserves address the measured envelope without changing regional or source guards. A chunk endpoint is re-rounded by exactly1microdegree/0.111m: accept only onequantum/0.16m at endpoints, keep every interior exact and publish the unchanged originalgeometry. Mode-irrelevant hgv/motorcycle conditionals were also over-rejected; re-read the452flaggedoriginalways and verify mode-specific precedence rather than disabling access checks. Exact source/index/raw route/memory failures, independent tests and public-source2,172kmcase: `evidence/P09/country-workspace/20261029T034527.204772Z`. Full India quality remains separate.


**CP-023/028 Nominatim capacity recurrence, OG06/OG15, 29 October 2026:** the approved19GiBattempt stopped during node import; the separate approved32GiBretry passed the full raw-source scan but hit JOB_DISK_QUOTA while clustering place, at34,410,632,518 retained logical bytes. Neither produced an index/snapshot. Preserve both failures and distinguish the before-cleanup native running/exit0 observation from actual successful completion. Source PBF size or an early-stage plateau is not a complete import/cluster/index/dump/restore capacity measurement. Keep the existing resource guard and reserve; prepare and measure a smaller city dataset or revised full-stage plan before another operator decision. `evidence/P04/national-search/20261029T050741.556393Z/retry32-outcome.json`.

**CP-013 contract-type recurrence, OG15, 29 October 2026:** the first prepared country PIN response tried to put an unadmitted OSM-observation string in the established PostalCode source_kind enum. TypeScript refused it. Retain serving-models-first; use a separate local postcode_observation response with a source-pinned search release and explicit false official-directory/boundary/complete flags, not a fabricated postal release. Extended existing discovery checks reject certainty/source/capability skew; corrected Go race/Node/web build passes in serving-models-contract-retry. Native country activation remains unavailable.


**CP-040/018 country browser forwarding recurrence, OG14,29October2026:** the first post-import browser run stopped at the inherited Playwright API-forwarder6000mslimit on the Delhi–Bengaluru request, before the existing18second native/22second UI deadline. Product logs show context cancellation at6.02seconds; all raw browser failure artifacts remain at `evidence/P13/regional-functional/20261029T070430.819385Z`. Give only explicitly enabled country graph forwarding25000ms so the actual product deadline/assertions remain authoritative. Keep other forwarders6000ms, retries0, exact source/geometry/private-access and visible-route assertions unchanged. Run the failed/unexecuted browser matrix and shared CI separately; do not reload the unchanged app again.


**CP-010/011/018 route-control recurrence, OG14,29October2026:** the successful905muser-coordinate diagnostic called the existing helper that always checks availability first, so it did not exercise the user's disabled initial Calculate state. The panel required a manual caps fetch; editing during that fetch cancelled it and left caps=null/Calculate disabled. Preserve that successful but narrower diagnostic. Let Calculate discover capabilities itself after validating local stop/vehicle input, retain actual mode/source/release gates, and test interrupted discovery followed by a fresh click through rendered controls. Adding a blank stop clears an old route correctly but needs focused input and explicit fill/pick/calculate guidance. Extend the owning country/regional journeys for blank-stop no-request and ordered visible two-leg success; do not infer that the user failed to click a disabled control. Evidence: `evidence/P09/routing-entry-flow/20261029T082300.252635Z`.


29October2026 CP001/018/023 multi-stop continuation: first browser run passed cold/edited capability and blank-stop assertions, then refused the arbitrary roundabout-centre intermediate point. A second point on the pinned prior905mroute also refused. Retain both, not a manufactured three-stop pass. Read-only native analysis found source-denied directed edges on BOTH legs; directionAccess returned at the first denied leg, spending successive attempts on later-leg discoveries. Collect denials from every verified leg before the SAME bounded retry, preserving all source checks, maximum3attempts/64deniededges/18secondcountrydeadline. The existing Go protocol guard is extended to require exact distinct IDs from two legs, and the actual ordered three-stop rendered case remains required. Evidence `evidence/P09/routing-entry-flow/20261029T082300.252635Z/three-stop-native-diagnosis/report.json`. Fixture point origin is disclosed separately from original-source authority.


**29October2026 CP018/040 rendered wait recurrence:** retain `evidence/P13/regional-functional/20261029T083634.224140Z`: root4pass; subpathChromium2pass; Firefox country case observes the successful three-stopHTTP200near6931ms, then its generic7000msinstructions assertion ends before browser projection. The app still allowed its declared22000mscountrybudget. Wait for Directions ready under that existing stage deadline before inspecting Leg2; no product timeout or assertions/source guards change. Exact trace timings and final matrix/runtime decision are in `evidence/P09/routing-entry-flow/20261029T082300.252635Z/resume-after-interruptions-preflight.json`. Desktop interruptions stopped8810; restore the exact owned app/native resources and verify after startup without rebuilding country data.


**CP-041/018 physical-reader fixture recurrence, OG07,29October2026:** strict canonical executable checks correctly refused the Go test binary through macOS's temporary alias. Retain `evidence/P13/native-reader-leases/20261029T135111.547950Z/focused-first/report.json` and its source snapshots. Resolve only the newly owned fixture executable, preserving all serving input/control symlink/hardlink refusals. Affected actual subprocess retry passes; actual parent/action crash and tiny G1/G2shared-reader contracts also pass. Do not unlock a parent descriptor with LOCK_UN when inherited child duplicates must preserve its flock. Current14CIgates and later test-only exact-source refresh: `evidence/P13/native-reader-leases/20261029T135111.547950Z/ci-current-binding.json`. Actual external engine descriptor preservation and full physical collection remain separate open work.


**CP-001/013 actual-engine deadline recurrence, OG07,29October2026:** inherited8descriptors and native tinyroute passed, but a guessed5sStopfixture deadline refused the originalValhalla28sdrain+1sshutdown. Retain evidence/P13/native-engine-readers/20261029T142711.367914Z/report.json. Read the sealed recipe and use the existing30sdrainAPIcap, preserving source bytes/resource caps/all child-reap/listener/file assertions. Retry142807passes with28.129sdrain; do not shorten engine shutdown policy or count a stop request as a reap. Taggedvet/compile and14CIexact-source binding remain in evidence/P13/native-reader-leases/20261029T135111.547950Z/ci-current-binding.json.


### 30 October 2026 original18 checkpoint — CP-001/009/018/020/033 recurrence

The older English wrapper omitted the newer shared bbox-area oracle; reuse `scripts/discovery/bbox_oracle.py` rather than dropping its unique boundary assertions. Source fixtures now include actual authored localities and a pond, not cafe-only stand-ins for locality preconditions. Native Nominatim can return country reference data without OSM identity in sparse cells; classify only that observed fallback as no owned result, retain malformed identity refusal and never invent an address. Actual current18group proof: `evidence/P11/quality-runs/20261030T042559.381846Z/report.json`.

A graph late-readiness refusal correctly withheld native bytes, but public transport forwarded empty503; the existing releasepool transport regression now requires its established typed unavailable envelope and safe correlation. Preserve the first browser failure at `evidence/P13/release-composition-runs/20261030T041427.577677Z/report.json`. The fault controller must record an attempted stop before signal/command acknowledgement so failed probes/lost acknowledgements still trigger recovery; three distinct foundation cases cover that cleanup boundary.

Native search readiness later refused before fault injection. Cause is unproven; observed host load exceeded150withabout13GiBswap on16GiBphysicalRAM. Cancel the exact owned fixture and retain its receipt; do not weaken product limits or stop unrelated workloads. Current full original acceptance/sharedCI is unfinished. Evidence and next steps: `evidence/acceptance/next18/20261030T040914.109098Z/HANDOFF.md`.


## CP-042: Type-check browser tests as a separate project

**Pinned Node type-strip compatibility, 3 November 2026:** the TypeScript compiler
and browser build accepted a constructor parameter property, while Node24.16.0
model execution refused it withERR_UNSUPPORTED_TYPESCRIPT_SYNTAX. Use ordinary
field declaration/assignment for modules shared with the pinned strip-only model
runner. Preserve its pre-assertion refusal separately from model results; do not
change the toolchain or bypass the model gate. `evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/first-failures.json`.


**Observed, 1 November 2026:** the accounting viewport test executed successfully
but its editor displayed six missing Node declarations (`node:fs`, `Buffer` and
`process`). The E2E package had no Node types or TypeScript project. Playwright
transpiles tests without performing type checks, so its browser pass could not
catch this omission. Adding the project also exposed missing PNG declarations,
receiver/JSON callback types, DOM narrowing and a Node fixture factory shadowing
the browser `document` identifier.

**Fix/prevention:** use the pinned E2E compiler/declarations and
`npm --prefix tests/e2e run typecheck` before browser fixture runs. npm test/list
also invoke the compiler. Keep noEmit and declaration checking enabled; do not
hide diagnostics with suppression comments or skipped library checks. Existing
fixture/test assertions stay intact. Actual Playwright transform AST comparison
shows type-only changes erase; the sole fixture helper rename is explicitly
normalized and the browser callback remains unchanged. First diagnostics,
selective retries and the exact prior proof/source bytes are retained at
`evidence/P14/accounting-typecheck/20261101T045122.139774Z`. Type-check success is not a new browser/native acceptance pass.


### 1 November2026 — CP-001/006/015 failover fixture recurrence

Retain evidence/P15/failover-runs/20261101T095300-native-1,20261101T095430-native-2,20261101T100300-native-3and20261101T100510-native-4. A standby needs its authenticated exactIP/32replicationrule; a primary transaction awaiting SyncRep retains locks and primary snapshot invisibility, even after its commit WAL is durable. Use the existing actor/key advisory lock for an independent uncommitted write. Compare all original visible rows, excluding only the independently named new committed-but-unacknowledged resource exposed by promotion; validate that resource separately and keep every old row/hash intact. Atomically replace own readonly private credential files and retain no credentials. Final20261101T100740-native-5passes55tables, realSIGKILL, zeroacknowledgedloss, allthreekeyedoutcomes and uniqueevent/revision/outbox; scopedlocalproof, noJava/deployedHAacceptance.


**CP-006/018 retained fixture layout and workload recurrence, OG07, 1 November 2026:**
`evidence/P13/build-isolation-runs/20261101T110821.305080Z/report.json` retains
the first prepared-input path failure. The original logical hash keys include a
release directory, while the evidence copy is flat. Resolve that exact captured
layout and verify all ten hashes before native setup; do not reparse or weaken
identity. The retained oracle is side300/269400elements, not the runner's default
side224. Read actual parameters when reusing fixtures. The current workload
contract also explicitly says not_rated: local5rps measurements support isolation
engineering but cannot close an original requiring rated traffic. The original
remains unfinished with exact workload/adoption obligations.


**CP-006/009/018/033 security-review recurrence, OG29, 1 November 2026:** retain
`evidence/acceptance/supply-chain/20261101T115457.815110Z/first-failures.json`.
SPDX `versionInfo` can be a tag while the OCI package URL carries the immutable
digest; check exact OCI PURL, local image ID and SBOM hash. Split large public
vulnerability database acquisition from import, with official checksum and both
120-second limits retained; partial databases are not scan evidence. Finalize
all diagnostic events before computing artifact hashes. After a cold SDK race
compile timeout, reuse only terminal passing packages under exact-current inputs,
then run unfinished packages and remaining gates separately. Keep distinct
matcher occurrences, advisory/package/version counts and known reachability
limits; no missing scan or unknown severity becomes a clean result. Retain each
SDK migration stage's exact before bytes when an earlier dependency edit changed
the same file. Current source fixes and composite CI pass; full security and
native-image admission remain open.


### 1 November2026 — CP-006/008/009/018/023 native tmpfs evidence finalization

XC-T007 parent153322/child153524 executedallrequiredfault/readsteps, then optionalmissingreason lookupraisedKeyError andDockerarchiveAPI reported thetmpfsjobpathabsent despiteinside-mountnativeeventcapture. Preserve failedharnessstatuses andraw20eventJSON/source/pre-export22filehashes. Use `.get` foroptionalstatusreason; exportregularfilebytesfrominsideexactownedmount, nottheDockerarchiveview. A separatecriterionverifier recoveredall22files ONLYaftermatching everyoriginalnativeSHA256 andcheckedall102HTTPanswers/faults/55tablehashes/retry/cancel/zeroBstate. Neverreconstructunobservedfacts,waiveunknownruntimefailures, relabel failedreceipts orclaimanunexecutednative rerun. Evidence: `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/xc-import-review-final/report.json`.

SharedCI154403 retained enginejobs1scancellation andterrainactive503 timingfailures; currenttwofullpackages passserialized,allotherterminalpackagesand13gatesreusedexactsource. Causeunproven; no deadline/assertionchange andno freshfull14gateclaim. Prefer measuredhostconcurrency forheavychecks. A packageinventory fromintegration-taggedcompile includesintegration-onlyrollingapp; normalrace/defaultGo-listinventorydoesnot. Match buildtags/applicability before reuse, and useproject-localGoenvironment.


## CP-043: Advertise complete terrain tiles and retain the source halo

Observed2November2026: the first actual Bengaluru DSM browser run returned503
for edge tiles crossing the raster north bound, then cleared otherwise usable
terrain. The source correctly refused partial PNG/no-data extrapolation, but raw
sample coverage was incorrectly advertised as wholly renderable tile coverage.

`Raster.CoveredTileBounds` now computes complete coarsest-zoom tiles with the
one-pixel shading halo inside the raw source. `HTTPConfig.SampleBounds` retains
the raw halo footprint separately, validates it contains display bounds and
copies it against caller mutation. Keep no-data/coverage refusal, source fences,
resource limits and normal basemap features unchanged; do not manufacture zero
or widen coverage to hide a failure. The independent native bounds/halo test and
8finalreal-DSMbrowsercells/131072pixelsperpair pass. First failure and source/
current evidence: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z/first-real-dem-browser-failure.json`.

The actual-source browser extension also caught a local variable collision in
the mandatory E2E typecheck and an inherited synthetic-source diagnostic label.
Keep source-mode discriminators distinct from per-pixel values, and describe the
actual mounted source in diagnostics. Original failures/prior passes remain; the
correctly labelled affected matrix was refreshed without weakening assertions.


### 3 November 2026 — source-reference recurrences (CP-001/002/008/018/023/033/037)

A CAS file named `original` needs explicit PBF format; extension guessing fails.
Native parser queue bounds do not bound retained-node cardinality: broad node
extraction exceeded 1 GiB; narrow the already retained original way selection and
keep the same cap. Geographical extrema may be disconnected source corridors;
select independently connected source components before deriving a long witness.
Closed directed ways have arbitrary origins: preserve forward origin wrapping
while retaining reverse-motion refusal, tested separately. Per-reference Python
callbacks timed out on all-way incidence; bounded streaming packed/unpacked PBF
references reused the existing protobuf definitions and completed all30,101,478ways.
A source window is not a no-path oracle unless every escaping component is
excluded, including connections through non-roads. Negative native references
require positive source-aligned controls at both endpoints. Engine154/distance
refusal is not disconnected442: select a nearer independently proven component
pair for the unexecuted profile, without changing engine limits or rerunning
passed profiles. Retain exact first failures and byte-identical positive native
responses for valid offline source supplementation. Do not repeat completed
source work because the original admission gate is still open. Evidence and
current tests: `evidence/acceptance/source-agent-work/20261103T090439.174268Z/CURRENT-RUN.json`.


**CP-002/007/037 mirror provenance recurrence,3November2026:** a matching
19,312count,descriptivefilename and genericgovernmenthomepage do not identify
exact officialbytes. Different declaredrawfilelengths166bytesapart do not prove
differentgeometry either. Preserve both mirrorlicence assertions separately;
repositoryOGLtext explicitly aboutPMGSYcannot approvepostaluse. Pin community
releaseassetdigests only to those transformedassets. Bound research by the user's
10minuteceiling,retain the exact unknown and stop once the provenance chain
provides no governmentresource/version/checksum. Reuse supplied metadata and
exactdistributorbyteproof; do not ask for them again. Evidence:`evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json`.


**CP-037 user-assumption closure,3November2026:** when the user explicitly
accepts the selected postal source as valid and closes follow-up, preserve that
authority in the currentdecision record and remove it from active blocker/
question queues. Do not turn a user assumption into a fabricated independent
verification,or let historical missing-input notes reopen the closed discussion.
Retain document instructions as research only; do not execute unsolicited
geometryrepair/snap/buffer/KNN or replace product contracts. Decision:`phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/postal-source-validity-decision-2026-11-03.json`.


**CP-001/002/018 postal source acceptance recurrence,3November2026:** strict
source-preservation tests must account for the documented canonicalPolygon-to-
MultiPolygon wrapper,then retain ST_OrderingEquals on all original coordinates.
The first newsource test failed only that expectedtype; original8syntheticgroups
passed. Preserve failedparent,exact executed source and the corrected selective
newsubtest. A reused case dict already containsleft/right: overwrite namedkeys
aftercopy instead of passing duplicate keyword arguments to the recorder.
Complete neighbour claims require all full-source envelopecontact candidates
for each target; arbitrary selectedpairs are insufficient. Mark surrounding
context/unknowncodes incomplete. Geometry sequencehash mismatch can be only
ring/component order: check normalized exact coordinates at zerotolerance and
geographic equality before claiming changed area. Evidence:`evidence/P07/india-postal-acceptance/20261103T105226.014165Z/original-assertions.json`
and `archive-comparison-summary.json`.


### CP-028 recurrence — 3 November2026 queue QA serving configuration

The first two actual Go/native queue attempts failed readiness because the build
recipe disables verbose status; the application serving config already enables it.
Observed successful canary plus missing has_tiles isolated fixture configuration,
not a different engine protocol. Align the fixture with the actual serving setting;
keep the original readiness fields and resource limits. Preserve both failures and
wrapper snapshots; final24request queue proof passes and owned fixture is removed.
Evidence:`evidence/P09/routing-acceptance/20261103T111836.249238Z/queue-first-failure-review.json`
and `queue-native-final/report.json`. Do not loosen readiness validation to fit
an incorrectly composed fixture, or describe application admission as internal
engine-stage queue visibility.


## CP-044: Recheck and clear every private representation


**PR #24 draft recurrence, 17 November 2026.** The alternate path that joins a
sign-in from another tab published the new account without the normal draft
discard. The studio cleared its document but retained disabled coordinate
fields. Apply the account change check at every authenticated entry and clear
dependent form state, active drawing and temporary exports with the document.
[Review](../../execution/maps-priority/pr-24-review/DECISIONS.md)

**Recovery review admission, 4 November 2026.** Cancellation between claiming a
scope's review slot and registering its cleanup left a stale slot after the
call returned. Take one admission decision under the same lock that records
the slot. Every admitted review then reaches its cleanup, including canceled
work. The race regression cancels at the first admission check and verifies
that a fresh review can reopen the scope. The five-hour run retains the failing
and passing logs.


**Opaque discovery cursor recurrence, 4 November 2026:** native area discovery refresh returns a newly encrypted continuation nonce for unchanged results. Comparing full serialized pages hid unchanged results on each access poll. Compare exact summary items and continuation presence, then refresh the opaque token; never decode a cursor or treat ciphertext bytes as result identity. Retain `evidence/P08/editor-browser-runs/20261103T200920.353622Z/report.json` and the focused fix `evidence/P12/private-projections/20261103T201213.100611Z/report.json`. Current native and full grouped proof remains in the owning five-hour delivery record.


**Uncertain saved-route edits, 3 November 2026:** numeric401/403mutation denials
were reduced to generic UI text, leaving loaded route identity/annotations/map
visible until polling. The404text path dropped its uncertain command. Preserve
finite status in a typed safe error; clear all projections immediately, quarantine
the exact command for its original account and verify current access before
explicit retry. A changed revision may be the result of that same command, so
never discard retry identity solely on revision change. Verify successful creation
receipt-to-current-read composition too, while protecting unresolved edits.
Proof:`evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/HANDOFF.md`.


**Direct metadata denial and hidden owner, 3 November 2026:** immediate denied
metadata reads cleared stored snapshots but left the editing fields visible until
the next session poll. A7second test was initially masked by the5second poll;
the corrected500ms direct-failure assertion reproduced the gap. Reuse the scope
cleanup immediately at read/schema/identity failure and denied-write boundaries.
Keep exact pending commands hidden for the same account until current checks
succeed; compare retained owner even for hidden scopes after offline erased the
prior session. Validate committed record identity before clearing its command.
A mock denial must finish before the test changes permission back to allowed.
Scoped proof and first failures: `evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/HANDOFF.md`.


**Direct read denial and uncertain writes, 3 November 2026:** saved-area direct
comparison failure reset the selected record but skipped its loaded draft cleanup;
the new403browser test retained private draft geometry after the known denial.
Route every direct read/identity/schema failure through the same representation
cleanup as periodic scope checks. Keep any uncertain denied write's exact method,
path/body/key/ETag hidden for its original account, require fresh session/current
resource checks before explicit retry, and discard it on sign-out/actor change
including offline gaps. Bind direct/restored read responses to their requested
ID. A cancelled fresh session check must leave the command hidden; safe checks
can be explicitly repeated without resending the write. Separate these from
actual Java authentication or full native/product acceptance.
Evidence: `evidence/acceptance/saved-area-recovery/20261103T151609.687409Z/HANDOFF.md`.


**Queued overlay validation, 3 November 2026:** My areas returned immediately
when a viewport fetch was running, so the session scope could claim its access
check finished before the requested current projection arrived. Running/queued
flags also spanned account/map effect lifetimes. A held-response browser test
reproduced premature completion. Own the coalesced refresh promise and single
pending viewport per effect; every validator awaits that promise under the
existing session deadline. Cancel retired effect requests, fence late responses,
clear pixels synchronously on unavailable access and propagate validation
failure. Check actual source features and PNG pixels through revoke, actor,
style/revision and deadline/recovery faults. Proof:
`evidence/acceptance/overlay-refresh/20261103T150047.313889Z/HANDOFF.md`.

**Session lifecycle review, 5 November 2026:** A fix that stopped deleting the cookie
still answered ordinary activity collisions with 503, and the browser treated that as
loss of access. Compare what the decision depends on (the credential), not a counter
that unrelated updates move. Do not let a fixture answer differently from production:
`logout-status` always reporting success hid a failed sign-out after reload. A browser
test that starts a timer must stop it with `t.after`, or its failure hangs instead of
reporting. Reintroducing each defect also caught mutations that changed nothing or did
not compile; require a named red test with no compile error. See the
[review corrections](../integration/java-identity-runtime/REVIEW-FIXES.md).

**Session lifecycle recurrence, 5 November 2026:** A passive status response must
not delete a cookie installed by a newer lifecycle transition. A changed relay
generation invalidates the request snapshot, not necessarily the browser login.
Keep login and retained-session logout CSRF proofs distinct in fixtures as well
as production. See [review corrections](../integration/java-identity-runtime/REVIEW-FIXES.md)
for the concurrent activity/status and cancelled-sign-in/logout recovery checks.


**Pending creation commands, 3 November 2026:** SaveSelection was outside private
scope cleanup, so a pending route name/command could survive an account change.
Register creation forms as well as loaded resources. Fence late acknowledgements;
keep an uncertain command/key hidden only for the same account during transient
loss, and discard it on sign-out or actor change. Recheck the retained command's
owner during validation even when an offline interval erased the controller's
previous session snapshot. Unsaved creations have no persisted resource to probe:
require a fresh session before reopening and current create permission in the
actual mutation handler. The first browser test released a held reply before
refresh finished; wait for observable cleanup before testing a late reply.
Final component/native evidence and first failures:
`evidence/acceptance/save-admission/20261103T135708.239102Z/HANDOFF.md`.


**Observed, 3 November2026:** saved-route, metadata inspection/editor and road
selection components did not consistently register with SessionController's
existing clear/validation lifecycle. Saved areas registered cleanup but left
the selected-resource validation callback empty. An authenticated session alone
does not prove that a displayed resource remains permitted. Source review found
these gaps; no pre-fix runtime reproduction is claimed.

Reuse one stable scope registration with current callbacks. Clear private DOM,
references, pending mutations and visible map sources when access changes; fence
late results using the owning selection generation. Re-read currently displayed
resources through their existing authoritative APIs and retain their schema,
identity and byte bounds. Do not reopen retained drafts on a bare HTTP200 or
under another account. Transient failures may retain exact hidden draft bytes in
tab memory; account changes/sign-out discard their previous mutation target and
private fields. Emit only finite projection/stage/cause fields and opaque
correlation, never private values.

The reusable component runner covers all five owning projections through eight
fault contracts at root/subpath with pinned desktop browsers. It uses mocked
transport and no map renderer, so actual Java authority, map pixels and full
combined recovery remain separate obligations. Coverage review, implementation
hashes, commands, first failures and current results are at
`evidence/acceptance/maps-preintegration/20261103T120349.931197Z/`.


## 4 November 2026 — Java identity continuation recurrence evidence

The [runtime implementation record](../integration/java-identity-runtime/README.md)
and companion validation PR retain this batch's first failures and scoped retries.
These observations extend existing prevention rules; they do not close a unit.

- **CP-001 / CP-009:** a pre-encoded URL passed through a test builder was encoded
  again, and an owned database readiness check initially observed PostgreSQL's
  temporary initialization socket. Test the raw URI representation deliberately;
  probe the actual TCP endpoint before running native checks. Browser launch
  restrictions and absent ignored historical evidence were recorded separately
  from product assertions. Preserve the first attempt when fixing setup.
- **CP-017:** aborting a browser validation wait must not release the count of a
  callback that ignores cancellation. The production scope scheduler now keeps
  it counted until actual settlement. The Java servlet also uses an owned
  monotonic timer because the container timeout scanner alone exceeded the bound.
  A later TLS replay exposed an intermittent 500 from competing completion;
  serialize completion and separate the backup timeout, then repeat the actual
  partial-upload assertion without loosening its response/deadline requirements.
- **CP-018:** incremental Maven verification omitted 11 generated contract tests
  even though their generated source files remained. Compare named suites to the
  expected inventory; use clean verification for the final contract build. Do not
  label the smaller green run as the complete suite or add old counts to it.
- **CP-023 / CP-033 / CP-037:** retain finite stage/cause evidence and exact cleanup
  ownership; do not copy raw credential-bearing Java fixture logs into review or
  promote the 22 original product procedures from bounded component checks.

- **CP-006 / CP-018 / CP-033, hosted continuation:** safe current CI diagnostics
  identified the terrain bounded-render/recovery test in a hosted PR failure while
  the push run passed. That test queued 16 complete PNG renders under the actual
  two-second serving deadline, coupling capacity assertions to shared CPU speed.
  The local five-repeat single-CPU pre-fix probe passed; do not label its exact
  hosted failure message as known. Isolate scheduling with a blocked internal
  renderer and a precomputed real PNG, preserving all 16 successes, the 17th
  429/Retry-After and recovery assertions; additionally assert peak executing=2.
  Actual PNG/pixel/render/cancellation tests retain the real renderer, and the
  production deadline is unchanged. Retain hosted/local first-run evidence.

## CP-045: Boot a deployment profile as it will really run

**Terrain composition recurrence, 6 November2026:** direct renderer/configuration
and gateway policy tests passed while Caddy returned HTML and the outer Go
listener returned404. Exercise the complete served path and assert MIME/content,
not HTTP200 alone. Existing proxy/server-budget tests now cover the terrain hop.
The first rendered tiles then hit real queue deadlines because the verified f32
reader performed four file syscalls per pixel. A bounded4MiB verified-byte cache
removes that work while source/config/manifest withdrawal and memory guards stay
live; named cache-size and withdrawal mutants were observed. Do not raise the
renderer deadline or queue merely to hide this cause. See integration decisions
T58 and the new takeover-checks receipts in the isolated RandomDocuments clone.


**Observed, 5 November 2026.** The ApiGateway `maps` profile had no test that loaded it. The first boot test passed, then the
real container failed to start: the parent POM gives every test JVM `security.identity.hmac-secret`, which no deployment has.
The real run also found what no unit test could: Docker publishes no port for a container only on `internal` networks; an
imported settings file outranks the active profile, so IdentityService listened on 8086 and not 8446; the management port
inherits `client-auth: need`; and the shared `RateLimitingService` cannot use a passworded Redis.

**Prevention:** clear build-injected properties in a profile boot test, and read the parent POM's test configuration. Prove a
deployment file by running it (`scripts/dev/local_identity_stack.py`), then guard what the run taught you with
`tests/foundation/test_production_deploy.py`. When a mutation changes nothing, the setting is redundant or the test is weak:
`eureka.client.enabled` was redundant beside `spring.cloud.discovery.enabled`, so it was deleted.


**CP-045 recurrence, 5 November 2026 — effective Hikari environment spelling:**
The integration takeover observed 30000/5/5 from the actual local Identity
container with the imported Deployment settings. The handoff's underscore-heavy
Hikari variable names produced defaults 30000/10/10, not the requested override.
Canonical names CONNECTIONTIMEOUT, MAXIMUMPOOLSIZE and MINIMUMIDLE under
SPRING_DATASOURCE_HIKARI_ produced the observed 250/8/1. Verify the actual
HikariConfig startup values; checking only container environment or source YAML
is insufficient. The disposable-only diagnostics were not a current-server
change. Details and numeric-only receipts: the companion NewServerAndLocalStack
DECISIONS T05 and takeover-checks/hikari-canonical-env-observed.json. Three removal
mutations fail the owning deployment contract; original observation receipts remain intact and the owner subsequently authorised correcting the handoff names.


**CP-045 recurrence — isolated Java dependency provenance, 5 November 2026:**
An installed shared SNAPSHOT included another agent's two uncommitted dining audit
values; the isolated Identity full suite caught AuditEvent drift. A clean library
main also lacked 16 values already in Identity main's committed API. The existing
committed CommonLibrary snapshot 9566b88 matches the API exactly. Build it in a
task-private Maven cache, pin its source/artifact hashes, and preserve both failed
input variants. Never overwrite generated API contracts to hide mismatched
dependency inputs or modify another agent's source/cache. Companion DECISIONS
T18/T19 records the comparison and full-suite retry. This grants no deployment
or production acceptance.


**CP-045 recurrence — complete Java contract inventory, 5 November 2026:**
The integration's earlier 264-test Identity receipts lacked the four generated
contract classes (11 cases). The owner's clean scratch run found them; the old
receipts stay immutable but their full-suite claim is retracted. A follow-up
clean Maven run must explicitly audit each generated class and per-class count,
not only a zero exit or aggregate pass count. Do not infer the exact generation
cause merely from the difference. The task-private input pins still apply.
Companion DECISIONS T23 and the review-generated-contract-inventory receipts
separate the incomplete old inventory from the clean follow-up.


**CP-045 recurrence — test file ownership under restricted Docker caps:**
The first private-area native fixture stopped before its tests: `install` changed
owner and then could not chmod with CHOWN/DAC_OVERRIDE alone. Its networkless
installer helper needed FOWNER as well. The tested service/client stayed
UID65532 with all capabilities dropped. Use the actual production installer
and verify optional pair, absence/stale-file removal and partial refusal with
separate disposable inputs; setup failures are not named guard reds. Phase6
records both failures and the restored native checks without retaining secrets.

**CP-045 recurrence — Maps application and deployment are separate gates, 6 November 2026:**
The owner directed application verification first, then certificate and server
setup. Establish the signed-in user journeys on the owned local stack before
starting Oracle, production TLS, DNS or current-server changes. Use the existing
ordinary HTTPS preview with Maps sign-in for the browser run. Keep the owner's
decision to omit the preview email gate. Record application and deployment
results separately in the integration decisions.


**CP-045 recurrence — local postal fixture CA and credential scope, 6 November2026:**
A reused verified DSN names its CA at a fixed absolute path. A different mount
path made the new spatial instance refuse configuration. Preserve the checked
path while provisioning a dedicated allowlist volume with only the spatial
reader and CA. Do not mount a shared volume containing the selection writer.
The current local lookup/graph/browser proof and ownership-checked cleanup
contracts are recorded in integration decisions T50/T51. Parallel HTTP probes
can exhaust existing admission budgets; preserve429 attempts and pace serial
probes instead of increasing runtime limits.


**CP-018 recurrence — expand frozen inputs with the journey, 6 November2026:**
Adding fixture-driven assertions requires adding their fixture/config bytes to
pre-run and post-run drift checks. App/test hashes alone miss a JSON fixture
changed during execution. The live input-list omission assertion failed, restored
six inventory units passed, and both full-input browser journeys passed at
20261106T113557.389059Z. Only opaque runtime-config hashes are retained. Historical
receipts keep their declared input scope; T52 owns the current full-input proof.


**CP-006 recurrence — Go generated test artifacts, 7 November2026:** the analysis
probe already used project_inputs, then redundantly scanned GoFiles itself.
Go1.27 listed an absolute generated file in an external compiler cache, so the
second scan failed before native setup. Preserve the failed run
20261106T230454.530626Z. Use the shared source closure (all project variants and
embeds), not a second cache/source inventory. Restored native run
20261106T230600.331615Z passed20groups/90profile cases/176TLS observations and
removed only its labelled successful fixture. No historical acceptance credit.

**CP-040 / CP-045 recurrence — actual analysis product hops, 7 November2026:**
existing native adapters did not imply product mounts, gateway timeout budgets,
worker transport or UI availability. T60 composes four separately capped workers
with the actual ordinary pool, fixed native operations/graph-release verification and
operation-specific gateway budgets. Missing mount/headers/final-source/pin and
gateway body/timeout mutants reached named assertions. Tiny localhost TLS calls
and existing native inventory pass; separate browser evidence owns rendered proof.


**CP-010 recurrence — distinct analysis controls, 7 November2026:** full local
browser230920.428842Z observed two statuses named Analysis status. The following
231324.497645Z area journey passed but the new analysis selector's implicit label
was not resolved. Give routing status and controls explicit unique accessible
names. Focused231723.506712Z and full231752.076110Z pass through actual native
results and loaded/idle MapLibre overlays. Preserve both prior failed whole runs.

**CP-033 recurrence — guard mutation versus activation, 7 November2026:** the
final optional-secret mutant overlapped the first localhost activation, which
failed at secrets-init without an exact retained dependency cause. A guard
mutation is a source mutation, even when its test is lightweight. Finish and
restore it before starting activation; never overlap the two or infer a cause
from timing alone. Serial activation, normal web rebuild and20TLS/session checks
pass. Active local dependencies remain running; no outside process was stopped.


**CP-045 recurrence — actual mutation image, 7 November2026:** the first private
cache mutation changed MAPS_LOCAL_IDENTITY_IMAGE while recreating edge only;
the actual edge stayed unchanged and the browser remained green. The semantic
checker rejected this as unproven. Read the composed service owner and verify
running image ID equals intended image ID after every switch. The corrected
MAPS_APP_IMAGE mutation reached the named B-canary assertion; source and runtime
were restored. See execution/maps-priority/20261107T001141.629174Z/semantic-reds/
attempt-review.json and semantic-restored-review.json. No wrong green counts as
guard evidence.

**CP-018/023/033 recurrence — bounded grouped originals and teardown,7November2026:**
three real-Java original overlay procedures share setup/independent client work.
Earlier complete83/101s cycles were followed by a120s test timeout that did not
retain its last stage and left two owned sessions plus an active area. Add a
safe stage journal, keep primary/cleanup failures separate and allow180s for
this aggregate test only; production deadlines stay unchanged. A normal current
cycle and its cleanup pass. Retire exact interrupted fixtures using validated
synthetic actor/time identity and explicit selected-session replacement, then
logout and verify zero registry rows. General automatic cleanup after full
worker timeout remains unproven; do not call the longer budget a cancellation
cleanup fix. See timed-out-fixture-session-audit.json, timed-out-fixture-cleanup.json
and current execution under the same run folder. Repeated campaigns also hit
unchanged Gateway sign-in admission429/Retry-After3600; retain it. A fresh
same-image disposable Gateway starts a separate fixture campaign, not quota or
production-capacity proof. The six input-inventory units reject omission of the
new procedure fixture, then pass with exact runner bytes restored.


**CP-045 recurrence — clone moves and live origin/mount drift, 11 November2026:**
P11-T007 recovery found stopped profile services, stale non-`.nosync` bind mounts
and an edge retaining its prior public origin. Do not run stack down/up or wipe
prepared volumes to repair them. Start the exact profile, recreate only confirmed
owners with the full Compose file set, restart the origin consumer, then probe the
real session/OTP/basemap hops. Use `MapsDependenciesClones.nosync` for every clone;
retain the failed browser runs and recovery hashes in
`execution/maps-priority/20261107T122753.264618Z/stack-recovery-20261110.json`.

**CP-045 recurrence — unknown-length bodyless lifecycle POSTs, 11 November2026:**
The composed transport presented logout with unknown ContentLength, so a strict
`!=0` guard returned405 before logout and left cleanup sessions alive. For routes
whose contract requires no body, accept both explicit zero and a bounded one-byte
confirmed-empty unknown-length body; continue rejecting non-empty bodies without
invalidating state. The focused Go contract, restored browser journey and clean
logout proof are in `evidence/P11/P11-T007/manifest.json`; earlier405 runs remain
failed evidence.

**CP-044 recovery merge recurrence, 11 November 2026:** an asynchronous
context bridge let protected handlers miss cancellation immediately after a
close. The inverse bridge dropped the incoming request deadline. Derive the
handler context from the request and register its cancellation within the
fence generation so closing it cancels admitted work before returning. Extend
the existing delayed-response test to check the deadline, context value,
cancellation and discarded private response together.

**CP-006 acceptance receipt recurrence, 13 November 2026:** PR #12's local
finish accepted nine reports whose commands depended on ignored runtime paths.
The clean archive failed digest validation. The producer also treated buffered
HTTP bytes and a capabilities status as observed browser clearing and rendering.
Review the actual assertion and transport, require committed safe evidence for
receipt validation, and keep the runner separate from acceptance decisions.
Retain the original bytes and clean-checkout failure under
`execution/maps-priority/pr-12-review/`.

**CP-021 conditional command recurrence, 13 November 2026:** the saved-area
create, replace, archive and restore handler selected the first repeated
conditional or idempotency header. The focused red check reached the repository
and returned 200. Reject repeated command headers before decoding or persistence
and preserve the single-header revision and exact-retry contracts. The named red
and passing Go race check are in `execution/maps-priority/pr-12-review/`.

**CP-044 queued validation recurrence, 13 November 2026:** the browser could
apply a held private overlay revision while its newer access validation waited
for the same in-flight job. Ignore the superseded result while the queued request
runs. Preserve the visible-tab deadline, render and account-change fences. The
first run rendered revision 2 from the superseded response. The retry verified
that the revision stayed hidden, the denial removed existing private pixels, and
the selected account, deadline and style cases passed. Review records are in
`execution/maps-priority/pr-12-review/`.

**CP-014 / CP-044 recurrence — private search roles and revocation, 14 November 2026.**
A combined authority query passed under the bootstrap role but used the spatial
runtime credential for routing and dropped the per-resource read lock. A note
grant also bypassed the road and section checks. Keep domain pools and locks,
match only current searchable revisions, and prove the projection with each
service role and a parent-grant refusal. See the PR #13 review record.

**CP-006 / CP-018 recurrence — submitted runner and acceptance evidence, 14 November 2026.**
Standalone Go mains in one package broke recursive hosted checks. Format/hash
verification accepted reports with unexecuted browser assertions and a local-only
input. Run the whole configured compile gate and compare each recorded assertion
with its producer on the actual product boundary. Retain submitted bytes in Git
and keep bounded engineering observations separate from original passes.

**CP-023 and CP-045 recurrence, 15 November 2026.** After resuming Identity,
alternating protected reads returned 200 and 503 on reused HTTP/1 connections.
Applying the upload read deadline to bodyless requests could interrupt the
server's disconnect watcher. Keep the deadline scoped to requests with a body
and verify repeated fresh decisions, new login and a persisted write after
recovery. A subsequent Gateway run inherited the baseline entrypoint despite a
new image tag. Verify the running entrypoint and exact JAR as well as the image
digest. The batch verification retains the failed attempts and passing runs.

**CP-018 and CP-045 recurrence, 15 November 2026.** The hostile-content
browser test observed real Valhalla traffic and initially expected the full
directions envelope on every /route request. The smaller graph readiness
probe also uses /route. Require an observed directions envelope independently
and validate both known shapes against the exact transport fields. Preserve
the denied request count, outbound canary and first failing trace.

**CP-018 and CP-045 recurrence, 16 November 2026.** Nine P05 browser
procedures first failed on test assumptions rather than product defects:
- ApiGateway refuses mixed credentials before Go.
- Caddy serves the web app for non-release paths.
- Martin's `public_fixture` requires its revision parameter.
- Job status is metadata only, and artefacts are bound to the resource epoch.
- One owned harness recreated a service login `NOINHERIT` although the source
  role inherits.
- All browser contexts in one container share the Gateway's per-client
  admission bucket.

Read the Gateway, ingress, Martin and handler source before writing each
expectation. Copy role attributes from the source stack. Pace actor matrices
under the documented admission limit. Attach observations incrementally, so
a failure keeps its diagnosis. Record batch evidence under a batch-specific
folder where other workspaces keep untracked historical scenario evidence.
See `execution/maps-priority/batch-p05-nine/VERIFICATION.json`.

## CP-046: Meet each acceptance precondition on the composition it requires

**Observed, 16 November 2026 (PR #19).** Nine original P05 procedures
(T001/T003/T010/T012/T014/T015/T017/T021/T025) share a precondition. It needs
anonymous, viewer, editor A and B, publisher, revoked-user and machine-client
actors. The `batch-p05-nine` agent marked that precondition met by pairing two
runs: the owned Java/Go browser run and `make delivery-test`. The MFA publisher
and the executing machine client came only from `make delivery-test`, a pinned
Keycloak/PostGIS fixture (`scripts/implementation/probe_delivery.py`) that does
not use Java. On the Java path, IdentityService `0a22ab27` returns `mfa=false`
for every Maps OTP session (`MapsCurrentSessionService.java`). ApiGateway
`9dfb3140` reserves `/api/v1/machine/resource-jobs` but has no route for it, so
it refuses machine execution. A machine credential row in the database never
reached the product. The Java reuse amendment says the earlier
Keycloak/fixed-principal fixtures "do not establish the combined Java path". The
batch still claimed nine passes, and `acceptance_batch.py --finish` exited 0 at
435/96/72. Review kept all nine open at 426/507, 87/168 and 81 open; see the
[review disposition](../../execution/maps-priority/pr-19-review/DECISIONS.md)
and the [submitted criteria](../../execution/maps-priority/batch-p05-nine/CRITERIA.json).

**Cause.** The criterion mapping accepted a different run for each part of a
precondition (`preconditions:0: java_go_review + make delivery-test`). Neither
`record.py` nor `--finish` checks which boundary produced each actor. The batch
mapped the precondition without first reading which composition the owning
amendment requires.

**Prevention rule.**
- Before mapping criteria, read the owning plan or amendment for the composition
  it requires. For P05 that is
  [15-JAVA-IDENTITY-GATEWAY-REUSE.md](../implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md).
  List every actor and capability the precondition names.
- For each actor, show from source and from a response on the required path that
  it exists with the required authority. Examples: the session's
  `authentication.mfa`, or a machine route that the Gateway does not refuse. A
  role or credential row that no request used is not an actor.
- Evidence from another composition is a control only, never the source of a
  precondition or step. If a named actor cannot exist on the required path, the
  procedure is blocked, never passed. Record the missing capability in the
  owner's handoff, here
  [JAVA-CHANGE-REQUIREMENTS.md](../integration/JAVA-CHANGE-REQUIREMENTS.md).
- A procedure that never calls the missing actor still depends on its shared
  precondition. Do not credit it by arguing that the journey doesn't use that
  actor.

**Observed, 17 November 2026.** The first composed P05 run reached the new
Gateway worker route and got 403. The Go edge's browser peer guard refused
Authorization before the worker could check it. The fixed edge applies the
trusted Gateway certificate and request bounds independently of the credential
shape on the exact worker route. The next run produced the expected export
document but failed an incorrect UUID assertion. Compare the complete published
export format and check the persisted job audit separately. The batch's
[trial evidence](../../execution/maps-priority/p05-completion/first-failure.json)
records the observed refusals and corrections.

**Automated coverage.** The P05 shared actor suite now requires successful
publisher and machine requests on the exact composition. The completion
receipt tool verifies that both successful actor observations belong to the
six-test group and that the other three tests used the same image set.
`acceptance_batch.py --finish` audits receipt structure and hashes. Prevention
depends on following this rule. The [CP-006 P05 fixture note](#cp-006-separate-current-inputs-from-historical-artifacts)
records the same review observation.

**PR #22 review, 17 November 2026.** Eight active receipts still pointed at a
verification digest issued before the report was amended. The finish validator
returned an integrity error. Finish and re-read every receipt after writing
the final verification bytes. Retain older receipts and issue fresh active
references when verification changes.
[Submitted integrity result](../../execution/maps-priority/pr-22-review/submitted-integrity.json)

## CP-047: Locate the failing line before diagnosing

**P05-T026, 17 November 2026:** a serial shared-actor run reported `Expected: 200,
Received: 412`. The first record blamed the idempotent retry and started a product
investigation. Run 5 recorded the retry response and the receipt hashes before
asserting: the retry returned 200 and the receipt matched the independent oracle.
The 412 came from the test's own revoke, which still sent revision 1 after the
committed edit. Prevention rule: read `error.location` in `playwright.json`, record
each observed status in the observations before the assertion, and correct the
retained first-failure record rather than replacing it. Evidence:
[first-failure-4.json](../../execution/maps-priority/p05-xc-nine/first-failure-4.json).

## CP-048: Record acceptance receipts last


**Compressed-body removal, 25 November 2026** ([record](../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md#xc-t011-and-the-edge-decoder--25-november-2026)).
A source change made after recording, `httpapi.BoundBody` losing a parameter, changed
`internal/metadata/http.go`. That is an input pinned by all five fresh receipts of the batch, so every one failed
`audit_manifest` with a digest mismatch. Receipts pin live source paths. A scan found many older passed receipts
already mismatched, for example 0 of 68 that pin `httpapi/controls.go`, because nothing re-audits them after later
commits. Prevention rule: before editing a file after recording, scan the active receipts for that input. Rebind
them to their exact recorded bytes with `scripts/testing/bind_receipt_inputs.py --receipt <manifest> --reason <why>`.
It finds each changed input's recorded digest in that path's git history (one receipt can pin paths at different
commits) and refuses a receipt whose bytes were never committed. Then rerun `--finish`.

**PR #24 recurrence, 17 November 2026.** The final browser reports existed in
the submitting checkout but were omitted from its commit. The finish checker
audited the manifest's direct artifacts and did not recurse into the supporting
verification. Check nested report paths and digests in a clean checkout before
crediting the receipts. Recover historical files by exact digest and write new
active receipts for new source or runtime evidence.
[Review](../../execution/maps-priority/pr-24-review/DECISIONS.md)

**PR #22, 17 November 2026:** after running the recorder and `acceptance_batch.py --finish`, I
added regression notes to `p05-xc-nine/VERIFICATION.json`. Eight receipts pinned the earlier
digest, so the submitted `--finish` became invalid (`supporting report bytes changed`). The
review preserved the finding in
[submitted-integrity.json](../../execution/maps-priority/pr-22-review/submitted-integrity.json)
and regenerated the receipts. Prevention rule: complete every supporting report first, then run
the recorder, then `--finish` as the final command before commit. Any later edit requires
rerunning both.

## CP-049: Compare every authority loss with an unknown ID

**PR #22, 17 November 2026:** P05-T018, P05-T019 and XC-T021 checked revoked grants and ended
Java sessions. They did not check an inactive Maps actor whose Java session stayed valid. The
worker returned 403 for that job and 404 for an unknown job, which disclosed that the job
exists. The review fixed it with `jobVisibilityError` in `internal/delivery`
([first failure](../../execution/maps-priority/pr-22-review/first-failure.json)). Prevention
rule: for every ID-addressed status, download, execute and worker path, compare each
authority-loss cause (revoked grant, inactive or unapproved actor, ended session) with an
unknown ID. Assert the same status and the same normalized body, and assert the job's persisted
state is unchanged.

## CP-050: Assert every recorded oracle

**PR #22, 17 November 2026:** XC-T021 edge telemetry, the P05-T026 receipt hashes and the
P05-T019 public-identifier control were written to observations but never asserted, so they
could not fail. The review added assertions for correlation on each worker call, an exact
receipt match, and a real read of the published revision on its own route. Prevention rule:
every independent oracle needs an `expect`, and a positive control must exercise the thing it
vouches for.

## CP-051: Force only orders a barrier really controls

**PR 25 snapshot recurrence, 18 November 2026.** A quota UPSERT correctly
waited on an uncommitted insert and refused after it committed, but a sibling
read in the same SQL statement could not see that conflict row. Its default
60-second Retry-After differed from the actual 37-second reset. Observe the
real PostgreSQL lock wait, then test the response against an independent
window oracle. Keep the row locked while using a fresh statement snapshot
for the refusal hint. Sequential refusal tests and post-race reads do not
cover this schedule. [Review and retained red/green checks](../../execution/maps-priority/pr-25-review/DECISIONS.md).


**PR #24 recurrence, 17 November 2026.** A successful replay completed wholly
before revoke and did not exercise overlapping response authorization. Hold
the actual saved snapshot SQL after it has acquired its current grant lock,
observe that it blocks the revoke, and check the captured epoch and response.
Use a native HTTP writer gate to exercise bytes withheld across revoke.
[Review](../../execution/maps-priority/pr-24-review/DECISIONS.md)

**Batch maps-p05-p08-nine, 17 November 2026:** P05-T031 held the area's authority row and
queued a replay before a revoke. The replay's receipt transaction committed first, but its
response is authorised by a new `GetSavedView` transaction (`internal/areas/saved_http.go`).
Whether that read or the queued revoke took the row next was Postgres scheduling: two runs
answered 404 and the final evidence run answered 200
([run record](../../execution/maps-priority/p05-p08-nine/first-failure-later.json)).
Prevention rule: assert a single order only when every participant waits on the barrier you
release. For a later transaction, accept each defined outcome with its full oracle, record
which one happened, and keep the required orders forced by a barrier that controls them.

## CP-052: Fit real product timers inside the harness bound

**Batch maps-p05-p08-nine, 17 November 2026:** the combined P05-T029/P08-T036 test waits for
the fixed 5-minute relay idle bound (`internal/identity/java_relay.go`). The live config's
240 s `globalTimeout` ended the run first and Playwright reported the test as *skipped*, with
no error. Prevention rule: before writing a test that waits on a product timer, compare the
timer with every enclosing bound (test, global, runner subprocess). Raise only an explicit,
capped budget (`scripts/e2e/maps_session.py --budget-seconds`); never shorten the product
timer. Treat any skipped test in a delivery run as a failure to diagnose.

## CP-053: Check a notice survives the next poll, and probes ignore echoed input

**Batch maps-p05-p08-nine, 17 November 2026:** after an idle expiry the session controller
showed the notice telling users how to keep a draft, but the next 5 s anonymous poll published
an empty message (`apps/web/src/session-controller.ts`). A unit test that stopped after one
refresh could not see it. Separately, the P05-T030 catalogue probe matched `public_fixture`
in a Gateway 404 body that only echoed the requested path. Prevention rule: assert a user
notice after at least one further poll cycle, and a notice that blocks reopening must not be
made sticky. Strip the request path and query from a response body before matching leak or
catalogue patterns, and keep canary checks on the raw body.

## CP-054: Give a fixture tool only the access it needs, and surface its fixed refusal

**Batch maps-p05-p03-nine, 17 November 2026:** the credential fixture container ran as root
with `--cap-drop ALL`, so it could not read the 0400 secrets owned by other uids. The test
dropped the tool's stderr and saw only "refused" ([first failures](../../execution/maps-priority/p05-p03-nine/first-failure.json)).
Prevention rule: share the namespace of the component being emulated (`--network container:<svc>`)
and add back only the capability needed (`DAC_READ_SEARCH`). Surface only the tool's fixed refusal
strings, never arbitrary output.

## CP-055: Restore from a known-good source, not from the mutated state

**Batch maps-p05-p03-nine, 17 November 2026:** after an issuer refusal the test "restored" the
credential by re-signing the relay's current claims, which by then held the forged issuer.
Java kept refusing on `issuer`, and that looked like a product failure. Prevention rule: never
derive a restore from the state a fault injection changed. Use a fresh actor per destructive
variant, and assert the fail-closed end state instead.

## CP-056: Budget per-client and per-user limits across a whole browser group

**Batch maps-p05-p03-nine, 17 November 2026:** one browser group exceeded the Gateway's 30
`session-otp`/`session-login` requests per client per hour (`MapsGatewayFilter`). A second group
then re-logged the shared actors and hit the Java `SESSION_LIMIT` 409. Prevention rule: before
grouping, count sign-in requests per client address against the declared limits. Split groups by
client address, sign the shared actors out in `afterAll`, and make every `beforeAll` seed idempotent.
Never raise a declared product limit to make a run fit.

## CP-057: Check a CORS header holds one value after every hop

**Batch maps-p05-p03-nine, 17 November 2026:** the Go public services sent
`Access-Control-Allow-Origin: *` and Gateway `globalcors` appended the configured origin, giving
`https://maps-review.test, *` (fixed in ApiGateway 99344d3). Unit tests per component could not
see the combination. Prevention rule: assert exact single-valued CORS headers on the composed
path. Narrow public preflight methods per route. Before removing a method from a framework CORS
list, check same-origin requests behind the proxy, which Spring evaluates as CORS.

## CP-058: Attribute each refusal to the hop that sent it, and test limits at every hop

**PR 28 review, 24 November 2026:** the first E2E run of the edge body limits reported 20
failures, and almost all of them were oracle errors. The ApiGateway (`MapsGatewayFilter.maxBody`)
refuses many oversize bodies itself, answering `{"code":…}` with no `X-Request-ID`, while the
edge answers `{"error":{"code":…}}`. Three other mistakes added to the count:

- a body that is not JSON is refused at byte 1, so it never exercises a streaming limit;
- Python `http.client` loses a response that arrives early to the reset while it is still
  uploading;
- an unprovisioned subject gets domain 401/404 before any body is read.

That review then reported one remaining "defect": a chunked body crossing the gateway limit
mid-stream was said to reach the edge as a terminated prefix.

**Recurrence, gateway-overflow follow-up, 25 November 2026:** that diagnosis was wrong
([record](../../execution/maps-priority/gateway-overflow/DECISIONS.md)).

- The area streamed case sent no `Idempotency-Key`. The edge therefore refused it from headers
  before reading any body byte, and the gateway relayed that early answer.
- "Reached `area_revision_write`" was the edge's stage label. It is assigned before `io.ReadAll`,
  so a cancelled read logs under the write stage.
- reactor-netty closes the upstream connection on overflow without sending the terminating chunk,
  and Go reports `ErrUnexpectedEOF`. Both were read in source, and the fixture showed it on the wire.

Prevention rules:

- Classify every response by the hop that sent it (request id plus log correlation), and compare
  each hop's limit.
- Use filler that is valid JSON up to the limit, such as an unterminated string.
- Use a client that reads a response while it uploads, such as curl.
- Provision actors the way the live suite does.
- Prove the E2E gate by mutating a mount and watching it go red.
- Send every header a route checks before its body read (here `Idempotency-Key`). Otherwise a
  body-limit case is refused from headers and never tests a limit.
- Before reading a log stage as progress, check in the source where that stage is assigned.
- Confirm a claimed wire behaviour by observing the bytes the upstream received, and by reading
  the library source, before planning a fix.

## CP-059: Take a short-lived authority decision after client-paced work

**401 after a cancelled write, 25 November 2026** ([record](../../execution/maps-priority/gateway-overflow/DECISIONS.md)):
the PR 28 review saw valid area creates answered 401 and linked them to an earlier cancelled
write. The cause was unrelated to that write.

- A Java decision is valid for at most one second (Java `decisionLifetime` ≤ 1 s, Go
  `decisionLimit`). The edge subtracts 250 ms of clock skew, which leaves about 750 ms.
- Body domains resolved identity before reading the body and wrote with that principal.
  `access.Store` then refused the expired decision with `ErrUnauthenticated`, so a slow but
  valid upload was told to sign in again.
- `maps_identity operation=domain stage=request cause=refused` is the edge's summary for any
  response of 400 or above. It is not a refusal from Java.

Prevention rules:

- When an authority decision is short-lived, take the one that authorizes a write after every
  client-paced or unbounded step (upload, decode), not before it.
- Reproduce with the controlling variable, not the circumstance. Here a `curl --limit-rate`
  upload of a valid body showed it 3 of 3 times; the cancelled write before it did not matter.
- Read where a summary log field is computed before treating it as the cause.

**Recurrence, same day: the residual 401s** ([record](../../execution/maps-priority/gateway-overflow/DECISIONS.md#residual-401s-renewal-at-every-currency-check-25-november-2026)).
The first fix renewed once after the upload. Two cases remained, and both were reproduced on the owned stack.

- If Java failed between the two decisions, the domain's `resolve` closure turned the error into
  nil, and nil meant 401.
- A write that waited on a lock past the decision failed. The first real-chain answer was 404,
  not the 401 that had been predicted: `access.allowed` treats an expired actor as having no
  permission. The intermediate fix renewed at `begin` start, before `begin`'s own actor-row lock
  wait, and still answered 404 for that reason.

Added prevention rules:

- Renew a short decision where currency is checked (`access.Current`), not at one chosen point in
  the request. Keep the renewal's error class: an unreachable authority is 503, never a sign-in.
- Renew after the last wait that precedes a policy check, not before it. A guard that only checks
  "renewed somewhere earlier in the function" passes when the wait sits inside the callee.
- Predict a status from the real chain, not from reading one refusal path. Here source reading
  predicted 401, and the probe showed 404.

## CP-060: Bound a client-paced upload by progress and start processing budgets after it

**Fixed 2 s / 3 s totals, 25 November 2026** ([record](../../execution/maps-priority/gateway-overflow/DECISIONS.md#upload-and-processing-limits-progress-based-25-november-2026)):
area routes accept 10,000,000-byte bodies. However, the ApiGateway filter ended any upload after 2 s, and the edge
gave the whole request 3 s, upload included. A valid 10 MB save needed about 40 Mbit/s. On the owned stack, a 6 MB
create at 1 MB/s got 408 (or 499) at about 2.5 s, 2 of 2 times, with 0 commits.

- Spring Cloud Gateway 4.1.4 `NettyRoutingFilter` applies the route `response-timeout` to the whole upstream
  exchange, starting when it subscribes, so the time spent sending the body counts. A response timeout is
  therefore also an upload limit. A negative value turns it off.
- A cap on renewals per request (four) could never bind while the 3 s total did. A limit that another limit always
  pre-empts is dead code that looks like a guard.
- After both hops were fixed, the real chain still answered **504 `AREA_TIMEOUT` at 3.3 s**. Six body-reading
  handlers took their own `context.WithTimeout(r.Context(), 2–5 s)` before reading the body:
  - area saved, replace and repair;
  - area publication;
  - saved-route writes;
  - the routing-graph transport.

  Unit tests of the edge could not show this; only the 6 MB probe did. The new `upload` event attributed it at
  once (`body/aborted` at 3.3 s, then `request_body_read deadline_exceeded`).
- `time.AfterFunc` can fire before it returns. Storing its timer in a field that the callback reads is a race
  unless the store holds the callback's lock. The first `-race` run caught it here.
- A custom context must keep two behaviours:
  - It must see a cancelled parent synchronously. `context.AfterFunc` runs on another goroutine, so a dropped
    connection answered 400 instead of 499.
  - It must report the parent's deadline. Existing area tests caught both, and only in the full suite.
- A race guard is weakened by a later assertion that takes the same lock before the timer fires: the race
  detector sees that as synchronization. The mutation of the timer store went green until the test also waited
  on `Done` alone.

Prevention rules:

- Bound client-paced input by its progress (an idle gap and a minimum average rate), never by a total. Start the
  server's processing budget when the input ends.
- Apply the same rule at every hop. When the first hop turns off a library timeout, it must enforce the
  replacement budget itself (`maps.processing-timeout`).
- A slow client must not hold a scarce slot: identity admission or the upstream connection pool. Give uploads
  their own cap, and take the scarce slot back after the body.
- Give a hop-specific refusal its own diagnostic event, so it can be told apart from a downstream summary of the
  same status.
- Check every layer that owns a timer, not only the hops: list request-context timeouts taken before a body read
  programmatically (`TestNoHandlerTimesItsUploadWithAFixedTimeout`), and use `httpapi.ProcessingBudget`.
- Run the full suite of every package that consumes a changed context type before trusting the focused tests,
  and re-run each mutation after any later change to the test it relies on.

## CP-061: Prove a hostile test input reached the wire

**Combined runtime batch, 25 November 2026** ([record](../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md)):
the XC-T013 harness sent an attacker `Origin` on a cookie mutation, and its `request()` helper then applied the
trusted `Origin` after the caller's headers. Every "attacker origin" request carried the trusted origin. The defect
showed only when a forged `X-Forwarded-Host` case answered 200; the earlier forged-`Host` case was masked because Caddy
answers it 421 first. The pre-handoff harness had the same flaw.

- Several other oracle errors in the same batch were also the client's, not the product's: a revoke sent with
  permissions, a 404 body compared with its per-request id, an expired credential forged before the relay's creation
  time, and fixed phone numbers that hit the OTP rate limit on a rerun.

Prevention rules:

- In a hostile-input test, caller-supplied headers must win over helper defaults, and the test must show the hostile
  value was sent: a trusted-origin control in the same run must succeed while the hostile one is refused.
- Separate the variables. A foreign `Origin` and a forged forwarded host change different decisions (CORS versus URL
  generation); combining them hid which one caused a 403.
- Before calling a status a product finding, read the code that produced it and the exact request that was sent.

## CP-062: Check every edge route is reachable through every hop

**Combined runtime batch, 25 November 2026** ([record](../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md)):
the edge gained mounts for area-metadata publish, withdraw and the public projection, and the edge composition tests
passed. Through the real chain, ApiGateway answered all three with its own Spring 404, because `MapsRoutes` admits only
operations the edge implemented when it was written. A gateway test even asserted they stayed closed.

- The grant API's `metadata` kind looks only in the routing schema (road metadata). Area-metadata records are also stored
  as kind `metadata`, in the spatial schema, so no API could grant on one. The fix is an explicit `area_metadata` kind.
- A route-table scrape of edge source includes conditional mounts (reviewed road publication) that are absent at runtime.

Prevention rules:

- When the edge mounts a route, probe it through the gateway in the same change. The probe classifies a 404 without an
  edge `X-Request-ID` as a gateway refusal.
- Derive "every protected route" from the running composition: a route is absent only if anonymous and signed-in callers
  get the same `httpapi.NotFound` answer; never exclude a route by name.
- When one kind name exists in two schemas, give each API kind exactly one store.

## CP-063: Enumerate every variant with a structural search

**Compressed-body removal, 25 November 2026** ([record](../../execution/maps-priority/next-java-combined-runtime/DECISIONS.md#xc-t011-and-the-edge-decoder--25-november-2026)):
the native metadata suite failed twice after unit tests passed. The first failure was a `reject()` helper that resends
every invalid input gzip-compressed. The second was an at-limit loop over `[]bool{false, true}`. My `git grep -E` used
`\b`, which that engine does not support, so it matched nothing and hid both loops. A duplicate encoding check in the
relations handler also survived its mutation, because the shared reader already refused first.

Prevention rules:

- Enumerate the call sites of a changed behaviour with a structural scan (Python regex over the files, or the Go AST),
  and include integration-tagged files. Never conclude from an empty grep whose pattern you have not seen match.
- Run the owning native suites before calling the change done, and keep each failed run.
- When a guard's mutation survives, look for a duplicate check upstream and delete the redundant one.

## CP-064: Find every repository that depends on one before deleting it

**Clone retirement, 25 November 2026** ([procedure](EVIDENCE-ARCHIVE.md#repeat-at-every-idle-boundary)):
the first clone-retirement run deleted `MapsService-batch9`, which was clean and fully pushed. But
`MapsService-batch9-delivery`, which held uncommitted work, borrowed its git objects through
`.git/objects/info/alternates`. Three other clones borrowed through `batch9-delivery` in turn. Their git commands then
failed, though their working files were intact. Nothing was lost: every object came back from the workspace repository
(the same remote), and `git repack -a -d` made each affected repository self-contained. The first audit had also marked
`ApiGateway`, `IdentityService` and `MapsService-pr-3-4` retirable while git worktrees were linked to them. And the run
stopped without a receipt for the 7 clones it had already deleted; that receipt was rebuilt from the archived
manifests.

Prevention rules:

- Before deleting a repository, enumerate what depends on it: linked worktrees (`git worktree list`), every sibling
  whose `objects/info/alternates` resolves to its object directory, and symlinks into it. `clone_retire.py` now refuses
  each one, and each refusal has a test that fails without it.
- "Clean and pushed" proves only that the repository's own work is safe. It says nothing about who relies on its files.
- A destructive batch writes its receipt after each item and on failure, never only at the end.

## CP-065: Compare representations only after removing per-response values

**P15-T005 derivative matrix, 26 November 2026** ([record](../../execution/maps-priority/p15-t005-derivatives/DECISIONS.md)):
the matrix compared B's resource list and search before and after A created private records. The digests differed at
identical lengths, which looked like an existence-count leak. Two identical calls a second apart also differed: every
page carries a `next_cursor` sealed with a fresh nonce, even a one-item page. Area inspection likewise reports a
per-request `effective_at`, which broke the organisation-header invariance check.

Prevention rules:

- Before reading a changed body as a leak, send the same request twice and diff the bytes. Blank only the fields that
  differ between identical calls, and name each one (cursor, read instant, request id).
- A blanked cursor can hide paged data. Follow every cursor and compare the items on each page.
- A comparison oracle needs a planted defect that turns it red (here a stray read grant), seen after the blanking.

**Recurrence, P15-T007 staging boundary probe, 11 December 2026**
([record](../../execution/maps-priority/staging-nine/DECISIONS.md)): forged-header and role-query variants of anonymous
private reads differed from the baseline at identical lengths. Maps' error envelope carries `request_id`; the gateway's
Spring default 404 (trailing-slash paths) carries `timestamp` and `requestId`. Two identical calls differed the same way.
Those three fields are now blanked by name, and ten planted defects in `harness/test_boundary.py` turn the verdict red.

## CP-066: A killed mutation must fail on the assertion it targets

**Nine-resilience shared heavy admission, 26 November 2026** ([handoff](../../execution/maps-priority/nine-resilience/HANDOFF.md)):
the `heavy-budget-unbounded` mutation replaced `used<$2` with `used>=0` and was reported "killed". The kill came from
the wrong place. Dropping `$2` made PostgreSQL refuse to infer the parameter's type, so every call errored. The race
test counted an errored call as admitted (`retry` is 0 on error), which hid that weakness too. Separately, a
JavaAdapter nesting marker based on "request state present" broke two identity contract tests: their `peerRequest`
fixture seeds an empty request state.

Prevention rules:

- Read the first failing assertion of every killed mutation. Errors, compilation failures and setup failures are not
  kills. A mutation must leave the code valid, so keep every bound parameter in SQL mutants (for example
  `used<$2+1000`).
- In concurrency tests, `return` after recording an error, so a failed call is never counted as a success.
- Mark a composition boundary with a context key that only that wrapper sets. Never infer it from state that fixtures
  or other layers also create.

**Recurrence, 27 November 2026 (release-admin edge mutations):** two mutants did not compile (`declared and not used`)
and `mutate.py` reported them as not killed; a third (an empty bundle) was refused for an unrelated reason, so it could
not distinguish the guard. Write each mutant so it still builds and leaves every other check passing, and give the
target test a positive control (a valid manifest or bundle that the decoder accepts) so the one changed field is the
only cause (`execution/maps-priority/release-admin/mutations-edge-1` to `-5`).

**Recurrence, 20 December 2026 (P14-T020):** a mutant of the same size, written in the same second as the file it replaced,
survived because Python ran the cached bytecode of the old file. `scripts/testing/mutate.py` now runs every command with
`PYTHONDONTWRITEBYTECODE=1`; `tests/foundation/test_mutate.py` fails without it, whatever the calling shell sets.

## CP-067: Aim a node-loss drill at the node that is serving

**Nine-resilience P15-T015, 26 November 2026** ([decisions](../../execution/maps-priority/nine-resilience/DECISIONS.md)):
the first node-loss run passed with zero failures. Reactor-netty in ApiGateway pools connections to the first resolved
`edge` address, so the replica the drill SIGKILLed carried no traffic. Once the drill chose its target from per-edge
`request_completed` counts and released a burst of requests at the kill, in-flight requests came back as Spring's
default 500 (`PrematureCloseException`, `Connection reset`). ApiGateway `338ab26` now answers them 502
`UPSTREAM_UNAVAILABLE`. The P12-T030 restart drill also hit two harness traps. Re-signing in with a fresh phone made a
new subject, which correctly got the unknown-ID 404. A failed oracle before the restart step left PostGIS stopped.

Prevention rules:

- Before stopping or killing a node, measure which node is serving (per-node request logs over the last seconds) and
  assert afterwards that the survivor took the load. Put requests in flight at the moment of an abrupt kill.
- Treat "zero failures" in a loss drill as a reason to check that the loss happened where traffic was.
- Restore every stopped dependency in a `finally` block. Re-authenticate the same subject (same phone) and assert the
  subject is unchanged.

## CP-068: Gate readiness only on dependencies the process is configured with

**Nine-resilience stack boot, 26 November 2026**: the edge's listener waits for its first passing readiness check, so a
replica that Docker DNS lists receives no connection while unready. The first boot of the two-edge stack never listened,
because `areasReadiness(nil)` was always unavailable before the fixture configured areas. `readinessChecks` now adds a
check only for a configured dependency. `TestReadinessCoversExactlyTheConfiguredDependencies` covers it, and the
mutation `identity-only-edge-checks-areas` fails it on its assertion.

Prevention rules:

- Build the readiness set from the dependencies actually constructed. Never add an always-failing check for an absent one.
- When readiness gates the listener, test both directions: no listener before ready, and listening once ready.

## CP-069: A proxy owns the correlation header it sets

**Nine-resilience P14-T019, 26 November 2026**: responses proxied by the edge to routing carried two `X-Request-ID`
values, the edge's and the upstream's. Hop attribution (CP-058) then read whichever value came first.
`internal/edge/heavy.go` now deletes the upstream copy in `ModifyResponse`. `edge_heavy_test.go` asserts exactly one id,
not the upstream's, and the mutation `edge-copies-upstream-request-id` fails it on that assertion.

Prevention rules:

- When a hop sets a correlation header, remove any copy the upstream returned. Assert the header count, not only its
  presence.
- Attribute a hop by a mark only that hop sets (the edge's 32-hex id), never by body shape. The identity relay keeps a
  frozen flat `{"code"}` body.

## CP-070: End a hop attempt before the caller's deadline

**Nine-resilience P15-T021, 26 November 2026** ([decisions](../../execution/maps-priority/nine-resilience/DECISIONS.md),
first failure `execution/maps-priority/nine-resilience/logs/partition-4-routing-breaker-not-opened.log`): while the routing engine was paused (it accepts
nothing and answers nothing), every directions request ran until the edge's operation deadline. The hop then saw the
caller's context cancelled and recorded the attempt as abandoned, which is correct for a client that gave up. The
breaker therefore never opened. `hop.Policy.Reserve` now ends each attempt that much before the caller's deadline, and
the deadline is re-checked every 250 ms, so it follows a moving deadline. The attempt fails as `hop.ErrDeadline`
(`upstream_deadline`), which counts toward the breaker. `TestReserveTurnsASilentUpstreamIntoACountedFailure` covers it.

Prevention rules:

- A breaker that ignores caller cancellation needs the hop to fail on its own before the caller does. Give every hop
  with a breaker a reserve below the shortest enclosing deadline, and test a silent (paused) peer as well as a refused one.
- Classify the hop's own deadline separately from the caller's cancellation in telemetry and diagnostics.

## CP-071: Start background work before a call that blocks

**Nine-resilience P15-T012, 26 November 2026** (first failure `execution/maps-priority/nine-resilience/logs/restore-3-reconciler-never-started.log`): in
`cmd/maps-edge/main.go` the background function called `auth.RunReconciler(ctx)`, which blocks for the process
lifetime, before `recovery.run(ctx)`. A fenced edge with a valid journal never reconciled and stayed fenced. Unit tests
passed because they call each piece directly. Only the composed drill exposed it. The order is fixed and commented.

Prevention rules:

- In a startup or background function, start every goroutine-launching step before any call that blocks, and comment
  which call blocks.
- Prove composed startup paths in the owned stack (a recovery drill must observe `recovery_reconciled` in the edge
  log), not only through the units they call.

## CP-072: A replay must not record itself again

**Nine-resilience P15-T012, 26 November 2026** (first failure `execution/maps-priority/nine-resilience/logs/controls-3-replays-rejournaled.log`): the recovery
reconciler replays journaled security reductions through the owning `Mutate`, and `Mutate` journals every security
reduction. Each reconciliation therefore appended its replays to the journal again. `access.Replaying(ctx)` now marks
the replay context, and the journal hook skips it. The controls integration test asserts that the journal length is
unchanged after a repeat reconciliation. The mutation `replays-rejournaled` fails it on that assertion.

Prevention rules:

- A replay path that reuses the write path must carry an explicit marker that the recording hook honours. Assert that a
  second replay changes neither the domain nor the log.

## CP-073: Read the real shape before writing a drill oracle

**Nine-resilience drills, 26 November 2026**: two partition runs failed on oracle mistakes, not product defects
(`execution/maps-priority/nine-resilience/logs/partition-2-*`, `execution/maps-priority/nine-resilience/logs/partition-3-*`). The first counted the foreign-loop 404 and the edge's 429
`ROUTING_BUSY`/`RATE_LIMITED` backpressure as failures. The fix for that then over-narrowed what was allowed. Two restore
runs (`execution/maps-priority/nine-resilience/logs/restore-4-*`, `execution/maps-priority/nine-resilience/logs/restore-5-*`) asserted a binding field that the section read does not return (it
returns `document_json`), then a guessed state name (the states are `matched` and `review_required`).

Prevention rules:

- Before writing an oracle, read the emitting handler and print one real response. Assert only names that exist in
  the source.
- Classify expected refusals (unknown-ID 404, bulkhead 429 with Retry-After) by their documented codes. A failure
  count must never include them, and a fix must not drop a class the procedure allows.

## CP-074: Search a file's full history, merges included

**Nine-resilience receipt rebinding, 27 November 2026**
([decisions](../../execution/maps-priority/nine-resilience/DECISIONS.md#receipt-rebinding-multi-revision)): the
rebind tool searched `git log --raw HEAD -- <path>` and refused 12 receipts with "no commit on HEAD holds the
recorded digest". An index over every ref, the reflog and the kept snapshots then found all 146 digests, most of them
on HEAD. `git log` prints no diff for a merge commit, and its default history simplification follows only the
unchanged parent of a merge, so a version first written by a merge (a conflict resolution) never appeared. A second
defect: receipts that share one folder (`pr-5-followup/<SID>.json`) collided on a fixed `manifest.<stamp>.previous.json`
name.

Prevention rules:

- To find every committed version of a path, use `git log --full-history -m --raw --no-abbrev HEAD -- <path>`. Before
  reporting bytes as never committed, cross-check with an independent index (every ref and the kept snapshots).
- Name per-receipt side files after the receipt's own file stem, never after a fixed name. Test two receipts in one
  folder.

## CP-075: Check a cross-repository contract at the pinned commit

**Nine-resilience foundation regression, 27 November 2026**
(`execution/maps-priority/nine-resilience/logs/foundation-final2-2-deploy-contract-regressions.log`): after the batch,
two deploy tests failed. The batch had placed `security-journal-key` for the edge, which reads it through its compose
environment, but the test counted only files named in the local stack's `write_config`. The gateway test compared the
compose settings with `Food Delivery.nosync/ApiGateway` at `main`, which still needs `MAPS_ROUTING_URI`. The integration
gateway this deploy requires (338ab26) removed it. To check whether the failures predated the batch, the suite was run
in a worktree under the scratchpad. There the gateway test skipped (no sibling checkout), and that skip was nearly
read as a pass. The required gateway commit is now recorded in `deploy/java-integration.json`, and the test reads
the profile at that commit. The edge's environment counts as configuration. The mutations `compose-drops-gateway-setting`
and `edge-journal-key-unread` fail the two tests on their assertions.

Prevention rules:

- Pin the other repository's commit that a contract test checks against, and read the file at that commit, never a
  working tree's current branch.
- When comparing before and after, compare test-by-test outcomes (ran, skipped, passed). A skip is not evidence.

## CP-076: A LaunchAgent is not working until its first run is seen

Observed 27 November 2026 (`scripts/maintenance/archive_when_mounted.py install`). `launchctl print` reported the
agent `running` with `start on fs mount`, but the run wrote no lock, state or output. `sample <pid>` showed the
interpreter blocked inside `open()` of the script under `~/Documents`. A process launchd starts does not inherit the
terminal's privacy (TCC) grants, so macOS waits for the user to approve access to Documents (and to removable
volumes) for that interpreter. The installed plist also pinned a versioned Homebrew Cellar interpreter, which a
`brew upgrade` would break. The plist now names the stable `/opt/homebrew/bin/python3` (the mutation
`agent-pins-versioned-python` fails the plist test).

Prevention rules:

- After installing an agent, wait for its own receipt (a state file or report it writes), not the loaded state. If a
  run writes nothing, sample the process before guessing.
- Privacy approvals belong to the user. Name the exact interpreter and folders. Never click Allow for them.
- Point agents at a stable interpreter path, never a versioned Cellar binary.
- A one-off `launchctl submit` job is KeepAlive: it restarts after finishing, and `launchctl remove` then SIGTERMs
  the restart. Wait for the first instance's receipt and remove the job, and read a late traceback as that restart,
  not the checked run. The forced check on 27 November 2026 (`execution/maintenance/archive-when-mounted/launchd-forced-1.*`)
  passed, then showed exactly this. Because it did, cancellation now logs a structured `cancelled` line. Releasing
  `run.lock` on every exit is guarded by `run-lock-never-released`.

## CP-077: Prove a public contract through the production chain

Observed 27 November 2026 (release-admin batch, P15-T024). The P06 independent-client runs passed MIME, CORS and range
checks against `tests/e2e/serve-independent.mjs`, a fixture HTTPS proxy in front of maps-public and maps-assets. On the
owned Caddy -> ApiGateway -> maps-public chain the same request got 200 without an Origin header and 403 with a second
origin: Spring `globalcors` allows only the one first-party origin and runs at handler mapping, before `MapsCorsFilter`
and the backends' own `*` are consulted (`execution/maps-priority/release-admin/logs/hosting-run-1.out`). ApiGateway
`fa19d80` drops the Origin for public map data and answers exactly `*`; the mutants `public-map-data-first-party-only`
and `public-map-data-origin-forwarded` fail `MapsCorsFilterTest`.

Prevention rules:

- A contract the public relies on (CORS, cache, ranges, encodings) is verified through the deployed chain with a real
  foreign Origin, not only against the backend or a fixture proxy.
- When a backend sets a header a front component also manages, read the front component's configuration before
  trusting the backend's value.

Linked: CP-073 (read the real shape before writing an oracle).


## CP-078: Read the host's firewall loader before reloading it

Observed 1 December 2026 (Oracle staging, Phase 2 host baseline). After `scripts/deploy/host_setup.py` rewrote
`/etc/iptables/rules.v4` and ran `netfilter-persistent reload`, the live INPUT chain held every rule twice and Oracle's
`-A FORWARD -j REJECT` was still live. The image's `/etc/default/netfilter-persistent` sets
`IPTABLES_RESTORE_NOFLUSH=yes`, so the plugin runs `iptables-restore --noflush` and appends. The file itself was correct:
at boot the tables start empty. First-failure receipt: `evidence/deploy/oracle-staging/host/20261201T064453Z-converge.json`.
The same run's `rules_persisted` failure was the check's own defect: shell `$(cat file)` drops trailing newlines, so a
byte comparison of a file read that way always fails.

Prevention rules:

- Before reloading a host's persisted firewall, read the loader and its defaults to learn whether it flushes. Apply live
  rules with a flushing `iptables-restore` of only the tables you own, then restart Docker so it rebuilds its chains.
- Converge on the live state as well as the file: a step that runs only when the file differs never repairs live drift.
- Check the live chains for exact equality (duplicates included), and prove the result survives a reboot.
- Transfer file bytes for comparison as `base64 -w0 FILE`, never through `$(…)`.

Linked: CP-045 (boot a deployment as it really runs), CP-009 (separate a check's own defect from the product result).


## CP-079: Make a long upload resumable and keep its transport error

Observed 1 December 2026 (Oracle staging, Phase 3). `docker save | zstd | ssh 'zstd -d | docker load'` ran 14 min 45 s
and failed locally with `BrokenPipeError`. On the server, sshd logged no disconnect and the `docker load` chain was
still waiting 15 minutes later, which is consistent with a dropped network path. Neither side had keepalives, and the
ssh stderr pipe was never read, so the cause is inferred, not proven. The resumable redesign then hit 6 more drops on
the same link and recovered from all of them (`evidence/deploy/oracle-staging/images/20261201T074551Z-push.json`).

Prevention rules:

- Any transfer that takes longer than a minute or two over a user's uplink is chunked, content-addressed and resumable:
  skip chunks the target already holds, retry each chunk with a bound, and verify the whole digest before use.
- Read and classify every child process's stderr on failure, and route every failure through the structured log
  before the exception can escape.
- Set client keepalives (`ServerAliveInterval`) on long SSH sessions, and look for and stop orphaned remote processes
  after a failure.

Linked: CP-023 (safe actionable logs), CP-009 (an environment failure is not a product result).


## CP-080: Recreate containers when a mounted file changes

Observed 1 December 2026 (Oracle staging, Phase 5). `stack.py configure` rewrote the bind-mounted
`private/java-adapter.json` with the new public origin (`https://localhost:9443`), then `up` ran. Compose recreated the
gateway and proxy, whose environment changed, but left the edge running since 09:02:57 on the old origin. Every sign-in
POST was refused by the edge's Origin check (`maps_identity operation=otp cause=refused elapsed_ms=0`); a direct mTLS
call to the edge, bypassing the gateway, reproduced it. First-failure receipt:
`evidence/deploy/oracle-staging/stack/20261201T090641Z-verify.json`.

Prevention rules:

- Compose compares only the compose definition. When a rollout places files that containers mount, hash them and
  force-recreate on a change (`scripts/deploy/stack.py` `applied-generation`), and prove a second run restarts nothing.
- When a request is refused, find the refusing hop by its own log line and reproduce it at that hop directly before
  changing anything (CP-058).

Linked: CP-058 (attribute a failure to its hop), CP-045 (boot a deployment as it really runs).


## CP-081: Never feed a remote script through `bash -s`

Observed 1 December 2026 (Oracle staging, Phase 5). The rollout script was piped to `ssh host 'sudo bash -s'`. Its first
`docker compose exec -T` inherited stdin and consumed the rest of the script, so bash reached end of input and exited 0:
bootstrap, migrations and the full `up` never ran, and nothing reported failure.

Prevention rules:

- Send the script to a private temporary file and run it with stdin from `/dev/null` (`scripts/deploy/remote.py`
  `wrapper`); keep the regression test that reproduces the swallow.
- A remote step that must have happened is checked by its effect, never by the exit code of the shell that ran it.

Linked: CP-009 (separate a harness defect from the product result).


## CP-082: Never reuse an existing listener for a check

Observed 1 December 2026 (Oracle staging, Phase 5). The tunnel was planned on 8443, but an old local stack
(`maps-local-identity-proxy-1`) already listened there on the Mac. The first verify connected to it instead of the
tunnel; only its TLS check against the staging proxy's root certificate failed, which kept it from passing.

Prevention rules:

- A check that opens a tunnel or port refuses to start when the port is already taken (`tunnel_port_in_use`) and always
  uses the connection it opened itself.
- Pin the trust anchor of the system under test, so a wrong peer fails rather than passes.

Linked: CP-045.


## CP-083: Read a publish workflow end to end before dispatching it for another project

Observed 1 December 2026 (Oracle deployment, Phase 6), before anything ran. Maps needs an ApiGateway image built from
`codex/maps-production-integration`. ApiGateway's own `build-and-push.yml` pushes to `food-delivery/api-gateway`, then
commits that digest as labouffe's pin in `Deployment/env_deployments/dev/api-gateway.env` on `main`, then runs
`retention.py --keep 0`. Dispatching it on the Maps branch would have repinned labouffe's production gateway and deleted
the image it runs.

Prevention rules:

- Before dispatching another project's workflow, read every step that writes: registry paths, commits to other
  repositories, and retention or deletion.
- Build a borrowed component in the consuming project's own workflow, into its own registry path
  (`.github/workflows/publish-images.yml`, `maps/` only). Have a unit test refuse the other project's paths and pin files
  (`tests/deploy/test_registry.py`).

Linked: CP-013 (reuse tooling, but not its side effects).


## CP-084: A pinned package version can leave its repository

Observed 1 December 2026 (Phase 6). The admitted PostGIS image pins `postgresql-18-postgis-3=3.6.4+dfsg-2.pgdg13+1`. The
main `trixie-pgdg` suite now serves only 3.7.0; 3.6.4 remains only in `apt-archive.postgresql.org` `trixie-pgdg-archive`.
Found by reading the suite's `Packages` index before writing the build.

Prevention rules:

- When a build pins an OS package version, check the repository's current index before relying on it.
- Fetch the exact `.deb` by URL with its index SHA-256 (`ADD --checksum=…`, `deploy/Dockerfile.postgis`) instead of
  letting apt resolve it, and never relax the pin to whatever the suite serves today.

Seen again 1 January 2027: Alpine edge replaced `sqlite-libs` 3.55.0-r0 with 3.55.0-r1, and publish-images run 53110332287 stopped at
`deploy/Dockerfile.postgis` before anything reached the server. The pin moved to r1 after its index entry and
Alpine's security database were read: the same SQLite release with the same single dependency on musl, and two advisories fixed that r0 has.
A changed `-rN` can be a security fix, so read it as one. The same review found that the build's musl check compared the output of
`apk info -v musl`, which is a description and a size without a version; it now compares the installed version.

Linked: CP-045.


## CP-085: A pinned Java commit still resolves its library snapshots at build time

Observed 1 December 2026 (Phase 6, publish-images run 46638055649). IdentityService at the pinned commit `60793156` failed
`OpenApiGenerationTest`: its committed `openapi.json` lacked `TABLE_BILL_CREDIT_OVERRIDE`. The commit takes `common-*`
as `1.0-SNAPSHOT` from GitHub Packages, and the snapshot published on 24 November added that audit action. The commit
had passed locally on 27 November against an older `~/.m2` snapshot. IdentityService main `4754998` carried the updated
spec and differed from the pin only in `openapi.json`. Confirmed with `git diff 60793156 origin/main`.

The same run's ApiGateway `MapsStandaloneProfileTest.streamedAreaOverflowNeverReachesTheEdgeAsATerminatedBody` reported
"the edge received none". It failed on every GitHub `ubuntu-24.04-arm` run (8 of 8) and passed on macOS and in
`maven:3.9-eclipse-temurin-21` with `--cpus=2`. Two of my explanations were wrong: a timing flake, and an edge that never
received the request. That second one came from a thread dump read only to its first 60 lines.

Diagnostic run 46647370892 caught the real cause:
- the fixture edge read `IOException: end of stream reading chunk header`, the correct aborted-stream outcome;
- try-with-resources then closed the body, and the JDK chunked stream rethrew the same exception instance;
- `addSuppressed(self)` raised `IllegalArgumentException`, which escaped `catch (IOException)`, so nothing was recorded.

The fix is ApiGateway `438e3df`: a separate close, with assertions unchanged. It was proven 3/3 with the full build on
the arm runner (run 46647834894), and a gateway that terminated the body made it fail.

Prevention rules:

- A Java pin names source, not a build. Before dispatching, compare the pin with the repository's current main and
  library publish times. Pin the commit whose committed generated files match the libraries CI resolves today.
- A test that passes locally but fails on the CI runner is not a flake until a run on that runner shows why. Instrument
  it on the runner: record every exception type the fixture can raise, not just the one it expects. Read the whole
  dump before drawing a conclusion.
- Never wrap a fixture's request-body read in try-with-resources when its catch decides the outcome. Read in
  try/catch and close the stream separately.
- Keep the first failing run's log. Prove the fix on the same runner the gate uses before re-pinning.

Linked: CP-083, CP-084.


## CP-086: A fix committed only in a review clone is lost

Observed 1 December 2026. The PR-25 review (18 November) fixed the Maps gateway's public directions JSON preflight
(ApiGateway `4a94bc4`, P05-T013: allow `Content-Type`). It was committed in `MapsDependenciesClones.nosync/
ApiGateway-pr25-review` and never pushed. The final review then verified gateway `28d3a6eb`, which lacked it, and
`main` refused that preflight with 403 for two weeks. Found by checking every clone for commits absent from every
remote branch. Restored as ApiGateway PR #5: red 403 on main `268c666` without it, green with it, suite 159/159.
Merged as `7a127e66`.

The same scan found the IdentityService review commit `1958985` superseded: IdentityService `3e7c80a` and MapsService
`8f1d14083` replaced it with the `/internal/maps/v1/ready` operation. The other clone edits were local experiments,
including one that reverts a committed timeout fix, or untracked run files.

Prevention rules:

- Push a review clone's fix to its review branch and open the PR the same day, or record it as abandoned.
- Before closing a review or deploying, list every clone commit that no remote branch contains
  (`git branch -r --contains HEAD` is empty). Then prove each one either merged, superseded (name the replacing
  commit) or abandoned.

Linked: CP-085.

## CP-087: A secret-backend migration is also a data and runtime migration

Observed 2 December 2026 (Oracle deployment, Phases 7–8). The first VM-only Vault implementation used the wrong OCI
bundle command for CLI 3.97.1, omitted required `--key-id`, and assumed a new secret ID was immediately visible. The VM
also lacked `keytool`. After those fixes, the persistent identity database still had its old role password, and edge
rejected a relay key encoded as padded standard Base64 instead of unpadded Base64URL even though relay TLS succeeded.

Prevention rules:

- Query the target VM's actual CLI help. Create secrets with the required encryption key, read bundles with
  `oci secrets secret-bundle get`, and re-query new IDs by name with bounded attempts instead of trusting the create
  response or an immediate listing.
- State every runtime key's byte length and text encoding. Test the decoded bytes, preserve key material when changing
  only its encoding, and prove atomic reruns. Never print the value while diagnosing it.
- `POSTGRES_PASSWORD` initializes a role only on an empty volume. Reconcile existing role passwords over protected
  stdin before starting the application, and reconcile host prerequisites such as `keytool` through `host_setup.py`
  with a named check.
- Keep first-failure evidence and use stage-specific, allowlisted diagnostics; successful file presence alone does not
  prove the application can consume a secret.

Verification: consecutive `secrets_ok` runs, relay TLS status 0, 11/11 service checks, 10/10 image checks, 15/15 public
checks, the isolated Caddy contract, and 58 deployment tests. The owning Phase 7 and Phase 8 records retain run IDs and
unit lessons.

Linked: CP-081, CP-082.

## CP-088: A bind-mounted file changes without recreating its container; fakes shaped like guesses hide real formats

Observed 3 December 2026 (Oracle deployment, PR #29 review). `stack.py up` recreated containers only when a hash of
`private/` and `compose.env` changed. Compose never recreates for a changed bind-mount source, and a bind mount pins the
source inode: `configure` and `origin_certificate.py` replace the Caddyfile, `/srv`, the identity settings and the
origin certificate by rename, so a running proxy could keep serving the old certificate or a deleted tree. The VM CA
had the same 365-day lifetime as its leaves and was never renewed. While fixing these, two new defects passed the unit
tests and failed only on the VM: the Vault fetch guard expected `ocid1.secret.*` because the fake OCI binary printed
that (real IDs are `ocid1.vaultsecret.*`), and the CA-key uniqueness scan used `find -size 2k`, which never matches the
2484-byte RSA-3072 key (GNU find rounds up to 3k).

Prevention rules:

- Every bind-mount source (file or directory, content and inode) is part of the recreate generation. A renewal script
  that replaces a mounted file names the `up` that loads it, and a verify check compares what is served with what is
  installed (`origin_strict` fingerprint).
- A CA lifetime exceeds leaf lifetime plus renewal window, is itself checked for renewal, and rotation reissues every
  leaf and store.
- A test fake prints identifiers and formats copied from the real service's documented or observed output, never a
  convenient guess; a format guard derived from the fake is checked against one real value before rollout.
- `find -size N` matches a rounded unit size, not a bound: use `-size -N` for "smaller than".
- A remote check prints named failures (`failed: bad_secret:<file> ca_key_not_unique:<n>`) so `remote_failed` is never
  the only evidence.

Verification: each new guard shown red against its defect and restored; 77 deployment tests; live `stack.py up`
recreated once and then reported `recreated: false`; 17/17 public checks through `maps.labouffe.in` including synthetic
sign-in and revocation; the five-case Caddy contract against the production directives; 10/10 images.

Linked: CP-087, CP-081.

## CP-089: Order deploy stages by what each one reads, and stage dependencies the health chain cannot hold

Observed 3 December 2026 (Oracle Phases 9 and 11, PR #30). The first deploy that added a secret variable
(`MAPS_MARTIN_DSN`) stopped at `compose pull`: compose interpolates every `:?` variable even when it only pulls, and
`secrets.env` was refreshed by a stage that ran after pull. The next deploy recreated every service at once:
`maps-public` reads every tile from Martin at startup, started before Martin listened, and restarted once. The
checks right after the recreate (`sign_in`, `revoked_like_unknown`, `map:*`, `origin_closed`) failed and passed on
a settled re-run. Three later `up` runs failed in compose itself ("dependency martin failed to start … No such
container") and left services Created, a partial outage that only a plain `up --no-deps` of the rest repaired.
Isolated probes on the VM (two shapes, three runs each) did not reproduce it. Two agent sessions were rolling
out to this VM at the same time, which is the most likely cause (not proven); `up` now holds an exclusive VM lock.

Prevention rules:

- A stage runs after every stage that writes what it reads: secret files and `secrets.env` before any compose
  command, including pull. A test asserts that order (`test_operate.Order`).
- A service that reads another at startup depends on it with `service_healthy`, and the dependency has its own
  health check of the endpoint the reader uses (Martin `/health`).
- One rollout at a time per host: `up` takes an exclusive lock, and a session checks for other sessions working on
  the same host before any live operation.
- A service with dependants that a recreate can break starts in its own `up` step before the rest
  (`STARTED_FIRST`), so the final `up` never recreates it.
- Restart policies ignore `depends_on` at boot. A host that reboots stops its compose stack with compose at shutdown
  and starts it with compose `up --wait` from a boot unit (not `Requires=docker` when `live-restore` is on), and a
  reboot drill checks restart counts.
- Compose `up` stderr goes to a runtime log that failure diagnostics tail, and psql output stays out of it because it
  can echo role passwords. An unexplained failure is recorded as unknown together with the probes that did not
  reproduce it.

Verification: the order test and the `STARTED_FIRST` test shown red; deploy `20261203T043524Z` 64/64, then
`deploy --expect-noop` reused every mutating stage with 0 pulled and 0 recreated.

Linked: CP-080, CP-088.

## CP-090: Parse a CLI listing from the host's real output; check a published image's first-run path

Observed 3 December 2026 (Oracle Phase 11, PR #30). `prune` listed images with
`{{.Repository}} {{.Digest}} {{.ID}}` and matched three fields. Docker 29 with the containerd image store prints no
Digest for a digest-pulled image, and its ID is the manifest digest. Every line had two fields, so the dry run
reported nothing to prune while five stale Maps images remained. The first restore drill then showed only
`remote_failed`: the script exited 1 after printing `failed:scratch_database`, and `remote.run` drops stdout on a
non-zero exit. The cause was the published PostGIS image. `Dockerfile.postgis` installed the upstream init script as
0755, and `docker-entrypoint.sh` *executes* an executable init script instead of sourcing it, so the script lacked
the `psql` array and a fresh volume failed initdb with exit 127. The live database had worked only because its volume
already existed.

Prevention rules:

- A parser of CLI output is tested on a line copied from the target host's real output, and an unrecognised shape
  raises a named error instead of being skipped.
- A remote drill reports every failure as a named line and exits 0, and its result is judged from those lines.
- A database image is checked by initialising a fresh volume with the exact published bytes, not only by running
  against an existing volume. Upstream entrypoints that source an init script need it non-executable.

Verification: each guard shown red; `prune --apply` removed exactly the five stale Maps images and `verify` stayed
green; a fresh-volume probe of the pinned image with the init script at 0644 sourced it and loaded PostGIS 3.6.4;
`restore-check --local` `20261203T045046Z` passed with 127 tables equal.

Linked: CP-088.

## CP-091: Compare the pins you hold with the pins the host runs before calling it drift

Observed 3 December 2026 (Oracle Phase 11 close-out). A session whose local `main` was 14 commits behind
`origin/main` ran `stack.py images --check` and `reconcile`: 10 of 13 services failed as image drift. The VM was
fine. Another session had merged PRs #32 to #37 and rolled out `deploy/pins` hash `69dd80ab…`, while the local checkout
still held `bdf29054…`; after `git fetch` and a fast-forward the same commands passed 13/13. The same session was
about to repeat the Phase 11 prune, reboot and rollback work that the merged checklist already recorded. The receipts
carry `pins_sha256`, and a receipt newer than the checkout's last pin commit with a different hash is the tell.

Prevention rules:

- Before any live operation or drift diagnosis, `git fetch`, compare `deploy/pins` with `origin/main`, and compare the
  `pins_sha256` of the newest receipts in `evidence/deploy/oracle-staging/` with the local one. A mismatch means
  stale checkout or a concurrent rollout, not drift. Read the merged checklist before starting work it may describe.
- A live drill that edits a pin file (`deploy --rollback`) restores it from git afterwards and ends with
  `deploy --expect-noop`.
- `compose.env` content is in the recreate generation, so any pin change recreates every container that reads it (12
  of 13 here, database included). Plan a one-image rollback as a stack restart.

Verification: after the fast-forward `images --check` 13/13 and `reconcile` `undeclared: []`; rollback drill
`20261203T073013Z-deploy`, roll-forward `20261203T073449Z-deploy`, `--expect-noop` `20261203T073706Z-deploy`.

Linked: CP-089, CP-086.

## CP-092: Prove a pre-identity refusal with the edge's own event count, not the status code

**Lazy gzip inflation, 3 December 2026** ([record](../../execution/maps-priority/compressed-bodies/DECISIONS.md)): the gateway returned the
right 413 for an over-limit gzip body, so the Java unit test passed, yet the owned stack showed four edge identity events first.

- The decompression ran in `getBody()` while the chain was already forwarding, so the edge opened the request and resolved identity.
- Only the stack harness, which counts edge events and table digests, saw it; the status code and the unit assertions looked correct.

Prevention rules:

- For a limit that must refuse before identity, assert the downstream was never invoked (a chain counter in the unit test) and the edge
  event delta is zero on the stack.
- Inflate or buffer before `chain.filter`, never inside the body supplier.
- Exclude the edge's background `reconcile` events from event deltas, and wait for `stack up` to finish before starting a harness.

Linked: CP-058 (attribute a refusal to the hop that sent it), CP-059.

## CP-093: Find what a bounded fixture service assumes before planning real data for it

Observed 3 Dec 2026 (Phase 9, OSM India basemap, H6). The task read "build the national basemap on the VM and deploy it". The
facts that decided the work were only in the source and the earlier receipts:

- The national build already existed (3.35 GB MBTiles, SHA-256 `a9c3c21c…`, `build.json`, QA receipt) and its hash matched; a
  second build would have repeated 28 Oct work. `LOCAL-INDIA-BUILD.md` and the ledger's `national_*` keys found it.
- `internal/publicmaps` and `internal/mapassets` were written for a bounded synthetic snapshot: they refuse anything not
  `synthetic: true`, read the whole archive into memory (8 MiB cap), hold at most 256 verified tiles in memory, hard-code the
  fixture attribution ("no actual India coverage") and pin the style at nine layers. Real data meant changing Go images.
- Images reach the VM only through the GitHub workflow and OCIR digests, so a Go change cannot deploy without a commit and push.
- `stack.place` builds the managed trees in memory and the rollout generation hashes every file in them, so a 3.3 GB archive
  must live outside them.

Prevention rules:

- Before planning real data for a fixture-shaped service, list its gates and limits by reading the loader, and check the earlier
  build receipts for a reusable artifact; size the transfer path (memory, hashing) before choosing where the file goes.
- Check how a code change reaches the host (image build, pins) before promising a deployment; if it needs a commit or push the
  session may not make, finish and test everything else, change nothing live, and say what is blocked.
- A guard that admits real data names the exact source hash in Go, Python and the user's decision record, with a unit test
  per refused combination and a mutation per condition (`tests/deploy/mutations/phase9.json`).

Linked: CP-045 (boot a profile as it will really run), CP-088 (recreate generation covers map-data trees).

## CP-094: Read a remote helper's stdin contract before sending data through it

Observed 3 Dec 2026 (Phase 12, `national_services.py push`). The first live push failed at stage `manifest`.
`remote.run(target, script, …, input=data)` sends `input` *instead of* `script` (`scripts/deploy/remote.py` `run`:
`input=(script if input is None else input)`), and the remote wrapper saves stdin to a temp file and runs it with
bash. So the 5,606 manifest lines ran as shell commands, and the intended `cat > manifest` was never sent. The unit tests had mocked
`remote.run` as if `input` were the script's stdin, so they passed. The same shape was in
`national_services_check.py`. A second run then failed at stage `space`: `df` on the data directory printed
nothing because the directory does not exist before the first push.

Prevention rules:

- Before passing data to a remote helper, read how it builds the ssh command and what stdin is for. Data goes over
  a plain `ssh … 'cat > file'` (`national_services.send`). A path list travels base64-encoded inside the script
  (`national_services.remove`), never as script text.
- Mocks follow the real helper's argument semantics. A test asserting "data reached the file" must not mock away
  the transport that carries it.
- Measure free space on a directory that already exists (the volume's mount or parent), and refuse when the
  output is not a number.

Linked: CP-088 (fakes shaped like guesses hide real formats), CP-090 (parse a CLI from its real output).


## CP-095: A live API check is not the browser journey; run the client's own validator on live answers

Observed 3 Dec 2026 (Phase 12, after the ApiGateway PR #7 merge redeploy). `national_services_check.py` was 13/13
green, yet in a real browser on maps.labouffe.in two routing journeys failed:

- Every successful route was refused as "The route response is inconsistent". The release service derived
  `coverage_source_release_id` by copying a digest into UUID layout (`uuidOf`, `ac4a79b5-4db8-f4b1-e8fe-…`), and
  `apps/web/src/map/directions.ts` `checkDirections` requires RFC 4122 v4. The check never read that field.
- A stop with no road within 50 m (the "Mysuru" settlement point inside the palace grounds) answered 503
  GRAPH_UNAVAILABLE, shown as "Map services are temporarily unavailable": Valhalla's 400 error 171 fell through to
  the outage branch. The check's corpus stops all sit on roads.

Prevention rules:

- When the browser re-validates a response, the live check runs that same validator on a live answer
  (`scripts/deploy/web_directions_check.mjs`, check `browser_accepts_route`), not a re-statement of it.
- Ids derived from digests are formatted to the shape the consumer enforces (`uuidOf` sets the v4 version and
  variant bits; `TestUUIDOfIsVersion4`).
- Classify engine errors by their pinned native codes; caller input (171 no nearby road, 442 no path) is a 4xx with
  an actionable message, never the outage code. Include an off-road stop in live checks (`limits`).
- After a deploy that changes a user journey, open it once in a real browser before reporting it done.

Linked: CP-088 (fakes shaped like guesses hide real formats), CP-094.


## CP-096: Deleting a tree that holds a Go module cache needs a read-only-safe delete

Observed 4 Dec 2026 (disk cleanup). `clone_retire.py --apply` archived and verified
`MapsService-next-java-combined-runtime` to the drive, then `shutil.rmtree` stopped with
`PermissionError` inside `.tools/go-path/pkg/mod/...`, because Go writes its module cache read-only.
The clone was left half deleted and the other named clones were not processed. Its test fixture had
no read-only directory, so the gap was invisible.

Prevention rules:

- Delete trees through `clone_retire.remove_tree` (makes a refused entry's parent owner-writable and
  retries once); `offload_to_drive.py` reuses it.
- Fixtures for deletion code include a read-only module directory
  (`test_retire_archives_unique_ignored_files_then_deletes`, proved red with plain `rmtree`).
- After a partial deletion, reverify the archive manifest and the head commit on the remote before
  removing the remainder; do not rerun the audit on a half-deleted clone.


## CP-097: A long job on the VM runs detached; its oracle query uses an index and compares like with like

Observed 4 Dec 2026 (Phase 12 H12a, national Nominatim on the Oracle VM).

- `national_search.py corpus` ran its probe through one `remote.run` ssh session. Six POI sample queries were bare
  geography `ST_DWithin` filters over the 10.7M-row `placex`, each a sequential scan (76 s). After 588 s the ssh session
  ended with exit 255 (cause not observed) while the VM kept running, and the whole result was lost.
- A recorded engine answer centred on 77.5946, 12.9716 was compared with the corpus case centred on 77.6101, 12.9759.
  That looked like "Nominatim misses the nearest café" (16 of 58). Against its own centre, the engine passed the live
  rule in all six cases.
- During the import, the container's `memory.peak` read the 4 GiB cap because it counts reclaimable page cache. Real
  use was about 1 GB of anonymous memory (`memory.stat` `anon`).

Prevention rules:

- Anything that may run for minutes on the VM is sent as a file over plain ssh (CP-094), started detached
  (`setsid nohup … ; echo "PROBE_EXIT $?"`) and polled (`national_search.py probe`). Builds are owned containers with
  stage logs (`national_search.py start|status`).
- A PostGIS sample over a national table puts an index-usable box filter (`geometry && ST_Expand(point, d)`) before
  the exact geography test. Prove once that the result equals the full scan (`box_degrees`: 0.17 s, same rows in all
  six cases).
- Before calling an engine answer wrong, compare it with the oracle for the same request: same centre, radius and
  category.
- Container memory is reported from `memory.stat` `anon` (sampled to `memory.tsv`), never from `memory.peak` alone.
- Raising a build's CPU cap mid-run means a clean stop (`docker stop -t 300`, Postgres checkpoint) and a resume
  (`--continue indexing`). Indexing went from 635 to 1,930 rows/s at 4 threads (user decision, 4 Dec 2026).

Linked: CP-094, CP-095.

## CP-098: An image swap changes the users, versions and syntax every consumer assumed

Observed 5 December 2026, deploying pins `62a20d7fa` (the supply-chain rebuilds) to the Oracle staging VM. Each stop was
a consumer still written for the image that was replaced:

- **uid.** PostGIS moved from Debian (postgres uid 999) to Alpine (uid 70). `install-secrets.sh`, `vault_secrets.sh` and
  `stack.py`'s secrets check still used 999, so the database could not read its TLS key (`Permission denied`) and the
  spatial database stayed down. `vault_secrets.sh` also set the owner only on its staging copy and skipped the move of an
  unchanged value, so the installed password file kept the old owner even after the uid was corrected.
- **Data directory.** The Alpine image cannot reuse a glibc-initialised volume (collation); both database volumes were
  recreated (user, 5 Dec: "delete old data and recreate new").
- **Config syntax.** Martin 2.0 substitutes `${VAR}` only in plain YAML scalars; a quoted `'${MAPS_MARTIN_DSN}'` reached
  the connection pool literally.
- **Reported version.** Valhalla moved to 3.9.3 in the image constants, but `internal/routinggraph/pool.go` still
  required `/status` version 3.9.1, so the national release service refused to start. The graph on the VM is still
  the 29 October 3.9.1 build.
- **Floating base tag.** `Dockerfile.search` was `FROM mediagis/nominatim:5.3@…`; the rebuilt image ran 5.3.3 while the
  national index and `nationalrelease.EngineVersion` were 5.3.2, so the release service waited out its 600 s search
  deadline (`search_engine_unavailable`). The base is now `5.3.2@sha256:71ffe5…` (the arm64 manifest of that tag), tied to
  the config and the Go constant by `tests/deploy/test_national_search_engine.py`. An engine that owns built data moves
  only with a rebuilt index.
- **Pins and clones.** Local `main` was one commit behind the newest pins (the older redis digest had been deleted by
  OCIR cleanup), and the Java Deployment clone lacked the pinned commit.
- `remote.run` discards stderr, so each `remote_failed` needed a manual rerun to see the cause.

Prevention rules:

- When an image's base or engine changes, list programmatically every place that reads its uid, version string,
  data-directory format or config syntax (`git grep` for the old value across `deploy/`, `scripts/`, `internal/`),
  derive each from one constant, and test them together.
- Owners and modes go on the installed file, not only on a staged copy that may not be moved.
- Before `stack.py deploy`, `git fetch` and compare `main` with `origin/main`: pins live there.

Fixes and tests: `stack.POSTGRES_UID` (`test_every_database_owner_is_the_alpine_postgres_uid`), the installed-file chown
(`Vault.test_modes_and_rerun`), Martin plain scalars (`test_martin_reads_the_national_archive_and_has_its_own_vault_role`),
`routinggraph.EngineVersion` (routinggraph tests). Each was seen red with the old value.

Linked: CP-089, CP-090.

## CP-099: An unbounded wait on a workflow run hangs silently

Observed on 5–6 December 2026: a hand-written background chain (foundation-checks → publish-images → pins → deploy)
waited for `gh run list -w foundation.yml -c d291e50cc`. `gh run list --commit` matches only the full 40-hex sha, so the
lookup returned `[]` forever while the run itself had passed in 7 minutes. The `until` loop had no deadline and wrote
nothing, so the chain sat for four hours and staging stayed without search, postal and routing.

Prevention rules:

- Ship with `python3 scripts/deploy/ship.py` (`--skip-publish` when the pins are current). It resolves the full sha,
  bounds every wait (foundation 25 min, publish 30 min, a run must appear within 3 min), picks the publish run created
  after its own dispatch, deploys, and fails unless postal, routing and search are available under `features`.
- Any new wait gets a deadline and a named failure, and logs a structured line per stage.

Fixes and tests: `tests/deploy/test_ship.py` (short sha refused, missing/timeout/failed runs, runs before the dispatch
ignored, the live `features` shape). The short-sha and capability-shape tests were seen red with the old behaviour.

Linked: CP-098.


## CP-100: A file name shared by two owners gets overwritten by the older one

Observed 7 Dec 2026 (Oracle Phase 10, labouffe identity). The edge reads `/run/maps/identity-ca.pem`. Until Phase 10 the VM's
`internal_ca.sh` wrote that file as a copy of `maps-internal-ca`, and also renewed every certificate whenever the file
differed from that CA (`cmp ca.pem identity-ca.pem || renew=1`). Sending labouffe's CA under the same name from
`stack.py configure` alone would have been overwritten on the next secrets run (and would have forced a full reissue every
deploy), so the edge would have distrusted labouffe again with no error naming why. Found by enumerating every writer and
comparer of `identity-ca` before the change.

Prevention rules:

- When a runtime file changes owner, list every writer and every check that reads or compares it, programmatically, and
  remove the old writer in the same change.
- Pin the new ownership with a test that runs the old writer against the new file
  (`test_labouffe_identity_ca_is_never_touched`; mutation `vm_ca_overwrites_labouffe_ca` in
  `tests/deploy/mutations/phase10.json`).
- A cross-server trust (labouffe trusts `maps-internal-ca`) makes the VM CA's rotation a coordinated change: record it in
  the owning phase's human-responsibility, not only in a comment.

Linked: CP-098.


## CP-101: Shell text built inside a Python string loses its escapes

Observed 7 Dec 2026 (Phase 10). A generator wrote the identity probe with `\r\n` and a line-continuation backslash inside
an ordinary (non-raw) Python string; the file received real CR/LF and a joined line, which `bash -n` alone may still
accept. The same day a fake `docker` in a test lost the inner quotes of a `case` pattern through the same escaping, so a
stand-in leftover went unreported in the test until the fake was run and its output compared.

Prevention rules:

- Keep remote shell in `r"""..."""` constants (as `stack.py` does) and edit them in place, not through a second Python
  string layer.
- Test the rendered script by running it against fake binaries (`LabouffeIdentityChecks` in
  `tests/deploy/test_public_ingress.py`) and assert the exact markers, not only that it parses.
- A fake's `case` patterns match loosely (`"ps -a --format "*`) rather than re-quoting a format string.

Recurrence, same day: the fake `openssl` printed the HTTP status line at the start of a line, so the probe's
`grep '^HTTP/1...'` passed every test. Against labouffe, OpenSSL 3 ends the TLS 1.3 session-ticket hex dump without a
newline and the status line starts mid-line, so `identity_reachable` would have failed on a healthy listener. Found by a
read-only preflight from the VM before deploying. Shape a fake from captured real output (redacted), not from the
expected format (CP-088), and run the real tool once before the first deploy that depends on its output.


## CP-102: A skip-publish deploy ships commits foundation CI never checked

Observed 7 Dec 2026 (Phase 10 and the map asset release). `ship.py --skip-publish` deployed `55db62a5d`, which added
labouffe's CA as `deploy/identity/labouffe-maps-identity-ca.pem`. Only the next full `ship.py` ran foundation-checks
(run 47763002756), and the repository guard failed on that path: it refuses every `*.pem`, whatever the content. The
same day the user saw "Invalid map asset release." on staging: `1df027786` grew the bundle's glyph ranges (17 files to
42), but the browser's `verifyAssets` still required exactly 17. No test compared the two lists, and the stack checks
read the server's set, not the browser's.

Prevention rules:

- `--skip-publish` skips foundation-checks. Before it, run `python3 scripts/dev/repository_guard.py` and the affected
  suites locally, or ship a commit whose foundation run already passed.
- A public certificate tracked in Git is a `.crt`. `test_the_ca_is_public_tracked_and_passes_the_repository_guard`
  runs the guard on the configured file (proved red on the `.pem` name).
- A browser check derived from a server list names the same entries and has a parity test
  (`TestBrowserRequiredAssetsMatch` ties `REQUIRED_ASSETS` in `load.ts` to `RequiredAssets()`; proved red by dropping
  one glyph).

**Recurrence, 11 December 2026 (P15-T007 PostGIS extension fix):** a full `ship.py` stopped at foundation-checks run
48802895308, so nothing shipped. `0dda1f7c8` changed both `deploy/postgis` init scripts, but
`test_registry.PostgisInputs.test_init_scripts_are_the_bytes_p02_recorded` still pinned their old SHA-256. The local
checks before the commit covered Go, the contracts and the repository guard, but not the CI `deploy` stage. Run
`python3 scripts/dev/ci.py` (all 17 stages) before pushing anything that ships; it passed after the fix (`ead05f992`,
`evidence/P03/ci-runs/20261211T143922.798101Z`).

Linked: CP-066, CP-088.


## CP-103: A shared UI package installed on its own duplicates React

Observed 7 Dec 2026 (SharedSignInUI Phase 1, FoodDeliveryAppUI `packages/labouffe-ui`). An `npm install` inside the new
package gave it its own `node_modules` with a second React and csstype. labouffe's full vitest run then failed 802 of
1790 tests (invalid hook calls), and `tsc` failed in `StatCard` on mismatched `CSSProperties`. Nothing in the package
itself was wrong.

Prevention rules:

- A package inside an app repository has no lockfile or devDependencies of its own. It builds with the root toolchain:
  `npm ci` at the root, then `npm --prefix packages/<name> run build`. Runtime libraries are `peerDependencies`.
- The consumer (Maps) installs a built copy, not a link (`install-links=true`, `file:.labouffe-ui`), and
  `labouffe_ui.py check` compares both the build and the installed copy with the pinned digest before every web build
  (`tests/foundation/test_labouffe_ui.py`, proved red on a drifted copy and on a symlink).
- Compare the full vitest outcome test by test with the baseline (`scripts/testing/vitest_outcomes.py`), with moved
  files mapped one by one: directory-prefix mappings also matched files that stayed put (CP-063).

Linked: CP-063, CP-075.


## CP-104: Unlayered host CSS and shared utility names collide

Observed 10 Dec 2026 (SharedSignInUI Phase 3). Maps' `style.css` declared `.grid{position:absolute;inset:0;…}` for a
decorative background. The shared session-limit modal's close button uses Tailwind's `grid` utility. Maps' rule is
unlayered, so it beats the package's layered utilities and would have turned the close button into a full-panel
background. The first sign-in screens looked right because the modal only opens at the session limit. Maps' global
element rules (`button{min-height:44px}`, `h2`, `p`) had the same reach.

Prevention rules:

- `shared_signin_ui.py phase3` compares the package's compiled class names, custom properties and `@keyframes` with
  every Maps stylesheet and `className`, and requires Maps element rules to sit under `:where(.app)`. Each check was
  proved red with a planted rule.
- The package's preflight is wrapped in `@scope ([data-lb-ui])` and its overlay portals to `<body>`, so neither side's
  resets reach the other.
- Rename the host's class rather than adding specificity to beat the package.

Linked: CP-103.

Recurrence note (harness, same day): `scripts/e2e/maps_session.py` started browsers as soon as cloudflared logged a
registered connection. Four runs were then lost to `ERR_NAME_NOT_RESOLVED` or first-navigation timeouts on the new
Quick Tunnel name. The runner now waits, for at most 90 s, until the origin serves HTTP 200. On the next run it waited 77 s
through `gaierror`, then the suite passed 25/25.


## CP-105: A path probe through an SPA fallback gets 200 HTML

**P15-T007 staging boundary probe, 11 December 2026**
([record](../../execution/maps-priority/staging-nine/DECISIONS.md)): `/public/<revision>/../catalog` and its
`%2e%2e` form answered 200 `text/html`, which the first verdict read as the public service serving a catalogue. Caddy
had normalised the dot segments to `/catalog`, which matches no gateway route and falls through `try_files` to the SPA
`index.html` (same SHA-256 and 400 bytes as `/`). The enumeration check already applied this rule; the revision-variant
check did not.

Prevention rules:

- Fetch `/` first and record its hash. Classify any 200 `text/html` with that hash as the SPA fallback, never as a
  reachable service, in every probe family, not only the first one written.
- Keep the first run that misread it (`runs/P15-T007/20261211T124639Z`) and plant a served variant in a unit test to
  see the corrected check go red.


## CP-106: Patching a mirrored image leaves its upstream running elsewhere

**P15-T002 supply-chain fix, 12 December 2026**
([record](../../execution/maps-priority/staging-nine/DECISIONS.md)): Valhalla went from a mirrored upstream image to a
built one with Ubuntu's security updates. Staging and the new pin then scanned clean, but supply-chain-scan run
48900081381 still failed. `ci_scan.image_inventory` only treats an upstream reference as covered when a pin *is* it or
mirrors it. The P02 entry the ~55 probes read, both national routing scripts, `Dockerfile.routing`, the native road SDK
and the national routing build's Go constant still named and ran the unpatched upstream digest. That same digest was
also the routing engine's *identity*, recorded in graph releases, saved routes and road-inventory seals.

Prevention rules:

- When an image stops being a mirror, list every reference to the old digest with `git grep` and sort each one: does it
  run a container, or is it only an identity? Point every runtime reference at the pin through
  `pins.py --sync-references` (`SYNCED`); never hand-edit a reference to a moving pin.
- Keep an identity separate from the runtime image. A pin changes with every publish, so a graph identity tied to it
  would invalidate the deployed graph and every saved route on each Maps commit.
- Build the pin for every platform a consumer runs (probes use amd64 too) and base it on the upstream multi-platform
  index, not one member.
- `test_no_live_file_runs_the_upstream_valhalla_image` bans the upstream name outside the identity holders. It was seen
  red with the old digest put back in `serve_routing.py` and `Dockerfile.routing`.

## CP-107: A ship invalidates every staging receipt that hashes deploy/pins

**Staging-nine batch, 12 December 2026**
([record](../../execution/maps-priority/staging-nine/DECISIONS.md)): the P15-T007 receipt listed `deploy/pins/*.env`
among its inputs. The two ships for P15-T002 rewrote those pins, so `acceptance_batch.py --finish` failed with
`invalid_delivery_contract` (digest mismatch). That is correct: the receipt described images staging no longer runs.

Prevention rules:

- After every ship, run `acceptance_batch.py --finish` before recording anything else. A digest mismatch on pins means
  the staging claim must be re-run on the new images; never edit the receipt's hashes.
- Re-record with `record.py <id> <run> --refresh` (no count change), in dependency order. A receipt whose inputs include
  another receipt (P15-T002 includes P15-T007's) is refreshed from a run made after that receipt was refreshed.

## CP-108: Building into the checkout stamps every later Go binary +dirty

**P15-T002 follow-up, 12 December 2026**: the supply-chain review saw `vcs.modified=true` on every binary the
publish-images app job built after `maps-edge`. The job writes binaries to `out/` inside the checkout, `out/` was not
ignored, and Go counts untracked files as a modified tree. The source was still the exact commit, but the binaries
could not show it. Reproduced with the pinned Go: in a clean repository the first build into `out/` is clean and the
second is modified.

Prevention rules:

- Build output inside a checkout goes in an ignored folder (`/out/` in `.gitignore`); local builds use a temp folder.
- `scripts/deploy/build_provenance.py --revision "$GITHUB_SHA" out/*/*` ends the app build step and stops the job on a
  binary that is modified, has no git info, or names another commit. `BuildProvenance` in `tests/deploy/test_registry.py`
  builds real binaries both ways; each test was seen red with its defect planted (ignore rule removed, workflow line
  removed, modified or revision check disabled).

## CP-109: Serving inherits build-time engine limits, and per-call checks multiply by retries

**Routing speed, 13 December 2026** (`execution/maps-priority/routing-speed/`): a 1.7 km Bengaluru car route took 1.24 s
on staging while Valhalla answered the same route in ~100 ms. Two causes, both found by measurement on the Oracle VM:

- The serving config was the graph's build recipe plus overrides, so it kept the build's 64 MiB tile cache. With
  1 GiB the same route took ~23 ms (same image and graph, temporary container on the VM).
- The release service ran its full readiness proof (pinned-file sweep, `/status`, canary `/route`) before every engine
  call, and source-policy retries re-ran it: four rounds per request. One engine slot that refused rather than waited
  turned 5 routes/s into 39 of 120 answers `429 ROUTING_BUSY` (`route_latency` baseline receipt).

Prevention rules:

- Derive serving config from the build recipe in one place per language, both tested against one shared fixture
  (`internal/countryrouting/testdata/valhalla-{native,serving}.json`); name each serving override and why.
- Run a readiness proof once per request, not per engine call; verify each engine response instead. Reuse a passed file
  sweep for a bounded time only (1 s), never a failed one.
- Engine slots equal engine threads, tied by a test (`tests/deploy/test_national_services.py ValhallaEngine`).
- A check's limits are read from the file that sets them (compose `mem_limit`), never copied. A test that reads the
  constant it verifies cannot fail when the constant changes: assert the literal.
- Measure route latency on the VM through Caddy (`national_services_check.py` `route_latency`, frozen P13-T011 budget),
  not from the operator's network, and keep the baseline before changing anything.

## CP-110: A test that reads ignored files passes locally and fails CI

**Routing speed ship, 13 December 2026**: foundation-checks run 49066294902 failed on 08318eb58 because a new test read
the frozen P13-T011 policy under `evidence/` (git-ignored), and another new test reached `tests/e2e/node_modules`
through the runner's `main()`. Both passed on this machine, where those files exist.

Prevention rules:

- Before pushing new tests, run the CI suites from a clean checkout of the commit (`git worktree add --detach <scratch>
  HEAD`, then `tests/foundation`, `scripts/dev/unittest_outcomes.py tests/deploy` and the touched Go packages).
- A test input that is an authority (a frozen policy) is tracked, force-added if it lives under `evidence/`; a local
  convenience (installed packages, retained graphs) is mocked or the test skips with a stated reason.

## CP-111: Pushing to main while a ship is in flight moves the commit it publishes

**Routing speed ship, 13 December 2026:** `ship.py` records origin/main's sha at its start, waits for foundation, then
dispatches publish-images with `--ref main` and waits for a run on the recorded sha. A docs-only commit (0ceaa6504)
was pushed during the foundation wait for 0c76889ff. The publish run then built the newer commit, and its gate refused
because that commit's foundation run had not finished yet (gate 05:46:30Z, foundation success 05:47:36Z). Nothing was
published, and the waiter reported `publish_images_missing`.

Prevention rules:

- Push nothing to MapsService main between starting a ship and its deploy receipt. Commit locally and push afterwards.
- If it happens anyway, check the publish run. If it succeeded and wrote a pins commit, deploy with
  `ship.py --skip-publish`. If its gate refused, wait for foundation on the new head and run a plain `ship.py` again.

## CP-112: Load split across clients must keep one schedule, and tests must use the real lengths

**P13-T011 on Oracle, 13 December 2026:** the frozen workload is one generator at 205/s with one route every 200 ms.
To stay inside the gateway's per-client budget it was split into 5 shards, each on its own clock. Each shard's route
then sat at a random phase fixed for the whole stage, and colliding routes queued for the 2 engine slots. Route p95
moved by up to 50% between stages with no candidate present, which read as build interference (runs 20261213T072055Z,
20261213T091106Z). A per-second sampler showed no resource moving; per-shard medians against route phases showed the
cause. With the shards partitioning the single schedule from one VM start instant, interference was +8% and +2%
(run 20261213T092829Z). The first full run then stopped: the generator's 1800 s cap refused the 1810 s baseline
(1800 s plus warm-up), which a test calling the generator with a 1 ms duration never exercised.

Prevention rules:

- Splitting one open-arrival workload across clients: partition the single schedule (offer g goes to client
  g mod n, at g/rate from one shared start instant) so the combined arrivals equal the original. A test compares the
  clients' offers with the single generator's.
- Before attributing a latency difference between stages to the change under test, sample host and per-container
  resources beside every stage and compare a control stage without the change. Compare per-client medians as well.
- A cross-component test validates the configurations at the lengths the controller really runs, never with the
  duration overridden.

## CP-113: A planted-defect run edits the checkout that CI reads

**P14-T005 Phase 1, 14 December 2026** ([record](../../execution/maps-priority/p14-t005-oracle/Phase1_PrivateAreas/mistakes_and_improvements.md)):
`scripts/testing/mutate.py` plants each defect in place, in the working tree. A full `scripts/dev/ci.py` was running
from the same checkout when the `startup_hashing_unmeasured` mutation was live. Its deploy stage imported the planted
`area_coverage.py`, and `test_startup_timing_uses_the_validators_query_and_limits` failed
(evidence/P03/ci-runs/20261214T021344.277800Z). The source was correct; the rerun with nothing else running passed
(20261214T021954.652694Z).

Prevention rules:

- Never run CI, affected tests or a ship from a checkout while a mutation run is planting defects in it. Run one, then
  the other, or run CI in a clean worktree (CP-110).
- A CI failure in a file a mutation spec names: first check whether a mutation run overlapped the CI window, then rerun
  that test on the restored source before treating the failure as a defect.

**Recurrence, P14-T004 Phase 1, 16 December 2026** ([record](../../execution/maps-priority/p14-t004-oracle/Phase1_Controller/mistakes_and_improvements.md)):
two `mutate.py` runs overlapped in one checkout. `p14_t004_record.json` targeted only `record.py`, and the four
defects of `p14_t004.json` already run touched only `mixed-public-load.mjs`, so the second run was judged safe. But
`mutate.py` begins with `recover()`, which restores **every** journalled file under `.tools/mutate/pending`. It cannot
tell a crashed run's journal from a live one. So, by the log times, it overwrote the first run's live mutant (the fifth,
`unanswered_update_not_uncertain`, started after the fourth's log closed at 02:48:33 UTC) with the original bytes and deleted that journal. The first run then died with `FileNotFoundError` on its own journal
(evidence/P14/P14-T004/mutations/phase1-20261216T024043Z, no mutations.json). The source ended clean, but that run's
results were void, and it was rerun alone.

- Run one `mutate.py` at a time per checkout, whatever files the specs name: start-up recovery is global. The script
  now enforces this: `exclusive()` holds a `flock` on `.tools/mutate/pending/lock` for the whole run, so a second run
  exits with the owner's pid before recovering or mutating anything. The kernel drops the lock however the owner dies,
  so there is no pid to go stale. Guard: `test_a_second_run_leaves_a_live_runs_mutation_alone` and
  `test_a_second_run_is_refused_before_the_first_mutates` in `tests/foundation/test_mutate.py`.
- The lock stops a second mutation run only; CI, tests or a ship in the same checkout still see the planted defect.

## CP-114: A delete list written by hand misses a table, and tests that skip main miss main's bugs

**P14-T005 Phase 2, 14 December 2026** ([record](../../execution/maps-priority/p14-t005-oracle/Phase2_LoadUsers/mistakes_and_improvements.md)):
`load_users.py cleanup` listed the tables to delete from, read from the area and metadata migrations. On the first
live smoke its guard found `spatial.delivery_jobs`, which also references `spatial.resource_authorities` and was not
in the list. In the same run, `main` removed the response bodies from the payload (so none reach evidence) before
passing that payload to the evaluator, which read the bodies from it. Every reply that the browser accepted then
failed `browser_accepts_every_reply`. The unit tests called the evaluator directly, with the bodies still inside, so
they never ran `main`'s own plumbing.

Prevention rules:

- A delete set that must be complete is read from the catalogue on every run: here, the foreign-key closure of the
  parent from `pg_constraint`. Refuse on any difference from the coded, ordered list; never trust a list read from
  migrations by hand.
- When `main` reshapes data between steps (removes, renames or adds fields), test `main` end to end with only the
  remote call stubbed, and check that the receipt keeps what the next phase reads. Testing each helper alone misses
  bugs in that reshaping.

## CP-115: A load generator's own guards and fakes hide live failures

**P14-T005 Phase 3, 14 December 2026** ([record](../../execution/maps-priority/p14-t005-oracle/Phase3_Generator/mistakes_and_improvements.md)):
Three of the four first live runs of the P14 generator failed on the generator itself, not on the service:
- A 2 MiB body cap, carried over from P13, cut 327 correct z13 tiles. The largest tile seen was 2,068,218 bytes.
- Setup threw `setup_failed` with nothing else. The controller then stopped at the first missing shard file and lost
  every keeper log. Only a second run, with the failure named, showed 429 `AREA_BUSY` from the area handler's two
  admission slots.
- The session keeper refreshed 185.3 s apart against a 180 s bound. Its unit test passed because the fake answered
  instantly and stamped the idle clock at completion.

Prevention rules:

- Derive a generator's limits (body size, timeouts, in-flight cap) from the data it will meet. Record that data at
  readiness (here each tile's size) and refuse a capture that the limit would cut.
- Every refusal path names itself with safe fields (endpoint, status, finite refusal code, request id) before the
  first live run. A controller fetches every file of every shard even when one is missing, and lists what was missing.
- A fake for timing-sensitive logic models the measured latency over a range (here 0.5–7 s), and stamps server time
  at arrival. Run it once against the current code and watch it fail before trusting it.
- Setup that is not measured load honours `Retry-After`. Measured offers never retry: a 429 there counts in its
  endpoint's 429 class.

## CP-116: On Python 3.12 a signal's exception inside Thread.join can mark a running thread stopped

- Seen: `test_lifecycle.test_sigterm_stops_a_command_a_worker_thread_owns` failed on GitHub for ff243a073, 9f3104e3a and
  1d6024e0f, and passed for ab8df3d25 only on attempt 3. On macOS it always passed. In a `python:3.12` container
  under CPU load it failed about 1 run in 40. The leftover was a zombie whose parent was PID 1. The worker had never
  returned from `run()`, yet `worker.join(10)` came back and `is_alive()` said False. The cancellation `RuntimeError`
  had interrupted an earlier `join()`; the interpreter then exited without waiting for the worker.
- Prevention: when a signal handler raises into the main thread, wait for workers on a `threading.Event` that each
  worker sets in `finally`, or let `ThreadPoolExecutor.shutdown(wait=True)` start a fresh join (as `ci_scan.py`
  does). Never trust `join()` or `is_alive()` after an exception interrupted a `join()`. Start the worker inside the
  `try` that catches the handler's exception, because the signal can land before the next statement runs.
- Verification: loop the test in the CI Python under CPU load (`python:3.12`, four busy loops, 250 runs) and count
  failures. A test that only ever passes on the developer's Python proves nothing about CI's.

## CP-117: A load result measures a different population than its target names

**P14-T005 Phase 4, 15 December 2026** ([record](../../execution/maps-priority/p14-t005-oracle/Phase4_RatedRun/mistakes_and_improvements.md)):
- The generator sent no `Accept-Encoding` and read only z13/14 city-centre tiles. Every tile crossed Caddy decoded
  (about 0.8 core and 80% of Caddy's memory in run `20261215T100557Z`), and the tile set was heavier than what a
  browser loads. Gzip plus z10–14 viewports brought Caddy to about 0.16 core (D23).
- `immutable_tile_hit` (25/75 ms) is defined at the edge for a warmed immutable tile. Staging has no edge cache, so
  the origin answered every logical tile; judging that target there would have been a false failure (D24).
- The validation asked for a geography spread "at its minimums" with no numbers, and response rows carry no case id.
  The recorder rebuilt each row's case from the schedule and set the minimums after the run (D25).

Prevention rules:

- A generator sends what the client it models sends (here `Accept-Encoding: gzip`) and asks for the population the
  workload declares (a browser's viewports at the zooms it loads), measured from the pinned data.
- Before the first live run, map each endpoint to the target's `measurement_boundary`, `cache_state` and `payload`.
  A target defined at a boundary the path lacks is recorded `not_measured`, never judged.
- Fix every acceptance minimum in the plan's `validation.md` before the rated run, and put each request's case id in
  its row, so the recorder checks against numbers chosen blind.

## CP-118: A long remote stage tied to one ssh session dies with the operator's network

**P14-T005 Phase 4, 15 December 2026** ([record](../../execution/maps-priority/p14-t005-oracle/Phase4_RatedRun/mistakes_and_improvements.md)):
The Mac's network dropped 11 minutes into the 30-minute rated run `20261215T104510Z`. The stage's ssh session, the
cleanup and the run directory's removal failed, although the VM side ran on to the end (D24).

Prevention rules:

- Start a long stage detached on the remote (`setsid -f … < /dev/null`) and have the controller poll for the file the
  stage writes last, counting unreachable polls up to the stage deadline instead of failing on the first.
- Keep the run directory when the controller is cut off, and give the controller a `--resume RUN_ID` that does only
  the remaining steps (collect, cleanup, assertions). The interruption stays in the report.
- Test it: a fake that loses the connection mid-stage must still reach the deadline, and only a run cut off during its
  stage may resume.

## CP-119: A load shard's setup work that grows with the window lands after its start instant

**P14-T007, 17 December 2026** ([decisions S19–S20](../../execution/maps-priority/p14-t007-oracle/DECISIONS.md),
[Phase 2 record](../../execution/maps-priority/p14-t007-oracle/Phase2_Calibration/mistakes_and_improvements.md)):
The first eight-hour soak dropped 153 offers and drew one 429 in its first 1.74 s, while the 20-minute calibrations
dropped at most one.

- **Cause:** after the shared start instant, each 0.3-CPU shard counted its share of all 6,342,600 offers.
- **Cost:** 158 ms at full CPU for the full window, against 9 ms for a calibration window.

Prevention rules:

- Do all per-run setup whose cost depends on the window (counting, schedule building, assignment) before the start
  wait, never after it.
- Test the generator at the real window length, aborted after a few seconds, and assert the first second's dispatch
  lag.
- When you stop a run started under macOS `caffeinate -i cmd`, kill the controller by its command line. `$!` names
  caffeinate, and its assertion is held by a child process.
- A planted defect that survives may be placed where the guard cannot see it (here before the lag clock starts). Check
  its placement against the real defect before you weaken or rewrite the test.

**Recurrence of CP-118, P14-T007 soak, 17 December 2026:** the operator's Mac slept during read-back, because
`caffeinate -i` stops idle sleep only. The detached VM stage finished unharmed, and the controller collected 7 h later.
- Run long controllers with `caffeinate -dims` and on mains power.
- Say so when collection is delayed.

**Addendum to CP-117, P14-T007 S22:** a growth bound that projects a series forward must know the configured caps of
what it measures. Postgres `shared_buffers` warming toward 128 MiB was judged unbounded growth, so the soak failed on
a bound that ignored a cap the configuration enforces.
- Read each container's configured caches before the run and fix them in validation.md.

## CP-120: A refusal test with no time bound runs the whole stage once a mutant accepts the configuration

**P14-T006 preparation, 17 December 2026** ([Phase 1 checklist](../../execution/maps-priority/p14-t006-oracle/Phase1_Tooling/checklist.md)):
The first planted-defect run of `tests/performance/mutations/p14_t006.json` crashed. A mutant removed one check in
`validSteps`, so the refusal test's `mixedLoad(config,{durationMs:1350000})` was accepted and began a real 1,350 s
stage. That outlasted mutate.py's 1,200 s command limit, and none of the 17 mutants got a result. In the same
session, one recorder mutant could never be killed: the check it removed (`offers_by_window == spec.offers`) was
already implied by the recordability check.

Prevention rules:

- Every test that expects a refusal must also bound the run, with an abort signal of a few seconds and a test timeout.
  An accepted configuration then fails fast instead of running.
- When a planted defect survives, first ask whether its check can ever be false once the earlier checks pass. If it
  cannot, remove the redundant check and say so, rather than writing a test for an impossible state.

## CP-121: A write whose answer never arrived whole is treated as not committed

**P14-T006 calibration 1, 18 December 2026** ([DECISIONS T13](../../execution/maps-priority/p14-t006-oracle/DECISIONS.md)):
Run 20261218T002145Z timed out three area updates at saturation, with no status. The server had committed each of them.
The generator still expected the old revision, so:
- six later reads of those areas failed their response check (status 200, `response_contract`);
- one later update sent the old etag and got 412.

Read-back already allowed a newer revision for such a write. The generator's reads and updates did not, and a 2xx whose
body timed out was not marked uncertain at all.

Prevention rules:

- Mark a write uncertain whenever its answer did not arrive whole: no status, a 5xx, or a 2xx whose body timed out or
  failed its check. A clean 4xx refusal is not uncertain.
- Every later use of an uncertain resource must allow the commit:
  - a read accepts a newer revision, with the etag naming the revision returned;
  - no update reuses the old etag.
- Test it with a fake that commits the write and then withholds the answer.

## CP-122: A check summary that omits a judged value is read as the value being empty

**P14-T006 calibration 1, 18 December 2026** ([DECISIONS T16](../../execution/maps-priority/p14-t006-oracle/DECISIONS.md)):
The gate `baseline_within_adopted_targets` failed, and `record.py --check` printed no `baseline_latency`. The reviewer
concluded the baseline latency was empty and looked for a key mismatch. In fact the summary left the field out: map,
postal_neighbours and search_poi were simply over their targets.

Prevention rules:

- Every gate a check can fail must print the values it judged and their bounds in the check output.
- Before diagnosing a failed gate from a summary, confirm the summary carries the gate's inputs. If it does not, rerun
  the re-derivation and read them there.

## CP-123: A container at its memory limit swaps, and every request through it stalls

**P14-T006 run 20261218T010130Z, 18 December 2026** ([DECISIONS T19](../../execution/maps-priority/p14-t006-oracle/DECISIONS.md)):
Under 2x and 2.5x the rated mix, the Caddy proxy held about 650 client connections. It reached its 160 MiB limit:
167 MiB current, 127 MiB anon plus 54 MiB of socket buffers. The kernel then swapped its pages out (host swap went from 9
to 60 MiB) and faulted them back, up to 264 major faults a second. Every endpoint waited 1.5 to 2 s for headers, even
the postal lookups that cost the spatial service nothing. Goodput fell below the baseline while the host sat 18% idle.
The guard's "anon + shmem ≤ 90% of the limit" stayed green, because socket buffers are not anon.

Prevention rules:
- When latency rises on every endpoint at once, check each container's `memory_current` against its limit and its
  `pgmajfault` rate before blaming CPU or a backend. A front component at its limit stalls everything behind it.
- Size a connection-holding component's limit from the peak measured under overload, including socket memory. Give a
  Go component a `GOMEMLIMIT` below the limit that leaves room for the measured socket buffers (test:
  `tests/deploy/test_operate.py::test_the_proxy_keeps_its_memory_under_overload`).
- Established connections are not requests in flight: a FIFO client pool keeps idle connections looking busy. Read
  in-flight counts from the server's own admission, not from socket counts.

## CP-124: Admission behind a starved front path cannot refuse fast

**P14-T006 rerun 20261218T045916Z, 18 December 2026** ([DECISIONS T20, T21](../../execution/maps-priority/p14-t006-oracle/DECISIONS.md)):
The public service refused tiles within its own 200 ms queue wait (`TILE_BUSY`), and routing and areas refused theirs.
Yet those refusals reached clients after a median of about 1.2 s, and after up to 4.3 s. The host was 99% CPU-busy at 2.5x,
and 530–600 tiles queued in the proxy and the gateway in front of the services. A refusal waits in the same queue as
everything else until it reaches the component that refuses.

Prevention rules:
- Put admission at the first hop that can refuse cheaply (here the Caddy proxy, `proxy/admission`). A deeper limit alone
  only protects that component.
- Size the bounds from measured in-flight peaks, not from generator concurrency settings. P14-T005's "384 in flight" was
  the generator's ceiling, while its run of record peaked at 48 tiles. Sweep the response rows' intervals to get the
  peak, and keep a margin above the 1x peak so the baseline is never refused.
- Judge a shedding change by the refusal's time to headers in the rows (P14-T006 front-door Phase 3 `check_run.py`),
  not by the refusal count alone.
- A Caddyfile that uses a custom directive must ship with the image that provides it: a stock Caddy refuses the whole
  configuration (`tests/deploy/test_proxy_admission.py::test_the_proxy_image_accepts_the_rendered_caddyfile`).

## CP-125: A changed signing key leaves old signed files that fail every later verification

**P15 recovery rehearsal 1, 18 December 2026** ([record](../../execution/maps-priority/p15-recovery-oracle/Phase2_Rehearsal/checklist.md)):
Staging's security journal could not be reconciled: every recovery scope logged `journal_integrity`. When OCI Vault took
over `maps-security-journal-key` on 2 Dec, four instance files written on 1 Dec still carried MACs from the earlier key.
The journal loader rejects the whole history on one unauthenticated file, so nothing could reopen. Nobody saw it for 16
days, because a journal is read only during a restore.
- **Prevention:** when a signing or MAC key changes, decide in the same change what happens to data signed with the
  old key: re-sign it, retire it by script or keep a keyring. Before relying on such history, recompute the MACs on a
  sample (here, on the VM, with only match or mismatch printed).
- **Also seen in the same rehearsal:**
  - a helper container ran in a distroless image, which has no shell;
  - a chained live sequence (`;`) carried on past a failed step;
  - a probe read a top-level `code` where Maps errors are `{"error":{"code":...}}`.
  Run every live script once before the run of record (CP-115), and stop live sequences at the first failure
  (`set -e`).

## CP-126: A container that serves a file from the page cache needs a memory limit that holds the file

**P14-T017 calibration 1, 18 December 2026** ([record](../../execution/maps-priority/p14-t017-oracle/Phase2_Calibration/checklist.md)):
Martin had 256 MiB for a 3.35 GB basemap. It was fast for weeks, because the pages had been cached by a process outside
its container. After one page-cache drop a third of the rated tiles were refused until the run ended, while the host
had 20.9 GB free: on cgroup v2 a container's file reads are charged to its own limit.
- **Prevention:** size the limit of a file-serving container as the file plus its own memory. `stack.py deploy` refuses
  a basemap larger than Martin's limit allows (`operate.basemap_refusal`).
- Judge recovery by rated requests answered, never by requests "answered or refused by name": permanent shedding passes
  the second rule.
- A real-time test must not assume that its host never pauses. Seven generator tests failed under a forced 450 ms pause;
  their fixtures now allow late offers, and lateness keeps its own forced-stall test (`mixed-public-load.test.mjs`).
- A hosted CI stage must say which test failed: `performance-node` named none, so `ci.py` now prints the file and lines.

## CP-127: A capped build on the serving host still takes its disk and its CPU turns

**P14-T018 run 20261218T170727Z, 18 December 2026** ([decision B11](../../execution/maps-priority/p14-t018-oracle/DECISIONS.md)):
The national build kept to 1 CPU and 4 GiB, yet the tile p95 went from 79 to 208 ms and signed-in requests failed in
bursts with `AUTHORITY_UNAVAILABLE`. Its workspace was on the databases' volume: commits waited for the disk while they
held row locks, and other writers hit the 250 ms `lock_timeout`.
- **Prevention:** a cap limits how much a build takes, not who goes first. Give it the lowest CPU weight and a workspace
  on another volume. The preflight compares the volumes (`st_dev`) and refuses a shared one.
- Measure the disk with a small synchronous write beside the writer (0.6 ms alone, 1,100 ms on the shared volume), not
  with throughput or `iowait`: the slowest windows had only 7-12% `iowait`.
- Calibrate every variant a run depends on. The memory variant had never run, and only thrashed until its deadline.
- A request path needs its own deadline, shorter than its client's. Short country routes had the long routes' 18 s, so
  after a cache loss clients gave up at 5 s with no answer (P14-T017 run 20261218T163717Z).

## CP-128: A rated run fails on one offer its own generator never sent

**P14-T023 run 20261219T113125Z, 19 December 2026** ([record](../../execution/maps-priority/p14-t023-oracle/README.md)):
402,599 of 402,600 offers were correct and every latency budget was met, but one tile offer was 261 ms late in a
0.3-CPU generator shard (250 ms limit) and was never sent, so the run failed "all offered work correct". The shards
were throttled at their cap, as in P14-T005's passing run.
- **Prevention:** read `unsent_by_reason` before blaming the service, keep the run as the first failure, and decide on
  any generator change (CPU cap, lag limit) before the next run, never after seeing its result. A receipt must also
  bind every served file (`benchmark_evidence.SERVING_INPUTS`); P14-T005's did not bind the proxy configuration.

- **P14-T007, 24 December 2026:** all six late offers of the first soak fell in seconds when a shard had spent its 0.3-CPU
  quota while the host had idle time. A shard needs 0.13 core on average, but in bursts. With a 1-CPU cap, the worst
  event-loop delay fell from 290 ms to 39 ms and use did not rise. Compare `throttled_usec` with host idle time before
  calling a late offer a lack of CPU.

## CP-129: A local stack's first failure is often its own fixture, not the product

**P12-T029 review stack, 22 December 2026** ([record](../../execution/maps-priority/p12-t029-p15-t025/STATUS.md)): the first
Chromium pass of the live specs failed five of twelve journeys, and none was a browser fault.
- "Map asset unavailable" and "Private areas cleared" were HTTP 429. All actors share one loopback address with no round
  trip, so one page load passes 100 public requests a second. **Prevention:** read the response statuses before the
  screen's message, and raise a per-client budget only in the fixture, saying so.
- The retained routing graph named Valhalla 3.9.1 and a hard-coded adjacency identity named an old PostGIS: both are
  digests that include the engine. **Prevention:** choose a retained input by the engine it names, and derive an
  engine-bound identity from the stored build; never pin its value in a test.
- `DOCKER_CONFIG` set to the pull-only login hides the `buildx` and `compose` plugins, so `docker build` falls back and refuses
  its flags. **Prevention:** pass `docker --config <login> pull`, and nothing else, that folder.
- An assertion read through one engine's tool (CDP listeners, `clipboard.readText`) keeps a journey in Chromium.
  **Prevention:** measure at what every engine shares (the platform call, a real paste), and let Chromium's own tool
  confirm the shared measure.
- One Android journey timed out after every step had passed: it awaited `request.allHeaders()` for tile requests the page had
  abandoned, and Chromium never answers those. A 25 s cleanup wait seen first in the log was real but was not the cause.
  **Prevention:** bound every wait for browser evidence, fail on what stays unread unless it never started, and look at the last
  call before the timeout, not only the longest gap.
- WebKit accepted text in the sign-in field for about 55 ms before the sheet moved focus, so a filled number could be lost.
  **Prevention:** wait for a dialog's opening focus, then check the field's value before submitting.
- A map-click journey that needs a point exactly on a shared edge passed on desktop only because that map size happens to
  round to it; the error elsewhere is about 1e-12 degrees, and the exact access lookup then rightly returns one area.
  **Prevention:** require the exact coordinate in the assertion and resize until the click gives it; never loosen the lookup.
- A reload lost the saved area, route or road in Firefox and WebKit (P12-T002): they cut a page's requests a few milliseconds
  after `beforeunload`, while its handlers still run, and the app read the failure as lost access. Chromium cuts them later,
  so it never showed. **Prevention:** a request that fails while the page is leaving says nothing about access. Hide private
  content as always, but forget a reference only on a definite answer (`apps/web/src/page-leaving.ts`,
  `dropUnavailableReference`); cover every place that forgets, not only the one that failed.
- Stopping a run while Compose replaces a container leaves the setting written and the service down, under a prefixed name.
  **Prevention:** wait for the service on every use, and clear a half-replaced container first.

## CP-130: A browser timing tool measures its own setup until it has met the real site

**LiquidGlassMapsUX Phase 1, 22 December 2026**
([record](../implementation-plan/LiquidGlassMapsUX/Phase1_Inventory/mistakes_and_improvements.md)):
The recorder passed its unit tests and its fixture trials. Its first three runs on the live site then found three faults, none of them
in the site. Frames were drawn by SwiftShader, as in the test project, at 13 to 18 a second instead of 60. One route input ended on a
private road. One page load was failed because a five-second session poll was in flight when the recorder stopped listening. The first
full run was also reported as clean, because the shell returned `tail`'s exit code.

Prevention rules:

- Run one sample against the real site before the full recording.
- Record the WebGL renderer, and refuse a software one for any frame rate.
- On a page that polls, stop recording new requests, then wait for those already open. Only then call one unfinished.
- Take the tool's own exit status, never a pipeline's.
- Record a second run and state the difference. Two runs seven minutes apart differed by up to 25% with nothing changed.

**Seen again, 25 December 2026.** After a ship, `staging_main_checks.mjs` reported "ready in" 16 to 39 s for the desktop map, which looked like a slow site.
That script makes Chromium draw with SwiftShader and adds a fixed two seconds to every figure. Its three runs of the day before gave 12 to 18 s in Chromium
and 5 to 7 s in the iPhone profile and Firefox. It shows that the map comes up, not how long a visitor waits. For the wait use
`scripts/testing/ux_baseline.mjs --loads-only` on a quiet Mac, and write the load average next to the result.

## CP-131: A press that passes in jsdom can do nothing in WebKit

**LiquidGlassMapsUX Phase 2, 22 December 2026**
([record](../implementation-plan/LiquidGlassMapsUX/Phase2_SharedGlassKit/mistakes_and_improvements.md)):
A search field cancelled `pointerdown` on its suggestions so that the field kept focus. All unit tests passed, and Chromium worked. In
WebKit with touch, cancelling `pointerdown` also cancels the mouse events and the click, so a tap chose nothing.

Prevention rules:

- To keep focus during a press, cancel `mousedown`. It keeps focus and the click in Chromium and WebKit, with mouse and touch.
- Press each new control in a real WebKit with touch before review (`scripts/testing/glass_gallery.mjs` for the shared kit).

## CP-132: A planted defect can look caught when no test noticed it

**FasterPipeline phase 2, 22 December 2026**
([record](../implementation-plan/FasterPipeline/Phase2_FastChecks/checklist.md)):
The runner searched the whole output for the expected test name. Node prints the names of passing tests too, so two defects in the load
generator counted as caught while no test noticed them. A third, `deploy_skips_boot_check`, matched part of a line that had been indented
later. The planted file no longer parsed, and the syntax error counted as the catch.

Prevention rules:

- Count a catch only from a line that reports a failure (`shows` in `scripts/testing/mutate.py`).
- `tests/foundation/test_mutation_specs.py` refuses a planted Python file that does not parse. Match whole lines, with their indentation.

## CP-133: A short string that must be absent can appear by chance in an ID

**FasterPipeline phase 2, 22 December 2026**
([record](../implementation-plan/FasterPipeline/Phase2_FastChecks/checklist.md)):
Of two hosted runs on one commit, one failed. The test checked that a log line did not contain `502`, but the line holds a random hex run ID.
`502` appeared in 28 of 6,000 local tries, about 1 run in 200.

Prevention rule: assert that whole phrases are absent (`HTTP 502`, `Bad Gateway`), or remove the generated fields first. When a test fails on
one of two runs of the same commit, look for random or time-based text in what it compares before rerunning it.

## CP-134: `map.isStyleLoaded()` is false while tiles load, not only before the style

**LiquidGlassMapsUX Phase 3, 22 December 2026**
([record](../implementation-plan/LiquidGlassMapsUX/Phase3_FastStartAndServing/checklist.md)):
The workspace applied a layer filter only when `isStyleLoaded()` was true. MapLibre answers false until every tile and image has arrived, and
again after any `addSource`. A filter changed in that time was dropped without a word, and "Browse visible features" did nothing. The bug was
old. It showed only when the map began to draw before its assets were all downloaded: a browser test then failed 2 times in 3.

Prevention rules:

- To ask "may I change this style?", remember the `style.load` event for that map. Keep `isStyleLoaded()` for "has everything arrived?".
- When a control's action cannot run yet, queue it or say so. Never return silently.
- When startup gets faster, rerun the tests that act while the map is still loading, several times, and compare with the old commit.

## CP-135: Tests started with `&` ignore the interrupt signal

**FasterPipeline Phase 3, 23 December 2026** ([record](../implementation-plan/FasterPipeline/Phase3_BuildOnlyWhatChanged/checklist.md)):
A deploy test that interrupts its own script failed (`0 != 130`) in a suite started as `( ... ) & wait`, and passed alone. A shell without job
control starts background commands with SIGINT ignored, and a program cannot trap a signal that was ignored when it started.

Prevention rule: to run suites side by side, start them from Python (`subprocess.Popen`), which leaves SIGINT as it was. Do not use the shell's `&`.

## CP-136: Each job is tested, and the names between the jobs are not

**FasterPipeline Phase 3, 23 December 2026** ([record](../implementation-plan/FasterPipeline/Phase3_BuildOnlyWhatChanged/mistakes_and_improvements.md)):
40 planted defects in the publish workflow and its checks were all caught. Six further ones, in what joins the jobs, all survived: an artifact name the
next job's pattern does not match (twice), a job that does not wait for its producer, a manual input that is not passed on, and a pushed tag other than
the pinned one (twice). Five of them sat in jobs that had never run on GitHub, where the first real run would have failed or pinned a wrong tag.

Prevention rule: for a workflow with several jobs, also assert each job's `needs`, every artifact's name and folder on both sides, the inputs passed to
each script, and that the tag pushed is the tag recorded. Plant defects there as well as inside the scripts.

Linked: CP-066.

## CP-137: A rollback that asks the registry fails once the registry is cleaned

**FasterPipeline Phase 5, 23 December 2026** ([record](../implementation-plan/FasterPipeline/Phase5_DeployOnlyWhatChanged/mistakes_and_improvements.md)):
The first real `deploy --rollback public` stopped at the pull with "not found". The publish run's clean-up had deleted the earlier image from the
registry. The server still held it, but `docker compose pull` asks the registry even for an image that is already there. A comment in the same file
promised that a rollback never waits for the registry, and every test passed.

Prevention rules: pull with `--policy missing` when images are pinned by digest. In tests, let the registry hold nothing. A rollback counts as working only after a
real one.

## CP-138: Tests that pass can still break the time limit of their group

**FasterPipeline Phase 5, 23 December 2026** ([record](../implementation-plan/FasterPipeline/Phase5_DeployOnlyWhatChanged/mistakes_and_improvements.md)):
New deploy tests passed file by file. Run as one group, as the preflight does, they went over its 240 s limit, which would have refused every ship.
The group had already grown from about 85 s to 171 s without anyone noticing.

Prevention rule: before pushing new tests, run `python3 scripts/deploy/preflight.py --commit <sha>` alone on a quiet Mac and compare its seconds with the last record.
Most of the time goes to starting processes, so prefer one process that does more.

## CP-139: Two subagents with one scratch folder run each other's scripts

**FasterPipeline Phase 5, 23 December 2026** ([record](../implementation-plan/FasterPipeline/Phase5_DeployOnlyWhatChanged/mistakes_and_improvements.md)):
One subagent left `tests.py` and `edit.py` in the shared scratch folder. Another one's Python imported that `tests.py` instead of the repository's `tests`
package, which ran the edit and rewrote a file in the wrong worktree.

Prevention rule: name a separate scratch folder in each subagent's brief, never call a helper `tests.py`, and check `git status` in every worktree after each subagent.

## CP-140: A job that `needs` another can still run when that one was skipped

**FasterPipeline Phase 4, 23 December 2026** ([record](../implementation-plan/FasterPipeline/Phase4_OneRun/mistakes_and_improvements.md)):
The job that writes the image pins has its own `if` with a status function, because builds may be skipped. Such a condition replaces GitHub's rule that every needed
job must succeed. Listing the new `checks` job under `needs` alone would have let pins be written when the checks were skipped. Found while designing, before it ran.

Prevention rule: when a job's `if` uses `always()` or `!cancelled()`, name the result it requires of every needed job, and test the condition over all combinations of results.

## CP-141: A map font can be missing or split letters, and every test still passes

**LiquidGlassMapsUX P8.5, 23 December 2026** ([record](../implementation-plan/LiquidGlassMapsUX/Phase8_CartographyAndComfort/checklist.md)):
Kannada letter groups were drawn in pieces, because browsers split them after the joining mark and MapLibre draws each piece alone. All tests
passed; only a picture showed it. A missing font hides as well: MapLibre only warns, and a Mac draws the text with its own fonts.

Prevention rules: for each script, look at a picture of real names with joined letters, and fail the picture run unless the script's own font file was served.
When bytes that are cached for good change, change their address too.

## CP-142: A change to the map bundle is not shipped until its hash is pinned

**LiquidGlassMapsUX, 23 December 2026** ([record](../implementation-plan/LiquidGlassMapsUX/Phase6_Directions/mistakes_and_improvements.md)): seven fonts were added to the bundle's
builder and to the list the page requires, but `config/deploy/oracle-staging.json` still pinned the bundle without them. Every test passed. The ship would
have served a page that refuses its bundle, so no map. The browser check of the merged branches found it, because the live bundle has the old list too.

Prevention rules: after a change to the bundle, run `scripts/deploy/national_basemap.py prepare --build DIR --out NEW_DIR --pin` and commit the pin. `stack.py`
now refuses a pinned bundle whose files differ from the page's list (`map_data_bundle_differs_from_page`), before anything reaches the server.

## CP-143: Code that compares the words of a message breaks when the words change

**LiquidGlassMapsUX P8.8, 23 December 2026** ([record](../implementation-plan/LiquidGlassMapsUX/Phase8_CartographyAndComfort/mistakes_and_improvements.md)): the PIN retry button was
shown only for a message with certain words. The wording was improved, and the button never appeared again. No test failed.

Prevention rule: decide from the entry in `apps/web/src/shell/copy.ts` or from an error kind. `tests/map/comfort.test.mjs` refuses a comparison with typed words.

## CP-144: A check that crashes can look like a check that passed

**LiquidGlassMapsUX P9.7, 23 December 2026** ([record](../implementation-plan/LiquidGlassMapsUX/Phase9_VerifyAndShip/mistakes_and_improvements.md)): the search for secrets before a push stopped
with an error of its own. The push stood after it in the same command and went ahead. The repeated search found nothing.

Prevention rule: never put a push after a check in one command unless the check's failure, crash included, stops it.

## CP-145: A new data pin on `main` stops every ship until the data is on the server

**LiquidGlassMapsUX P5.7, 23 December 2026** ([record](../implementation-plan/LiquidGlassMapsUX/Phase5_SearchAndPlaces/checklist.md)): `stack.py` refuses to configure when
`config/deploy/national-services.json` differs from the shipment that `national_services.py` prepared. A commit with a new pin therefore blocks the ships of other sessions, and a
new place id that the gateway does not admit gives suggestions that cannot be opened. Noticed before the merge.

Prevention rule: merge a new data pin only together with its ship. Order: gateway, data push, ship.


## CP-146: Raising the engine's search limit does not find a road that people may use

Observed 23 Dec 2026. The middle of a stadium, park or airport is often more than 50 m from a road, and the route service refused it.
Raising `search_cutoff` to 2 km looked like the whole fix. On the real India graph, 81 of 216 routes to 54 well-known places still failed:
the nearest road was a private driveway, which our source rules refuse after the engine has chosen it, or a piece of airport road joined to nothing.

Prevention rules:

- The engine does not know the original-source access rules. Ask it for candidates (`/locate`) and choose among them with those rules.
- Try a routing change on the pinned India graph with real places before trusting it. The fixtures have no private grounds.
- A further attempt must not replace a clear refusal with an outage code (`TestAFurtherSearchNeverMakesTheAnswerWorse`).
- Count what a refusal costs, not only a success. On 24 December 2026 Bengaluru to one point in New Delhi (28.614, 77.209, among the closed
  roads of Raisina Hill) was refused after 12 searches and 11 to 12 s on the live site; before this change such a refusal took 3 searches and
  2.9 s. The road classes named the same roads again and each was searched anew. The same roads are now searched once
  (`TestTheSameOpenRoadsAreSearchedOnce`): 6 searches on the pinned India graph, and 6 searches in 6.1 s on the live site since 25 December 2026.

## CP-147: The first search for a name can wait for the disk although every repeat is fast

Observed 23 Dec 2026. A place search ended at the gateway's 3-second limit while repeats took 0.1 s. The India search database is on a
network disk, and a search for common words reads thousands of separate blocks: one unseen name took 2.7 s for 6,159 blocks.
Measured on the server with 25 unseen names before and 25 others after its files were read into memory: 3 took over 1 s (longest 1.9 s)
before, none after (longest 0.17 s), and the median went from 77 ms to 16 ms.

Prevention rules:

- Measure search with names that nobody has asked for since the start. A repeated name measures memory, not the service.
- `deploy/nominatim-serve.sh` reads the search files (11.8 GB) at start, in 2 to 4 minutes; searches in that time can still be slow.
- Its list must name every index a search asks. `idx_placex_geometry` (437 MB) was missing: 14 minutes after the ship of 24 December the first search for
  cafés near a point took 3.3 s and was answered with 504; the next ones took under 1.1 s. `fincore` on the relation's file shows what is in memory.
- The container's memory limit counts those files. When the search data grows, raise the limit with it (`tests/deploy/test_nominatim_serve.py`).

## CP-148: A restored database signs people back in

Observed 24 Dec 2026 in the isolated restore drill. The database dump holds the sealed browser sessions and worker credentials of its
moment. After a restore, sessions from before the loss worked again although every lost grant change had been applied again. The
earlier drills accepted this because they only checked what those sessions could read.

Prevention rules:

- A restore ends every session and worker credential the copy holds before any service starts (`INVALIDATE_SQL` in
  `scripts/recovery/staging_restore.py`), and its check requires that none is left.
- When a new table holds a sign-in, key or token, decide what a restored copy of it may still do, and add it to that step.
- In a drill, ask old sessions whether they are still signed in, not only whether they can read a revoked record.

## CP-149: A refusal test can pass for the wrong reason

Observed 24 Dec 2026. The first proxy certificate drill reported that an expired certificate was refused. The client had refused it because
the throwaway certificate lacked a key identifier, and it refused the good certificate for the same reason.

Prevention rules:

- Assert the reason of a refusal (`certificate has expired`, `unable to get local issuer`, `not valid for`), not only that one happened.
- Run the good case through the same client first. If it is refused too, the refusals prove nothing.

## CP-150: A resized map container answers with its old size until the map is told

Observed 24 Dec 2026. After the window was narrowed, the page asked the map which point lay under the free part of the screen while the map
still held its old size, and the view jumped about 840 px west. `keepClear` (`apps/web/src/map/camera.ts`) now resizes the map first and keeps
its centre.

- Call `map.resize()` before `project` or `unproject` whenever the container may have changed size. `tests/map/space.test.mjs` covers it.

## CP-151: An internal code can reach a visitor through an error's message

Observed 24 Dec 2026. With the PIN service down on a pinned release, the page said "RELEASE_UNAVAILABLE". A `ReleaseError` carries only its
code, and one of four callers showed `error.message` unchanged.

- Turn a `ReleaseError` into words where the request is made (`apps/web/src/map/postal.ts`), and test the refusal, not only the answer.

## CP-152: A browser fixture must offer what the page asks for before it shows a tool

Observed 24 Dec 2026. The rebuilt page shows search, PIN codes and directions only when its startup document offers them, and Studio, route
saving and road details only to a signed-in account. Older fixtures offered neither, so whole suites failed at their first step.

- `tests/e2e/release-fixture.mjs` serves the startup document in front of live fixture services. A release attached hides saved routes, so the
  directions suite has an account instead of a release.
- A made-up answer to a pinned release needs that release's headers (`pinned` in `tests/e2e/shell.ts`); without them the page refuses it unread.

## CP-153: A test's own time limit can turn a busy machine into a product failure

Observed 24 Dec 2026. Every case of a routing fault test had 100 ms, although only one was about time: it failed 2 of 40 runs on a loaded Mac.
Chromium drawing in software slowed the browser suites the same way.

- Give a short limit only to the case that measures one. Set `MAPS_E2E_ANGLE=metal` on a Mac.
- Before raising a limit, read each case: here the stalled engine did need its short one.

## CP-154: Parallel suites can run the Mac out of memory, and then every result is noise

Seen 24 December 2026, 05:52 to after 06:20 IST. Two browser suites here, a 19-container signed-in stack and a release
suite in another session took swap from 5 to more than 10 GB. macOS then ended and restarted its own services in a loop:
the load average passed 600, unit tests timed out and starting a program failed with `Operation not permitted`.
The load stayed high for many minutes after our runs had stopped, because Docker's virtual machine kept its 8 GB.

- Before a heavy run read `sysctl kern.memorystatus_vm_pressure_level` (1 is normal, 4 is critical) and `vm.swapusage`.
  At 2 or more start nothing.
- Count other sessions' stacks. With a full review stack up, run one browser suite at a time.
- Rerun what failed in such a window and keep the first failure. Do not raise a limit because of it.

## CP-155: A test edited beside a recorded run makes that run worthless

A queued edit to two test files landed while another suite that hashes them was running. All its tests passed and its
report said `inputs changed during run`. The record tool counted it.

- Let a queued edit take every lane's lock, so that it lands when no suite is running.
- `execution/maps-priority/ux-out-of-date/rerun.py` now refuses such a run (`tests/testing/test_ux_rerun.py`).

## CP-156: A copied lock file cannot install a package that is a folder beside it

Seven probes copied `apps/web/package.json` and its lock file elsewhere and ran `npm ci` there for the schema check. Since
`@labouffe/ui` is `file:.labouffe-ui`, that install fails, so the schema check after it never ran. The browser part before
it passed, which hid the failure.

- Use the packages installed for the page build. Read a runner's own exit and errors, not only the test counts.

## CP-157: One drill's containers make another drill fail

Observed 24 Dec 2026. `scripts/recovery/probe.py` failed twice with `preexisting_resource_changed` because a second drill replaced its own
containers at the same time. A rebuild drill failed with `ROUTING_UNAVAILABLE` (`upstream_deadline`) while other sessions held the Mac at load 58.

Prevention rules:

- Run recovery drills one at a time, and do not edit a drill's files while it runs (`input_drift`).
- Check `uptime` before a drill with product time limits. Record the load with a failure, and repeat the run when the Mac is calm.
- Do not lengthen a product time limit to make a loaded Mac pass.

## CP-158: New entries make a lost history look complete

Observed 24 Dec 2026 while building the approval for a lost security journal. A journal counts as covering a restored database when it began
before the database's newest change. After a loss, a new journal starts empty, and the first revoke made under an approval is newer than
it. Age alone therefore says nothing after a loss.

Prevention rules:

- Write the loss itself into the new history (`gap` in `internal/securityjournal`) before the first change, and require a proof per scope after it.
- Test a coverage rule with later, ordinary work added, not only with an empty history.
- A list that stands in for lost history must name the exact state it was made for, and everything open in it. Refuse it whole when one item is missing.
- Give a one-time decision an end. It names the journal it was made for, and the next loss or the next decision ends it.
- Test it a second time: the same copy again, an earlier and a later copy, one scope open and the others not, and a second edge.
- Use what history there is, also when a decision stands in for the rest.
- A set of files needs a list of its members and how far each goes, kept in one place all writers lock. A missing or older member is then visible.
- A start must not create or reopen what a check looks for. Give each start its own file, and record a loss before going on.
- A backup of two stores at one moment agrees with itself, also when both are old. Mark a copy that may lack later work, so that it cannot pass as whole, and let only a copy that provably ends the history go without the mark.
- A record that every change rewrites or rereads must not grow with the changes. Measure one change after 100,000 others.
- Write every state against every kind of start as one table test, the healthy ones too, before fixing the case that was found.

## CP-160: A live check that leaves something behind fails a later one

Observed 24 Dec 2026 on the shared signed-in stack. Each fault showed only on a second run, so a first pass hid it.

- P05-T011 and P05-T004 published road notes and left them public. The lifecycle journey then read them on its route, where it expects none.
- XC-T022 counted fetch-canary requests in the last 25 log lines of the front door, so an earlier run's request was counted, and later
  lines could have pushed a real one out of view.
- Runs close together used up the fixture publisher's ten sign-in codes in ten minutes: sign-in answered 429.
- Every PIN lookup had come to depend on the search service. Only the check that stops search (P15-T018) showed it.

Prevention rules:

- A live check withdraws what it published, through the product, before it ends (`withdraw` in `tests/e2e/maps-live/p05-authorization.spec.ts`).
- Read a log from a marker unique to the run, never from a fixed number of lines.
- Run a repaired live check twice in a row before calling it fixed.
- A result script lets a later failure take an earlier pass away (`execution/maps-priority/ux-out-of-date/signed_in_results.py`).
- When an entry point moves, ask which services it now needs. A feature that must survive an outage keeps its own way to its service.

## CP-161: Events wired in a React effect keep every value of the render that wired them

Observed 24 Dec 2026. The map's events call functions of the render that built it. On Retry that render still held the old map in state, whose
events held the render before it, and so on: one whole map stayed in memory for each rebuild. Clearing the state when the effect
is cleaned up is too late, because the new effect already belongs to the render that saw the old value.

- When what a long-lived object is built from changes, clear the old one from state while rendering, before the effect runs.
- `tests/map/map-rebuild.test.mjs` fails without that. The browser proof is the "long session" workflow test; a heap snapshot names the holder.

## CP-162: A check of ignored files must not be answered from a record

Observed 24 Dec 2026. The interface package's pin had changed, but the shipping checkout still held the package built for the old pin.
The preflight tests a clean copy, so it passed; the ship published the images and then could not build the page.

- The preflight compares the installed `@labouffe/ui` with the pin of the commit that ships, on every run, also when that commit's pass is reused.
- After a pin change: `python3 scripts/dev/labouffe_ui.py build && npm --prefix apps/web ci`, with that commit checked out.

## CP-163: Healthy is not loaded

Observed 24 Dec 2026. Search answers its health check at once and then reads 11.4 GB for about 100 s. The public checks ran meanwhile. The
gateway, started 25 s before, took over the 2 s that the edge gives a TLS handshake, so `session`, `tls_edge` and `private_not_cached` failed;
they passed minutes later. Of 71 recorded deploys that restarted the gateway, only this one had search loading, and only this one failed there.
The next deploy that day showed more: the old gateway was gone at 09:21:20Z, and Docker started the new one only at 09:22:21Z, 10 s after search
had finished reading. Processes waited for the disk 13% of those five minutes. The disk has no scheduler, so a low I/O priority would do nothing.

- The rollout restarts search first and waits for its load before it restarts what follows it (release, edge, gateway, proxy). The old ones
  serve until then (`search_load` in `scripts/deploy/stack.py`). Seen on the server on 25 December 2026, 14:43 IST: search
  read its files in 6 s, as they were still in memory, and only then the others were replaced. The wait during a long read has not been seen there.

- Search writes its state to `/tmp/search-files`. A deploy and a reboot check wait for `finished` before the public checks, 600 s at most, and
  fail as `search_loaded` when the load fails or does not end. They do not try the public checks again.
- The health check stays as it is: the release service waits for a healthy search, so waiting there would keep the whole map away meanwhile.
- After an ordered reboot no old service serves meanwhile. The boot unit therefore starts the page and sign-in first (`BOOT_FIRST` in
  `scripts/deploy/stack.py`), and search with the rest once they are healthy; searches and directions come back later by that time. Seen on
  real Compose 5.8.1 with placeholder containers on 25 December 2026, installed on the server that day, 12:49 IST (CP-165), and tried there by one
  reboot at 13:31 IST; what that showed is below.
- Not solved: searches can be slower while the files load. After a crash or a power cut there was no ordered stop, so Docker starts every
  container at once, before the unit runs.
- **The reboot of 25 December 2026** showed the order at work: the page was away 80 s. Directions, PIN codes and searches were away 460 s. The
  release service reads 6.7 GB (it hashes the whole routing graph) before it opens its port, and search read its 11.8 GB at the same time. The
  disk gave both together 49 MB/s, so that start took 328 s against 24 s in the deploy before, with the files still in memory. Search now lets a
  release service that is not serving finish first, 300 s at most (`release_serves` in `deploy/nominatim-serve.sh`). A rollout does not wait for a
  search that waits for the release service. Live since 25 December 2026, 14:45 IST.
- **The second reboot, on `ff92233a5`, 18:39 IST the same day,** showed that order at work: directions, PIN codes and searches were away 214 s instead of 460 s,
  the page and the API 72 s. Search said `waiting` while the release service read, and `finished` later. All 53 checks passed, the three features among them.
- In the deploy of `ff92233a5` directions, PIN codes and searches were away about 97 s. The release service may use 2 GB, so of its 6.7 GB only 2.1 GB had stayed in
  memory since the first reboot; it read the rest in 95 s before it opened its port. Every deploy that replaces it costs about that, unless its files are in memory.
- The first reboot's check passed 85 s before those three were back: all containers ran, and it never asked the site. `deploy` and `verify` had the
  same gap. All three now wait for `/api/v1/capabilities` to name them available, 600 s at most, and fail as `feature:<name>` (`features_live`).

## CP-164: A file that a running service has pinned must change together with that service

Found 24 Dec 2026 by reading the code, before it could happen. The release service looks at its pinned national files again at most every second
(`stable` in `internal/countryrouting/country.go`) and refuses its graph once one is replaced. `national_services.py push` was a step by hand:
done early it breaks the running map, forgotten it stops the new release service from starting.

- A deploy sends the files itself, directly before it restarts services, when the server's verified list is not the shipment's
  (`deliver_national` in `scripts/deploy/stack.py`). It verifies again only what it sent, and writes the list last.
- After a change of `config/deploy/national-services.json`, run `python3 scripts/deploy/national_services.py prepare` in the shipping checkout first.
- A release image accepts only the serving file it was built with. `deploy --rollback release` therefore brings that file back too, from the copy
  `valhalla_serving.py write` keeps beside it, and refuses before it changes the server when it cannot. The same holds for the type-ahead index
  since 27 December 2026, found before the first ship with another index recipe: only the serving file came back, and the earlier image would not
  have started. Keep the earlier index folder in the shipping checkout until its image is no longer needed.

## CP-165: Enabled and active does not say which file

Observed 25 Dec 2026. The ship of `693b47496`, whose only change for the server was the boot unit, ended with "nothing to ship" and exit 0. The server
kept the unit of 7 December. The plan, the deploy and the check after it asked only whether the unit was enabled and active, and a deploy writes
the unit only in the step that it skips when no container differs. A direct deploy would have skipped it too, and passed.

- `boot_unit_current` compares the hash of the installed file with the one this checkout writes. The plan names it, a difference makes the deploy
  run its start step, and the check after the deploy fails when the file is still another one.
- After a ship, look for the change itself on the server. Exit 0 says that the known questions were answered, not that they were enough.

## CP-166: A new map layer or source takes a name the base style already uses

- Observed 27 December 2026 while building the places in view: the new layer `places` met the style's own layer `places`. `addLayer` does not throw; MapLibre fires an `error`, and the page answers every map error with
  "The map didn't load". The type check, the build and the unit tests passed.
- Prevention: name a layer or source of the page after its feature (`places-in-view`), never after a common word, and open the built page once over the real style before writing tests for a new layer.
- Verified: the preview visit `homes-desktop` of `scripts/testing/staging_main_checks.mjs` failed at its first step with the old name and passes with the new one.

## CP-167: A sentence that was true when it was made is still shown after the page has changed

- Observed 27 December 2026: a card said "7.4 km from the middle of the map" after the map had moved to that very place.
- Prevention: a text that depends on the view, the time or the position is worked out again when that changes, or not said. Read each picture of a journey as a visitor would, after everything has come to rest.
- Verified: `tests/map/place-card.test.mjs`, seen to fail with the old rule (`tests/map/mutations/place-card.json`).

## CP-168: A part that was always on the screen is taken away, and code elsewhere counted on it

- Observed 27 December 2026: the first screen lost its panel. The camera code had always had a panel to measure, so "height 0" had meant "not measured yet"; and the remembered view was the middle beside the panel, which was
  right only as long as every page opened with one. The map slid by half a card (198 px) at sign-in, and at every reload with a card open.
- Prevention: before removing something that was always there, search for every reader of its size, state or place, and say for each what "absent" means now. Then try reload, sign-in and a shared link from every state.
- Verified: `tests/map/space.test.mjs` ("what is remembered or shared under a card opens as the same picture without it") and the journey `saved-home` of `scripts/e2e/review_stack.py`; both failed before the fix.
- Recurrence the same day: that fix was called complete, and only its first half was. The view was kept for a bare map, but a page loaded again with a card open still gave the kept centre to the part beside the card, so every such
  reload moved the map by half a card. The private view of Studio had the same fault: it kept the camera's centre without the part of the map that was free then. A centre means nothing without its free part: keep both, or neither.
- Verified: "a kept picture comes back the same under another card" in `tests/map/space.test.mjs`, and "a reload keeps the place" in `tests/e2e/mapexperience/shell.spec.ts`, which now reads the map's place after two reloads. Both
  were seen to fail with the fault, the second on the desktop and the iPhone profile. Before, it read only the card's title.

## CP-169: A field that opens on focus swallows the keyboard's way past it

- Observed 27 December 2026: the closed search bar opened when it got the focus, also from Tab, and the open bar drops the buttons that stood beside it. Someone with only a keyboard could never tab on to Directions or Account.
- Prevention: open on a press, a typed letter, Enter or the down arrow; let Tab pass (`passing()` in `apps/web/src/search/BarFrame.tsx`). Walk the Tab order of each new surface once, forwards and back.
- Verified: `savedareas/acceptance` "keyboard-only import" failed at the missing Account button before the change; `mapexperience/shell` "every level opens" now walks the order on desktop and iPhone profiles.

## CP-170: A combined cancel signal is lost in WebKit

- Observed 28 December 2026: in the search suite a cancelled or timed-out question sometimes went on for ever in WebKit. A signal made with `AbortSignal.any` can be collected as garbage while a request still uses it; then neither
  the cancel nor the time limit arrives. Measured: 6 of 100 lost. The first explanation, a race in the test tool, was wrong.
- Prevention: `anySignal` in `apps/web/src/signals.ts` is the one way to combine signals. A failure in one browser alone is a finding about that browser until the opposite is measured.
- Verified: 0 of 450 lost with it; `tests/map/signals.test.mjs` refuses `AbortSignal.any` anywhere in the page and was seen to fail first.

## CP-171: A message on a phone lies over the control it speaks of

- Observed 28 December 2026: the location message covered the search bar and its buttons on phones, so taps on them went to the message.
- Prevention: for each floating message, press every control near it at phone size. A picture shows the overlap only if someone looks for it.
- Verified: the location and search journeys on both phone profiles pass with the rules in `apps/web/src/shell/shell.css`.

## CP-172: A removed map stays in memory through its tile timers

- Observed 28 December 2026: MapLibre leaves timers for tiles that expire. Each holds its map, so every removed map stayed until its last tile ran out.
- Prevention: `timerRepairs` in `scripts/dev/maplibre-assets.mjs` clears them at removal. After an upgrade of MapLibre, look at each repair again.
- Verified: `tests/map/maplibre-cleanup.test.mjs`.

## CP-173: Failed journeys leave sign-ins open until the account is refused

- Observed 28 December 2026: `P10-T025` got 409 `SESSION_LIMIT`. Each failed run had left its sessions open; waiting would not have helped. Its setup also failed on roles and grants that an earlier run had made.
- Prevention: a journey signs out every context in `finally`, and its setup says what must exist instead of adding it. A helper that signs in waits for the page after the reload, not for a control of the page before it.
- Verified: the journey passed twice in a row on one account (`20261228T075004.398569Z`, `20261228T075038.684669Z`).

## CP-174: The exit code of a wrapper is taken for the result

- Observed 28 December 2026: a run was reported as passed because its command ended with `cat`, which succeeded. The run had failed.
- Prevention: end a script with the status of the run, and read the run's own report before saying that it passed.

## CP-175: Tests of the page before still look for what the new one keeps closed

- Observed 28 December 2026: the panel shows one level at a time, so opening Directions or Layers closes the place card and the search list, and an open list covers a phone's map. Tests read a source date or a place's
  name after leaving the level that shows it. Correct pages failed in the search, boundary, workspace and release suites.
- Prevention: read a fact on the level that shows it, before opening the next. When a design changes which parts are open together, search every suite for tests that read two of them.
- The same day an outage test expected the message "down" where the server had truly answered "busy" about a question just cancelled. The test now presses "Try again", as a person would.

## CP-176: The Mac runs out of memory and every time limit becomes a failure

- Observed 28 December 2026, 14:36 to 16:19: an iPhone-profile suite ran into its 15 minutes and the load passed 300. macOS reported critical memory pressure (`sysctl kern.memorystatus_vm_pressure_level` = 4) and kept
  restarting its own services, while "memory free" still said 38%. Quitting an unused editor (4 GB) brought the level to 1 and the load from 280 to 40 in two minutes.
- Prevention: when a run slows down, read the pressure level, not only the free share. Ask the user to close what is theirs, and run the suite again; do not lengthen its limits.

## CP-177: A stand-in that only records calls hides what the real library does with them

- Observed 28 December 2026: the page asked MapLibre again for lost tiles, and eight tests with a stand-in map passed. MapLibre's `refreshTiles` marks an empty failed tile as one that has data, so a tile that left the view during its
  retry stayed a hole for good. Beyond zoom 14 each lost tile also has several copies. An independent review found both by running MapLibre's own tile code.
- Prevention: when code depends on how a library keeps its state, test it against that library's own source, and use a stand-in only for the network and the clock.
- Verified: `tests/map/tile-retry-maplibre.test.mjs`; four of its tests fail without the correction (`tests/foundation/mutations/tile_recovery.json`).

## CP-178: Repairing lost map shapes also brings in what the loss had hidden

- Observed 28 December 2026: state and country outlines that did not close were dropped from the India tiles. Drawing them again brought back
  Maharashtra, and with it country lines along disputed borders and the provinces of neighbours, which the page would have listed as Indian states.
  The first rule against it read `disputed=yes` and missed eight ways tagged `boundary=disputed`.
- Prevention: after a repair, compare what was added with the live map, not only what was lost. List every way of tagging a thing in the source file before writing the rule.
- Verified: the native variants `quarantine_disputed_boundary_relation`, `quarantine_disputed_tagged_boundary_relation` and `quarantine_foreign_boundary_relation` in `internal/nationaltiles`.

## CP-179: A container made read-only breaks the tools that copy files into it

- Observed 28 December 2026: the database container became read-only and the deploy tests passed. Four scripts for local stacks still used `docker cp` into it, which Docker refuses even for a folder in memory. A review found them.
- Prevention: when a container loses a right, search all of `scripts/` for its users, not only the deploy tools. Send files through a program inside it (`put_in_database` in `scripts/dev/local_identity_stack.py`).
- Verified: `tests/deploy/test_container_rights.py` reads every script; the helper was run against a read-only container.

## CP-180: An upload that writes over the file in use leaves no way back

- Observed 28 December 2026: the push of the India tiles wrote to the path that the tile server reads, so a broken upload or a bad build could not be undone.
- Prevention: keep each version under its own hash, name it only after the hash was checked, make it read-only, and let the deploy choose the folder.
- Verified: `tests/deploy/test_national.py` (`Push`) and the push mutations in `tests/foundation/mutations/basemap_audit.json`.

## CP-181: A second reader of a configuration file breaks when its syntax changes

- Observed 28 December 2026: `header Referrer-Policy` became `header ?Referrer-Policy` in the Caddyfile. The proxy tests passed, but the main checks read that file with their own pattern and would have refused to start after the ship.
- Prevention: before changing the form of a line, search for its words in `scripts/` and `tests/`, and test each reader against the deployed file.
- Verified: `tests/map/page-errors.test.mjs`, "the page headers are read from the proxy file that is deployed".

## CP-182: A gate that passes here can fail on the hosted runner when it depends on the tools of the machine

- Observed 29 December 2026: the design budget passed on the Mac and failed in publish-images run 52392616718. It used the length of `ast.dump` as the size of a function, and Python 3.14 writes 58 copies over the limit where 3.15 writes 54. The local check before a ship also failed first, because its clean copy has no `.tools` and one test needs Go.
- Prevention: measure what the source contains, not how one version prints it, and run a new gate with a second version of its tool before the first ship. A hosted gate names what broke it.
- Verified: `scripts/dev/design_budget.py` gives the same counts on Python 3.14 and 3.15; `tests/foundation/test_design_budget.py`, `tests/foundation/test_ci_diagnostics.py` and `tests/deploy/test_preflight.py`, each seen failing with its fault put back.

## CP-183: A moved source file breaks the runners that name it by path

- Observed 29 December 2026: `cmd/maps-db/main_test.go` moved into `internal/platform`. 17 database runners hash their inputs by path and would have stopped at their start. No unit test starts them.
- Prevention: before moving or deleting a source file, search `scripts/` for its path; in a runner, name a folder with `rglob` where the whole folder is the input.
- Verified: `tests/foundation/test_probe_inputs.py` checks every path that a runner names, and was seen failing with one moved file.

## CP-184: A split unit loses a refusal that no compared scenario reaches

- Observed 29 December 2026: after `PreparePBFStream` was split, the limit on a growing source file was checked and then ignored. 14,000 random scenarios gave the same answers in the old and the new code, because none had such a file.
- Prevention: besides comparing answers, compare the list of refusals of the old and the new files, and run `python3 scripts/dev/static_check.py` on each unit; it reports the empty branch.
- Verified: the planted defect `import-copy-without-limit` in `tests/foundation/mutations/split_units.json` is caught.

## CP-185: Killing a process group once can miss a child that is being born

- Observed 29 December 2026: 13 of 240 runs on a busy Mac left a child of a cancelled engine running until its own end. `kill(-group)` reached the members of that moment only.
- A closed output pipe does not show that the group is gone: children that send their output elsewhere hold none (30 to 38 of 60 stressed runs left some).
- Prevention: repeat the kill until the system answers that the group does not exist, with a time limit, as `endGroup` in `internal/enginejobs/run.go` does. Test with children that hold no pipe.
- Verified: `TestACancelledEngineLeavesNoQuietChild`, and the planted defect `engine-one-signal` is caught.

## CP-186: A test that times a disk write to show that work does not grow

- Observed 29 December 2026 in publish-images run 52439224678: `TestAChangeCostsTheSameAfterManyChanges` failed on the hosted runner and stopped a ship. It compared the wall-clock time of synced writes right after it had written many changes, so a disk that is still busy looks like a slow algorithm. The runner keeps no message, so this is the likely cause and not a proven one; 15 of 15 runs passed on the Mac.
- Prevention: measure the thing itself. Work of this process is processor time (`spent` in `internal/securityjournal/journal_test.go`), memory or a count. The wall clock is for limits on waiting, or a generous limit that must also see the disk (`TestManyStartsKeepAChangeAffordable`).
- Verified: the planted defect `every_change_reads_all_earlier_ones` is caught, and the two older defects of this test still are. CI now names the file and line of a failed Go assertion.

## CP-187: An engine refusal read as an outage hides a valid answer

- Observed 29 December 2026: one Jaipur car route always answered 503 `GRAPH_UNAVAILABLE`. Valhalla found it, then refused to walk its own path (`edge_walk`, 400, code 443). `engineFailure` did not know 443, so a healthy engine was reported as down. Two load runs left the route out and did not say so.
- Cause in the engine (3.9.3, `thor/route_matcher.cc`): on the first edge of a walk only, the first vertex within 2e-5 degrees of the edge's end is taken for the end. Where the last two vertices of that edge are that close, the walk arrives one vertex early and stops.
- How often: 1 of 160 routes that the engine finds (the national corpus of 16 and 200 seeded city pairs; the other 56 have no road near a stop). So about 0.6%, with a 95% range of roughly 0.02% to 3.4%.
- Prevention: give every engine code a caller can meet its own error; read `error_kind` in the log before guessing the stage; a check that leaves candidates out names each 5xx (`readiness.routes_unavailable`).
- Verified: `internal/routinggraph/stopped_walk_test.go` with the engine's retained answers, `tests/performance/test_p14_oracle.py`, and the planted defects in `tests/foundation/mutations/stopped_walk.json`.
