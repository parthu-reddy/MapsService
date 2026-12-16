# Staging-gated procedures on the Oracle VM — checkpoint 3 December 2026

> **Superseded (16 December 2026).** Kept as the 3 December record. Phase 12 (real all-India search, postal and
> routing) is done, and P14-T005 ran on the VM itself without the H28-LOAD rule; it is recorded at 485/507
> (`execution/maps-priority/p14-t005-oracle/CHECKPOINT.md`). Current state: `PROGRESS.md`.

Unfinished. No procedure run and no ledger change (481/507 passed, 26 open). Nothing committed.

## Decisions recorded
`docs/development/INPUT-DECISIONS.md`, "Staging load path, synthetic dynamic fixtures, renewal drill, alert email":
temporary OCI rule for the operator Mac /32 (H28-LOAD, requested in OG28 HumanResponsibility; not needed yet), synthetic
postal/search/routing fixtures deployed on staging for the load mix, internal-CA renewal drill plus origin-cert expiry
alert, and alerts deferred (reuse Food Delivery CommunicationIntegration when built; H11b withdrawn).

## Observed on the live site (3 Dec 2026, curl through Cloudflare)
- `GET /api/v1/capabilities`: `release: null`; map, editing, postal, routing, search and terrain all
  `available: false, DATA_RELEASE_UNAVAILABLE`, although tiles are served through the release embedded in the web build.
- `/api/v1/countries/IN/postal/560016` and `/api/v1/maps/search` answer 404 from the gateway: the production compose
  (`deploy/compose.production.json`) has no postal or search (discovery) service.
- The web search panel shows "Search could not be completed. Try again." while capabilities say search is unavailable;
  the postal panel correctly says "Postal data is not available yet". Cause not yet read in source.

## Findings for P15-T020 (from source, not yet drilled)
- Martin's DSN is `sslmode=require` (`scripts/deploy/vault_secrets.sh`), so it does not verify the database certificate;
  the relay DSN is `verify-full`. Candidate fix: `verify-full` with `sslrootcert` and the database CA mounted; test on the VM.
- `scripts/deploy/origin_certificate.py --help` crashes (it reads the resource paths unconditionally; the local key was
  deleted after install). The VM copy of the origin key is the only one, so an origin-swap drill must rename, not copy.
- Renewal runs only on `stack.py up/deploy` (internal_ca.sh, 365-day leaves, 30-day window); no timer.
- `stack.py verify`'s `exposure` check fails by design while the H28-LOAD rule exists.

## Update — all-India decision (3 Dec 2026)

The user chose real all-India search, postal and routing for staging ("Real, all of India"), replacing the synthetic
fixtures for the deployed site. The work is planned as
`docs/deployment/OracleStagingDeployment/Phase12_NationalServices/` (plan, checklist, validation, human items;
`validate_plan.py` passes). Key facts: the browser needs `maps-release` (`/api/v1/release/bootstrap`, live 404), the
gateway has no `/api/v1/release/` policy, edge capabilities are constant `false` for everything but the map, national
routing/postal/places builds are retained and reusable, national Nominatim was never built (disk quota).

## Next, in order
1. Phase 12 in its checklist order, starting with `scripts/deploy/national_services_check.py` seen red.
2. P15-T020 harness (as above); alert drill waits for the deferred alert work.
3. P12-T029 cross-browser run against staging; then ask for H28-LOAD and run P14 serially on the real data.
