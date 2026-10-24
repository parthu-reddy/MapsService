# 07 — Planning evidence and references

## Evidence inspected

On 19 October 2026 the workspace contained two source documents and no Git repository. No applicable ancestor/workspace `AGENTS.md` file was found in the inspected paths. The source Markdown was read in full, excluding inline base64 bytes from text output; all 23 embedded images were extracted and visually inspected. The companion report was also read.

| Source | Lines | SHA-256 |
|---|---:|---|
| `Self-Hosted Maps Server Prompt.md` | 592 | `ef72a08b1a05a71d391ed4e639a899b2c20db3de952c839b4a9488d13b90ca4b` |
| `maps-deep-research-report.md` | 319 | `d2f5871126b822207b99dfe619fd36a7ffa4165cc9307f3b0fc1f959cf15ce82` |

These checksums identify the inputs reviewed and allow detecting accidental edits. The embedded diagram/chart claims were interpreted as source assertions; no raw underlying benchmark data was supplied. Several threshold PNGs contain an inequality symbol without a numeric operand. The legible JSON SLA targets and 100 ms UI expression were retained as source expectations, with missing/ambiguous values called out explicitly.

The report's claimed `mapping-platform-handoff-2026-10-19.zip`, `13_PHASES.md`, OpenAPI contract, traceability YAML, task graph and other named files were not present. No claim about their unseen contents is used as an implementation fact. This planning package is newly written for the current workspace.

The user's replies confirmed public map + approved editors, then clarified that construction metadata was only an example and **any metadata can be added**. The final plan uses generic custom fields/templates, while preserving explicit source routing controls separately under R37. Later instructions request matching per-phase folders with `plan.md`, `checklist.md` and `validation.md`; actual mistakes/lessons files are created only after phase implementation completes.

## Primary technical references checked

Links below were consulted for specific planning claims, rather than copied wholesale from the source bibliography. Documentation may change; implementation pins must use the selected release's docs/source and executable contract tests.

