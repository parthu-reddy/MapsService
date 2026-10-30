# Local national routing build and read-only QA

The country worker is Go (`cmd/maps-national-routing`). Its independently
reviewed policy/recipe and source-use namespace do not reuse basemap authority.
The first local India attempt was approved on 29 October 2026: 4 GiB native RAM,
two CPUs, 32 GiB monitored output, an 8 GiB observed free-space floor and 90
minutes. Normal cancellation removes only the exact labelled native builder;
failed attempts remain. See the actual decision, command, first failures and
runtime checkpoint in `evidence/P04/national-routing/20261029T003143.088100Z`.

The running India feature workspace is <http://127.0.0.1:8810/>. Its current
directions and search still use separately pinned Bengaluru data. A raw country
graph must not be labelled accepted coverage or silently replace those services.
The build recipe has no admitted admin, timezone, elevation, traffic or transit
input. A successful native build does not certify country driving conventions,
access legality, route quality or ETA accuracy.

## Reusable engineering checks

Pure output/corpus guards and tiny original-source sampler tests:

```sh
.tools/pyosmium/bin/python -m unittest discover -s tests/national -v
```

These tests are also selected by the existing Maps93 campaign's
`--suite national-models` option and its default complete local campaign. The
default campaign adds less than a measured second for this selection; it does
not launch a country build. The initial 8 methods passed in 0.240 seconds; the current 12-method inventory adds four distinct failed-graph layout/reference diagnostics. Five
methods guard exact pins, failed/activated output, complete graph inventory,
duplicate keys and bounded profile-complete corpora. Three methods separately
check original OSM node/way geometry, missing/private source roads and retained
node bounds. These are engineering tests, not original scenario completion.

After a completed build, inspect the existing country source once, serially:

```sh
.tools/pyosmium/bin/python scripts/national/routing_samples.py \
  --source ABSOLUTE_ORIGINAL_OSM_PATH \
  --source-sha256 REVIEWED_SOURCE_SHA256 \
  --evidence NEW_ABSOLUTE_SAMPLE_DIRECTORY
```

Use the existing bounded process supervisor and retain stdout/stderr. The first
240-second national pass exceeded its deadline; any later source-only attempt
needs a recorded runtime preflight based on that failure and a30second cleanup
grace. No longer country scan has been run by this correction. The scanner uses pinned pyosmium 4.3.2 and one supported
libosmium worker. It retains at most 250,000 nodes within four code-owned public
Delhi/Mumbai/Kolkata/Chennai observation windows. It selects original residential
road segments, avoids explicit access/conditional/level hazards, and generates
16 public sample cases. Original way/node IDs, tags and geometry form the oracle;
no expected result comes from the built graph or display tiles. Missing/limited
samples fail. Retain its measured peak memory and full source/tool/output hashes.
These windows and source tags do not establish geographic completeness or legal
permission. Reuse an existing sample receipt only for identical source/parser,
code/configuration and role hashes.

Then verify the completed output without importing again:

```sh
python3 scripts/national/verify_routing.py \
  --build ABSOLUTE_COMPLETED_BUILD_DIRECTORY \
  --build-sha256 EXACT_BUILD_JSON_SHA256 \
  --policy ABSOLUTE_REVIEWED_POLICY_JSON \
  --policy-sha256 EXACT_POLICY_SHA256 \
  --corpus ABSOLUTE_SOURCE_SAMPLE_CORPUS_JSON \
  --corpus-sha256 EXACT_CORPUS_SHA256 \
  --evidence NEW_ABSOLUTE_QA_DIRECTORY
```

The verifier checks every native graph file and its complete sorted inventory,
recipe and native exit before and after QA. Native Valhalla and its HTTP client
share an isolated 512 MiB/one-CPU container with no network, published ports or
writable graph mount. It checks each sample's native distance, decoded endpoints
and exact source-way sequence on all four profiles. It retires only its labelled
container and records finite operation/stage/correlation/time/cause diagnostics.
Budget up to 180 seconds for the native sample phase; full graph reads need their
own measured outer deadline. These are read-only public-source engineering tools,
not Python application services or admission/activation commands.

The current tiny native proof reused the same 832-byte graph without rebuilding:
four profile samples passed in 2.649 seconds, with a 49,913,856-byte cgroup peak.
Actual wrong-way and wrong-distance corpora independently failed with the expected
source-way and distance classifications. Preserve those refused reports. They
prove the oracle can reject a mismatch; they provide no India route result.

Country serving still requires actual-source legality/coverage/profile/quality,
compatible canonical data and release review. Keep the original 93 Maps
procedures, source/operator/deployment and production gates visibly unfinished.

## First country result — 29 October 2026

The single approved attempt failed during native enhancement after1195.614s. It wrote4893initial tiles but segfaulted with exit139. Memory reached the4GiBcap, with zeroOOM/oom_kill; cap pressure is observed, its relationship to the crash is unknown. All failed17.375GiBlogical output remains. There is no completed-country build receipt or accepted graph, and no automatic retry/resume. Exact receipts and bounded diagnostics are in the current routing evidence folder. A corrected retry needs a concrete cause/recipe/resource review and a new operator decision. India8810workspace and8830basemap continue serving.

