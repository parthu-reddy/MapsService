# Complete India on the current system

Direct user clarification, 28 October 2026: load the complete India map with all planned core features on this system first. The user chose the current disk after safe cache cleanup. Staging is a later acceptance environment and does not block local feature implementation. The existing 93-row Maps queue and Java-last sequencing remain recorded separately.

## Current measured inputs

- Host: 16 GiB RAM, 10 logical CPUs. These are installed resources, not permission to exhaust them.
- Free disk fell from about 11 GiB to 8.3 GiB during verification; the latest idle audit records exact free bytes. Space must be measured after guarded cleanup before selecting build quotas.
- Existing national input: `india-261018.osm.pbf`, 1,711,013,503 bytes, SHA-256 `ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06`. The full-country file and overlapping six zones are already supplied. Do not request another upload or merge overlapping zones as extra coverage.
- Postal geometry: use the selected 19,312-feature candidate and existing parse receipts in `config/data-source-selection.json`. Preserve held alternate formats and uploads. The display PMTiles and office directory have separate roles.

## Local execution order

1. Finish the current grouped implementation verification, retaining first failures and selective corrections.
2. At an idle boundary audit/apply only the existing disposable-cache/old-fixture allowlist. Preserve evidence, original data, active maps, native inputs, pinned tools and other projects. Record receipts and actual free bytes.
3. Assemble a concrete national resource plan from current selected profile/engine recipes and measured actual regional outputs. Include final tile, graph, search/PostGIS, postal, terrain, scratch, retained-prior and system-reserve bytes. Never scale synthetic fixture ratios into a claimed national requirement.
4. Complete exact-source/terms/coverage review, then freeze input and policy hashes and approve the concrete quotas/deadlines/output locations through OG06. The user has requested the national outcome; this does not waive measured resource or source gates.
5. Build and load the India basemap first, then the matching routing, search, canonical postal/administrative and terrain inputs in dependency order. Keep builds inactive until their QA passes, and run heavy jobs serially under the measured local envelope.
6. Finish protected Maps workflows and the reviewed reuse of existing Java identity/gateway services, then run combined feature journeys. Do not build a second identity service. Existing restrictions on Java changes remain until their concrete proposal is approved.

## Terrain candidate — research, not admission

