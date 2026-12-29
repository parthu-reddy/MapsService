# Existing Maps input and decision records

## The sea on the map, and one rebuild of the India tiles — 28 December 2026

The user approved one build of the India basemap on this Mac (decision A of [QualityAndHardening](../implementation-plan/QualityAndHardening/README.md)) and, asked with name, size, date and
licence, answered "Yes, download it" for the sea shapes (decision B): download them and use them on the public map.

- **File:** `water-polygons-split-3857.zip`, 938,343,830 bytes, 28 December 2026, from `osmdata.openstreetmap.de`; SHA-256
  `eca8a62c73d7022c134af56447f851bc6115fddb4b37d97febca3753dd98f9a1`. The site publishes no checksum; this is the hash of the file received.
- **Licence:** ODbL, derived from OpenStreetMap, so the map's credit line already covers it.
- **Kept:** `.tools/national/sources/water-polygons-20261228/`, for later rebuilds.
- **Putting them live:** late on 28 December the user wrote "Till tomorrow 6AM take best decisions needed and try to complete the work as much as possible."
  The new tiles go live under that, once the checks and a separate review pass. It covers this one archive.
- **Not decided: how a disputed border looks.** The new build shows what the map before it showed, except about 21 km that OpenStreetMap does not mark as disputed. A country's outline is not drawn along a line that OpenStreetMap
  marks as disputed (the Line of Control, parts of the border with China, Kalapani with Nepal): there the map shows only lines that are tagged as a border themselves. Provinces of
  neighbours get no outline of their own, so they never appear in the page's list of states. How India's border must be shown stays with the political gate.
  Those 21 km are lines between India and China that the map before left open: 15.6 km near 80.8 E 30.4 N (way 1565770610, beside Kalapani) and 5.7 km near 88.9 E 27.3 N
  (ways 1444495998 and 1444515289, Doklam). They close gaps between lines that were already drawn on both sides.

## Overture places in search — 23 December 2026

The user downloaded `overture_places_india.parquet` from the BharatLas site and wrote: "can you also merge this to our search and complete the pending work you mentioned before with
auto suggestion, as backup you can move this to disk afterwards in the same place we're storing other maps orginal data." This admits the file with SHA-256
`f943576886599c4ec37a5c73e16aaf0a852a029f407b3b8881538980680c0bd1` (646,815,084 bytes, 4,973,908 rows, Overture release 2026-12-16) for the search of this host, through the
type-ahead index only. It also answers **U3**: the index is built on this Mac, without a search database.

- **Credit:** the page names Overture Maps Foundation and every supplier in the file, with its licence, under the search notices, and on the card of each such place.
- **Original:** on the archive drive, `Offload/Users/parthureddy/Downloads/`, beside the other original map files; the copy was compared by hash before the source was removed.
- **Not decided:** using Overture for nearby places, map tiles or addresses, or a newer release.

## Liquid Glass Maps: who does the work — 22 December 2026

The user asked for the plan to be re-checked and improved, to name the model for each piece of work, and to have Sonnet do most of
it with Opus guiding. Where Sonnet cannot be relied on, Opus does the work itself. The result is
[EXECUTION.md](../implementation-plan/LiquidGlassMapsUX/EXECUTION.md). Implementation starts when the user asks for it.

**U3** (where to build the India type-ahead index) was answered on 23 December, above. The decision of 19 December
still holds: no national build on the serving host.

## Liquid Glass Maps: product name and saved places — 11 December 2026

