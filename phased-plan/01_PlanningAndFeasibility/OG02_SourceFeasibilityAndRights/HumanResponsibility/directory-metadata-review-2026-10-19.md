# Supplied postal directory and boundary metadata review — 2026-10-19

**Both files are useful.** The CSV supplies the separate post-office directory
candidate that was missing. The PDF supplies boundary catalogue metadata that
was previously absent. Receipt is now recorded; remaining source/version/terms
follow-up remains parked at the user's request. No additional human action is
requested by this review.

## Directory: actual complete-file observations

Source: `resources/5c2f62fe-5afa-4119-a499-fec9d604d5bd.csv`.
Size: **23,066,077 bytes**. SHA-256:
`701ee84ba125a914e7ffc979c0308b3a041b8adffa85ec9d5f4e0579ecf062e5`.

The eleven columns are `circlename`, `regionname`, `divisionname`, `officename`,
`pincode`, `officetype`, `delivery`, `district`, `statename`, `latitude`,
`longitude`. PINs were read as strings; unknown values were retained, not zeroed.

| Observation | Actual result |
|---|---:|
| Data records / correctly shaped records | 165,627 / 165,627 |
| Distinct valid six-digit PINs | 19,586 |
| Missing/invalid PIN records | 0 |
| Delivery / Non Delivery records | 157,901 / 7,726 |
| PINs appearing in Delivery / Non Delivery records | 19,563 / 3,372 |
| PINs with multiple directory records | 17,443 |
| Exact duplicate extra rows | 2 |
| Candidate identity-key collision groups / extra rows | 6 / 6 |
| Records missing district / state | 715 / 715 |
| Records with both coordinates unknown | 12,000 |
| Records with one coordinate unknown | 9 |
| Coordinate pairs outside valid world ranges | 224 |
| Non-numeric coordinate pairs | 6 |
| Finite pairs within world ranges | 153,388 |
| World-range pairs outside coarse diagnostic box | 2,354 |
| World-range pairs with latitude or longitude zero | 13 |

Delivery/non-delivery PIN sets overlap; their counts must not be added. Office
type values are BO (140,270), HO (811) and PO (24,546); no SO value was invented.
Distinct office-name strings (145,086) do not establish distinct physical offices.
The eight-field candidate key includes postal hierarchy, office name, PIN, type,
district and state; collisions are retained for identity review, not automatically
merged. Fifteen office names have outer whitespace. All original values remain
unchanged; trimming is limited to diagnostic comparison.

The coarse box is longitude 65–100, latitude 5–38, used only to flag suspicious
coordinates. It is **not a political boundary, coverage decision or spatial
accuracy oracle**. These 2,354 rows include the 13 zero-axis pairs; do not add
overlapping diagnostic counts. They are separate from the 224 world-range
violations. World-range validity alone does not establish accuracy.

Examples retained in the machine report include latitude 79 / longitude 17 for
Kasimpalli B.O (506169), and latitude 94.6318889 / longitude 26.9886944 for
Aideopukhuri B.O (785690). They suggest coordinate-order issues, but no swap or
repair was applied. Non-numeric values include degree/DMS notation and spaces
inside decimal strings; later parsing must use an explicit, audited rule rather
than treating all six as missing. The CSV does not declare a coordinate datum.

This dataset can support office-name/PIN/district/state lookup, delivery-status
filters and directory enrichment. Unknown district/state values must stay visible
as unknown. Point display, proximity and reverse lookup need positional review;
text lookup must not discard an office solely for lacking coordinates. Neither
the file's size nor these counts proves national completeness/currentness.

## Directory versus boundary PIN identifiers

The already produced boundary index was reused after checking its hash against
its original inventory report. No multi-million-position geometry reparse or
new import was needed. Both previous boundary candidates have equal PIN sets.

| Identifier comparison | Actual result |
|---|---:|
| Existing distinct boundary PINs | 19,312 |
| Directory PINs also in boundary data | 19,302 |
| Directory PINs absent from boundary data | 284 |
| Boundary PINs absent from directory | 10 |

The ten boundary-only PINs are `174037`, `249129`, `370240`, `401206`, `486888`,
`518008`, `688012`, `786005`, `797119`, `829124`. Full mismatch lists are retained
in the machine inventory. This is a comparison of identifiers, not a spatial
join. Different versions, office roles and source errors require reconciliation;
no missing geometry was synthesized and no offices were dropped. Multiple offices
per PIN remain independent records. The new directory count must not be forced
to the old boundary count of 19,312.

## Boundary metadata PDF: what it actually supplies

Source: `resources/Delivery Post office Pincode Boundary [Dataset Metadata].pdf`.
Size: **712,673 bytes**. SHA-256:
`8451c9d9f4cd94a0286d42fb2ce971e4a2377463749dd598f7535b19613ea0bb`.
Both pages were extracted, rendered and visually inspected.