The [AWS Open Data Registry](https://registry.opendata.aws/copernicus-dem/) documents public, unauthenticated access to Copernicus GLO-30 Public and GLO-90 COG distributions. Its described mirror is a 2021 release and GLO-30 has coverage limitations; exact India/island coverage must be checked. The [distribution README](https://copernicus-dem-30m.s3.amazonaws.com/readme.html) describes one-degree cells and processing of overlapping edge rows/columns. The [Copernicus product page](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) supplies datum/units, product specifications and attribution/licence links.

This is a surface model, so tree/building heights must not be represented as verified road-deck elevation or bare-earth terrain. Before use, retain exact licence and product/version metadata, coverage/void and seam tests, encoding/resampling policy and asset hashes. No raster tile was downloaded by this research; no source has been admitted and no national build has started.

## Resource preflight after safe cleanup

Docker reports 10 CPUs and 8,319,504,384 bytes of configured memory, independently of the host's 16 GiB RAM. The observed swap use was 6,966.88 MiB during verification; this is an observation, not proof of a current slowdown cause. The last sharing receipt reported 12,648,861,696 bytes free. Active tests and other applications can change these values.

The pinned [Planetiler 0.10.2 guidance](https://raw.githubusercontent.com/onthegomap/planetiler/v0.10.2/README.md) uses 1 GB plus 5–10 times PBF size as a disk planning reference for its default profile. For the received input, that is about 9.56–18.11 GB. The project profile, routing, search/PostGIS, canonical datasets, terrain, prior releases and local reserve need separate measurement. A proposed **30 GiB free basemap preparation target**, including an **8 GiB local reserve**, is recorded for review; it is not a measured full-stack requirement or permission to exhaust the machine. More space on the current disk is needed before this conservative target is met.

Existing regional PBF preparation intentionally caps input at 128 MiB and scratch at 512 MiB. It cannot be repurposed as a national worker by quietly increasing those limits. The national source/admission, explicit policy, measured outputs, quotas and recovery path remain implementation prerequisites. No national import or build was started.

## Executable disk planning check — 28 October 2026

`cmd/maps-build-plan` is a read-only Go operator command. Its exact input is
[local-india-storage.plan.json](../../config/operator/local-india-storage.plan.json).
Use an absolute canonical plan path, its reviewed SHA-256 and an existing output
filesystem directory. It reads at most64KiB, rejects duplicate/unknown fields,
symlinks and special files, and observes available bytes through the opened
directory handle. It never opens the India PBF, parses source features, creates
outputs, reserves capacity, starts native engines or authorizes a build.

```sh
.tools/go/go1.27.2-darwin-arm64/go/bin/go run ./cmd/maps-build-plan \
  --plan /Users/parthureddy/Documents/MapsService.nosync/config/operator/local-india-storage.plan.json \
  --plan-sha256 716b3991afa1ca7b62aa63a4162c39008a31e8e5cd756e092cdfd8b206fbd9be \
  --filesystem /Users/parthureddy/Documents/MapsService.nosync
```

The serial estimate includes additional source-copy bytes, every retained stage
output, maximum simultaneous scratch, retained previous releases and the local
reserve. The source upload is already reflected in available bytes; the draft
budgets one additional worker source copy separately. Explicit zero is measured
as declared zero; null means unmeasured. Missing values keep the final storage
requirement and sufficiency null even if the known lower bound fits. The30GiB
preparation target is independent from the eventual complete-stack estimate.

The actual invocation observed **11.22GiB free**
and **18.78GiB short** of that
proposed target. Thirteen resource components remain unmeasured. These are
filesystem observations and caller-declared estimates, not Docker/host/quota/RAM
admission or a measured full-country requirement. Later writes change free space.
Six new arithmetic/CLI methods and the effective13shared CI gates pass, with the
initial metadata-size failure and focused guard retry retained. Exact evidence:
`evidence/P04/national-disk-preflight/20261028T113214.314571Z/actual-preflight.stdout` and `shared-ci-effective.json`.

Development can continue on the current disk. Keep country-size jobs gated until
source/terrain review, a separate national worker policy and measured resource
admission finish. The country build has not started.

## Current override — approved local basemap attempts, 28 October 2026

The older11.22GiB measurement above is historical. The user freed current-disk space;107GiB was observed before the first build. Current free space is approximately76.3GiB, including retained failed outputs. The preparation target is met; full-stack storage remains separately unmeasured.

A dedicated hash-bound worker and exact local source/resource review are implemented. The human approved the first inactive build and then recorded-omission retry. Retained failures led to selected-polygon/empty-multipolygon corrections and a lower-memory recipe; the current attempt runs inside the approved4GiB/32GiBwork/8GiBreserve/aggregate90minute limits. See `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-memory-command.json`. No further build approval is needed for this strictly reduced-resource correction.

The local archive/QA/disk-index/Go loopback viewer path is implemented and tiny-native checked; full country build/QA/rendering is still underway. A single Bengaluru DEM candidate is converted with independent actual raster-pixel proof, remains unmounted/unadmitted and provides no national terrain result. All93original Maps rows, complete national feature composition and production remain unfinished.

### Split native process correction within the same local decision

The reduced1536MiB/oneCPU single-JVM run also hit a confirmed4GiBOOM at zoom14 (`native-exit.json`, cgroup oom_kill1 retained). Its sorted chunks lack native reuse dictionaries/manifest because reuse was disabled, so they are not certified as a resumable checkpoint. No metadata is reconstructed or old failed cache mutated.

The separate `split_encode` policy enables the pinned engine's native featuredb reuse metadata on a fresh input pass. At the first post-process callback, after the engine has completed sorting and saved dictionaries/manifest, the profile seals every chunk/dictionary/manifest, profile and omission ledger hash and exits the preparation JVM successfully. The recipe preserves its partial archive and starts a fresh encoding JVM in the same cgroup/deadline. It verifies every cache hash before and after encoding and retains the cache proof. This releases native read-phase process resources; memory efficacy on country data is still being measured. Source/display policy,4GiB/32GiBwork/8GiBreserve/aggregate90minute deadline do not expand.

All9actual tiny native controls pass; every decoded tile matches ordinary-vs-split in two independently checked source pairs. Details `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-split-design.json`, `national-split-native.json` and `split-native-semantic-equivalence.json`. Current country attempt `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/national-split-command.json` is running; no completion or source/feature/production acceptance is asserted.

## Current result — 28 October 2026

The country basemap has built and is displayed at[127.0.0.1:8830](http://127.0.0.1:8830/). This supersedes earlier running/deadline/free-space statements above. The native profile remains version4; its output archive is3,347,718,144bytes, SHA-256 `a9c3c21cc20082ce0fbcf3de91004bfc197bbe8de6859d06edd55e3363d3935a`. Complete decoding checked869,854tiles and91,448,696encoded tile-feature instances,15independent original-source ID/name/position canaries and every one of1,816recorded polygon omissions. These are structural/source-sample checks; geographic completeness, coastlines and political display quality remain open.

The human explicitly confirmed one further15minute encode-only attempt. It completed in259.46seconds from the exact sealed feature cache. The native cgroup reached its4GiBcap, with zeroOOM/oom_kill events. Splitting the JVM alone did not solve encoding memory: SQLite defaulted to1,000,000cache pages outside the Java heap. The actual corrected command fixes cache_size=-65536 (64MiB) and temp_store=FILE. Preserve earlierOOM and agent-imposed aggregate-timeout attempts as failures. The earlier aggregate90minute interpretation was an agent restriction, later corrected; it is not a fresh user restriction.

The separate Go viewer reuses pinned local fonts/assets but adapts the synthetic fixture style for actualOSM attribution, full-extent camera and zoom-specific detail. Its bounded4active/16pending native queue and three individual-font fallback reads resolve the observed initial burst and duplicate punctuation IDs without accepting malformed glyphs. Final browser journey passes in15.147s with29actual native tile responses and no failed resource requests. Current proof: `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/country-browser-final/report.json`; earlier failed traces/screenshots/source snapshots remain distinct.

Observed free space is54,886,400,000bytes (51.1GiB). The sealed prepared cache is8,240,109,955logical bytes; retained failures remain separate. The full-stack draft now knows only the actual basemap output operand; twelve other operands remain unknown. A final search/routing/canonical/terrain requirement cannot be inferred from the basemap. No more disk is needed for the current viewer; further heavy country jobs still require their own measured policies/source decisions. All93original Maps scenarios and full national feature composition remain unfinished. Existing Java services/config/runtime are unchanged.


## Approved country routing trial result — 29 October 2026

The directly approved split-process, single-worker retry succeeded in 1,674.830 seconds. Its 5,595 graph files total 5,001,124,008 bytes (4.66 GiB); the manifest SHA-256 is `cf26d427562112a1bf056ecf7ba5c5608c2848f6528d2881cd0ff9d5da07aa95`. All output file identities and 16 short original-source four-city/four-profile routes passed read-only native QA in 12.191 seconds. Native exit zero; cgroup peak 4 GiB with zero OOM kills. Earlier failed data remains. This demonstrates a successful combined stage-isolation/single-worker attempt; it does not establish the original crash cause.

The graph remains inactive and is not connected to the workspace. Directions there still use Bengaluru. Country legality/coverage/admin/timezone/ETA review and compatible serving integration remain open; no original93/full-feature/production acceptance is claimed. Exact results: `evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/result.json`. Reuse this graph and corpus rather than rebuilding or reparsing unchanged sources.