The user was asked the two open questions in
[LiquidGlassMapsUX](../implementation-plan/LiquidGlassMapsUX/README.md#decisions-taken-in-this-plan) and answered
"Rename and yes":

1. **U1, product name: "labouffe Maps".** "Atlas" is retired from the brand, page title, `aria-label`s and copy. The
   accent stays the recommended teal product token (`--color-maps-accent`) inside the labouffe theme. The answer
   named only the rename, so the colour follows the recommendation the question offered with it.
2. **U2, saved places: yes.** Accounts get Home, Work and starred places as a private Maps resource (phase 7).


## 18 Dec 2026 — P15 R11: archive the pre-Vault security-journal files

User reply: "Yes, archive them". Scope: the staging security-journal instance files whose MAC fails with the current
key and that hold only a genesis line (four, from 1 Dec 2026), moved by `scripts/recovery/staging_restore.py journal
retire` into a private folder beside the VM backups. Not decided: a product change so a key change starts a new journal
generation (R11 b).

## P15 recovery drills: reuse Dev customers 489/490 and the Dev OTP lookup — 18 December 2026

Asked to confirm reusing Dev customers 489 (owner) and 490 (viewer), and the Dev OTP lookup on labouffe.in, for the
staging recovery drills (`execution/maps-priority/p15-recovery-oracle/DECISIONS.md` R7), the user answered: "yes, reuse
customers 489/490 and the Dev OTP lookup" (18 December 2026). This covers Phases 2 and 3 there (P15-T031, XC-T020, and
P15-T011/P15-T030 when they reuse Phase 3's probes). Drill sign-ins share load_users' per-client budget and registry,
so `load_users.py cleanup` removes the drill's data. It grants no use of the Food Delivery VM itself, and it settles no
other decision (R1-R6, R8-R10 stay open).

## P14-T004 load generator placement: this Mac — 16 December 2026

Asked "Where should the load generator run: a new OCI VM in the same region, or this Mac?", the user answered "This
Mac" (16 December 2026, relayed by the P14-T005 session). They were told:
- it is free;
- it needs the temporary OCI ingress rule for the Mac's IP (H28-LOAD, decision of 3 December above);
- it goes over the public internet and may not carry the bandwidth the 500/s mix needs;
- it is not at the budgets' "same-region staging ingress" measurement boundary.

For P14-T004 and the load rows after it, this supersedes the 14 December choice that the generator shares the staging
VM. The services under test stay on Oracle; only the client moves. That is consistent with "test on Oracle, never
local Docker": the generator shards run as node processes directly on the Mac, not in local Docker. The Mac-to-VM path
is measured before the rule is requested; if it cannot carry the mix, the numbers are reported instead.

**Outcome, same day:** the measured path cannot carry it. Over ssh from the VM, single streams ran at 4.2–14.4 Mbps and
four parallel streams at a median of 18.0 Mbps (best 26.9 Mbps), with an RTT median of 78–99 ms. The mix needs about
448 Mbps of response bodies. H28-LOAD was not requested. Details: `execution/maps-priority/p14-t004-oracle/DECISIONS.md` E15.

## Clearing the CI supply-chain gate's critical/high findings — 4 December 2026

The first hosted `supply-chain-scan` run (47308922228) failed on findings alone. Shown, per image, which findings the
newest upstream digests still carry and why (Alpine images lag Alpine's fixed packages; Caddy's latest release v2.11.9
still links vulnerable Go modules, one with no fix; Debian trixie/bookworm mark many no-fix; the Java images inherit
Spring Boot 3.3.0 from the shared FoodDeliveryParent; the Valhalla and Nominatim engine digests are bound into national
data), the user answered in a question card:

1. **Alpine images: "Build thin derivatives".** Maps builds Caddy, the development cache and the stand-in identity cache
   `FROM` a digest-pinned upstream image with the distribution's fixed packages applied, publishes and pins them; the
   identity cache moves from Debian Redis to Redis on Alpine.
2. **Caddy binary: "Build master 31f9f0cb99".** Caddy is built from that exact unreleased commit until a release carries
   its dependency fixes.
3. **Java: "Upgrade the parent".** Spring Boot 3.5.x / Spring Cloud 2025.0.x in FoodDeliveryParent on
   `codex/maps-production-integration`, reviewed by PR; the gateway and identity images are rebuilt against it. This
   affects every Food Delivery service once merged and published.
4. **Engines and PostGIS: "do what's needed for production ready application".** Valhalla 3.9.3 (national routing graph
   rebuilt for it), Martin 2.0.0, Nominatim with Ubuntu's security updates (national search rebuilt on that image), and
   PostGIS on Alpine (a fresh database volume, since a glibc-initialised data directory is not reused under musl).

No finding is waived, and `supply_chain.evaluate` is unchanged. Publishing (`publish-images`) and the VM rebuilds each
still need the user's go-ahead.

Asked next about SQLite in the PostGIS image (PROJ and GDAL need it; Alpine 3.24's 3.53.4 has high advisories fixed in
3.54.0, and CVE-2026-119586 is reported against every release "through 3.54.1", the latest), the user answered in chat:
"take best decision for production application". The agent's decision under that delegation: take only `sqlite-libs`
3.54.1-r0 from Alpine edge (Alpine-signed, musl unchanged, pinned to that exact version so a later build fails rather
than drifting), clearing the three fixed advisories; and **keep CVE-2026-119586 reported, not waived**. It is in the
`sqlite3` shell's `.recover` command, which this image does not contain, but no release fixes it, so the gate stays red
on it until SQLite ships a fix and the pin moves to it. Planetiler likewise moves to 0.11.1 with the fixed
parquet-jackson 1.18.2 (Jackson 2.22.4) rather than keeping 0.10.2's findings; the national basemap is rebuilt on it.

## H12a national address/POI search build host: the Oracle VM — 3 December 2026

Shown the measured requirement in Phase 12 H12a (import alone over 34.4 GB before indexing; 4 GiB RAM enough; 80 GiB
scratch an estimate), the user answered in chat: "You can do H12a on oracle server itself." This is option 2: the
national Nominatim build runs on the Oracle staging VM beside the live site, capped at 2 CPU / 4 GiB RAM, with scratch on
`/opt/maps/data` and the 8 GiB host free-space reserve kept (the build stops rather than eat into it). It admits no new
source: the input stays OSM India `ac4a79b5…6c06` (ODbL), already admitted for this host on 3 December. Serving the
result is a separate deploy measured against the VM's memory budget.

## Real all-India search, postal and routing on staging — 3 December 2026

After "Yes, deploy them" the agent explained that synthetic fixtures would not resolve real PINs (the user's screenshot
searched 560016) and that the 3 December H6 answer admitted only the OSM basemap. The user chose **"Real, all of
India"**: the Oracle staging VM (`maps.labouffe.in`, public through Cloudflare) serves real all-India search and routing
derived from the admitted OSM India extract (ODbL attribution), and all-India postal boundaries from the user-decided
Kaggle postal source (SHA-256 `fda259ea…1947`, decision of 3 November 2026). This extends H6 for this host to those
derived datasets and that postal source. It replaces item 2 of the next section for the deployed site; the load runs use
this real data. Coverage, political and DEM data stay under their own gates. Resource fit on the 4-core/24 GB VM is
measured before serving; nothing is assumed to fit.

## Staging load path, synthetic dynamic fixtures, renewal drill, alert email — 3 December 2026

The user answered four questions in chat on 3 December 2026, after "Yes, start them" for the staging-gated procedures:

1. **Load path: "Temp rule for my IP".** For P14 load runs the user adds a temporary OCI security-list rule allowing TCP
   443 from the operator Mac's public IP to the Maps VM, and removes it after the runs. The agent opens the host
   firewall for the same /32 for the same window and closes it after. Load goes straight to the origin, not through
   Cloudflare. While the rule exists `stack.py verify`'s `exposure` check (direct connections from the Mac must fail)
   is expected to fail; the window is recorded and verify must pass again after closing. Request:
   `phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/HumanResponsibility/human-responsibility.md` (H28-LOAD).
2. **Dynamic load data: "Deploy synthetic fixtures".** The owned synthetic postal, search and routing fixtures are
   deployed on the staging VM so the adopted `small_pilot` mix (`config/operator/production-workload.v1.json`) can run
   in full. Results do not rate India dynamic capacity; P14-T005 expected:1 and P14-T021 stay open on that point. No
   postal, search or routing source is admitted by this decision.
3. **Certificate renewal (P15-T020): "Internal CA + expiry alert".** Renewal is drilled on the VM's internal-CA
   certificates (`scripts/deploy/internal_ca.sh`), and an expiry alert covers the Cloudflare Origin CA certificate.
   Reissuing that origin certificate stays a user step, recorded, not drilled.
4. **Alerts: deferred; reuse Food Delivery's delivery path.** The user first chose "Brevo email, like Food Delivery",
   then corrected it the same day: "for now since we're in testing phase there's no need to send alerts immediately",
   and pointed at the existing Food Delivery `CommunicationIntegration` and `CommonLibrary` services: "we already have
   this services implemented, do not redo the work". So no alert delivery is built now and no Vault secrets are
   requested (the H11b request is withdrawn). When alerts are built, Alertmanager hands them to the existing
   CommunicationIntegration operator-alert path (the Food Delivery webhook design); no separate Brevo SMTP sender is
   written for Maps. P15-T020's alert drill stays open until then.

## Oracle as staging, compressed bodies, OSM India — 3 December 2026

The user answered four questions in chat on 3 December 2026:

1. **H7, Oracle VM as staging:** "for now think of it as staging, I'll change it to production in future". The Oracle
   VM at `maps.labouffe.in` is the staging environment for the environment-gated procedures. This covers P15-T007 and
   P12-T029 (the 27 November "No, keep them open" applied only while no real staging deployment existed) and the
   load/recovery/DNS-TLS rows. Run them serially, sending load straight to the origin rather than through
   Cloudflare. Destructive drills touch only Maps-owned data on that VM. When the user declares it production, ask
   again before running destructive drills there. This decision does not settle the RPO/RTO (P15-T031, XC-T020) or
   the telemetry policy (P15-T008); those stay open.
2. **Compressed request bodies: "Accept compressed".** This replaces the 25 November decision below. Maps ingress
   accepts `Content-Encoding` request bodies again, with the limit enforced on the decompressed size (413 once it is
   crossed). P05-T028's compressed L−1/L/L+1 variant and XC-T011 can run again. The ApiGateway 415
   `REQUEST_ENCODING_REFUSED` contract and the Go edge's refusal are to be replaced, not kept beside the new behaviour.
3. **Languages: "Keep parked".** XC-T026, P11-T008 and P11-T009 stay parked.
4. **H6, OSM India basemap: "Yes, OSM India".** The OpenStreetMap India basemap (`india-261018.osm.pbf`, SHA-256
   `ac4a79b5…6c06`) may be built and served publicly from the Oracle VM, with ODbL attribution, replacing the synthetic
   map. This admits only the OSM basemap. Postal, coverage, political and DEM data stay under their own gates
   (`G-POSTAL-SOURCE`, `G-COVERAGE-SOURCE`, the local-only DEM decision).

## Production deployment at maps.labouffe.in — 1 December 2026

The user asked for a production-ready deployment and created `maps.labouffe.in` in Cloudflare: an A record to the
Maps server, proxied, in zone `labouffe.in`, with SSL mode Full (strict). They asked that it follow the deployment
standards of their Food Delivery projects. The gap analysis is in
[PRODUCTION-STANDARDS-GAP.md](../deployment/OracleStagingDeployment/PRODUCTION-STANDARDS-GAP.md). The user's answers:

1. **Identity: "Use labouffe identity".** Maps users sign in with their labouffe.in accounts. The Maps edge calls the
   Food Delivery IdentityService on the labouffe server over mTLS on 8446, as `REVERSE-PROXY.md` specifies. Production
   sign-in waits until IdentityService PR #4 and ApiGateway PR #3/#4 are merged and deployed there. The stand-in
   identity on the Maps server is not used in production.
2. **Registry: revised the same day to the Maps tenancy's own OCIR.** The first answer was "Existing labouffe OCIR"
   (`hyd.ocir.io/axekmbadoczl`). Later on 1 December the user changed it: Maps uses its own OCI tenancy `ramky1107`
   (region HYD, object-storage namespace `axboggo7hxqm`), so images go to **`hyd.ocir.io/axboggo7hxqm/maps`**. They
   are built by GitHub workflows and pinned by tag and digest. The user created, in the `Default` domain, the
   `image-publishers` group, the `github-actions-pusher` user and the root policy `maps-registry-publish` (`Allow group
   'Default'/'image-publishers' to manage repos in tenancy`). The Maps VM gets a pull-only token from a user in the same
   tenancy. The labouffe tenancy is never used, and `scripts/deploy/pins.py` refuses it.
   On the same day the user made all 43 `parthu-reddy` repositories private, rotated `CHECKOUT_TOKEN` to a fine-grained
   PAT covering them, and set `CHECKOUT_TOKEN`, `OCIR_USERNAME`, `OCIR_TOKEN` and `PACKAGES_TOKEN` on MapsService.
3. **Origin certificate: "New maps-only cert".** The user creates a Cloudflare Origin CA certificate for
   `maps.labouffe.in`. The `*.labouffe.in` key is not reused.
4. **Map data: "Synthetic first, real later".** The infrastructure launches with synthetic fixtures. Real data still
   needs H6 and the `G-DATA-RIGHTS`, `G-COVERAGE-SOURCE` and `G-POSTAL-SOURCE` gates; this answer admits no source.

## Five batch-selection answers — 27 November 2026

The user answered the five questions in the
[release-admin selection review](../../execution/maps-priority/release-admin/PREFLIGHT.md),
relayed from the session that started this batch:

1. **P15-T024:** "No, internal only". Maps does not offer scoped machine credentials to
   external clients. Test public hosting and quota from an independent origin, and rotate
   and revoke the internal export worker credential. Build no external credential API.
2. **P15-T007 and P12-T029:** "No, keep them open". The owned combined Compose stack does
   not count as staging. Both stay blocked until a real staging deployment exists.
3. **P15-T008:** "Draft telemetry policy". The agent drafts a log/trace/metric retention and
   access policy for the user to review and adopt. P15-T008 runs only after adoption; a
   draft is not adoption. Draft:
   [TELEMETRY-RETENTION-POLICY-DRAFT.md](TELEMETRY-RETENTION-POLICY-DRAFT.md).
4. **P15-T023:** "Draft moderation policy". The agent drafts a publication, moderation,
   correction and retention policy with separate editor and publisher roles for the user to
   adopt. P15-T023 runs only after adoption. Draft:
   [PUBLICATION-MODERATION-POLICY-DRAFT.md](PUBLICATION-MODERATION-POLICY-DRAFT.md).
5. **P15-T002:** "Rebuild and rescan". Try newer or minimal base images, rescan, and report
   what remains. It closes only if the findings are actually resolved, never by waiver.

## Outbox worker and live projections — 26 November 2026

Overlays, area/metadata publication and export job results are read live under
the current authority transaction (`internal/areas/overlay.go`,
`internal/areas/publication.go`, `internal/delivery/jobs.go`); no outbox had a
consumer. The user chose to build the worker the architecture contract requires
(`internal/outbox`, run in every edge process): at-least-once delivery, bounded
jittered backoff, a visible dead-letter state, and a per-resource
delivered-invalidation watermark that a duplicate or older event cannot move.
P08-T041 and XC-T002 are assessed against that live-read design. Each passes
only where its original wording fits that design; otherwise it stays open with
the reason recorded. See
[the batch decisions](../../execution/maps-priority/nine-resilience/DECISIONS.md).

The same day the user declined to adopt an RPO/RTO for now, so P15-T031 and
XC-T020 stay open waiting on that decision.

## Compressed request bodies — 25 November 2026

**Replaced on 3 December 2026:** the user now accepts compressed bodies (see the first section of this file).

The user decided that Maps public ingress keeps refusing compressed request
bodies. ApiGateway's 415 `REQUEST_ENCODING_REFUSED` for any `Content-Encoding`
is the contract (pinned by ApiGateway `33ef230`).

P05-T028's compressed L−1/L/L+1 variant therefore has no supported path. The
scenario stays unfinished as user-scoped (`deferred_by_existing_scope`), and is
not passed on a narrowed reading. See the
[P05-T028 decision](../../execution/maps-priority/next-java-combined-runtime/P05-T028-BLOCKER.md).
Reopen only if the user decides to accept compressed bodies.

Same day, the user decided to remove the Go edge's gzip request decoder as well.
Every Maps body handler now refuses any `Content-Encoding` with 415, and XC-T011
(a compressed body expanding past the limit returns 413) became user-scoped too.
Its 1 November local pass is historical.

## P10-T025 variants — 17 November 2026

The user decided that both variants of P10-T025's step "Revoke grant or withdraw
publication" are required. Grant revocation alone does not close the procedure.
The publication-withdrawal variant, with public requests, must also pass. See
[P10-T025 decisions](../../execution/maps-priority/p10-t025/DECISIONS.md).

## Cross-repository Maps implementation — reconfirmed 17 November 2026

The user authorized implementing agents to make and test necessary Maps changes
on `codex/maps-production-integration` in four named repos and submit them for
Java-agent PR review. Use the [branch workflow](../implementation-plan/20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md).
The implementing agent performs the needed changes and prepares the review PR.
Use the Food Delivery source repositories and isolated clones under
`MapsDependenciesClones.nosync`. A handoff records contracts and proof for review.

## Maps procedures first — 7 November 2026

The owner directed resuming original Maps procedures as the priority. Defer
remaining integration items until procedures finish or a specific assertion
requires one. Reuse current local ordinary-OTP integration; do not assume every
procedure needs privileged/machine authority, recovery approval or deployment.
Record exact dependencies. Follow the current priority in
../implementation-plan/19-MAPS-PREINTEGRATION-COMPLETION.md. Existing source
decisions and original evidence requirements remain in effect. Continue in the
isolated review checkout; the separate original Maps checkout stays read-only.

## Maps completion before identity/gateway integration — 3 November 2026

The user requested finishing all other work while they complete identity/gateway,
then performing the required integration after they report readiness. Continue
independent Maps implementation and verification; retain combined assertions as
pending. Permission to work does not supply external DNS/TLS, funded capacity,
adopted policy or independent-operator execution evidence. The concrete work
order and completion distinctions are in
[the preintegration completion plan](../implementation-plan/19-MAPS-PREINTEGRATION-COMPLETION.md).
The baseline is 36 Maps procedures remaining; no new acceptance pass is recorded
by this scheduling decision. Existing input/source decisions remain applicable.

## Current postal source decision — closed 3 November 2026

The user supplied a research document and ramSeraph archive reference, then
explicitly instructed treating the selected data as valid and closing further
source-validity discussion. **Resolved by user decision:** use the existing
Kaggleversion1postal sourceSHAfda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947. Do not reopen research, repeat this
question or mention this closed issue in later progress/blocker summaries unless
the user explicitly asks. The [recorded decision](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/postal-source-validity-decision-2026-11-03.json) and
[review](../../evidence/acceptance/postal-user-decision/20261103T104010.663346Z/review.json) supersede historical postal-validity blocker
wording below. Assumption-based acceptance is recorded honestly; remaining
product/topology/release tests retain their actual evidence requirements.


Check these receipts and the current owning records before asking for the same
information or scope decision. This index records provision/decisions, not general
source or production admission. CP-037 and AGENTS.md require checking the exact
remaining unknown and doing derivable agent work first.

| Already supplied or decided | Owning evidence | Reuse boundary |
|---|---|---|
| Postal download origin and distributor version | [Origin confirmation](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/kaggle-origin-confirmation-2026-10-26.md), [exact version bytes](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/kaggle-version-byte-confirmation-2026-10-26.md) | Provided; upstream authority/terms/quality verification remains agent work. Do not request the same confirmation/upload. |
| Postal metadata and separate office directory | [Recorded review](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/directory-metadata-review-2026-10-19.md) | Provided; metadata does not itself certify the polygon bytes. |
| Bounded local Bengaluru DEM use | [Exact decision](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/dem-source-use-decision-2026-11-02.json) | Previously approved local terrain/hillshade/read-only surface scope and limitations; no national/production approval. |
| Bounded Bengaluru OSM/search use | [Exact decision](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/HumanResponsibility/resources/local-search-source-use-decision-2026-11-02.json) | Existing extract/index and dated local scope; retain attribution and limitations. |
| Four local search expectations | [Exact decision](../../phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/HumanResponsibility/resources/local-search-case-review-decision-2026-11-02.json) | Source-backed hospital, two address and partial-road cases; no certified address accuracy. |
| Internal political references and blocked-launch review | [Exact operator decision](../../evidence/acceptance/source-rights/20261102T233645.795471Z/approved/20261103T000645.569427Z/operator-decision.json) | Inactive internal references only; commercial/publication/national/production gates stay open. |
| Postal mathematical references | [Agent-prepared review](../../phased-plan/04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer/HumanResponsibility/resources/india-postal-pair-review.json) | Six source-relative comparisons; calculate/verify instead of requesting user-authored neighbour answers. |
| Routing examples | [Agent-prepared stratified references](../../phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/HumanResponsibility/resources/stratified-source-route-references-2026-11-03.json) | 216 short source cases over 54 roads/six windows/four profiles; no current-law, admitted-source, full workload or national-capacity claim. |

AGENTS.md records the integration branch authorization and Java-agent review.
Use execution/CURRENT-BATCH.json for the exact original procedure criteria.
Source reviews are active and long-running tests remain deferred.


Current full postal source review: `evidence/acceptance/independent-nine/20261103T034933.394320Z/source-quality-review.json` checks all19,312original features and56,901intersectingpairs;5tinyoverlapsareindependentlyconfirmedandcorrectlyclassifiedbyproductSQL. Reuse this exact-source/index/tool evidence rather than repeating the full parse. Current review-only manifest and full distributorCC0text are at `evidence/acceptance/independent-nine/20261103T034933.394320Z/current-source-manifest.json` and `source-metadata-reconciliation.json`. Exact distributor origin/version/bytes, sourceCRSdeclaration, licence-text provision and geometric review are provided. Official upstream binding/effective date/rights applicability and canonical quality treatment remain separate admission facts, not requests for repeated user confirmation/uploads.


## Application-first continuation — 3 November 2026

The user paused official-data research and requested application readiness first.
Reuse the supplied Kaggle postal original and retained map/routing/search builds;
do not repeat downloads, parsing or already verified work without a changed input
or a specific unresolved assertion. Before seeking new external information,
state the exact gap and wait for the user to approve a search or supply it.
Existing recorded decisions/evidence may be inspected and reused. Long validation
remains deferred; identity/gateway ownership and original acceptance gates persist.
The missing official-source evidence is parked, not waived or marked complete.

Official-source access was supplied on3November; no repeat sign-in is due.
Research was then paused by the user. Retain the access/metadata observation
without redoing downloads: `evidence/acceptance/application-ready/20261103T052652.347141Z/official-review-checkpoint.json`.

## Evidence storage — 3 November 2026

The user supplied/formatted the external Parthu drive and authorised moving
locally unnecessary evidence there, deleting unwanted disposable data and
organizing retained data for reuse. Before requesting an old resource or
regenerating evidence, check `.tools/evidence-archive/index.sqlite` and
[the archive guide](EVIDENCE-ARCHIVE.md). The archive retains original paths
under `/Volumes/Parthu/MapsService-Archives/MapsService.nosync/evidence/`.
Storage migration does not change source admission or original procedure status.

The user further authorised relocating unnecessary workspace bulk to the same
connected drive, then explicitly required avoiding Docker rebuilds or Maps
runtime slowdown. Keep active datasets/mounts/databases, compiled current runtimes,
toolchains, working caches and browsers on the internal SSD. Only reviewed cold
historical generated outputs move; retain their compiled bytes for explicit
restore without a rebuild. Current plan/receipts:
`evidence/maintenance/external-workspace/20261103T120441.693863Z/`.

## P13-T011 validation authorisation — 3 November 2026

The user subsequently authorised the seven independent final procedures and
explicitly requested completing P13-T011 again after storage migration. Its
long validation is authorised; earlier deferral paragraphs above are historical.
Official-source research remains paused and the Java-owner contract remains
unavailable. No further permission question is needed for this same local
P13 scope. Host memory-pressure mitigation is being coordinated with the user;
other applications must not be closed by the agent.

## Unresolved issue deferral — 3 November 2026

The user directed that unidentified issues be recorded and revisited after the
remaining Maps procedure work. P13-T011 timing investigation is deferred as
MAPS-VAL-001; no more unchanged attempts. This supersedes its active diagnostic
priority, not its original acceptance criteria. Current queue: `evidence/acceptance/maps-pending-queue/20261103T084924.498885Z/HANDOFF.md`.


## Retained-source engineering completed — 3 November 2026

The agent completed an inactive six-PIN quality exclusion candidate and24new
long/dense/unreachable source-consistency checks, reusing216short checks.
`evidence/acceptance/source-agent-work/20261103T090439.174268Z/CURRENT-RUN.json` is current. Provided origin/version/bytes/metadata,
source-math pairs and the original uploads remain provided. No repeat input is
due. Actual official/source admission is distinct and research remains paused.
Original P07/P09 acceptance and engine/server-queue/resource gates remain open;
source-relative defaults do not certify current road law. P13 timing is deferred.


## 3 November 2026 — user-supplied mirror research reviewed

The user reported the official source unavailable during maintenance and supplied
Bharatlas/Kaggle as interim metadata references. Review of these two pages is
now authorised; this does not resume unrelated external searches or downloads.
Retained page snapshots and extracted publisher metadata: `evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json`.

Bharatlas labels 19,312 polygons as data.gov.in/GODL-India, with a May2025 source
period and mirror retrieval2026-05-21. It names `yashveeeeeeer/india-geodata` as
publisher, links the government homepage rather than an exact resource, and
lists GeoJSON90,323,643bytes. Retained Kaggleversion1is90,323,809bytes with
SHA256fda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947.
The166byte declared-size difference rules out assuming identical current files
from count/name alone. No new dataset was downloaded, parsed or selected.
Prior Kaggle exact-version receipt is reused; its CC0label remains separate from
the new mirror GODLlabel. Mirror dates are recorded as claims, not invented
source-effective timestamps. The page also describes Voronoi approximations;
this attributed limitation is retained without claiming independent survey proof.

This advances corroborating provenance/format/licence metadata. It does not yet
establish exact government-byte/version/terms applicability or admit a source.
The six-PIN inactive quality candidate, original file/index/release and prior
mathematical/native results remain unchanged. No repeat source confirmation,
upload or user-authored examples are required. An optional scoped request to
inspect the named publisher provenance is pending; no third-site research was
performed without a reply. ApplicableCP-002/006/007/018/023/033/037. Existing
coverage is reused; no new code/test/native run is needed for metadata records.
Original accounting remains405/507scoped,66/168delivery,38Maps remaining,delta0.


## 3 November2026 — bounded publisher provenance follow-up finished

The user authorised the necessary follow-up with a strict ten-minute ceiling.
Started10:33:06UTC,deadline10:43:06UTC; research stopped early. Inspected pinned
repositorycommite4d776828a8fc08ef1204f5ba8f4c5ca53077eda,postalREADME/metadata,
releaseAPIassetchecksums,postal catalogue and repositoryOGLnote. No dataset
payload was downloaded, no source reparse/native rerun or release/admission.

The source chain still does not provide the exact governmentresource/version/
checksum or an independently verifiable transformation tying the retained raw
KaggleGeoJSONto that original. Bharatlas saysGODL-India; publisherREADMElabels
releasefilesCC0; postal-groupmetadata/catalogue saysCC0/CC-BY4. The repository
OGLnote explicitly applies toPMGSYroads,not postal boundaries. Generic2024group
metadata does not establish the mirror'sMay2025claim or exact source-effective
date. TransformedParquet/PMTiles/GeoJSONL7zchecksums are provided but are not
checksums of the retainedrawGeoJSON. Findings are recorded without assuming
that differing byte lengths mean differing geometry or that any label is illegal.

**Why originalP07-T030cannot complete:** admitted actual officialsource is an
explicit originalprecondition; these records corroborate the product but do not
establish exact upstream admission. Originaladmittedpostal/adjacencyrelease
acceptance also remains. Exact missing evidence is a dataset-specific preserved
or authoritativegovernmentpublication/metadata record binding product/version to
the retainedbytes or documenting a verifiabletransformation, and its applicable
licence/effective-date basis. ExistingmetadataPDF,Kagglebyteproof,quality and
mathematicalresults remain provided within their actual scopes.

Evidence:`evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/report.json` and `evidence/acceptance/postal-mirror-review/20261103T103044.585134Z/HANDOFF.md`. The earlier pending optional
publisher question is resolved by the authorised bounded review. No new question,
repeateddatarequest,backgroundsearch or another retry is due. Research is now
stopped pending user direction. Originaldelta0;405/507scoped,66/168delivery,
38Mapsremaining. P13timing remains deferred; identity/gateway untouched.


## P09-T030 local corpus review completed — 3 November2026

The dated Geofabrik source checksum/header and retained OSM/Geofabrik terms,
independent source expectations and240native observations now have a completed
agent review for **named local corpus QA only**. No new upload, external research,
source download, user-authored route examples or human/account grant was needed.
`evidence/P09/routing-acceptance/20261103T111836.249238Z/local-corpus-source-manifest.json`
passes the existing four-gate intake for that narrow scope; the broad original
production-candidate manifest remains unchanged. OriginalP09-T030 now passes in
bounded scope. Current receipt:`evidence/P09/P09-T030/manifest.json`.
Historical claims that P09-T030 still needs certified current road law or internal
engine-stage queue measurements are superseded: those are not the original
procedure requirements. Actual dated-source legality/path checks and declared
application admission/resource measurements are retained without broader claims.

## Four answers for the open checks — 25 December 2026

About 00:45 IST the user answered "Accept all four" to these sentences, which another session put to them and passed on in these words:

1. "Certificate alert: turn on a daily check that emails you, in the next ship." (P15-T020, R8.) This replaces, for this one alert, the
   deferral of 3 December (item 4 of "Staging load path…" above).
2. "Logs: adopt the drafted policy, which keeps them for 14 days on the server." (P15-T008.)
3. "Public publishing: adopt the drafted policy, and keep publishing closed until its missing parts are built." (P15-T023.)
4. "Withdrawing a routing control: leave it out for now, because the product has no such feature." (P15-T031.)

They were also told that accepting does not start a ship. Parts of the two drafts that these sentences do not mention were not
recorded as accepted, but listed for them.

About 01:00 IST the user answered "Accept them" to "Accept the draft policy parts you were not told about, as recommended?". The list they had was:

- **Logs:** security events without a limit for now; only the server's operator reads the logs, without logging each reading; metrics and diagnostic
  captures are not kept; P15-T008 is judged on the server with its own logs.
- **Publishing:** withdrawn records and reports deleted after 1 year, requested drafts within 30 days, audit entries after 2 years; a second person
  publishes; reports handled within 7 days and disputes by another publisher; a public report form.

This starts no ship, and publishing stays closed until its five parts are built.

## The image scan runs monthly — 29 December 2026

The user answered "let's keep the scan monthly" to "Should the image scan run every week?". `supply-chain.yml` runs on the 8th of each
month. This ends the hold of 23 December for that schedule only: no ship starts a scan, and one by hand still needs the user's yes.
The user then answered "Yes, encrypt it" to "Should I encrypt the scan report so only you can read it?".
