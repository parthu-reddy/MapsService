# OG02 — Actual implementation progress

**State:** in progress; W01 locally verified. The complete source-feasibility
phase remains open. No production source is admitted and no lessons file is
created for this unfinished phase.

## Implemented and tested

The source manifest schema and `tools/source_intake.py` implement bounded
binary intake, SHA-256 identity, atomic immutable content publication, separate
original/derived identities, exact terms snapshots, separate job histories and
independent source-admission gates. Source URLs discard userinfo, query and
fragment before persistence; supplied credential headers are not copied.

`make source-tests` passed **18 tooling tests**, including real local files,
concurrent duplicate acquisition and a genuinely truncated loopback HTTP
response. These support source-engineering correctness; they do not count all
18 source-dependent P01 scenarios as accepted or admit national data.

Accepted tooling run: [20261019T053132.646517Z](../../../evidence/P01/tool-tests/20261019T053132.646517Z/observations.json);
[actual log](../../../evidence/P01/tool-tests/20261019T053132.646517Z/unittest.log);
[W01 evidence](../../../evidence/P01/P01-W01/manifest.json).

## Actual acquisition findings

- The public-source probe obtained catalogue/announcement/SoI notice/FAQ and
  OSM copyright responses. [Probe report](../../../evidence/P01/source-probes/20261019T051814.243053Z/report.json).
  Portal/notice bytes are metadata, not postal or coverage dataset originals.
- A **458,451-byte** OSM development sample was preserved
  with an immutable checksum and copyright snapshot. It contains
  **1,148 nodes, 125 ways and 50 relations**.
- Inspection found **1,684 missing referenced entities**.
  The sample is useful for bounded inspection and is not accepted as a
  reference-complete graph/cartographic build. Source-level effective date and
  declared-CRS evidence remain unverified; object edit dates do not substitute.
- At that historical run, actual postal and approved political/coverage originals were missing. See the newer receipt below; postal candidate bytes are now supplied.
  The specific 1:15M SoI notice requires intended-use/product review; other
  products retain their own separate terms. DEM/auxiliary admission remains open.

[Actual feasibility dossier](../../../evidence/P01/feasibility-dossier.json) records
counts, source-age uncertainty, unsampled strata and unknown national costs.
No national completeness/cost estimate is inferred from the tiny sample.

## Commands

```sh
make source-tests
python3 tools/source_intake.py ingest-local --spec PATH_TO_SPEC --file PATH_TO_ORIGINAL --terms PATH_TO_TERMS
python3 tools/source_intake.py check PATH_TO_ACQUIRED_MANIFEST
```

Intake defaults to a 100,000,000-byte ceiling; larger originals need an explicit
reviewed byte/storage budget. Source dates may be ISO dates at their actual
granularity; do not fabricate midnight. `check` reports eligibility/blockers
and performs no production activation.

Originals/partial attempts live under Git-ignored `data/originals/`; candidate
manifests live under `data/manifests/sources/`. Every successful intake starts
authority, permission and quality pending. Downloading bytes never auto-grants
rights or quality. CAS read-only files and hashes detect accidental corruption;
this convention is not a WORM guarantee against privileged filesystem changes.

## Required input and next safe action

Read [human-responsibility.md](HumanResponsibility/human-responsibility.md) and its receipt checklist. Postal candidate files and commercial/public intent are now received; exact provenance/terms/dates and the directory remain open. Political/coverage work is deferred by direct user request, with no current submission requested. Docker is now verified after the user started it;
the earlier missing-engine finding remains preserved as historical evidence.
Continue labelled fixture work; preserve current evidence and all unresolved
gates. Do not close the whole phase or create its lessons file yet.

## 2026-10-19 uploaded sources and actual-data progress

**No production admission or whole-unit acceptance is claimed.** The user supplied
11 files (360,959,541 bytes), confirmed commercial/business and daily public use,
and deferred political/coverage work. The selected source-review role is
`MapsDataApprover`; no account or RBAC grant was created. Every uploaded file was
preserved and its immutable copy hash verified.

Both GeoJSON files contain 19,312 features/unique PINs, 21,204 components, 514 holes
and 3,340,177 coordinate positions. Properties match for all PINs. Nine feature
representations differ, including coordinate content for 509129; all nine pairs
are topologically equal and valid in actual pinned PostGIS. Initial 22-instance
and targeted 18-instance samples had no invalid/empty geometry. This is bounded
sampling, not full-source validity, accuracy, gap/overlap or official authority.
Five new Go **engineering inspector** tests passed; they are not product/API tests.

Uploaded Shapefile/DBF headers/indexes are consistent at 19,312 records; KML and
Parquet received limited framing checks. The uploaded PMTiles archive served
through Martin and one tile independently decoded (111 polygon feature instances).
Its z0–10 simplified/coalesced display geometry is not a canonical adjacency source.

A new actual OSM sample contains 2,321 nodes, 280 ways, 2 relations and zero missing
references in the returned set. Its copyright snapshot and source base timestamp
are retained. Pinned pyosmium semantic conversion, Valhalla graph build, Planetiler
archive build, real route/matrix/map-matching and independently decoded Martin tile
checks support bounded actual-source interoperability. The earlier incomplete OSM
sample and failed selector attempt are retained. These observations establish no
national completeness, production costs, source permission or full P02 acceptance.