| Reference | Supported use / limitation |
|---|---|
| [PostgreSQL function volatility](https://www.postgresql.org/docs/current/xfunc-volatility.html) | Distinguishes STABLE and IMMUTABLE; table-dependent mutable data cannot be promised constant forever |
| [PostGIS ST_Touches](https://postgis.net/docs/ST_Touches.html) | Contact includes point contact and excludes interior intersection; exact edge classification needs additional analysis |
| [PostGIS ST_DWithin](https://postgis.net/docs/ST_DWithin.html) | Geometry distance uses SRID units; geography distance uses metres |
| [PostGIS ST_Covers](https://postgis.net/docs/ST_Covers.html) | Boundary-inclusive containment convention |
| [PostGIS ST_MakeValid](https://postgis.net/docs/ST_MakeValid.html) | Geometry repair can change representation; it is not automatic semantic approval |
| [PostGIS ST_AsMVTGeom](https://postgis.net/docs/ST_AsMVTGeom.html) | Tile clipping/extent/buffer contract; coordinate filtering must be consistent |
| [Martin function-source documentation source](https://github.com/maplibre/martin/blob/main/docs/content/sources-pg-functions.md) | Query-parameter function mechanism; examples are not an application ACL system |
| [Martin configuration](https://maplibre.org/martin/config-file/) | Serving-source/config structure; exact selected version still needs config validation |
| [PMTiles concepts](https://docs.protomaps.com/pmtiles/) | Read-only archives, range access and immutable-release suitability |
| [Planetiler maintainer repository](https://github.com/onthegomap/planetiler) | OSM/profile tile generation and PMTiles output capability |
| [Official MapLibre Terra Draw example](https://maplibre.org/maplibre-gl-js/docs/examples/draw-geometries-with-terra-draw/) | Shows MapLibre 6.15.0 with Terra Draw; does not certify every required editing interaction |
| [Valhalla route API](https://valhalla.github.io/valhalla/api/route/api-reference/) | Actual cost/profile/exclusion and line-factor inputs; capability does not establish a need to use them for descriptive metadata |
| [Valhalla map matching](https://valhalla.github.io/valhalla/api/map-matching/) | Edge attributes, matching modes and trace options; exact binding needs validation |
| [Valhalla matrix API](https://valhalla.github.io/valhalla/api/matrix/) | Matrix action `/sources_to_targets`, explicit source/target inputs and output semantics |
| [Valhalla graph utilities](https://valhalla.github.io/valhalla/bindings/python/api/graph_utils/) | Graph/edge identifiers and graph-reader operations; durable domain identity remains an application concern |
| [Nominatim search API](https://nominatim.org/release-docs/latest/api/Search/) | Search forms and country filter; relevance/prefix quality remains empirical |
| [Nominatim public-service policy](https://operations.osmfoundation.org/policies/nominatim/) | Public service is not a production substitute for this self-hosted design; its restrictions do not automatically apply to an operator's own installation |
| [Official DoP/PIB launch announcement](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2131707&lang=2&reg=3) | Establishes official announcement and catalogue link for geofenced PIN boundary data |
| [Official linked postal catalogue](https://www.data.gov.in/catalog/all-india-pincode-boundary-geo-json) | Acquisition target identified through the official announcement; actual resource bytes not acquired or validated during planning |
| [Official DST guidelines](https://geospatial.dst.gov.in/Guidelines.aspx) | Political-map standard and basis for operator-specific review; no blanket residency/legal conclusion supplied |

## Checks of this planning package

Planning QA checks should verify:

1. Both source hashes remain unchanged.
2. All local Markdown file links resolve; bibliography URLs are actual source URLs rather than internal citation tokens.
3. Every R01–R37 requirement maps to delivery phases and relevant acceptance suites; original requested items U01–U52 remain separately traceable.
4. Every listed work-package ID has exactly one implementation owner and one tracker row; milestone context retains cross-feature guidance.
5. Tracker dependencies reference existing IDs and form an acyclic graph.
6. Future P16/P17 work does not become a hidden hard prerequisite of core launch; basic P11 search is now recommended core, with advanced prefix autocomplete separately gated.
7. All initial work-package states are `planned`; no implementation or verification pass is claimed.
8. The plan consistently represents arbitrary metadata and confirmed audience, with construction only an example.
9. Phase estimate arithmetic matches the core total.
10. All thirty-five feature/work directories have the three requested planning files, and no mistakes file is pre-created while implementation is unstarted.
11. Per-owner checklists and validation procedures refer to current work-package IDs; later phases must read actual completed-phase lessons before starting.
12. Every core work package is in the final P15-W06 transitive dependency closure, including version lock, CI/secret checks, developer validation commands and area E2E/abuse acceptance.
13. Every detailed scenario has valid stable IDs, input/action/assertion/evidence fields, planned status and existing R/U/work-package references; every work package has owner-phase cases, and requested-feature coverage remains after excluding P00/P15 audit cases.
14. Scenario catalogue, detailed owner validation and generated coverage-index mappings/counts/hashes agree; cases are not represented as executed results.
15. Catalogued Mermaid sources agree with central, milestone and implementation-owner diagrams; the syntax report matches current chart hashes. Parser results do not establish visual layout or runtime correctness.

The [final crosscheck](12-FINAL-CROSSCHECK.md) records omissions corrected by the independent source and scenario review. The [scenario index](TEST-SCENARIO-COVERAGE.md) links the final cases and full machine-readable mappings; the [flow catalogue](10-FLOW-DIAGRAMS.md) makes cross-component and phase decisions explicit.

These checks validate the **plan**, not an application. No container, source import, route engine benchmark, application test, source-licence clearance or production deployment was performed. The final validation result is stored beside the tracker in `PLAN-VALIDATION.json`.
