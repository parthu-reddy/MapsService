# Source selection and retained alternatives

Updated 26 October 2026 from the user's instruction to avoid duplicate parsing,
preserve duplicate datasets, and keep the OpenCity link for possible later use.
Consult [data-source-selection.json](../../config/data-source-selection.json)
before a new postal source parse/import. This selects engineering inputs only;
it grants no source admission or national build/publication authority.

| Input | Decision for new work | Evidence boundary |
| --- | --- | --- |
| `All_India_pincode_Boundary-19312.geojson` | Default postal polygon candidate; parse once per exact hash and parser/policy version | Human-confirmed Kaggle origin; existing inventory and comparison evidence |
| `Datagov_Pincode_Boundaries.geojson` | **Do not use for now**; retain as an equivalent backup | Different bytes; existing complete feature/property inventory plus explicit wrapper/ring-order and nine changed-pair checks support equivalent geometry/properties |
| Datagov KML, Parquet and the Shapefile/DBF/SHX/PRJ/CPG group | **Do not use for now** for another polygon parse; retain as alternative formats | Full cross-format equivalence is unverified; do not label them proven duplicates or parse all formats automatically |
| `Datagov_Pincode_Boundaries.pmtiles` | Keep for its separate display-overlay role | Generalised tiles do not replace canonical polygon geometry; preserve existing serving/release uses |
| Office-directory CSV | Keep as a separate office-lookup input when needed | Office records add information not supplied by polygon geometry |
| OpenCity `India Pincode Maps - 2025` KMZ | **Reference only; do not download/parse by default** | Exact archive is absent from supplied resources; its contained KML differs in size from the uploaded KML; semantic overlap is untested |

## Before parsing another source

1. Check the registry and existing receipt/source hashes. Equal SHA-256 objects
   need one parse per exact parser/config/policy version and intended role; reuse
   the verified output and retain each origin/receipt separately.
2. Different bytes are not enough to declare different content. Reuse existing
   verified semantic comparisons where available. Record equivalent alternatives
   as held, with the selected candidate and reason, before adding more parsing.
3. Treat alternate formats, geographic subsets, derived display tiles and
   office-directory records according to their roles. Unknown overlap remains
   unknown; it is not a proven duplicate.
4. For dated India OSM plus its zone extracts, select the required scope for each
   job. Do not combine a national extract with overlapping zones as additional
   coverage or parse every regional copy by default. Distinct zone files are not
   established byte duplicates, and the national operator gate remains required.
5. Preserve uploads, immutable originals, historical validation fixtures and
   active artifacts. Mark held sources in the registry. No deletion or move is
   needed for the current decision. A source/version/parser change or a distinct
   comparison requirement can justify revisiting a held input explicitly.

The earlier alternate-source comparison scripts intentionally compare both
candidates and retain their historical purpose. This selection does not rewrite
those proofs or suppress independent assertions when such a comparison is needed.

See the [owning receipt and reuse addendum](../../phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/opencity-and-dataset-reuse-2026-10-26.md)
and [current metadata/selection evidence](../../evidence/P01/opencity-source-review/20261026T012732.502753Z/report.json).