The [detailed review](HumanResponsibility/source-review-2026-10-19.md) links exact
commands, input/artifact hashes, failed and successful runs, source findings and
remaining review. [Receipt checklist](HumanResponsibility/checklist.md) distinguishes
provided data from missing exact-source metadata/terms and the separate directory.
The current [dossier](../../../evidence/P01/feasibility-dossier.json) preserves its
previous version. All three candidate gate checks remain blocked as expected;
political acquisition stays deferred and `G-COVERAGE-SOURCE` stays open.

## Additional OSM uploads received later on 2026-10-19

Seven dated PBF extracts (India and six zones), 3,423,731,116 bytes total, now have
publisher MD5 comparison, SHA-256-preserved copies and header metadata. All match
the dated Geofabrik sidecars and report source time 2026-10-18T20:25:06Z. A bounded
relation-tag scan of the smallest regional file found 1,150 administrative
boundary relations. No full geometry assembly, national import/build, production
source admission or work-package acceptance was performed. Postal metadata/terms/
directory and remaining rights/quality gates remain open. See [the latest OSM
review and preserved failed/successful evidence](HumanResponsibility/osm-extract-review-2026-10-19.md).


## Download properties and user deferral

The user requested available file properties be inspected and the remaining
postal source information parked. A reusable read-only collector now uses the
native macOS xattr CLI for exact supplied filenames/Downloads counterparts.
Six files match uploaded SHA-256 and retain saved WhereFroms (Bharatlas/R2 and
Kaggle storage). The copied upload files lack that attribute; no attribute is
invented. The initial unavailable `os.getxattr` attempt is recorded. The
screenshot was preserved with matching SHA-256 and a receipt entry.

[Current evidence](../../../evidence/P01/download-metadata/20261019T143615.330431Z/report.json) and
[metadata review/deferral](HumanResponsibility/download-properties-review-2026-10-19.md)
record the exact scope. No network request or new dataset acquisition occurred.
The source metadata/terms/date follow-up is parked; source admission remains
pending and no work/scenario is falsely accepted. Directory purpose was
explained, with no new acquisition request. Independent implementation continues.

## Directory CSV and boundary metadata PDF received

The user subsequently supplied the separate directory and an AIKosh boundary
metadata PDF. Both originals were retained, copied to immutable storage and
SHA-256 verified. A bounded reusable inspector ran after six tiny tests passed;
an independent pandas read reconciled the actual CSV counts and mismatch sets.
There are 165,627 directory records and 19,586 valid distinct PINs. The existing
boundary index has 19,312 PINs; 19,302 overlap, 284 are directory-only and ten are
boundary-only. These are identifier counts, not spatial/coverage approval.

Coordinate diagnostics found 12,009 records missing one/both coordinates, 224
world-range violations, six non-numeric pairs and further suspicious positions.
Two exact duplicate extra rows and six candidate-key collision groups require
identity review. No silent deduplication, coordinate swap or upload edit occurred.
The CSV source manifest remains acquired with authority/permission/quality pending.

The two-page PDF was extracted, rendered and visually inspected. It names the
boundary catalogue/author, 2025-06-30 catalogue labels and Open Government License,
India. It does not supply full terms, an uploaded-resource checksum/version,
dataset-effective date or CSV metadata. Saved download metadata identifies the
CSV's API resource locator. Broader follow-up remains parked; no new human action
is requested and no work package/full scenario/source admission was accepted.

[Findings and integration flow](HumanResponsibility/directory-metadata-review-2026-10-19.md),
[receipt and independent reconciliation](../../../evidence/P01/directory-metadata-review/20261019T144236.302132Z/receipt.json),
[full inventory](../../../evidence/P01/directory-metadata-review/20261019T144236.302132Z/directory-inventory.json).
The original source documents and research supplemental plan remain unchanged.


## Source-admission research reopened — 26 October 2026

The user explicitly requested source research alongside the public integration and actual regional pilot. Reused the existing supplied-version/metadata/quality review; captured current bounded primary-source licence/catalogue pages and the dated Geofabrik checksum. The directory's discovered official CSV download returns 403; no bypass or source substitution occurred. AIKosh confirms the catalogue/OGD locator/licence claim but supplies no binding checksum/effective-date for the exact uploaded versions. Public embedded demo API keys are redacted with original-response hashes retained. Research is complete with unresolved admission gates, not source approval. See HumanResponsibility/source-admission-research-2026-10-26.md and evidence/P01/public-metadata-review/20261025T184940.011481Z/report.json. CP-006/009/018/023 apply; all source manifests and uploads remain preserved.

Source preservation review found a literal PDF filename with brackets omitted by a glob-based supplemental selection. The original intake receipt's exact upload_path supplies the correct literal path; both provided directory/PDF uploads, immutable copies and the properties image now verify as five paths. The independent filename control and final supplemental receipt are retained in the session development evidence. This is CP-031; it changes no resource bytes or admission gate.
