## Overture places in search, and India suggestions while typing, are live — 23 December 2026

Ledger **407/507 passed, 100 remaining**, unchanged.

- **Built:** a type-ahead index of 5.06 million places in India, 3.62 million of them businesses and places from Overture Maps. Search by Enter and the place card use it too.
- **Checked:** 32 of 32 example searches on the real index, the Go, page and deploy tests, and an Overture place opened on the live site.
- **Records:** 43 receipts rebound after the drive came back. CI/CD plan closed: a ship takes 6 to 8 minutes, 23 before. Liquid Glass phase 9 closed.
- **Live on maps.labouffe.in** (`298dc7a98`, 460 s): all 19 data checks and every browser visit pass. The first run had one search time out and a route check that chose a stadium.
- **Built after the ship, not live yet:** directions to stadiums, parks and airports start or end at the nearest open road within 2 km, and the page says so. Both plans are finished.

## Maps page: offline searches, one wording file, and an honest acceptance count — 23 December 2026

Ledger **407/507 passed, 100 remaining** (491 before). Nothing failed: 84 passes used screens of the old page and are marked out of date.

- **Live on maps.labouffe.in** (`d03315f5f`, 365 s): a search, PIN or route asked for while offline waits and goes on when the connection is back. The PIN retry button shows again.
- **Checked on the live site, once:** 29 of 29, now with Firefox and the offline search. The first map tile is asked for after 2.9 s on a desktop (12.4 s in phase 1) and 3.4 s on
  an emulated iPhone (10.6 s), which misses the 3.0 s limit. Moving the map stays at 60 frames a second.
- **Receipts:** 61 rebound to their exact bytes, 46 wait for the evidence drive, which gives an input/output error.
- **Open:** where to build the India type-ahead index (U3), and housekeeping (P9.8). **Not tested:** real phones, screen readers, desktop Safari, Studio with a real account.
  More in the [phase 9 record](docs/implementation-plan/LiquidGlassMapsUX/Phase9_VerifyAndShip/checklist.md#record-23-december-2026).

## Search, directions, saved places, Studio and the new map look are live — 23 December 2026

- **Live on maps.labouffe.in:** Liquid Glass phases 5 to 8 as built, CI/CD phase 7 and ApiGateway pull request 13. Two ships: the gateway alone, then page,
  services and map bundle. Labels carry the local name in nine Indian scripts.
- **Checked on the live site:** 20 of 20, once: map, search, place card, PIN, route, steps, dragging a stop and the sign-in form, on desktop light and dark and
  an emulated iPhone. The new fonts arrive through Cloudflare with the expected bytes.
- **Caught before the ship:** the settings still pinned the old map bundle, which the new page refuses, so the map would have been blank (CP-142).
- **Checked by the user:** signing in, saving Home and removing it worked.
- **Open:** where to build the India type-ahead index (U3, so suggestions stay off); the rest of P8.8.
- **Not tested:** Studio with a real account, choosing between several routes, real phones, Firefox and desktop Safari. More in the
  [handover](docs/implementation-plan/LiquidGlassMapsUX/HANDOVER.md).

## New Maps page live: Liquid Glass phase 4, with CI/CD phases 4 and 6 — 23 December 2026

- **Live on maps.labouffe.in:** one floating panel over a full-screen map, place cards, dropped pins, sharing, a dark theme and the name "labouffe Maps". Route answers carry turn
  types, street names and "via". Saved places and the type-ahead code are on the server without a control in the page.
- **Checked on the live site:** map, search, PIN, directions and the sign-in form, once each; pan 60 fps. `stack.py verify` passes every check.
- **Not tested:** signing in with a real number, real phones, other browsers and the older suites named in the
  [phase 4 checklist](docs/implementation-plan/LiquidGlassMapsUX/Phase4_MapShell/checklist.md). Routes saved before this ship no longer open.
- **CI/CD:** phases 1 to 6 are done. The pre-ship check takes about 107 s against its 75 s target and is recorded as missed. Next is phase 7, with the user's go-ahead.

## Liquid Glass Maps phase 3 finished: all six checks pass on staging — 23 December 2026

The page-start fix shipped alone as `8fbb93fc1`. First tile request on a first visit: 2.2 to 2.5 s on desktop and 2.0 to 2.4 s on the iPhone profile (limit
3.0 s); repeat visits 0.6 to 0.8 s (limit 1.5 s). A run four minutes earlier passed 5 of 6 on a slow connection and is kept: a desktop visitor on a slow
connection still misses the limits, mostly because of 2.7 MB of first tiles. The images are not scanned (billing). Record and lessons:
`docs/implementation-plan/LiquidGlassMapsUX/Phase3_FastStartAndServing/`. Phase 4 is in progress on a local branch.

## Liquid Glass Maps phase 3 is live; two of its six checks still fail — 22 December 2026

Ledger **491/507 passed, 16 remaining** (no change).

- **Start:** the page asks one question instead of four, downloads each style file once, and loads the area, road and metadata tools when used.
- **Size:** first script 84 KiB (limit 300). With the preloaded map code 400 KiB, down from 468; MapLibre alone is about 309 KiB.
- **Fixed:** a layer filter changed while tiles were loading was dropped (CP-134).
- **Tests:** five browser suites had been failing since the November and December sign-in work. They are repaired and pass.
- **Measured on staging:** a first visit is ready after 6.9 s on desktop (was 13.8) and 3.5 s on the iPhone profile (was 11.2); a repeat visit after
  2.0 and 1.2 s.
- **Open:** desktop first visits miss both speed limits in the recorder, which draws on the processor; with normal graphics the first tile request
  meets its limit. One 3 KB file was sent uncompressed; the fix is committed, not deployed.
- **Next:** ship the fix, measure again. Details in the
  [phase 3 checklist](docs/implementation-plan/LiquidGlassMapsUX/Phase3_FastStartAndServing/checklist.md).

## Liquid Glass Maps phase 2 finished: the shared glass kit exists and Maps pins it — 22 December 2026

No Maps screen changed. Ledger **491/507 passed, 16 remaining** (no change).

- **Kit:** glass that stays readable over the map (lowest contrast 4.55:1), a draggable sheet, search field, menu and buttons, all in
  `@labouffe/ui`, in [FoodDeliveryAppUI pull request 8](https://github.com/parthu-reddy/FoodDeliveryAppUI/pull/8). It was reviewed, fixed and
  merged on 22 December; Maps now pins the merged head `7a8b411`, which fixes five sheet drag faults and one search field fault.
- **Checked:** labouffe's 1,945 tests pass and none is lost; 69 of 69 checks in Chromium and WebKit; `liquid_glass_ux.py phase2` passes 4 of 4.
  Not checked on a physical phone or with VoiceOver.
- **Design gates:** the matching update of labouffe's gates is pushed to RandomDocuments `main` (`aaec872`).
- **Next:** phase 3, after the user agrees. Details in the [phase 2 checklist](docs/implementation-plan/LiquidGlassMapsUX/Phase2_SharedGlassKit/checklist.md).

## Liquid Glass Maps phase 1 finished: every control mapped, live baseline recorded — 22 December 2026

No product code changed. Ledger **491/507 passed, 16 remaining** (no change).

- **Map:** all 414 controls have a decided home in the new design; 364 keep their name and 50 change. Tests and acceptance records are joined to
  them in `interaction-map.json`.
- **Baseline:** the live map is ready after 13.8 s cold and 10.7 s warm on desktop Chromium. Search and short routes answer in about half a second.
- **Gate:** `python3 scripts/testing/liquid_glass_ux.py phase1` passes 4 of 4.
- **Found for phase 6:** three of six plausible Bengaluru route pairs were refused because an endpoint is not on a public road.
- **Next:** P2.1 and P3.1. Details in the [phase 1 checklist](docs/implementation-plan/LiquidGlassMapsUX/Phase1_Inventory/checklist.md).

## Liquid Glass Maps plan re-checked and split by model — 22 December 2026

Plan only; no product code changed. Ledger **490/507 passed, 17 remaining** (no change).

- **Plan:** [LiquidGlassMapsUX](docs/implementation-plan/LiquidGlassMapsUX/README.md), nine phases, written 11 December and checked again against
  current source. Ten points were corrected; the most serious told the implementer to delete the routes that serve search and directions.
- **Who does it:** 86 work packages, 58 for Sonnet and 28 for Opus, in
  [EXECUTION.md](docs/implementation-plan/LiquidGlassMapsUX/EXECUTION.md). `python3 scripts/testing/liquid_glass_plan.py --next` checks the plan and
  lists what can start.
- **Next:** the user starts the work. First packages: P1.1 and P1.5.

## P14-T006 passed on warm services — 22 December 2026

Ledger **490/507 passed, 17 remaining** (+1: P14-T006).

- **Passed:** run `20261222T015537Z` holds all 15 gates. No acknowledged write lost, no ACL breach, no dropped offer, no failed session pass. Map p95 is
  92.0 ms at baseline and 92.7 ms recovered (target 100); search_poi is 286 and 297 ms (target 400).
- **Deployed for it:** sign-in requests have their own proxy slots, and nearby places asks the search engine for 15 rows instead of 50 (`42eae8e91`).
- **Rule changed by the user before the run (T26):** recovery latency is judged over the whole recovered window. Refusals and errors are still judged each
  minute. Under the old per-minute rule this run would have failed on three map minutes (102, 101 and 112 ms).
- **Not shown:** latency just after a deploy. The first run after it, `20261222T011433Z`, started cold and failed three gates.
- **Later, stricter option:** [make map tiles faster](docs/implementation-plan/MapTileLatency/README.md). Details in
  [decisions T26 and T27](execution/maps-priority/p14-t006-oracle/DECISIONS.md).

## P14-T006 rerun on the one-replica stack failed 4 of 15 gates — 21 December 2026

Ledger **489/507 passed, 18 remaining** (no change).

- **Recorded as failed:** run `20261221T073448Z`. No acknowledged write lost, no ACL breach, no incorrect 2xx, no resource or limit gate failed. The
  receipt of `20261220T134347Z` is kept in `evidence/P14/P14-T006/superseded/20261220T134347Z`.
  - `baseline_within_adopted_targets`: search_poi p95 401.3 ms (target 400). Map now passes at 96 ms.
  - `latency_recovered_within_budget`: 6 of 8 one-minute buckets pass; the whole recovered window meets every target.
  - `no_offer_dropped`: the load generator, which shares the VM, was 260.9 ms late with 1 of 396,000 offers (limit 250) and never sent it.
  - `sessions_within_budget_and_quota`: three session checks got a 503 during the 2.5x hold; each next check passed.
- **Open question for the user:** the recovery gate's per-minute rule also fails 15 of 20 one-minute buckets of normal traffic before any overload.
  Keep it, or judge latency targets over the whole recovered window? Numbers and the option are in
  [decision T25](execution/maps-priority/p14-t006-oracle/DECISIONS.md). The gate is unchanged.

## P14-T020 passed on the one-replica stack — 21 December 2026

Ledger **489/507 passed, 18 remaining** (+1: P14-T020).

- **Deployed:** one Valhalla replica and no `maps-autoscale.service`; the deploy's `engine_replicas` and `no_replica_policy_unit` checks are true.
- **Passed:** drill `20261221T064846Z` holds all 12 gates: 557 ACL probes with no breach, 188 replayed writes with none wrong, 660 resources
  created and 660 deleted. `autoscale_oscillation` is not applicable with one engine replica
  ([decision](execution/maps-priority/p14-t020-oracle/DECISIONS.md)).
- **Fixed in the recorder:** it could not read the status of a reopened procedure and crashed, and would have left "Open again" on the
  checklist line. It now reads both, names the withdrawn run, and refuses if the ledger row does not keep that run.
- **Kept:** the withdrawn receipt of 20 December, in `evidence/P14/P14-T020/superseded/20261220T041333Z`.

## P14-T020 open again: one engine replica, replica policy removed (not deployed) — 21 December 2026

Ledger **488/507 passed, 19 remaining** (P14-T020 reopened).

- **Decided (user, option A):** Valhalla runs one replica. A second cannot add capacity: the release service sends it at most
  `CountryEngineSlots` operations at once, as many as one replica's worker threads. P14-T006 with identical inputs had `route_short`
  p95 31 ms worse with two replicas than with one ([decision](execution/maps-priority/p14-t020-oracle/DECISIONS.md)).
- **Changed:** compose pins `deploy.replicas: 1`, derived from the slots and threads and tested. The autoscaler, its unit and policy file,
  the policy run, the drill's Valhalla actions, `scale_down_check.py` and the rotating engine client are removed. `stack.py up` deletes a
  leftover `maps-autoscale.service`; `stack.py deploy` and
  `reboot-check` report `no_replica_policy_unit`, and every status check requires the derived Valhalla count (`engine_replicas`).
- **Withdrawn:** the 20 December pass rested on the policy run; its receipt stays as history.
- **Next:** deploy, then the [Phase 5 drill](execution/maps-priority/p14-t020-oracle/Phase5_OneEngineReplica/plan.md). `autoscale_oscillation`
  is not applicable with one engine replica (user, 21 December 2026). The recorder derives that from the code, compose and the run's
  samples, and treats the variant as not executed if any of them gives another count.

## Routing scale-down no longer fails the release context (fix not yet deployed) — 20 December 2026

Ledger **489/507 passed, 18 remaining** (no change).

- **Found:** both P14-T006 calibrations (`20261220T104500Z`, `20261220T105432Z`) failed when the autoscaler removed the second Valhalla. The stopping
  replica keeps accepting connections and answers 503 until Docker kills it after 10 s. `scripts/deploy/scale_down_check.py` reproduced it: the
  release context answered 503 to 64 of 153 requests while the other replica answered every one.
- **Fixed:** the engine client asks the engine's other addresses after a 503 or a failed connection ([decision T24](execution/maps-priority/p14-t006-oracle/DECISIONS.md)).
  Six [planted defects](tests/deploy/mutations/engine_replicas.json) are caught.
- **Unproven until deployed:** rerun `scale_down_check.py` on staging; it must exit 0.

## 20 Dec 2026: scale-down fix deployed; P14-T006 rerun failed 3 of 15 gates

- The scale-down fix (f9fed47f9) is on staging. `scale_down_check.py`: the release context answered 200 to all 150 requests while Valhalla went from 2 replicas to 1.
- P14-T006 run `20261220T134347Z`: **failed**, recorded (ledger unchanged at 489 passed, 18 open). No acknowledged write lost, no ACL breach, no incorrect 2xx, no resource or limit gate failed.
  - `baseline_within_adopted_targets`: map p95 112 ms (target 100), search_poi 424 ms (400).
  - `latency_recovered_within_budget`: no recovery bucket passed; map and search_poi stay just over target.
  - `sessions_within_budget_and_quota`: one sign-in was refused with 503 during the 2.5x hold (shard 1, pass 50).
- Latency is higher than in the 18 Dec run of record at 1x (map 112 vs 102, route_short 284 vs 249 ms p95). The cause is not established.

## Hourly backup added, off by default, and reviewed — 20 December 2026

Ledger **489/507 passed, 18 remaining** (no change).

- **Added** (`9f91736a9`): an hourly backup of the database and the security journal to a private bucket, off until a backup location exists
  ([switch](config/deploy/backup.json)). Adopted limits: at most 65 minutes of loss, recovery within 4 hours; **not met today**.
- **Review:** the commit had left one planted-defect case unable to run (`local_backup_uploads`); it is updated, as is an older one
  (`verify_skips_identity`). Ten new [defect cases](tests/deploy/mutations/phase11_backup.json) cover the backup guards; all 12 are caught.
- **Unproven:** nothing has run on the server. Whether the scheduled job finds the `oci` tool there, and a real upload and restore, are checked
  when a bucket is configured.

## P14-T020 passes: a write in progress when a replica is killed takes effect once — 20 December 2026

Ledger **489/507 passed, 18 remaining** (+1: P14-T020).

- **P14-T020** ([receipt](evidence/P14/P14-T020/manifest.json), [record](execution/maps-priority/p14-t020-oracle/DECISIONS.md)): **passed** on Oracle
  staging, drill `20261220T041333Z` with policy run `20261219T075900Z`. Two area writes were open on the edge replica when it was killed. Both were
  sent again with the same key and succeeded, and the 660 resources created equal the 660 removed, so nothing was lost or duplicated.
- **Limits:** one VM, so no host loss; the policy scales Valhalla only; the policy run used the previous images; no capacity or availability claim.
- **Review:** recomputed from the raw files and the gateway log. All 50 mutations are caught. `mutate.py` no longer lets stale bytecode hide a mutant.
- **Deploy:** none needed. The change is test tooling; staging already runs the pinned images.


## P12-T029 and P15-T025 advance but stay open: five browser profiles pass on fixtures — 19 December 2026

Ledger **488/507 passed, 19 remaining** (no change). [Status](execution/maps-priority/p12-t029-p15-t025/STATUS.md), [not done](execution/maps-priority/p12-t029-p15-t025/UNDONE.md).

- **Passed** in desktop Chromium, Firefox and WebKit and emulated Android and iOS, at `/` and `/maps-service/`: compatibility 16, independent client 10
  and workflows 13 tests per profile and path. Real sign-in boundaries passed in all five at `/`, with a 3 December gateway jar.
- **Still needed:** private overlays, downloads, copy link and access control with real accounts in every engine; a person's
  [screen-reader check](phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/HumanResponsibility/screen-reader-checklist.md).
- **Served changes, live since 20 December** (foundation-checks 50567712403, publish-images 50568595154, pins `c6c62bf94`): a static release answers an absent tile with an empty 204 (was 404 without CORS, which another origin saw as
  a network failure); muted text is darker to meet 4.5:1 contrast.
- **Decision (user, 19 December):** saved routes, area comparison and analysis are meant to be hidden while a national release is attached.
- **Unproven:** the cause of the old 502 and of the Android listener spikes.
- **Review:** results recounted from the raw Playwright reports; affected Go, web, map, deploy and contract suites rerun on merged main.


## P14-T023 passes: the old load proof is refused; the current version has no capacity proof — 19 December 2026

Ledger **488/507 passed, 19 remaining** (+1: P14-T023).

- **P14-T023** ([receipt](evidence/P14/P14-T023/manifest.json), [record](execution/maps-priority/p14-t023-oracle/README.md)): **passed**. P14-T005's
  receipt, submitted for the current version, is refused as stale: 13 serving and workload files changed.
- **The current version's capacity gate is blocked.** Its rated run `20261219T113125Z` met every exercised latency budget with no error
  response, but one of 402,600 offers was never sent (the generator was 261 ms late against 250 ms), so the run did not pass and was not repeated.
  P14-T005 stays proof for the 15 December version only.
- **Review:** counts and percentiles were recomputed from the raw rows and agree with the report; all bound hashes match.


## P14-T021 passes, conditionally: the capacity and cost envelope is explicit — 19 December 2026

Ledger **487/507 passed, 20 remaining** (+1: P14-T021).

- **P14-T021** ([receipt](evidence/P14/P14-T021/manifest.json), [envelope](evidence/P14/P14-T021/capacity-cost-envelope.json)): **passed**, all
  eight gates. The envelope is derived from recorded runs, not re-measured: rated 220 offers/s mix (P14-T005), host headroom, response bytes, data
  inventory and the operator's costs. One VM, no failover, no autoscaled capacity claimed.
- **Condition:** USD 0 holds only while egress stays within Oracle's free 10 TB a month, 15.2% of the rated load sustained (65.7 TB). The operator
  chose that cap; nothing in the stack enforces it. The host (4 CPUs, 24 GB) is checked against the limits the operator stated; Oracle's Always Free
  page says 2 OCPUs and 12 GB; the operator confirmed 4 and 24 from their Oracle console (relayed by the P14-T007 session), and that figure is used.
- **P14-T020 stays open, `incomplete`:** the drill (20261219T084450Z) passes every gate after two ApiGateway fixes (PR 12, merged), the policy run
  passes, and the in-flight write replay variant has not run ([receipt](evidence/P14/P14-T020/manifest.json)).


## P14-T017 passes and P14-T018 fails on Oracle staging — 19 December 2026

Ledger **486/507 passed, 21 remaining** (+1: P14-T017).

- **P14-T017**, cache failure and stampede, run `20261219T005603Z`: **passed**, all nine gates
  ([receipt](evidence/P14/P14-T017/manifest.json)). Three page-cache drops with bursts; database connections peaked at 10, no acknowledged write was
  lost and no private and public answers mixed. The first run of record (`20261218T163717Z`) failed gate 5: short routes hung behind
  cold disk reads. A country route under 50 km now ends after 4 s.
- **P14-T018**, builder isolation, run `20261218T202320Z`: **failed on staging**, gates 2, 3 and 4
  ([receipt](evidence/P14/P14-T018/manifest.json)). A national build on the serving host raised every gated p95 by more than 20% (tiles 77 to
  109 ms) and missed its deadline, for lack of CPU. No request failed and the active release was untouched.
- **Next for P14-T018:** an operator decision on a separate build worker, then a rerun with the builder there
  ([DECISIONS B13](execution/maps-priority/p14-t018-oracle/DECISIONS.md)). Do not run national builds on the serving host.
- Deployed: Martin's memory limit sized to the basemap (CP-126) and the short-route deadline (CP-127).


## P14-T006 rerun with load shedding: still failed, 13 of 15 gates hold — 18 December 2026

Ledger **485/507 passed, 22 remaining** (no change). On the user's decision, a newer run's verdict replaces a failed one.
The row now records run of record `20261218T074538Z` as **failed on staging**
([receipt](evidence/P14/P14-T006/manifest.json), [report](evidence/P14/P14-T006/step-stress-recovery.json),
[decisions T19–T23](execution/maps-priority/p14-t006-oracle/DECISIONS.md)).

- **Earlier verdict:** `20261218T010130Z` is archived unchanged under
  [superseded/20261218T010130Z](evidence/P14/P14-T006/superseded/20261218T010130Z/manifest.json). The ledger row's
  `attempts` keeps it with its hashes and the serving inputs that changed (compose and eight image pins).
- **Recorder rule (`record.py`):** a rerun replaces a failed verdict only when a serving input differs from the
  recorded receipt's. An identical rerun is refused, and a passed verdict is final.
- **What changed in the stack (T19, T21):**
  - **public:** tile admission returns `TILE_BUSY`;
  - **proxy:** a 384 MiB limit and `GOMEMLIMIT`;
  - **gateway:** the pool reuses its newest connection first and drops idle ones (ApiGateway PR #11, merged);
  - **front door:** the proxy caps tiles at 96+96 and the API at 48+48 and refuses beyond that with 503
    `PROXY_TILE_BUSY` or `PROXY_API_BUSY`.
- **Now held:** backpressure_explicit (0 unexplained in the hold), no_offer_dropped (0 unsent, 0 timeouts) and
  resources_recovered. Refusals reach the client with a p95 of 158–199 ms.
- **Still failed:** two gates on latency at the adopted 1x rate:
  - baseline_within_adopted_targets: the map p95 was 101.7 ms against 100 ms;
  - latency_recovered_within_budget: in recovery the map p95 was 111.6 ms and search_poi 427 ms.
  The host is 72% busy at 1x, so passing needs faster serving or more CPU, not more shedding.

## P14-T006 fails on Oracle staging: step stress saturates at about 1.5x and recovers late — 18 December 2026

Ledger **485/507 passed, 22 remaining** (no change). **P14-T006**, the original step-stress, saturation, backpressure and
recovery procedure, ran on Oracle staging as run of record `20261218T010130Z` and is recorded as **failed on staging**
([receipt](evidence/P14/P14-T006/manifest.json), [report](evidence/P14/P14-T006/step-stress-recovery.json),
[decisions T1–T18](execution/maps-priority/p14-t006-oracle/DECISIONS.md)). 11 of 15 gates held.

- **Held:**
  - the baseline met every adopted target, saturation was reached, and limits stayed bounded;
  - 0 incorrect 2xx, 1,345 ACL probes with 0 breaches, and 880 writes read back with 0 lost;
  - the guard never tripped, and cleanup left 0.
- **Failed:**
  - **backpressure:** overload became 16,913 timeouts against 125 named 429s;
  - **dropped offers:** 87,685 offers were refused at the generator's in-flight cap while answers slowed;
  - **recovery:** latency took 420 s to return, against a 120 s budget;
  - **resources:** the gateway's and public service's connections and fds had not recovered by the end.
- **Calibration:** calibration 1 exposed four tooling defects, fixed in e75d43754 (T13–T15). Calibration 2 was clean
  on Phase 2 items 1–5.
- **A pass needs changes to the stack:** early load-shedding and connection-pool limits. Rerunning the tooling as it is
  won't change the result.

## P14-T007 fails on Oracle staging: eight-hour soak, 6 late drops and one cache-growth series — 18 December 2026

Ledger **485/507 passed, 22 remaining** (no change). **P14-T007**, the original eight-hour soak, ran by its procedure on
Oracle staging as run of record `20261217T081025Z` and is recorded as **failed on staging**
([receipt](evidence/P14/P14-T007/manifest.json), [report](evidence/P14/P14-T007/eight-hour-soak-report.json),
[decisions S1–S22](execution/maps-priority/p14-t007-oracle/DECISIONS.md)). `record.py` re-derived all 15 gates from
6,342,600 rows; 12 held.

- **Held:**
  - 6,342,594 offers answered correctly, with 0 5xx, timeouts, 429s or other 4xx;
  - latency targets met in the full window and in every hour;
  - 2,877 ACL probes with 0 breaches, and 19,242 writes read back with 0 lost;
  - sessions rotated within budget, cleanup left 0, and 119 of 120 series were bounded.
- **Failed:**
  - **dropped offers and a recurring failure:** 6 offers were left unsent in hours 2, 3, 4 and 7 because the
    co-located generator was late;
  - **growth:** database `shmem` rose from 47 MiB to 107 MiB. That is Postgres's 128 MiB `shared_buffers` still
    filling (configuration read on the VM), but the rule fixed before the run judges it growth and is not
    reinterpreted afterwards.
- **A rerun needs the user's decision:** judge memory against configured caps, and accept the generator's rare late
  drops or give the generator more CPU or a separate host.

## P14-T007 soak paused at the user's request; tooling ready for a fresh eight-hour run — 17 December 2026

Ledger **485/507 passed, 22 remaining** (no change): **P14-T007** (the original eight-hour soak) is not recorded.
The tooling, calibrations and pass bounds are in 3ab71d1d2 ([plan and decisions S1–S20](execution/maps-priority/p14-t007-oracle/)).

- **Run of record `20261217T052758Z`:** started 05:31 UTC. At the user's request, to free the VM for the Food Delivery
  app, it was stopped at 06:45 UTC.
  - The `--resume` cleanup left 0 load-user rows.
  - The recorder refuses the partial run: a stopped run cannot be labelled an eight-hour soak (S20).
- **Defect found by that run:** in its first 1.74 s it dropped 153 offers and drew one 429. Each shard counted its
  6.34-million-offer schedule after the start instant (S19).
  - The count now runs before the start.
  - A node test at the full eight-hour length asserts a first-second lag below 100 ms. The fix measures 3–8 ms under
    the full suite; the planted defect gives 161–208 ms.
- **Calibrations:** three 1,200 s runs on staging.
  - The first two failed generator memory, because node sized its heap from the VM. Since S16 the heap is capped at
    128 MiB, and each shard reports its live limit.
  - The third passed items 1–5: database 2,191 B per acknowledged write; bound 5,120 B.
- **Guards:** 35 planted defects across controller, generator and recorder, each killed by its target test.
- **Next:** when the user resumes, recheck VM headroom and that no other run is active, then
  `p14_oracle.py --procedure P14-T007 --seconds 28800` and `record.py RUN`.

## P14-T004 fails on Oracle staging: the 500-rps source smoke drops offers — 16 December 2026

Ledger **485/507 passed, 22 remaining** (no change): **P14-T004** (original five-hundred-rps mixed smoke) ran by its
original procedure on Oracle staging in the smoke of record `20261216T035907Z`. It is recorded as
**failed on staging** ([receipt](evidence/P14/P14-T004/manifest.json),
[report](evidence/P14/P14-T004/500rps-smoke-report.json), [plan and decisions E1–E14](execution/maps-priority/p14-t004-oracle/)).
`execution/maps-priority/p14-t004-oracle/record.py` re-derived every item of
[validation.md](execution/maps-priority/p14-t004-oracle/Phase4_Smoke/validation.md) from the 30,000 raw rows; that
file was fixed and committed before any run.

- **Mix and rates:** 425 tiles, 50 postal, 20 routes and 5 signed-in writes per second for 60 s, open arrival from one
  schedule in ten shards. 500/s attempted, 345.4/s sent and answered, 341.2/s correct.
- **Errors:**
  - 5xx 0, timeouts 0, transport 0, other 4xx 0, incorrect 2xx 0;
  - 429: 252, all named (242 `ROUTING_BUSY`, 10 `AREA_BUSY`);
  - **9,275 dropped iterations** (`unsent_capacity`).
- **Zero-5xx condition: not met.** There were no 5xx, but 9,275 offers never received an HTTP status.
- **Correctness:**
  - all answers correct;
  - 100 of 100 ACL probes correct, 0 breaches;
  - 0 acknowledged writes lost on read-back;
  - dynamic 5xx/timeout fraction 0.
- **Why:** one 4-CPU VM serving and generating ran 94.9% busy. The services answered at p50 near 1.3 s. 500/s at that
  latency needs about 650 requests in flight, more than the 480 cap under the gateway's 512-connection pool (E14).
  The generator was not the limit. A pass needs a host change, which is a new procedure decision, not a rerun (E12).
- **Fixed on the way (Phase 3):**
  - ACL probes and read-back now wait out `AREA_BUSY` (E13);
  - the recorder now uses readiness's 200 tiles, and handles a tile declared for two cities.
- **Guards:** 46 planted defects across the controller, generator and recorder, each killed by its target test.
  CP-113 gained a recurrence: two concurrent `mutate.py` runs, where start-up recovery restores another run's live
  mutant. Lessons are in each phase's `mistakes_and_improvements.md`.

## P14-T005 passes on Oracle staging: 30-minute rated mixed load — 15 December 2026

Ledger **485/507 passed, 22 remaining** (+1): **P14-T005** (thirty-minute rated mixed load), closed by the original
procedure on Oracle staging in rated run `20261215T104510Z`. `execution/maps-priority/p14-t005-oracle/record.py`
re-derived every number from the 402,600 raw response rows before recording
([receipt](evidence/P14/P14-T005/manifest.json), [histograms](evidence/P14/P14-T005/rated-load-histograms.json),
[decisions D22–D25](execution/maps-priority/p14-t005-oracle/DECISIONS.md)).

- **Load:** 1800 s after a recorded 30 s warm-up of the adopted mix: 200 logical tiles/s plus 20 dynamic operations/s,
  from 25 actors. All 402,600 offers were sent and correct, with no 4xx, 429, 5xx or timeouts. Tiles came from 20
  cities at z10–14, postal from all 23 circles, routes from 15 cities and search from 14 places.
- **p95/p99 ms:** map 65.8/126.3; postal_neighbours 47.6/89.0; route_short 178.7/265.3; search_text 110.8/182.2;
  search_poi 293.9/387.6; search_reverse 81.4/124.6; area/note reads and writes at most 118.0/190.7.
- **Budgets (`workloads.v1.json`):** met: dynamic_public_mvt, postal_neighbours, area_metadata, short_route,
  forward_geocode, reverse_geocode, and the dynamic 5xx/timeout fraction. immutable_tile_hit is not measured: it is
  an edge target and staging has no edge cache on this path.
- **Limits:** one 4-CPU VM serving and generating; capacity_rated and production_ready false. The controller lost the
  VM 11 minutes in; the run was finished with `p14_oracle.py --resume` (D24).
- **Fixed on the way:** gateway upstream pool (ApiGateway `19826b6`), public/proxy CPU caps and tile gzip pass-through
  (`fd54ca049`), the generator's tile population and gzip (D23), detached stages with resume (D24).
- **Recorder:** 20 tests; 18 planted defects, each killed by its target test
  (`evidence/P14/P14-T005/mutations/phase4-record/`). Lessons:
  [Phase 4](execution/maps-priority/p14-t005-oracle/Phase4_RatedRun/mistakes_and_improvements.md) (CP-117, CP-118).
- **Not pushed:** `d6bd2ba20`, `a2e4f56a5` and this recording wait for the user's word and the public/private cycle.

## P13-T011 passes on Oracle staging; routing engine and gateway fixed — 13 December 2026

Ledger **484/507 passed, 23 remaining** (+1): **P13-T011** (build limits protect serving), closed by the original
procedure on Oracle staging in run `20261213T140345Z`, started 3 minutes after a fresh deploy. All 25 assertions pass
and re-derive from the raw response rows
([receipt](evidence/P13/P13-T011/manifest.json), [decisions](execution/maps-priority/p13-t011-oracle/DECISIONS.md)).

- **Load:**
  - 1800 s baseline of 371 050 requests, all correct.
  - Route/map p95 107.4/7.8 ms.
  - With a candidate build: +5%/+12% healthy and +3%/+5% exhausted, against a +20% bound.
  - Recovery 105.9/7.4 ms.
- **Candidates:**
  - The healthy build finished within quota.
  - The exhausted build was refused visibly, its retry was refused, and nothing was sealed.
  - Active data unchanged; no serving restart.
- **Production fixes found by the run, all deployed (pins `cbba0d6b9`):**
  - **Valhalla crash** under concurrent routes (D5).
  - **Valhalla memory:** caches counted per reader (4 x 256 MiB), and fixed glibc thresholds stop the per-route
    page faulting that made routes 25% costlier after sustained load (D8).
  - **Gateway CPU:** 2 CPUs, so the first load after a deploy no longer fails while the JVM warms up (D9; the likely
    cause of the post-deploy 504, O1).
  - **Route set ids** are content-based (D4).
- **Harness:** a resource sampler runs beside every stage; the load shards partition one schedule (D7);
  `scripts/performance/valhalla_state.py` probes the engine's cost per route.
- **Still open:** O2 (per-route readiness canary and repeated denied-edge retries cost engine time under bursts).
- **P15:** P15-T007 and P15-T002 refreshed for deploy `20261213T140304Z`.

`production_ready=false`.

## Oracle Phase 10: staging signs in through labouffe (deployed) — 7 December 2026

The Maps server now signs in through labouffe's `identity-maps` listener (`https://140.245.234.137:8446`, mTLS) instead
of the co-located stand-in. Commit `55db62a5d` on main, deployed 7 Dec 2026.

- **Config:** `identity` block in `config/deploy/oracle-staging.json`; labouffe's public server CA copied to
  `deploy/identity/labouffe-maps-identity-ca.crt` (SHA-256 `04d7ad7d…1ad5`, refused if it differs). The edge adapter is
  rendered from it; `configure` sends the CA.
- **Stand-in removed from the server path:** compose list, `up`, Vault secrets, internal CA leaves/stores/signing key,
  Java on the host, `stack.py otp`; its containers, volumes and private files were removed by `reconcile --apply`.
  The local developer stand-in is unchanged.
- **New checks** in `verify`, `deploy`, `reboot-check`: `identity_reachable`, `identity_refuses_strangers`, `no_standin`
  (all green on staging); `sign_in_shape` only with `verify --phone`, otherwise `PENDING`. Wrong-port proof: red.
- **Receipts:** `evidence/deploy/oracle-staging/stack/20261207T043350Z-deploy.json` (69/69, postal, routing and search
  live) and `20261207T042856Z-verify.json`.
- **Open for the user:** sign in with their own labouffe account at `https://maps.labouffe.in`; optional H10c number
  for `sign_in_shape`.

[Phase 10](docs/deployment/OracleStagingDeployment/Phase10_LabouffeIdentity/plan.md). `production_ready=false`.

## Compressed request bodies reinstated; P05-T028 and XC-T011 closed — 3 December 2026

The user reversed the 25 November decision ("Accept compressed", [input decision](docs/development/INPUT-DECISIONS.md)).
Gzip request bodies are accepted again, bounded on the decompressed size, with no toggle. Ledger **481/507 passed, 26 remaining**
(+2): **P05-T028** and **XC-T011**, closed by the original procedures on a fresh owned stack.

- **Gateway:** ApiGateway PR 6 (`047b833`, `8673887`, `8fb087b`). `MapsGatewayFilter` inflates gzip once, before the chain, with per-route
  limits equal to the edge's; an over-limit expansion is 413 from the gateway with zero edge events.
- **Edge:** `httpapi.BoundBody` and `ReadBounded` bound decompressed bytes (413, refused inside handler permits before parsing); contracts
  and the tests that pinned 415 are updated.
- **Runtime finding:** the first owned-stack run showed the gateway inflating lazily, so the edge had already resolved identity when the
  413 came. Fixed in `8fb087b`; the new chain-never-invoked assertion was seen red on the earlier code.
- **Checks:** P05-T028 (plain and gzip, L-1/L/L+1, seven actors) and XC-T011 (every body route) passed through Caddy and the gateway.
  The direct service path passed in the area-revision and metadata-editor native PostGIS suites. First failures are retained in
  `execution/maps-priority/compressed-bodies/logs/`.
- **Still open:** XC-T026 (user: keep parked), P15-T007 (Oracle staging, separate session), P14-T023 (no passed rated run A).
  The 25 November entries below are superseded. `production_ready=false`.

[Batch record](execution/maps-priority/compressed-bodies/DECISIONS.md).

## Release-switch cache identity — 27 November 2026

P13-T025 passed on a fresh owned stack (ledger 479 passed, 28 remaining):
- Cache namespaces and revocation survive a release switch.
- Capabilities and the public TileJSON/style URLs now follow `platform.release_active`, and retained releases keep their
  immutable URLs.
- The private cache key binds release, caller and authorisation revision, and is rechecked after the grant check.
- After a concurrent revoke, S2 activation, rollback and withdrawal, no stale, private or withdrawn response came back.
  The revoked and anonymous replays answered like an unknown ID.

Earlier receipts that pinned the changed files were rebound with
`execution/maps-priority/release-admin/harness/rebind_ledger.py`: 35 on 27 November, and 58 on 30 November after the
archive drive was mounted. All 140 passed receipts now pass the audit
([batch handoff](execution/maps-priority/release-admin/HANDOFF.md)). P15-T002 is the separate supply-chain session.
`production_ready=false`.

## Release administration and independent hosting — 27 November 2026

Two more original procedures passed on fresh owned Caddy/Java IdentityService/Java ApiGateway/Go edge/PostGIS stacks
(ledger 478 passed, 29 remaining):
- P13-T028: no unauthorised publish, import or rollback can move the active release set or layer catalogue (seven
  actors, forged headers, path variants, hostile manifests; SQL state checked after every refusal).
- P15-T024: an independent second-origin MapLibre client renders the public map with correct MIME/CORS/cache/encoding/
  206/304, and the internal worker credential rotates with a bounded overlap and revokes; rotated-out and revoked
  credentials answer like unknown ones and both quotas hold.
The P15-T024 drill found one product defect: ApiGateway refused every second origin on public map data (fixed in
`fa19d80`, CP-077). P13-T025 passed later the same day (above); P15-T002 is the separate supply-chain session.
`production_ready=false`.

## Nine-resilience second evidence run — 27 November 2026

Four more original procedures passed, so all nine batch targets are closed (ledger 476 passed, 31 remaining):
- XC-T002 (metadata withdrawal with delayed replay across replicas), P15-T021 (per-hop policy and partition/delay
  drill) and P15-T012 (restore with the recovery fence and journal reconciliation) on the owned two-edge stack;
- P10-T043 (G2 invalidates incompatible controls) in the native two-graph fixture.

The drills found and fixed four product defects:
- journal replays re-journaled;
- a silent routing partition never opened the breaker, fixed with a hop reserve;
- the recovery reconciler started after a blocking loop;
- degraded capabilities were reported as `PROFILE_NOT_VALIDATED`.

`scripts/testing/bind_receipt_inputs.py` now rebinds receipts that pin inputs at several revisions; with the archive drive mounted, all 137 passed receipts pass the audit.
[Decisions](execution/maps-priority/nine-resilience/DECISIONS.md#second-evidence-run--27-november-2026).
P15-T031 and XC-T020 stay open (RPO/RTO, the user said "Not now"). `production_ready=false`.

## Nine-resilience owned-stack acceptance — 26 November 2026

Five original procedures passed on the owned two-edge Caddy/Java IdentityService/Java ApiGateway `338ab26`/Go edge/
PostGIS/routing composition: P14-T019, P09-T029, P08-T041, P15-T015 and P12-T030 (ledger 472 passed, 35 remaining).
The runs found and fixed four product defects (edge readiness of unconfigured dependencies, duplicate X-Request-ID on
proxied routes, gateway 500 on a lost edge, a spent actor admission reported as 503). XC-T002, P15-T021, P10-T043 and
P15-T012 remain unfinished with exact next steps in
[the batch handoff](execution/maps-priority/nine-resilience/HANDOFF.md). `production_ready=false`.

## Java-combined code and in-process tests — 24 November 2026

Nine engineering targets received reviewed code and/or new red→green in-process
regressions: P05-T028, P15-T005, P05-T022, XC-T013, P15-T007, P10-T023,
XC-T002, P15-T024 and P12-T030. The Go edge now applies header-only declared
body admission across metadata, relations, grants/jobs, saved routes and road
routes before Java identity. Added tests cover actor authority isolation,
forwarded-host/origin trust, public upstream hygiene, metadata representation
non-disclosure, current inspection reads, independent public transport and
fail-closed Java readiness.

Scoped race tests, vet, `make contracts-test` (16/16), `make contracts-check`
and `make doctor` passed with the pinned toolchain. First environment failures
and all fault-injection evidence are retained. No original procedure closed:
counts remain **462/507 scoped**, **123/168 delivery**, and **45 open**;
`production_ready` remains false.
[Engineering handoff](execution/maps-priority/20261124T085933Z-code-and-tests/HANDOFF.md) ·
[Review PR #28](https://github.com/parthu-reddy/MapsService/pull/28).
Final head and CI are reported in the PR delivery conversation.

The PR 28 review made each edge body limit a single constant, shared with
the decoder that enforces it. It also added in-process composition tests over
the real edge handlers:

- 30 body routes, refused before identity with 0 bytes read;
- the 30-route P15-T005 private-read matrix, which gives that target distinct
  coverage;
- an AST check that every mounted route is classified.

Six mutations were observed red. An owned E2E through proxy → ApiGateway →
edge → Java passed 34/34. It found a pre-existing ApiGateway defect outside
this PR: a chunked body that crosses the limit mid-stream reaches the edge as
a terminated prefix.
[Review](execution/maps-priority/pr-28-review/DECISIONS.md).

## Request-size policy engineering — 24 November 2026

The Java-backed Go edge now refuses a declared area-editor or saved-area body
above the limit before resolving current identity, without reading the body.
Streamed and gzip-expanded overflow is refused by the domain handlers after
one decision, inside their concurrency permits and before parsing. The PR 27
review replaced a submitted admission that buffered up to 10 MB from anonymous
clients before identity. Affected race suites, vet, `make contracts-test`
(16/16) and `make contracts-check` passed.
[Review](execution/maps-priority/pr-27-review/DECISIONS.md).

P05-T028 remains open: no original procedure closed. Totals remain **462/507
scoped**, **123/168 delivery**, and **45 open**.
[Engineering handoff](execution/maps-priority/20261124-request-policy-engineering/HANDOFF.md).

## PR 25 backend review — 18 November 2026

Merge held pending current composed verification. A deterministic PostgreSQL
conflict reproduced the relay returning Retry-After 60 when its actual reset
was 37 seconds; the transaction/snapshot fix passes the same race regression.
Identity transport readiness now requires the exact application peer response,
not only a TLS handshake. Outage assertions now check the owning boundary,
and forwarded-origin probes no longer accept transport/admission failures.

Affected Go race tests, all-package compilation and contract consistency passed
locally. The native SQL check used disposable PostgreSQL 17.5, not the original
PostGIS image. The original macOS-owned Java/Go browser fixture is unavailable
in this imported checkout; patched full-stack acceptance remains unverified.
The counts below are retained submitting-branch results, not new acceptance
credit for the repaired source. [Review and remaining gate](execution/maps-priority/pr-25-review/DECISIONS.md).

## Nine P05 credential, CORS and rate-limit and P03 recovery procedures — 17 November 2026

Batch maps-p05-p03-nine verified P05-T005, T006, T007, T008, T009, T013, T027
and P03-T008, T010 on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS
composition. Forged issuer, audience, time, key and algorithm credentials now
reach the Java verifier, which logs the refusing check without token text.
No token-supplied key URL is fetched, and signing-key overlap and revocation
follow the documented restart rule. Fixes: Java refusal-stage diagnostics
(IdentityService d964ac8), one CORS origin and route-specific public preflights
(ApiGateway 99344d3), an accurate relay Retry-After, and Java-mode edge readiness.

The ledger records **462/507 scoped**, **123/168 delivery**, and **45 open**.
[Verification](execution/maps-priority/p05-p03-nine/VERIFICATION.json) · [Acceptance check](execution/maps-priority/p05-p03-nine/finish.json) · [First failures](execution/maps-priority/p05-p03-nine/first-failure.json)

## Nine P05 and P08 authorization and area procedures — 17 November 2026

PR #24 reverified P05-T023, T024, T029, T030, T031 and P08-T026, T032,
T033, T036 on the owned Java/Go and PostgreSQL composition. Saved-area writes
that return a private document now require read and edit access before
committing. The review also verified response/revoke ordering, idle-expiry
refusal and draft cleanup across account changes.

The ledger records **453/507 scoped**, **114/168 delivery**, and **54 open**.
P13-T025 retains its release cutover and rollback prerequisites.
[Review](execution/maps-priority/pr-24-review/DECISIONS.md) · [Acceptance check](execution/maps-priority/pr-24-review/finish.json)

## Eight P05 and cross-service authorization procedures — 17 November 2026

The PR #22 review verified P05-T002, T004, T011, T018, T019, T020, T026 and
XC-T021. The Go session endpoint now reports current MFA strength. A worker
or browser job action receives the same non-disclosing result for an inactive
Maps initiator and an unknown job. Nine earlier P05 procedures passed again
on the same owned Java/Go stack.

The ledger records **444/507 scoped**, **105/168 delivery**, and **63 open**.
P13-T025 retains its release cutover and rollback prerequisites.
[Review](execution/maps-priority/pr-22-review/DECISIONS.md) · [Acceptance check](execution/maps-priority/pr-22-review/finish.json)

## Nine original P05 authorization procedures — 17 November 2026

P05-T001, T003, T010, T012, T014, T015, T017, T021 and T025 passed on one
owned Java/Go Chromium composition. The same stack verified an approved MFA
publisher, its OTP-only refusal, and an independent scoped worker that
completed a job and refused work after a grant revoke or Java logout.
The ledger records **436/507 scoped**, **97/168 delivery** and **71 open**.
[Acceptance finish](execution/maps-priority/p05-completion/finish.json)

## P10-T025 publication withdrawal and grant revocation — 17 November 2026

Both original variants passed in a single owned Java/Go Chromium run. The
existing private replay matrix passed again. An approved OTP-plus-password
publisher published and withdrew road metadata through the Gateway and Go
edge. Fresh anonymous and recipient reads of the same staged path omitted the
withdrawn record. The ledger records **427/507 scoped**, **88/168 delivery**
and **80 open**. Publication is opt-in in the tested synthetic profile.
[Verification and cross-repository PRs](execution/maps-priority/p10-t025/WITHDRAWAL.md)

## P10-T025 metadata revocation — 17 November 2026

The grant-revocation variant of P10-T025 passed on the owned Java/Go stack
with real ordinary-OTP sessions. A recipient warmed 17 representations of a
shared area, saved route and road note, including the sealed route cursor,
graph-pinned saved-route roads, the staged route token and an export
artefact. After each owner revoke the stored epoch rose by one. Identical
replays then returned 404, or omitted the record where the parent remained
readable, with no 304 and no canary. No product defect was found. The
publication-withdrawal variant needs the Java publisher MFA contract and
Gateway publish/withdraw routes, so P10-T025 stays open. The ledger remains
**426/507 scoped**, **87/168 delivery** and **81 open**.
[Decisions](execution/maps-priority/p10-t025/DECISIONS.md)

## PR #19 P05 authorization review — 16 November 2026

Nine scoped P05 journeys exercise the Java/Go stack. The shared precondition
still needs a Java-authenticated MFA publisher and a scoped machine executor
in that composition. The independent Keycloak run retains its Maps permission
coverage. The ledger remains **426/507 scoped**, **87/168 delivery** and **81 open**.
The Go edge now distinguishes Java timeouts in correlated diagnostics, and the
browser suite checks decoded public tiles and exact fail-closed outage responses.
XC-T021 remains open with P05-T018/T019/T020.
[Review](execution/maps-priority/pr-19-review/DECISIONS.md)

## Seven-procedure delivery after PR #17 — 15 November 2026

Verified six original procedures with the evidence saved in the owning
validation files. P05-T016 passed exact authorization-filtered list and search
pagination. P11-T011 passed the area, saved route and road metadata actor matrix.
P15-T016 passed real Identity outage and recovery. XC-T001 passed warmed
two-replica revocation, browser overlay and popup clearing, and retained public
rendering. The ledger is **426/507 scoped**, **87/168 delivery** and **81 open**.

P13-T012 passed native G1/G2 route, match and drain checks with the live
protected metadata grant and epoch verified during the same switch. XC-T022 passed the adversarial product representations and native routing observation. XC-T021 still needs a current-authority delegated worker in the
composed stack. [Batch checkpoint](execution/maps-priority/batch-seven/CHECKPOINT.json)

## PR #17 backend and acceptance review — 14 November 2026

`P15-T004` passed on an owned Chromium, Go and current Java stack, including
real hostile-origin browser enforcement, captured cookie replay and an
independent persisted-write count. Export job writes now commit with redacted
durable audit events, and machine credential expiry rolls back the export and
its audit. Seven batch originals remain open. The current ledger records
**420/507 scoped**, **81/168 delivery**, and **87 open**. Production readiness
remains false. [Procedure review](execution/maps-priority/pr-17-review/DECISIONS.md)

## PR #16 backend and acceptance review — 14 November 2026

`P06-T020` passed through a real owned Chromium, Go, and Java-backed fixture.
Equivalent filtered tile requests shared decoded features and canonical
keys. The different filter stayed distinct, and the independent renderer
showed the correct private overlay for each actor. Fixed export job
authorization and failure handling, and supplied the Gateway routes for
the job list and filtered tile paths for Java review. Eight batch targets
remain open. Current totals are **419/507 scoped**, **80/168 delivery** and
**88 open**. [Per-procedure review](execution/maps-priority/pr-16-review/DECISIONS.md)

## Cross-repository integration workflow — 14 November 2026

Agents can implement and test Java-side changes needed by Maps procedures on
`codex/maps-production-integration` in the four named repositories. Each
change goes through the Java agent's PR review with a detailed commit body
and a per-commit explanation in the PR conversation. Use exact branch builds
for combined testing. [Branch workflow](docs/implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md)

## PR #14 backend and acceptance review — 14 November 2026

Verified **P13-T015** in the owned native release registry and Chromium.
The allowed source pair served, the over-limit candidate was refused with the
same last-good tile/search/POI responses, and the workspace handled moved and
deleted selections with separate source dates. Fixed stale export-job status
after grant changes. Eight original targets remain open. Current totals are
**418/507 scoped** and **79/168 delivery**, with **89 open**. Production
readiness remains open. [Review and remaining assertions](execution/maps-priority/pr-14-review/DECISIONS.md)

## PR #13 backend and acceptance review — 14 November 2026

Corrected filtered tile CORS and cache validators, split private search across the
existing spatial and routing capability roles, restored current road-parent checks,
and handled empty streaming requests for person export jobs. Public map and search
now have separately pinned source dates. The nine submitted original procedures
remain open after reviewing their evidence. Current totals are **417/507 scoped**
and **78/168 delivery**, with **90 open**. Production readiness remains open.
[Review and remaining assertions](execution/maps-priority/pr-13-review/DECISIONS.md)

## PR #12 backend and acceptance review — 13 November 2026

Fixed ambiguous saved-area mutation headers and a browser overlay race that
could show a superseded private revision while a fresh access check was pending.
Native revision and relations suites and affected Chromium checks passed.
The full original **P07-T034** passed in the owned Java-backed synthetic scope.
The other eight submitted originals remain open. Current totals are
**417/507 scoped and 78/168 delivery**, with **90** open. Production readiness
and Issue #6 remain open. [Per-procedure review](execution/maps-priority/pr-12-review/DECISIONS.md) ·
[Canonical receipt](evidence/P07/scenarios/P07-T034/manifest.json)

## PR #11 backend and acceptance review — 13 November 2026

Removed false-positive identity and release readiness checks, bounded secret
file opening and added safe dependency failure/recovery logs. Isolated native
PostGIS and Valkey outage checks passed. The nine submitted procedures remain
open after review of the original criteria and runner. Current totals are
**416/507 scoped and 77/168 delivery**, with **91** open. Production gates remain
open. [Review and remaining assertions](execution/maps-priority/pr-11-review/DECISIONS.md)

## PR #10 backend and acceptance review — 13 November 2026

The Go edge now refuses foreign, null and duplicate Origin headers on private
routes before resolving identity. Routing worker contention keeps its own safe
telemetry classification. The original **P06-T013** procedure passed on the
isolated, pinned synthetic release through the real Java Gateway, IdentityService
and Go overlay, with two actors and independent MapLibre rendering.
[Acceptance receipt](evidence/P06/scenarios/P06-T013/manifest.json).

Current totals are **416/507 scoped and 77/168 delivery**, with **91** open.
Eight other submitted procedures remain open. The 28-procedure Maps projection
tracks its prior scope. Issue #6 remains open and production readiness is false.
[Per-procedure review](execution/maps-priority/pr-10-review/DECISIONS.md).

## P12-T002 selection persistence acceptance — 13 November 2026

Pinned Chromium verified that selection persists across Streets, Dark, active
Terrain, and reload transitions for all five selection types: native PIN,
source-backed POI, custom area, road metadata, and saved route (P12-T002).
Listeners, sources, and layers remain bounded and WebGL contexts do not leak.
The acceptance receipt records one new pass at [evidence/P12/P12-T002/manifest.json](evidence/P12/P12-T002/manifest.json)
and [evidence/P12/P12-T002/selection-style-roundtrip.json](evidence/P12/P12-T002/selection-style-roundtrip.json).
Current totals are **415/507 scoped and 76/168 delivery**, with 92 delivery
procedures open, including 28 Maps originals. Issue #6 and production readiness
remain open.

## P12-T003 and P12-T004 acceptance — 12 November 2026

Pinned Chromium verified that layer state and public filters survive complete
workflows including edit mode enter and return (P12-T003), and verified safe map
view links contain approved view state only across anonymous and other editor
destinations with destination re-authorization (P12-T004). Acceptance receipts
record two new passes at [evidence/P12/P12-T003/manifest.json](evidence/P12/P12-T003/manifest.json)
and [evidence/P12/P12-T004/manifest.json](evidence/P12/P12-T004/manifest.json).
Current totals are **414/507 scoped and 75/168 delivery**, with 93 delivery
procedures open, including 29 Maps originals. Issue #6 and production readiness
remain open.

## P06-T018 filter acceptance — 12 November 2026

Pinned Chromium verified public tile IDs against the authored archive oracle,
state selection by stable ID, real PIN responses and UI selections, and the
private overlay difference between two local identity actors. The independent
MapLibre client confirmed the owner and ungranted results. The
[acceptance receipt](evidence/P06/scenarios/P06-T018/manifest.json) records one
new pass. Current totals are **412/507 scoped and 73/168 delivery**, with 95
delivery procedures open, including 31 Maps originals. Production readiness
remains pending.

## PR #5 integration handoff — 12 November 2026

The owner authorised integrating the reviewed changes while the original
acceptance remains unfinished. The active ledger records 411/507 scoped and
72/168 delivery passes, with 96 delivery procedures open and zero credit
from PR #5. The [remaining-work plan](docs/development/REMAINING-168-PLAN.md#pr-5-integration-handoff--12-november-2026)
records the 22 active batch items, XC-T020 and the other open follow-ups.
Issue #6 and production readiness remain open.

## PR #5 follow-up review — 12 November 2026

The follow-up promoted 19 rows without complete original evidence. The audit
restored 411/507 scoped and 72/168 delivery passes, with 96 remaining and zero
new acceptance credits. The 22 targets in the current batch and the separate
XC-T020 recovery follow-up remain open. The saved-road reload now uses the
same cancellation and authority checks as manual loading. Production readiness
remains false. [Findings and verification](execution/maps-priority/pr-5-followup/DECISIONS.md).

## Maps PR #5 procedure review — 11 November 2026

PR #5 adds zero original acceptance credits. The 22 proposed new procedures
remain open under the original criteria in `execution/CURRENT-BATCH.json`.
The latest accepted count is 411/507 scoped, 72/168 delivery and 96 remaining,
including 32 Maps originals. P06-T027/T028/T029 and P11-T007 re-passed on
the rebuilt edge and spatial services with pinned Chromium and real local
Java sign-in. The fixture was cleaned. Production readiness remains false.
[Review, missing assertions and next work](execution/maps-priority/pr-5-review/DECISIONS.md).

## Maps PRs #3 and #4 product revalidation — 11 November 2026

P06-T027, P06-T028, P06-T029 and P11-T007 passed again on the shared Maps
product build with real local Java sign-in and pinned Chromium. Both cells
passed with owned fixture cleanup. Original acceptance credit added is zero.
The existing scoped and delivery counts stay at 411/507 and 72/168. Production
readiness remains false. [Current evidence](execution/maps-priority/pr-3-4-revalidation-20261111T134134.995653Z/DECISIONS.md).
## Workflow and acceptance review — 11 November 2026

This branch exercises public feature ID and filter validation, saved-view
serialization and public-link rejection cases. The tile restore continues to
use the pinned MapLibre idle event, which already waits for active sources.
Road reference persistence still requires a product caller and a rehydration
journey. Original acceptance credit added by this branch is **zero**.

The [13-procedure candidate batch](execution/maps-priority/20261111T062000.000000Z/WORKFLOW-BATCH.json)
records the original criteria and open work against the latest main ledger.
P06-T018 needs the pinned MVT and rendered-feature oracle with two private
actors. P12-T002/T003/T004 need the complete rendered selection, filter, reload,
and sharing journeys. XC-T022 and P15-T008 need hostile input and actual output
capture across the original representations and telemetry sinks. P15-T012,
P15-T020 and P15-T031 need the restore/authority and configured proxy/TLS
exercises. P13-T011 and P14-T018/T021/T023 need measured runs, serving
invariants, or exact-input proof rejection through the owning runners.

## Maps PR #2 revalidation — 11 November 2026

P11-T007 and P06-T027 through P06-T029 passed on the final Maps product build
with real local Java sign-in and pinned Chromium. The P11-T007 product
predicate regression failed the named assertion before the restored build
passed. Revalidation adds zero procedure credits. See the [review evidence
and decision](execution/maps-priority/pr-2-revalidation-20261111T082722.482541Z/DECISIONS.md).

## P11-T007 boundary ambiguity delivered — 11 November 2026

Closed **P11-T007** in its original owned synthetic local scope through real
Java-backed owner, granted-viewer and anonymous sessions. Coordinate search,
reverse lookup and actual MapLibre clicks retain every permitted postal/custom
match without presenting a unique verified address. The named shared-boundary
assertion failed when one match was deliberately removed; byte-exact restoration
then passed with clean owned-fixture/session cleanup. **+1 original: 411/507
scoped, 72/168 delivery, 96 remaining including 32 Maps originals.**

Canonical proof: `evidence/P11/P11-T007/manifest.json`. Recovery, all first
failures and exact source/input/artifact hashes are retained under
`execution/maps-priority/20261107T122753.264618Z`; its batch finish validator
passes with `batch_complete=true`. Focused Go identity, web and E2E typechecks
pass. No Java source/image changed, no stack down/up or database wipe occurred,
and no source/India/other-browser/physical-device/production gate is promoted.

All current and future dependency clones use
`/Users/parthureddy/Documents/MapsDependenciesClones.nosync`; never use the
non-`.nosync` clone path. Continue Maps originals first, next reviewing
P12-T002/T003/T004 against their exact original criteria.

## Maps originals delivered — 7 November 2026

Closed **P06-T027, P06-T028 and P06-T029** in their original pinned synthetic local
fixture scope, with real Java sessions, normal protected product paths, the
independent MapLibre consumer and named defect/red/restored checks. **+3originals:
410/507scoped,71/168delivery;33 Maps originals remain.** Original ledger and old
receipts are unchanged; new accounting is explicitly derived in
execution/maps-priority/20261107T001141.629174Z. The batch finish validator passes.

Maps procedures stay first. Integration backlog returns only for an exact
procedure dependency; Oracle/deployment/production CA stay last. The bounded
Maps-only Gateway cache-header prerequisite has full134/277Java suites; final
browser,17localAPI assertions,20existinglocalhost checks, six inventory units,
contracts16/check and doctor pass. Actual failed/timed-out fixtures and sessions
are retired. Unknown prior503 transport cause and generic automatic full-timeout
cleanup remain disclosed gaps, not fixes claimed. No whole-unit/production claim.

[Execution and next review](phased-plan/04_MapAndSpatialFeatures/OG10_PrivateOverlays/execution/ORIGINAL-OVERLAYS-2026-11-07.md).
All changes remain uncommitted in isolated clones; original Maps checkout is
read-only. No current-server action or deployment; no additional database wipe.

## Earlier procedure-resumption checkpoint — 7 November 2026

Maps procedures now take priority. Remaining integration and deployment work is
parked unless an exact original procedure needs it. Current delivery selection:
P06-T027/T028/T029, owned by OG10; see execution/maps-priority/LATEST.json and
execution/CURRENT-BATCH.json. No original acceptance pass is added yet.

The protected original checkout does contain the historical session ledger.
The integration clone alone lacks that ignored path. Its read-only SHA-256
c504f2d36784b8d4cf56c89a07166a2be25d78c4d89bcb41d0c3a8f7b385b583 is frozen in a
new execution baseline; historical bytes and their original path stay untouched.
Counts remain407/507 scoped,68/168 delivery and36 unfinished Maps procedures.
The older absent-ledger statement below describes the clone, not the original.

Observed prerequisite: Maps Gateway appended duplicate cache-control values,
which the overlay client refused. The bounded Maps-only final-header correction
has a named reintroduced-defect failure and restored pass; full Gateway134 and
Identity277 suites pass, including11 generated Identity cases and2 existing
opt-in skips. The actual localhost HTTP probe passes17assertions with owned
fixture cleanup. Current-server Food Delivery routes were not changed or run;
the unrelated-route unit contract and both Java suites pass. Browser originals
are running after explicit approval for synthetic authenticated preview traffic.
Oracle, production CA and stronger/machine authority stay deferred.

## Local Java/Maps application checkpoint — 7 November2026

The isolated review clone now composes synthetic public discovery/postal/terrain,
Java-backed private areas/resources/search/relations/person exports, native
saved routes/road metadata and all five bounded routing analyses. Current full
root Chromium proof:20261106T231752.076110Z (2pass). Native analyses:20261106T230600.331615Z
(20groups/90profiles/176TLS observations). Full Gateway133/Identity277 suites pass
with two existing Identity opt-in skips and all11 generated cases; affected Go,
web/E2E/model, contracts16/check/doctor and20localhost checks pass. Named reds and
first failures are retained. See docs/integration/java-identity-runtime/LOCAL-FEATURES.md
and OG17 execution/LOCAL-INTEGRATION-2026-11-07.md.

This is local synthetic engineering, not original acceptance or whole integration
completion. Privileged/machine/recovery authority, real-data admission, cold
provisioning and full source/device/load/recovery variants remain open. Oracle
and production CA stay last. The absent historical session ledger remains
absent; original procedure-count delta0. All fixes are uncommitted in isolated
review clones; no current-server change/deployment or additional database wipe.

## Consolidated Identity and gateway implementation plan — 4 November 2026

Rewrote the [complete execution plan](docs/integration/java-identity-gateway/00-IMPLEMENTATION-PLAN.md)
as revision 5 and incorporated the design corrections into the owning steps,
flows, verification cases and delivery exits. All 34 requirement IDs retain
their Requirement and Implementation folders. The separate active design-review
file has been removed; prior bytes remain in immutable evidence. The response
template, shared practices, source inventory and entry links follow the same plan.

Documentation validation passed for 34 IDs, 68 folders, 85 packet Markdown files,
1,071 local links, 77 current source identities, all 12 adopted latency rows and
35 Mermaid syntax checks. The plan's 75 checks and repository guard also passed.
[Consolidation evidence](evidence/integration/java-plan-consolidation/20261104T063405.523000Z/consolidation.json)
records scope, retained prior bytes and validation. Java and Maps application
implementation, combined integration and rated capacity remain pending their
owning work; original acceptance delta is zero and tracking inputs are unchanged.

## Identity and gateway second design review — 4 November 2026

Completed a fresh source-backed review and updated the detailed integration
packet to revision 4. [Integrated design obligations](docs/integration/java-identity-gateway/00-IMPLEMENTATION-PLAN.md)
now have explicit implementation and acceptance obligations: cookie-route
ownership, relay locking/current-check duplication, polling/idle behavior,
failed logout, canonical quotas, in-flight authority, queued job delegation/pool
composition, publisher MFA policy, resilience and complete performance budgets.
The existing 34 Requirement/Implementation pairs and original acceptance scope
remain intact. All 12 adopted latency rows and the nine capacity procedures are
mapped; actual integrated performance remains unrated.

Documentation checks passed for 34 IDs/68 folders, links/anchors, exact source
hashes and 35 Mermaid diagrams, along with the plan and repository guards.
[Review evidence](evidence/integration/java-design-rereview/20261104T060435.989942Z/review.json)
retains prior bytes and source observations. No Java or Maps application code,
service or original acceptance status changed; implementation fixes and actual
combined validation remain pending their owners. Original acceptance delta 0.

## Identity and gateway performance design — 4 November 2026

Expanded the paired GW-05
[performance requirement](docs/integration/java-identity-gateway/requirements/GW-05/Requirement/PERFORMANCE-AND-CAPACITY.md)
and [implementation plan](docs/integration/java-identity-gateway/requirements/GW-05/Implementation/PERFORMANCE-AND-CAPACITY.md).
The plan now distinguishes successful-request latency from failure deadlines
and models current-validation, polling and resource-probe demand. It includes
pool/queue limits, reactive work, JVM/Go/shared headroom and original duration
and changed-input acceptance. Actual capacity remains unrated pending measured
integrated evidence.

## Requirement and implementation folders — 4 November 2026

Created [34 individual requirement pairs](docs/integration/java-identity-gateway/requirements/README.md)
with 68 folders for detailed requirements and code-based implementation.
Each requirement includes a flow diagram, acceptance examples and explicit
failure behavior. Each implementation maps actual source/tests and supplied
practices to ordered steps, SOLID/design choices and compatibility controls.
This documentation delivery records no runtime or original acceptance pass.

## Revised Java integration plan — 4 November 2026

Rewrote the [complete integration design](docs/integration/java-identity-gateway/00-IMPLEMENTATION-PLAN.md)
and aligned the reuse amendment, current proposal, requirement register and
response template. Revision 2 incorporates inspected shared behavior and defines
J0 through M2 with owners, deliverables and observable exits. All 34 requirement
IDs and original work-package dependencies retain their scope. This
documentation revision changes no original acceptance count.

## Shared Java practices reviewed for Maps integration — 4 November 2026

Reviewed the user-supplied practices and CommonLibrary against implementation
source. Updated the [integration design](docs/integration/java-identity-gateway/11-EXISTING-PRACTICES-AND-COMMONLIBRARY.md)
and Java-agent response template with specific reuse decisions and constraints.
The 34 requirement IDs and original acceptance counts retain their prior scope.
Documentation and source review are recorded separately from runtime proof.

## Java identity and gateway documentation packet — 4 November 2026

Prepared a detailed [Java-agent handoff folder](docs/integration/java-identity-gateway/README.md)
with 34 capability requirements, exact source references, route inventory,
contract alternatives, ordinary/privileged/machine/recovery stages and a
per-requirement response template. Endpoint names and proposed designs remain
subject to the Java owner's assessment and contract agreement. This is a
documentation delivery with no original acceptance-count change.

## P15-T002 independent security review — 4 November 2026

Reviewed the exact seven local Maps images, project licences, support evidence
and current configured trust boundaries. Publisher metadata and two exact
official Caddy candidate scans are retained. Both platform candidates still
contain unresolved high and critical findings and remain ineligible. The
current launch gate retained 95 mandatory subject/advisory reasons and no
waiver. Actual complete immutable production AMD64 runtime proof and current
Java identity/gateway trust evidence remain open.

[Review](evidence/acceptance/supply-chain/20261104T021906.680631Z-p15-t002/review.json) and [remaining queue](evidence/acceptance/supply-chain/20261104T021906.680631Z-p15-t002/remaining-36-actions.json).
Original delta 0. Counts 407/507 scoped, 68/168 delivery complete and 36 Maps
originals remain. Production readiness remains false.

## Independent private Maps workflows and recovery verified — 4 November 2026

Private road, saved-area, route and metadata workflows now clear refused
representations immediately. Pending commands can be retried under freshly
verified authority for the same account or explicitly discarded locally.
Native PostGIS checks cover road geometry visibility and persisted metadata,
canonical committed saved-area export and private name discovery, metadata
recovery, and guarded public links after a private camera move. Paired boundary
lookup reports exact public postal candidates separately from protected custom
areas. A physical restore proved the independently retained lost area revoke
and the closed fallback with unavailable history.

An earlier 270-cell component matrix and a later 66-cell affected regression
passed across three browsers and both hosting paths. These represent separate
builds. Targeted native area, road, metadata, workflow, postal and physical
recovery reports are indexed in the [scoped checkpoint](evidence/acceptance/five-hour-maps/20261103T192905Z/result.json).
The [remaining queue](evidence/acceptance/five-hour-maps/20261103T192905Z/remaining-36-actions.json)
records the exact original gaps. Original acceptance delta 0, 407/507 scoped
passes, 68/168 delivery procedures complete, 36 Maps originals remain and
production_ready=false. Full Java-derived journeys and remaining recovery
variants stay open. Physical publication and routing-control withdrawal replay passed, including
independent missing-history fencing and two actual native route results. The
P15-T012 owned physical road binding checks also passed. The
[current dossier mapping](evidence/acceptance/five-hour-maps/20261103T192905Z/dossier-refresh.json)
records 100 unfinished originals across the wider acceptance ledger.

## Saved-route edit and creation recovery verified — 3 November 2026

Completed independent Maps route denial recovery.401/403/404mutations now hide
private identity/name/annotations/reference/map immediately, even for malformed
or oversized error bodies. Exact edit method/path/body/key/ETag stays hidden only
for its original account until fresh session/current route checks and explicit
retry. Revision drift does not silently discard a possibly committed command.
Offline actor changes/sign-out drop it and fence late replies. Successful creation
retry receipts open via a validated current read; unresolved edits protect their
target. Receipt identity and safe finite transport errors are checked.

**60/60 selected browser cells** pass (10contracts×3browsers×root/subpath), including
4 new route cases. The current native PostGIS saved-path workflow passes denied
rename, current check, same-key/body/ETag recovery, one persisted revision/name
change and unchanged path JSON.16 area race methods,10native schema/workflow
cases,71client models and build/E2E compiler/contracts/doctor pass. The owned
workflow fixture composes the existing Maps write handler under its fixed test
principal; no default product or Java endpoint is mounted. First read-only fixture
refusal, Node syntax refusal and hidden-input expectation correction are retained.
Current native/component images reviewed; successful owned fixtures cleaned.

[Proof and remaining assertions](evidence/acceptance/route-edit-recovery/20261103T155546.535696Z/HANDOFF.md). Originaldelta0;407/507scoped,
68/168delivery and36Mapsoriginals remain. P12-T002/XC-T022 still require actual
Java-derived product and every original selection/representation variant. Other
work is not inferred finished. Java-owned components, source decisions, active
releases and deferred P13 timing are unchanged; production_ready=false. No new
human action or whole-unit completion-only lessons file is due.

## Metadata direct failure and hidden-owner recovery verified — 3 November 2026

Completed another independent Maps repair after the saved-area recovery work.
Denied metadata reads/writes and invalid current projections now hide private
fields immediately. Exact draft/pending-command bytes reopen only after fresh
same-account session/current-resource checks; offline actor replacement discards
old fields/commands. Committed record identity/revision is checked before retry
state is removed. Safe diagnostics cover failures and superseded access checks.

**36/36 selected browser cells** pass (6 contracts ×3 browsers ×root/subpath),
including2 new metadata cases and distinct saved-area controls. The existing
native PostGIS/metadata recovery case passes through the actual nested studio:
parent saved-area access is checked after each deliberate refusal, then metadata
access and the same-key/body PUT recover revision2.16 area race methods,8 native
DB/save cases,70 client models and current build/E2E compiler/contracts/doctor
pass. Fixed-principal native and mock component scopes are explicit; no Java
login claim. First failures and corrected missing-parent test steps are retained.
Successful owned fixtures/exports are cleaned and native result image reviewed.

[Proof and remaining assertions](evidence/acceptance/metadata-direct-recovery/20261103T153059.730235Z/HANDOFF.md). Originaldelta0;407/507scoped,
68/168delivery and36Mapsoriginals remain. P12-T002/XC-T022 still require actual
Java-derived product and every original representation/selection variant.
Original procedures, Java-owned components, source decisions, active releases
and deferred P13 timing are unchanged; production_ready=false. Other remaining
work is not inferred finished; no new human action or whole-unit lessons file.

## Saved-area direct failure and recovery verified — 3 November 2026

Fixed a reproduced Maps bug where a denied direct read removed the record but
left its loaded private draft visible. Direct read failures now clear draft,
selection and map geometry together. Wrong-resource responses are refused.
Denied uncertain saves keep only a hidden exact command for the original account;
a fresh session/current resource check precedes explicit same-command retry.
Account changes/sign-out discard the command, including offline gaps.

**48/48 selected browser cells** pass (8 contracts ×3 browsers ×root/subpath),
including4 new direct-failure/recovery contracts. The existing injected401native
PostGIS/browser recovery passes with exact draft/key and no-storage assertions;
16 area race methods,8 native DB/save cases,70 client models and current build/
E2E compilation/contracts/doctor pass. The native fixture supplies only its
existing fixed test principal; this is not Java login. First failures and explicit
safe-check recovery remain separate. Successful owned fixtures/exports are cleaned.

[Proof and remaining assertions](evidence/acceptance/saved-area-recovery/20261103T151609.687409Z/HANDOFF.md). Originaldelta0;407/507scoped,
68/168delivery and36Maps originals remain. P12-T002/XC-T022 still need the actual
Java-derived product boundary and every original feature/representation variant.
Other work is not inferred finished. Original procedures, Java-owned components,
source decisions, uploads, active releases and deferred P13 timing are unchanged;
production_ready=false. No whole-unit lessons file or new human action is due.

## Private-area refresh repair verified — 3 November 2026

Fixed an independently reproducible Maps bug: access checks could finish while
an overlay refresh was still pending. Refresh work now belongs to each account/
map lifecycle, coalesces the latest viewport, waits under the existing session
deadline and cancels retired requests. Unavailable access clears private sources
and fails validation; late replies cannot restore old account state. Selected
permitted revisions reconstruct once through style replacement.

**126/126 final browser cells** pass (21 contracts ×3 pinned browsers ×2 paths),
including4 new overlay fault contracts with actual source/pixel oracles and
explicit mock API transport. **70 client models**, current build/E2E compilation,
contracts-test/check and doctor pass. Unchanged native68-test evidence is reused
by full current input closure. A reproduced product failure, invalid input-drift
run and pre-final screenshot timing gap remain separately retained; the final
exact pixel image and overview were visually reviewed. Final owned servers and
successful exports are cleaned.

[Proof and remaining assertions](evidence/acceptance/overlay-refresh/20261103T150047.313889Z/HANDOFF.md). No original procedure closed:
407/507scoped,68/168delivery and36Maps originals remain. P06-T027/T028/T029 still
need actual Java-derived product mounting and the complete original combined
actor/public-filter/postal/native-edit variants. Other remaining work is not
inferred finished. Java-owned components, source decisions, active releases and
deferred P13 timing are unchanged; production_ready=false.

## Route-save and heavy-operation protection verified — 3 November 2026

Completed two independent Maps implementation targets. SaveSelection now hides
uncertain saves during access loss, retries their exact command/key only for the
same account, clears old private fields/commands on switch or sign-out and fences
late acknowledgements. The opt-in Maps admission adapter reuses trusted
access.Identity and existing Controls for seven operation budgets, canonical
aliases, bounded authority resolution and safe failures. It remains unmounted
until the actual Java principal contract returns; test budgets are not a rating.

**102/102 browser cells** pass (17 contracts ×3 pinned browsers ×root/subpath),
including14 real MapLibre projection contracts and3 rendered save-form contracts
with explicit mock transport. **68 distinct Go race tests**, **67 client model
checks**, current web build/E2E typecheck, contracts-test/check and doctor pass.
First failures and selective retries are preserved. Final owned browser servers
and successful disposable exports are cleaned.

[Proof and remaining assertions](evidence/acceptance/save-admission/20261103T135708.239102Z/HANDOFF.md). No original procedure closed:
407/507 scoped passes,68/168 delivery complete and36 Maps originals remain.
P09-T029/P14-T019 still need adopted actual ingress/client policy and Java-derived
native quota/privacy acceptance; P12-T002 still needs every complete integrated
selection/style/reload variant. Java-owned components, source decisions, active
releases, production and deferred P13 timing remain unchanged. Independent Maps
work elsewhere is not inferred complete.

## Boundary lookup and real-map verification completed — 3 November 2026

Completed both requested independent Maps items. Product Workspace and tests
share the new BoundarySearch composition: coordinate search, reverse lookup and
real map clicks reach the existing permission-aware at-point API. All permitted
matches remain separate with bounded pagination and explicit ambiguity. Details
require a current-resource read; summary privacy is unchanged. Repeated points,
cancelled/late responses, actor changes, malformed IDs and unsafe cache policy
have explicit handling.

The final real MapLibre reference-canvas matrix passes **84/84**:14contracts ×
3pinneddesktopbrowsers ×root/subpath. Source-feature and PNG pixel assertions
verify area/route/road style reconstruction and revoked-overlay removal; metadata
cleanup also runs with the actual renderer. **67 distinct model checks**, current
build/E2Etypecheck, affected Go race checks, contracts and doctor pass. Retained
native point/ACL semantics and current logging regression remain separate from
the mocked browser API transport. Exact-current inputs/artifacts, reviewed PNGs,
first failures and successful owned cleanup are in the
[completed handoff](evidence/acceptance/boundary-map-workflows/20261103T123840.865864Z/HANDOFF.md).

No work remains in these two independent Maps targets. Full original procedures
P11-T007/P12-T002/XC-T022 still need actual Java-derived/native-browser product
composition and every remaining original variant. Originaldelta0;407/507scoped,
68/168delivery and36Mapsremaining. Java/source/operator/production gates and
whole-unit completion remain separate; P13timing is untouched.

## Private projection cleanup implemented — 3 November 2026

Fixed independent Maps lifecycle gaps in metadata inspection/editor, saved
routes, saved areas and road sections. Every projection now participates in
existing session cleanup and current-resource checks. Late responses are fenced;
hidden metadata drafts reopen only after same-account, schema-checked access.
Account changes/sign-out discard their previous private fields/mutation target.
Map-source cleanup is synchronous; actual rendered map pixels remain an
integration assertion because this component fixture uses null map arguments.

Eight mocked-transport component contracts pass **48/48** across pinned desktop
Chromium/Firefox/WebKit at root and subpath. **65 distinct model checks** pass
(67 invocations; two imported recorder methods were selected twice and are
reconciled honestly). Current web build/E2E typecheck, contracts-test/check,
doctor and repository guard pass. First launch/fixture failures and selective
retries remain retained. Successful owned static exports/servers are cleaned.

[Results and next work](evidence/acceptance/maps-preintegration/20261103T120349.931197Z/HANDOFF.md).
P12-T002/P12-T004/XC-T022 remain unfinished for actual identity-derived authority,
normal protected product mounting and every complete original representation/
workflow assertion. Acceptance finish returns unfinished, delta0; counts remain
407/507 scoped,68/168 delivery and36 Maps remaining. No whole-unit completion,
new Java/source/production admission or completed-delivery claim. Continue the
independent preintegration queue; other Maps implementation is not inferred done.

## Maps completion before identity/gateway integration — 3 November 2026

Recorded the user's requested execution arrangement: finish independent Maps
implementation and verification while the user completes identity/gateway, then
perform actual integration and combined acceptance after their readiness message.
The [completion plan](docs/implementation-plan/19-MAPS-PREINTEGRATION-COMPLETION.md)
separates Maps implementation, original acceptance, integration and external
operator requirements. CP-006/018/037 apply; reuse existing overlay receipts and
keep P13-T011 timing in the final issue sweep. This is a plan decision, not a
runtime verification or original pass. Counts remain 407/507 scoped,
68/168 delivery and 36 Maps procedures unfinished; production readiness is false.

## P09-T030 completed — 3 November 2026

Original **P09-T030 passes in its bounded actual dated-source corpus scope**.
240 distinct cases:216short+8long+8dense+8unreachable,60perprofile,all6strata.
Zero reviewed source-legality/path-coverage failures. Retained original geometry,
access/direction, dimensional/conditional/barrier/turn-restriction guards and
source-complete negative components support the judgments. No current-world-law,
optimal-route or whole-India coverage certificate is asserted.

The dated Geofabrik publisher checksum/header and retained OSM/Geofabrik terms
support a new **local corpus-only source admission**. The broad original source
manifest and all serving/production gates remain unchanged. All prior engineering
reports and their narrower flags/failures remain immutable; this later review
composes exact unchanged observations, rather than relabelling their old status.

A real Go application admission queue exercise against the existing native graph
passes24requests:oneactive,up to7pending,zero failures,complete drain. The existing
pool protocol test now checks waiting cancellation and recovery under race checking.
This measures application admission, not internal Valhalla stages. Historical route
engine queue depths remain unknown. Native memory peak456900608bytes is below the
unchanged512MiB cap; every case/run is within the existing local10s/180s QA limits.
All latency/error populations are retained, including dense initial804.754ms and
four initial engine154distance-guard failures excluded from the accepted240.
Staging SLOs and national/rated capacity are not certified by native observations.

Canonical evidence: `evidence/P09/P09-T030/manifest.json` and
`evidence/P09/P09-T030/india-corpus-and-histograms.json`.
Owning run: `evidence/P09/routing-acceptance/20261103T111836.249238Z/CURRENT-RUN.json`.
Original accounting:407/507scoped,68/168delivery,36Mapsremain;delta+1.
Whole OG14 and broader production dependencies remain unfinished; no completion-only
unit lessons are due. P13 timing stays deferred; Java identity/gateway is untouched.

## P07-T030 postal sample acceptance completed — 3 November2026

Closed one original procedure: **406/507 scoped,67/168delivery,37Maps remain**.
Actual graphbuilder/CLI and postalHTTP results pass for10targets acrossmetro,
rural,mountain,coast/islands using59unchanged sourcefeatures,74independentpair
checks and a pinned boundary/adjacencyreleasepair. Directory-only/incomplete/
wrong-release/sourcebinding/immutable-retry checks pass. Original8syntheticgroups
and affectedrace/vet pass; firstnewsourcewrapper failure and selective retry stay
separate. [Canonical proof](evidence/P07/scenarios/P07-T030/manifest.json).

The requestedarchivecomparison finds all19312PINattributes and geometries equal
under explicit coordinateordering normalization;509129is the one reordered
geometry. RawGeoJSON/JSONLbytes differ. Existing data/quarantine/decisions stay
unchanged. [Comparison](evidence/P07/india-postal-acceptance/20261103T105226.014165Z/archive-comparison-summary.json).
Whole-unit/production rollout stays open; no active release or Java change.

## Postal baseline accepted and follow-up closed — 3 November 2026

Reviewed the supplied research document andramSeraphDatagovrelease reference.
Recorded the user's decision to treat the existing postal source as valid and
close further source-validity follow-up. Continue remaining postal product/release
validation with the existing data; no new download or topology changes.
[Decision](phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/postal-source-validity-decision-2026-11-03.json); [review](evidence/acceptance/postal-user-decision/20261103T104010.663346Z/review.json). Do not reopen or repeat this
closed input issue in subsequent user-facing updates. Original test history is
preserved; user-assumption closure is not relabelled as a new test pass.

## Bounded postal provenance review finished — 3 November2026

Followed Bharatlas's named publisher inside the user's10minceiling; no dataset
redownload. Product provenance is corroborated, but exact officialfile/version/
terms linkage remains absent. Bharatlas'sGODLlabel and publisherreleaseCC0/
postalgroupCC0-CC-BYlabels are recorded separately. OriginalP07-T030cannot
close its admittedofficialsourceprecondition or admittedreleaseacceptance from
these records. Research stopped with the exact evidence needed; no further
unchanged searches. [Findings and handoff](evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/HANDOFF.md).
Originaldelta0:405/507scoped,66/168delivery,38Mapsremain.

## Postal mirror metadata review — 3 November2026

Reviewed the user's Bharatlas/Kaggle references without another dataset download.
Bharatlas corroborates19,312features/data.gov.in/GODL-India, but identifies a
community publisher and declares a GeoJSON166bytes smaller than retained Kaggle
version1. Exact upstream file/terms/version applicability remains unverified;
provided origin/bytes/metadata and completed quality/route checks remain reusable.
Only these supplied-page inspections are resumed; broader research stays scoped
to actual authorisation. [Review](evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json). Original acceptance delta0;
405/507scoped,66/168delivery,38Maps remain.

## Agent-owned postal/routing source engineering — 3 November 2026

Completed an inactive postal-quality candidate:19,306 unchanged feature ranges,
six whole-PIN quarantines; source/index/active release unchanged. Added24passing
source-consistency route checks:8long/8dense/8unreachable across four profiles,
reusing216short checks. Independent complete-way review found five closed road
components; unreachable tests require source-aligned local routes at both ends.
Seventeen affected Python methods and five Go race methods/vet pass. First
failures and selective fixes remain retained. No duplicate download, admission,
identity/gateway change or P13 timing retry.

Originals P07-T030/P09-T030 remain unfinished for actual admitted source/release,
full independent current legality/coverage and engine-queue/resource criteria.
Official research remains paused. **Acceptance delta0:405/507scoped,
66/168delivery,38Maps originals remain.** [Current source handoff](evidence/acceptance/source-agent-work/20261103T090439.174268Z/HANDOFF.md)
contains the exact completed work and remaining assertions. Do not repeat these
source runs or ask for already supplied data/examples.

## Unresolved timing issue deferred; remaining Maps queue — 3 November 2026

User directed recording unresolved issues and returning to them after remaining
procedure work. P13-T011 is deferred asMAPS-VAL-001; no more timingexperiments
or unchanged retries. Its original remains open.
[Deferred issue and remaining queue](evidence/acceptance/maps-pending-queue/20261103T084924.498885Z/HANDOFF.md).
Nooriginalclosure:405/507scoped,66/168delivery,38Mapsremain.

## P13 timing investigation checkpoint — 3 November 2026

No original closed:405/507scoped,66/168delivery,38Mapsremain. Controlled
responder reproduces late generator offers without Maps. Closing unused apps
improved memory and passed one control, but full native readiness still failed.
Polling improved normal pacing and passed9existingchecks, then failed original
baseline194.490s on2362.772mslateoffer; a PGobserveralso paused1.294s. Cause
remainsunresolved. Experimental polling is reverted byte-for-byte because it
didnotresolveacceptance and increasedmeasurementCPU. User rejected prolonged
unknown-cause diagnosis; no more unchanged retries.
[Checkpoint](evidence/acceptance/p13-timing-diagnosis/20261103T072921.385101Z/HANDOFF.md).

## Evidence archived and organized; SSD space restored — 3 November2026

Moved17,929verifiedhistoricalbulkfiles(86.36GiBlogical)to the registered Parthu
archive. Exact duplicate payloads share8,020objects(37.43GiB); original named
phase/run paths remain. SSD free space is about60.7GiB. Active/current data and
reports staylocal. All12,126affectedcanonicalhashreferences match the catalogue;
real external restore and app health/readiness204 pass. Nine safety methods pass.
Cleanup retained warmed/referenced caches; no old unreferenced binary qualified
for retirement. [Archive guide](docs/development/EVIDENCE-ARCHIVE.md) and
[current handoff](evidence/maintenance/external-archive/20261103T063300.309386Z/HANDOFF.md) cover lookup/restore and receipts.

Maps acceptance unchanged:405/507scoped,66/168delivery,38Mapsremain. Seven
independent procedures are authorised to continue. The P13-T011 retry passed
startup and 6,150 readiness operations, then failed at baseline 139.820 seconds:
302.937 ms generator lateness exceeds the unchanged 250 ms limit. The first
startup failure and all retry evidence are retained; four affected Go race
packages pass. No build/exhaustion/recovery window was reached. Cause remains
unresolved. [Current checkpoint](evidence/acceptance/independent-final/20261103T061658.799916Z/HANDOFF.md).
Archive migration is complete and is not an application acceptance result.

## Pending procedure dependencies clarified — 3 November 2026

No original closed;405/507scoped,66/168delivery,38Maps remain. The30minute
validation is not immediately required and has not started; official-data lookup
remains paused. Three private-overlay rows had stale 'not started' notes despite
existing Maps/native/browser implementation; corrected only those notes in the
current projection. Do not redo the adapter or existing tests. Full Java-derived
private product integration remains due. The user has been asked only for the
Java owner's actual agreed Maps contract/proof location, if delivered.

[Current checkpoint](evidence/acceptance/pending-procedure-resumption/20261103T054837.329526Z/HANDOFF.md) retains unchanged original criteria,
38remainingprocedures, ready/deferred distinctions and exact next action.

## Application running; official-data lookup paused — 3 November 2026

Restored the retained local map/routing/search stack and rebuilt current Go and
browser assets. Local app: http://127.0.0.1:8810/. Readiness204 and two existing
Chromium public workflows pass. First process/browser permission failures are
retained separately; no application assertion was weakened. Existing data/builds
reused; no boundary download, reparse, country rebuild or long validation.

User priority: application first; official-source research paused. Before new
external information/search, state the exact gap and wait for user approval or
provided information. Reuse prior decisions and exact-current proof.

No original closure:405/507scoped,66/168delivery,38Maps remain; productionfalse.
[Current handoff](evidence/acceptance/application-ready/20261103T052652.347141Z/HANDOFF.md) records runtime, proof and remaining limits.

## Full postal source geometry reviewed; five tiny overlap pairs confirmed — 3 November2026

All19312originalpolygons are valid. Reviewed56901intersectingpairs and found
5interioroverlaps across6PINs; independent exact decimal witnesses confirm them,
with source-reference areas4.26–5.24m². All10productSQLdirections correctly mark
OVERLAP_DEFECT/zero default border. Fixed the comparison tool's reverseDE9IM
expectation by transposing the matrix; retained first failure.14postal methods
pass. Full review4.505s/176750592bytepeak; native fixture removed. Originals,
active data and admission unchanged.

Prepared16long-route endpoint/geodesic-bound candidates (295–647kmstraightline);
these still need independent connectivity/legality/coverage oracles and are not
accepted routes. Corrected the shortlist: P15-T001/T026fullcompletionindirectly
needs identity results; only7remainingoriginalsareidentity-independent,4ofwhich
areexplicitlylong-validationdeferred. No ready nine-original delivery exists
under the current gates.

**No original closed:405/507scoped,66/168delivery,38Maps remain.**
[Current handoff](evidence/acceptance/independent-nine/20261103T034933.394320Z/HANDOFF.md), [quality review](evidence/acceptance/independent-nine/20261103T034933.394320Z/source-quality-review.json)
and [selection correction](evidence/acceptance/independent-nine/20261103T034933.394320Z/selection-correction.json).

## Directed source-route geometry verified — 3 November2026

Added missing interior/direction assertions to the existing routing QA. All216
retained source cases pass full short-segment geometry; maximum deviation0.110m
under the fixed2mQAallowance.12reviewed-route and5legacy methods pass. Exact
675shared-input/26artifact hashes permit reuse of the14shared gates. No source
reparse/graph rebuild or unchanged Go/browser suite rerun. Both native runs and
test-first failures remain; owned native fixtures removed.

The actual official IndiaPost portal/public documents were retrieved, but exact
postal source/version/terms binding remains unresolved. No challenge/account
bypass, dataset download or repeated input request.

**No original closed:405/507scoped,66/168delivery,38Maps remain.** P07/P09source
and full workloads, four deferred long/capacity procedures and final audit/TLS/
independent-operator gates remain. User's final-validation order persists.
[Current handoff](evidence/acceptance/independent-nine/20261103T031832.046807Z/HANDOFF.md) and [source review](evidence/acceptance/independent-nine/20261103T031832.046807Z/source-interior-review.json).

## Nine independent candidates reviewed; final-validation order preserved — 3 November2026

**No original closed:405/507scoped passes,66/168delivery complete,38Maps remain.**
All nine candidates are recorded with unchanged original criteria/dependencies.
User explicitly preserved final-validation order; four performance/capacity
procedures stay deferred. Postal/routing source and full-workload gates, external
TLSrenewal/alert environment, final required outcomes and independent operator
execution remain. No duplicate source confirmation/upload/examples requested.

Current audit traverses37requirements/52features/507core scenarios and405recorded
scoped receipts/raw-artifact paths without missing inventory paths. This is not
a full historical byte revalidation or P15-T001acceptance. Official postal pages
were recaptured; exact official supplied-byte/version linkage remains unresolved.
Operator/TLS packets are prepared; no independent operator or external deployment
was fabricated. Identity/gateway and long tests were untouched.

[Current handoff](evidence/acceptance/independent-nine/20261103T025055.538024Z/HANDOFF.md), [nine delivery targets](execution/CURRENT-BATCH.json)
and [38 remaining originals](evidence/acceptance/independent-nine/20261103T025055.538024Z/remaining-38-actions.json) retain exact gaps.

## Pending Maps continuation: P15-T027 closed;216source routes verified — 3 November 2026

**Closed P15-T027: +1original. Current405/507scoped passes,66/168delivery
complete,102unfinished including38Maps.** Its original explicitly allowed
blocked-launch review is complete; no staging acceptance or production activation
is claimed. The ten-target continued batch is8passed/2unfinished.

Six postal source-reference pairs match the actual product SQL in both directions
(12observations; maxlength error7.87e-9m).216source-derived short routing cases
on54roads, six geographic windows and four profiles all pass the readonly native
engine; endpoint discrepancy<=0.109404mrelative to source test coordinates.
Source expectations were fixed before execution. Native memory455696384bytes,
1CPU/networknone; fixture removed. Four launch-state and9route-intake guards pass.

P07-T030 remains open for official/canonical admission and admitted postal/
adjacency release acceptance. P09-T030 still needs actual admission/legality/
coverage, long/dense/unreachable workloads and server-queue/resource acceptance.
Provided confirmations/reference work are no longer missing-user-input claims.
Source reviews remain active; identity/gateway ownership and deferred long tests
stay unchanged. Production and whole units remain unfinished.

Mandatory question prevention is now explicit inAGENTS.mdand indexed at
[existing input decisions](docs/development/INPUT-DECISIONS.md). Current evidence,
first failures, exact hashes, remaining queue and next steps:
[evidence/acceptance/pending-maps/20261103T014753.566120Z](evidence/acceptance/pending-maps/20261103T014753.566120Z/HANDOFF.md).

## Existing confirmations reconciled; postal math and agent route examples verified — 3 November2026

Your earlier source confirmations were already supplied: Kaggle origin, exact
version1 byte equality, Department-of-Posts metadata PDF and separate directory.
The agent question confused remaining validation with missing user input. Those
records are provided; no repeat confirmation/upload or user-authored cases are
required. [Reconciliation](evidence/acceptance/source-reference-math/20261103T005959.348378Z/prior-confirmation-reconciliation.json).

Computed5actual regional postal pairs plus a disjoint control from10unchanged
source features. GEOS topology, exact decimal-grid boundary intersections and
GeographicLib WGS84 lengths agree; all5regional pairs share an edge. Mathematical
reference resource is now provided by the agent. Created8new source-backed route
examples covering4profiles/reverse/interior segments, fixed expectations before
native execution, and verified every path/end coordinate. These are starter
engineering cases, not the complete200case India legality/coverage corpus.
[Readable results](evidence/acceptance/source-reference-math/20261103T005959.348378Z/RESULTS.md).

Seven math fixtures and7routing guards pass; the8case readonly native run passes
within1CPU/512MiB with owned cleanup. No original source changed, national build,
held-source parse, identity/gateway modification or long validation occurred.
**Original acceptance delta0:404/507scoped,65/168delivery,39Maps remain.**
P07-T030 still needs source admission/product-release acceptance; P09-T030 still
needs the full200case admitted corpus and original coverage/resource workloads.
Reference preparation is agent-owned; source/production admission is not inferred
from deterministic calculations. Earlier bounded political/DEM/search decisions
stay valid. Whole units and production remain unfinished.

## Reviewed routing tooling advanced; two source originals still unfinished — 3 November2026

Added a separate guarded200–400case corpus intake/native engineering path;
the old16case checker remains unchanged. Seven new input/classification/cleanup
contracts, five legacy QA checks and four real source canaries pass. Native peak
200,937,472bytes, one CPU, network none; the owned engine was removed. Exact
native-program/graph/source reuse and later host-only guards are retained at
[`evidence/acceptance/postal-routing/20261103T002038.928207Z/engineering-review.json`](evidence/acceptance/postal-routing/20261103T002038.928207Z/engineering-review.json).

Official postal download documentation was investigated: the public download
handler redirects to sign-in, with no exact source file/version hash acquired.
No access bypass, duplicate dataset download or postal polygon reparse occurred.
The user asked for clarification of missing reference records; this is not a
missing-upload or permission claim.

**Original acceptance delta0:404/507scoped,65/168delivery,39Maps remain.**
P07-T030 still needs official source/version/terms linkage and reviewed regional
pair expectations. P09-T030 still needs actual admitted200case source-backed
review, full coverage/server-queue and original workload evidence. Native/tool
engineering cannot supply those judgments. The batch remains7/9, productionfalse,
and identity/gateway plus long validation stay deferred. Political/operator
P01-T013/P15-T022 remain closed under their already approved bounded scope.

## Political-reference and operator reviews completed — 3 November2026

**Closed P01-T013 and P15-T022: +2 original procedures. Current404/507scoped
passes,65/168delivery complete,103unfinished including39Maps.**
[Current checkpoint](evidence/acceptance/source-rights/20261102T233645.795471Z/approved/20261103T000645.569427Z/CURRENT-RUN.json),
[39remaining originals](evidence/acceptance/source-rights/20261102T233645.795471Z/approved/20261103T000645.569427Z/remaining-39-actions.json) and
[handoff](evidence/acceptance/source-rights/20261102T233645.795471Z/approved/20261103T000645.569427Z/HANDOFF.md) retain exact scope and remaining gates.

User approved the exact official political products as inactive internal references
and adopted the source/rights/geography review keeping launch blocked. All original
role-review assertions pass; P15-T022 completes its explicit blocked-launch branch.
This approves no commercial/publication rights, map integration, national service
coverage, general source/quality gate or production release. Existing local DEM/
search decisions remain unchanged. Exact current source/artifact rehash reuses
five passing contract checks; no redundant native/browser/load run was needed.

The original nine-target delivery remains unfinished at7passes/2missing-input
originals: P07-T030 needs official postal byte/version linkage and independently
reviewed regional pairs; P09-T030 needs admitted source/graph,200independent India
routing cases and original workload evidence. Identity/gateway and long tests stay
at the end. Parent work packages, full units and production remain unfinished.

## Official political references reviewed; four source originals still unfinished — 3 November2026

Acquired the official Survey of India outline and English political map13th2026,
retained exact originals/terms and completed structural/visual review. The outline
is projected LCC_WGS84, with unresolved1:16million/1:15million scale and observation
age limitations. Current DST guidelines and the older restrictive notice are both
retained; exact commercial applicability remains pending. The concrete internal-
reference/operator blocked-launch proposal is ready in OG02 HumanResponsibility.

[Current review](evidence/acceptance/source-rights/20261102T233645.795471Z/source-review-corrected/report.json)
and [exact missing original evidence](evidence/acceptance/source-rights/20261102T233645.795471Z/missing-original-evidence.json)
retain current source hashes, admission refusals and five passing existing contract
checks. The first helper failure is preserved. P01-T013/P15-T022 await the exact
political/operator decision; P07-T030 still needs official postal byte lineage and
independent regional pairs; P09-T030 needs admitted context and200independently
reviewed India cases plus original workloads. Existing canary checker caps16cases;
it cannot be relabelled the original India acceptance harness.

**No original closed in this continuation: counts remain402/507scoped,
63/168delivery complete,41Maps remaining.** The original nine-target delivery is
unfinished at5passes/4missing-input originals. Source reviews remain active;
existing DEM/search approvals stay valid, and identity/gateway plus long tests
remain deferred. Production and whole-unit completion remain false.

## Two actual local search procedures completed — 2 November2026

**Closed P11-T001 and P11-T004: +2 originals. Current totals402/507scoped passes,
63/168delivery complete,105unfinished including41Maps.**
[Current checkpoint](evidence/acceptance/local-search-source/20261102T144042.512580Z/CURRENT-RUN.json),
[41remaining originals](evidence/acceptance/local-search-source/20261102T144042.512580Z/remaining-41-actions.json) and
[handoff](evidence/acceptance/local-search-source/20261102T144042.512580Z/HANDOFF.md) retain exact scope/dependencies/next steps.

User separately approved the retained local OSM/search use and four frozen
source-backed place/address expectations. Actual12MBcandidate import completed
130.17s/1.313GBpeak; a real invalid candidate failed without changing last-good
index identity/source answers. Owned native services had network none, readonly
inputs and disjoint writable storage. Compiled Go source/index/coverage/date
metadata and both root/subpath browser journeys pass all four approved cases.
This is bounded local functional acceptance, not surveyed accuracy, full relevance
or national/production admission. Original source/index uploads remain unchanged.

Fixed a startup cleanup panic and actual regional edge-selection camera shift;
source lineage dates and real footprint are now explicit.27affected Go race
methods, all map models, actual importer compilation/vet and shared14gate
composite pass. Initial failures and selective reuse are retained. Successful
owned scratch/services were removed by the runner; failure evidence remains.

All six requested source originals were included: these two are complete;
P01-T013/P15-T022 still need approved political/source products and exact usage
decisions, P07-T030 needs admitted official postal lineage and reviewed regional
relations, and P09-T030 needs200independently reviewed India routing cases plus
its admitted context/resource acceptance. The nine-target delivery remains
unfinished at5passes/4actual-input blockers. Source reviews stay active; Java
identity/gateway/shared-auth and long load/soak/capacity stay deferred at the end.
Full units and production-ready remain unfinished.

## Three actual DEM procedures completed; nine-target batch unfinished — 2 November2026

**Closed P06-T017, P12-T006 and P12-T032: +3 original procedures. Current totals:
400/507scoped passes,61/168delivery complete,107unfinished including43Maps.**
[Current checkpoint](evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z/CURRENT-RUN.json) and
[43remaining originals](evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z/remaining-43-actions.json) retain full criteria/dependencies.

User resumed source/data-quality reviews and explicitly approved the exact bounded
local Bengaluru DEM use. Original41,962,096byte TIFF and existing51,840,000byte grid
were rehashed/reused. Eight final desktop/Androidroot/subpath terrain browser cells
pass real native rendering, source notices/precision, styles, withdrawal/void503,
nativez15refusal and131072original-TIFF pixel comparisons per two-tile group.
Four m/ft forward/reverse source profiles/108samples match independent original
TIFF references and spherical chainage/endpoints. This is actual local DSM/source-
reference acceptance; no surveyed ground/road-deck/national/production claim.

The real-source run exposed a genuine edge-coverage error: raw source bounds
advertised incomplete tiles. Complete coarsest-zoom coverage now preserves the raw
shading halo separately, without zero fill, extrapolation, partialPNG or basemap
feature loss. First503run, typecheck/label corrections and earlier passes remain;
the correctly labelled final matrix is distinct. Fresh actor and independent
MapLibre prerequisites pass. Shared14CIgates pass as an exact-current composite
following a retained120stimeout; no failed assertion was promoted.

Source review refreshed current primary documents and reused selected postal/
directory inventories without a polygon reparse. Original source manifests remain
unadmitted for production. GODL Gazette is retained; successful generic catalogue
pages do not prove exact resource/version rights. The six other requested originals
remain blocked by actual approved products/source-use decisions and independent
India corpus/reference evidence, detailed in owner HumanResponsibility files.
Nine-target delivery is **unfinished**, not nine completions. Source reviews are
active; identity/gateway and longvalidation stay deferred. Full units/production
remain unfinished; no completion-only lessons file is created.

## Next nine prepared; source-review scope pending — 2 November 2026

The requested nine original targets are P01-T013, P06-T017, P07-T030,
P09-T030, P11-T001, P11-T004, P12-T006, P12-T032 and P15-T022. Full original
criteria/dependencies and baseline ledger are frozen in
[`evidence/planning/next-nine-source/20261102T112700.692927Z/BATCH.md`](evidence/planning/next-nine-source/20261102T112700.692927Z/BATCH.md).
The batch preflight is valid; finish reports all9blocked/unfinished because the
user explicitly kept source/data-quality reviews parked. Reopening review alone
would not supply absent approved products, independent corpus/reference evidence
or source-use decisions. No source parsing, download, review, admission, national
build, long test or identity/gateway change was started. No new original passes:
**397/507scoped passes;58/168delivery complete;46Maps remain**.

A narrow receipt correction removes OG17's stale missing-DEM statement: the
existing41,962,096byte candidate and its exact SHA-256 were verified at the shared
retained path, without copying or parsing it. Source approval/quality/reference
heights remain open. No duplicate upload is requested. The explicit question
whether to resume parked source reviews is pending; elapsed time grants nothing.

## Viewport procedure completed — 2 November 2026

**P06-T033 closed: +1 original acceptance procedure. Current totals are397/507
scoped passes and58/168delivery procedures complete, with110unfinished including
46Maps.** [Reviewed viewport evidence](evidence/P06/scenarios/P06-T033/manifest.json)
and [current46-row queue](evidence/acceptance/viewport-budget/20261102T104614.849820Z/remaining-46-actions.json)
retain original criteria, dependencies and actual remaining blockers.

Four root/subpath desktop/Android-emulated viewport cells and four separate
public-default regression cells pass. Actual native two-actor overlays remain
isolated, full UUIDs are preserved, all128public boundaryIDs remain visible,
superseded tiles are cancelled and queues drain.10samples percell record JS,
renderer and GPU-process RSS with full frame distributions under adopted
10Mbps/2Mbps/80ms/4xCPU. Unchanged workload bounds are30s/256requests/32pending;
observed workloads4.487–5.023s,36–50requests,5–9peak. Desktop framep95=66.6/83.3ms
misses33msreference and remains performance work; emulatedAndroid observes16.7ms.
Measurement completion is not target attainment, physical performance or capacity.

The first archive guard, restricted browser launch and rendered UUID assertion
failures are preserved. Only two tiny synthetic archives were rebuilt. Shared14CI
gates were reused after all673inputhashes matched; changed browser/client/native
fixture boundaries received fresh checks. No identity/gateway service, source
review, long load run or country archive was changed by this procedure.

Source reviews remain parked; long validation and its observed delays remain at
the final stage. Only identity/gateway/shared-auth Java work is reserved. Current
46remaining Maps procedures group as29identity-dependent,9parkedsource,
4longvalidation and4operator/deployment/finalacceptance; their independent ready
subwork remains eligible. India-profile repair is verified on tiny fixtures, but
the national rebuild still requires the measured resource/operator gate.
Production-ready remainsfalse; fullOG27 completion and lessons remain open.

## Verified India map-profile fix and identity-only Java boundary — 2 November 2026

The user authorised unrelated Java Maps/building work and restricted only IdentityService/ApiGateway/shared authentication code/services to the other agent. [Amendment18](docs/implementation-plan/18-IDENTITY-ONLY-JAVA-BOUNDARY.md), AGENTS.md and the active47-row dependency projection now reflect that rule. Terrain-capability P06-T017 and viewport P06-T033 no longer have blanket identity blockers; actual source/fixture/measurement requirements remain. Source reviews stay parked; long validation stays deferred.

Profile5fixes whole-feature loss from polygon validation of boundary lines. Go and archiveQA accept explicit per-layer omission evidence, preserve legacy whole-feature exclusions, and reject ambiguous/undeclared layers. Actual test-first boundary-only failure is retained; all14tiny-nativevariants,9decodedarchives,2actual-archive refusal mutations and Go/JS ledger checks pass. Shared14gates are an explicit exact-source composite after a retained120sracecompile/test timeout and no-test-inventory recorder correction:74terminalpassingtestpackages,20default-tagno-testpackages. Identity/gateway source/configuration/services untouched.

Existing India archive still contains1816recordedomissions;1264boundary-only tagged candidates are not a verified restored count. A separately measured inactive rebuild/QA remains necessary and the prior32GiBwork+8GiBreserve does not fit current~15GiBfree. No source admission/country rebuild/production switch/original procedure promotion. Counts stay396/507scopedpasses;57/168deliverycomplete;47Mapsunfinished. Exact evidence: [evidence/P04/india-display-repair/20261102T082046.173078Z](evidence/P04/india-display-repair/20261102T082046.173078Z/implementation-record.json). All44affectedcanonicalproofclosurespass exactbytesaudit as40+4composite;421othermanifestbytesmatchbefore. Fullrecursiveaudit hit120scap and isnotclaimedpassed. Fiveolderidentityreceiptsretainpreexistingdrifts; attemptedmetadatarebindwasrejectedandtheiroriginalbytesrestored. Independentmaprepair/sourceownershipproofremainscurrent.

## India display repair investigation — 2 November 2026

The user identified unfinished country-build/skipped-content engineering beyond the current acceptance queue. All1816omittedIDs reconcile to exact retained archive/source-tag evidence.1264are boundary-only candidates by current profiletags; the Java map profile's early polygonvalidation/wholefeaturecatch can suppress independent boundaryline output. This is a concrete repair hypothesis with three tiny independent fixtures; native recoverability/repaired rendering remain unverified. [Repair handoff](evidence/P04/india-omission-investigation/20261102T080019.585396Z/REPAIR-HANDOFF.md) and JAVA-COUNTRY-01 name the exact Java-owner implementation and Maps QA return requirements. No Java change, source-admission review, country rebuild or long test was performed. Prior basemapOOM and routingcrash have successful workaround receipts; national search32GiBquota failure is separate. Acceptance delta0;47Mapsproceduresremainunfinished;production_ready=false.

## Current next-batch decision — 2 November 2026

The user requested the next9procedures and explicitly kept source reviews parked. Java integration stays at the end and long validation stays deferred. The current47-row review identifies30Java/protected rows,8source-dependent rows,4non-Java long-validation rows and5final gates with missing prerequisites. No dependency-ready nine-procedure batch can be selected under that scope; no source review, Java work or long run was started, and no original was promoted. Counts stay396/507scopedpasses,57/168deliverycomplete,47Mapsremaining.

Follow [amendment17](docs/implementation-plan/17-DEFERRED-LONG-RUNS-AND-JAVA.md) and the [exact readiness review](evidence/planning/next-nine-readiness/20261102T075317.171609Z/report.json). Existing uploads, source selection, failed evidence, source/reviewer and operator gates remain retained. Independent preparatory work must remain separately labelled from original acceptance.

## Current execution order — 2 November 2026

The user directed recording the load delays in the plan and postponing long-running tasks until the other Maps work is ready, with Java work also at the end. Follow [amendment17](docs/implementation-plan/17-DEFERRED-LONG-RUNS-AND-JAVA.md): independent non-Java implementation and affected short checks first; deferred long load/stress/soak/capacity/build-interference validation at the final stage; Java owner integration and combined acceptance at the end. Do not launch another full load retry now. Deferred acceptance stays unfinished, without altering dependency/source/identity/operator gates or counts.

This nine-target session closed no original procedure:396/507scopedpasses,57/168deliverycomplete,111unfinishedincluding47Maps. The fresh P13-T011 readiness passed6150requests; baseline failed at365.222s on a362.498ms late generator offer against250ms, with74761correctbaselineanswers before18cancellations. Rootcauseunknown; no candidate build was reached. CPU5/CPU3controller mismatch fixed with a test-first regression;43foundationchecks and contracts/doctor/guard pass. Standalone6150requestcalibrationpasses but is not Maps capacity. Seven selected actual-source/reviewer/reference-dependent originals and P14-T023 remain unfinished. Exact evidence, raw failures, cleanup and next actions: [checkpoint](evidence/acceptance/non-java-nine/20261102T072249.346252Z/CURRENT-RUN.json). Java untouched;production_ready=false.

## Current logging verification — 2 November 2026

The user requested better debugging logs. Trusted response correlation now joins initial admission, backend calls and final live database checks. Fixed-size slow/failure records separate queue/snapshot/eligibility/lease/backend/final-admission/projection/response phases. The owned generator records first failure before cancellations, header/body/verification durations, event-loop delay/utilization, CPU deltas and evidence-writer timing/failure counts. No private payloads, URLs, raw SQL, credentials or exception text enter the new fields. The runbook is `docs/development/TELEMETRY.md`.

Fresh14gateCI passed at `evidence/P03/ci-runs/20261102T065925.527497Z/report.json`; native release authority/durability/restart proof passed at `evidence/P13/releases-native/20261102T065750.185406Z/report.json`. Four affectedGo racepackages and all9pinnedLinuxgenerator methods pass. Two diagnostic first failures remain retained: final-stall histogram sampling and a single final timer occasionally ending below the declared duration. The bounded post-window drain is excluded from workload/latency, and the original complete window is now enforced by the monotonic clock.

Actual current logged load still failed readiness: 592offers,591completed,515correct responses before cancellation, first unsent offer250.622ms late against250ms. It records six DB observations,69flow observations and matching request IDs across those layers; zero evidence-writer failures, actualevent-loop max349.962ms. Admission waits and slow final database checks are observed, but the underlying timing cause remains unresolved. This is a logging-verification pass, not original acceptance. Retained runtime review: `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/correlated-diagnostics-runtime-review.json`.

No new original procedure closed: totals remain396/507scoped passes,57/168delivery complete,111unfinished including47Maps. P13-T011 remains unfinished. P01-T015/P01-T017/XC-T007 were closed earlier in this continuation. The current47-row dependency projection and checkpoint remain linked in CURRENT-RUN.json. Java source/configuration/libraries/services and unrelated providers remain untouched; owned fixtures cleaned and failed evidence retained. Production-ready remainsfalse. No whole-unit completion or lessons file follows.

## Current non-Java checkpoint — 2 November 2026

**No additional original procedure passed in this resumption.** Current totals remain396/507scoped passes and57/168deliveryprocedures complete, with111unfinished:47Maps,61Java/combined and3parkedlanguagevariants. P01-T015,P01-T017 andXC-T007 were already closed in this continuation; P13-T011 is still unfinished.

The current Go changes have native authority/durability/retirement/restart proof and shared CI support; later fixture/Python/JS refinements have explicit current selective checks and verified unchanged executable/source reuse. Bounded initial DB admission keeps final live checks independent; immutable metadata parsing is bounded and isolated from fresh admission/payload checks. Current full load still fails timing criteria. Both backpressure and generator stalls occurred across distinct runs; cause remains unresolved. No failure was promoted and no timing, correctness or interference threshold was relaxed.

A test-window/host-availability question is pending. No quiet state, deployment authority, paid provisioning or permission to stop other services is inferred. Further unchanged retries are stopped while awaiting that context or new diagnostic evidence. The exact failure, next steps and current47-row projection are in `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/CURRENT-RUN.json`. P14-T023 was reclassified against its actual rated-A/changed-B criteria: an applicable passed A run is missing; a generic Java/staging blocker is not added.

The exact existing DEM sample now has a bounded local-use proposal at OG02HumanResponsibility/dem-use-proposal-2026-11-02.md. Its original SHA was rechecked without another parse/download/copy. Technical unknowns, independent reference evidence and source-use decision remain open; no terrain activation/admission/count change.

Java source/configuration/libraries/services, original uploads, unrelated providers and production activation remain untouched. Production-ready staysfalse. Completion-only unit lessons remain uncreated because the whole units are not finished.

## 2 November checkpoint: rated isolation remains unfinished

Counts remain **396/507 scoped passes; 57/168 delivery procedures complete; 111 unfinished (47 Maps, 61 Java/combined, 3 parked language variants)**. P01-T015, P01-T017 and XC-T007 are complete from this continuation. P13-T011 is still open; no failed load is counted as a pass.

The current Go implementation combines initial publication, retention and selected admission in one fresh locked transaction. It retains all descriptor/payload/admission/native-retirement checks, separate publication/candidate revisions, acknowledged read commits and the unconditional final live Lookup. A queued request performs another fresh Lookup before execution. No result is cached between requests. The real native suite verifies one connection, one initial transaction/descriptor batch for the active set, both batches for a distinct retained set, withdrawal/readmission, corruption, cancellation, commit failure and restart. Four database connections are now explicitly warmed and schema-fenced before readiness; actual four-connection startup logs and the full rated run still need verification.

Execution caps remain four DB connections, 32 active release leases and one active native route. Waiting is bounded to 32 release requests/250 ms and four native routes/500 ms. The generator has 512 bounded pending slots to cover its unchanged two-second deadline at 205 requests/s. All earlier 64-slot policies and failed responses remain retained. Rates, all 412,050 required requests, five windows, absolute latency targets and the 20% interference bound are unchanged.

The exact 53,020-byte graph is copied into an owned read-only Linux volume, with all 12 original hashes checked. Only copy permissions change to readable files/directories; host originals remain unchanged. This reduced observed startup probe times, but did not complete load acceptance. Slow-operation timing identifies DB acquisition pressure; the latest readiness failed before a complete baseline. Do not infer success from a stale progress file.

Fresh current Store-native validation: `evidence/P13/releases-native/20261102T022233.119476Z/report.json`. The four affected race-tested packages pass. Shared CI is running; the next action is to inspect its terminal report, then execute the complete current load procedure. The failed executable-reuse attempt is retained: the Store test stayed identical but maps-db changed, so native verification was rerun. Earlier CI's test-message copy-lock error was corrected with selective vet/atomic/tagged checks; raw failed reports remain failed.

Current implementation/evidence decisions: `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/implementation-record.json`. Java is untouched. Source admission, actual India/DEM/reference corpora, Java composition, deployment capacity, independent operator and production gates remain open. No unit-completion lessons file is created.

# Current continuation — three original Maps procedures completed (1 November 2026)

**Closed P01-T015, P01-T017 and XC-T007. Current counts:396/507 scoped passes;57/168 deliverycomplete;111unfinished=47Maps+61Java/combined+3parkedlanguagevariants.** Current batch closesP01-T017andXC-T007 (+2); P01-T015 closed in the preceding batch (+1).

XC-T007 exercised one immutable malformed candidate through actual tmpfsENOSPC, nativePostGISgeometryrollback, explicitretry, SQLblockedSIGTERM and the eightattempt limit. All102 normalcompiledpublicpostal/MVTanswers remainedcanonical,55user-tablehashes/activecontext identical,zeroBrows/orphanSQL. Independent review recoveredall22candidatefiles to their original nativeSHA256 after auxiliarymetadata/export failures; failedharnessstatusesremainfailed. SharedCIisexplicitcomposite:13gatespassfirst,twofailedracepackagespassserialsame-source;9distinctauditmethods pass. No freshfullCI/native rerun is invented.

P13-T011 remainsunfinished: prescribed205RPS serving has realbackpressure/lateoffers. SingleSQL and readrollback speculativecandidates were rejected and restored; original freshadmissionchecks,quotas andlatencytargets stayintact. This isnot a Java/source blocker. Actualsourceadmission, source-requiredterrain/search/India and Java/operator/deployed/fullcapacity/production gates remainopen. Java untouched. Continuefrom `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/remaining-47-actions.json`; detailsat `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/HANDOFF.md`.

# Current continuation — second original source feasibility procedure accepted (1 November 2026)

**Closed P01-T017; two original procedures closed across this continuation (P01-T015/P01-T017). Counts395/507scopedpasses;56/168deliverycomplete;112unfinished=48Maps+61Java/combined+3parkedlanguagevariants.** Actual dated source/PBF/header and four independent point canaries support the original negative feasibility dossier. Deliberately omitted rural, incomplete area/feature accuracy/currentness,1816display omissions and unmeasured production cost/HA/scratch operands stay explicit. No source admission, national completion or new national parse/build follows.

Current delivery also targets P13-T011: prescribed200actualMVT+5nativeroutes/s,30minute baseline and builder resource exhaustion. Six failed readiness/tuning attempts remain retained; correct21query protocol batching and boundedordinaryroutingqueue stay, singleSQLcandidate reverted after observed load regressions. The ongoing two-CPUapplication/database run is separate from deployment/production rating. No Java/provider service is modified. Current original receipts/projection and exact nextsteps: `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/HANDOFF.md`; delivery remains unfinished until P13-T011passes or is recorded at a genuine execution limit. Production_ready=false.

# Current continuation — original DEM feasibility procedure accepted (1 November 2026)

**Closed P01-T015; acceptance delta +1. Counts:394/507scoped passes;55/168deliverycomplete;113unfinished=49Maps+61Java/combined+3parkedlanguagevariants.** Complete original negative DEM feasibility review covers exact retained Bengaluru TIFF encoding/coverage/native resolution/conditional derivative-use obligations and measured conversion/storage costs. All18source methods,32Go terrain race cases,5client model methods and fresh14sharedCIgates pass without retries.

Missing metadata, no-data holes, uncovered cells and palette-only styles cannot enable terrain. Actual DEM admission, terrain-present accuracy/coverage, full owning-unit and production acceptance remain open. Existing source and primary-document bytes/pixel oracles are retained; no new DEM download or Java/provider service operation. Full mapping and canonical receipt: `evidence/acceptance/dem-feasibility/20261101T131144.668711Z/HANDOFF.md`. Continue from the49row remaining-original projection beside it; production_ready=false.

# Current continuation — dependency security fixes verified; final security gate remains open (1 November 2026)

Updated the pinned Go SDK to **1.27.3**, go-jose to **4.1.6**, x/text to **0.41.0**
(with required x/sync **0.22.0**) and the web build's fast-uri to **3.1.9**. Current
advisory queries and actual executable Go import closure report no known matches
for imported application modules/stdlib on those versions. Four supply-chain gate
test methods pass; all 14 shared CI gates pass as an explicit composite after a
retained cold-SDK race timeout and selective unfinished-package retry. No fresh
full 14-gate or browser/native-provider pass is claimed.

The dependency review now retains four npm inventories and seven image SBOM/CVE
reports from a checksum-verified current public vulnerability database. Five
pinned native images have critical/high scanner findings. A full alternative
Syft catalogue completes the tile-builder inventory in4.3s after two retained
bounded Scout failures;279packages and49high matches are recorded. Unknown and mandatory
findings block launch. Moderate generator and unimported module-graph findings
remain visible. Java files/services and active providers are untouched.

**Counts unchanged: 393/507 scoped passes; 54/168 delivery complete; 50 Maps
procedures remain. P15-T002 is unfinished; acceptance delta 0.** The exact
remaining supply-chain/composed criteria, original ledger, historical source
preservation and next actions are at
`evidence/acceptance/supply-chain/20261101T115457.815110Z/HANDOFF.md`.
No production/source admission, national build, paid provisioning or whole-unit
completion; `production_ready=false`.

# Current continuation — production workload chosen by delegation (1 November 2026)

The user delegated the best production-ready workload decision. Adopted `config/operator/production-workload.v1.json`:200logicaltileRPS+20mixedAPI RPS,25sessions on the4CPU/24GB/200GBtarget; candidate build p95increase<=20percent while every existing absolute endpoint latency/error/correctness/ACL target still passes. Source500RPSsmoke,30minute rated load,8hoursoak and measured resource/rollback headroom remain distinct requirements.

**Workload-choice input is now provided. No further numerical choice is requested. Capacity remains unmeasured/not_rated and production_ready=false.** P13-T011 still needs actual representative rated-workload/build-isolation proof; earlier5RPSdiagnostics are not relabelled. Counts unchanged393/507;54/168deliverycomplete;50Mapsremaining;delta0. Java is untouched. Decision/verification/nextsteps:`evidence/acceptance/production-workload/20261101T112634.372133Z/HANDOFF.md`.

# Current continuation — build isolation verified; original rated-workload gate open (1 November 2026)

**Counts unchanged:393/507 scoped passes;54/168 delivery complete;114unfinished=50Maps+61Java/combined+3parked language variants. No original procedure closed; acceptance delta0.** Added reusable build/serving isolation automation on the actual compiled Go/native host:400/400publicmap/routing reads pass alongside the269400element candidate build and actual16MiBscratch exhaustion. All55user-table hashes and the active release remain identical; explicit retry refuses before native work. Exact per-response/native/cgroup/disk evidence, first failures and owned cleanup are retained.

**P13-T011 remains unfinished:** its exact original requires rated traffic and adopted interference bounds; the current workload contract remainsnot_rated. The local5rps diagnostic cannot substitute. A concrete workload proposal and exact remaining original assertions are prepared; source/Java/operator obligations remain separate. All14sharedCIgates are reused after a complete exact-current input/artifact audit; fresh affected native/race/compile/vet checks pass. No new browser pass or fullCIexecution is claimed.

Handoff:`evidence/acceptance/build-isolation/20261101T110324.734768Z/HANDOFF.md`; reviewed queue:`evidence/acceptance/build-isolation/20261101T110324.734768Z/remaining-50-actions.json`. Java source/configuration/libraries/services, original source documents, uploads, active providers and failed evidence are preserved. No national build, source admission, paid deployment, whole-unit completion or production acceptance;production_ready=false.

# Current continuation — four non-Java procedures accepted (1 November 2026)

**393/507 scoped passes;54/168 delivery complete;114 unfinished=50Maps+61Java/combined+3parked language variants.** Closed original **P12-T025, P14-T014, P15-T014 and XC-T017**; acceptance delta **+4**. The four-target delivery is complete; the broader Maps plan remains unfinished.

Three pinned high-DPRdesktop/Android/iPhone browser profiles pass touch/drawing/edit/orientation/route/draft assertions; WebKit legacyTouchEvent input is explicitly emulated, with no application-state injection. Physical OS/hardware tests remain separate. Real synchronous PostgreSQL primarySIGKILL and standby promotion preserve all55prior-table hashes, zeroacknowledgedloss, and exactlyone record/revision/audit/outbox/receipt for each of three keyed outcomes; measured incident-to-verified is2.099s. Native source-tagged flyover profiles and flat/ramp/void terrain pass20analysisfamilies plus90profilecases, with nullvoiddistinctfromvalidzero and no bridge-deck/slope/safety inference.

The browser now verifies all17assets with two bounded workers, retaining1MiBresponse limits,20soverall deadline, exact hashes/MIME and peer cancellation/settlement. Twelve existing rendered asset/recovery cases pass. Root/subpath measurements retain32cold/warm samples and12journeys at10/2Mbps,80ms,4xCPU. **P14-T014 passes complete measurement/comparison; numerical objectives are not all met:** root coldp75/p95=6828.8/8282.3ms,warm4009.4/4495.7ms; subpath cold5869.6/6447.6ms,warm3242.7/3285.9ms. Warm p95meets5s; p75andcoldobjectivesmiss. No rated/soak/worldwide/physical capacity claim.

Fresh sharedCI14gates pass; all453previous canonical proofs pass the complete historical input/artifact audit with exact older bytes retained. Current-area executable identity permits exact reuse after an unrelated routing-test addition. First failures and selective retries remain separate. Handoff: `evidence/acceptance/non-java-browser/20261101T094107.391428Z/HANDOFF.md`; remaining originals: `evidence/acceptance/non-java-browser/20261101T094107.391428Z/remaining-50-actions.json`. Java source/configuration/libraries/services and original source documents are untouched. Actual source/India, combined protected product, rated/soak/operator/deployment, whole-unit and production gates remain open;production_ready=false.

# Current continuation — two independent non-Java procedures accepted (1 November 2026)

**389/507 scoped passes;50/168 delivery complete;118unfinished =54Maps +61Java/combined +3parked language variants.** Closed original **P14-T003 and P14-T016**, acceptance delta **+2**. The independent two-target delivery is complete. The previous nine-target batch remains5passed/4Java-contract blocked; its history and exact obligations are preserved.

All288cold/warm/hotspot native requests retain correctness, latency and hit/miss distributions. Root/subpath Chromium each pass24style/editor/remount cycles with three actual graphics losses, saved-state/pixel checks, bounded heap/DOM/native GPU-process RSS and unchanged source/layer/listener counts. Four repeated route selections at each base produce exactly one native read per explicit load and no accumulating resources/actions. A real renderer context-destruction RTL-listener retention bug is fixed through the tracked version/hash-guarded build plugin; installed dependency bytes stay unchanged. First failures remain separate. Default product build exposes no diagnostic observer.

Fresh14shared CI gates pass; their complete source/artifact closure remains exact-current after a final E2E-only coverage addition. All451prior canonical proofs pass historical integrity, with exact earlier bytes retained; two new receipts complete original criterion review. Handoff: `evidence/acceptance/non-java-cache-session/20261101T084429.018310Z/HANDOFF.md`; current queue: `remaining-54-actions.json` beside it. Java source/configuration/libraries/services are untouched. Full source/India, rated/soak/operator/deployment, physical VRAM/device, whole-unit and production gates remain open;production_ready=false.

# Current continuation — next-nine checkpoint unfinished (1 November 2026)

**387/507 scoped passes;48/168 delivery complete;120unfinished =56Maps +61Java/combined +3parked language variants.** Closed original **P11-T010, P15-T006, P15-T017, XC-T004 and XC-T011**, acceptance delta **+5**. The selected nine-target batch remains **5passed/4blocked**, not complete.

Actual root/subpath Chromium ambiguity/typo journeys,48compressed ingress/direct-service refusals with six-table/heap/no-work checks, live Valkey outage/revocation with148public reads and32post-revoke denials, and real outbox worker kill before acknowledgement with reverse/duplicate current-withdrawal convergence pass. The enabled local Maps attack-surface inventory and existing inert-content save/reload/public-projection journey pass. These are declared owned local procedures, not Java identity/private-product, actual-source/India or rated production acceptance.

P14-T019, XC-T022, P15-T015 and P15-T021 retain specific current scoped-client/private-projection/protected-node/identity-partition requirements. The other Java agent’s actual contract and combined proof are absent; fixed fixture principals cannot replace them. No blanket staging, physical-device or source blocker is inferred for these local variants. Java source/configuration/libraries/services were untouched; exact return requirements are in `docs/integration/JAVA-CHANGE-REQUIREMENTS.md`.

All446earlier canonical proofs pass the preserved-history audit. Shared14gates pass as an explicitly scoped composite after a late integration-only assertion expansion:13unchanged applicable gates plus one fresh integration compile; the earlier full14pass remains historical. First failures, selective retries and exact non-owning binary identities are retained. Handoff: `evidence/acceptance/maps-next-nine/20261101T073038.306428Z/HANDOFF.md`; current queue: `remaining-56-actions.json` beside it. Whole-unit/source/operator/deployment and production gates remain open;production_ready=false.

# Current continuation — nine Maps procedures accepted (1 November 2026)

**382/507 scoped passes; 43/168 delivery complete; 125 unfinished: 61 Maps, 61 Java/combined and 3 parked language variants.** Closed original **P13-T008, P14-T009, P14-T010, P14-T011, P14-T012, P14-T024, P15-T028, XC-T015 and P12-T007**, acceptance delta **+9**. The complete nine-procedure delivery check passes.

Verified durable scheduled-update freshness, concurrent private-document work and revocation, bounded database pool/cancellation, before/after query-tuning correctness, current sparse/dense client measurements, adjoining terrain pixels and rendered recovery, country/product-footprint disagreement, and correctness-vetoed canary rollback. These are declared local acceptance scopes; first failures and exact historical evidence remain retained. Fresh shared CI passes all 14 gates without retries. Historical preservation verifies all 437 previous canonical proofs; nine new canonical receipts pass their complete criterion review and delivery check.

Handoff: `evidence/acceptance/maps-nine/20261101T062328.772647Z/HANDOFF.md`; current queue: `remaining-61-actions.json` beside it. Continue with nine original Maps procedures after reviewing actual dependencies and criteria. Java remains another agent's ownership. Source/admission, full product/Java, rated/soak/operator/deployment/whole-unit and production gates remain open; `production_ready=false`.

# Current continuation — native route/metadata diagnostic accepted (1 November 2026)

**373/507 scoped passes; 34/168 delivery complete; 134 unfinished =70 Maps +61 Java/combined +3 parked language variants.** Closed original **P14-T013**, acceptance delta **+1**. A real16stop/15leg Valhalla route has45directed spans and39repeated traversals. Actual dense PostGIS metadata returns all88allowed records across five signed pages, with three database driver calls for both3span and45span paths. Native HTTP/calculation, trace verification and incremental enrichment times remain separate; no rated capacity or latency target is claimed.

The native parent retains its ordinary-inventory schema failure; exact native source/artifact/graph/binary checks plus a selective two-response/six-negative schema continuation pass. Shared13gates plus the one successful compile retry cover all14gates; the raw evidence Go copy is now inert. No fresh fully passed parent or full14gate run is claimed. All436prior canonical proofs pass historical integrity;61retain exact earlier source/artifact bytes. First failures, new helper versions and owned cleanup remain retained.

Handoff: `evidence/acceptance/route-metadata/20261101T053943.288854Z/HANDOFF.md`; current queue: `remaining-70-actions.json` beside it. P13-T008 is the next local implementation target: distinct freshness clocks/dashboard and actual failed scheduled-update proof. Its original stale-upstream fixture does not require a blanket source-admission hold. Java source/configuration/libraries/services and original source documents are unchanged; full source/operator/rated/soak/deployment/whole-unit and production gates remain open.

# Maintenance — browser-test editor errors fixed (1 November 2026)

The six accounting-test diagnostics came from missing Node type declarations and no E2E TypeScript project. Pinned compiler/Node/PNG declarations, explicit noEmit config and automatic npm test/list typechecks now pass. Neighbouring static annotations/DOM types are repaired without changing assertions; actual Playwright executable-AST equivalence and one-case accounting discovery pass. First failures and exact historical source/proof bytes remain retained.

Evidence: `evidence/P14/accounting-typecheck/20261101T045122.139774Z/HANDOFF.md`. Acceptance delta0: **372/507 scoped passes,71Mapsremaining**. No Java or runtime dependency entry changed; no browser/native rerun or production readiness claimed.

# Current continuation — benchmark evidence and source audit accepted (1 November 2026)

**372/507 scoped passes; 33/168 delivery complete; 135 unfinished = 71 Maps + 61 Java/combined + 3 parked language variants.** Closed original **P14-T022 and P15-T029**, acceptance delta **+2**. Actual same-environment HTTP reproduction and controlled40mschange retain raw samples, hashes, limits and failed/passing runs; missing evidence and actual correctness/security failures veto diagnostic eligibility. The complete four-topic source-semantics audit preserves original requests and explicitly keeps source, unsupported control, original performance and national acceptance obligations open.

Handoff: `evidence/acceptance/benchmark-evidence/20261101T042243.776207Z/HANDOFF.md`; current queue: `remaining-71-actions.json` beside it. Shared14gates are reused after fresh exact-current source/artifact hashes, and affected benchmark client/verifier checks pass. No fresh full heavy CI run is claimed. First source-review guard failure and its exact original source bytes remain retained. Java source/configuration/libraries/services and original source documents are unchanged. Full P14/P15 work packages, source/operator/final capacity and production gates remain open.

# Small continuation — benchmark evidence review (31 October 2026)

**Counts unchanged: 370/507 scoped passes; 31/168 delivery complete; 73 Maps procedures remain.** Completed a bounded P14-T022 readiness review: four retained raw load artifacts hash-match and reconcile; exact original criteria, dependencies, existing coverage and missing reproduction/rating checks are recorded. No new acceptance pass, benchmark execution or Java change. Next: implement the reproducible evidence index and missing-evidence/correctness/security rating veto, then finish the original controlled-change procedure.

Review and next steps: `evidence/acceptance/benchmark-readiness/20261031T051852.970531Z/HANDOFF.md`. The completed backup batch and historical evidence remain intact.

# Current continuation — physical backup and recovery accepted (30 October 2026)

**370/507 scoped passes; 31/168 delivery complete; 137 unfinished = 73 Maps + 61 Java/combined + 3 parked language variants.** Closed original **P15-T009, P15-T010 and P15-T013**, acceptance delta **+3**. Actual encrypted physical backup/WAL restore matches all 55 Maps user tables plus saved-path/metadata/ACL reads. Local PITR RPO of 2.36 s and older-fallback RPO of 6.62 s pass the explicit adopted 900 s engineering bound; lost acknowledged writes remain named. Corrupt objects and missing required WAL are refused; full data-recovery/incident timings and native failure logs are retained. No protected product or Java serving is mounted.

Final native proof: `evidence/acceptance/backup-recovery/20261030T142928.537559Z/native-3/report.json`. Shared checks retain the initial command-timeout plus exact-current selective continuation; no fresh fully passing CI run is claimed. Full environment/identity/current-security recovery, actual deployment/source/operator and production gates stay open. The selected acceptance finish check passes; final integrity results are recorded beside the handoff.

Handoff and next priority queue: `evidence/acceptance/backup-recovery/20261030T142928.537559Z/HANDOFF.md` and `remaining-73-actions.json` beside it. Java source, configuration, libraries and services were untouched. Historical entries below retain their states.

# Current continuation — two independent Maps diagnostics accepted (30 October 2026)

**367/507 scoped passes; 28/168 delivery complete; 140 unfinished = 76 Maps + 61 Java/combined + 3 parked language variants.** Closed original **P14-T002 and P14-T008**, acceptance delta **+2**. Complete four-state rendered tile/range/browser/edge/origin accounting and actual open-arrival stall/generator/failure/timeout/cancellation validation pass. The prior original18batch remains7passed/11unfinished and is preserved. Java source, configuration, shared libraries and services were untouched.

Final local probe and exact reviews: `evidence/acceptance/non-java-accounting/20261030T124615.273406Z/probe-4/report.json`. Shared checks retain the initial13/14CIrun plus a passing exact-current serial retry of only3failedracepackages; no fresh full14pass is claimed. Tiny diagnostic fixtures establish no production capacity or source admission. P14whole-unit/ratedload, Java/product, source/corpus and deployment gates remain open;production_ready=false.

Handoff and current wider76Mapsprojection: `evidence/acceptance/non-java-accounting/20261030T124615.273406Z/HANDOFF.md` and `remaining-76-actions.json` beside it. The acceptance finish control passes. Historical evidence and final integrity receipts are retained beside the handoff. Historical entries below retain their states.

# Current continuation — Java handoff and remaining Maps work (30 October 2026)

Java implementation belongs to another agent. **This Maps agent must never change Java source, configuration, libraries or running services.** Detailed handoff: [JAVA-CHANGE-REQUIREMENTS.md](docs/integration/JAVA-CHANGE-REQUIREMENTS.md), with trust/session/route/strength contracts, compatibility/negative tests and required return artifacts. No Java change or runtime operation was performed.

Verified independent Maps work: optional Go terrain HTTP admission/response/footprint/zoom/void/capacity/privacy fences and TypeScript/main-workspace terrain/hillshade controls, separate source-manager lifecycle, style restoration, automatic withdrawal and ordinary map recovery. Final-source Firefoxroot17.325s and Chromiumsubpath48.917s browser cases pass; default application and actual DEM remain unmounted. Final-source all14sharedCIgates pass; exact commands/timings are retained in the current handoff. Existing public viewport test now records10rendererheap samples and framepercentiles in2passing desktop/emulatedAndroidcells, retaining128features/requestbounds. Measuredframep95=83.4/116.7ms does **not** meet33msreference inthisheadlesssoftwareworkload; full adoptedperformance remains open.

Actual existing regional source consistency review checked362,317records/48,045originalPBFpoint/tagmatches and exact parent/derivative/index hashes.64nativeaddressobservations retain22exactsourceIDmatches,10exactemptyresults and32street-onlyqueries without those particularaddressIDs; this is not an independentrelevance score or sourceadmission. Exact review packet, failures, commands and remainingcriteria: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z`.

**Counts unchanged:365/507scoped passes;26/168deliverycomplete;142unfinished=78Maps+61Java/combined+3parkedlanguage. Sameoriginal18batch:7passed/11unfinished;delta0thiscontinuation.** Eightprotectedoriginals still need other-agentJava output plus Mapsproduct/originalvariants;2needactualsource/indexadmission and1independentEnglishcorpus. Twoalsoinclude admittedterrain. These remaining obligations are not all Java-only or missing uploads. Whole-unit/fulloriginal/production acceptance remains open. Current handoff: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/HANDOFF.md`. Historical checkpoints below remain preserved.

# Current continuation — seven of the original18 verified (30 October 2026)

**365/507 scoped passes;26/168deliverycomplete;142unfinished=78Maps+61deferredJava+3parkedlanguage.** This resume closes **P09-T027 and P11-T025**, +2 original procedures; the same original18batch has **7complete/11unfinished**. Actual timezone-aware native restriction boundaries and the full frozen unsupported-time public contract pass; public timed routing stays unavailable. Two real native search indexes prove explicit S1/T2skew, retained selection/detail/endpoint through actual publication and changed/deleted stale-detail refusal.90routinglegality/192HTTPS,1exactChromiumjourney/112credentialfreepublicrequests and all14sharedCIgates pass. Exact current owning binary/source/artifact reuse and all first failures are recorded.

Current handoff: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T061912.386118Z/HANDOFF.md`; reports, receipts and remaining IDs: `completion-summary.json` beside it. Eleven selected originals retain scheduledJava/product, actualsource/index or parkedindependentEnglishcorpus requirements; terrain-present variants remain gated. Existing source and DEM files are received, so no duplicate upload is requested. No Java activation, source admission, national retry, whole-unit or production completion occurred;production_ready=false. Historical entries below retain their checkpoint states.

# Current continuation — five original procedures verified; original 18 unfinished (30 October 2026)

**363/507 scoped passes; 24/168 delivery complete; 144 unfinished = 80 Maps + 61 deferred Java + 3 parked language. This batch adds five original passes: P11-T005, P11-T023, P15-T018, P15-T019 and XC-T009.** Exact native reverse-source checks, active-index candidate kill/ENOSPC/fresh retry, rendered graph/search/both outages and recovery, actual corrupt-object/prior-set rollback, and acknowledged user-state app/source rollback pass within their declared local scopes. Current shared CI passes all 14 gates; source and artifact hashes are audited.

The original 18-target batch remains unfinished: 13 procedures remain. P09-T027 timed routing and P11-T025 full allowed-skew selection/detail/endpoint chain remain independent agent implementation. Eleven retain particular DEM/source, scheduled Java/product or parked independently judged English corpus requirements; they are not all missing source uploads. Existing OSM/postal uploads are received. No duplicate upload, DEM purchase or new host is requested now. The prior host-pressure interruption is historical; subsequent bounded current native/browser/actual-app/CI execution succeeded under unchanged limits.

Current handoff and exact evidence: `evidence/acceptance/next18/20261030T040914.109098Z/HANDOFF.md` and `current-acceptance-summary.json` beside it. Continue the same original targets from `execution/CURRENT-BATCH.json`; do not restart completed procedures. Frozen projections, first failures, original data, seven pre-existing containers and active providers remain preserved. `production_ready=false`; no whole-unit completion, national retry, source admission or Java activation occurred. Earlier checkpoint entries below retain their historical state.

# Current continuation — original18 acceptance checkpoint unfinished (30 October 2026)

**358/507 scoped passes;19/168 delivery complete;149 unfinished =85Maps +61deferredJava +3parkedlanguage. No new original procedure closed; acceptance delta0.** The new delivery contract targets18original IDs in `execution/CURRENT-BATCH.json`. Current search verification passes18nativegroups and all38existingcorpusqueries, with authored locality/address/pond source truth; reverse non-OSM country fallback and empty503 public transport gaps are fixed. Three owned-controller cancellation/failure safety cases and16contractcases pass. These component results are not counted as18procedurepasses.

Current native/browser/actual-application/sharedCI acceptance remains unfinished. Host observations show load above150androughly13GiBswap on16GiBRAM; one bounded fixture retry was cancelled, exactownedresourcesremoved and all7pre-existingcontainerspreserved. Earlier native readiness refusal cause remains unproven. Ten selected originals retain specific source/Java requirements; timedrouting/indexcandidate recovery/allowedsearchskew/nativeobjectrollback remain agent implementation, with no blanket source/staging blocker invented.

Handoff: `evidence/acceptance/next18/20261030T040914.109098Z/HANDOFF.md`; exact current evidence and next commands: `checkpoint-summary.json` beside it. Resume after measuring usable host resources. No Java work, source admission/national retry, production activation, upload deletion or whole-unit completion occurred; `production_ready=false`. Historical entries below remain preserved.

# Current continuation — 18-item compatibility batch completed (30 October 2026)

**358/507 scoped active-core scenarios passed; 19/168 delivery complete; 149 unfinished = 85 Maps + 61 deferred Java + 3 parked language variants.** The connected **18-item** application/schema batch closes original **P13-T014, P13-T020 and P13-T022** in their complete declared local scope. Three independently compiled application/schema versions, actual old/new domain HTTP, five supported typed-client/API combinations across contracts1/2, three unsupported-version refusals, live SQL consumer fences, complete-backfill/drain contract gates and acknowledged user-state application/data rollback all pass. All56user-table hashes survive real DB/process restart. Current configured native graph/tiles/search/postal/browser recovery and all14sharedCIgates pass.

Handoff: `evidence/P13/rolling-applications/20261030T031737.016596Z/HANDOFF.md`; completed work ledger: `work-items.json` beside it. Canonical receipts are `evidence/P13/P13-T014/manifest.json`, `evidence/P13/P13-T020/manifest.json` and `evidence/P13/P13-T022/manifest.json`. Source/command/build hashes, failed attempts and criterion reviews remain retained. The default product admits exact schema31/publiccontract1; reviewed future schema/contract variants are confined fixture builds, not deployment or source admission. No installed migration or active8810provider changed. P13-W05/OG07, Java/private-product integration, source, full deployed W02/W06 and production gates remain open.

Select the next connected dependency-ready group from `remaining-85-actions.json` beside the handoff, starting around18related implementation/verification items where setup and gates can be shared. Batch count is not scenario count or heavy-test concurrency. Historical entries below remain preserved.

# Current continuation — complete active-user backfill acceptance (30 October 2026)

**355/507 scoped active-core scenarios passed; 16/168 delivery complete; 152 unfinished = 88 Maps + 61 deferred Java + 3 parked language variants.** Original **P13-T021** passes: 65,536 actual area-schema scale records plus real drafts, transactional 256-row checkpoints, actual worker kill/fresh-process resume, real area-store concurrent edits, full independent revision/ACL/value oracles, bounded lock refusals and real database/process restart. All 56 user-table hashes survive the related release rollback/restart; seven foundation groups, three distinct backfill groups and all 14 shared CI gates pass. Canonical receipt: `evidence/P13/P13-T021/manifest.json`.

Current handoff: `evidence/P13/active-backfill/20261030T024926.829231Z/HANDOFF.md`. The next connected batch has **18 implementation/verification planning items across P13-T014/T020/T022**, with exact original criteria and dependency edges in `next-batch-18-items.json` beside that handoff. This is planning, not 18 acceptance passes or 18 simultaneous heavy suites. Review exact current owning prerequisites, group related changes and share verification. Application/schema overlap, compatible app rollback, Java/source/deployment/whole-unit gates and `production_ready=false` remain. No installed migration, active 8810 provider or original upload changed; successful owned executables and fixture containers were cleaned. Historical entries below remain preserved.

# Current continuation — complete unsafe-downgrade acceptance (30 October 2026)

**354/507 scoped active-core scenarios passed;15/168 delivery complete;153 unfinished =89 Maps +61 deferred Java +3 parked language variants.** Original **P13-T023** passes: actual compiled startup and operator checks reject the incompatible candidate schema; its compatible application restores native graph/tiles/search/postal through process restart. All56actual user-table hashes, grants/history/paths and publication state survive the refusal and real database restart. Seven native foundation groups, current rendered recovery,13cleanup safety methods and14sharedCIgates pass. Canonical receipt: `evidence/P13/P13-T023/manifest.json`.

Current handoff: `evidence/P13/schema-downgrade/20261030T020808.175839Z/HANDOFF.md`. Next review the related exact P13-T014/T020/T021 application/schema-overlap and active-user backfill criteria; the exact startup gate does not prove rolling compatibility. Remaining89Maps obligations, separate Java/source/deployment/whole-unit gates and `production_ready=false` remain. Successful owned executables/source copies are retired; original data, failed evidence, active8810providers and all7pre-existing containers are preserved. Historical entries below remain unchanged.

# Current continuation — complete feature-inspector acceptance (30 October 2026)

**353/507 scoped active-core scenarios passed;14/168 delivery complete;154 unfinished =90 Maps +61 deferred Java +3 parked language variants.** Original **P06-T021** now passes the complete declared procedure: same-number typed IDs, pinned native map/source details, unknown name/address, deleted/stale states and late-response safety. Final58browsercells, nine native groups/55schemaHTTP, current fixedGoA/Boverlay prerequisite, exact-current independent consumer and14sharedCIgates pass. Canonical receipt: `evidence/P06/scenarios/P06-T021/manifest.json`.

Current handoff: `evidence/P06/inspector-acceptance/20261029T223722.133080Z/HANDOFF.md`. Select the next complete-procedure batch from its90Maps obligations/16candidate pool after exact prerequisite review. Source/Java/physical-device/deployment/whole-unit/production gates stay open; `production_ready=false`. Historical entries below remain preserved.

# Current continuation — complete retention/GC acceptance (30 October 2026)

**352/507 scoped active-core scenarios passed;13/168 delivery complete;155 unfinished =91 Maps +61 deferred Java +3 parked language variants.** Original **P13-T026** now passes its complete declared tiny-native procedure: four real source-pinned graphs, dry/actual cutoff boundaries, active/prior/saved/shared/session protection, actual expired-file removal, rollback, effective capacity, unchanged user/manifest/source bytes and durable database/process restart denial. Canonical review: `evidence/P13/scenarios/P13-T026/manifest.json`.

Batching is now anchored to complete original procedures in `execution/CURRENT-BATCH.json`; component/CI passes cannot finish a delivery batch. Related source work shares affected native gates and one shared 14-gate CI cycle. Lightweight independent inspection can overlap; heavy native/browser suites remain serialized within measured host limits. This does not impose a one-procedure batch limit.

Current receipt/handoff: `evidence/P13/physical-collector/20261029T211824.486562Z/`. Select the next ready complete-procedure batch from its `remaining-91-actions.json`. External live 8810 providers, original uploads, larger/country/analysis/deployed collection and source/Java/production gates remain protected/open. `production_ready=false`. Earlier dated entries below retain their checkpoint history. Final complete integrity checks are recorded beside the current receipt.

# Current execution rule — original acceptance procedure batches (29 October 2026)

The user corrected stopping at prerequisite engineering checkpoints. Persistent
rules are in AGENTS.md and docs/testing/AUTOMATION.md. The active delivery contract
is `execution/CURRENT-BATCH.json`: complete original **P13-T026**, including all
reference accounting, effective capacity, physical collection and the combined
cutoff/rollback procedure. Internal component/CI passes do not finish this batch.
Use `python3 scripts/testing/acceptance_batch.py` at preflight and `--finish`
after canonical review; exit2 explicitly means unfinished. The campaign requires
an affected suite selection or an explicit full-campaign reason. Workflow-only
verification adds no scenario pass;351/507 and all original gates remain unchanged.

# Current continuation — managed retained engines and switch/restart verified (29 October 2026)

The engineering host owns two separately runtime-pinned foreground graph engines.
Sealed source/graph/config bytes stay unchanged; v2 permits only bounded path,
loopback listener and IPC relocation. Shared physical files/executable remain
leased by every child, and host drain starts all children concurrently within the
unchanged40soperator bound. Current compiled tiny DB/map/search/postal composition
passes late abort, cancellation, unpublished refusal, durable switch, prior/current
URLs and same-config restart. Normal drains28.126/28.128s. All14sharedCIgates and the complete final evidence
SHA/stability audit pass; closure is recorded at `evidence/P13/managed-retained-host/20261029T170326.823641Z/`.

Original acceptance counts remain351/507scoped;12/168delivery complete;
156unfinished=92Maps+61deferredJava+3parkedlanguage. Next complete reference
registration/effective capacity/policy-bound physical collector, retaining other
engine/analysis and deployed gates. Existing8810providers remain external/protected;
P13-T026 and production_ready=false remain open.

# Current continuation — composed managed host verified (29 October 2026)

The compiled engineering host now warms the actual tiny database/map/assets/search/postal composition while owning its same-Linux foreground Valhalla child. Late web failure, signal cancellation after native readiness, normal drain and exact restart pass. All 12 graph files retain their hashes; physical locks become free after exact child reap, and publication stays unchanged. Normal shutdowns take 28.933/28.980 seconds. All 14 shared CI gates and three cleanup checks pass; first failures remain. Seven pre-existing containers are preserved; owned fixtures and successful executables are cleaned. Receipt: `evidence/P13/managed-composed-host/20261029T163959.306952Z/completion-summary.json`.

Next: retained/multi-engine managed ownership, then complete source/shared/saved/session/in-flight reference accounting, effective host/container reserve and policy-bound physical collection. Existing 8810 providers remain external/protected. Counts unchanged: 351/507 scoped, 12/168 delivery complete, 156 unfinished = 92 Maps + 61 deferred Java + 3 parked language. P13-T026 and production readiness remain open. Handoff: `evidence/P13/managed-composed-host/20261029T163959.306952Z/HANDOFF.md`.

# Current continuation — managed Valhalla lifetime and live ownership verified (29 October 2026)

Optional engineering managed_graph v1 binds one same-Linux foreground child to exact release/graph/executable pins and all8sealed graph files. Native proof verifies owned socket before/after each successful proof, child exit during a callback and refusal after reap, independent1735mroute, 28.104sdrain, restart and cancelled-drain refusal/reap retry. Host shutdown fences requests with safe correlation and retains cleanup on failure. All14currentCIgates pass; first native library and shared scheduling-oracle failures are retained. Receipt: `evidence/P13/managed-native-host/20261029T153010.853571Z/completion-summary.json`.

Next: full configured DB/map/search managed startup/late-abort and retained/multi-engine ownership, then complete physical/source/shared/saved/session/in-flight references, effective reserve and physical collector. Existing8810providers remain external/protected. Counts unchanged351/507scoped,12/168deliverycomplete,156unfinished=92Maps+61deferredJava+3parkedlanguage. P13-T026/production_ready=false remain. Handoff: `evidence/P13/managed-native-host/20261029T153010.853571Z/HANDOFF.md`.

# Current continuation — bounded operator drain and live publication fence verified (29 October 2026)

Native retirement now has a separate40secondoperator bound; public request limits stay unchanged. A live same-transaction publication guard cancels on connection loss and checkpoints after drain/before close/action. Failed final guard checks retain local retirement fences for explicit retry. Actual tiny DB proof holds a competing publisher for28.003seconds and cancels in0.106secondsafter exact connection termination, with zero subsequent effects.18required native inventories plus existing admitted-lookup/restart and14CIgates pass. First helper/oracle failures and old-pool negative control remain; exact owned fixtures cleaned and7preexistingcontainers preserved. Current summary: `evidence/P13/operator-drain/20261029T145255.724040Z/completion-summary.json`.

Next: explicit configured native host startup/abort/drain/restart, complete physical/source/shared/saved/session/in-flight references, effective reserve and policy-bound collector. Database checkpoints alone do not make filesystem effects atomic with lock loss. Existing8810providers remain external/protected. Counts unchanged351/507scoped,12/168deliverycomplete,156unfinished=92Maps+61deferredJava+3parkedlanguage; P13-T026 and production readiness stay open. Handoff: `evidence/P13/operator-drain/20261029T145255.724040Z/HANDOFF.md`.

# Current continuation — actual tiny Valhalla physical-reader drain verified (29 October 2026)

The pinned native service preserves all8inherited physical file leases through readiness and independent1,735mroute. Under its original28sdrain recipe, exactTERM→reap completes in28.129s, listener disappears and all bytes remain. Current actual proof: evidence/P13/native-engine-readers/20261029T142807.489305Z/report.json. First5sfixture failure retained; exact owned container removed,7preexisting containers preserved and verified successful test binary retired.

Cooperating local lease/durable-crash/poolDrain contracts and14CIgates plus exact-current narrow refresh pass. Configured8810host activation, complete physical/shared/source/saved/session references, collector/effective reserve and deployed acceptance remain unfinished. Counts unchanged351/507scoped,12/168deliverycomplete,156unfinished=92Maps+61deferredJava+3parkedlanguage. Latest checkpoint: evidence/P13/native-reader-leases/20261029T135111.547950Z/HANDOFF.md; production_ready=false.

# Current continuation — physical-reader leases and bounded owned child drain verified (29 October 2026)

Unmounted Go nativelease now fences cooperating physical readers across host handles/processes, survives parent/action crashes and retains failed retirement for explicit retry. Trusted foreground children inherit leases; exact-child Stop waits for reap. Releasepool optional Drain runs before Close/action, preserving failed/cancelled warm fences. TinyG1/G2/shared-file tests and14CIgates plus narrow current test-only refresh pass; retained first failures and negative drain-bypass control remain. `evidence/P13/native-reader-leases/20261029T135111.547950Z/ci-current-binding.json`.

Public8810serving/externally launched providers remain unchanged. Actual Valhalla/Martin/Nominatim/container descriptor/supervisor integration, full physical references, effective reserve and physical collection remain unfinished. Counts stay351/507scoped;156unfinished=92Maps+61deferredJava+3parkedlanguage;12/168deliverycomplete. P13-T026 and production readiness remain open. Current queue/next work: `evidence/P13/native-reader-leases/20261029T135111.547950Z/HANDOFF.md`.

# Current continuation — native inventory roles and operator privacy verified (29 October 2026)

The read-only retention inventory now covers configured regional/country/places/postal source/index roles and protects the actual distinct operator DSN/private connection inputs. Previous-call-path control fails the new preflight contract; corrected overlap refuses before hashing or any connection.18native/restart cases and14CIgates pass, with a later test-only CLI refresh and exact current/native binary hash equality. Existing6second/4096file/256MiB limits stay; actual country configuration explicitly capacity-gates after39.3MB, without deletion. Receipt: `evidence/P13/native-retention-config/20261029T123447.102595Z/completion-summary.json`.

Public8810map/search/routing/PINboundary serving is unchanged and retains its verified component checkpoint below. Scoped counts remain351/507;156unfinished overall=92Maps+61deferredJava+3parkedlanguage;12/168deliverycomplete. Current queue and next ownership/leases/drain/physical-collector work: `evidence/P13/native-retention-config/20261029T123447.102595Z/HANDOFF.md`. Source/terrain/staging/Java-review/production gates stay open.

# Current continuation — selected original PIN boundaries active; malformed-filter procedure closed (29 October 2026)

The approved selected-source boundary lookup is active at8810. A5,594,865-byte metadata index references the original90,323,809-byte GeoJSON without copying/repairing/simplifying geometry. All19,312prior PINgeometry hashes and3,340,177coordinates match. Runtime direct reads pass9geographic source canaries;8current Chromium/Firefox root/subpath postal/common-pin journeys pass, including exactDelhi geometry hash, visible boundary pixels and style reconstruction. Active binary/referenced assets and live20city/PINgeometry/office/release checks pass. Point lookup remains regional and adjacency incomplete; browser limits remain20,000vertices/1MiB. Source/quality/nationaladministrative/production admission is open. Receipt: `evidence/P07/postal-geometry/20261029T111556.295407Z/completion-summary.json`.

P06-T019malformed-filter security now passes its complete declared pinned-fixture procedure:40current public cells,16safeactualtile/metadata query refusals,5current A/B actor cells/native authority checks, and exact-current independent50cell prerequisite reuse. Receipt: `evidence/P06/scenarios/P06-T019/manifest.json`. Counts **351/507scoped active-core passes;156unfinished overall =92Maps+61deferredJava/combined+3parkedlanguage**.12of the original168delivery procedures complete. The frozenMaps93cohort remains historical; current queue is `evidence/acceptance/maps93/filter-review-20261029T113101.377879Z/remaining-92-actions.json`.

Current missing-source inspector feedback also passes four real source/PIN browser cells and14sharedCIgates. The verified binary/referenced assets are active at8810; live20city/PINsource/geometry checks pass. Missing typed IDs and stale links cannot retain a source result/endpoint; ordinary search recovers. Current handoff: `evidence/acceptance/maps93/inspector-gap-20261029T120527.231480Z/HANDOFF.md`.

NativeGC source review identifies remaining agent implementation: managed external-engine ownership/drain, durable native-file leases, full physical references and safe collection/effective reserve. Current local pool fences and inspection-only inventory cannot authorize deletion. Next implement that ownership boundary with tiny ownedG1/G2fixtures and finish remaining declared inspector/filter/terrain gaps where prerequisites exist. Java unchanged/deferred for user review; no staging/deployed/whole-unit or production readiness is claimed.

# Current continuation — country place search and selected PIN directory active (29 October 2026)

The explicitly approved compact alternative is active at8810. It retains311,001original named settlement points in38,113,875bytes; independent source QA verifies20city IDs/names/coordinates. Selected office lookup reuses the original CSV parser for165,627rows/19,586PINs, retaining230invalid coordinate pairs as unavailable and all office statuses unknown. It does not invent postal boundaries or complete country addresses/POIs. Existing Bengaluru address/reverse/nearby services and canonical boundary sample remain.

Full12Chromium/Firefox root/subpath cells pass; after a visual PIN source-label correction, four affected current cells pass. All14sharedCIgates pass with explicit exact-current unaffected reuse and current web rebuild. The active binary, index and every referenced candidate asset match verified bytes. LiveHTTPchecks20cities, independent source office rows, missing boundaries, negative input, regional fallback and stable pin. First sandbox launch, scope-banner, source-text and canonical-temp failures remain.

Current receipt: `evidence/acceptance/maps93/20261029T102726.387626Z/completion-summary.json`. Exact remaining queue: `evidence/acceptance/maps93/20261029T102726.387626Z/remaining-93-actions.json`. Original350/507scoped scenario passes,157unfinished overall and all93Maps procedures remain unchanged; this is a delivered engineering component. Next: selected canonical postal/admin source/resource preflight and original acceptance closure, with full address-search quality/capacity and terrain still open. Java/language sequencing and production_ready=false remain.

# Current continuation — cleanup complete; routing regressions automated (29 October 2026)

The exact user-approved failed32search work was retired:1,444hash/identity-checked
files,34,410,454,910logical bytes, with original upload and all root diagnostics
retained. One Docker restart restored the same seven containers and the same
release/route/search; no new import or automatic cleanup startup. Also retired
79old successful executables, cleared unreferenced caches and shared422exact
duplicates through APFS. Independent preservation checked419current proof
manifests and594unique shared source/target hashes. Current disk observations
and receipts: `evidence/maintenance/disk-and-tests-review/20261029T090829.778026Z/completion-summary.json`.

The exact reported route starts on two OSM service ways tagged access=private;
source IDs1095879532/1313226339 are independently verified. The post-recovery
response is ROUTE_ACCESS_REJECTED, separate from the restart's service failure.
Known typed release failures now have readable routing guidance. A reproducing
model failed before the fix;12affected adapter/release methods pass. Existing
country/functional journeys now cover the exact private origin, preserved stops,
Delhi–Kanyakumari pixels and HTTP-fault/retry. Eight unique Chromium/Firefox
root/subpath cells pass with no skips or automatic retries, using seven newly
successful cells and one exact-current passing cell from a retained failed parent.

Browser scope derives from hashed runtime configuration; selective retries use
the same discovered/executed grep/project inventory. Existing Node models are
now a required14th shared CI gate, and real-country E2E is included in the main
serial Maps93 campaign. All14sharedCIgates pass, including30browser models and14foundation methods;
historical integrity passes. Final metadata results: `evidence/P09/route-recovery-automation/20261029T093428.015249Z/`. Original350/507scoped counts and all93Maps procedures
remain unchanged. Java/source/quality/device/deployment/production gates remain.
Next prepare measured compact national place/separate PIN lookup from selected
source receipts; recovered disk space does not approve another full import.

# Current routing fixes verified — 29 October 2026

Calculate checks availability automatically. Added stops focus the new coordinate
field and explain how to fill or pick the location before calculating. Multi-leg
source-safe retries collect restricted edges across all legs within existing limits.
The owned application was restored after desktop interruptions. All8root/subpath
Chromium/Firefox cases,13sharedCIgates,16original-source/four-mode route cases
and6negativecontracts pass. Final integrity: `evidence/P09/routing-entry-flow/20261029T082300.252635Z/final-integrity/report.json`.
Exact user-added stop coordinates were not supplied; the tested middle point is
an explicit fixture. No national search retry or original acceptance promotion.


# Current continuation — search quota failure retained; route feedback verification (29 October 2026)

The approved India search retries stopped at their19GiBand32GiBdisk quotas.
The32GiBattempt reached place-table clustering after the source scan but did
not produce a usable index/snapshot. Its32.05GiBlogical failed output and all
diagnostics remain. No further native attempt or expansion is authorized.
Existing India display/routing and Bengaluru search remain available at8810.
Current result: `evidence/P04/national-search/20261029T050741.556393Z/retry32-outcome.json`.

The optional source-pinned country-search integration passes affected Go race,
Node and web-build checks. It remains inactive. OSM postcode observations are
separate from official postal-directory/boundary contracts; country search,
restore, source quality and completeness remain unfinished.

The user's exact Bengaluru destination is on a source-mapped private road. The
original pair is refused; an explicit nearby public destination returns3,438m.
The clearer feedback is loaded; all8root/subpath Chromium/Firefox cases and
all13sharedCIgates pass after grouped implementation. First failures remain.

119 obsolete successful-run screenshots were retired (30,418,001logical bytes).
No evidence moved to the phone; MacDroid is ignored at the user's request.
Cleanup startup remains disabled. Original350/507scoped acceptance and all93
Maps procedures are unchanged; Java integration remains deferred.

# Current continuation — country search preflight ready; import decision pending (29 October2026)

Nationwide place/address/PIN search is the chosen next priority. The new read-only Go source/resource preflight, separate original-source native QA tooling,19national model methods and all13sharedCI gates pass. Original OSM/recipe hashes are current. Default32GiBwork+8GiBreserve is short on this disk; a separate19GiBwork candidate passes the actual preflight. Exact proposal/command and first failures: `evidence/P04/national-search/20261029T050741.556393Z`. Explicit search operator question pending; no India search import, restore, serving change, PIN completeness or original scenario pass is claimed. Existing8810India basemap/country routing and Bengaluru search remain.350/507scoped counts/all93Maps unfinished remain unchanged; Java deferred, cleanup startup disabled by user.

# Implementation progress

**29 October 2026 — India routing connected and interstate journey verified:** The existing graph now serves8810via30.1millionoriginal-way source policies, fourmodecapabilities, boundedlong-route handling and a read-only1536MiB/oneCPUprovider. Exact public-road Delhi–Bengaluru route is2,172.32km/17,303vertices/4,160source-checkededges. All16shortsourceAPIcases,8root/subpathChromium/Firefoxjourneys including visible interstate route pixels, native same-pin outage/recovery and13currentCIgates pass. OOM/shape/conditional-policy/old-oracle failures remain retained. Search/PINlookupstilluseBengaluru; national search/postal/admin/terrain/quality and all93originalprocedures remain open.350/507scopedcounts unchanged; Java deferred andcleanupstartupdisabled. [Current results](evidence/P09/country-workspace/20261029T034527.204772Z/result.json).

**29 October 2026 — automatic cleanup startup disabled by the user:** The exact cleanup LaunchAgent was unloaded and its owned startup plist removed. Verification finds no registered job or watcher process. Manual cleanup remains available; no OS permission action or automatic restart is currently requested. Earlier cleanup results remain retained. [Disable receipt](evidence/maintenance/build-watch-disable/20261029T031922.831675Z/report.json).

**29 October 2026 — cleanup and build-completion automation:** Removed disposable caches/dependencies and80old successful unreferenced executables; shared130exact duplicate files while retaining all paths/bytes. Observed recovery3.1GiB, about38GiBfreeafterchecks. All419canonical manifests,25originals,bothcountryroutingattempts,sixexistingcontainersandbothmapsremain; fullrecursiveevidence/plan/contracts/doctor/repositorygatespass.39maintenancechecksandfiveactualnativeevent/cancellationchecks pass. Automation is implemented andtested; LaunchAgent startup awaits the actualmacOS Documents-folder permission, and is not declared enabled. [Cleanup result](evidence/maintenance/unused-data-cleanup/20261029T024944.135340Z/report.json).

**29 October 2026 — approved India routing retry succeeded:** The fresh one-CPU, separate-process build completed in 27.91 minutes, producing 5,595 graph files / 4.66 GiB. Full output integrity and all 16 prepared short original-source routes passed across four cities and four profiles; native exit zero and zero OOM kills. The first failed graph remains preserved. The new graph is inactive; workspace directions still use Bengaluru, and broader legality/coverage/serving integration remains open. Original 93-scenario acceptance/counts are unchanged. [Trial results](evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/result.json).

**29 October 2026 — approved experimental India routing retry running:** Direct human approval received. The fresh oneCPU/two-process native build has started under4GiB RAM,31GiBmonitoredwork,8GiBreserve and90minutes. Original failedgraph and active8810/8830maps remain; liveBengaluru269mroute stillreturns200. Existing16original-source samples will verify a completedrawgraph read-only. No successfulcountrygraph, activation, production or original93scenario pass is yet claimed. [Live command](evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/command.json).

**29 October 2026 — bounded original-source route samples prepared:** Native original-ID filtering replaced the slow full-nodecallbackscan and prepared16four-cityroutecases in19.546s from originalOSMtags/coordinates, with789nodesretained; the600sfailedscan remains. CandidateIDs alonecome fromsealeddisplaytiles, so no display-completeness or native-countryroute acceptance is implied. Fifteenexistingoriginalsourcepointcanaries are reused for search; all14currentengineeringmodels and13sharedCIgates pass. Countryroutingretry stillawaits itsseparatehuman decision, and firstfailedgraph remains preserved. India8810workspace remains available. [Current summary](evidence/P04/national-routing/20261029T003143.088100Z/grouped-engineering-summary.json).

**29 October 2026 — grouped routing/search workers pass shared CI:** All13currentgates pass; tiny searchimport/quota/cancel/restore/parentTERM checks and experimental singleCPU/two-process routing byte-equivalence pass. The firstcountrygraph remains failed at enhancement139/zeroOOMkill, preserved. A concrete fresh retry is ready but awaits its separate decision. The source-only sample correction is running under600s/oneparserworker/unchangednodebound after retained resource/time refusals. India8810workspace/8830preview remain available; original93procedures and350scoped passes remain unchanged. [Current checkpoint](evidence/P04/national-routing/20261029T003143.088100Z/checkpoint.json).

**29 October 2026 — first country routing failure retained; search worker tiny-native verified:** The single approved India attempt wrote4,893initial tiles, then native enhancement segfaulted (exit139, zeroOOMkills) after19.93minutes. Failed17.375GiBoutput and logs remain; exact cause is unknown and no retry/activation has started. Search worker import/quota/native-start cancellation pass; its18,109,542byte snapshot restores into a different PostgreSQL cluster and passes source-backed forward/reverse and query-role denial. Restore-only retries reuse the original snapshot and preserve first harness failures. India8810workspace/8830preview remain available. [Routing outcome](evidence/P04/national-routing/20261029T003143.088100Z/country-first-outcome.json); [search result](evidence/P04/national-search/20261029T010225.531074Z/native-engineering-summary.json). All93original procedures/350scoped passes remain unchanged.

**29 October 2026 — approved India routing attempt running:** The human approved one inactive country graph build under4GiB RAM,2CPUs,32GiB monitored output,8GiB free-space reserve and90minutes. Exact source/recipe/policy/executable pins match; native way parsing has started. The running8810India workspace remains intact. New readonly graph/corpus checks pass five guard methods, four real native profile samples and two negative source/distance cases on the reused tiny graph. The national graph is not yet complete or activated. [Live checkpoint](evidence/P04/national-routing/20261029T003143.088100Z/checkpoint.json).

**29 October 2026 — national routing builder prepared:** Separate source/resource approval, pinned native recipe, bounded Go supervisor and immutable graph-file manifest are implemented. Nine existing tiny basemap controls and the three routing success/quota/cancellation cases pass; four native profiles each return 195 m within independent 190–201 m bounds. Current 13-gate CI inputs verify unchanged. The first fixture failure is retained. The India-sized routing attempt awaits its separate operator decision; the basemap approval does not authorize it. India remains available in the 8810 feature workspace. All 93 original Maps procedures and production acceptance remain open; counts stay 350/507. [Current evidence](evidence/P04/national-routing/20261029T003143.088100Z/engineering-summary.json).

**29 October 2026 — India connected to the feature workspace:** India is the default basemap at[127.0.0.1:8810](http://127.0.0.1:8810/) with ordinary India/Bengaluru selection, full-country coordinate browsing and independently pinned regional services. All8Chromium/Firefox root/subpath journeys and13sharedCI gates pass. Actual country tile bytes match the complete archive index; no country rebuild or native-cap increase. The report-size first failure and exact old proofs are retained. Search/directions/postal remain Bengaluru-limited; national engines/data, all93original procedures and production remain unfinished,350/507scoped counts unchanged. [Current checkpoint](evidence/P13/country-workspace/20261028T160000.460869Z/HANDOFF.md).

**28 October 2026 — India basemap built and locally rendered:** The approved15minute encode correction completed in259.46s using the sealed native features and64MiBSQLite cache. The3.118GiBarchive passes complete decoding of869,854tiles,91,448,696encoded tile-feature instances,15independent source-ID/name/position samples and exact1,816omission lineage. The loopback viewer at[127.0.0.1:8830](http://127.0.0.1:8830/) passes final Chromium India/three-city/Streets/Dark/home journeys with correctOSM attribution; Bengaluru8810 remains. About51.1GiBfree is observed. National routing/search/postal/terrain, geographic quality, all93original Maps procedures and full feature acceptance remain unfinished;350/507scoped passes unchanged, Java unchanged and production_ready=false. Current[handoff](evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/HANDOFF.md).

**28 October 2026 — national disk preflight implemented:** read-only Go planning now separates nullable full-stack estimates from the proposed30GiB preparation target, checks exact plan hashes and real filesystem availability, and always leaves build authority closed. Six new methods and effective13CI gates pass; first metadata-size failure is retained with a focused retry.208redundant optional scenario mirrors are removed from the execution summary while complete canonical hashes/results remain. Available storage remains about11.2GiB; full India has not been built/loaded and all93Maps original procedures remain unfinished (350/507scoped passes). [Current proof](evidence/P04/national-disk-preflight/20261028T113214.314571Z/shared-ci-effective.json); [local India plan](docs/data/LOCAL-INDIA-BUILD.md).

**28 October2026 — full India local objective and93-row grouped engineering:** user selected the current disk after safe cleanup. Public source-ID/filter/stream bounds and stable view links, private reload reauthorization, local retirement fences and saved graph-reference inventory are implemented and scoped verified. Current120browser cells,26models,18release native inventories/restart, existing native-pool chain,36maintenance methods and13CI gates pass;3,828current hashes match. Safe cleanup and exact-byte storage sharing preserve sources/evidence; current free space is about11.1GiB. CompleteIndia has not been built or loaded: national source/terrain review, separate measured worker policy and sufficient space remain open. All93Maps original procedures remain unfinished; counts stay350/507,157remaining (11of168done). Java untouched. [Engineering evidence](evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T064027.929535Z/engineering-summary.json); [local India plan](docs/data/LOCAL-INDIA-BUILD.md).

**28 October 2026 — private Maps adapter and public fixture acceptance:** bounded current-authority private overlays pass20root/subpath browser cells,7affected saved-area regressions and the shared13CI gates. Public seam P06-T003 and safe-link P06-T026 are reviewed complete within their declared pinned fixture scope: **350/507 scoped passes,157unfinished;11of168delivery complete**. Full private Java/session/product acceptance remains open;3language variants are parked and no staging is available. Read-only completed-native output inspection passes10owning groups, with no file deletion or full GC acceptance. [Current evidence](evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T044913.887822Z/private-overlay-engineering.json).

**28 October 2026 — configured native-file inventory verified:** the existing retention CLI now accepts an exact-hash serving configuration and bounded streaming inventory, preserving all shared bundle/role references and refusing private/link/root inputs or insufficient filesystem reserve. All18 native release cases, actual CLI/database/process restart and13 CI gates pass. Docker filesystem availability is explicitly separate from host/quota admission; first failure retained. No files deleted or scenario promoted:348/507 scoped passes,159 unfinished. Java unchanged. [Current record](evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T041537.275051Z/native-file-inventory-engineering.json).

**28October2026 — retention policy and reference planning verified:** user selected1day/at least1previous release set, with active/in-use always protected. The read-only planner and hash-bound maps-db retention command pass18native inventories and actual restart in18.975s; shared13-gate CI and exact-current input/artifact hashes pass. Full native ownership/reference/drain/storage collection stays unfinished, so P13-T026 is not promoted. Java unchanged. Count348/507 scoped core passes;9of168 complete,159unfinished. See [retention engineering record](evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T033036.684410Z/retention-cli-engineering.json).

**28October2026 — independent seam engineering verified:** four native HTTPS tile bytes equal the retained decoded archive; road/polygon128-unit buffers and corner-label coordinates agree. Five root plus45subpath browser cells pass streets/dark continuous seam pixels, one placed corner label and all original independent client regressions. P06-T003 remains unfinished because the public-only consumer does not establish its private-overlay actors. Count348/507;159unfinished. Scope: `evidence/P06/independent-runs/20261028T031014.250175Z/report.json`. Java unchanged.

**28October2026 — ambiguous road review verified:** P10-T019 passes both independently authored parallel-road hypotheses with common noisy anchors at confidence1000, private immutable review provenance, publication prerequisite refusal without effects, exact-match denial and current anonymous enrichment on both roads. All26 native inventories and database/process restart pass in19.341s. First auxiliary count-query failure retained. Count348/507;159unfinished,9 of original168 completed. `evidence/P10/scenarios/P10-T019/manifest.json`. Java remains untouched.

**28October2026 — short endpoint semantics verified:** P09-T020 passes exact identical/near-forward/reverse errors, finite9–13m minimal sub-snap route and explicit short reverse verification limitation on current native graph/coverage. All90 legality cases and normal-route engine-stop/recovery pass. Native campaign28.765s with exact graph reuse; no graph rebuild. Count347/507;160unfinished,8 of delivery168. `evidence/P09/scenarios/P09-T020/manifest.json`.

**28 October2026 — Maps area publication verified:** P08-T027/T029/T031 pass actual restore denial/stale race, exact private/public point sets, distinct-publisher complete area review, separately approved/private metadata, withdrawal and immutable history. Seven publication contracts,10 root/subpath browser cells and database/process restart pass in97.624s. Shared13-gate CI passes. Count346/507;161unfinished (7 of this delivery168). Java code/config/runtime unchanged; proposed requirements remain in `docs/integration/JAVA-CHANGE-REQUIREMENTS.md` for user review.

**28 October2026 — level-separated Maps feature clicks verified:** P10-T015 passes actual source9001/9002 native paths, explicit road/level groups, geometry-intersection negative, current metadata,10 graph-feature point-click browser cells and database/process restart. `evidence/P10/scenarios/P10-T015/manifest.json`. Count343/507;164 unfinished. Java remains after independent Maps and no Java edits are authorized; proposed changes are in `docs/integration/JAVA-CHANGE-REQUIREMENTS.md`.

**28 October2026 — unadmitted extension procedure verified:** XC-T028 passes actual read-only unvalidated file/catalog/release invariance, unavailable feed/capability/direct URL checks and10 root/subpath core/editor browser cells. `evidence/P15/scenarios/XC-T028/manifest.json`. This delivery now has3 complete procedures:342/507 scoped core,165 unfinished. Shared13-gate CI passes. Java scheduling decision, admitted source/DEM, operator/deployment, language and full acceptance gates remain open.

**28 October2026 — hard restrictions versus strongest preference verified:** P10-T050 passes27 prohibited directed-way/profile cases and legal factor0.1 positive on the existing90-case authored native graph, including source/native refusal and exact independent legal walks. `evidence/P10/scenarios/P10-T050/manifest.json`. Delivery now2 passes:341/507 scoped core,166 unfinished; original/full/production gates remain open.

**28 October2026 — accepted repair consent completed:** P08-T014 passes the declared synthetic procedure with independent shape/metric oracles, immutable reason/hash/revision, actual atomic audit/receipt/outbox, failure rollback and10 rendered root/subpath browser cells. Complete current proof: `evidence/P08/scenarios/P08-T014/manifest.json`. This delivery adds1 pass:340/507 scoped core,167 unfinished. Java/private mounting, source/operator/whole-unit and production remain open.

**28 October 2026 — remaining168 plan and first bounded implementation:** [optimized plan](docs/development/REMAINING-168-PLAN.md) and exact168-row delivery ledger saved at `evidence/acceptance/session/20261027T205003.194144Z/ledger.json`. Initial queues distinguish Java, deployed workload/recovery, source/DEM, coverage review, implementation, browser scope, deferred language and final gates. Added an unmounted operator-only generated-payload collector; all17 release inventories, owning race/schema checks and actual database/process restart pass in22.341s. Three first failures remain retained. This is partial GC engineering, not native bundle GC or scenario completion:339/507 passed,168 unfinished; Java unlock and production_ready stayfalse. Current proof: `evidence/P13/releases-native/20261027T210200.435715Z/report.json`. Required8-hour soak cannot be shortened into a quick-session pass.

**28 October 2026 — manual cleanup and scheduler cancellation:** the user canceled
the hourly MapsService cleanup task; the app confirmed deletion. Manual cleanup
removed 83 old successful unreferenced generated executables (1.09 GiB logical;
about 0.44 GiB observed recovery), retaining two opened/protected candidates.
Investigation also found repeated APFS work: audits remembered committed targets
but not their source, so two 200-file passes repeated the same 200 path/hash pairs.
The read-only audit now remembers both; two regressions reproduce the old bug
and all 36 maintenance methods pass. The corrected audit finds nine remaining
groups instead of 900; final guarded apply preserves metadata refusals and
reclaims four exact copies. No required evidence or source upload is deleted.
Receipts and preservation: `evidence/maintenance/manual-prune-review/20261027T202236.644444Z/`.
The maintenance tools remain available manually; no recurring task was recreated.

**27 October 2026 — later storage-growth cleanup:** recovered an observed
15.82 GiB (7.61 to 23.43 GiB free during the pass) by deleting unreferenced
cache entries and sharing 989 exact duplicate generated/evidence files. All
989 target hashes, 25 original datasets and 355 canonical manifests verify;
pre-existing containers and map remain. Phone-preview-checks explains most new
growth (19.80 GiB modified today); its recorder remains unchanged. Additional
66 old build files are audited but removal defers for real test work. Later
concurrent writes can change free space. No acceptance status changes.
Receipt: `evidence/maintenance/storage-growth-review/20261027T135027.615123Z/`.

**28 October2026 — original100 additional scenario procedures complete:** baseline239→339 scoped passes of507 active core;168 unfinished. The same requested100 target is complete. Current native/browser, full13-gate CI, contract/doctor, historical410-proof byte preservation and fresh execution/75-check plan validation pass. Exact final results, retained failures and resume instructions: `evidence/acceptance/session/20261027T093122.960964Z/final-checks.json` and `evidence/acceptance/session/20261027T093122.960964Z/HANDOFF.md`. No Java/source/operator/whole-unit or production acceptance is implied; production_ready remains false.

**27 October 2026 — user-requested storage retirement:** removed 1,386 old
successful generated executables outside current canonical/active references
(17.58 GiB logical; 6.12 GiB observed filesystem recovery). Failed outputs, all
evidence, originals/uploads, latest owner runtimes, pinned tools and active
services remain. Thirty-four maintenance safety methods pass. The map and five
retained containers are available; board/phone were already stopped before this
cleanup. Further existing upkeep defers for active acceptance runners. Exact
review/apply/preservation: `evidence/maintenance/build-retirement-review/20261027T070411.904813Z/`.
No acceptance result or production gate is changed by cleanup.

**27 October 2026 — 100 additional scenario procedures verified:** 239 scoped core passes;268 of507 active core rows remain. Candidate spatial POST/native/cache, metadata lifecycle, public hosting/assets and saved-routing/profile checks pass. Affected Go race checks and the rebuilt regional HTTP/model/dependency-recovery plus five-profile loopback journeys pass. Exact historical/shared integrity is controlled by `evidence/acceptance/session/20261027T053759.450866Z/final-checks.json`; handoff and100new IDs are beside it. The Java integration stage has not started. Source/operator and whole-unit/production acceptance remain open; production_ready staysfalse.

## Core acceptance coverage audit — 27 October 2026

The authorized next-step audit covers all 429 unchecked core scenarios: 715
expected-result paragraphs, 801 preconditions and 471 procedural steps. The
[summary and owner details](docs/testing/acceptance-audit/2026-10-27/summary.md)
link 299 existing test/check blocks in 91 Maps files, scoped evidence, precise
gaps and next actions. Four existing Java test-source candidates are recorded
without claiming a combined Java/Go pass.

Primary next actions: 47 existing-evidence reviews, 105 coverage extensions,
five implementation gaps, 135 Java/product integration waits, 45 source reviews,
16 physical/assistive cases, 61 operator environment cases, one essential
prerequisite, three deferred-language variant rows and 11 final acceptance gates.
The first nine review candidates share two existing source-intake/postal proofs;
their complete selected hash checks pass. No scenario, work package or production
gate is newly passed; 36 future rows and conditional OIDC work remain separate.
Audit-source and omission/false-promotion checks are reusable; no application
regression, data parse or Java deployment is claimed.


## Plan revised to reuse Java identity and gateway — 27 October 2026

The main plan now reuses the supplied Java IdentityService and ApiGateway.
Separate Maps provider/account/OTP/token/session authority and generic gateway
construction are removed from active scope. Maps keeps domain orchestration,
resource grants, publisher approval, protected adapters and combined security/
recovery acceptance. OIDC-only callback work is conditional; the default is the
existing Java OTP/JWT flow through a server-side adapter.

P05-W01–W05 retain their IDs/dependencies and previous proof, and reopen for
revised Java integration. Historical Go/Keycloak passes do not verify the new
path. The maps-first runtime schedule stays in place. No application source or
external Java service/runtime is changed by this planning amendment.

[Revised plan and removed-work ledger](docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md).
Planning structure, diagram syntax, contracts and four existing dashboard race methods pass. The independent audit preserves all original source/scenario/dependency/supplement bytes and all historical proof results. Five P05 packages are reopened for changed acceptance: current open scope is 66 core packages plus eight future packages; 838 checklist entries overlap and are not unique tasks.

Exact baseline, source hashes, test-selection preflight and validation receipts:
`evidence/planning/java-identity-gateway-reuse/20261027T010833.659247Z/`. Earlier totals below are dated history; the tracker and owner
checklists contain current counts.


## Controlled routing analyses — 27 October 2026

The next dependency-ready OG17 batch implements approved isochrone controls in
both native expansion and contour computation. Actual polygon exclusion,
preference behavior, truck-height success/refusal and current withdrawal are
verified. The pinned HMM matcher was observed ignoring exclusions; active
controls remain explicitly unavailable, including direct calls. Unsafe
height-restricted initial expansion now fails before contour certification.

All 19 native analysis groups, the 90-case profile prerequisite and 141 TLS
observations pass. Actual SIGTERM cleans every owned fixture and preserves
pre-existing containers. Current shared and final verification: `evidence/P12/analysis-controls-final/20261027T004903.410789Z/report.json`.
First failures, exact native captures and subsequent source snapshots remain.
This is inactive API engineering; source/DEM/device/identity/operator/full
original and production acceptance remain open.


## Disk space recovered and hourly upkeep enabled — 26 October 2026

Observed free space is now about 29.2 GiB, up from 9.2 GiB. Unreferenced
caches are removed and duplicate generated/evidence copies share APFS storage.
All 1,467 target hashes independently verify; original data, passing/failed
evidence, canonical proof files and running map/board/tunnel remain intact.

The active hourly Codex task runs safe cleanup below 25 GiB, defers for real
build activity or incomplete inspection, and reports only meaningful changes.
A healthy invocation performs no cleanup. Exact policy and evidence:
[Cleanup guide](docs/development/CLEANUP.md), `evidence/maintenance/low-space-review/20261026T172000Z/report.json`.
Original acceptance and production gates remain unchanged.


## Completed checklist steps reconciled — 26 October 2026

Reviewed all 909 unchecked entries against current owner plans/validation,
prerequisite lessons, source/implementation records and retained proof. **62
entries are marked completed**, **43 mixed entries split completed engineering
from remaining requirements**, and **20 repeated historical scope warnings remain
as linked notes**. Current total: **895 checked / 827 unchecked** across 35 owners.
The remaining entries still include 464 original full-scenario rows and 69 open
package headings; full original acceptance is unchanged. Each owner now states
its actual current missing work and completed changed steps cite their proof.

Eight focused Go race methods and three existing Chromium/Firefox/narrow
checklist journeys pass, plus complete decision/proof/preservation, contracts,
repository and whitespace checks. No app code, dataset, scenario procedure,
source/identity/future/production activation or whole-unit acceptance changes.
[Owner-by-owner summary](docs/development/CHECKLIST-RECONCILIATION.md).
Verification: `evidence/planning/checklist-reconciliation/20261026T171641.420963Z/verification/20261026T173924.167749Z/report.json`. Earlier failures are retained.


## Runtime restored and location visibility corrected — 26 October 2026

All five retained MapsService containers are running again. The local map and
board pass readiness; the supervised temporary HTTPS map is now
[Open HTTPS map](https://promised-ppm-hall-struck.trycloudflare.com/). The board and phone guide use the new address.

Locate me now checks the bounded Bengaluru coverage before saying a location is
shown, and brings an in-area marker into view. Five current local browser
profiles, one actual HTTPS iPhone-emulation location check and the complete local
Firefox map/search/routing journey pass. Earlier failures are retained. Source,
physical-device, identity, operator, full-original and production gates remain
open. Exact proof: `evidence/P13/runtime-restoration/20261026T162153.935039Z/closeout.json`.


## Remaining work is visible on the board — 26 October 2026

The earlier “Engineering remaining: 0” card counted ready packages outside the
35-item review and never read owner checklists. It did not mean no unfinished
implementation remained. The board now shows **69 original packages still open**
(61 core, eight future) and **909 unchecked entries across 35 owner checklists**,
with source text/sections/lines and per-owner navigation. Entries include
implementation, validation, repeated gates and historical compound notes; they
are not 909 unique missing features. Reviewed slices remain bounded and original
package headings, statuses, scenarios and dependencies are unchanged.

Eight focused race methods and seven Chromium/Firefox/narrow browser cells pass,
plus strict build/contracts/repository checks; first failures remain retained.
Inactive large view DOM is released and reconstructed from the same snapshot.
Final verifier: `evidence/P03/work-dashboard/20261026T165957.603089Z/report.json`. OG04 and WORK-DASHBOARD.md own exact
coverage/reuse, source hashes, first failures and live replacement receipts.
Original source/device/operator/identity/production and whole-unit gates remain.


## Source receipts, device responsibilities and HTTPS preview — 26 October 2026

Postal data and publisher/distributor information are already provided: Department
of Posts metadata PDF, data.gov.in directory resource identity, human Kaggle
origin and independently matching version-1 bytes. The board shows source review
pending for agent/reviewer applicability/quality checks, with no repeat upload.
OSM administrative candidates are available; broader coverage/political review
remains deferred. Source admission and original acceptance remain open.

The temporary HTTPS map at
https://tomorrow-gazette-cargo-assembly.trycloudflare.com/ passes all five current
Chromium/Firefox/Android-emulated/WebKit-iPhone-emulated/tablet journeys; exact
proof: `evidence/P13/phone-preview-checks/20261026T152707.364258Z/report.json`.
The measured eight-pixel iPhone banner overflow is fixed with a separate banner
layout; strict viewport, asset/hash/MIME/pin assertions stay intact. The address
expires when the preview/tunnel stops and is also shown on the local board.

The board separates agent validation, user/reviewer decisions, operator choices
and deferred identity/corpus work. PHONE-TESTING.md explains Safari web use,
temporary HTTPS tunneling and browser phone/tablet mode. A separate owned preview
uses explicit HTTPS asset/API origins with loopback native dependencies; the local
8810 map and 8820 board remain separate. Emulated browser checks do not close
physical Safari/GPS/VoiceOver gates. Current verification is under
`evidence/P03/source-phone-board/20261026T143650.513292Z/` and its linked receipts.


## Board reflects the 35-package engineering review — 26 October 2026

The live work atlas on http://127.0.0.1:8820/ now shows **35 engineering scopes
complete**, **0 ready independent engineering items**, and **35 awaiting full
acceptance gates**. Each reviewed item exposes its current result, remaining
requirements and final verification. Original status, dependencies, scenario
results and source/device/operator/identity/production gates remain unchanged.
Six focused race methods and all three Chromium/Firefox/narrow browser cells pass;
source-only review edits refresh the cache and invalid completion records refuse.
Current proof: `evidence/P03/work-dashboard/20261026T123952.405426Z/report.json`.
The updated listener/assets/counts and retained map readiness are checked in
`evidence/P03/work-dashboard-review/20261026T123706.640352Z/`.


## 35-ready-package engineering review — 26 October 2026

The exact 35 “Can progress” packages have been assessed against current owning
source/evidence. Five independent engineering advances are verified: durable
publication/generation retention and named bundle reconstruction; complete bounded
native SDK catalogue enumeration/import; conservative source/native compiler
eligibility; single closed physical-edge browser save/reload; and actual current/
prior public binaries with their exact browser builds at root/subpath.

The final shared gate passes **237 top-level Go race methods**, eight lifecycle
and five packaging cases. The selected current/prior matrix has eight rendered
cells, closed-edge four and ordinary road/editor eight; complete native/store/
restart assertions remain separate from browser proof. First compiler, fixture,
cancellation, browser-launch and source-drift attempts are retained. Current
coordination and final receipt: execution `ready_35_engineering`.

[Every-package result and remaining gates](docs/development/READY-35-ENGINEERING-REVIEW.md)
and the updated maps completion review retain source/DEM/geographic admission,
reviewed corpus, physical/assistive devices, deferred private identity, national/
operator resources, physical artifact GC and the full deployed version/backfill/
rollback matrix. **No original package/scenario is newly marked complete** and
identity/production remain gated. The cleanup audit refused the intentional
dashboard job supervisor (PID 79753); no cache/data/runtime was removed by that
attempt. Its script/cwd were inspected and the active dashboard was retained.
The original two source documents, uploads, evidence and active releases remain.


## Work dependency dashboard — verified supporting tooling (26 October 2026)

The read-only local work atlas is available at http://127.0.0.1:8820/. It includes
all 104 main-plan work packages, 545 original scenarios, 52 requested features,
37 requirements and 35 owners, including inactive future extensions. Exact
original dependencies, maps-only overrides, transitive external gates, recorded
verified scope, remaining acceptance, owner records and proof links stay distinct.
The source/production/identity gates and supplemental plan remain unchanged.

Registered jobs show explicit session ownership and fresh supervisor heartbeats;
Codex chat status is an explicitly dated app snapshot of up to 50 recent chats
plus pinned chats. Unknown process/session association and unavailable process
inventory are explicit. The UI cannot launch/cancel work or mutate the plan.

Five focused Go race tests, pinned TypeScript, Chromium/Firefox desktop and a
Chromium narrow viewport, contracts-check and repository guard pass. First
compiler, restricted-browser/supervision and accessible-name failures remain
separate. The first sandbox test listener is retired by exact executable/port
ownership; the working map on 8810 and intentional dashboard on 8820 remain.
Current receipt: `evidence/P03/work-dashboard/20261026T100248.367287Z/report.json`.
Usage, coverage/reuse decision and limits: `docs/development/WORK-DASHBOARD.md`.
No original acceptance is newly passed; next maps work remains the recorded
completion review and dependency-ready engineering.

## Functional Bengaluru application — nine-item batch verified (26 October 2026)

The normal Go server and ordinary browser workspace now compose the existing real
Bengaluru pilot into one functional local application at http://127.0.0.1:8810/.
All nine items are verified in scope: regional startup/rendering/search/directions,
search-to-route and waypoint/cancellation, canonical feature inspection, selected
partial postal data, persistent lifecycle/recovery and combined browser checks.
All 60 tiles retain original OSM references into 362,317 canonical records. Four
travel modes pass three source canaries each. Chromium/Firefox at root/subpath,
native outages/recovery, same-pin restart, models and focused race pass in
`evidence/P13/regional-functional/20261026T090727.498251Z/report.json`.

Directions expose one verified primary route; native alternatives remain explicit
unavailable after a retained pedestrian alternate proof failure. Postal coverage
is incomplete; source rights/admission, approved geography/coastline/DEM, national
capacity, private/identity/device/operator/production and whole-unit gates remain
open. The development rectangle is not citywide or India-wide coverage. No source
or production release is admitted. Nine items per future batch; functional maps
first. OG07 and `docs/development/REGIONAL-FUNCTIONAL-BATCH.md` own exact scope,
commands, retained failures and shared/final receipt pointers.

## Host slowdown and post-test cleanup — verified bounded fixes (26 October 2026)

The host audit observed 97% disk usage (~13 GiB free), ~19 GiB swap on 16 GiB
RAM, active Food Delivery Java jobs and two 41-hour orphaned MapsService controls
fixtures. The user explicitly left Food Delivery running. No MapsService
application request-path CPU leak is established by these observations.

Controls/hygiene runners now use owned process-group cancellation and fixture
teardown; attempted hygiene resource ownership is registered before Docker can
create it. Successful verified hygiene exports are deleted automatically, with
their hashes/inspection/logs retained. The idle cleaner preserves individual
proof-referenced cache files while clearing unrelated cache entries and can
remove exact old successful unused exports and verified private test orphans.

The main cleanup removes 86 successful exports, ten schema dependency installs,
unreferenced cache entries, two orphaned containers/their anonymous test volume
and three unused old project images. Disposable filesystem allocation totals
~8.8 GiB; actual host free-space changes also include continuing external work
and swap. Samples reach 30–31 GiB free and ~11–12 GiB swap; values continue to
vary while Food Delivery runs. Three intentional map preview containers remain.

Seventeen maintenance and ten foundation methods pass, including actual TERM/
finally child teardown. The five-case native hygiene inventory passes on final
source, with GOMAXPROCS=2 and its export absent. Contract checks, original source/
upload/protected-cache preservation and 151 unchanged recorded manifest files
pass. Failed exports and earlier failures remain. Final receipt and exact commands:
`evidence/maintenance/performance-review/20261026T061650.488330Z/report.json`.
OG04 whole-unit, application/native-source/India/device/operator/production
acceptance and the maps-first stage remain unchanged.

## Current combined session — native/shared checks and canonical reconciliation verified (26 October 2026)

The shared batch connects catalogue dispatch to the bounded native builder and
actual graph-review queue, with distributed session claims, current original
actor/generation fences, deterministic plan/evidence receipts, cancellation and
actual database/process restart replay. The public configured host exposes
release-pinned analyses and supports prior/current compiled process overlap.
Approved typed exclusion/preference/vehicle policies now reach native directions
and matrices through the existing opaque compiler and pinned protobuf bindings.
Current withdrawal and pinned in-flight policy tests pass. Matching/isochrones
explicitly refuse essential rules they cannot enforce.

The distinct 25-by-25 matrix measures **1.69 seconds** with the same exact hashes,
source access and whole-path checks on a shared read-only Linux graph volume.
This is the declared tiny fixture/storage configuration, not national capacity.
Host-bind measurements and the unchanged-deadline timeout remain separate.
Native/focused/catalogue/rebinding aggregate:
`evidence/P13/combined-integration-runs/20261026T042849.422181Z/report.json`.
Root/subpath Chromium/Firefox, prior/current binaries, shared CI, eight lifecycle and five packaging cases pass. All 150 canonical proofs reconcile with exact historical bytes retained. The final integrity receipt is linked from execution state and controls the metadata gate.

The human's earlier Kaggle origin input was already provided. A new public
version-1 ZIP member independently matches the exact original upload SHA-256;
see OG02's kaggle-version-byte-confirmation-2026-10-26.md. No repeat upload or
origin explanation is needed. Upstream terms/effective-date and full technical/
geographic quality review remain separate. No source is admitted.

Distributed release retention/reconstruction, complete product upgrade/migration
acceptance, approved coverage/DEM/coastline, national budgets/builds and full
original/unit/India/device/operator/production gates remain open. Identity and
private product work stay deferred. No whole-unit completion is claimed.


## Current checkpoint — reviewed 64 small jobs (26 October 2026)

All 64 preparation jobs are reviewed: 60 patch jobs integrated with corrections,
two implementation findings resolved, one configuration review verified and one
already covered. Browser source IDs now match the existing 19-digit discovery
contract; release context decoding/identity failures emit safe correlated logs.
The original proposals, corrected fixtures and first postal Node import failure
are preserved. No unique original assertion or acceptance gate was relaxed.

Current combined models pass **43/43**; existing Chromium/Firefox workspace
journeys pass **8/8** across root/subpath. Shared CI, eight lifecycle and five
packaging cases pass. Exact commands and current/historical scope are retained
in `evidence/planning/small-agent-64-integration/20261026T025439.802214Z`; execution `small_agent_64_integration`
records final canonical reconciliation. Earlier native results are not rerun or
promoted. Original sources, uploads, releases, resources, dependencies and full
scenario states remain preserved. Source/India/device/operator/production and
whole-unit gates remain open; identity/private work stays deferred.


## Current checkpoint — selected postal adapter and actual catalogue review (26 October 2026)

The Go postal adapter now reuses the verified selected boundary sample and scans
the separate office CSV once: nine boundaries/14 parts and 81 matching offices
stage inactive with exact source geometry/properties, unknown status and explicit
derived-parent hashes. No held polygon dataset is parsed. Coverage remains a
synthetic engineering fixture.

The catalogue now has an actual graph-review bridge with candidate/target/proof/
decision pins, current authority/admission checks before effects and replay, held
subject locks and exact catalogue state after database/process restart. Resolution
does not admit or publish a bundle. Eleven postal/eighteen graph native inventories,
222 Go race methods, eight lifecycle and five packaging cases pass. All 18 uploads
remain intact; first fixture/oracle/wrapper failures are retained.

Reusable commands: `make postal-source-test`, `make catalogue-upgrade-test`.
Canonical/final status: execution `postal_source_catalogue_review` and its
final-evidence key; exact implementation/coverage belongs to OG06/OG07/OG18.
Source/version/rights/quality and approved coverage, coastline/cartography, national
build/India/operator/device/production/full original/whole-unit gates remain open.
Authenticated publisher UI and private identity remain deferred; P13-W02/W06 keep
their original admitted-source dependencies. No new upload or human action is due.


## Current checkpoint — public postal/source detail and actual region (26 October 2026)

The normal configured public map now includes postal exploration and canonical source-feature detail under the same immutable graph/tile/search/postal pin. PIN/coordinate dispatch, binary-exact bounded read-model/graph binding, live drift/admission/quota/descriptor guards and explicit unavailable states preserve read-only isolation. Opaque postal pagination survives actual process restart through a purpose-derived persistent private signing key. Four Chromium/Firefox root/subpath native journeys, 753 credential-free public requests, current selected synthetic/foundation checks, race CI, eight lifecycle and five packaging cases pass. First browser-launch failure remains separate.

A separate actual Bengaluru pilot (12,035,420 bytes; 1,676,914 elements) passes native tiles/routing/search, three source route and POI canaries, complete 60-tile decoding and fresh search-dump restore. Native tile/routing measurements are 30.096/14.906 seconds; search reaches readiness in 121.854 seconds. First wrapper failure and exact completed-build reuse remain distinct. Outputs stay inactive; durable worker source policies are unchanged.

Source research is reopened and completed with unresolved exact-version postal provenance/terms/quality. Current primary-source snapshots and the official directory download's HTTP 403 are retained; no restriction is bypassed and no production source is admitted. Exact remaining publisher/version evidence is documented in OG02 HumanResponsibility. All prior uploads/original documents/releases/resources and original scenario states remain preserved.

Canonical/final status: execution public_postal_composition / public_postal_composition_final_evidence; see OG07, OG06 and OG02 records. Next continue dependency-ready publishing/upgrade-review and real-source adapter engineering. National/coastline/cartography/India/source/operator/device/production/full original/whole-unit gates remain open; identity/private work stays deferred.


## Current checkpoint — combined search jobs and larger builds (25 October 2026)

Durable native Nominatim jobs now reuse the existing bounded Go job runner with
separate PostgreSQL scratch, exact source/recipe/binary pins, actual import kill
and fresh-attempt recovery, immutable retries and native dump/canary/restore QA.
One combined batch also measures larger synthetic routing, tile and search jobs.

All **60** native inventories pass. Larger routing uses **269,400 elements** and
independent three-route oracles; larger tiles use **672 elements / 257 tiles /
163,840 archive bytes** with all 16 independent geometry oracles; larger search
uses **12,100 places**, exact native canaries and new-cluster restore. Peaks are
**344,375,296 / 182,788,096 / 459,137,024 bytes** under their declared one-CPU
budgets. Search dumps retain separate actual hashes; no raw dump equality claim.
The rejected 36-copy dense archive, initial source/ownership/quota failures and
first shared routing-test failure remain separately retained.

Current **216-method** Go race CI, **eight** lifecycle and **five** packaging cases
pass. All **18** retained uploads/acquired files match prior hashes. Native tests
share exact verified compiled prerequisites and reuse only current immutable
reports; mutable attempts/databases remain isolated. Reusable command:
`make search-scale-jobs-test`. See OG06 and execution `native_search_scale_batch`
/ `native_search_scale_batch_final_evidence` for canonical/final outcomes.

Next inspect dependency-ready public postal/canonical-feature product composition.
Actual regional/national capacity, source/cartographic/publication/India/operator/
device/production/full original/whole-unit gates remain open. Identity/private
work and source follow-up stay deferred; no new upload is required.

## Current checkpoint — four-item native tile job batch (25 October 2026)

The existing Go engine-job runner now also builds inactive Planetiler candidates
from verified regional PBF inputs with fixed Java/profile/schema/classpath pins.
The batch verifies bounded build, actual process recovery, immutable retry/failure
controls and every decoded tile against the existing independent basemap oracle.

All **11** tile inventories pass in **79.445 s**. Fresh/recovered archives each
contain **29 tiles / 36,864 bytes** with identical decoded semantics; peak worker
memory is **179,859,456 bytes** under **1.5 GiB/one CPU**. All **nine** original
Valhalla inventories, current **215-method** Go race CI, **eight** lifecycle and
**five** packaging cases pass. Earlier native quota and shared/focused deadline
failures remain separately retained; no assertion or timeout was weakened.

The user's disk cleanup reclaims duplicate storage for **1,103** generated files,
deletes the unreferenced npm cache and **eight** old unused build images. About
**27 GiB** is free. Independent checks preserve exact reclaimed file hashes,
all **150** prior canonical manifests, original documents, active preview paths
and **18** uploads/acquired files. Existing tools/resources and other projects
remain preserved; no global prune runs. See OG06 and execution `native_tile_jobs`
/ `native_tile_jobs_final_evidence` for canonical/final status and cleanup receipts.
Reusable command: `make tile-jobs-test`.

Next: bounded Nominatim search-index jobs using its separate PostgreSQL lifecycle.
Larger tile/search builds, source/national/operator/cartography/publication/India/
device/production/full original/whole-unit gates remain open. Native output seals
are not source/cartographic admission. Identity/private work and source follow-up
stay deferred; no new upload is required.


## Current checkpoint — four-item regional engine batch (25 October 2026)

The existing native-job harness now verifies four related items together: a
connected regional synthetic build, actual native kill/recovery and immutable
graph integrity, native deadline/quota refusal with strict retry pins, and three
independent routes across the completed graph. One prepared input and the same
verified compiled workers serve the entire batch; mutable jobs remain isolated.

All **11** native inventories pass in **53.452 s** on **150,080 elements / 99,904
road segments / 199,808 references / 4,599,325 PBF bytes**. Recovered/fresh builds
take **11.558/10.999 s** and preserve exact graph bytes. East/north/diagonal routes
return **24,306 / 24,753 / 49,059 m** within independent geometry bounds. Peak
worker memory is **267,878,400 bytes** under **768 MiB/one CPU**. Native deadline
and disk-accounting refusals retain inactive failed attempts; the disk guard has
measured polling overshoot and is not a filesystem reservation.

The combined shared pass reuses exact-current **214-method** Go race CI, **eight**
lifecycle and **five** packaging cases after source/artifact verification. This is
reuse, not a new execution of those tests. All **18** uploads/acquired files match
prior hashes. The first reuse-reader failure and negative reuse controls remain
separate. See OG06 and execution `native_engine_regional_batch` /
`native_engine_regional_batch_final_evidence` for canonical/final status.
Reusable command: `make engine-regional-jobs-test`.

Next inspect native tile/search job adapters and group four dependency-ready
items before shared validation. One synthetic grid does not establish actual
regional/national capacity, source/India coverage, publication, operator/device/
production/full original/whole-unit acceptance. No national build or browser
journey ran; identity/private work and source follow-up remain deferred. No new
upload is required.


## Current checkpoint — bounded native engine jobs (25 October 2026)

The new Go `maps-engine-build` worker consumes verified regional PBF inputs and
runs hash-pinned Valhalla tools into separate inactive attempt directories.
Durable checksummed events and exact native-output seals support recovery:
interrupted native builds retain their partial attempt and rebuild in a new one;
completed builds and retries reuse verified bytes. Workspace locks remain held
by executing native children. Deadlines, cancellation, input/policy/engine pins,
file/disk/attempt limits and safe correlated diagnostics preserve isolation.

Nine native inventories pass in **18.098 s**, including an observed native child
and actual container/cgroup kill, attempt-2 recovery, exact fresh/resumed graph
bytes, completed retry, corruption/identity/no-clobber refusals, an independent
**1,735 m** route and actual **8 KiB** tmpfs exhaustion. Maximum observed worker
peak is **55,750,656 bytes** under **768 MiB/one CPU** on the tiny synthetic network.
Current **214** Go race methods (43.069 s), **eight** lifecycle and **five** packaging
cases pass. All first fixture/race/teardown/control failures remain separate;
compiled focused prerequisites are reused only after exact source/binary/log
verification. All **18** retained uploads/acquired files match prior hashes.
See OG06 and execution `native_engine_jobs` / `native_engine_jobs_final_evidence`
for canonical/final status. Reusable command: `make engine-jobs-test`.

Next: measure regional-size Valhalla builds, then inspect native tile/search job
adapters. Current measurements cover the tiny native job only; recovery does not
resume Valhalla's internal stages. National/source/operator admission, coastline/
cartography/publication, India/device/production/full original/whole-unit gates
remain open. No national build or browser journey ran. Identity/private work and
source follow-up stay deferred; no new upload is required.


## Current checkpoint — regional inactive PostGIS staging (25 October 2026)

The Go staging worker streams verified regional projection files into separate
inactive PostGIS candidates. Bounded SQL chunks commit features and row/offset/
prefix checkpoints atomically. Killed workers resume; completed retries preserve
rows, and incomplete candidates remain hidden from completed technical reads.
Quotas, invalid geometry, timeout/cancellation, safe logs and ingest-only grants
retain source and serving isolation. Original small store limits remain.

Seven native/restart inventories pass in **88.715 s**, with **120,002** exact
features per fresh/resumed candidate, independent geometry/Unicode/grade checks,
actual Bengaluru coordinates and exact payload/geometry after database restart.
Client peak is **121,151,488 bytes** under **256 MiB/one CPU**. Six database
inventories at 27 migrations, nine small native groups/20 commands, **207** Go
race methods, **eight** lifecycle and **five** packaging cases pass. The first
fixture-count failure and overlapping-container preservation refusal remain
separate; the serialized small-input retry passes. See OG06's implementation
record and execution `osm_regional_staging` for canonical/final status.

Next: resumable native engine build jobs under measured regional budgets.
National/source/operator admission, coastline/full basemap, publication, India/
device/production/full original/whole-unit gates remain open. Storage accounting
is not a filesystem reservation. No national import/build or new browser journey
ran; identity/private work and source follow-up stay deferred. No upload required.


## Current checkpoint — regional owned-feature projection (25 October 2026)

The Go regional worker now projects owned public features through a disk coordinate
index and a checkpointed second PBF pass. It reuses the small adapter's exact
feature/config policy, verifies prepared inputs before mutation and completion,
and retains immutable IDs, Unicode, ordered geometry and unsupported relations.
Combined disk budgets, process ownership, cancellation, no-clobber retry and safe
correlated failures preserve inactive outputs.

Seven existing preparation and seven new native projection inventories pass in
**45.574 s**, including **120,002** independent feature/geometry checks, an actual
process kill after **8,000** committed features, exact fresh/resumed output,
retained Bengaluru coordinates and actual ENOSPC. Maximum worker peak is
**88,104,960 bytes** under **256 MiB/one CPU**. See [OG06's record](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#regional-disk-backed-owned-feature-projection--25-october-2026-in-progress)
and execution `osm_owned_projection` / `osm_owned_projection_final_evidence`
for current canonical/final status. Nine existing small native groups/20 commands,
current **204-method** Go race CI, **eight** lifecycle and **five** packaging cases
pass. First HTTP-deadline/whole-race-command timeout attempts and the unchanged
focused/fresh bounded-concurrency passes remain separately retained.

Next: large inactive PostGIS staging and resumable native engine build jobs under
measured regional budgets. Source/national/operator admission, coastline/full
basemap, India/publication/device/production/full original/whole-unit gates remain
open. No national import/build ran; identity/private work and source follow-up
stay deferred. No new human upload is required.


## Current checkpoint — regional streaming PBF preparation verified (25 October 2026)

The separate Go `maps-osm-stream` worker now snapshots reference-complete PBF
to disk, builds sorted disk ID indices and checks forward/cyclic references with
bounded memory. Exact source/manifest/budget pins, fsynced block checkpoints,
exclusive process ownership and safe failure logs support killed-process resume.
Completed retries preserve exact artifacts; only verified scratch tails truncate.

Seven native groups pass in **17.107 s** on an independently encoded
**3,326,383-byte / 120,002-element / 80,004-reference** regional fixture. Fresh/
resumed runs take **3.943/3.836 s**; maximum measured worker peak is
**33,910,784 bytes** under a **256 MiB / one CPU** cap. The actual Bengaluru
derivative/parent and actual tmpfs ENOSPC refusal pass. Nine existing OSM native
groups / 20 commands and current CI / eight lifecycle / five packaging gates
pass. First compile/corruption-control failures and superseded passes are retained.
See [OG06's record](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#regional-streaming-pbf-build-inputs--25-october-2026-in-progress).
Canonical/final status is linked by execution `osm_pbf_stream_preparation` /
`osm_pbf_stream_preparation_final_evidence`.

This completes regional reference-complete native **build-input preparation**.
The original small PostGIS adapter/store limits remain unchanged. Next integrate
disk-backed owned-feature projection/staging and resumable native engine build
jobs under measured regional budgets. Source admission and the national operator
gate precede national source use/build; no national import/build ran. Coastline/
full basemap, national tiles/search/graphs, publication, India/device/operator/
production/full original/whole-unit acceptance remain open. Source follow-up and
identity/private work stay deferred; no immediate human upload is needed.


## Current checkpoint — bounded actual PBF preparation verified (25 October 2026)

The Go OSM preparation command now decodes actual PBF snapshots through the
existing inactive validation/projection/store contracts. Original PBF, decoded
XML and source/parent manifests retain separate hashes and roles. Checked
raw/zlib framing, dense/ordinary nodes, exact integer-scale coordinates,
reference/Unicode/topology preservation, cancellation, safe correlated logs and
atomic refusals pass. Original XML/default behavior and migrations are unchanged.

All **nine** native inventories / **20** command invocations pass, including an
independently extracted actual Bengaluru road and its **20** ordered nodes.
Focused race takes **4.842 s** and native integration **0.735 s**. Current
**196** ordinary Go race methods, **eight** lifecycle and **five** packaging cases
pass. First compile/test/coordinate/manifest/recording failures and superseded
passes remain separate. See [OG06's record](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#actual-pbf-preparation-adapter--25-october-2026).
Canonical/final status is linked by execution `osm_pbf_preparation` /
`osm_pbf_preparation_final_evidence`.

This completes the bounded PBF **format adapter**, not national ingestion. Its
unchanged **1 MiB / 1,000-element** limits cannot accept the **1.71 GB** India
file. Next: implement disk-backed/streaming large-PBF preparation and resumable
build inputs under measured regional budgets. Full cartography/coastline,
national tile/search/graph builds, actual-source admission, publication,
India/operator/device/production/full original/whole-unit gates remain open.
No national import/build or source admission ran. Parked source follow-up and
identity/private work remain deferred; no new upload is required.



## Current checkpoint — configured public maps startup verified (25 October 2026)

The normal `maps-release` Go process now reconstructs the durable admitted active
set, verifies exact descriptors and existing native graph/tile/search adapters,
and serves the ordinary browser build through runtime discovery. Missing
publication or mismatched descriptors refuse before a listener opens. Actual
process restart preserves publication; runtime admission revocation gates every
service. A temporary discovery outage recovers through rendered Check again.
Configuration is explicitly synthetic engineering only; production mode refuses.

Four live Chromium/Firefox root/subpath journeys pass in **71.557 s** and
**68.896 s**, with **380** public requests carrying zero credentials. Five public
model methods, focused race/compile/vet, two existing synthetic workspace journeys,
**28** unconfigured foundation checks and current local CI/**eight** lifecycle/
**five** packaging cases pass. First compile/namespace/key/Chromium launch failures
and superseded passes remain separate. See [OG07's record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-configured-public-startup-preflight--25-october-2026).
Canonical/final status is linked by execution `release_startup` /
`release_startup_final_evidence`; original sources/scenarios/uploads/resources
and historical proofs retain their scope.

Next inspect public postal composition and canonical feature/source references
against exact prerequisites. Real source/production activation, build/catalogue/
verifier workers, typed-control serving, old-engine replay, distributed recovery,
India/operator/device/full original/whole-unit acceptance remain open. Identity/
session/private integration and further source/corpus/language stay deferred.
No original scenario is promoted and no new human upload is required.


## Current checkpoint — native graph-upgrade integration verified (25 October 2026)

Two actual tiny engine-built graphs now drive the existing durable review queue
through verified native catalogues and exact graph/profile descriptors. Compatible
curved splits require explicit acceptance; changed interiors refuse and quarantine
without moving metadata. Current engines, release/admission/profile/catalogue pins
and related-road authority gate effects and retries. Explicit metadata correction
creates a private draft. Exact section/native saved-path/metadata history and three
queue decisions recover after actual database/process restart and physical G1
engine retirement; history and owner cancellation remain available.

All **17** owning native inventories pass in **48.706 seconds**, plus focused
race/compile/vet, current **192** Go race methods, **eight** lifecycle and **five**
packaging cases. First unsorted-source build and separate response-ordering/worker
grant failures remain retained. [Verification](evidence/P13/native-upgrade-verification/20261025T063641.546048Z/report.json).
Canonical/final status is linked by execution `native_graph_upgrade` /
`native_graph_upgrade_final_evidence`; see [OG07's record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md).

This completes the bounded native integration, not general graph enumeration,
source admission or old-engine replay. Next inspect normal product startup/public
release activation against exact prerequisites. Product/authenticated review,
catalogue workers/verifier, distributed retention/recovery, source/India/operator/
device/production/full original/whole-unit gates remain open; identity/session and
further source/corpus/language remain deferred. No original scenario is promoted.

## Current checkpoint — complete road metadata history restart recovery (25 October 2026)

The existing recorder now captures every bounded history page with independent
head and SQL-count checks. Four unchanged Chromium/Firefox root/subpath UI
pagination journeys pass; each separate fixture then recovers **44 records,
86 immutable revisions and 46 pages** after actual database/process restart,
including both oldest pages. Exact raw values, reasons, timestamps, terminal
cursors and private HTTP headers are retained. Current record/section/road read
grants independently gate saved cursors and oldest snapshots.

The root and subpath runtime compositions take **70.659 s** and **73.759 s**;
28 owning native groups pass per prefix. The first sandbox Chromium launch
failure and distinct host retry remain separate. Application/runtime, UI and
deadlines are unchanged. See [OG19's record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md#complete-history-page-restart-recovery--25-october-2026-in-progress)
and execution `road_history_recovery` / `road_history_recovery_final_evidence`
for current shared CI/lifecycle/packaging, canonical and final integrity status.

Source review corrects the preceding checkpoint's “saved-path history-page”
wording: this paging gap belonged to road metadata; saved paths already retain
exact revision recovery. Next inspect broader native catalogue/correction and
product integration against exact prerequisites. Post-restart rendered UI,
default activation, postal/private/identity, source/India/distributed/operator/
device/production/full original/whole-unit gates remain open; further source/
corpus/language stays deferred. No original scenario status is promoted.


## Current checkpoint — bounded live native workspace rendering verified (25 October 2026)

The opt-in React workspace now renders actual tiny Martin MVT/assets/glyphs/
sprites, restored Nominatim/PostGIS search/detail and profile-certified Valhalla
directions through one immutable release pin. **Four** Chromium/Firefox checks
pass at root and subpath, including actual controls, street pixels, style/Retry,
three-service revocation and recovery. All **376** observed public live requests
omit credentials. The root and subpath runs take **53.649 s** and **46.912 s**;
the first host-ingress timeout remains separately retained and corrected.

Both existing synthetic switch/expiry journeys, focused race/compile/vet,
**191** ordinary Go race methods, **eight** lifecycle and **five** packaging cases
pass. All **236** application runtime files remain unchanged. The
[recording](evidence/P13/live-workspace-recording/20261025T051815.012923Z/report.json)
passes **98** test/documentation source continuations while preserving all
**150** original canonical proofs, executed sources and scenario statuses.
The wrong-path refusal, no-write rehearsal and stopped timestamp-bookkeeping
attempt remain distinct. Independent final plan/execution/contracts/preservation
[verification](evidence/P13/live-workspace-final-checks/20261025T052239.124617Z/report.json) passes all 150 canonical closures and plan/execution/contracts/doctor/preservation.
The final documentation update has its own [receipt](evidence/P13/live-workspace-final-checks/20261025T052239.124617Z/post-record.json).
See the [owning record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-live-native-workspace-preflight--25-october-2026).

Next: inspect oldest saved-path history-page restart recovery and broader native
catalogue/correction integration against exact prerequisites. Default activation,
postal/private/identity, source admission/cross-source/India, distributed/operator/
device/production and full original/whole-unit acceptance remain open. Further
source/corpus/language remains deferred; the earlier reorganisation-guard timeout
is separately unverified. Fixture rendering adds no national or source acceptance.


## Current checkpoint — historical graph proof reconciliation verified (25 October 2026)

The reviewed source continuation reconciles **534** stale references across
**12** files and **98** canonical proofs, preserving all **150** original
supported manifests and exact historical source bytes. It includes the wider
maps-only inventory beyond the preceding execution validator's 372 findings.
Current graph/native/shared report closures are hash-checked; historical
commands, browser/native outcomes and fixture architectures retain their scope.

[Recording](evidence/P13/graph-integrity-recording/20261025T045108.395556Z/report.json)
passes in **207.109 seconds** after a separate 156.166-second no-write dry run.
The wrong-hash control refuses before writes and preserves all canonical hashes;
initial snapshot discovery and recorder syntax failures remain retained.
Independent validation passes all **150** canonical proof closures, **12**
existing verifier contracts, execution, plan/contracts/doctor and preservation.
[Final verification](evidence/P13/graph-integrity-final/20261025T045108.395556Z/report.json)
retains actual commands and timings; final documentation/state checks are in
[the post-record receipt](evidence/P13/graph-integrity-final/20261025T045108.395556Z/post-record.json).

Next product work: render the live graph/tile/search set through the opt-in
workspace. The earlier reorganisation-guard timeout remains separately
unverified. Default activation, postal/private/identity, source/India/distributed/
operator/device/production and whole-unit gates remain open; further source/
corpus/language remains deferred. No runtime or original-scenario acceptance is
added by this evidence-only continuation.

## Current checkpoint — graph-adapter review corrections verified (25 October 2026)

Corrected the latest review's two P2 issues and P3 cancellation issue before
live browser integration: declared graph/profile identities now match typed live
proof, routing validation errors survive an outage, and canceled/closed or
over-budget responses cannot project buffered data. Safe graph failures share
the coordinator's trusted request ID without caller headers or raw native errors.

[Verification](evidence/P13/graph-review-fix-runs/20261025T035928.220583Z/report.json) passes 28 focused race methods, fresh actual graph/tile/search
composition with its 90-case profile certificate in 29.714 seconds, current
191-method Go race CI, eight lifecycle and five packaging cases. Initial pass,
intentional correlation failure and final 185.638-second run remain separate.
No browser acceptance is added. Global execution validation reports **372**
historical source-hash mismatches, including newly changed pool/telemetry inputs;
it remains failed, separate from this scoped proof. An additional planning guard
also timed out at its 120-second outer bound and remains unverified.

Next: reconcile historical canonical proof/source closures while preserving their
executed scope, then render the live three-adapter set through the opt-in workspace. Default
activation, postal/private composition, identity, source/cross-source/India,
distributed recovery, operator/device/production and whole-unit acceptance
remain open. Further source/corpus/language stays deferred.

## Current checkpoint — combined live release-pool composition verified (25 October 2026)

One unmounted synthetic release manifest now warms actual retained Valhalla/
profile-corpus/PostGIS directions, Martin/PMTiles/assets and restored
Nominatim/PostGIS search under one release-pool pin. The focused native proof
serves pool context, TileJSON, search, capabilities and directions with one
release identity, strips hostile credentials and refuses all three services after
admission revocation. Its race/compile/vet/Linux-ARM64 gates and ownership-cleanup
checks pass in the bounded owned Docker fixture.

[Current evidence](evidence/P13/release-composition-runs/20261025T030051.185520Z/report.json)
retains the earlier missing-fixture-guard, supervisor/engine topology and
calculate-handler failures separately from the passing 28.782-second run. It
does not establish source admission, cross-source compatibility, India coverage,
product activation or browser/workspace rendering. The opt-in workspace remains
verified separately with synthetic/replayed services; its live three-adapter
rendering is the next integration seam. Postal/private composition, identity,
distributed recovery, original/source/operator/device/production and whole-unit
acceptance remain open. Further source/corpus/language work stays deferred.

## Supporting verification — bounded public graph adapter (25 October 2026)

The opt-in release backend now has a graph adapter that freezes canonical
graph/profile/coverage/profile-gate roots, verifies the existing candidate
capabilities before construction and again before every public graph operation,
and exposes only capabilities and directions. Its direct native proof uses the
existing owned Valhalla/PostGIS/profile-corpus fixture rather than a second
routing implementation: 90 corpus cases plus the graph-adapter subtest pass in
31 seconds. The first incompatible-platform setup failure and second
missing-JSON-content-type test-fixture failure remain retained separately.

This verifies only the graph component. Combined live graph/tile/search pool and
browser composition, default activation, source/India/product identity,
distributed recovery and whole-unit acceptance remain open. Evidence:
[native graph adapter](evidence/P09/profile-runs/20261025T023642.011845Z/report.json).


## Current checkpoint — bounded live release-context readiness verified (25 October 2026)

New release contexts now re-probe graph/tile/search under one chain deadline and
recheck current admission/review generation/publication before issuing a pin.
Post-warm outages, stale authority/publication and canceled contexts return
no-store unavailability; executing probes remain counted during drain. Safe
correlated logs distinguish backend/registry outages, publication changes and
cancellation without raw errors or private content.

[Native verification](evidence/P13/pool-native/20261025T011813.632160Z/report.json)
passes 14 pool/release race methods and actual G1/G2 chains through controlled
transport outage/recovery. Four unchanged Chromium root/subpath client checks,
current 183-method Go race CI, eight lifecycle and five packaging gates pass.
The old-source regression, first sandbox launch failure and superseded initial
passes remain separately retained. Canonical/final status is linked by
`release_readiness` / `release_readiness_final_evidence` in execution state;
see the [OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md).

Next: main public-client map/search/route composition using one compatible release
pin and the verified point-in-time readiness contract. This slice adds no product
mount. Oldest-page recovery/native catalogue breadth remain separate maps work.
Identity/session, further source/corpus/language, full original/source/India/
distributed/operator/device/production and whole-unit acceptance remain open.

## Current checkpoint — bounded public release tile transport verified (25 October 2026)

The release coordinator now preserves native identity/gzip negotiation,
representation-specific release ETags, HEAD/304 metadata, credential-free public
CORS/preflight and one PMTiles Range/If-Range against the complete release body.
Current admission, cancellation, response budgets, old-client pins and private
header isolation remain enforced. Safe correlated stage/cause logging passes.

[Native verification](evidence/P13/tile-adapter-runs/20261025T004609.421120Z/report.json)
passes all three adapter inventories, 17 affected race methods and the existing
29-tile exact native comparisons for each pin at root/subpath in 14.557 seconds.
Four existing Chromium release-client checks pass at root/subpath; current CI
passes 180 ordinary Go race methods, eight lifecycle and five packaging cases.
The first Chromium launch abort/76 artifact-build files and the unchanged
permitted-host retries remain separately retained, with no asserted root cause.

[Canonical recording](evidence/P13/transport-acceptance/20261025T005114.990659Z/receipt.json)
passes with 96 preserved predecessor continuations. Final status is linked by
`release_transport` / `release_transport_final_evidence` in execution state.
The prior curved-correction chat completed before repository integration; its
source/evidence and all original scenario states remain preserved. See the
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md).

Next: main public-client map/search/route composition using one compatible release
pin and truthful release readiness, after exact prerequisite review. Oldest-page
recovery and general native catalogue upgrades remain separate maps work. Default
product activation, identity/session, further source/corpus/language, actual India
data, distributed retention/recovery, operator/device/full-original/production
and whole-unit acceptance remain open/deferred.

## Current checkpoint — continuous curved road-binding review verified (25 October 2026)

Binding review now checks the complete selected polyline, clipped at exact
arc-length fractions, and refuses shortcuts, changed interiors and gaps even
when endpoints agree. Point/partial/reverse/closed scopes and equivalent trace
subdivision retain coverage under the existing direction/grade/carriageway rules.
All 27 road native inventories and actual database/process restart, safe telemetry,
180 Go race methods, eight lifecycle and five packaging gates pass. Unchanged
domain and four prior workflow checks are reused only at exact current hashes.
The first lifecycle observation failure and unchanged retry remain separate.

[Verification](evidence/P10/road-curved-correction-verification/20261025T002029.387793Z/report.json)
and [canonical recording](evidence/P10/road-curved-correction-acceptance/20261025T003207.564551Z/receipt.json) pass with 98
versioned predecessor continuations. The active small-agent batch completed before repository runtime or shared
canonical/tracker edits; preparation and early tests used an isolated scratch copy.
Its completed tests and OG19/OG20 records are preserved. Canonical/final status
is linked by `road_curved_correction` / `road_curved_correction_final_evidence`
in execution state. See the [OG22 record](phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md).

Native geometry uses explicit synthetic source/target graph aliases; this does
not establish a newly built native engine upgrade. Next inspect oldest-page
restart recovery, wider native correction/catalogue breadth and public release
wiring. Product/authenticated/source/India/device/operator/production and whole-unit
acceptance remain open; identity/session and source/corpus/language stay deferred.

## Supporting verification — small-agent batch 2 (25 October 2026)

Reviewed and applied J01–J04: road-list page/cursor/UTF-8 boundaries, exact 2 MiB
response capture and complete inventory counters. The shared road/recorder Node
suite passes all six tests once, zero failures/skips, in 0.260 seconds. All 231
application runtime sources are unchanged. Three test-only canonical
continuations preserve prior executed sources/results across the 150-manifest
inventory. [Node evidence](evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/node-models.json).
All 75 plan checks, execution/contracts, whitespace and final preservation pass;
the [complete receipt](evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/report.json)
retains commands, hashes, timing and separate preparation failures.
No native/browser or full original/product/production acceptance is added; main
continuation and next safe work remain in the checkpoint below.

## Current checkpoint — template-aware road metadata transfer/correction verified (25 October 2026)

Road import and explicit binding correction now preserve exact immutable template
versions, units, values and history while checking current section/road/template
authority before new effects and receipt replay. Correction uses the command's
original source revision; imported/corrected content remains a private draft.
All 26 road native inventories and actual database/process restart, four real
retirement/write blocker orders, 15 shared-area metadata native groups, 18 schema
cases, safe telemetry, four existing workflow browser checks, current CI, eight
lifecycle and five packaging gates pass. Exact-current database/permission and
passing domain children are reused; the area editor superset covers metadata
primitives once. [Verification](evidence/P10/road-template-transfer-verification/20261024T203252.770191Z/report.json).

[Canonical recording](evidence/P10/road-template-transfer-acceptance/20261024T203824.178934Z/receipt.json)
passes with 101 versioned predecessor continuations. The first Chromium launch
abort and 389 associated artifacts remain retained; its root cause is unconfirmed.
Canonical/final integrity status is linked by `road_template_transfer` /
`road_template_transfer_final_evidence` in execution state. See the
[OG22 record](phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md).
Next inspect oldest-page restart recovery, native correction/catalogue breadth
and public release wiring against exact prerequisites. Product mounting,
identity/session, source/corpus/language and full original/source/India/device/
operator/production and whole-unit acceptance remain open/deferred as recorded.

## Current checkpoint — routing-template HTTP/rendered verification passes (24 October 2026)

Routing-owned template create/list/read/revise/retire shares the existing generic
HTTP/schema builder and exact typed forms. Eighteen selected road/area/workflow
browser checks, the 280-response capture audit, current authority/pins, typed
errors, retries/retirement and actual native/database-process restart pass.
Scoped domains, telemetry/privacy, 179 Go race methods, eight lifecycle and five
packaging cases pass. [Current wrapper](evidence/P10/road-template-http-verification/20261024T162011.910673Z/report.json)
reuses all eight command slots at exact hashes without child runtime execution.

Explicit cleanup recovers about 18 GB while preserving all 1,505 audited paths/
hashes, originals/uploads, canonical proof bytes and active resources. Retain
historic disk/fixture failures and the extra four workflow runs from the corrected
resume precedence. Canonical/final status is linked by `road_template_http` /
`road_template_http_final_evidence` in execution state. Next inspect template-bearing
transfer/correction ownership and oldest-page restart gaps before selecting the
next independent maps slice. Product mounting, identity/session, source/corpus/
language and full original/source/India/device/operator/production remain open.


## Capacity recovered — 24 October 2026

Explicitly authorized duplicate-build cleanup reclaims about **18 GB** of actual
free space; about **21.5 GB** is free at independent verification. All 1,505 audited
paths/hashes, original uploads/data/canonical manifest bytes and active resources
remain intact. [Preservation receipt](evidence/maintenance/build-reclaim-development/20261024T160310.040899Z/preservation-verification.json).
The prior disk refusal below is historical. Resume the exact-current template
verification for pending lifecycle-owned CI/packaging, then canonical/final
closeout; reuse all passing browser/native children.


## Current checkpoint — P10-W03 routing-template HTTP/rendered integration (24 October 2026, capacity gate open)

Routing-owned templates now use the existing generic HTTP transport/schema builder.
Exact typed decimal values, immutable definition pins/units, type/retirement
refusals, lost committed-template reply retry and native current-grant failures
pass. All **18 selected browser checks** pass: 12 Chromium/Firefox road journeys
at root/subpath, two Chromium shared-area template checks and four existing
workflow checks. Each road composition passes 26 inventories including its
rendered fixture, plus actual database/process restart. The independent road
capture audit verifies 280/280 exact responses. Safe telemetry/privacy passes;
seven native prerequisites (including the freshly accepted roads) are reused at
exact hashes. Static syntax/contracts/contract tests/plan/coverage checks pass.

[Verification](evidence/P10/road-template-http-verification/20261024T152417.301919Z/report.json)
remains **failed at the environment gate**, not accepted: lifecycle refuses
4,100,792,320 free bytes against the unchanged 5,000,000,000-byte requirement before
CI. Subsequent idle cache cleanup leaves about 4.83 GB. Lifecycle-owned CI,
packaging, canonical recording and final integrity remain pending. First fixture
failures, interrupted reuse correction, separate passing children and cleanup
receipts are retained in the [owner record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).

Next: finish the current read-only storage/reference review; reclaim only verified
eligible storage or receive capacity, then run
`python3 scripts/roadtemplates/verify.py --http --resume evidence/P10/road-template-http-verification/20261024T152417.301919Z/report.json`.
Do not repeat passing children at unchanged closures. Product routes remain
unmounted; template-bearing transfers, full original/authenticated/source/India/
device/operator/production and whole-unit acceptance stay open. No next unit or
identity/session integration is started.

## Current checkpoint — P10-W03 routing-template foundation (24 October 2026)

Routing now owns immutable private templates and exact template revision pins on
road metadata. Current grants and retirement are checked before new content and
receipt replay; old record/history/publication/enrichment meanings remain exact.
Four real PostgreSQL create/replace retirement/write orderings, rollback,
cancellation, SQL-role isolation and actual database/process restart pass.

[Verification](evidence/P10/road-template-verification/20261024T144921.799071Z/report.json)
passes 25 owning native inventories, six focused template groups, the 26-migration
database and scoped domain regressions, four existing workflow browser executions,
safe telemetry, 179 Go race methods, eight lifecycle and five packaging cases.
First setup/launch/disk failures and separate retries remain retained. Two
allowlisted cache cleanups remove no Docker resources. [Owner record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retains exact commands/hashes, runtime/reuse and scope. Canonical/final integrity
status is linked by `road_template_foundation` /
`road_template_foundation_final_evidence` in execution state.

Next: routing-template HTTP and rendered schema-builder integration. Template
controls stay disabled until that slice is verified; template-bearing transfer,
full original/product/authenticated/source/India/device/operator/production and
whole OG19 acceptance remain open. Identity/session and source/corpus/language
stay deferred.


## Current checkpoint — P10-W03 reviewed assertion integration (24 October 2026)

Applied the small-agent client page-size/revision assertions and exact JSON error
code check for unavailable road templates. Seven existing Node model/recorder
methods and all 24 owning native inventories, integration compilation and actual
database/process restart pass. Native composition takes 92.505 seconds; all 229
application runtime files remain unchanged. A current metadata-guide addendum
clarifies bounded versus historical/full-original scope.

The [integration receipt](evidence/P10/small-agent-integration/20261024T133934.581771Z/report.json)
retains exact patches/source versions, the first stale-input integrity result,
explicit proof continuations and final consistency checks. Earlier browser/domain
results retain their executed source and scope; no browser journey is rerun or
newly accepted by this test-only integration. Next remains routing-template
ownership/admission. Full original/product/authenticated/source/India/device/
operator/production and whole OG19 acceptance remain open.

## Current checkpoint — P10-W03 road response capture verified (24 October 2026)

The corrected recorder retains **580/580** responses across 12 selected Chromium/
Firefox road executions at root/subpath, with exact raw text/byte-count/SHA-256,
zero missing/extra/failed captures and independent no-store/page-error gates.
[Capture audit](evidence/P10/road-selection-baseline/20261024T125406.001501Z/response-capture-audit.json).
Five road model/recorder contracts pass. Owning native/restart gates pass per
prefix; all 229 runtime files and existing test deadlines remain unchanged.
Current wrappers reuse this work's verified children after the nested-resume
correction; unchanged prerequisites are individually hash checked. Earlier
canceled/missing-body evidence remains historical. Timeout investigation stays
deferred unless it recurs. Canonical/final integrity status is linked from
`road_rendered_pagination` / `road_rendered_pagination_final_evidence`. See the
[owning record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).
Next: routing-template ownership/admission; other full/product/source/device/
operator/production gates remain open.

## Previous checkpoint — P10-W03 Chromium pagination rerun passes (24 October 2026)

The user-requested unchanged Chromium rerun passes all six selected root/subpath
browser executions, 25 owning native inventories and actual restart per prefix.
[Rerun](evidence/P10/road-rendered-pagination-verification/20261024T122730.889432Z/report.json)
takes 210.831 seconds; unchanged telemetry and scoped regressions are reused only
at exact current hashes. All six browser audits have no page errors; two protocol response-body captures
remain unavailable and are retained explicitly.
All 229 runtime files, test bytes, assertions and deadlines remain unchanged.

Combined current selected Chromium/Firefox scope is 12 road browser executions
plus four existing workflow executions. Both selected engine/path gates now pass;
previous failures and the cause-unconfirmed diagnosis remain preserved. A pass
under lower observed host load does not prove the earlier cause. Other browser/
device/full original/product/authenticated/source/India/operator/production gates
and oldest-page restart recovery remain open. Canonical/final status is linked by
`road_rendered_pagination` / `road_rendered_pagination_final_evidence`. See the
[OG19 record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).
Next: routing-template ownership/admission.

## Current checkpoint — P10-W03 rendered pagination (24 October 2026, Firefox verified)

Road metadata next/older-page controls pass with 21 UI-created records and 21
immutable revisions: exact independent 20/1 page ordering/cursors, refresh reset,
tail loading and oldest historic values, with the unsaved draft/current head
retained. All 229 application runtime sources are unchanged.

[Verification](evidence/P10/road-rendered-pagination-verification/20261024T114320.894512Z/report.json)
passes six selected Firefox road executions at root/subpath, four fresh existing
workflow checks, 25 owning native inventories and actual restart per prefix,
fresh safe telemetry and exact-current scoped domain/CI/lifecycle/packaging reuse.
The Firefox composition takes 408.231 seconds. Seven failed compositions and a
separate focused Firefox pass remain retained. Existing journey/map/action bounds
are unchanged; only the new 41-write fixture has a measured 180-second budget.

Chromium acceptance remains open: its retained attempts stop in existing
readiness/capture/authoring deadlines before pagination runs. Host observations
show heavy concurrent load; the underlying delay cause remains unknown. Next:
diagnose Chromium’s map/render/idle delay with controlled performance and safe
stage/event-loop timing, then rerun its unchanged scope and continue routing-
template ownership/admission. [Retained trace analysis](evidence/P10/road-chromium-diagnosis/20261024T121837.694529Z/report.json)
shows all 46 observed requests return HTTP 200 (maximum ~115 ms) while readiness
misses 25 seconds; root cause is still unconfirmed. Full original/product/authenticated/source/India/
device/operator/production gates remain open. Oldest-page restart recovery is not
claimed. Canonical/final status is linked by `road_rendered_pagination` /
`road_rendered_pagination_final_evidence`. See the
[OG19 record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).

## Current checkpoint — P10-W03 bounded native pagination (24 October 2026)

Road metadata list/history pagination passes exact 19/20/21 page boundaries,
independent ordering and cursors, hidden-row filtering before the limit, empty
tails and current access/catalogue/section checks between requests. Three prepared
malformed cursor assertions are applied and pass. The new isolated subtest takes
0.57 seconds; all 229 application runtime sources are unchanged.

[Verification](evidence/P10/road-pagination-verification/20261024T103741.438599Z/report.json)
passes all 24 owning native inventories and existing restart recovery, fresh CI
(179 Go race methods), eight lifecycle and five packaging cases. Unchanged
prerequisites and four existing workflow browser executions are reused with exact
hashes. Total composition takes 342.771 seconds with no failed acceptance attempt.
Canonical/final status is linked by `road_pagination` /
`road_pagination_final_evidence` in execution state. See the
[OG19 record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).

Next: rendered road next/older-page verification and routing-template ownership/
admission. Full original/product/authenticated/source/India/device/operator/
production acceptance remains open. Existing restart seeds do not establish
recovery of every new pagination record. No new rendered journey is claimed.

## Current checkpoint — P10-W03 selected stale-editor comparison (24 October 2026)

Eight selected Chromium/Firefox browser executions pass at root/subpath. Two road metadata editors
preserve exact local values and the old ETag after a stale save and explicit
comparison; another stale save is refused. Explicit reload/reapply commits exactly
one next revision and retains immutable winner history. The 229 application runtime
sources are unchanged.

[Chromium verification](evidence/P10/road-stale-editor-verification/20261024T074334.199075Z/report.json)
and [Firefox verification](evidence/P10/road-stale-editor-verification/20261024T074408.785031Z/report.json)
passes 25 road native inventories and actual database/process restart per prefix,
fresh safe telemetry and exact-current scoped regression reuse. Earlier CI (179 Go
race methods), lifecycle, packaging and workflow reports retain their original
scope. Six failed/interrupted attempts remain preserved. Canonical/final integrity
status is linked by `road_stale_editor` / `road_stale_editor_final_evidence` in
execution state. The successful fixture compositions take about 165 seconds for Firefox and
197 seconds for Chromium.

The requested unchanged Chromium rerun passes. Earlier startup/reload/capture
failures remain retained with unknown causes. Unexecuted browser projects and
physical-device acceptance stay open. Next: bounded list/history pagination and
routing-template ownership/admission. Product/authenticated/source/India/operator/
production and full original OG19 gates stay open. See the
[OG19 record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).

## Current checkpoint — P10-W03 mutation/revoke serialization (24 October 2026)

Thirty native transaction-order cases pass for road metadata create, replacement,
publish and withdraw against current section revision and section/road/record grants.
The tests observe exact PostgreSQL blockers, verify zero-effect rejection or one
exact committed snapshot/event/receipt/outbox, and refuse retries/fresh commands
after authority changes. No runtime defect was found; all 229 application runtime
sources are unchanged.

[Verification](evidence/P10/road-authority-verification/20261024T063523.947597Z/report.json)
passes the 24 road native inventories and actual restart, current CI (179 Go race
methods), eight lifecycle and five packaging cases. Unchanged prerequisites and
four existing root/subpath workflow browser executions are reused at exact current
hashes. New barriers take 0.58 seconds; scoped regressions take 274.097 seconds.
No new browser matrix, whole-unit or full scenario acceptance is claimed. Canonical
and final integrity status are linked from `road_authority` /
`road_authority_final_evidence` in execution state.

Next: bounded list/history pagination, explicit stale-editor comparison and routing
template ownership/admission. Product mounting, authenticated/source/India/device/
operator/production gates stay open. See the [OG19 record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).

## Current checkpoint — P10-W03 single-transaction road listing (24 October 2026)

Road metadata lists now authorize their section and visible records in one
transaction and connection. Current actor/section/road/head/catalogue and record
locks remain held through projection/commit. Native tests pass with one and two
connections, eight simultaneous lists per pool, canceled acquisition/recovery,
exact visible records, revoked road access and current catalogue/section filtering.
The exact prior source fails both small-pool cases; first failures are retained.

[Current verification](evidence/P10/road-list-verification/20261024T045121.357764Z/report.json)
passes four selected road metadata browser executions across root/subpath, 25 road
native inventories and actual restart per prefix, five telemetry/privacy cases,
[scoped regressions](evidence/P10/saved-selection-regressions/20261024T045516.167030Z/report.json),
four existing privacy workflow browser executions, 179 current Go race methods,
eight lifecycle and five packaging cases. Each road prefix restores four metadata
records with eleven historical revisions/events. Scoped regressions take 588.927
seconds; prior full browser matrices retain their original historical scope.
[Canonical recording](evidence/P10/road-list-acceptance/20261024T050644.681119Z/receipt.json) passes with 101 predecessor continuations. The final integrity report is linked from execution state.

Next: current-section mutation/revoke barriers, bounded list/history pagination,
explicit stale-editor comparison and routing-template ownership/admission. Product
routes remain unmounted; full original/authenticated/source/India/device/operator/
production gates stay open. See the [OG19 record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md).

## Native local PostGIS correction — 24 October 2026 (runtime verified)

New ordinary local fixtures use the immutable ARM64 image. Compose and direct
permission/control/delivery/recovery runners select ARM64. The native image is
restorable from a hash-checked local archive; no existing data volume was changed.
The retained AMD64 image keeps its badge, and explicit AMD64 technology probes
remain separate. This fixes the default architecture mismatch without claiming
the earlier timeouts' cause.

[Current native verification](evidence/P02/postgis-native-verification/20261024T025926.694823Z/report.json)
passes image/archive, SQL/Martin, database/authority/domain/restart, four existing
Chromium editor journeys, eight lifecycle/current CI and five packaging gates.
[Canonical recording](evidence/P02/postgis-native-acceptance/20261024T033535.437922Z/receipt.json)
passes with 95 exact predecessor source continuations. The final integrity audit
is linked by `native_postgis_final_evidence` in execution state. See the
[native guide](docs/development/NATIVE-POSTGIS.md) and [OG03 record](phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/implementation.md).
The road-authoring result below completed before this infrastructure correction;
its 174 browser executions retain their original AMD64 configuration.

## Current checkpoint — P10-W03 road authoring and diagnostics (24 October 2026, bounded runtime verified)

Current post-logging proof passes **80 road and 90 area browser executions**, five
pinned configurations at both hosting prefixes, plus **four existing workflow
checks**. Each road prefix passes 25 native inventories and actual database/process
restart, recovering 45 browser-created sections and 12 metadata records (ten
browser-authored, two inspection seeds), with 39 exact historical documents/events.
Exact raw values, immutable history/reasons, independent publisher actions,
strong preconditions and related-authority checks before receipt replay are covered.
The opt-in routing adapter shares the existing generic editor/transport; product
private routes remain unmounted. Routing templates are explicitly unavailable.

[Verification composition](evidence/P10/road-authoring-verification/20261024T022423.340246Z/report.json) retains current reports,
commands, elapsed times and exact-current reuse; [scoped regressions](evidence/P10/saved-selection-regressions/20261024T023647.440837Z/report.json)
passes database (25 migrations), permission/control, metadata, road, area,
saved-route/restart, lifecycle-owned CI, packaging and both workflow hosting paths.
Current CI passes 179 Go race methods, compile/vet/types/web build and 54 HTTP
observations. Eight lifecycle and five packaging cases pass. Safe correlated
stage/SQLSTATE/duration diagnostics pass the five-case telemetry/privacy harness
and three fixture readiness/stage tests. Failure logs, first attempts and separate
retries are retained; no original timeout or assertion was relaxed.

The AMD64 warning is an actual architecture mismatch on ARM64 Docker. Identical
controlled ARM64/AMD64 metadata/restart/SQL diagnostic checks pass, without proving
the earlier timeout's cause. At this earlier road-authoring checkpoint, default image pins were unchanged.
The subsequent local native rollout is recorded in OG03 and current progress. No unrelated job or resource was stopped.

Next: single-transaction road listing with small-pool/concurrent-list verification,
current-section mutation/revoke barriers, bounded list/history pagination, explicit
stale-editor comparison and routing-template ownership/admission. Full original
scenarios, authenticated product integration, source/India, physical devices and
operator/production acceptance remain open. No whole-unit lessons file is due.

See the [OG19 implementation record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
for coverage/reuse decisions, all retained failures and current evidence. Canonical recording passes with 100 exact predecessor continuations. The final
integrity report is linked by `road_authoring_final_evidence` in execution state.

## Previous checkpoint — P10-W05 map-section inspection (23–24 October 2026)

Explicit current road sections now support point, interval, ordered/repeated and
whole-road metadata inspection without treating them as calculated paths. Fresh
section/road authority is held through exact catalogue/revision verification and
bounded current-publication projection. The existing selector exposes a separate
metadata panel and clears/fences old replies on edits, cancellation and denial.

All **84 required current browser executions** pass: 60 selector, 20 affected
calculated/persisted-route and four existing workflow checks. Five pinned browser
configurations and both hosting prefixes are exercised by the selector/route
matrices; the workflow checks use Chromium at both prefixes. All **25 owning road
native inventories per prefix**, 15 saved-route inventories, 90 legality cases,
four native routing/HTTP inventories and actual database/process restart pass.
Each prefix restores exact metadata for **35 browser-created sections**. Three
retained desktop/Android/iOS-emulated captures were reviewed.

Current CI passes **178 Go race methods**, integration compilation, vet, generated
types/web build and 54 HTTP observations. All eight lifecycle/five packaging cases
and nine runner tests pass. The reuse verifier now checks browser children while
preserving native-binary checks. CI uses existing process-group supervision for
timeouts; its 240-second total and 120-second command limits are unchanged. The
workflow cap and scanner batching trials were reverted to their original bytes.
First failures, focused retries, complete scanner-corpus hashes and restoration
receipts remain separate from acceptance.

[Selector matrix](evidence/P10/road-selection-matrix/20261023T171435.835341Z/report.json),
[affected paths](evidence/P09/directions-runs/20261023T172816.985450Z/report.json),
[scoped regressions](evidence/P10/saved-selection-regressions/20261023T190252.285056Z/report.json),
[canonical proof](evidence/P10/P10-W05/manifest.json) and
[OG22 record](phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
retain exact commands, hashes, reuse decisions and failed attempts. [Recording receipt](evidence/P10/live-enrichment-acceptance/20261023T192735.332842Z/receipt.json) passes with 97 preserved predecessor proof versions. [Final scoped checks](evidence/P10/live-enrichment-final-checks/20261023T193242.006339Z/report.json) pass.

Next safe work is **P10-W03 / OG19 live road-section metadata authoring and
separate publisher actions**, reusing the existing generic area editor/value
contracts with current section/road/revision/catalogue authority. The current
editor adapter is area-only; road domain publication methods already exist.
Default product handlers remain unmounted. Full original/authenticated/source/
India/operator/device/production acceptance stays open. Identity/session and
source/language/corpus follow-up remain deferred. Original scenarios, uploads,
active resources/releases and independent P13 evidence are preserved; no whole-
unit lessons file or new human resource is due.

## Previous checkpoint — P10-W05 persisted-path road metadata (23 October 2026)

Current persisted saved paths now support public-road metadata inspection without
staging data or recalculation. Fresh route authority is held through exact native
path/catalogue verification and current published-record projection. Separate
**Your path notes** and **Road metadata along this path** panels retain independent
scopes, budgets and signed cursor targets. Replacement/history clear both panels;
late old replies cannot restore old records. Exact values and independent
contradictory provenance remain intact.

All **20 affected browser executions**, **four existing workflow checks**, **15
saved-route native inventories/restart**, 90 native legality cases and the four
native routing/HTTP inventories pass. Real database/process restart reprojects
two dedicated persisted native paths without staging; the 12 existing recovery
seeds retain 34 paths, 56 annotation rows and 101 historical snapshots. Current
CI passes **177 Go race methods**, integration compilation, vet, generated types,
web build and 54 HTTP observations; all eight lifecycle/five packaging cases pass.
Three desktop/emulated-mobile captures were reviewed. Runtime was 259.781 seconds
for native/browser/restart and 500.347 seconds for the final scoped regressions.

[Runtime proof](evidence/P09/directions-runs/20261023T161229.177668Z/report.json),
[scoped regressions](evidence/P10/saved-selection-regressions/20261023T162248.491009Z/report.json)
and the [OG22 record](phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md#persisted-inspection-runtime-verification)
retain commands, hashes, coverage/reuse/runtime decisions, the first sandbox
failure, account-limit interruption and corrected workflow-locator failure.
[Canonical proof](evidence/P10/P10-W05/manifest.json) and
[recording receipt](evidence/P10/live-enrichment-acceptance/20261023T163207.677647Z/receipt.json)
retain 97 exact predecessor proof versions and 24 fresh browser executions.
[Final scoped checks](evidence/P10/live-enrichment-final-checks/20261023T163613.904265Z/report.json) pass.

Next safe work is **P10-W05 / OG22 explicit map-section metadata inspection**,
with current section/road authority, exact selection/revision/catalogue pins and
point/interval/ordered/whole-road matching. Multi-catalogue/profile deployment,
complete original/authenticated/source/India/operator/device/production acceptance
remain open. Product inspection handlers remain unmounted; identity/session and
source/language/corpus follow-up stay deferred. No human upload or whole-unit
lessons file is due. Originals, uploads, active resources/releases and independent
P13 evidence remain preserved.


## Previous checkpoint — P10-W05 live native metadata inspection (23 October 2026)

Calculated-route inspection now binds the complete staged native calculation and
selected alternative, verifies its exact directed path against the configured
native catalogue, and projects current published road metadata. Different
corridors retain different records, exact decimal tokens and independent
contradictory provenance. Metadata does not change the path or ETA. Current
saved-path note inspection rechecks route authority and clears after edits,
replacement or historical selection.

All **20 affected browser executions**, **four existing private-workflow checks**,
**15 owning native saved-route inventories**, 90 native legality cases and four
extended routing/HTTP inventories pass. Actual database/process restart preserves
**12 routes, 34 paths, 56 annotation rows and 101 historical snapshots**, plus
exact public native-road metadata identities. Current CI passes **177 Go race
methods**, vet, integration compilation and web build; all eight lifecycle and
five packaging cases pass. The native/browser/restart run took 214.641 seconds;
the scoped regression/reuse composition took 579.576 seconds. Three retained
desktop/emulated-mobile captures were reviewed.

The [native/runtime report](evidence/P09/directions-runs/20261023T151110.492595Z/report.json),
[scoped regressions](evidence/P10/saved-selection-regressions/20261023T151713.971784Z/report.json),
[canonical proof](evidence/P10/P10-W05/manifest.json) and
[OG22 record](phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md#live-inspection-runtime-and-regression-verification--23-october-2026)
retain commands, exact hashes, assertion/reuse/runtime decisions, initial sandbox
launch and React key-collision failures, separate passing matrices and 97 exact
predecessor proof versions. [Final scoped checks](evidence/P10/live-enrichment-final-checks/20261023T154120.809343Z/report.json) pass.

Next safe work remains **P10-W05 / OG22: persisted saved-path public-road metadata
and explicit map-section inspection composition**, using the verified native
bridge and current-authority readers with separate scopes/pagination. Current
calculated-route public records and private saved-path notes are verified only in
the owned fixed-principal fixture. Product inspection handlers remain unmounted.
Multi-catalogue/profile deployment, full original/authenticated/source/India/
operator/device/production acceptance remain open. Identity/session and source/
language/corpus follow-up stay deferred. No new human upload or whole-unit
lessons file is due; independent P13 evidence and original resources are preserved.

## Previous checkpoint — P10-W04 live path replacement and annotations (23 October 2026)

Explicit native path replacement/recalculation, whole/point/segment annotation
creation/edit/removal and read-only historical selection are verified in the owned
fixed-principal fixture. Every replacement creates a new immutable path revision
with no inherited notes. Historical paths and notes remain intact under current
authority. Exact metadata values and same-command lost-reply/cancellation recovery
are preserved; removing a historical note through the current path is refused.

All **100 affected browser executions** and **four existing workflow checks**
pass. All **15 owning native inventories**, 90 native legality cases and four
live routing inventories pass. Actual database/process restart preserves **42
created routes, 84 paths, 56 annotation rows and 151 exact historical snapshots**,
with unchanged event/receipt counts after replay with an empty staging store.
Current CI passes **176 Go race methods**, vet, integration compilation and web
build; eight lifecycle and five packaging cases pass. Three retained desktop/
emulated mobile captures were inspected.

The [runtime report](evidence/P09/directions-runs/20261023T125625.545474Z/report.json),
[complete source-provenance supplement](evidence/P10/saved-edit-native-matrix/20261023T131129.013649Z/report.json),
[scoped regressions](evidence/P10/saved-selection-regressions/20261023T131133.729536Z/report.json)
and [OG21 record](phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md#live-path-replacement-and-annotations--23-october-2026-in-progress)
retain exact commands/hashes, first failures and coverage/reuse/runtime decisions.
The compile-closure audit repaired missing transitive input declarations without
reducing fixture, binary or failure evidence. The [canonical proof](evidence/P10/P10-W04/manifest.json) and [final scoped closeout](evidence/P10/saved-edit-closeout/20261023T143800Z/report.json) pass.

Next safe maps work is **P10-W05 / OG22 live native road/route metadata enrichment
and inspection composition**, using exact P10-W02/P10-W03/P10-W04 maps
prerequisites and existing matching/correction code. Read owner records, current
common pitfalls and mandatory coverage/reuse/runtime preflight first. Identity/
session and source/language/corpus follow-up remain deferred. Full original/
authenticated/source/India/operator/device/production acceptance, independent note
ACLs/templates/publication and cross-navigation pending-mutation recovery remain
open. Product saved-route handlers remain unmounted; no whole-unit lessons or
new human upload is due. Independent P13 tile/search evidence remains separate.

## Previous checkpoint — P10-W04 live selected-path save/reload (23 October 2026)

The live native create/name/save/reload maps slice is verified in the owned
fixed-principal fixture. Users save an exact selected alternative or ordered/
repeated-stop path, reload without recalculation, edit its name without replacing
path bytes, and recover a committed save after an interrupted reply/cancellation.
An explicit native calculation timestamp closes the retry identity gap.

All **100 affected browser executions** pass across five pinned desktop/emulated
mobile configurations and both hosting prefixes, plus **four existing workflow
checks**. All **15 owning native inventories**, seven ordinary methods, 90 native
legality cases and four live routing inventories pass. Forty browser-created
routes and two native creations retain exact bytes after real database/process
restart with an empty staging store, without duplicate rows/events/receipts.
Current CI passes **176 Go race methods**, vet, integration compilation and web
build; all eight lifecycle and five packaging cases pass. Earlier setup/audit/
timing failures and source-invalidated runs remain retained separately.

[Current runtime proof](evidence/P09/directions-runs/20261023T113137.268067Z/report.json),
[scoped regressions](evidence/P10/saved-selection-regressions/20261023T115428.604096Z/report.json)
and [OG21 record](phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md#live-selected-path-runtime-closeout--23-october-2026)
record commands, exact hashes, coverage/reuse/runtime decisions and limitations.
The [canonical proof](evidence/P10/P10-W04/manifest.json) and [final scoped checks](evidence/P10/saved-selection-final-checks/20261023T120949.179880Z/report.json) pass.
The 920 prior shared browser checks retain historical scope. Product saved-route
handlers remain unmounted; original scenarios and full authenticated/source/
India/operator/device/production acceptance remain open.

Next safe work is **P10-W04 / OG21 explicit live path replacement/recalculation
and path-specific annotation editing**, using exact P10-W01/P09-W05 maps
prerequisites and the current P10-W02 native bridge. New path revisions must not
inherit notes implicitly. Read owner records, current common pitfalls and the
mandatory coverage/reuse/runtime preflight first. Keep identity/session and
source/language/corpus follow-up deferred. No new human upload or whole-unit
lessons is due. Preserve independent concurrent slices and original evidence.

Independent concurrent work (23 October): **P13-W03's bounded public search
release adapter is verified**. Existing native search/reverse and owned detail/
POI handlers now have exact sealed-index/read-model descriptor binding through
the release pool. Both hosting prefixes retain old results across a switch to
changed supported coverage. Two exact bindings and seven response bodies survive
actual database/process restart. The final 35.758-second native run passes two
methods/16 parent-subtest events; 25 unchanged ordinary race methods are reused
after full input/command/artifact checks, with fresh native/compile/vet evidence.
[Scoped proof](evidence/P13/search-adapter-runs/20261023T115331.300263Z/manifest.json)
and [owner record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-search-adapter--23-october-2026)
retain first failures, exact inputs and limits. Two read models share one native
index. Native namespace/transport composition for distinct indexes, browser/
product mounting, distributed retention and full source/India/operator/device/
production acceptance remain open. Route/web code, canonical proofs and the
shared execution tracker are untouched; the other chat still owns P10-W04.

Independent concurrent work (23 October): **P13-W03's bounded public tile
adapter is verified**. A new Go package connects actual tiny Martin tiles and
hash-locked styles/glyphs/fonts/sprites to the existing release pool. Three fresh
integration methods (19 parent/subtest events) pass at root/subpath, comparing
29 tiles per release/prefix and retaining an old style across a switch to changed
style bytes. Seventeen unchanged race methods are reused after exact checks.
[Scoped evidence](evidence/P13/tile-adapter-runs/20261023T112003.605212Z/manifest.json)
and [owner record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md#p13-w03-public-tile-adapter--23-october-2026)
retain commands, hashes, limits and concurrent prerequisite drift. This chat
leaves route/web code, canonical phase proofs and the shared tracker unchanged;
the other chat continues P10-W04. Tile transport/search/product integration and
full source/India/device/operator/production gates remain open.

## Previous checkpoint — P10-W02 bounded native catalogue breadth (23 October 2026)

The bounded native breadth slice is verified: explicit forward-only and
reverse-only catalogues retain uniquely verified opposite topology, authored
one-way routes preserve exact partial fractions and genuinely refuse illegal
reverse travel, and a closed source loop traverses the pinned engine's actual
two-edge cycle. Separate Go fixtures cover single closed physical edges, seam
identity, full/repeated traversals and malformed closure. Missing or ambiguous
native topology still requires review; no selected opposite is fabricated.

All **25 road inventories** and actual database/process restart pass using one
combined graph/profile catalogue. All **175 shared Go race methods**, vet,
integration compilation and independent 8191/8192/8193 vertex/literal legacy-byte
checks pass. The previous 980 browser executions retain historical scope; no web,
HTTP, SQL migration or product mount changed, and no new browser pass is claimed.
First topology and registry-fixture failures remain retained separately.

The [canonical proof](evidence/P10/P10-W02/manifest.json) and
[owner record](phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/implementation.md#native-catalogue-breadth-closeout--23-october-2026)
record current sources/artifact hashes, assertion-to-test mapping, scoped
regression selection and historical predecessor continuations. Full original
scenario/package gates, source/India/operator/device/production acceptance,
general graph enumeration and single-closed-edge browser support remain open.
No whole-unit lessons or new human upload is due. Identity/session and
source/language/corpus follow-up stay deferred.

Next safe work is **P10-W04 / OG21 live native selected-path creation and rendered
save/reload**, using exact P10-W01/P09-W05 maps prerequisites and the current
P10-W02 bridge. Read that owner's plan/checklist/validation, current common
pitfalls and coverage/reuse/runtime preflight before beginning it.

Independent parallel tooling (23 October): the
[prerequisite-proof auditor](docs/testing/PREREQUISITE-AUDIT.md) is verified with
six CLI tests, twelve unchanged verifier/runner regressions and a real
four-manifest declared-byte audit. It shares hashes and retains stale/failure
diagnostics; owners still decide coverage and reuse. [Record](evidence/P03/prerequisite-audit-development/20261023T084316.651890Z/README.md).
Application code, acceptance runners, shared trackers and the P10-W04 next action
are unchanged. This grants no new product or whole-unit acceptance.

## Previous checkpoint — P10-W02 rendered road selection (23 October 2026)

The bounded rendered selector is verified on the retained tiny native curved
catalogue. Users explicitly choose a durable road and directed partial, point,
ordered or whole-road scope, inspect clipped map geometry and exact identity,
then save/reload through actual routing-owned private fixture storage. Exact
integer fractions/uint64 IDs, graph/profile/catalogue pins, lost-reply same-key
retry, cancellation/denial and visible style recovery pass. Default product road
handlers remain unmounted; fixed fixture principals do not establish real login
or private product acceptance.

All **60 road-selector executions** pass across five pinned desktop/emulated
mobile configurations and both hosting prefixes. Both road wrappers pass 25
native/HTTP/rendered inventories and independently preserve every captured
browser-created canonical section after database/process restart. All **920
shared browser checks** and all eight native regression groups pass. CI has
174 Go race methods, lifecycle eight and packaging five cases. First image/setup,
browser and concurrent-resource-audit failures, focused retries and separate full
passes remain retained. Accepted matrices have no skipped/flaky/unexpected cases.

The [canonical proof](evidence/P10/P10-W02/manifest.json),
[composition receipt](evidence/P10/road-selection-acceptance/20261023T054344.215313Z/receipt.json)
and [owner record](phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/implementation.md)
record exact commands/input/artifact hashes, 980 browser executions, visual
review and 106 versioned predecessor continuations. Original scenario outcomes,
full-package dependencies/gates, source documents/uploads and active resources/
releases are preserved. No whole-unit lessons file is due.

The user required a permanent testing-efficiency rule after this overly broad
serial sweep. Every future session and phase must inspect existing test bodies,
map new assertions, extend/consolidate appropriate tests and justify distinct
tests, reuse exact-current prerequisites, and record scoped regression selection
and runtime before expansion. Root `AGENTS.md`, the shared
[automation preflight](docs/testing/AUTOMATION.md#mandatory-coverage-and-runtime-preflight),
phase index, CP-018 and the explicitly requested memory note persist this rule.
[Overlap review](evidence/P10/road-selection-development/regression-overlap/report.json)
finds repeated prerequisites and journey steps; no consolidation speedup is yet
implemented or measured. Required gates and unique assertions remain intact.

Next safe implementation is **P10-W02 / OG20 general native catalogue breadth**:
one-way/missing-opposite/closed-loop forms on tiny owned graphs under exact
P10-W01/P02-W05/P09-W04 maps prerequisites. Downstream saved-path/enrichment/
control/release composition, complete original/source/India/operator/device/
production acceptance remain open. Maps stays in progress; identity/session and
source/language/corpus follow-up remain deferred.

## Previous checkpoint — P10-W02 native road bridge (23 October 2026)

The bounded native-road bridge is verified. Trusted native curved polylines,
explicit opposite-edge/durable-road groups and exact graph/profile/source pins
now connect to the durable road catalogue. The strict JSON path is cross-checked
against pinned protobuf IDs, geometry and float32 fractions. Native forward and
reverse intervals, legacy canonical bytes, catalogue vertex limits, real road
storage and database/process restart pass.

The current [proof](evidence/P10/P10-W02/manifest.json) composes the tiny owned
[native graph run](evidence/P10/native-road-runs/20261023T020329.367850Z/report.json),
23 [road/metadata/correction/native-bridge inventories and restart](evidence/P10/road-runs/20261023T023255.269883Z/report.json),
independent 8191/8192/8193 vertex and literal legacy-byte checks, and all eight
[required regression groups](evidence/P10/road-regressions/20261023T022535.085231Z/report.json).
CI passes 174 Go race methods; lifecycle passes eight and packaging five cases.
First fixture/CI/dependency setup failures remain separate from current passes.
The [composition](evidence/P10/native-road-acceptance/20261023T023406.333607Z/receipt.json)
versions 102 predecessor proofs with exact source diffs and continued scope.

The user-approved [cleanup](evidence/maintenance/cleanup-runs/20261023T014716.513580Z/report.json)
removed 37 disposable cache/dependency directories and one old MapsService test
volume; observed free space rose by 10.24 GB. The reusable
[on-demand cleanup command](docs/development/CLEANUP.md) has six safety tests and
a passing final dry-run. Required images, original data/uploads, source and
failed evidence, active resources/releases and other projects remain protected.
Fresh useful build cache is retained; no background schedule or global prune is added.

Next safe work is **P10-W02 / OG20 rendered explicit road selection** on this
verified bridge, under exact P10-W01/P02-W05/P09-W04 maps prerequisites and
existing maps UI automation. This does not start that rendered slice. General
catalogue enumeration, missing opposite/loop forms, downstream native/product
composition and full original/source/India/operator/device/production acceptance
remain open. The 920 browser checks retain historical P12-W05 scope; no browser
journey changes. Maps remains in progress; identity/session and source/language/
corpus follow-up stay deferred. No new human upload or whole-unit lessons is due.

## Previous checkpoint — maps completion review (23 October 2026)

The required review covers all **46 maps work packages**. It finds **15 unfinished
implementation slices**, **26 retained bounded slices**, and **five source- or
dependency-gated packages**. Maps implementation remains in progress; identity
and sessions stay deferred. The [review](docs/implementation-plan/14-MAPS-COMPLETION-REVIEW.md)
names each gap and the [audit](evidence/planning/maps-core-review/20261023T011340.800422Z/audit-2/report.json) checks current canonical proof hashes,
exact prerequisites and preservation. This is review/integrity evidence; no
application/native/browser acceptance is rerun or promoted.

Next safe work is **P10-W02 / OG20: trusted native road catalogue and curved-edge/
fraction bridge**, under exact P10-W01/P02-W05/P09-W04 maps prerequisites. Current
road catalogues use straight two-point primitives; native route edge inspection
explicitly makes no fractional/durable road binding claim. Rendered road
selection, live saved-path creation, native enrichment/control composition and
real release/upgrade adapters remain unfinished. The next slice is selected,
not implemented by this review.

The stale OG07 P13-W05 “Not run” summary is corrected to its existing verified
test-only supporting scope. Original scenario statuses, full work-package
statuses/dependencies, application code, canonical proofs, sources/uploads and
active resources/releases remain unchanged. Source/language/corpus follow-up
stays parked; existing source/device/operator/production gates remain open.
No new human upload or whole-unit lessons is due.

Continue P10-W02 / OG20 bounded trusted native graph catalogue and curved-edge/fraction bridge on tiny owned graphs, using exact P10-W01/P02-W05/P09-W04 maps evidence. The 23 October maps completion review found 15 unfinished implementation slices; maps_core remains in progress and identity/session stays deferred. Read the review, owner plan/checklist/validation, common pitfalls and current prerequisite proofs before implementation. Preserve original scenarios, sources, uploads, releases/resources and canonical proof history. Source/language/corpus follow-up remains parked; P07-W05/P09-W06/P12-W02/P13-W02/P13-W06 retain original source/dependency gates.

## Previous checkpoint — P13-W05 database upgrade tests (22 October 2026)

The P13-W05 validation engineering slice is verified. Six owned SQL-consumer
inventories exercise expansion, bounded checkpoint backfill/kill/retry,
independent current owner/revision checks, unknown-field retention, live-old and
incomplete-backfill contract refusal, lock budgets and unsafe downgrade denial.
Actual release/area/metadata/saved-route stores retain all **55 spatial/routing
base-table hashes**, grants/revocations, immutable history, receipts/outbox and
selected path across synthetic whole-set rollback. Both rehearsal and actual
user-domain state pass real database/process restart.

Current unchanged 24-migration database and 16 release-native inventories,
CI with 170 Go race methods through eight lifecycle cases and five packaging cases pass. Existing **920
browser checks** retain exact P12-W05 historical scope; no new rendered journey
is introduced. First attempts and current evidence stay separate. The canonical
[proof](evidence/P13/P13-W05/manifest.json) and
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain input/artifact hashes and 99 versioned predecessor proofs.

SQL versions/floors/contract and backfill policies are test-only rehearsal
fixtures. Installed migrations and application/browser behavior are unchanged.
Actual prior/current product binaries, API/browser mixed-version negotiation,
production startup/contract gates, distributed draining, large backfills and full
original/source/India/operator/device/production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human resource or whole-unit lessons is due.

Continue the maps-core completion review against every remaining tracker implementation and exact prerequisite evidence. P13-W05 bounded upgrade tests are verified; actual product-version/startup/distributed upgrade gates remain open. P13-W02 and P13-W06 remain source-admission/dependency-gated. Identify independent unfinished maps implementation before any next package; do not unlock identity/session until the required recorded maps completion review. Further language/source/corpus follow-up stays deferred. Preserve original scenarios, sources, uploads and active resources/releases.


## Previous checkpoint — P13-W04 graph-upgrade reviews (22 October 2026)

P13-W04 unmounted graph-upgrade queue engineering is verified. Jobs pin both
release review generations and trusted catalogue/profile bridges. Explicit road
split/merge/quarantine decisions commit with the queue, audit, receipts and
outbox. Current authority, source revisions, generation/delegation limits and
revoked-input cancellation are enforced. Stored saved paths stay immutable;
control approvals never migrate to G2.

All **16 native inventories**, independent schema checks and actual database/
process restart pass. The 24-migration database and required release/road/saved/
typed-control/jobs/metadata/catalogue/permission/control gates, 170 top-level
Go race methods in current CI, 70 fresh foundation-browser checks, eight lifecycle
and five packaging cases pass. The 850 unchanged feature-browser checks retain
P12-W05 historical scope; no rendered queue/product review journey is claimed.

[Canonical proof](evidence/P13/P13-W04/manifest.json) and
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain commands/hashes, first failures, selective attempts and
98 versioned predecessor proofs with exact shared-file diffs.
[Reusable commands](docs/development/GRAPH-UPGRADE-REVIEWS.md) retain the contract.

Release payloads, straight-edge catalogues and route observations are synthetic.
Actual native source/catalogue adapters and retirement/replay, rendered product
identity/review, distributed workers/catalogue verifier/retention, all original
scenarios, source/India/operator/device and production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human upload or whole-unit lessons is due.

Continue P13-W05 / OG07 expand/migrate/contract database upgrade and application rollback tests using exact P13-W01/P03-W04 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains source-admission-gated and P13-W06 waits on its full dependencies. Keep identity/session and further language/source/corpus follow-up deferred. Full original/native source/operator/device/production gates remain open. No next package is started.

## Previous checkpoint — P13-W03 release pools and client pins (22 October 2026)

The P13-W03 unmounted engineering coordinator and standalone public client are
verified: complete warmed graph/tile/search adapter sets; immutable bounded
request chains; explicit old-client windows and safe drain/retirement; current
admission/review-generation checks; bounded public projection; release-aware
conditionals and explicit reload/upgrade errors.

All **20 current browser checks** pass at root and `/maps-service/` in five pinned
projects, with mobile settings explicitly emulated. Actual pinned native G1/G2
engines preserve graph/profile identity across a switch. Seventeen durable
registry inventories, schema checks, real database/process restart, eight pool
race methods and all required database/jobs/metadata/catalogue/permission/control,
CI, 70 fresh foundation-browser, eight lifecycle and five packaging gates pass.
Three current desktop/emulated-mobile rasters were reviewed. The 850 unchanged
product feature-browser checks retain their P12-W05 historical scope.

[Canonical proof](evidence/P13/P13-W03/manifest.json) and the
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain exact sources, commands/hashes, first failures, selective attempts and the
92 versioned predecessor proofs with exact shared-tooling continuation diffs. No original scenario is marked passed.

Native G1/G2 fixtures use tiny self-authored OSM; coordinator registry/tile/search
and browser style/GeoJSON/route/search adapters are synthetic. Complete native
cross-service/artifact admission, product mounting/identity, distributed retention
and restart reconstruction, full original/source/India/operator/physical-device
and production acceptance remain open. Sources, uploads, user/release state and
active resources remain preserved. No immediate human upload or whole-unit
lessons is due.

Continue P13-W04 / OG07 section/path rebinding and graph-upgrade review queues using exact P13-W01/P10-W06/P10-W07 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further language/source/corpus follow-up deferred. Actual native cross-service integration, source/operator/device/full original/production gates remain open. No next package is started.

## Previous checkpoint — P13-W01 compatible release sets (22 October 2026)

The P13-W01 unmounted release-domain engineering slice is verified: 21 required
component descriptors and checksummed bounded payloads; exact dependency and
source-skew gates; distinct current publisher review; atomic whole-set CAS
publish/revert and rejection withdrawal; durable receipts/audit/outbox.

All 16 native inventories, independent schema checks and actual database/process
restart pass, including publisher backend termination before commit, concurrent
publishers, current authority, quotas and service-role isolation. The 23-migration
database, ingestion-job/metadata prerequisites, catalogue, permissions/controls,
161 Go race methods, 70 fresh foundation browser checks, eight lifecycle and
five packaging cases pass. The 850 unchanged feature-browser checks retain their
P12-W05 historical scope; no rendered release publisher journey was added.

[Canonical proof](evidence/P13/P13-W01/manifest.json) and
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain exact inputs/artifacts, first failures, selective attempts and
96 versioned predecessor proofs.

Native source/component decoders and registry admission adapters, product identity/
mounting, actual serving pools/client pinning, full original scenarios, source/
India/operator, physical-device and production acceptance remain open. Synthetic
payloads establish checksum/dependency contracts only. Original sources/scenario
outcomes, uploads and active resources/releases remain preserved. No immediate
human upload or whole-unit lessons is due.

Next safe maps work is P13-W03 / OG07 blue/green graph/tile/search serving pools and client release pinning using exact P13-W01/P09-W01/P06-W06 maps prerequisites. Read owner contracts and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further languages/source/corpus follow-up deferred; actual source/operator/physical-device/full original/production gates remain open. No next package is started.

## Previous checkpoint — P12-W05 client compatibility (22 October 2026)

The English maps client engineering slice is verified: keyboard region
navigation and exact area import/edit/save/export; bounded one-shot location
age/uncertainty/cancellation/revocation; native MapLibre resize/DPR handling;
and graphics loss/restore/retry with retained forms, results and drafts.

All **920 browser checks** pass: 110 compatibility, 70 integrated workflows,
120 public-map, 80 postal, 80 search, 80 directions, 100 editor, 120 saved-area,
90 metadata and 70 foundation. Both root and `/maps-service/` use five pinned
projects, with mobile settings explicitly emulated. All 16 required regression
gates pass, including actual isolated native stores, CI, lifecycle and packaging.
Four current rasters were reviewed and location/TypeScript boundary checks pass.

[Canonical proof](evidence/P12/P12-W05/manifest.json) and
[composition receipt](evidence/P12/compatibility-acceptance/20261022T120245.383280Z/receipt.json)
retain exact hashes, failures, selective retries and 87 previous proof versions.
The recorder corrections affect bookkeeping/path normalization only; they do
not require repeating passed product tests. See the
[OG25 record](phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/implementation.md)
and [reusable commands](docs/development/CLIENT-COMPATIBILITY.md). The final
integrity report is referenced by `execution/STATE.json` and `CHECKPOINT.json`.

Physical devices, assistive technology, authenticated product/private journeys,
all six full original OG25 scenarios, source/India/operator and production
acceptance remain open. The work package stays in progress with a verified maps
slice. Original source documents, scenario outcomes and active resources/releases
are preserved; no whole-unit lessons file is due.

Next safe maps work is P13-W01 / OG07 compatible release-set manifests and atomic active pointers, using exact P04-W05/P10-W01 maps prerequisites. Identity/session, further languages/source/corpus follow-up and full original acceptance stay deferred. Physical-device/source/operator/production gates remain open. P13-W01 has not started.

## Previous checkpoint — P12-W04 catalogue and release domain (22 October 2026)

The P12-W04 unmounted catalogue/domain slice is verified: immutable safe source,
layer and style bundles; private inventory/preview; separate current publisher
admission; atomic whole-bundle publish/revert and rejection withdrawal; durable
audit/receipts/outbox; and bounded generation-fenced jobs with rebinding review state.

All 15 native inventories and 15 retained/schema-checked TLS observations pass,
including real database/process restart, concurrent publishers, cancellation,
eight-attempt/128-review/32-job limits, current actor revocation/expiry and SQL
isolation. The 22-migration database, permissions/controls, prerequisite road/restart,
158 current Go race methods, nine Python foundation tests, all 70 fresh foundation
browser cells, eight lifecycle and five packaging cases pass. The 740 unchanged
feature browser cells retain historical scope; no new rendered catalogue UI is claimed.

Real source/India admission, authenticated publisher/product mounting, actual asset
serving/deployment, build/rebinding workers and current road-review verifier integration,
full original scenarios, physical devices and production remain open. Original
sources/scenario outcomes, uploads and active resources/releases are preserved.
No immediate new human action or whole-unit lessons is due.

[Canonical proof](evidence/P12/P12-W04/manifest.json) and
[OG18 record](phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md)
retain exact commands/hashes, source diffs and 94 versioned predecessor proofs.

Next safe maps work is P12-W05 / OG25 client accessibility and compatibility under P12-W01. Preserve the English-only stopping point; further languages/source/corpus follow-up stay parked. Source/DEM, privileged publisher/session, operator deployment, physical devices and production remain open. No next package is started.

## Previous checkpoint — P12-W03 bounded routing analyses (22 October 2026)

The P12-W03 unmounted maps/API slice is verified: ordered SI matrices with
whole-path proof and explicit null states, exact bounded static stop ordering,
source-guarded Dijkstra expansion coverage before isochrone polygons, approximate
trace matching without durable road authority, and immutable synthetic/data-gated
elevation profiles. Five separate capped native workers isolate the analyses
from ordinary routing. A missing DEM remains unavailable.

All 18 native inventories and 120 TLS observations pass, including 5000 trace
points, repeated stops, unreachable and outside-coverage paths, worker stop/restart,
cancellation recovery and separate quotas. The 90-case profile prerequisite,
independent authored reachability/order oracles, 156 current Go race methods,
eight Python foundation tests, fresh native directions, all 70 foundation browser
cells, eight lifecycle and five packaging cases pass. The 740 unchanged feature
browser cells retain their historical scope. No new rendered analysis UI is claimed.

The distinct 25×25 matrix measured 16.4 seconds within the 20-second engineering
deadline; the separate three-second pilot target remains unmet. Real DEM/source/
India admission, product mounting and identity, full original scenarios, physical
devices, distributed/native CPU-preemption capacity and production remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No whole-unit lessons or immediate new human upload action is due.

[Canonical proof](evidence/P12/P12-W03/manifest.json) and
[OG17 record](phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/implementation.md)
retain exact hashes, first failures, scoped retries and predecessor proof versions.

Next safe maps work is P12-W04 / OG18 source/layer/style catalogue, candidate previews and release/job domain logic under P10-W06. Privileged publisher/session integration stays deferred. P12-W02 and actual elevation remain source/DEM-gated. Identity and source/corpus/language follow-up stay parked; no next package is started.

## Previous checkpoint — P12-W01 integrated maps workflows (22 October 2026)

The P12-W01 maps integration slice is verified: release-bound public search,
PIN and tile selections, view/filter restoration, PIN-to-boundary navigation,
private area references and read-only immutable saved paths with permitted
path-specific metadata. Public links exclude private payloads and routing/search
input. Restored area overlays do not select a write target; movement clears
one-time tile replay.

All **810 current browser cells** pass: 70 new root/subpath workflow cells and
740 shared regressions, across five pinned desktop/emulated-mobile projects.
Current CI passes 150 top-level Go race methods and eight Python foundation
tests. Actual private-store read/authority/archive checks, fresh native public
search/postal/directions regressions, lifecycle and packaging pass. Native
saved-route/revision restart proof is reused only with exact-current hashes.
[Canonical proof](evidence/P12/P12-W01/manifest.json) and
[OG24 record](phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/implementation.md)
retain first failures, actual commands/hashes, three reviewed viewports and
89 versioned predecessor proofs. All new workflow public responses
replay hash-attributed native captures; current fixed-principal private fixture
reads remain separate from authenticated product acceptance.

Full P12-W01 and the original five scenarios remain open. Live saved-path
creation/recalculation, actual-engine road-catalog selection, product identity,
independent-origin full scenarios, source/India, physical devices and production
acceptance remain open. Default saved-route product routes remain unmounted.
Original source/scenario states, uploads and active releases/resources are
preserved. No new human action or whole-unit lessons is due.

Next safe maps work is P12-W03 / OG17 bounded routing analyses under P09-W04. P12-W02 remains blocked by P04-W06/source admission and G-DEM-SOURCE. Identity/session and source/corpus/language follow-up stay deferred; no next package is started.

## Previous checkpoint — P10-W07 typed routing controls (22 October 2026)

The P10-W07 unmounted maps/domain slice is verified: separate typed controls,
immutable proposals/revisions, distinct current publisher approval, withdrawal,
and graph/profile/direction/fraction-scoped pre-pathfinding compilation. New
requests reread current policy across instances; accepted work retains one
labelled departure-time context. Conflicts, unknown support/restrictions, stale
approval and incompatible graphs fail closed. Extreme numeric exponents are
bounded before exact decimal parsing.

Ten native inventories and actual database/process restart pass. Thirteen actual
application-compiled payloads pass independent corridor/no-route checks against
the pinned native engine. Current CI has 149 top-level Go race passes; the
21-migration database and required permission/control/metadata/road/saved/area,
eight lifecycle and five packaging cases pass. All 70 current foundation browser
cells pass; 670 unchanged non-foundation cells retain their historical scope.
[Canonical proof](evidence/P10/P10-W07/manifest.json) and
[OG23 record](phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/implementation.md)
retain exact hashes, initial failures, current-source retries, explicit reuse and
105 predecessor proof versions. The initial browser launch failure and the
source-drift lifecycle rejection remain separate from passing evidence.

Product control/route/cache adapters and privileged rendered approval remain
unmounted/deferred. General engine-catalog import, distributed deployment/recovery,
full original/authenticated/source/India/device/production acceptance remain open.
Original sources/scenario outcomes, releases/resources and uploads are preserved.
No new human action or whole-unit lessons is due. Next: P12-W01 / OG24 integrated
maps workflows and safe view links using the exact maps prerequisites. Identity
and source/corpus/language follow-up stay deferred; no next package is started.

## Previous checkpoint — P10-W06 metadata corrections and transfer (21 October 2026)

The P10-W06 maps/domain slice is verified: immutable reviewed split/merge graph
changes, quarantine for deleted/realigned/reused-ID associations, exact metadata
binding corrections and strict road/area/saved-note import/export. Graph edits
cannot bypass review; record rebinding produces a private draft with separate
publication. Current section-head locking prevents stale projection, and exact
numeric context checks refuse forged coordinates that round to the same float.

All 52 native inventories and domain restart checks pass. Current CI has 145
top-level Go race passes; twenty-migration database, permission/control, area,
eight lifecycle and five packaging cases pass. All 70 fresh foundation browser
cells pass; 670 unchanged non-foundation cells retain their historical scope.
[Canonical proof](evidence/P10/P10-W06/manifest.json) and
[OG22 record](phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
retain exact hashes, first failures, selective reuse and 90 predecessor versions.

Product transfer/review routes remain unmounted. Actual-engine catalog/path
bridging, operator jobs/releases, authenticated product/distributed caches, full
original scenarios, source/India, physical devices and production remain open.
Original sources/scenarios, releases/resources and uploads are preserved. No new
human action or whole-unit lessons is due. Next: P10-W07 / OG23 typed authorised
routing controls under the maps-first P02-W08/P09-W04/P10-W02 prerequisites.
W07 has not started; identity and source/corpus/language follow-up stay deferred.

## Previous checkpoint — P10-W05 permitted metadata enrichment (21 October 2026)

The maps engineering slice is verified: bounded current published area/road
records and independently authorised current saved-path notes, exact graph/
profile/catalog/direction/interval matching, record/occurrence deduplication,
contradictory provenance and effective dates. Separate routing publisher actions
and private edits/withdrawal retain immutable revisions with atomic audit/outbox.
Descriptive fields leave paths/ETA unchanged. Generic inert inspection preserves
exact numeric tokens, renders readable strings, replaces bounded pages and clears
denied/cancelled/changed selections. Saved-note authority is reacquired and held
through projection; a barrier revocation after snapshot loading prevents disclosure.

Fourteen road and fourteen saved-route native inventories pass, with retained
prerequisite restart, actual pinned-path/publication HTTP barrier and a measured
128-span response (20 records, 260,868 bytes, 12.520042 ms). All **740 current
browser cells** pass. Current CI has 138 active plus four retained-baseline Go
race methods; nineteen-migration database, permission/control, metadata/restart,
canonical area/restart, eight lifecycle and five packaging cases pass.
[Canonical proof](evidence/P10/P10-W05/manifest.json) and
[OG22 record](phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md)
retain exact inputs/artifacts, original failures, selective reuse/retries, three
reviewed viewports and 89 versioned predecessor proofs. The browser sequence took
about 48 minutes serially before the late native fix; a fresh foundation run and
hash-checked reuse compose the final current proof.

Product inspection routes remain unmounted. Actual-engine path/catalog bridging,
private road/area enrichment policy, routing templates, actual authenticated/
private/session integration, full original scenarios, source/India, physical
devices and production remain open. Original sources/scenario states, active
releases/resources and uploads are preserved. No new human resource or whole-unit
lessons file is due. Next safe maps work is P10-W06 / OG22 correction/revocation,
reviewed graph rebinding and metadata import/export under P10-W05 engineering
prerequisites. P10-W06 has not started. Identity remains deferred and source/
corpus/language follow-up stays parked.

## Previous checkpoint — P10-W04 saved routes and path annotations (21 October 2026)

The unmounted routing-domain engineering slice is verified: stable saved-route
identities, immutable exact selected paths and bounded whole-route/point/segment
JSON annotations. Ordered/repeated stops, selected alternative, geometry, native
string IDs, metrics/narratives and engine/graph/profile/coverage/source/time pins
persist. Name/metadata edits preserve paths. Explicit reverse/changed/identical/
graph-switch recalculations inherit no notes; old paths and annotations remain
readable in history. Current route authority governs notes, history and durable
retries; required revisions, concurrency, revocation, audit/outbox, rollback,
cancellation, archive/restore and SQL domain isolation pass.

Five race methods, twelve native inventories and actual database/process restart
pass, including persistence replay of six retained native directions paths.
Current CI passes 136 active plus four retained-baseline Go race methods;
eighteen-migration database, permission/control, metadata/restart, roads/restart,
canonical area/restart, eight lifecycle and five packaging cases pass. All 70
browser inputs match the retained 720-cell proof; no new rendered saving journey
is claimed. [Canonical proof](evidence/P10/P10-W04/manifest.json) and
[OG21 record](phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/implementation.md)
retain exact hashes, both first native failures, the final complete run and 88
versioned predecessor proofs. Native summary validation now follows the owning
parser's independent per-leg rounding allowance and preserves the original totals.

Product saved-route routes remain unmounted. Fixed principals, discarded committed
receipts and retained response replay are domain/native evidence. Full rendered
save/reload, actual authenticated/private/HTTP disconnect journeys, independent
annotation ACLs, approved routing templates/publication, enrichment/rebinding,
original scenarios, source/India, physical devices and production remain open.
Original documents/scenarios, active release/resources and uploads are preserved.
No new human resource or whole-unit lessons file is due. Next safe maps work is
P10-W05 / OG22 permitted route/map metadata enrichment and generic inspection under
P10-W02/W03/W04 engineering prerequisites. Identity remains deferred; source/corpus/
language follow-up stays parked. P10-W05 has not started.

## Previous checkpoint — P10-W03 metadata editor and publication (21 October 2026)

The maps-only metadata slice is verified: arbitrary JSON forms, an optional typed
schema builder, pinned template evolution, immutable history, exact decimal/
Unicode/presence values, explicit replacement/removal and UTC effective dates.
Publication and withdrawal require separate current publisher authority; content
corrections become private drafts. Lost/cancelled responses, stale comparisons,
late loads and denied reads retain local drafts and the original mutation target.
The bounded spatial HTTP adapter is mounted only in the owned test fixture.

All 720 current browser cells pass: 70 metadata, 120 saved areas, 100 area editor,
120 map, 80 postal, 70 foundation, 80 search and 80 directions. Fourteen metadata
native inventories plus actual database/process restart pass. Current CI passes
131 active Go race methods plus four retained-baseline methods; the schema
observation method passes separately in the owned metadata harness. Seventeen-
migration database, road/revision restart, permissions/controls, eight lifecycle
and five packaging cases pass. [Canonical proof](evidence/P10/P10-W03/manifest.json)
and [OG19 record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain exact inputs/artifacts/builds, first failures, selective retries/reuse,
three reviewed viewports and 87 versioned predecessor proofs. The first search
subpath audit missed a delivered response at requestfinished; capture now begins
at response headers, retaining the same response/cookie assertions. Both search
and directions matrices pass after that audit-only correction. A recorder-only
JSON-number parsing failure is retained; it left all canonical proofs unchanged.

Default product metadata routes remain unmounted while identity/private/session
integration is deferred. Fixed-principal publication and an injected 401 are not
an authenticated user journey. Full original scenarios, road/saved-route metadata
adapters and enrichment/rebinding, actual-source/India, physical-device/assistive-
technology and production acceptance stay open. Original documents/scenarios,
active release/resources and uploads remain preserved. No new human resource or
whole-unit lessons file is due. Next safe maps work is P10-W04 / OG21 saved-route
identity, immutable selected paths and path-specific annotations using P10-W01/
P09-W05 engineering prerequisites. Source/corpus/language follow-up stays parked.
P10-W04 has not started.

## Previous checkpoint — P10-W02 road identity and graph bindings (21 October 2026)

The unmounted routing-domain engineering slice is verified: explicit durable road/
section identity, whole-road grouping, precise point/interval scopes, selected/both
directions, carriageway/level/node isolation and immutable graph/profile/catalog
pins. Integer fractions and string uint64 IDs survive storage/replay/restart.
Noisy or anchor-mismatched candidates stay private review-required and cannot
match. Current-authority grants/revocation/retries, revision concurrency, atomic
audit/outbox, rollback/cancellation and SQL isolation pass. Seven ordinary race
methods, nine native inventories and actual database/process restart pass.
Current CI has 130 active plus four retained-baseline Go race methods; sixteen-
migration database, permission/control, metadata/restart, canonical area/restart,
eight lifecycle and five packaging cases pass. [Canonical proof](evidence/P10/P10-W02/manifest.json)
and [OG20 record](phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/implementation.md)
retain exact commands/hashes, all runs, shared-authority diffs and 86 predecessor
proof continuations. Browser sources match 67 retained inputs; no new rendered
road journey is claimed.

The catalog currently uses synthetic straight edges. Actual-engine catalog import,
curved-edge/native fraction compatibility, road selection UI, saved-path annotation
persistence, metadata enrichment/publication and reviewed graph-rebinding jobs
remain open in their owning work. Original complete scenarios, authenticated/
private integration, actual sources/India, physical devices and production remain
open. Original source documents, active releases/resources and drafts/uploads are
preserved. No new human action or whole-unit lessons file is due. Next safe maps
work is P10-W03 / OG19 metadata forms, optional schema builder, history, effective
dates and maps-only publication under P10-W01/P06-W04 engineering prerequisites.
Identity stays deferred; source/corpus/language follow-up stays parked. W03 has
not started.

## Previous checkpoint — P10-W01 metadata and templates (21 October 2026)

The unmounted maps/domain slice is verified: arbitrary bounded JSON, shared
subject/revision contracts, optional typed templates and spatial-owned private
area metadata snapshots. Exact decimal/Unicode/presence values survive storage;
template evolution/retirement cannot reinterpret prior records. Current-authority
retries, concurrency, atomic audit/outbox, rollback/cancellation and actual
PostGIS/process restart pass. Seven contract methods, ten schema observations and
nine native metadata inventories pass. Current CI has 123 active Go race methods
plus four retained-baseline methods; database (fifteen migrations), permission/
control, area draft/geometry/revision/restart, lifecycle and packaging pass.
[Canonical proof](evidence/P10/P10-W01/manifest.json) and
[OG19 record](phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/implementation.md)
retain hashes, the first CI evidence-copy failure, snapshot relocation, selective
retry/reuse and versioned predecessor proofs. Browser sources match 67 retained
inputs; no new rendered metadata journey is claimed.

Road/saved-route types have no runtime binding adapter here. Metadata HTTP,
record editing/publication/effective-time selection, identity/private integration,
original complete scenarios, actual source/India, devices and production acceptance
stay open. Original documents/scenarios, active release/resources and drafts remain
preserved. No new human resource or whole-unit lessons file is due. Next safe maps
work is P10-W02 / OG20 precise road-section identity/graph-release bindings using
P10-W01/P02-W05/P09-W04 engineering prerequisites. Identity remains deferred;
source/corpus/language follow-up stays parked. P10-W02 has not started.

## Previous checkpoint — P08-W06 area maps acceptance (21 October 2026)

The maps-only acceptance slice is verified. Explicit modal focus wrapping fixes a
Firefox keyboard trap. Native-key import/correction/validation/save/export/exit,
551-position two-part/one-hole emulation and injected-401 exact draft/retry
preservation pass. Real HTTP abuse covers 40 refusal variants plus two accepted
expanded-byte boundaries before native work. All 650 current browser cells pass:
120 saved, 100 editor, 120 map, 80 postal, 70 foundation, 80 search and 80 directions.
Nine native geometry cases, current CI (117 active Go race methods plus 4
retained-baseline methods), eight lifecycle and five packaging cases pass.
Unchanged revision/restart/database/permission/control proof is reused by exact
hash. Foundation and packaging reran with complete nested-source hashing. The
retained build audit verifies 114 files. [Canonical proof](evidence/P08/P08-W06/manifest.json)
and [OG13 record](phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/implementation.md)
retain commands/hashes, original failures, visual review and predecessor versions.

The Chrome popup diagnosis matches the earlier sandbox-blocked PID 8831 launch:
macOS aborted application registration before map load. Permitted host launches
passed. Follow [the launch guide](docs/testing/MACOS-BROWSER-LAUNCH.md) for local
E2E so the known restricted-context abort is not repeated. Physical devices, assistive technology, actual session/grant/private
integration, publication, original scenarios, actual source/India and production
acceptance remain open. Deferred device responsibilities carry forward the
existing gap; no immediate upload/source action is requested. Original sources,
active release/resources and drafts remain preserved. Next safe maps work is
P10-W01 / OG19 metadata and optional-template contracts under the P03-W04 override.
Identity remains deferred; source/language follow-up stays parked. No whole-unit
lessons file is due and P10-W01 has not started.

## Previous checkpoint — P08-W05 saved-area maps integration (21 October 2026)

The saved-editor maps slice is verified: canonical save/reload/export, immediate
selected revision overlays with style/map retry reconstruction, stale comparison
and explicit reload, exact-key lost/cancelled-response recovery, and preservation
of newer edits, unfinished drawing and unsaved lifecycle drafts. All 620 current
rendered cells pass: 90 saved areas, 100 editor, 120 map, 80 postal, 70 foundation,
80 search and 80 directions. Current CI passes 116 active Go race methods plus
four retained-baseline methods. Native revision/restart, eight lifecycle and five
packaging cases pass; unchanged fourteen-migration database and permission/control
evidence is reused by exact input/artifact hash. The retained-build audit verifies
105 files. [Canonical proof](evidence/P08/P08-W05/manifest.json) and
[OG13 record](phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/implementation.md)
retain exact source/build/artifact hashes, original failures, selective retries,
interrupted runs and versioned predecessor proofs.

Mutation HTTP exists only in the owned integration fixture with fixed principals;
sixteen actual default product-edge reads/writes remain 404. Authenticated/private
overlays, grant epochs, session recovery, publication, original scenarios, actual
source/India, physical devices and production acceptance remain open. Original
sources, active releases/resources and drafts are preserved. Next safe work is
P08-W06 maps-only area E2E/keyboard/mobile-emulation and complexity/abuse work.
Identity remains deferred and source/language follow-up stays parked. No new
human resource or whole-unit lessons file is due.

## Previous checkpoint — P08-W04 canonical area revisions (21 October 2026)

The unmounted area maps/domain slice is verified: canonical validated saves,
explicit typed replacement/removal, immutable history and strong revision tags,
current-authority durable retries, single-commit concurrent edits, archive/restore
and bounded permission-filtered covers-style list/point queries. Saved canonical
bytes and decimal metadata survive export/import and an actual database/process
restart. Both save/revocation orderings, rollback/cancellation, boundary/hole/island
matches and original unvalidated draft isolation pass. Twelve new native cases,
one restart case, six W01 and nine W02 regressions pass. Current CI passes 120
ordinary Go race methods; database fourteen-migration, permission/control, native
editor, eight lifecycle and five packaging inventories pass. [Canonical proof](evidence/P08/P08-W04/manifest.json)
and [OG13 record](phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/implementation.md)
retain exact commands/hashes, the first integration-build failure and predecessor
proof versions.

This continuation supersedes historical stopping points below. No new rendered
journey is claimed; HTTP/private overlays remain unmounted, identity deferred,
and source/language follow-up parked. Original scenarios, actual source/India,
authenticated/product, physical-device and production acceptance stay open.
Original sources, active release/resources and existing drafts are preserved.
Next safe work is P08-W05 saved-editor/read-your-write maps integration under
maps-first dependencies. No new human resource or whole-unit lessons file is due.

## Previous checkpoint — P08-W03 area editor and resource review (21 October 2026)

The maps editor slice is verified: native drawing/holes/parts and precise edits,
bounded undo/redo, explicit import/repair preview and acceptance, canonical
precision-preserving download/file reimport, WGS84 metrics, cancellation/stale
response protection and style/reopen recovery. All 530 current rendered cells
pass: 100 editor, 120 map, 80 postal, 70 foundation, 80 search and 80 directions.
Current CI passes 119 Go race methods; native editor/geometry/search/routing,
eight lifecycle and five packaging cases pass. Six unchanged database cases are
explicitly reused by exact input/artifact hash. [Canonical proof](evidence/P08/P08-W03/manifest.json)
and [OG13 record](phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/implementation.md)
retain first failures, restart/retry history and versioned predecessor evidence.

The requested [resource review](evidence/P08/editor-resource-review/20261021T053348.523084Z/report.json)
fixed unbounded history and cleanup/streaming gaps. Eighty browser teardown cycles,
360 native HTTP stress requests, 120 cancelled repairs and deliberate real fixture
SIGTERM pass; no owned host/Docker resources remain. Finite retained JS/Go heap
checks pass, with no indefinite/device/GPU/production guarantee. The retained-build
audit verifies 136 files. HTTP remains read-only and unmounted. Original scenarios,
source/India, durable saves, identity/private, physical-device and production gates
remain open. Original sources and active release/resource records are preserved.
Next safe work is P08-W04 canonical validated saves, history/concurrency,
archive/restore and covers-style point queries. Identity remains deferred;
source/language follow-up stays parked. No new human action or whole-unit lessons
file is due. W04 has not started.

## Previous checkpoint — P11-W05 search and route selection (21 October 2026)

The public maps UI slice is verified: submit name/address/PIN/coordinate search,
source-backed result/details selection, reverse and nearby discovery, exact chosen
route endpoints, stale-response/cancellation protection and style/retry recovery.
Advanced autocomplete stays unavailable. All 430 rendered cells pass: 80 search,
80 directions, 120 map, 80 postal explorer and 70 foundation. Fifteen native search
inventories, 44 prerequisite plus 76 corpus HTTPS observations, 90 routing legality
cases, three native directions inventories, 14 model methods/typecheck, current CI
(112 active Go race methods), database, eight lifecycle and five packaging cases
pass. [Canonical proof](evidence/P11/P11-W05/manifest.json) and
[OG15 record](phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/implementation.md)
retain source/binary/artifact hashes, original failures and selective retries.

The user's continuation supersedes the historical W04 stopping point below;
English-only scope and parked source/corpus/language follow-up remain in force.
Raw functional evidence is unchanged; reviewed copies isolate incidental Finder
metadata. Android full-page screenshot duplication remains an explicit visual
gap. Full source/India/relevance, private/product, original scenario, physical-device
and production acceptance stays open. Original sources, scenarios, active resources
and the other chat's P08-W02 work remain preserved. Next safe work is P08-W03 area
drawing/editing/import/export and explicit repair preview after its prerequisites
are read; identity integration remains deferred. No new human action or whole-unit
lessons file is due.

## Independent areas work — P08-W02 geometry/coverage/metrics (21 October 2026)

P08-W02 / OG13 has a verified unmounted read-only maps/domain slice: strict
geometry budgets, OGC topology diagnostics, exact oriented canonical coordinates,
holes/parts, full source-bound product coverage and WGS84 area/perimeter. Nine
native geometry inventories, six W01 draft regressions and seven ordinary area
methods pass. Independent metric oracles cover 12°/28°; all position/part/total-hole
L−1/L/L+1 cases, native SQL timeout, cancellation, capacity and recovery pass.
The worker peaked at 40,452,096 bytes under its 256 MiB cap. Frozen full CI passes
112 ordinary Go race methods, contracts, eight lifecycle and five packaging cases.
[Canonical proof](evidence/P08/P08-W02/manifest.json) and
[OG13 record](phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/implementation.md)
retain exact commands/hashes, first failures and original source bytes. Foreign
search/UI remains in its frozen scope; no current whole-workspace or browser
acceptance is claimed.

Existing drafts remain unvalidated and unpublished. W03 owns the editor and
explicit repair/export; W04 must bind canonical validation to authorised,
concurrent, idempotent revision saves and add lifecycle/history/point queries.
Full original/P08-W02/OG13, identity/product, actual source/India, physical-device
and production gates remain open. The main search chat's checkpoint and active
releases/resources are preserved. No new human action, source follow-up or
whole-unit lessons file is due. This chat starts no subsequent work package.

## Independent areas work — P08-W01 draft/schema contracts (21 October 2026)

P08-W01 / OG13 has a verified unmounted maps/schema slice: owner-derived private
unvalidated area drafts, immutable typed name/address/attribute snapshots,
strict JSON/Unicode/safe-number handling, adopted inclusive metadata budgets,
actor/operation-scoped durable retries, concurrent single effects and rollback.
Four ordinary area race methods, six native area and six database inventories,
ten permission and ten control inventories pass. Frozen full CI passes 109
ordinary Go race methods; the final eight-case lifecycle and five-case packaging
inventories pass after retained selective retries. [Canonical proof](evidence/P08/P08-W01/manifest.json)
and [OG13's record](phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/implementation.md)
retain commands/hashes, first failures, the private provider startup allowance
and exact predecessor proof history. Five concurrent foreign proofs remain with
their owner; no current whole-workspace, search or rendered acceptance is claimed.

The main chat's checkpoint and active releases/resources are preserved. P08-W02
canonical geometry/coverage/geodesic validation is the next independent area
slice. Full original P08-W01/OG13, geometry, identity/product, source, physical
mobile and production gates remain open. No source follow-up or human request
is added; identity remains deferred and no whole-unit lessons file is due.


## Final English search item — verified engineering slice (21 October 2026)

Per the user's latest direction, P11-W04 is scoped to **English only**; further
language work is parked and this chat stops after this item. The inactive
source-bound exact-name/state/address and bounded one-edit name candidate passes
all 15 native inventories and 120 schema-checked HTTPS observations. The 38
self-authored queries pass each declared English fixture geography's targets;
there are zero independent judgments. Twenty automation methods, frozen-source
full CI (109 ordinary Go race methods), the selectively retried unchanged eight
lifecycle inventories and five packaging cases pass. Original failed runs,
selective retries, source snapshots and hashes are retained in the
[canonical W04 proof](evidence/P11/P11-W04/manifest.json) and
[OG15 record](phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/implementation.md).

Full W04/original scenario/product/source acceptance remains open for admitted
actual data and the >=1,000 independently judged English queries. This is a
verified tiny-fixture engineering result, with no mounted search release or new
rendered/device/production claim. Future corpus review is parked with no immediate
human action. Prior active resources/releases and the other chat's area work are
preserved. **No next work package is started by this chat.**

## Maps work — P09-W05 directions UI (21 October 2026)

P09-W05 has a verified inactive directions maps slice: 80 fresh root/subpath
browser cells cover native alternative selection, matching path/metrics/instructions,
ordered/repeated waypoint editing, map picking, explicit truck/static/dismount
states, cancellation/stale responses and style/retry reconstruction. Three native
inventories, all 90 prerequisite legality cases and 12 first-party HTTP/schema
observations pass. Current affected regressions pass: 120 map, 80 postal explorer
and 70 foundation browser cells, 107 ordinary Go race methods, eight lifecycle
and five packaging cases. The retained root map pass was hash-verified with only the exact final screenshot timeout change; the subpath map inventory reran. [Canonical W05 proof](evidence/P09/P09-W05/manifest.json)
and [OG14 implementation](phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain commands/hashes, first failures, source snapshots and the mobile capture
limitation. Full original/P06/save-reload/source/physical-device/production gates
stay open; unverifiable short reverse paths are explicitly refused. P09-W06 waits
on P04-W06/source admission. Independent P11-W03 maps/API work is already verified. Next is P11-W04 reviewed multilingual/typo/address relevance corpus;
source follow-up stays parked and identity remains deferred.

## Independent maps work — P11-W03 search coverage and language (20 October 2026)

P11-W03 / OG15 has a verified inactive maps/API slice: full canonical coverage
with holes/gaps/edges/unions, outside native reverse-result rejection, bounded
language fallback with stable source identity, language-bound POI cursors and
explicit unassessed confidence/unverified reverse semantics. Twelve native
inventories / 43 schema-checked HTTPS observations pass, including all eight
W02 regressions and independent metric oracles at two latitudes. Current shared
search/database inputs match a private source copy whose full CI (103 ordinary
Go race methods), eight lifecycle and five packaging cases pass. Foreign routing
code retains its frozen scope; no current whole-workspace or browser pass is
claimed. [OG15's record](phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/implementation.md)
and [canonical W03 proof](evidence/P11/P11-W03/manifest.json) preserve exact
commands/hashes, first failures, selective retries and the W02 predecessor proof.
Full source/product/private/corpus/rendered/original acceptance remains open.
The routing chat's main checkpoint and active releases are preserved;
P11-W04 is the next independent search slice. Source follow-up remains parked,
with no new human request and no whole-unit lessons file due. The current search
proof is intact. Its historical global audit retained concurrent routing-UI hash
mismatches; W05 records their explicit refresh with preserved proof history. Eight automation methods pass after a test-only
startup allowance correction; first failed inventories remain recorded.

## Independent maps work — P11-W02 public search and POIs (20 October 2026)

P11-W02 / OG15 now has a verified inactive public maps candidate: exact
coordinate/PIN dispatch, local source-backed forward/reverse results, typed
feature details and bounded indexed category/bbox/nearby POI pages. Eight
native inventories / 30 HTTPS schema observations and six current database
inventories pass. The corrected private-copy regression passes 96 ordinary
Go race methods/full CI, eight lifecycle and five packaging checks on frozen
source whose discovery/database inputs match this workspace. Foreign routing
code retains its recorded frozen scope; no current whole-workspace or browser
pass is claimed. [OG15 implementation](phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/implementation.md)
and [canonical W02 proof](evidence/P11/P11-W02/manifest.json) retain first
failures, exact commands/hashes, native log-privacy correction and dependency
isolation repair. Full private/content/ACL/product/source/corpus/scenario
acceptance remains open. Product discovery stays unmounted. The routing chat's
main checkpoint and active resources/releases remain preserved; P11-W03 is the
next independent search slice. Source follow-up remains parked with no new
human action.

## Parallel maps work — P11-W01 local search index (20 October 2026)

While P09-W02 is owned by the other active chat, P11-W01 / OG15 now has a
verified inactive synthetic maps engineering slice. Eight native Nominatim
inventories and five Go race methods pass: separate import/freeze, exact
source/config/engine/snapshot identity, actual forward/reverse canaries,
read-only queries, real dump/restore, wrong/stale context, candidate snapshot
ENOSPC, restart/database-outage recovery, corruption/repair and last-good
isolation. Full local CI passes 84 ordinary Go methods. [OG15's record](phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/implementation.md)
and [canonical proof](evidence/P11/P11-W01/manifest.json) retain first failures,
commands, hashes and measured resource limits. Product search routes remain
unmounted; full W01/G-SEARCH-DATA, actual-source/relevance/coverage and original
scenario acceptance stay open. Source follow-up remains parked; no new human
action, active release or browser result is claimed. P11-W02 is the next
independent public-search slice under maps-first dependencies. The routing
chat's main checkpoint is preserved; `parallel_maps_work` records this handoff.

## Faster test feedback — 20 October 2026

Use `python3 scripts/testing/run.py` during edits: the fresh ordinary Go race
inventory and small Python/model/type checks passed in 5.95 seconds, with at
most two independent commands at once. For maps UI use
`python3 scripts/testing/run.py --suite map`: 12 root Chromium cases passed in
50.67 seconds, versus the retained 243.96-second five-project/60-case baseline.
This reduces the development inventory; full CI, affected native integration
and required browser/base-path matrices remain completion gates. Existing
acceptance runners/configs and assertions are unchanged; no previous pass is
silently reused. [Usage and selection limits](docs/testing/FAST-FEEDBACK.md),
[actual commands, hashes and first failures](evidence/P03/test-runtime-optimization/20261020T095204.254607Z/report.json).
The retained 5.95 s / 50.67 s timings describe the earlier measured inputs. The current unit selector also includes two postal guard tests; no new timing claim is made here.
This OG04 tooling continuation did not advance the maps checkpoint; the postal graph/cache continuations below are recorded separately.

## Current priority — maps first (20 October 2026)

The user prioritised completing **core maps implementation before further login
and session work**. The [revised execution schedule](docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md)
and tracker `maps_first_execution` now put public hosting/assets/map UI, postal
exploration, routing, search/POIs, areas, metadata/saved routes and remaining map
capabilities first. Login/session/account work, protected overlays and final
identity/permission product integration are deferred until the maps stage finishes.

**Current stop: the English P11-W04 engineering slice is verified; this chat stops as requested. Further language and subsequent implementation work is parked pending a new user request.**
P09-W04 has a verified inactive four-profile maps slice: all 90 authored
legality cases and 121 HTTPS observations pass for car, truck, bicycle and
pedestrian. Directed one-way/turn/flyover/carriageway paths, conservative source
access, dismount modes, hard ferry exclusion, exact SI truck bounds/precision,
profile/coverage gates and cancellation/recovery are verified. Current CI has
98 ordinary Go race methods; eight lifecycle and five packaging cases pass.
[W04 implementation and canonical proof](phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain exact hashes, first failures, the isolated schema runtime and the additive
discovery migration's prerequisite refresh. Full actual-source/India corpus,
product/matching/original scenario and production acceptance remain open.
The W04 run remains native/API evidence; the new W05 rendered maps slice is recorded above. Source follow-up remains parked.

P09-W03 has a verified inactive synthetic coverage slice: nine native/API
inventories and 30 HTTPS observations cover graph/source-bound immutable product
coverage, every input and per-leg snapped endpoint, entire polyline6 segments,
holes/gaps/inclusive edges/shared-region unions and genuine disconnected NO_ROUTE.
Actual database stop/restart, read-only denials, strict snapshot/context budgets,
cancellation and recovery pass. Current CI has 86 ordinary Go race methods;
eight lifecycle and five packaging cases pass. [W03 implementation and proof](phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain commands, hashes and first failures. Full actual-source/admitted coverage,
mounted product, ferry/profile/original scenario and production acceptance remain
open; no new rendered journey or human source follow-up is claimed.

P09-W02 has a verified inactive maps candidate slice: seven fresh native/API
inventories and 55 HTTPS schema observations cover explicit car/auto mapping,
SI/polyline conversion, ordered/repeated waypoints, immutable graph/profile
context, strict inputs/budgets, unavailable modes/options, quota/backpressure,
timeout/cancellation/recovery and safe telemetry. Current CI passes 84 ordinary
Go race methods; eight lifecycle and five packaging cases pass. Prior native
and rendered scopes are reused only after exact input/artifact checks.
[OG14 implementation and canonical W02 proof](phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain the strict-empty-graph regression, schema-harness failure and separate
concurrent-workspace invalidations. Default product routing stays unavailable;
coverage, full profile legality, exact-edge/matching integration, identity,
original scenarios and production acceptance remain open. W02 remains in
progress for full acceptance; its verified maps slice supports W03.
P09-W01 is locally verified: eight native inventories and five ordinary graph
race methods pass on tiny owned inactive candidates. Two frozen builds produce
identical 12,906-byte bundles; a profile-only rebuild changes release identity.
The Go supervisor verifies graph bytes, native status and actual known-route
endpoints before reporting candidate readiness. Corruption, wrong-graph snap,
missing graph, stop/restart and last-good isolation are verified. Current CI
passes 76 ordinary Go methods, with eight lifecycle and five packaging cases.
[OG14 implementation and canonical proof](phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain commands, hashes, first failures and resource measurements. Product
calculation/coverage/profile integration, full P09 scenarios, actual-source and
production acceptance remain open. Existing rendered scopes are reused only
after exact unchanged-input/artifact checks; no new browser result is claimed.
P07-W06 has a verified unmounted maps/domain slice: six native inventories cover
28 topology fixtures in both directions, independent geodesic metrics, explicit
or finite release-pinned public postal selection, signed pages, canonical inline
geometry, strict budgets, cancellation/recovered capacity and official-cache
preservation. Four ordinary domain race methods and current affected regressions
pass. Current full CI has 71 ordinary Go race methods. Prior explorer/map/foundation
rendered results are reused only after exact unchanged input/artifact checks.
[OG12 implementation and evidence](phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations/implementation.md)
retain first failures and limitations. Full W06/OG12 authenticated/private/original
scenario acceptance remains in progress; the POST route stays unmounted. No
source admission, new human action, active release or production claim follows.
Continue postal/routing/search priority before areas; login/sessions stay deferred.
P07-W04 public maps implementation is verified; full work-package acceptance awaits the original P06-W04 dependency. Verified scope: PIN search, canonical highlights, edge/corner pages,
API lengths, keyboard selection, coverage/failure states and stale-response guards
pass 80 fresh root/subpath browser cells. Current 120 map and 70 foundation
regressions, CI (67 Go methods), seven model checks and scoped native proof pass.
[Canonical W04 evidence](evidence/P07/P07-W04/manifest.json) retains first failures,
WebKit/picker fixes and exact visual reuse. P07-W05 actual India review waits on
P04-W06/source admission; source follow-up remains parked. Full OG11/scenarios,
physical devices, source/rights/coverage and production gates remain open.
P07-W03 is locally verified: seven new native inventories / 76 HTTPS schema
observations cover actual Valkey fallback/restart, signed release-pinned pages,
canonical inline geometry, ETags, bounds and concurrent serving snapshots.
Current affected graph/API/telemetry/lifecycle/packaging and full CI pass (67 Go
methods); exact-current database/import proof is reused. Four rebuilt root/subpath
browser asset sets exactly match prior rendered runs. [Canonical W03 proof](evidence/P07/P07-W03/manifest.json)
retains first harness failures and synthetic limits. Original full scenario,
actual-source, rendered explorer and production gates remain open.
P07-W02 is locally verified on tiny synthetic sources: eight native graph
inventories, 28 topology fixtures / 56 directed classifications, independent
GeographicLib length/gap oracles and the actual operator CLI pass. Exact
edges/corners are symmetric and deduplicated; proximity/quality findings stay
separate. Deterministic concurrent retries, immutable inputs, resource limits,
role denial and cancellation/rollback pass. Current postal API, database/import,
telemetry/lifecycle/packaging and local CI regressions pass (64 Go methods,
54 scaffold HTTP observations). The [canonical graph proof](evidence/P07/P07-W02/manifest.json)
and [OG11 implementation](phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/implementation.md)
retain failures and the bounded synthetic scope. No browser code or API schema
changed; existing rendered evidence is reused in its original scope. W04 UI, actual-source admission and full scenarios remain open;
source follow-up stays parked. P07-W01's nine native cases / 36 HTTPS observations
continue to pass with the new migration.
P06-W06 has a verified independent public-client slice: 80/80 fresh root/subpath
browser cells, six Go regression methods and 48 HTTPS observations per run pass.
Direct asset integration, z0–22/native overzoom, controls/filters/resize, exact
128-boundary membership, viewport convergence and graphics/resource recovery
are verified. Raw ingress confirms public requests omit the normal-navigation
cookie canary. [OG27 evidence and limits](phased-plan/06_IntegrationAndAcceptance/OG27_IndependentHostingIntegration/implementation.md)
retain first failures, superseded runs and the fixed mobile scale/attribution overlap.
Full W06/private/device/source/release acceptance remains open; current product
CI/W04 evidence is reused only after exact unchanged-input/artifact verification.

P06-W04 has a verified public maps implementation slice: 120 fresh root/subpath
browser cells, current CI and 70 foundation regressions pass. Full W04/OG09
acceptance remains in progress for deferred private/ACL, canonical detail and
stable administrative/postal source assertions. P06-W05 stays deferred.
P06-W03 is locally verified at root and subpath; the execution checkpoint is authoritative.
P06-W01 is locally verified: seven-layer synthetic archives, eight native
inventories and current local CI pass; two isolated builds match exactly.
P06-W02 is locally verified: ten public-hosting native inventories, 67 HTTPS
response observations, every native tile through both archive readers, six
current database regressions and local CI pass. Exact ranges, encoding, CORS,
conditional/cache identity, private-source denial and outage/corruption isolation
are verified in bounded synthetic scope.
Continue independent maps engineering when another maps task is blocked. Existing
P05-W01–W05 locally verified code/evidence is preserved; OG05 is not closed.
Scoped maps implementation dependencies are recorded separately from the unchanged
full completion/acceptance graph. Map-only proof cannot close authenticated or
source/operator gates. Source follow-up remains parked; no new human action, full scenario pass,
national build or active release is implied.

This section supersedes earlier historical next-step notes about identity work.

[Planning amendment verification](evidence/planning/maps-first/20261020T041628.578271Z/report.json): plan, contract, execution
and maps-first dependency checks pass. All 28 locally verified work-package
records and original scenario results are preserved; no application suite was
rerun for this documentation-only change. First failed planning/evidence checks
and their corrections are retained separately from the passing checks.


**Main plan:** implementation in progress. The supplemental plan stays separate.

| Work | Current result | Actual evidence |
|---|---|---|
| P00 / OG01 requirements and scope | Complete; 5 work packages locally verified, 16/16 contract-review cases passed | [Phase record](phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/implementation.md) |
| P01-W01 source-manifest and immutable intake | Locally verified; 18/18 source-tool tests passed | [Phase progress](phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/implementation.md) |
| P01 source acquisition/admission | Partial; 11 postal files and seven larger OSM PBFs received/preserved, tiny actual OSM engines exercised; exact provenance/terms/full quality open, political work deferred | [Feasibility dossier](evidence/P01/feasibility-dossier.json) |
| P02 / OG03 technology experiments | W01/W02/W04/W05/W06/W08 locally verified; five-project browser cells reconciled; physical touch/W03 and final W07 open | [Phase record](phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/implementation.md), [current evidence](evidence/P02/PROGRESS.json) |
| P03 / OG04 engineering foundation | W01–W06 locally verified (6/6); eight native lifecycle cases pass; remaining whole-unit scenarios stay open | [Implementation and limits](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/implementation.md) |
| P04 / OG06 ingestion and quality | W01–W05 locally verified; nine acquired-object, ten postal-domain, eleven quality/review, eight OSM preparation and ten inactive-job native cases pass on tiny synthetic inputs; W06 remains open | [Implementation and evidence](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md) |
| P07-W06 / OG12 bounded relations | Verified unmounted maps/domain slice; 6 native inventories / 28 pair fixtures / 56 directions, current affected regressions and full CI; authenticated/private/full acceptance pending | [Canonical proof](evidence/P07/P07-W06/manifest.json) |
| P07-W04 / OG11 postal explorer | Public maps implementation verified; full work-package acceptance pending; 80 explorer, 120 map and 70 foundation browser cells, current CI and scoped native proof | [Canonical proof](evidence/P07/P07-W04/manifest.json) |
| P07-W03 / OG11 cache/pages | Locally verified; 7 native inventories / 76 HTTPS schema observations, actual Valkey/database recovery and current affected regressions | [Canonical proof](evidence/P07/P07-W03/manifest.json) |
| P07-W02 / OG11 exact graph | Locally verified; 8 native inventories, 28 pair fixtures / 56 directions, independent metrics, actual CLI and current affected regressions; synthetic only | [Canonical proof](evidence/P07/P07-W02/manifest.json) |
| P07-W01 / OG11 postal APIs | Locally verified; nine native cases, 36 HTTPS responses, four postal race methods and current affected regressions pass; UI/source/full acceptance gates remain open | [Canonical proof](evidence/P07/P07-W01/manifest.json) |
| P06-W01 / OG08 basemap archives | Locally verified; eight native inventories pass, including seven layers, exact IDs/geometry/zooms, reproducible builds and 127/128/129 feature limits | [Implementation and evidence](phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/implementation.md) |
| P06-W02 / OG08 public hosting | Locally verified; ten native inventories, 67 HTTPS observations, exact PMTiles ranges, gzip/identity/ETag/CORS and read-only public-source checks pass | [Canonical proof](evidence/P06/P06-W02/manifest.json) |
| P05 / OG05 identity | W01–W05 locally verified in shared engineering scope; five native recovery inventories, ten recovery / twenty identity / seventy foundation rendered cells and affected regressions pass; full feature/scenario acceptance remains open | [Identity record](phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/implementation.md) |

## Required human actions

1. [OG02: received files, recovered download metadata and parked source follow-up](phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/human-responsibility.md).
2. [OG03: current environment notes](phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/HumanResponsibility/human-responsibility.md). Docker and browser permission/access are resolved. The user requested isolated reusable E2E; current browser/emulation tests are agent-owned work. Android/iPhone/desktop support is confirmed; physical-device evidence remains pending.

OG04 also records the fulfilled [browser access action](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/HumanResponsibility/human-responsibility.md). These files give exact steps, required outputs and affected work. No passwords,
OTP/API keys, paid production provisioning or national builds are requested.

## Verified and limited

Actual commands and failed/passing run evidence are retained under `evidence/`.
The initial P00 boundary-fixture failure and its correction are recorded in
OG01's actual lessons. A final contract-helper classification issue was also corrected with independent field-boundary tests and all affected proof was refreshed; previous proof versions are preserved. OG02 is unfinished and has no lessons file.

The earlier incomplete OSM sample is retained. A new tiny actual sample has
2,321 nodes, 280 ways, 2 relations and zero missing references in its returned
set; native graph/archive/route/matrix/map-matching and tile decoding support
bounded interoperability. The user supplied 11 postal-format/preview files;
all immutable copies match their upload hashes. Both GeoJSONs have 19,312 PINs;
nine representation differences are valid/topologically equal in sampled
PostGIS checks. Uploaded PMTiles serving/decoding also passed. Exact official
provenance, source dates, terms, separate directory, full-source quality, DEM
and source admission remain open. Commercial/public use is confirmed, with
MapsDataApprover as the source review role. Political/coverage acquisition is
deferred by user; no current human political-data action is requested.
See the [detailed source review](phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/source-review-2026-10-19.md).

Separately, reference-complete self-authored fixtures now build a real Valhalla
graph and Planetiler archive. PostGIS/Martin SQL tiles and Martin archive tiles
decode correctly. The graph/archive probes run on native arm64 and emulated
amd64. Go compiler/runtime probes run in three platform cells. Five Python
tooling tests and 13 editor logic tests passed, with actual type checks,
capability findings and raw logs retained. These are supporting experiments;
P02-W01/W04/W05/W06/W08 now have local engineering acceptance. Current isolated browser tests are recorded separately below; physical touch and final version lock remain open.

The native editor rejects holes/MultiPolygon, so a thin composition prototype
keeps those requested features in scope. Its local preview is built at
`http://127.0.0.1:8765/`. Actual desktop pointer/keyboard and narrow-layout
checks pass 44/44 supporting assertions, including native vertex insert/drag/delete,
hole/multipart reload, undo/redo through style changes and invalid input. Three
observed defects were fixed and failed evidence retained. A separate updated preview now implements new-ring operations and serialized durable component IDs with 30 passing document/vendor tests. Its current browser lifecycle and physical touch acceptance remain open. Exact graph/direction/ambiguity guards are separately verified for the routing/metadata candidate. National capacity, complete product UI, full product APIs and production deployment remain unclaimed. First-party
application service tests: four top-level scaffold methods with 47 actual HTTP response checks; actual third-party engine probes are
recorded separately.

## Resume

Read OG01 lessons and the active phase files. Check `execution/STATE.json` and
`execution/CHECKPOINT.json`. Obtain/verify the requested inputs, retain explicit
gates, then continue by exact task dependencies. Do not regenerate completed
phase files or reset data. The checksum-pinned Go SDK is available under
`.tools/go/go1.27.2-darwin-arm64/go/`; Docker is verified. Finish P02 decisions
and required runtime/domain scenarios before dependent acceptance or final lock.

Useful commands: `make contracts-check`, `make contracts-test`,
`make source-tests`, `make doctor`, and
`python3 tools/validate_execution.py --write-report`. Technology commands and
their precise limits are in [the experiment README](experiments/P02/README.md).

## Latest source receipt

Seven actual OSM extracts (India and six regions, 3.42 GB total) now match dated
Geofabrik checksums and have verified immutable copies/header timestamps. A
bounded smallest-region relation scan confirms administrative boundary data.
No national import/build or production source approval was performed. See
[latest OSM review](phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/osm-extract-review-2026-10-19.md).

## Current foundation and resume

The root is now a local Git repository with nothing staged or committed. Go edge/spatial/routing and a typed React client are implemented as a foundation; no active map/data/graph is advertised. Browser build and HTTP contract checks pass; new foundation rendered UI remains unverified; browser access is available and automation is now authorised. The earlier editor browser run is historical evidence for that build. [OG04 human action steps](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/HumanResponsibility/human-responsibility.md) record the access issue; backend/data/CI work continues.

The local foundation preview is on 8784 with edge 8780; the old editor preview is retained. Disposable Compose fixture resources were removed. Current next work is W03 dependency/release readiness and recovery, then W04 migrations/roles/fixtures and W06 lifecycle. P02 remaining capabilities continue by exact dependencies. Source checks additionally assembled one actual regional boundary, verified its complete selected references and valid PostGIS geometry, and rejected a deliberately missing member; this does not establish full-country boundary correctness.

## Latest verified continuation

P02-W06 passed 19 frozen topology cases (38 directed classifications), six independent GeographicLib distance/length comparisons at 10°/30° latitude, and 21 spatial query plans over 902 geometries / 4,896 vertices. Microscopic gaps stay diagnostics, point contacts stay non-neighbours, and a positive microscopic shared edge remains an edge without rounding. Stored EWKB hashes are unchanged. The benchmark records a first query after a database restart separately from 20 warm measurements; OS/VM cache was not evicted and no national capacity is inferred. [Exact experiment and scope](evidence/P02/postal-topology/20261019T105817.972658Z/report.json).

The actual local TLS fixture now verifies trusted SAN/chain, rejects mismatched Host/SNI and untrusted CA, preserves `/maps-service/` assets/API/redirects, blocks private ports by DNS and direct IP, and preserves data after database/cache stop/restore. [Raw proof](evidence/P03/tls-recovery/20261019T105907.283534Z/report.json). P03-T005/T007/T009 pass; full ready identity/data recovery and future authentication redirects remain open, so W03 is not yet accepted and W04 is not activated. No new human input is needed for continued backend/experiment work.

P02-W04 is now locally verified: actual Go/native-engine profiles, matrix units, precise protobuf partial/repeated directed edge walks and conservative parallel/flyover ambiguity. [Current proof](evidence/P02/P02-W04/manifest.json). Metadata and typed controls have separate accepted engineering proofs; native matching confidence alone cannot bind metadata.

P02-W05 is now locally verified: generic Go metadata storage, exact directed-interval binding and saved-path revision isolation, with native requests proving descriptive values do not change routing. [Current proof](evidence/P02/P02-W05/manifest.json). W08 explicit native controls are now locally verified; remaining browser/editor/source gates stay open.

P02-W08 is locally verified from 50 native checks with pre-routing legality/current-state guards. A first weak path oracle missed a forbidden low-road segment; that acceptance was invalidated and preserved, then replaced by a stronger regression and corrected proof. [Current proof](evidence/P02/P02-W08/manifest.json). Unknown restrictions stay unsupported and conflicting preferences reject; this is not product RBAC or production routing acceptance.


## Current local previews and remaining Phase 1 gates

Planning/feasibility now has **12 of 18 work packages locally verified**:
OG01 5/5, OG02 1/5, OG03 6/8. This count is work-package progress, not a
percentage of total implementation effort or production readiness.

- Editor lifecycle: `http://127.0.0.1:8785/`; stable part/ring identities, explicit new holes/parts, structural and vertex undo/redo, stale/invalid atomic rejection. **30 unit/vendor tests passed**; current browser/emulated lifecycle is verified, physical touch remains open. Historical 8765 editor is unchanged.
- Tiny cartographic map: `http://127.0.0.1:8787/`; actual archive layers, matching style, pinned local fonts and native glyph coverage pass. Tile/font service: loopback 8786. Actual rendering/local runtime network is verified; limited Indic samples were visually inspected. Full typography/product acceptance remains separate.
- Exact commands, failed attempts, hashes and flow diagrams: [OG03 implementation](phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/implementation.md).

Browser access is now available after the earlier setting/tool mismatch. The
user explicitly requested reusable E2E. No repeat permission, toggle, raw map
upload or device/platform decision is needed for agent-owned browser checks.
Source provenance/rights/directory/DEM and deferred political gates remain
separate. Foundation readiness/recovery work also remains unfinished.


## Browser setting confirmation received

The user confirmed **Already enabled, still blocked** and supplied a screenshot
showing Browser enabled. It is preserved with a verified copy hash in
[OG03 HumanResponsibility](phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/HumanResponsibility/checklist.md).
That explicit @Browser retry failed before opening 8765; subsequent native IAB
interaction succeeded. The setting confirmation and effective access are now
fulfilled. The earlier failure remains historical evidence. No repeat toggle
or full-CDP request is needed. Isolated E2E implements the user's later request.


## Current automation and available map data

Repeatable browser work now uses `python3 scripts/e2e/run.py`, with pinned
Chromium/Firefox/WebKit and Android/iPhone emulation, owned fixtures, zero
retries and retained first failures. The rule is linked from every main and
supplemental phase plan; the trackers and feature activation remain separate.
See [the current E2E phase record](phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/implementation.md).

The prior full run stopped with 39 passing cells, one failure and 20 unrun;
selective follow-ups exposed/fixed touch-status handling and an ambiguous
small-scale drawing fixture. Three affected Android-emulation tests passed.
Follow-up runs now provide 58 validated passing cells and two explicit inapplicable
emulated pointer cells, reconciled against unchanged application/test inputs.
This is combined original/selective evidence, not a fresh full-suite pass.

Actual Bengaluru streets/buildings/water render at `http://127.0.0.1:8788/`
from the already-built tiny real OSM archive. The uploaded India PMTiles contains
postal boundaries, not a national street basemap. Raw India OSM is also present.
Planetiler builds vector archives, Martin serves them and MapLibre renders the
local style/fonts. No new national build, source admission or deployment ran.
Physical-device evidence, source rights/directory/DEM and final lock remain open.

Current [canonical W02 proof](evidence/P02/P02-W02/manifest.json) accepts tiny map rendering/local assets. [Combined browser evidence](evidence/P02/e2e/20261019T134836.064497Z-combined/report.json) accepts P02-T002–T006, with first failures preserved. W03/T007 physical touch and W07 final lock remain open. No new browser permission or raw India upload is requested. Foundation readiness/recovery continues as independent ordered work.


## Postal source follow-up parked by user

On 2026-10-19 the user supplied file-properties evidence and asked to park the
remaining source information. Saved WhereFroms metadata was recovered from six
exact Downloads counterparts with matching uploaded-file SHA-256: Bharatlas/R2
for the Datagov files and Kaggle storage for the other GeoJSON. The explanatory
screenshot is preserved/hash-verified in OG02 HumanResponsibility. Remaining
upstream official publisher/version, effective dates and exact terms review are
deferred, not approved. No repeat source-info upload, metadata research or new
directory acquisition is requested now. Directory purpose was explained; its
existing planned scope remains. Independent implementation can continue.
[Detailed findings](phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/download-properties-review-2026-10-19.md).

## Directory and boundary metadata supplied after deferral

The new CSV supplies the previously missing separate post-office directory:
165,627 records, 19,586 distinct PINs. Six inspector tests and full-file independent
count reconciliation passed. A PIN set comparison reuses the verified existing
boundary index: 19,302 shared, 284 directory-only and ten boundary-only. Missing/
invalid/suspect coordinates and duplicate identity candidates are recorded for
later quality work; original values are retained. No application import ran.

The new PDF supplies boundary catalogue metadata, a 2025-06-30 catalogue date and
the label Open Government License, India. Full terms/exact-version applicability,
effective dates and source admission remain pending. These PDF claims do not
establish the separate CSV's metadata. Both originals/copies were SHA-256 verified;
20 source/preview/metadata files are now recorded. Remaining follow-up stays
parked, with no new human action requested. Main work-package/scenario acceptance
and the research supplemental plan are unchanged.
[New findings](phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/directory-metadata-review-2026-10-19.md).

## Historical handoff: W04 migrations, roles and fixtures

P03-W03 infrastructure is now locally verified: bounded Go dependency checks,
real authenticated PostGIS/Valkey outage recovery, stale/deadline/cancellation
safety, and refreshed private-network/TLS/base-path proof. Current foundation
checks pass **13 top-level Go tests and 50 actual HTTP schema checks**; local CI,
module checksum verification and the web build pass. Both deliberate CI controls
reject their defects. Failed runs and previous proof versions remain preserved.
[Canonical W03 proof](evidence/P03/P03-W03/manifest.json).

The earlier note requiring full ready data/identity before W03 acceptance added
a cycle: identity P05-W01 depends on W03, while source staging P04-W01 follows
W04 which depends on W03. W03's actual acceptance is infrastructure isolation
and proxy/TLS configuration; it is now met. Full P03-T008 ready-data/identity
recovery and future P03-T010 authentication redirects remain open. Runtime
release/identity checks fail closed and no map/graph/feature is advertised.
This does not close OG04 or claim production readiness.

Continue P03-W04 forward transactional migrations, least-privilege service roles
and deterministic synthetic fixtures, then W06 by its W04/W05 dependencies.
Reuse [the readiness automation](docs/development/READINESS.md). No new human
action, source-info follow-up, national build, paid provisioning or replacement
of current previews is required. P02 physical-device/final-lock and source
admission gates remain separate. Exact evidence and retained first failures are
in the [owning implementation record](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/implementation.md#current-continuation-w03-infrastructure-accepted).

## Historical handoff: W06 complete development lifecycle

P03-W04 migrations, service DB roles and synthetic fixtures are now locally
verified. OG04 has **5 of 6** work packages locally verified. Six native database
integration cases pass, including two overlapping actual migration CLI processes,
transactional failure recovery, independent service credential denials and
idempotent non-overwriting fixtures. Current local CI passes **15 ordinary
top-level Go race tests** and **50 actual HTTP schema checks**, and now compiles
integration-tagged sources. Both deliberate CI rejection controls pass.

[Canonical W04 proof](evidence/P03/P03-W04/manifest.json) and the
[owning implementation record](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/implementation.md#current-continuation-w04-migrations-roles-and-fixtures-accepted)
retain exact commands, hashes, the failed intermediate compile and the corrected
run. Previous canonical CI/scenario proof versions are preserved. Reusable native
command: `make database-test` (or `python3 scripts/implementation/probe_database.py`);
the Go operator contract and forward recovery are in
[DATABASE.md](docs/development/DATABASE.md).

Continue P03-W06 doctor/dev-up/dev-down/migrate/fixtures/validate by its accepted
W04/W05 prerequisites. Ordinary shutdown must preserve acknowledged state;
destructive reset must remain a distinct explicit action. Reuse the existing
Go database tool and database/readiness automation. No new human input is needed.
Original documents, previews and source uploads remain preserved. No map/data
release was activated and no UI changed. Source admission, P02 physical-device/
final-lock, ready identity/data recovery and production acceptance stay open.

## Current continuation: W06 locally verified; finish remaining foundation acceptance

P03-W06 now supplies `make doctor`, `dev-up`, `dev-down`, `migrate`, `fixtures`,
`validate`, `dev-status`, explicit `dev-reset` and reusable `lifecycle-test`.
The owned stack defaults to loopback 8790 and preserves existing previews.
All **6 of 6** OG04 work packages have scoped local engineering acceptance;
OG04 itself remains in progress until its required acceptance finishes.

The [current native run](evidence/P03/lifecycle-commands/20261019T160448.681162Z/report.json)
passes eight cases: missing-tool diagnosis, measured resource refusal, pinned
boot, explicit/idempotent DB actions, persisted area/revision/geometry across
normal shutdown, denied implicit reset, bounded cancellation and actual CI.
The command stops in 1.1 seconds; its real DB connection releases in 1.8 seconds.
Five foundation Python tests, 15 ordinary top-level Go race tests and 50 actual
HTTP schema responses pass in CI. Both secret/schema rejection controls pass.
These are native integration/CI results, not rendered browser E2E.

[Canonical W06 proof](evidence/P03/P03-W06/manifest.json),
[operator guide](docs/development/LIFECYCLE.md) and
[owning record](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/implementation.md#current-continuation-w06-development-lifecycle-accepted)
retain commands, hashes and first failures. Prior W04/W05 proof versions remain
in adjacent history folders; unchanged W04 native evidence was reused with the
current CI/command documentation. No database implementation or UI changed.

Next, finish independent foundation hygiene/telemetry and rendered UI acceptance.
P03-T019 has measured resource-admission proof only; physical constrained-volume/
VM-exhaustion variants remain open. T008 ready identity/data recovery and T010
auth redirects await their owning integrations. P04-W01/P05-W01 are dependency
eligible, with tiny fixtures and their exact plans required before work. No
new human input, source follow-up, national build or paid provisioning is needed.
Original source documents, uploads and existing resources are preserved.

## Current continuation: hygiene and foundation browser acceptance

P03-T016 now passes five native Git/archive/build-context/image-export cases.
A real force-staged local-environment guard gap was fixed with an independent
regression. The fresh foundation browser inventory passes **60/60** cells across
five browser/emulation projects and both `/` and `/maps-service/`, with zero
skips, automatic retries or flaky results. Desktop/emulated-iPhone screenshots
were visually reviewed. Actual availability/retry uses the owned Go edge;
HTTP fault tests are explicitly synthetic. The P02 map/editor suite is unchanged.

[Current evidence, exact commands and retained failures](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/implementation.md#current-continuation-repository-hygiene-and-foundation-ui-accepted)
records six Python tests, 15 ordinary top-level Go race tests, 50 actual HTTP
schema observations and both CI rejection controls. Seventeen affected canonical
manifests were versioned/refreshed for the repository-policy change; earlier native
database/lifecycle results are explicitly reused unchanged, not new runs.

OG04 stays in progress with all six work packages locally verified. Continue
**P03-T018 request telemetry/privacy canaries** next. Ready identity/data recovery,
future authentication redirects, physical constrained-resource variants and
physical devices remain open. P04-W01/P05-W01 remain dependency-eligible. No source
follow-up, admission, national build, paid provisioning or production acceptance
was activated. Existing previews, uploads, original documents and data are preserved.

The final source guard also caught the screenshot-embedded raw browser JSON
exceeding the source size cap. It is now ignored by Git and retained locally
with exact manifest hashes. The affected five-case native hygiene run passed
again; the unchanged 60-cell browser result was reused. The initial failed final
check and both canonical-proof refresh versions remain preserved.

## Current continuation: request telemetry and privacy locally verified

P03-T018 now passes: safe generated request/error/trace correlation, JSON
request/server and child-handler spans, fixed metric labels, internal metrics
with public-proxy denial, and synthetic token/address/coordinate/metadata
canaries. Panic/cancel/concurrent/unknown-label cases and actual loopback
edge/spatial/routing processes are covered. Reusable command: `make telemetry-test`.
[Implementation, exact commands, hashes and failure history](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/implementation.md#current-continuation-request-telemetry-and-privacy-accepted).

Current CI passes six Python methods, 18 ordinary top-level Go race methods and
51 HTTP schema observations (50 foundation cases plus one injected panic
endpoint). Dependency/TLS recovery, eight native lifecycle cases and five native
hygiene cases pass. A fresh foundation browser run passes **60/60** cells with
zero skips/automatic retries; its launch/screenshot failures and two-cell
selective retry remain separate. The first lifecycle inventory failure caused
by concurrent owned-fixture cleanup is retained; its independent rerun passes.
Six unchanged native W04 database cases are reused explicitly.

[Canonical T018 proof](evidence/P03/scenarios/P03-T018/manifest.json) versions
prior P03 acceptance with current evidence. OG04 stays open for T008 ready
identity/data, T010 auth redirects and remaining T019 constrained-resource
variants. Continue isolated bounded T019 cases next; P04-W01/P05-W01 are also
eligible by exact prerequisites. Distributed DB/engine traces, physical devices,
source admission and production acceptance remain separate. Original source
documents, uploads, previews and active resources are preserved; no new human
input, national build or paid provisioning is required. No whole-unit lessons
file is created.

## Current continuation: bounded resource failures locally verified

P03-T019 now passes five isolated native cases. A reproduced runtime-filesystem
admission defect is fixed: doctor and build preparation check both repository
and runtime free space before creating partial work. Real artifact staging hits
ENOSPC on an 8 MiB tmpfs; a capped synthetic child is kernel-confirmed OOM-killed
at 64 MiB; retry preserves the acknowledged checkpoint and exact Go artifact
hash. Independent sentinel data, original specifications, locks and all existing
containers are preserved. This is contained resource-failure evidence, not
whole-host/VM exhaustion or production capacity.

Affected regressions pass: **eight lifecycle cases, five native hygiene/build
cases, seven Python tests, 18 Go race tests, 51 HTTP schema observations and both
CI rejection controls**. No UI changed; the unchanged prior 60-cell browser
inventory is reused explicitly. First fixture/application failures and an
incorrect CI helper input selection remain retained separately from passing
runs. Twenty-three affected canonical manifests were versioned/refreshed.

[Canonical T019 evidence](evidence/P03/scenarios/P03-T019/manifest.json),
[exact commands and failures](phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation/implementation.md#current-continuation-constrained-resource-acceptance)
and [resource/recovery guide](docs/development/RESOURCES.md) define the scope.
Reusable command: `make resource-test`.

OG04 remains open for T008 ready identity/data recovery and T010 authentication
redirects. Continue **P04-W01 synthetic ingestion staging** under OG06 by its
accepted P03-W04/P01-W01 prerequisites; P05-W01 is also eligible. No new human
input, source follow-up, national build, paid provisioning or whole-unit lessons
is required. Originals, uploads, existing previews and data are preserved.

## Current continuation: acquired-object validation and staging accepted

**P04-W01 is locally verified.** The Go ingestion command verifies an acquired
object's hash before parsing, enforces tiny plain/gzip byte limits and explicit
CRS, rejects malformed/unsafe inputs, and atomically writes candidate-scoped
PostGIS staging. A separate restricted role has no serving-table write or
admission/activation capability. Original geometry, canonical 4326 coordinates
and separate display derivatives remain distinguishable.

**Nine native cases pass**, covering P04-T001–T007 at the synthetic staging
boundary, actual P01 manifest compatibility and six database-role denials.
Compressed/plain acquired and expanded gzip L−1/L/L+1 cases pass. Actual worker
cgroup peak is 58,097,664 bytes under a 268,435,456-byte cap; this is bounded
fixture resource evidence. No actual India source or active product release was
admitted. [Canonical proof](evidence/P04/P04-W01/manifest.json) and
[commands, failures and scope](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md)
retain the evidence.

The forward migration and new ingestion role pass **six native database cases,
eight lifecycle cases, five native hygiene/build cases, seven Python methods,
24 ordinary Go race methods and 51 HTTP schema observations**. Affected prior
foundation proof is versioned/refreshed. Unchanged browser and other named
foundation implementations reuse their prior scoped evidence explicitly; no
fresh browser run is claimed. The initial fixture-permission failure and a
premature integrity check during proof refresh remain preserved separately.

Continue **P04-W02 tiny synthetic postal entity/provenance import** under OG06.
P04-W04/W05 are also eligible by exact prerequisites. OG04 remains open for T008
ready identity/data and T010 authentication redirects. Source follow-up stays
parked; no new human input, real-source import/admission, national build, paid
provisioning or whole-unit lessons are due. Originals, uploads, existing previews,
failed evidence and unrelated resources are preserved.

## Current continuation: postal entities, provenance and coverage accepted

**P04-W02 is locally verified.** The Go importer keeps offices, PINs, source
features and polygon parts separate, retains exact source/record provenance,
reports missing/conflicting data, rejects duplicate IDs and preserves valid holes
and islands. Full canonical coverage checks distinguish supported coverage from
political display and reject unsupported components without clipping.

**Ten native cases pass**, including 20 actual command invocations and six
permission denials. The fixture has four offices, four PINs, two boundary features,
three polygon parts and two coverage regions. Measured whole-worker peak is
37,150,720 bytes under a 268,435,456-byte cap. Reusable command:
`make postal-import-test`. [Proof](evidence/P04/P04-W02/manifest.json) and
[exact commands, hashes and retained attempts](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#p04-w02-postal-domain-import-and-coverage-accepted)
record the scope.

Affected regressions pass: **nine W01 ingestion cases, six database cases, eight
lifecycle cases, five hygiene/build cases, seven Python methods, 26 Go race
methods and 51 HTTP schema observations**. The initial database regression caught
two outdated migration-count assertions; its failure and corrected rerun remain
separate. Prior foundation proofs were versioned/refreshed, and unchanged UI and
other named implementations explicitly reuse their prior scoped evidence.

Next is **P04-W03 quality and repair review** under OG06. Actual-source follow-up
stays parked. No actual India source import/admission, national build, paid
provisioning, production release or whole-unit lessons were performed. OG04
T008/T010 remain open. Originals, uploads, previews and unrelated resources are
preserved; no new human input is required.

## Current continuation: quality, quarantine and explicit review accepted

**P04-W03 is locally verified.** The Go QA command preserves invalid source
geometry unchanged, creates separate repair previews and requires hash-bound
explicit review. Split/collapse/collection output, canonical/display lineage,
WGS84 area/perimeter and stratified state/PIN/island drift are explicit. Review
approval cannot import, publish or admit data.

**Eleven native cases pass**, with 29 actual command invocations, 13 retained
reports and six review receipts. Tests include the 31/32/33 feature limit,
nonfinite/range rejection, valid holes/islands, source JSON preservation, a tiny
positive canonical edge lost in its display derivative and two-latitude metric
oracles. Whole-worker peak: 38,662,144 bytes under a 268,435,456-byte cap.
[Canonical proof](evidence/P04/P04-W03/manifest.json) and
[exact commands, failures and scope](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#p04-w03-quality-quarantine-and-explicit-review-accepted).
Reusable command: `make quality-test`.

Current CI passes seven Python methods, 30 ordinary Go race methods, integration
compilation and 51 HTTP schema observations, plus vet/locked modules/client
build/contracts. Prior native/browser implementation is unchanged and its
scoped evidence is reused explicitly. Thirty-eight affected canonical manifests
were versioned for the appended Makefile target. The first native failure
exposed geography distance tolerance collapsing a microscopic gap to zero; the
corrected, labelled diagnostic and all first-failure artifacts are retained.

Next is **P04-W04: bounded reference-complete OSM and public feature/POI inputs**.
W05 is also eligible. Source follow-up stays parked; no actual India import,
source admission, national build, paid provisioning or whole-unit lessons were
performed. W06 and OG04 T008/T010 remain open. Originals, uploads, previews and
unrelated resources are preserved; no new human input is required.


## Current continuation: OSM inputs and owned public subset accepted

**P04-W04 is locally verified.** The bounded Go OSM XML command checks all way
and relation references, preserves original grade/access/turn topology and
prepares hash-pinned graph/basemap/search inputs. Its indexed inactive public
feature/POI subset keeps type-qualified string IDs and explicit unknown fields
across releases. Source/config/source-manifest snapshots remain exact.

**Eight native cases pass**, with 14 actual command invocations. Worker peak is
36,339,712 bytes under a 268,435,456-byte cap. Reusable command:
`make osm-input-test`. [Proof](evidence/P04/P04-W04/manifest.json) and
[commands, retained failures and scope](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#p04-w04-osm-build-inputs-and-owned-public-subset-accepted).

All seven affected regression suites pass: database, ingestion, postal, quality,
lifecycle, hygiene/build and local CI. CI passes seven Python methods, 33 Go race
methods, integration compilation and 51 HTTP schema observations plus the
remaining locked build/contract gates. A collector-only lifecycle-report
ambiguity was fixed by replaying retained outputs; passing suites were not
repeated. Forty-four prior proofs were versioned for migration 0004, its test
count/future-version update and the appended Makefile target. No rendered UI
changed; previous scoped browser/engine evidence remains explicitly reused.

Next is **P04-W05: checkpointed jobs, quotas, retry/idempotency and inactive
candidate cleanup**. W06 still waits on W05/P01-W05. Source follow-up stays
parked. The adapter is plain bounded XML; actual PBF/large-source import, engine
builds, source admission and production acceptance remain open. No new human
action, actual India import, national build, paid provisioning or whole-unit
lessons were performed. OG04 T008/T010, originals, uploads, existing previews and
unrelated resources remain preserved.

## Current continuation: checkpointed inactive jobs accepted

**P04-W05 is locally verified.** The Go job command adds durable checkpoints,
source/config identity, concurrent/repeated job deduplication, lost-commit
reconciliation, worker/scratch/retry quotas, explicit parser/SQL cancellation
and owner-safe failed inactive scratch cleanup. Histories and originals remain.

**Ten native cases pass**, including actual SIGKILL recovery with unchanged
parser output, real 2 MiB tmpfs ENOSPC and retry, signal/SQL/parser deadlines,
cross-workspace locking and preserved live synthetic serving data. Worker peak:
43,479,040 bytes under a 268,435,456-byte cap. Reusable command:
`make ingestion-jobs-test`. [Proof](evidence/P04/P04-W05/manifest.json) and
[exact commands, failures, hashes and limits](phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md#p04-w05-checkpointed-inactive-jobs-accepted).

Current CI passes seven Python methods, 39 Go race methods, integration
compilation and 51 HTTP schema observations plus vet/locked modules/client
build/contracts. The Makefile change only appends the new target; 48 affected
prior manifests were versioned. All earlier implementation inputs are unchanged
and their scoped native/browser/engine evidence is reused explicitly. First
failures and the intermediate passing run remain separate from the final pass.

**P04-W06 remains blocked by P01-W05/source admission and rights gates.**
Source follow-up stays parked. Next independent work is **P05-W01 under OG05:
OIDC/BFF sessions, privileged MFA and test identities**; its P03-W02/W03
prerequisites are accepted. No new human action is required. Other job adapters,
actual India import, national builds, production readiness and whole-unit
lessons remain unclaimed. OG04 T008/T010, originals, uploads, current previews,
unrelated resources and failed evidence remain preserved.

## Current continuation: OIDC/BFF identity accepted (2026-10-20)

**P05-W01 is locally verified.** The Go BFF implements browser/session-bound
one-use state, S256 PKCE and nonce, exact issuer/audience/subject/time validation,
privileged `pwd`+`otp` MFA, secure opaque server-held cookies, session rotation,
expiry/logout and current signer revocation. The typed browser has rendered
Sign in/MFA/Sign out controls. Tokens do not enter browser persistent storage or
final app URLs. Sessions are bounded and single-process; restart logs out all
sessions. Resource grants and production identity acceptance remain separate.

**Seven native cases and 20 fresh rendered identity cells pass** across five
projects at root and `/maps-service/`. The foundation regression passes **60/60**;
current CI passes seven Python methods, 47 ordinary Go race methods and 54 HTTP
schema observations plus integration compilation, vet/locked modules, generated
types/client build and contracts. Five native packaging/hygiene cases pass.
[Canonical proof](evidence/P05/P05-W01/manifest.json) and
[commands, failed attempts, hashes and limits](phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/implementation.md).
Reusable commands: `make identity-test`, `python3 scripts/e2e/identity.py`, and
`python3 scripts/e2e/identity.py --base /maps-service/` (run browser suites serially).

First failures are retained: double-slash config, shared test HTTP client/cookie
jar and race, a provider-burned code oracle, sandbox launch, fixture referrer
policy, overlapping browser timeouts, OTP replay and an exact OTP step-boundary
race. Per-project identities and a bounded pre-submission fresh-step wait fix
the OTP fixtures without automatic retry or weakened MFA. Sixty prior manifests
were versioned; current emitted frontend/edge bytes match foundation evidence,
and unchanged scoped data/lifecycle/TLS/engine proofs are reused explicitly.

Next is **P05-W02: trusted scopes, ownership/grants and separate publisher
permissions**. W03/W04 wait for W02. P04-W06 still waits on source admission and
P01-W05; source follow-up stays parked. OG04 T008/T010, protected mutation cases,
full T032 grants/outbox variants, physical devices and whole-unit/production
acceptance remain open. No new human action, actual India import, national
build, paid provisioning, active release or whole-unit lessons were performed.
Originals, uploads, previews, unrelated resources and all failed evidence remain.

## Current continuation: trusted resource permissions accepted (2026-10-20)

**P05-W02 is locally verified.** The Go authority primitive uses current trusted
approvals and exact issuer+subject identity, derives private-draft ownership on
the server, enforces explicit resource grants and requires separate MFA publisher
entitlement. Domain changes, revision/epoch updates and a minimal redacted
permission journal share one locked transaction. This journal is not the W04
idempotent audit/outbox. Product API/representation integration remains with W03
and the owning domains; no product mutation or real publication was activated.

**Ten native BFF/PostGIS cases pass.** They cover anonymous/viewer denials,
role/owner forgery, editor A/B isolation, granted reads/edits, separate publish
scope, current approval/MFA/expiry, service-credential isolation, callback rollback
and both observed SQL-lock revoke/edit orderings. The native HTTP adapter uses
synthetic non-geographic domain documents and is compiled only for integration
tests. T001–T004/T023 gain support at that boundary; their full product/outbox/
representation/session procedures remain open. No new full scenario is accepted.
[Canonical proof](evidence/P05/P05-W02/manifest.json),
[commands, failed runs and scope](phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/implementation.md#w02-continuation-locally-verified),
and [integration contract](docs/development/PERMISSIONS.md) retain the details.
Reusable command: `make permissions-test`.

Affected regressions pass: **six database, nine ingestion, ten postal, eleven
quality, eight OSM, ten job, eight lifecycle and five hygiene/build cases**. The
current locked CI passes seven Python methods, 48 ordinary Go race tests and
54 HTTP schema observations, integration compilation, vet/modules, typed client
generation/build and contracts. Fifty-seven prior canonical manifests were
versioned for the appended target and migration-count/future-version assertions.
No existing migration, browser/route/OpenAPI code or dependency lock changed;
prior rendered/provider/TLS/readiness/telemetry/resource/engine evidence is reused
within its original scope. No fresh browser inventory is claimed.

First failures are retained: normal absence of an explicit grant wrongly
propagated `pgx.ErrNoRows`; a parent test helper obscured a later failure; a
statistics-barrier fixture had malformed SQL; and a database regression still
expected four migrations. All are corrected. A later ten-case passing native
run failed only its inventory guard when the concurrent database suite removed
its own labelled fixture. Exact retained Docker destroy events and that suite's
successful owner-checked cleanup reconciled the inventory without rerunning the
passing tests or waiving another disappearance. Later suites ran serially.

Next is **P05-W03**: authorisation across API/tile/search/export/history/jobs and
scoped machine access when needed. W04 is also eligible. P04-W06 still waits on
P01-W05/source admission; source follow-up stays parked. OG04 T008/T010, whole-unit
acceptance, production identity/publication and physical-device gaps remain open.
No new human action, actual India import, national build, paid provisioning,
active release or whole-unit lessons were performed. Originals, uploads,
previews, unrelated resources and all failed evidence remain preserved.

Final review also corrected anonymous private-versus-missing read status
disclosure. The current fresh ten-case native inventory passes the same-404
status/body assertion without an inventory exception. Fresh lifecycle/CI/
packaging passes; the unchanged database/data reports are reused only after
verifying every input/artifact hash. The initial W02 proof is retained in history;
the current canonical proof covers the correction. Next remains P05-W03.

## Current continuation: shared representation authorization verified (2026-10-20)

**P05-W03 is locally verified.** The shared Go boundary checks current authority
for API/MVT/list/search/export/history and durable export jobs, uses encrypted
actor-bound cursors and keeps responses private/no-store. Machine credentials
have explicit worker scope, expiry/revocation/rotation and shared client quotas;
they cannot read private user content. Actual feature adapters remain with their
owners; default binaries keep domain adapters unmounted.

**Thirteen native inventories pass**, including actual HTTPS/BFF/PostGIS,
decoded MVT privacy, revoked link/cursor/job denial, queued-status and inclusive
input bounds, and observed SQL barriers for both response/revoke orders.
Reusable command: `make delivery-test`. [Canonical proof](evidence/P05/P05-W03/manifest.json)
and [commands, hashes, review findings and limits](phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/implementation.md#w03-continuation-locally-verified).

Current affected regressions pass: six database, ten W02 permission, nine
ingestion, ten postal, eleven quality, eight OSM, ten ingestion-job, eight
lifecycle and five packaging cases. Current CI passes seven Python methods,
49 ordinary Go race tests, 54 HTTP schema observations and all locked
compile/vet/client/contract gates. 58 prior proofs were
versioned against retained source baselines and current regressions; unchanged
rendered/provider/engine evidence is reused explicitly. No new browser inventory
or full scenario is claimed. The original 12-case and intermediate 13-case runs
are retained separately from the final current-input proof. A baseline-snapshot
filename error caused the first lifecycle/CI failure; exact retained bytes now
use .go.snapshot, and current lifecycle/CI/packaging rerun separately from the
individually hash-verified reused native children.

Next is **P05-W04**: transactional redacted audit/outbox, idempotent mutations
and general CSRF/CORS/rate/payload controls. W05, owning feature integrations,
OG04 T008/T010 and whole-unit/production acceptance remain open. P04-W06 still
waits on P01-W05/source admission; source follow-up stays parked. No new human
action, India import, national build, paid provisioning or active release was
performed. Originals, uploads, previews, unrelated resources and all failed
evidence remain preserved. No whole-unit lessons file is due.


## Latest identity audit/control continuation (2026-10-20)

**P05-W04 is locally verified.** Go mutation transactions now commit one
redacted audit/outbox identity and durable actor/key/complete-command retry
receipt with the domain effect. Retries check current access; native tests
prove a real lost response, eight simultaneous duplicates, both revoke/replay
SQL orderings and complete rollback after a post-event failure. Shared request
controls enforce current-session CSRF, exact credentialed CORS, peer-IP and
verified-actor budgets, and wire/expanded gzip limits before expensive work.
Outbox delivery is at least once and its consumer must deduplicate event UUIDs.

`make controls-test` passes **ten native inventories**. Current affected suites
pass seven provider, ten permission, thirteen delivery, six database cases over
seven forward migrations, all five ingestion/quality/job inventories, eight
lifecycle and five packaging cases. Fresh rendered identity runs pass **20/20**
at root and subpath; current CI passes **52 ordinary Go race methods**,
seven Python methods, 54 HTTP observations and locked build/contracts checks.
[Canonical proof](evidence/P05/P05-W04/manifest.json) and
[implementation/limits](phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/implementation.md#w04-continuation-locally-verified)
retain exact commands, hashes, failures, explicit fixture budgets and prior-proof
reuse. A sandboxed browser launch failure is preserved separately from the
permitted fresh passing inventories.

Next is **P05-W05**: current revocation/inactive accounts, cache isolation and
session failure/private-state clearing. Feature-specific adapters/full
scenarios, distributed quota/deployment integration and whole-unit acceptance
remain open. No full scenario, source admission, India import, production
readiness, paid provisioning or whole-unit lessons is claimed. No new human
input is required; source follow-up stays parked and existing resources remain
preserved.


## Latest continuation — P05-W05 session and private-state recovery

P05-W05 is locally verified: current account checks invalidate disabled cookies;
new server reads recheck grants; the shared client clears registered private
state within an eight-second visible/responsive bound, clears on hidden/offline
events and fences late responses. A rendered test exposed and verified the fix
for sign-in after a stale expired cookie. Draft recovery is tab-memory only;
full-page sign-in/reload discards it. Product map/edit/search adapters remain open.

Five native recovery inventories and ten fresh root/subpath recovery cells pass.
Current provider/permission/delivery/control suites pass 7/10/13/10; twenty fresh
identity and seventy fresh foundation cells pass, with lifecycle/CI/packaging
regressions. Exact-current database/data/job evidence is explicitly reused after
hash verification. [Canonical proof](evidence/P05/P05-W05/manifest.json) and
[implementation, failures and limits](phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/implementation.md#w05-continuation-locally-verified)
preserve commands, first failures, screenshots/traces and source/build hashes.

Next safe work is **P06-W01 / OG08 PublicMapHosting**, using tiny owned fixtures
after reading its plan/checklist/validation and prerequisites. P04-W06 still waits
on source admission/P01-W05. OG05 whole-unit/full feature/scenario acceptance,
physical-device evidence, actual-source rights and production acceptance remain
open. No new human input or lessons file is due. Source follow-up stays parked;
original documents, uploads, previews and active releases remain preserved.

[Final integrity checks](evidence/P05/session-final-checks/20261020T040633.024231Z/report.json)
pass: 28 locally verified work packages, preserved scenario states and original
source hashes. This is engineering progress, not production acceptance.


## Latest maps continuation — P06-W01 regional archive build

P06-W01 is locally verified on a tiny self-authored source: Go preparation reuses
P04 validation, and a versioned Planetiler profile emits land, water, roads,
buildings, boundaries, labels and POIs with exact string references. Two isolated
builds produce the same 29 decoded tiles and identical 36,864-byte archives. Eight
native inventories pass, including zoom/Unicode/large-ID/geometry/seam oracles,
no-clobber, exact 127/128-feature acceptance and 129-feature whole-candidate
rejection, invalid polygon failure and preservation checks. Current local CI passes.

[Canonical proof](evidence/P06/P06-W01/manifest.json) and
[owner record](phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/implementation.md)
retain commands, hashes, first failures, fixes, measurements and limits. Archive
candidates remain inactive and unadmitted. Full integrated P06 scenario states are
unchanged; no new rendered map, actual-source coverage/rights, national build or
production acceptance is claimed.

Next is **P06-W02 / OG08 public hosting**, then W03 local styles/assets and W04
map UI. Identity remains deferred under the maps-first policy. Source follow-up
stays parked; no new human action or whole-unit lessons file is due.

[W01 final integrity checks](evidence/P06/archive-final-checks/20261020T044812.207567Z/report.json) retain the stale derived-index check and its repair, current proof/plan/contract results and preserved sources.

[W01 final integrity checks](evidence/P06/archive-final-checks/20261020T044904.485580Z/report.json) retain the stale derived-index check and its repair, current proof/plan/contract results and preserved sources.

## Latest public-hosting continuation — 20 October 2026

**P06-W02 is locally verified.** The bounded Go public snapshot, explicit Martin
sources/read-only SQL, versioned TileJSON/PMTiles, trusted local HTTPS, exact
ranges, encoding/conditional/cache/CORS and private-source denial pass ten native
inventories with 67 HTTP observations. Every MBTiles/PMTiles tile is checked
against the verified W01 archive. Six current database regressions and current
CI (54 top-level Go race methods) pass. Initial protocol/setup/regression failures
and subsequent corrections are retained. See [the phase record](phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/implementation.md)
and [canonical proof](evidence/P06/P06-W02/manifest.json).

Next is **P06-W03 local streets/dark styles and local assets**, then **P06-W04 map
UI**. Identity/session/private-overlay integration remains deferred. Full P06
scenarios, independent rendered client, source rights/admission, physical devices,
national resources and production remain open. Original documents, uploads,
previews, active-release state and failed evidence are preserved; no new human
action or whole-unit lessons file is due.

## Latest local-asset continuation — 20 October 2026

**P06-W03 is locally verified.** Streets/dark styles now use local licensed
fonts, glyphs and POI sprites with synthetic attribution and explicit unavailable
terrain/imagery capabilities. The Go asset snapshot binds exact operator URLs
and hashes; the typed browser verifier diagnoses missing resources and supports
Retry. A reusable Vite helper bundles the pinned renderer worker/shared module.

**40/40 fresh browser cells pass** across five projects at root and
`/maps-service/`, including Hindi/Kannada/Latin labels, both styles and recovery
from missing glyph/sprite/font resources. Four native Go methods, 43 HTTPS
observations per inventory and current CI pass; CI includes seven Python,
58 top-level Go race methods and 54 HTTP observations. Five actual screenshots
were visually reviewed. [Canonical evidence](evidence/P06/P06-W03/manifest.json)
and [the phase record](phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/implementation.md)
retain exact commands, hashes, six failed attempts and their corrections.

Next is **P06-W04 / OG09: product map shell, filters, inspector and map controls**.
The validation page is scoped engineering evidence. Full integrated scenarios,
other-script/language-wide acceptance, physical devices, actual India coverage,
source rights/admission and production remain open. Existing identity/private
integration stays deferred; originals, uploads, previews, unrelated resources,
inactive releases and failed evidence remain preserved. No new human action
or whole-unit lessons file is due.


## P06-W04 public maps slice — 20 October 2026

The actual configured product app now renders the local public map with
Streets/Dark styles, road/POI/highway presentation filters, release-qualified
feature inspection and a keyboard-accessible visible-feature list. Navigation,
scale, coordinates, consent-based bounded location and safe public view links
are implemented. The unconfigured app retains its previous unavailable-release UI.
State/PIN/private-area and elevation/imagery capabilities remain explicitly gated.

[Scoped proof](evidence/P06/P06-W04/manifest.json),
[owner record](phased-plan/04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection/implementation.md)
and [acceptance receipt](evidence/P06/map-acceptance/20261020T082228.134518Z/receipt.json)
retain two fresh 60/60 browser inventories (root/subpath), six native race methods,
five public-state methods, 47 HTTPS observations per base, current local CI and
70/70 foundation regressions. Browser retries are off. Earlier failed/incomplete
and selective runs remain separate. Desktop/iOS and supplemental Android ready
images were inspected; an earlier transient Android full-page capture is retained
and its cause is unconfirmed. Physical-device acceptance stays open.

Source documents, uploads, earlier previews, active-release state and all original
scenario outcomes are preserved. Sixty-four earlier proofs were versioned and
narrowly refreshed for the current shared client/CI boundary, with unchanged
backend/native scopes reused explicitly. This creates no new historical native
pass. W04 and OG09 remain in progress, with a separate verified public maps slice;
all nine complete OG09 scenarios and whole-unit lessons remain pending.

Next is **P06-W06 / OG27**, using the verified public slice under the maps-first
implementation schedule. Continue independent public map integration, including
complete gesture/viewport coverage; keep login/session/private overlays at the
end. No actual India/source-rights/admission, national build, paid provisioning,
production acceptance or new human action follows from these tiny fixtures.


## Maps integration review fixes — 5 November 2026

Prepared isolated review branches for the Maps Java integration, retaining
original acceptance evidence and adding zero original scenario passes. The
[review supplement](docs/integration/java-identity-runtime/README.md) records
relay role/quarantine, separate deadlines, safe correlation and coarse sign-in
metadata. The companion NewServerAndLocalStack DECISIONS owns exact unit/native/
mutation results and PR delivery. Real-data policy, graph/runtime composition,
private features, rendered page and Oracle/operator acceptance remain open.
No production-ready, deployment or whole-unit completion claim is made.


## Combined Java/Go runtime batch — 25 November 2026

Five original procedures passed on one owned Caddy → Java ApiGateway → Go edge →
Java IdentityService → PostGIS composition: **P05-T022, P10-T023, P15-T003,
XC-T010 and XC-T013**. The ledger is now 467/507 scoped, 128/168 delivery and
40 open. `acceptance_batch.py --finish` exits 2 with evidenced blockers.

The runs exposed three missing product pieces, now fixed:

- the edge mounts and gateway routes for area-metadata history, publish, withdraw
  and the public projection (ApiGateway `25fa101` on
  `codex/maps-production-integration`);
- an `area_metadata` record-grant kind (`internal/delivery/grants.go`, ApiGateway
  `c2cbdb1`).

Several harness oracles from the handoff contradicted the source and were corrected.

**Still open:**

- P05-T028 is user-scoped. The gateway refuses compressed request bodies with 415,
  which the user confirmed as the contract on 25 November (pinned by ApiGateway
  `33ef230`). The procedure's compressed 413 variant therefore has no supported path.
- P15-T007 needs staging.
- P13-T025 and P13-T028 need the admitted-source and full QA chain.

The [batch record](execution/maps-priority/next-java-combined-runtime/DECISIONS.md)
holds the corrections, mutation checks, gates and retained first failures. All
receipts keep `production_ready=false`. Native integration suites were not run.


## Compressed request bodies removed — 25 November 2026

Maps no longer accepts compressed request bodies anywhere. ApiGateway (`33ef230`) and the Go edge both refuse any
`Content-Encoding` with 415 before reading a byte. The edge's gzip decoders and its expanded-size limit are deleted,
and the contracts, contract validator, tests and docs are updated to match.

- **Rescoped:** XC-T011, which depended on the removed decoder, is now user-scoped like P05-T028.
- **Ledger:** 466/507 scoped, 127/168 delivery, 41 open.
- **Checks:** all four refusal guards went red under mutation. The area and metadata native suites pass on owned
  PostGIS; the metadata suite needed two test fixes first, and both failed runs are kept.
- **Records:** the five batch receipts were rebound to their recorded bytes and pass the audit again. STATE, the
  owning validation statuses and the remaining-work projection are synced.

[Record](execution/maps-priority/next-java-combined-runtime/DECISIONS.md#xc-t011-and-the-edge-decoder--25-november-2026).