| PDF field | Recorded claim and interpretation |
|---|---|
| Title | Delivery Post office Pincode Boundary |
| Author | Ministry of Communications |
| Description | Department of Posts GeoJSON delivery-post-office PIN boundaries, described as derived from official geofencing data |
| Source organization | IndiaAI |
| Catalogue locator | [AIKosh dataset page](https://aikosh.indiaai.gov.in/home/datasets/details/delivery_post_office_pincode_boundary.html), embedded in the supplied PDF; not live-verified in this parked review |
| Generated / Date & Time labels | 30 June 2025; catalogue metadata labels, not established effective dates of uploaded bytes |
| PDF creation timestamp | 19 October 2026 08:12:07 UTC; document generation, not a dataset release |
| Licence label | Open Government License, India |
| Geographic claim | India; not independent completeness or political-boundary acceptance |
| Frequency / time granularity | Static / Half Yearly; both retained, refresh semantics unresolved |
| Year range, primary key, collection method | N.A. |
| Visibility | Open |
| Quality icons | Outline stars; no numerical accuracy/quality acceptance inferred |

This improves provenance discovery and identifies a specific licence label to
review later. It does **not** include the full licence text, exact downloadable
resource checksum/version, source-effective date or CRS. Therefore it does not
by itself bind the already uploaded Bharatlas/Kaggle boundary bytes to this
catalogue entry. It is boundary metadata, **not metadata for the CSV directory**.

Saved download metadata on the new CSV and its byte-identical Downloads copy
identifies `https://api.data.gov.in/resource/5c2f62fe-5afa-4119-a499-fec9d604d5bd`.
The PDF and its matching Downloads copy identify `https://aikosh.indiaai.gov.in/`.
These are saved filesystem provenance observations; they do not authenticate an
exact publisher version. URL queries, fragments and credentials were removed
before evidence persistence. No remote acquisition was performed.

## Intended integration flow

```mermaid
flowchart TD
    CSV["Supplied directory CSV: office records and PINs"] --> HASH["Preserve originals and verified immutable copies"]
    PDF["Supplied boundary metadata PDF"] --> HASH
    HASH --> INVENTORY["Inventory identifiers, duplicates, unknowns and coordinates"]
    INVENTORY --> LOOKUP["Candidate office and PIN lookup data"]
    INVENTORY --> REVIEW["Review suspect coordinates and identity collisions"]
    LOOKUP --> JOIN["Compare PIN identifiers with boundary data"]
    JOIN --> UNMATCHED["Retain unmatched directory and boundary records"]
    HASH --> SOURCE["Later exact source, version and terms review"]
    SOURCE --> GATE{"All source admission gates satisfied?"}
    REVIEW --> GATE
    UNMATCHED --> GATE
    GATE -->|No: current state| PENDING["Keep production admission pending"]
    GATE -->|Yes: future review| USE["Eligible for an approved application data release"]
```

This describes future use; no lookup API, application import or published release
was implemented by this resource review.

## Reusable checks and retained evidence

1. Six tiny inspector tests passed, covering multiple offices/PIN, exact/key
   duplicates, mismatched PIN sets, unknown/zero/invalid/non-finite coordinates,
   malformed PINs/row widths, unexpected headers, broken quoting and read budgets.
2. The actual CSV was inspected with the reusable script. It read all 165,627
   records, retained findings and verified input bytes did not change.
3. An independent pandas read reconciled records, PINs, duplicate counts,
   distributions, valid-world-range coordinates and both mismatch sets.
4. Both new uploads were copied to immutable storage and SHA-256 verified. A
   directory source manifest remains acquired, with authority/permission/quality
   gates pending. The PDF is supporting metadata, not substitute directory terms.

Commands:

```sh
python3 -m unittest discover -s tests/contract -p test_postal_directory_inspection.py -v
python3 scripts/sources/inspect_postal_directory.py \
  'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/5c2f62fe-5afa-4119-a499-fec9d604d5bd.csv' \
  --boundary-index evidence/P01/postal-inspection/20261019T085855.244526Z/0-index.json \
  --output '<new-evidence-directory>/directory-inventory.json'
```

Use a new output path; the tool refuses to overwrite evidence. Exact executed
arguments, logs, original/copy hashes, CSV/PDF findings, independent reconciliation,
rendered pages and collision examples are retained in
[the receipt](../../../../evidence/P01/directory-metadata-review/20261019T144236.302132Z/receipt.json)
and [the full inventory](../../../../evidence/P01/directory-metadata-review/20261019T144236.302132Z/directory-inventory.json).
Original source specifications, prior failed evidence and checked progress remain
unchanged. No work-package or complete scenario acceptance is inferred from this
resource receipt. OG02 remains in progress; source admission remains open.
