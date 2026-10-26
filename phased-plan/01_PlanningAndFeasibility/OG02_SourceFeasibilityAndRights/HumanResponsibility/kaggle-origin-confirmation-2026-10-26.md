# Kaggle boundary download origin confirmed — 26 October 2026

The human supplied [this download page](https://www.kaggle.com/datasets/amannaik247/all-india-pincode-boundary?resource=download)
and stated: “I got it from here”. Record this as the confirmed distribution
origin for the Kaggle boundary candidate, separately from upstream authority,
permission applicability and technical quality. This does not identify the origin
of the separate Datagov boundary files or office-directory CSV.

## Receipt and metadata checklist addendum

- [x] HR02-18 — Kaggle download-page origin supplied by the human.
- [x] The public Kaggle dataset API returns dataset ID **9292700**, owner
  **AmanNaik**, reference `amannaik247/all-india-pincode-boundary`, and current
  **version 1**. Its version timestamp is `2026-01-19T14:38:51.903Z`.
- [x] Its version-1 public file inventory lists
  `All_India_pincode_Boundary-19312.geojson`, **90,323,809 bytes**, matching the
  supplied candidate's filename and current size. The previously captured
  WhereFroms URL contains the same dataset ID and storage identifier `14549274`.
- [x] Kaggle's dataset metadata labels the licence **“CC0: Public Domain”**.
  The description is empty. Preserve this as the distributor's licence claim;
  it does not establish the upstream publisher's authority or applicable terms.
- [x] Existing upload rechecked against SHA-256
  `fda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947`.
  No new dataset download or copy was needed.
- [ ] Independent remote checksum/byte equality: the public metadata gives no
  content checksum. Filename, size, dataset ID and the human's confirmation
  support provenance, but are not a newly performed remote hash comparison.
- [ ] Upstream source/version, dataset-effective date, CRS/datum, applicable
  permission review and remaining full technical quality acceptance stay open.
  Kaggle's version timestamp is not the source data's effective date.

## Evidence and execution decision

The web reader could not retrieve the supplied page. The normal unauthenticated
public dataset and version-1 file metadata APIs both returned HTTP 200; no access
restriction was bypassed. Raw bounded JSON snapshots, hashes, timestamps and
operation/stage/run/duration/error classification are retained in the
[metadata report](../../../../evidence/P01/kaggle-origin-review/20261026T012140.874668Z/report.json).
The earlier [download-metadata report](../../../../evidence/P01/download-metadata/20261019T143615.330431Z/report.json)
supplies the saved storage URL and prior upload identity.

Applicable prevention rules: CP-006 (preserve historical evidence), CP-009
(distinguish unavailable retrieval from source results), CP-018 (reuse existing
source inventory), CP-023 (safe correlated observations), and CP-031 (literal
resource paths). This is a source-intake addendum, not an implementation or
acceptance change. Existing inventory/quality evidence is reused at its original
scope; no new application test, browser journey or regression expansion is
warranted. Verify the new JSON snapshots, literal local upload identity and
unchanged canonical manifests; do not rerun native/application suites for this
metadata-only receipt.

P01-W02/P01-W05 and the existing source gates remain open. No production source
is admitted. Human input establishing this download origin is now **provided**;
no re-upload is requested. Independent engineering can continue. This addendum
retains the prior records and hashed implementation proofs at their original
scope without rewriting them as if they had executed with this later evidence.