The reduced-window source scan still exceeded240seconds and produced no accepted corpus. The code now checkpoints bounded public observations and stops once all four road/search sample windows are satisfied, rechecking original-source byte identity afterward. Tiny real-CLI progress/earlystop checks pass; full India performance/result remains unverified. Do not repeat a complete country parse merely to refresh an unchanged receipt.

## Efficient source lookup: current path

The full-node Python callback scan also exceeded its600second cap after240million nodes. Retain that failure; do not repeat it to prepare a few sample routes. The current path uses `routing_candidate_ids.mjs` to select96original way IDs from four hash-checked existing display tiles, followed by `routing_samples_indexed.py` and pinned native ID filters to retrieve original ways and referenced nodes. Expected geometry, tags and distance come only from the original PBF. Actual route graphs and canonical geometry are never derived from MVT. Candidate selection is biased toward displayed content and cannot certify completeness.

The original-ID lookup prepared16cases acrossDelhi/Mumbai/Kolkata/Chennai in19.546seconds, with789originalnodes and497,975,296bytespeakRSS. Sourcehashesmatchbeforeandafter. Exact commands, source excerpts, corpus and two distinct model cases: `evidence/P04/national-routing/20261029T003143.088100Z/indexed-source-samples/`. Use its existing corpus SHA for later read-only native graphQA. There is still no usable country graph or actual native countryroute acceptance. The current14method source/graph inventory passes.


## Approved country routing trial result — 29 October 2026

The directly approved split-process, single-worker retry succeeded in 1,674.830 seconds. Its 5,595 graph files total 5,001,124,008 bytes (4.66 GiB); the manifest SHA-256 is `cf26d427562112a1bf056ecf7ba5c5608c2848f6528d2881cd0ff9d5da07aa95`. All output file identities and 16 short original-source four-city/four-profile routes passed read-only native QA in 12.191 seconds. Native exit zero; cgroup peak 4 GiB with zero OOM kills. Earlier failed data remains. This demonstrates a successful combined stage-isolation/single-worker attempt; it does not establish the original crash cause.

The graph remains inactive and is not connected to the workspace. Directions there still use Bengaluru. Country legality/coverage/admin/timezone/ETA review and compatible serving integration remain open; no original93/full-feature/production acceptance is claimed. Exact results: `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/result.json`. Reuse this graph and corpus rather than rebuilding or reparsing unchanged sources.


## Local workspace integration — 29 October 2026

The existing country graph can now be composed through the normal local workspace using a separately verified original-way access index. This does not rebuild the graph. The compact index streams all original ways and retains mode-specific private/destination/conditional access precedence. Every returned road must be present; missing source ways fail closed. Country startup checks all graph hashes, original index/source/corpus/QA bindings and an exact derived serving configuration; source, graph and directory identity changes withdraw readiness.

The local native provider uses768MiB/oneCPU and a read-only graph on127.0.0.1:8832. Its configuration enables detailed status only, with every other field required to equal the sealed build recipe. No admin/timezone/traffic/transit data was invented. Source and graph integrity, route geometry and source walks remain verified; complete India road-law, long-distance, island and geographic quality stay open. Search/postal remain Bengaluru-only.

```sh
python3 scripts/national/serve_routing.py status
python3 scripts/national/verify_workspace_routing.py
python3 scripts/regional/run.py reload --country-routing-config /Users/parthureddy/Documents/MapsService.nosync/.tools/national/india-routing/runtime/config.json
```

Keep the Bengaluru graph/provider and bundle for explicit recovery. Never silently fall back to it when an India route fails. Current integration evidence: `evidence/P09/country-workspace/20261029T034527.204772Z/`. Automatic cleanup startup remains disabled by user choice.


**Current interstate envelope:** Country serving now uses1536MiB/oneCPU with reduced/cleared native label reserves after the retained768MiBOOM. Go allows32,000vertices,2MiB and18seconds only for thiscountryprovider; regional limits remain unchanged. Every100kmtracechunk andallsourceaccessrules remain checked. Onlyoneendpoint quantization unit(1e-6degree/0.16m) is accepted on tracechunks; interiors remain exact. Originalwaypolicyv2 applies hgv/motorcycle/physical-size conditionals only to their affected modes. Genericprivate/accessconditionals remain enforced. Delhi-public-road→Bengaluru2,172.32km/17,303vertices/4,160edges passesAPI,originalsourcechecksandvisiblebrowserjourneys. The serving config additionally changes only fourinitiallabelreservesto100,000 andclear_reserved_memory=true; routecosts/access/graphinputs remain sealed. Exactproofs/currentlimits/failures: `evidence/P09/country-workspace/20261029T034527.204772Z/result.json`. Place/PINsearch remainsregional; usemap-pickedroadsorcoordinateselsewhere.
