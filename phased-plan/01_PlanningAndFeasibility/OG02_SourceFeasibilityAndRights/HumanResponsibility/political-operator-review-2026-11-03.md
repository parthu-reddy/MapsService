# Political references and operator source review - 3 November 2026

**Proposed, not approved.** P01-T013 and P15-T022 require an exact political-source decision and operator-specific source review. This proposal permits inactive internal reference review only. It does not change MapsService's declared commercial purpose. Production remains blocked.

## Acquired official products

| Product | Exact original SHA-256 | Size | Version/date |
| --- | --- | --- | --- |
| Survey of India Outline_of_India.zip | bf48477f01fe8addd6384490fc6f8decc9643110331ffef2c3f17e5cccd53b88 | 7,513,409 bytes | Exact hash; processing metadata13Feb2026, observation epoch unknown |
| Political Map of India, English | 75f4c9f9b14b94c3d383487b6a1b4d599870455f364b3a560e2538fff1c5fe00 | 31,785,145 bytes | Thirteenth edition2026,1:4million; observation epoch unknown |

Acquired from the official [outline page](https://surveyofindia.gov.in/pages/outline-maps-of-india) and [political map page](https://surveyofindia.gov.in/pages/political-map-of-india). Originals, terms and acquisition hashes are retained in immutable storage. The political PDF was rendered and visually inspected; text extraction is empty after decoder warnings.

The outline is one multipart Shapefile in **LCC_WGS84 projected metres**, not longitude/latitude. Eight ZIP members pass CRC checks; record lengths, finite coordinates and closed rings pass structural inspection. This does not establish topology, surveyed accuracy or runtime admission. The page says1:16million; the legacy notice says1:15million. File, processing and download dates are not observation dates.

## Terms and unresolved applicability

The [specific vector notice](https://www.surveyofindia.gov.in/documents/ibd-vectorformat.pdf) permits internal/research uses and excludes commercial use. Later [DST2021guidelines](https://www.geospatial.dst.gov.in/Guidelines.aspx) permit political-map display/printing and supersede contrary official memoranda/guidelines. The [SOI copyright policy](https://surveyofindia.gov.in/pages/copyright-policy) requests written permission for reproduction. All are retained. Commercial derivatives/database redistribution and applicability to these exact products remain unresolved; this is not a finding that commercial maps are categorically prohibited.

Any eventual authorised reproduction must preserve the required source acknowledgment: Source: Survey of India, Government of India. No conversion, map tracing, publication or production integration is proposed.

## Four separate declarations

- Political reference: the exact official products above, inactive internal reference only if approved.
- Supported service footprint: existing approved local Bengaluru search, bounds77.55-77.66E/12.92-13.04N, source18Oct2026. This deliberately smaller fixture is not an official national boundary.
- Dataset completeness: unproven. Sparse local cases, postal polygons and one DSM tile do not establish India completeness.
- Network reachability: nationally unaccepted. Sixteen source-engineering canaries are not200 independent legality/coverage reviews. Country depiction cannot establish routing coverage.

## Operator decision requested

1. Approve these exact products as inactive internal references for the source-role review, accepting the stated CRS/date/scale limitations. No commercial use, derivatives, redistribution, basemap integration or national service coverage is approved.
2. Adopt the accompanying source/rights/geography dossier: preserve existing local DEM/search approvals; keep official postal, national routing, national DEM and political commercial/publication gates blocked pending exact evidence and review. Production launch remains blocked.

Missing source evidence and independent judgments are not waived. P07-T030 still needs official postal lineage and reviewed metro/rural/mountain/coast/island pairs. P09-T030 still needs200 independently reviewed actual India cases plus admitted source/graph and measured workload evidence. Identity/gateway and long tests stay at the end.
