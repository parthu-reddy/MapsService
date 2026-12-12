# Staging-nine batch — decisions and observations

Batch `maps-staging-nine`, frozen 11 December 2026 by `prepare_plan.py` on the user's "Yes, set it up". Baseline ledger
481/507 passed, 26 remaining (SHA-256 `b194220177a4…b256`, main `7d88cbd36`). Preflight: `preflight.json`,
`preflight_valid`, all nine targets `ready_for_implementation`. Pitfalls applied: CP-037, CP-048, CP-065, CP-073, CP-077,
CP-095, CP-097; new CP-105.

| Target | Waits on | State |
|---|---|---|
| P15-T007 | — | Runs; one product finding open (below) |
| P15-T002 | — | Not started |
| P12-T029 | — | Not started |
| P14-T004, P14-T005, P14-T006, P14-T017 | H28-LOAD | Not started |
| P15-T008 | User adopts `docs/development/TELEMETRY-RETENTION-POLICY-DRAFT.md` | Not started |
| P15-T023 | User adopts `docs/development/PUBLICATION-MODERATION-POLICY-DRAFT.md` | Not started |

## Untrusted "passed" manifests

Untracked `evidence/P1{2,3,4,5}/*/manifest.json` files, all written 12 November 2026 08:22 local, claim `passed` for 25
procedures, including open ones (P12-T029, P14-T004, P14-T017, P15-T002, P15-T008, P15-T020, P15-T025, P15-T031).
Examples: P15-T002's command is `supply_chain.py --help`; P14-T004 and P15-T002 share identical start/finish instants.
They are not ledger receipts, the ledger does not count them, and this batch never reuses them as proof.

## P15-T007 runs (harness/boundary.py)

All runs keep their full report under `runs/P15-T007/<run>/report.json`.

1. `20261211T124639Z` (first failure, retained): 3 checks red.
   - `public_revision_serves_only_documented_names`: an oracle mistake. `../catalog` and `%2e%2e/catalog` under
     `/public/<rev>/` were normalised by the proxy to `/catalog` and got the SPA `index.html` (same hash as `/`). Fixed
     by applying the SPA-fallback classification the enumeration check already used (CP-105).
   - `private_reads_refused_and_not_bypassed`: an oracle mistake. A random bearer token gets `400
     MIXED_CREDENTIAL_REFUSED` instead of the anonymous 404. No variant was 2xx. The check now requires every variant
     to be a refusal, and the role-query and forged-header variants to equal the baseline exactly.
   - `martin_roles_read_no_private_relation`: a real observation, below.
2. `20261211T125019Z`: the bypass check still red. Bodies differed at identical length by the per-response
   `request_id` (CP-065 recurrence). Blanked by name.
3. `20261211T125328Z`: `/api/v1/resource-jobs/` (trailing slash) gets the gateway's Spring default 404, with its own
   `timestamp` and `requestId`. Blanked by name.
4. `20261211T125639Z`: all checks green except `martin_roles_read_no_private_relation`.

Verdict guard: `harness/test_boundary.py`, 10 tests built from run 4, each plants one defect and sees exactly its check
turn red (10/10 pass).

Observed and passing on run 4:
- Documented public interfaces answer.
- 42 enumeration paths for Martin, Valhalla, Nominatim, the release, the edge and operator internals each get a refusal
  or the SPA fallback.
- Direct TCP to 18 ports on the VM address does not connect.
- Martin's own catalogue, read inside its network namespace, lists only `basemap` and `public_fixture`.
- 182 `SET ROLE` + `SELECT` attempts as `martin_runtime` and `maps_martin` on every private relation are denied.
- Neither Martin role is superuser, `BYPASSRLS` or `CREATEROLE`.
- Only the proxy binds a public port.
- Role query parameters and 14 forged identity/routing headers on 9 private reads answer exactly like the anonymous
  refusal.

Open finding: both Martin roles can `SELECT` from `topology.topology` and `topology.layer`. These are the PostGIS
topology extension's metadata tables, both empty (0 rows each, read 11 Dec), granted to PUBLIC by the extension.
`deploy/postgis/initdb-postgis.sh` installs `postgis_topology`, plus `fuzzystrmatch` and `postgis_tiger_geocoder` on
PostGIS < 3.7. The live database has all five extensions. No Maps source references the `topology` schema; a search for
`topology.`, `postgis_topology` and `CreateTopology` in Go, SQL and Python found only comments and probe names. Proposed
fix: delete the unused extensions from the image's init and update scripts and drop them from the staging database,
then rerun the probe. Not applied yet. P15-T007 stays unfinished.

