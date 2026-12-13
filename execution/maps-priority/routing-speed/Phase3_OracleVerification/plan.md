# Phase 3 — ship and verify on Oracle

## Steps
1. Commit (on the user's go-ahead) and ship through the ship-to-staging skill; push the regenerated serving file with
   `national_services.py push`, then `stack.py configure` + `deploy` so valhalla and release restart on it.
2. **Route latency check on the VM** (`scripts/deploy/national_services_check.py`, new `route_latency` check). Runs on
   the VM through `remote.run` against Caddy on loopback, so the network to the operator is excluded. Caddy serves a
   Cloudflare Origin CA certificate; the probe trusts exactly the installed one (`stack.py origin_strict` proves it is
   the served one) and still checks the host name:
   - the browser's car profile on the four city corpus cases (`*_auto`) plus the 1.7 km Bengaluru pair, 5 warm-up
     then 60 sequential requests;
   - then 60 requests at 5 per second (two in flight at times);
   - assertions: every answer 200 and identical to its first answer apart from `computed_at_utc`; p95 ≤ 300 ms and
     p99 ≤ 800 ms per phase (the frozen P13-T011 route budget); no 429.
   It records per-request times in its receipt. It is part of the national check, so every later deploy reruns it.
3. **Staging E2E route journey** (`tests/e2e/staging/`, Playwright with the pinned browsers, against
   `https://maps.labouffe.in`, anonymous; chromium desktop and Android emulation): open the map, open directions, enter two Bengaluru stops, calculate, and see
   a drawn route with distance and time; failure keeps screenshot, trace, console and network. Runner `scripts/e2e/staging.py`
   (run.py serves local fixtures only); read-only, no account.
4. Then P13-T011 resumes on Oracle (generator capped on the VM, user decision 13 Dec 2026).

## Not claimed
Capacity rating, P14 targets, or production readiness. The latency check proves the budget on the idle VM only.
