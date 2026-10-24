# Bounded source engineering experiments

These Python scripts and the Go inspector are **source engineering tools**.
Application services remain Go and browser code remains TypeScript. These tools
are not a production ingestion service, an application scaffold, a role grant or
source admission. They freeze the 19 October 2026 receipt/candidate identities;
changing a source requires new intake and review, not silently replacing a URL.

Start with the owning [OG02 review](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/source-review-2026-10-19.md).
Originals and transient engine artifacts remain local/Git ignored. Commands create
new timestamped evidence; retain failed runs. Docker probes require a local Unix
socket, use pinned images and resource caps, publish no host service ports, use
private/disabled networks and clean up only resources owned by their run. PostGIS
is amd64 emulation on this arm64 host; graph/archive services run native arm64.
No national import/build, paid provisioning or production promotion is performed.

## Reproduce existing-source checks

Run from the MapsService workspace with the project Go SDK, installed pinned
pyosmium engineering environment and Docker available:

```sh
python3 scripts/sources/run_postal_inspection.py --pins 335073,799156,242021,509129,799281,243751,799157,212108,243727
python3 scripts/sources/run_postal_sample_probe.py --sample-dir evidence/P01/postal-inspection/20261019T085855.244526Z
python3 scripts/sources/run_actual_osm_probe.py
python3 scripts/sources/run_postal_archive_probe.py
python3 scripts/sources/inspect_supplied_formats.py
python3 scripts/sources/review_candidate_admission.py
```

The inspector reads at most 100 MB/source and 25,000 features, retains at most
16 sample features/2 MB, and keeps raw and explicitly wrapper-normalized hashes
separate. Its five tests cover independent counts/holes/multipart, order and
duplicates, limits/malformed documents, geometry/PIN findings, wrapper identity
and targeted sampling. It does not perform GEOS topology/accuracy validation.
The tiny PostGIS samples do that limited geometry-validity comparison separately.
No sample count is a national completeness claim.

`receive_postal_resources.py` can repeat checksum-verified intake of this exact
11-file receipt while retaining the uploads. It checks expected sizes/hashes,
uses the tested immutable source-intake tool, and records both candidate manifests
and copy destinations. Repeat acquisition creates new job history, not new rights.
`acquire_osm_sample.py` fetches a new bounded actual sample from Overpass and the
OSM copyright page (5 MB/2 MB caps). A new network result is a new candidate and
requires inspection; the engine probe deliberately uses the frozen reviewed
sample, not whatever a later URL returns. `capture_source_pages.py` preserves
public metadata/doc snapshots; these are not exact-resource terms approval.

Actual OSM source data is attributed to [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
The custom tile profile uses the upstream [Planetiler custom-map DSL](https://github.com/onthegomap/planetiler/tree/main/planetiler-custommap).
Uploaded archive header observations follow the [PMTiles v3 specification](https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md).
All source authority, permissions, source-age, geographic representativeness,
full dataset quality and production capacity gates remain independent.

## Later large OSM uploads

`receive_osm_extracts.py` must run with `.tools/pyosmium/bin/python`. It preserves
the seven fixed dated uploads under a separately recorded **4 GB total, 2 GB/file
raw-copy budget**, requiring at least 20 GB free after its conservative copy
estimate. It compares dated HTTPS publisher MD5 sidecars, calculates local SHA-256,
reads PBF headers only and keeps all new source gates pending. It never imports
national objects or builds a graph/archive. MD5 is a distributor checksum check,
not cryptographic signing or production permission.

`inspect_osm_boundary_tags.py` reads relation tags only from the smallest uploaded
region under a 120 MB input budget. Run it with a 60-second parent-process timeout,
as recorded in the [OSM review](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/osm-extract-review-2026-10-19.md).
Counts do not establish complete boundary geometry or approved country coverage.
The failed extensionless-file auto-detection attempt is retained; the successful
reader explicitly declares `pbf` for immutable objects named `original`.