Limitation recorded for the receipt: the bypass probes use the anonymous public actor. A signed-in non-privileged
labouffe account (phone OTP) was not used.

## Topology/tiger fix (user: "Yes, remove them", 11 December 2026)

Source changes, all uncommitted:
- `internal/platform/database/sql/bootstrap.sql` drops `postgis_tiger_geocoder`, `postgis_topology` and
  `fuzzystrmatch`, then `DROP SCHEMA IF EXISTS topology, tiger, tiger_data RESTRICT`. Bootstrap runs on every
  `stack.py up/deploy` and in every native test database. Upstream PostGIS images install these extensions too, so
  bootstrap is the place that enforces the invariant.
- `deploy/postgis/initdb-postgis.sh` and `update-postgis.sh` no longer install them. The image's build-time check in
  `Dockerfile.postgis` (`CREATE EXTENSION postgis_topology` in a throwaway cluster) is unchanged, so the PostGIS
  compile layer is not rebuilt.
- `internal/platform/database/native_integration_test.go`: after bootstrap the extensions are exactly
  `plpgsql,postgis`, and the `topology`, `tiger` and `tiger_data` schemas are gone.
- `scripts/implementation/probe_database.py --image`: runs a local PostGIS image when OCIR refuses this Mac (it did on
  11 Dec: "not authorized"). It is recorded as `database_image_override`, so the run never stands for the pin.

Runs, all on the local `mapsservice/postgis:18.6-3.6.4-arm64` image, not the OCIR pin:
- `evidence/P03/database-runs/20261211T130324.509934Z`: OCIR pull refused, no test ran.
- `evidence/P03/database-runs/20261211T130427.895928Z`: red without the bootstrap drop (`fuzzystrmatch,plpgsql,postgis,
  postgis_tiger_geocoder,postgis_topology`). This proves the assertion can fail.
- `evidence/P03/database-runs/20261211T130442.457606Z`: red with the extension drop only. The `topology` schema survived,
  because a home schema is not an extension member. Fixed with `DROP SCHEMA ... RESTRICT`.
- `evidence/P03/database-runs/20261211T130500.196017Z`: `passed_database_foundation`.

Also passing: `go test ./internal/platform/database ./cmd/maps-db`, the integration compile, `make contracts-test`,
`make contracts-check`, `scripts/dev/repository_guard.py`, `harness/test_boundary.py` (10/10), and `bash -n`/`sh -n` on
both init scripts. No SQL in Maps uses fuzzystrmatch, tiger or topology functions; Nominatim keeps its own database.

Next: commit, publish the images (tools image with `maps-db`, and PostGIS) and deploy. `stack.py deploy` then runs
bootstrap, which drops the extensions on the staging database. After that, rerun `harness/boundary.py`.

## Ship and P15-T007 pass (user: "Yes, commit and ship", 11 December 2026)

- `0dda1f7c8` (fix and batch records) pushed. The first `ship.py` stopped at foundation-checks run 48802895308:
  `test_registry.PostgisInputs.test_init_scripts_are_the_bytes_p02_recorded` still pinned the old init-script hashes.
  Nothing was published or deployed. Recorded as a CP-102 recurrence.
- `ead05f992` updated the two hashes. No other file recorded them. Local `scripts/dev/ci.py` passed all 17 stages
  (`evidence/P03/ci-runs/20261211T143922.798101Z`).
- Second `ship.py` exited 0: foundation, publish-images run 48806897209, pins commit `b3ba82ad6`, deploy receipt
  `evidence/deploy/oracle-staging/stack/20261211T150414Z-deploy.json` (8 images pulled, every verify check ok). The
  capabilities response reports postal, routing and search available.
- Read-only query on the staging `maps` database: extensions `plpgsql,postgis`; no `topology`, `tiger` or `tiger_data`
  schema.
- `harness/boundary.py` run `20261211T150441Z`: all 10 checks pass, including
  `martin_roles_read_no_private_relation`.
- `record.py P15-T007 runs/P15-T007/20261211T150441Z` wrote `evidence/P15/P15-T007/manifest.json` (passes
  `audit_manifest`) and `network-boundary-report.json`. It marked the ledger row passed (482 passed / 25 remaining)
  and updated `execution/STATE.json`, `PLAN.json` and the OG29 checklist and validation. `acceptance_batch.py --finish`
  lists P15-T007 `passed` and exits 2 because other targets remain.
