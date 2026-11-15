# Seven remaining original procedures

The frozen baseline is Maps main 019c21e2496eb4f42dcc00d6eac8803e538a6247.
The exact original criteria and dependencies stay in CURRENT-BATCH.json.
Follow CP-006, CP-018, CP-037 and CP-045. Keep previous receipts and inspect
each new observation before marking a row passed.

Use one owned Compose and Chromium execution at a time. Reuse the PR #17
login, TLS and independent renderer fixture for P15-T016. The unique missing
assertions are repeated fresh decisions, usable new login, an authorized write
and denied stale replays after recovery. The outage test has a 210 second
bound and physical fixture startup has its own supervisor. No Java branch
change is needed unless the observed transport or authority contract requires
one. The other work will reuse current saved-route and overlay journeys and
the existing native release and delivery suites where applicable.

The actual execution groups the private search and warm overlay tests on one
owned two-replica stack. It keeps the existing Gateway rate limits and
assigns separate login accounts within each test. The P15-T004/P15-T016
regression uses a separate short-credential stack so credential expiration
does not change the other tests' windows. Each stack runs one pinned
Chromium worker, uses its own writable databases, and verifies its cleanup.
The scope also includes the existing W03 native permission/worker inventory
and the retained G1/G2 native release test, one heavy runner at a time.
The three paths test distinct risks and use the same verified synthetic
prerequisites wherever possible. Expect two to four minutes for each owned
Chromium startup and run, and up to three minutes per native command.

The P13-T012 continuation extends its existing native cutover inventory once.
It adds one temporary PostGIS container and real spatial metadata handling in
the same run as both Valhalla workers. It uses the prior sealed graph bytes
and does not launch a browser. The missing assertion is a live viewer grant
at G1 and G2, committed revoke while G1 is still in flight, and immediate
redaction under both contexts while the owner remains authorized. Run the
native cutover inventory with CP-018, CP-037 and CP-045. Expected runtime is
one to three minutes within the serial heavy-test budget.

XC-T022 reuses the existing Java/Go/Chromium fixture and the production area,
search, saved-route, job and metadata transports. Its distinct assertion is
the same adversarial data across rendered paths, persisted JSON, ACL checks
and an independent map. The Valhalla observer runs for at most 120 seconds in
the owned routing container's network namespace and emits only synthetic route
envelope fields and hashes. Run one Chromium worker with the native engine,
within the existing serial heavy-run budget.

To rerun the hostile-content case, use the owned local HTTPS composition and
mount the independent client at /owned-overlay-client/index.html with the
existing authorized overlay URL. Include the checked
tests/fixtures/local-stack/hostile-content-caddy.conf directives in the
fixture Caddy site. Run
`python3 scripts/e2e/maps_session.py --origin https://maps-review.test --live-stack --project chromium-desktop --grep 'original XC-T022'`
with the owned Compose project and trusted browser endpoint configured. The
spec verifies the Caddy fixture and starts its bounded observer against the
exact routing container image. A positive unrelated request establishes the
canary before the hostile payload is written.
