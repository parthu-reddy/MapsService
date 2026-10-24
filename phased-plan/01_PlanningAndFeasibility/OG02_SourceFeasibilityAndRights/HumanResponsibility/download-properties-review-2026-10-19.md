# Postal file-properties review — 2026-10-19

The human supplied a Finder Get Info screenshot and requested inspection of
saved file properties, with the remaining source information **parked for later**.
No current metadata/terms upload or fresh research is requested. Directory
acquisition is not newly requested while its purpose is being explained.
Existing scope and source admission remain open, not waived or cancelled.

## Actual read-only findings

`python3 scripts/sources/inspect_download_metadata.py` inspects only exact
already-provided postal filenames and their exact Downloads counterparts. It
reads two whitelisted metadata attributes via `/usr/bin/xattr -px`, recording
local creation/modification dates, size and streamed SHA-256. It performs no
remote requests, download, national build or source admission. URL credentials,
query and fragment are excluded from persisted evidence.

Six exact Downloads files match the uploaded bytes and have saved WhereFroms.
The provided copies do not retain that attribute. Missing counterpart/attribute
is recorded as missing. No provenance is transferred from a different file.

| Matching supplied file | Saved download/page URL(s) |
|---|---|
| `All_India_pincode_Boundary-19312.geojson` | https://storage.googleapis.com/kagglesdsdata/datasets/9292700/14549274/All_India_pincode_Boundary-19312.geojson |
| `Datagov_Pincode_Boundaries.geojson` | https://pub-0429b8e3b5a946e69ea007df844a6f1c.r2.dev/postal/boundaries/Datagov_Pincode_Boundaries.geojson<br>https://bharatlas.com/ |
| `Datagov_Pincode_Boundaries.kml` | https://pub-0429b8e3b5a946e69ea007df844a6f1c.r2.dev/postal/boundaries/Datagov_Pincode_Boundaries.kml<br>https://bharatlas.com/ |
| `Datagov_Pincode_Boundaries.parquet` | https://pub-0429b8e3b5a946e69ea007df844a6f1c.r2.dev/postal/boundaries/Datagov_Pincode_Boundaries.parquet<br>https://bharatlas.com/ |
| `Datagov_Pincode_Boundaries.pmtiles` | https://pub-0429b8e3b5a946e69ea007df844a6f1c.r2.dev/postal/boundaries/Datagov_Pincode_Boundaries.pmtiles<br>https://bharatlas.com/ |
| `bharatlas-datagov_pincodes-20261019-0817.png` | https://bharatlas.com/ |

The Kaggle storage location supplies identifiers 9292700/14549274 in its path;
this is not independent official-publisher or licence verification. Bharatlas
and its R2 host are observed download/distribution locations. The embedded
Datagov name and saved referral URL do not, by themselves, establish the exact
upstream government resource/version or terms.

The screenshot's KML size is 74,444,825 bytes, matching the supplied KML. Its
Where from entries agree with the live Downloads metadata. Local Created and
Modified dates describe the local file, not the dataset's publication date.
No network source verification was performed after the human parked follow-up.

## Receipt and limits

- Original screenshot: `/var/folders/0h/ntc9lth93bq3sgfrgr9f9ylm0000gn/T/TemporaryItems/NSIRD_screencaptureui_nKh9cq/Screenshot 2026-10-19 at 20.03.30.png`.
- Preserved screenshot: `phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/source-properties/Screenshot 2026-10-19 at 20.03.30.png`.
- Original and preserved screenshot SHA-256: `9292dd47c8d7340c5b71f81fb66e22376b247f6bf870799a3b0aa9fb3b8d6ca3`.
- [Exact file/attribute/byte-identity evidence](../../../../evidence/P01/download-metadata/20261019T143615.330431Z/report.json).
- [Recorded deferral](../../../../evidence/P01/operator-decisions/2026-10-19-postal-source-followup-deferred.json).

The first Python metadata attempt failed because this macOS Python build has
no `os.getxattr`; it collected no metadata. The collector uses the native xattr
CLI instead and records unavailable attributes explicitly. Metadata collection
passed for the stated scope; publisher authority, licence/effective date, full
quality and production admission are unverified and the remaining follow-up is
parked. No completed-work checkbox or accepted source manifest is fabricated.

## What a postal-office directory means

A directory is tabular office-level data: office name, PIN code, office type
(such as head/sub/branch office), delivery status and administrative fields
such as district/state. Each office is a record. Multiple offices can share a
PIN, so office count is not the count of unique PIN areas. A boundary file
stores polygon geometry for an area; its `Office_Name` field is not evidence
that every office record or directory field is present. Directory data supports
complete office/PIN lookup and enrichment; the existing boundary and local
street-map preview do not require another directory upload to render.
