# Filling Bengaluru name and address gaps

Checked 25 October 2026. These are candidate acquisition paths, not admitted
datasets or a claim of complete Bengaluru coverage. The local address viewer
uses only the existing dated OSM source; no external enrichment was imported.

| Source | Useful data | How to obtain and assess it |
| --- | --- | --- |
| [Overture Places](https://docs.overturemaps.org/guides/places/) | Named businesses, schools, hospitals and other destinations; many records carry address fields | Start with [Overture Explorer](https://explore.overturemaps.org/), zoom to a small Bengaluru area and inspect/export Places. The official guide documents bounding-box downloads through the CLI/DuckDB as well. Compare actual matches, coordinates, address completeness, provenance and confidence against OSM before any larger acquisition. A place point's address should not automatically be assigned to every building on the site. |
| [Mappls / MapmyIndia address and POI data](https://about.mappls.com/core-sd-maps/) | Commercial address directories, building numbers/names, streets, place/landmark data | Request a Bengaluru sample, schema, update dates, coverage statistics and commercial terms for bulk export and local/self-hosted storage. Ask explicitly about offline use and redistribution. The page advertises these product types; it does not prove a particular Bengaluru sample is complete or that an API plan permits bulk/offline use. |
| [BBMP GEPTIS](https://site.bbmp.gov.in/departmentwebsites/BBMPIT/geptis.html) / the municipal GIS or revenue data owner | Official property/address identifiers and property mapping | Ask the current municipal data owner for a permitted address-only/GIS export and its schema, coordinates, date and reuse terms. The official indexed GEPTIS page describes property mapping, but a public bulk downloadable address dataset and its reuse terms were not verified; live access to that page timed out during this check. Do not treat a public tax/property viewer as a licensed export. |
| Field survey, merchant/property-manager submissions and [OSM address contributions](https://wiki.openstreetmap.org/wiki/Addresses) | Missing building names, entrance positions, house numbers and street associations | Collect verified name/address/location records from participating owners or a survey, with source date and permission. OSM supports addresses directly on buildings or on separate address/entrance points. Keep multi-tenant or multi-entrance records distinct. |

The practical first open-data evaluation is a small Overture **Places** sample
alongside the current OSM data. This is a recommendation based on the documented
schema, not a measured Bengaluru yield. For residential addresses, municipal
cooperation, survey submissions or a commercial provider may still be needed.

The dedicated [Overture Addresses guide](https://docs.overturemaps.org/guides/addresses/)
currently lists 41 countries and does **not** list India. It should not be
presented as a ready-made India address download. Places is a separate theme and
can carry addresses for destinations even where the Addresses theme has no
coverage. [Overture licensing](https://docs.overturemaps.org/attribution/) varies
by theme/source; retain the applicable source/attribution information.

## Useful acquisition deliverables

For a future evaluated dataset, obtain a bounded Bengaluru sample in
GeoJSON/GeoParquet or CSV with stable source IDs, coordinates/CRS, feature name,
separate address fields, feature kind, source/update date, confidence or
verification status and applicable reuse terms. Quantify missing values and
conflicting/duplicate matches instead of guessing them. A PIN directory alone
does not establish individual building/door addresses.

This document is guidance, not a new required human action. No purchase,
external contact, upload or import is needed to use the existing local preview.
Any later required source acquisition belongs in the source owner's
HumanResponsibility records with a concrete request and exact blocking scope.