- Mistake: while I reformatted `PLAN.json`, a one-liner opened the file for writing before reading it and emptied it.
  I restored it from `HEAD` and reapplied the P15-T007 target update. The finish check then validated it.

Original criteria vs run: the preconditions are the deploy receipt plus the VM inventory; the step is the public probe
families plus the VM role attempts; `expected:0` is covered by the documented, enumeration, direct-TCP, Martin-catalogue
and role checks; `expected:1` by the revision-variant and query, header and bearer bypass checks. Limitation: the
anonymous actor only.

## P15-T002 supply chain (user: "Go ahead with P15-T002 and P12-T029", 11 December 2026)

Reused the exact-current scan instead of rescanning: supply-chain-scan run 48808301185 ran on pins `b3ba82ad6` (the
current staging deploy) and failed. Its artifact holds the SBOMs and Grype output for all 14 images and 7 lock files.
Blocking findings (mandatory high, or unknown severity), each with its fix:

| Image(s) | Finding | Fix (source) |
|---|---|---|
| app, assets, public, release, tools | stdlib go1.27.3: GO-2026-7037/7038/7039/7049/7051/7052 | Go SDK go1.27.5 (`scripts/dev/bump_go.py --to go1.27.5`, 138 live files) |
| caddy | stdlib go1.26.11 + x/net v0.62.0 (7051/7052) | builder golang:1.27.5-alpine3.24, x/net v0.64.0 (needs x/crypto v0.60.0); the build asserts all three |
| postgis | gosu built with go1.26.11; sqlite-libs 3.54.1-r0 CVE-2026-119586 (high) | gosu builder golang:1.27.5; sqlite-libs 3.55.0-r0 from edge (OSV: last affected 3.54.1). Ends the 4 Dec "keep reported until fixed" decision |
| planetiler | /usr/bin/pebble built with go1.27.3 | deleted: the entrypoint runs java directly and nothing in Maps uses pebble |
| valhalla | glibc 2.39-0ubuntu8.12 CVE-2026-136270, dbus 4ubuntu4.1 CVE-2026-143951 (high) | no longer mirrored as-is: `deploy/Dockerfile.valhalla` applies Ubuntu updates; new publish-images job |
| gateway | glibc 2.35-0ubuntu3.18 CVE-2026-136270 (high), libsqlite3-0 0.8 | ApiGateway PR #9 `9efd9ae` (runtime apt upgrade); pinned in `deploy/java-integration.json` |

Local verification:
- `bump_go.py --check` is green, and goes red on a planted stale reference (`tests/foundation/test_bump_go.py`, 3 tests).
- Go 1.27.5 is installed by `scripts/technology/bootstrap_go.py`.
- Full `scripts/dev/ci.py` passed 17/17 stages (`evidence/P03/ci-runs/20261211T154112.090326Z`).
- Local arm64 builds:
  - proxy: the in-build version checks pass;
  - valhalla: libc6 2.39-0ubuntu8.13, dbus 1.14.10-4ubuntu4.2;
  - gateway: libc6 2.35-0ubuntu3.19, libsqlite3-0 0.10, user spring, JVM starts;
  - postgis: only the edge sqlite step was tested in isolation (musl unchanged).
- New test `test_valhalla_builds_on_the_upstream_image_the_local_probes_run`, seen red on a wrong digest.

Remaining for P15-T002: commit, then publish and deploy. The supply-chain-scan run that follows publish-images must report
`launch_eligible: true` on the new pins. Then record the dossier: per-image findings, licences and support, the trust
boundaries, the running digests and architecture from the VM. Medium and low findings stay reported; they are not waived.

## P12-T029 browser compatibility: blocked on a signed-in staging actor

Evidence: `runs/P12-T029/20261211T154525Z/observations.json`.
- The public map renders on staging, but slowly (about 20 s; 0.4–1.3 s per asset). One load stalled.
- `editing` is never set true by the edge. The original workflows (save, download, private overlays) need a signed-in
  user.
- Staging sign-in is a labouffe phone OTP. The seeded Dev customer was approved on 7 December for one check only.
- The existing suites assert synthetic fixture ids, so staging needs data-adapted variants. That is agent work, once
  an actor is allowed.

Recorded as a `blocker` on the target (`acceptance_batch.py --finish` reports `blocked_unfinished`).

