# OG06 — Implementation checklist

**State:** in progress; P04-W01–W05 locally verified. Native synthetic staging/import only; no actual source admitted or active product release.

- [x] Read the current folder, contracts, tracker and available completed-predecessor lessons. OG01 lessons read; unfinished OG02/OG04 have no whole-unit lessons.
- [x] Resolve prerequisites and independent fixtures for P04-W01: P01-W01 and P03-W04 accepted; Docker and local Go verified. Actual-source/rights gates remain open and follow-up stays parked.

## Work packages

- [x] **P04-W01 — Implement acquired-object validation, checksums and release-scoped staging**
  - [x] Acceptance: Wrong hash/format/CRS/oversized input rejected before activation. Tiny GeoJSON/gzip candidates only; no activation operation.
  - [x] Retain actual invocation, versions, observed results and evidence: [current proof](../../../evidence/P04/P04-W01/manifest.json), [implementation](implementation.md).
- [x] **P04-W02 — Import postal directory, boundaries and coverage with provenance**
  - [x] Acceptance: Offices/PINs/parts remain distinct; invalid and missing data reported. Ten native cases pass on tiny synthetic sources; no actual-source admission.
  - [x] Retain actual invocation, versions, observed results and evidence: [current proof](../../../evidence/P04/P04-W02/manifest.json), [implementation](implementation.md#p04-w02-postal-domain-import-and-coverage-accepted).
- [x] **P04-W03 — Add quality/repair-review workflow, geometry metrics and stratified review report**
  - [x] Acceptance: No invalid official feature silently repaired/published. Eleven native synthetic cases verify unchanged quarantine, hash-bound explicit reviews, canonical/display precision, WGS84 metrics and stratified drift.
  - [x] Retain actual invocation, versions, observed results and evidence: [proof](../../../evidence/P04/P04-W03/manifest.json), [implementation](implementation.md#p04-w03-quality-quarantine-and-explicit-review-accepted).
- [x] **P04-W04 — Prepare reference-complete OSM, graph/basemap/search inputs and owned indexed public feature/POI subset**
  - [x] Acceptance: Source/config hashes reproducible; stable type-qualified IDs/categories; grade-separated roads never snapped. Eight native synthetic XML preparation/index cases pass; actual PBF/large-source admission remains open.
  - [x] Retain actual invocation, versions, observed results and evidence: [proof](../../../evidence/P04/P04-W04/manifest.json), [implementation](implementation.md#p04-w04-osm-build-inputs-and-owned-public-subset-accepted).
- [x] **P04-W05 — Add checkpointed jobs, quotas, retry/idempotency and inactive-release cleanup**
  - [x] Acceptance: Restart after interruption does not duplicate features or damage active data. Ten native cases pass on tiny synthetic acquired GeoJSON jobs, including real SIGKILL/ENOSPC and parser/SQL cancellation; other adapters and product release stay separate.
  - [x] Retain actual invocation, versions, observed results and evidence: [proof](../../../evidence/P04/P04-W05/manifest.json), [implementation](implementation.md#p04-w05-checkpointed-inactive-jobs-accepted).
- [ ] **P04-W06 — Produce admitted source release manifests and compatible dataset pointers**
  - [ ] Acceptance: Full QA/rights gates pass; missing originals keep affected production gate open.
  - [ ] Retain actual invocation, versions, observed results and evidence.

## Primary scenario execution

- [x] `P04-T001` — Checksum mismatch stops before parser or serving mutation; hash-before-parser/zero-row oracle passes.
- [x] `P04-T002` — Declared format and malformed payload are rejected safely; HTML, truncation and second-feature native failure/rollback pass.
- [x] `P04-T003` — Compressed input cannot evade expanded byte budget; acquired plain/gzip and expanded gzip L−1/L/L+1 pass, actual cgroup peak retained.
- [x] `P04-T004` — Archive paths and remote references cannot escape worker; traversal/absolute-entry ZIP disabled, internal HTTP hit count zero.
- [x] `P04-T005` — CRS conversion preserves canonical geometry; declared 4326/3857 point/polygon independent oracles pass at staging. P04-W02 domain CRS import also verified.
- [x] `P04-T006` — Undeclared mixed CRS is not silently assigned; missing/unknown/per-record CRS rejected at staging. Source-quality interpretation remains separate.
- [x] `P04-T007` — Nonfinite and out-of-range coordinate inputs fail; NaN/±Infinity/overflow/range/no-swap cases pass at staging. The W03 QA command also rejects nonfinite/range coordinates without clamping.
- [x] `P04-T008` — Office/code/part counts retain postal identities; Native ledger verifies offices/PINs/features/parts, retired/directory-only/boundary-only states and source provenance.
- [x] `P04-T009` — Duplicate source identifiers are reported deterministically; Conflicting office/boundary/coverage source IDs reject deterministically; legitimate same-code features/parts remain separate.
- [x] `P04-T010` — Invalid official boundary is quarantined unchanged; Invalid bow-tie source/lexical bytes and original hash retained; repaired preview remains separate and unpublished.
- [x] `P04-T011` — Repair structure changes require explicit review; Split/collapse/collection, decline/approval, stale-report and no-clobber receipt cases pass; review never admits data.
- [x] `P04-T012` — Legitimate holes and disconnected islands are preserved; Native import and W03 QA preserve holes/islands and original EWKB.
- [x] `P04-T013` — Canonical precision is independent of display simplification; Tiny positive common canonical edge survives an empty reduced-precision display derivative; canonical EWKB lineage remains explicit.
- [x] `P04-T014` — Geodesic area and length meet independent metric oracle; Two-latitude WGS84 area/perimeter agree with separately invoked GeographicLib polygon oracles.
- [x] `P04-T015` — Entire custom geometry coverage differs from centroid test; Whole canonical crossing/hole/multipart shapes and multi-region union checked under W02; W03 read-only QA leaves those canonical inputs unchanged. No centroid-only decision or clipping.
- [x] `P04-T016` — Coverage boundary points are admitted but holes are not; Outer/island/hole-ring boundaries are covered, hole interiors/gaps/political-only locations are not; missing coverage is unavailable.
- [x] `P04-T017` — OSM reference completeness protects graph and basemap; Full way/node/nested-relation references verified; missing node/via/way/relation reject before export/staging.
- [x] `P04-T018` — Nearby grade-separated roads never acquire invented topology; Under-2-metre flyover/service nodes remain distinct; exact original access/layer/oneway/restriction and ordered references retained.
- [x] `P04-T019` — Owned POI subset retains stable type-qualified IDs; String node/way/relation IDs do not collide; nullable unknown fields, large IDs, stable revisions and indexed owned subset verified.
- [x] `P04-T020` — Repeated and concurrent staging jobs are idempotent; Local/cross-workspace locks and completed/lost-response retry preserve exact features and stable output hashes.
- [x] `P04-T021` — Interrupted checkpoint resumes without replaying accepted steps; Actual SIGKILL after parsed checkpoint retains interruption; parser file hash/mtime is unchanged and output matches clean build. Lost DB commit acknowledgement is reconciled.
- [x] `P04-T022` — Disk full cannot partially activate an input release; Actual 2 MiB tmpfs ENOSPC produces explicit failure; owned-fill reclamation and retry succeed with live synthetic serving A unchanged.
- [x] `P04-T023` — Cancellation and parser timeout release bounded resources; SIGTERM, SQL deadline and separate decoded-input parser deadline terminate with explicit states; no orphaned SQL remains and locks/slots are reusable.
- [ ] `P04-T024` — Candidate incompatible pointers cannot activate; execute all variants.
- [ ] `P04-T025` — Missing actual source cannot satisfy production dataset admission; execute all variants.
- [x] `P04-T026` — Cleanup targets only failed inactive candidate artefacts; Exact owner/status/exclusive lock and allowlisted cleanup retain histories and original/prior/active/unrelated sentinels; symlink/foreign-owner/succeeded cleanup reject.
- [x] `P04-T027` — Source drift beyond expected changes requires stratified review; Synthetic lost-island/state/PIN-count drift produces record/geography-specific review findings and explicit decline; admitted actual-source comparison stays open under W06.

## Participating scenarios

Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.

## Closeout

- [ ] Review participating regressions, recovery and all applicable external gates.
- [ ] Preserve failures and record pass/fail/blocked truthfully.
- [ ] Update implementation progress and source milestone acceptance references.
- [ ] After actual whole-unit completion, record observed mistakes and improvements.