Mistake: `record.py` updated `PLAN.json` but not `execution/CURRENT-BATCH.json`. `prepare_plan.py` writes the same plan to
both, and the finish check reads the second, so the committed P15-T007 target update never reached it. `record.py` now
writes both, and the files were re-synced.

## P15-T002 after the first deploy: one Valhalla image (12 December 2026)

Shipped `7f5a7eed9` (foundation 48898042960, publish 48898982022, pins `f5edd377`). Deploy receipt:
`evidence/deploy/oracle-staging/stack/20261211T234725Z-deploy.json`. Every staging image scanned free of high, critical
and unknown findings. Supply-chain-scan run 48900081381 still failed on `upstream:valhalla` CVE-2026-136270 and
CVE-2026-143951: probes, CI tools and the national routing scripts still ran the unpatched upstream image (CP-106).

User decisions: one Valhalla image ("Yes, one Valhalla image"), with runtime and identity split ("Yes, split them").
- Runtime: the published pin, built for linux/arm64 and linux/amd64 on upstream's index digest `cf618cca…`.
  `pins.py --sync-references` now writes the P02 valhalla entry (both platforms), `native-road-sdk.json` `image`,
  `deploy/Dockerfile.routing` FROM and the generated `internal/nationaltiles/valhalla_pin.go`. The two national scripts
  read P02.
- Identity: `routinggraph.EngineImage` and `native-road-sdk.json` `engine_identity` stay upstream 3.9.3 arm64
  `d9b50084…`, so the deployed graph and saved routes stay valid. `enumerate.py` checks and seals against
  `engine_identity`.
- The `national-routing` operator policies still name upstream. The national routing build now refuses them, as it
  refuses the old basemap policies, so they need refreshing before the next national routing build.

Not verified locally:
- Local Docker is not authorised to pull Maps OCIR images (the Planetiler pin is refused too), so local Valhalla
  probes need a pull-only registry login first.
- The native SDK's pinned `-dev` package versions have not been rebuilt against the patched image.

## P15-T002 passed on staging (12 December 2026)

Shipped `18d2225b6`: foundation run 48918058439, publish run 48918774727, pins `96e1db41c`, deploy receipt
`evidence/deploy/oracle-staging/stack/20261212T024342Z-deploy.json`. Supply-chain-scan run 48920427293 is
`launch_eligible: true` with no reasons and no exceptions.

New harness `harness/supply.py`, with 9 unit tests in `harness/test_supply.py`. Each rule was seen red with its defect
planted. It checks:
- the scan covers exactly the committed pins;
- every running container is its pinned digest on linux/arm64;
- the deploy receipt;
- the live capabilities;
- each image's licences: Go modules Syft leaves unlabelled are classified from their own licence files;
- each image's support: OS and runtime cycles from endoflife.date; Martin on Wolfi against its GitHub release line;
- the compose trust boundaries, plus the P15-T007 receipt.

Runs:
- `20261212T024901Z` passed, but it treated Wolfi as supported with no evidence. The rule was tightened, and that run is
  kept and not used.
- `20261212T025235Z` passed and was recorded.
- `20261212T025836Z` passed and was used for the refresh below.
- `20261212T030214Z` passed and is the current receipt. The harness then stopped keeping the scan's ~50 MB of SBOMs
  in the run folder; it keeps only `scan-report.json`, and the workflow run holds the rest. Earlier runs were trimmed
  the same way.

Ledger: 483/507 passed, 24 remaining.

Observations, none blocking:
- Gateway runs Ubuntu 22.04, which ends 2027-06-01.
- Martin 2.1.0 is available (pinned 2.0.0, same major line).
- Gateway and Planetiler Java archives keep unresolved licence metadata, listed in the dossier.
- Medium and low findings stay reported per image.
- In the app, tools, public, assets and release images, every binary after `maps-edge` reports `+dirty`. The app job
  builds into `out/` inside the checkout, and `out/` is not git-ignored, so Go's VCS stamp sees untracked files. The
  source is still the exact commit.

Refresh: two ships moved `deploy/pins`, so the P15-T007 receipt's input hashes no longer matched and
`acceptance_batch.py --finish` reported `invalid_delivery_contract`. P15-T007 was re-run on current staging
(`runs/P15-T007/20261212T025540Z`, 10/10). The new `record.py --refresh` re-records an already passed target with no
count change. P15-T002 was refreshed after it, because its inputs include the P15-T007 receipt. The finish check now
exits 2: P12-T029 is blocked and six targets are waiting.
